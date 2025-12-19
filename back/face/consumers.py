"""
WebSocket 消费者 - 处理实时人脸识别的 WebSocket 连接

职责概览：
- 建立/关闭 WebSocket 连接，进行用户身份校验（支持查询参数 token 兜底）
- 接收客户端消息（帧数据、配置更新、统计请求、重置），分派到处理函数
- 将视频帧丢入实时识别管线进行处理，并返回结果
- 当识别到匹配事件时，通过频道广播并更新数据库中的最后验证时间
"""
import json
import asyncio
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.utils import timezone
from rest_framework_simplejwt.tokens import Token
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError

from .realtime import realtime_manager
from .models import FaceData


class RealTimeFaceRecognitionConsumer(AsyncWebsocketConsumer):
    """实时人脸识别 WebSocket 消费者

    生命周期：connect -> accept -> receive 循环 -> disconnect
    关键依赖：
    - `realtime_manager.get_recognizer(user_id)` 为每个用户维护一个实时识别会话
    - 使用 Channels 的 group 机制按用户隔离事件广播
    - 使用 SimpleJWT 进行 token 解析与用户恢复（在未附带会话用户时兜底）
    """
    
    async def connect(self):
        """处理 WebSocket 连接

        流程：
        1. 优先使用 `scope.user` 检查认证；若缺失，尝试从 querystring 的 `token` 恢复用户
        2. 加入以用户ID命名的 group，以便在识别到匹配时推送事件
        3. 获取/创建该用户的实时识别器实例，并提示是否已经注册本人脸
        4. 向客户端发送连接成功的握手消息
        """
        self.user = self.scope.get("user")
        
        # 尝试从 URL 查询参数获取 token（备选方案）
        if not self.user or not self.user.is_authenticated:
            # 尝试从查询字符串中获取 token
            query_string = self.scope.get('query_string', b'').decode()
            token = None
            
            if 'token=' in query_string:
                token = query_string.split('token=')[1].split('&')[0]
                try:
                    from rest_framework_simplejwt.authentication import JWTAuthentication
                    validated_token = await database_sync_to_async(
                        lambda: JWTAuthentication().get_validated_token(token)
                    )()
                    self.user = await database_sync_to_async(
                        lambda: JWTAuthentication().get_user(validated_token)
                    )()
                except Exception as e:
                    print(f"Token validation failed: {e}")
                    await self.close(code=4001)
                    return
        
        # 最后检查认证
        if not self.user or not hasattr(self.user, 'is_authenticated') or not self.user.is_authenticated:
            await self.close(code=4001)
            return
        
        self.user_id = self.user.id
        self.group_name = f'face_recognition_{self.user_id}'
        
        # 加入用户组
        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )
        
        await self.accept()
        
        # 初始化识别器
        self.recognizer = realtime_manager.get_recognizer(self.user_id)
        # 检查是否已注册本人脸
        try:
            has_self_face = any(f.get('user_id') == self.user_id for f in getattr(self.recognizer, 'known_faces', []))
            if not has_self_face:
                await self.send_json({
                    'type': 'error',
                    'message': 'no_registered_face',
                })
        except Exception:
            pass
        
        # 发送连接成功消息
        await self.send_json({
            'type': 'connection',
            'status': 'connected',
            'message': '实时人脸识别连接已建立',
            'user_id': self.user_id,
        })
    
    async def disconnect(self, close_code):
        """处理 WebSocket 断开连接

        清理：
        - 从用户组移除当前连接的频道
        - 从实时会话管理器中移除该用户的识别器（释放资源）
        """
        # 移除用户组（检查是否存在，防止连接还未建立就断开的情况）
        if hasattr(self, 'group_name'):
            await self.channel_layer.group_discard(
                self.group_name,
                self.channel_name
            )
        # 清理识别器（检查是否存在）
        if hasattr(self, 'user_id'):
            realtime_manager.remove_session(self.user_id)
    async def receive(self, text_data=None, bytes_data=None):
        """接收来自客户端的消息

        支持的消息类型：
        - `frame`：携带 `frame_data` 的 Base64 图像帧，送入识别器处理
        - `config`：更新实时识别参数（容差、跳帧、检测间隔）
        - `stats`：查询当前识别统计信息
        - `reset`：重置识别统计状态
        """
        try:
            data = json.loads(text_data)
            message_type = data.get('type')
            
            if message_type == 'frame':
                # 处理视频帧
                await self.handle_frame(data)
            
            elif message_type == 'config':
                # 处理配置更新
                await self.handle_config(data)
            
            elif message_type == 'stats':
                # 获取统计信息
                await self.send_stats()
            
            elif message_type == 'reset':
                # 重置识别器
                await self.handle_reset()
            
            else:
                await self.send_error(f'Unknown message type: {message_type}')
        
        except json.JSONDecodeError:
            await self.send_error('Invalid JSON format')
        except Exception as e:
            await self.send_error(f'Error: {str(e)}')
    
    async def handle_frame(self, data):
        """处理视频帧

        通过 `asyncio.to_thread` 将耗时的图像处理移出事件循环，避免阻塞。
        若识别结果中匹配的 `user_id` 等于当前会话用户，则广播 `face_matched` 事件。
        """
        try:
            frame_data = data.get('frame_data')
            if not frame_data:
                await self.send_error('No frame data provided')
                return
            
            # 在线程池中处理帧（避免阻塞事件循环）
            result = await asyncio.to_thread(
                self.recognizer.process_frame,
                frame_data
            )
            
            # 发送结果
            await self.send_json({
                'type': 'frame_result',
                'data': result,
            })
            
            # 如果检测到人脸匹配，广播到用户组
            if result.get('match') and result['match'].get('user_id') == self.user_id:
                await self.channel_layer.group_send(
                    self.group_name,
                    {
                        'type': 'face_matched',
                        'match': result['match'],
                        'frame_id': result['frame_id'],
                        'timestamp': result['timestamp'],
                    }
                )
        
        except Exception as e:
            await self.send_error(f'Frame processing error: {str(e)}')
    
    async def handle_config(self, data):
        """处理配置更新

        可调参数：
        - `tolerance`：人脸匹配容差（越小越严格），默认 0.45
        - `frame_skip`：跳帧处理的步长，默认每 3 帧处理一次
        - `detection_interval`：最短检测间隔（秒），用于节流
        """
        try:
            tolerance = data.get('tolerance', 0.45)
            frame_skip = data.get('frame_skip', 3)
            detection_interval = data.get('detection_interval', 0.3)
            
            # 更新配置
            if 0.0 <= tolerance <= 1.0:
                self.recognizer.tolerance = tolerance
            
            if frame_skip > 0:
                self.recognizer.frame_skip = frame_skip
            
            if detection_interval > 0:
                self.recognizer.detection_interval = detection_interval
            
            await self.send_json({
                'type': 'config_updated',
                'tolerance': self.recognizer.tolerance,
                'frame_skip': self.recognizer.frame_skip,
                'detection_interval': self.recognizer.detection_interval,
            })
        
        except Exception as e:
            await self.send_error(f'Config update error: {str(e)}')
    
    async def send_stats(self):
        """发送统计信息

        返回识别器累计统计：处理帧数、检测到的人脸数、匹配次数、平均处理时长、置信度。
        置信度通过最近匹配历史中同一用户的命中次数进行估算。
        """
        try:
            stats = self.recognizer.get_stats()
            await self.send_json({
                'type': 'stats',
                'data': stats,
            })
        except Exception as e:
            await self.send_error(f'Stats error: {str(e)}')
    
    async def handle_reset(self):
        """重置识别器

        清空识别统计与历史，适用于重新开始会话或参数调整后重置。
        """
        try:
            self.recognizer.reset_stats()
            await self.send_json({
                'type': 'reset_complete',
                'message': 'Recognizer has been reset',
            })
        except Exception as e:
            await self.send_error(f'Reset error: {str(e)}')
    
    async def send_error(self, error_message: str):
        """发送错误消息

        统一错误返回格式：`{"type":"error","message":...}`
        """
        await self.send_json({
            'type': 'error',
            'message': error_message,
        })
    
    async def send_json(self, data):
        """发送 JSON 消息

        将字典序列化为文本并通过 WebSocket 发送。
        """
        await self.send(text_data=json.dumps(data))
    
    # 消费者方法 - 接收来自其他消费者的消息
    
    async def face_matched(self, event):
        """处理检测到人脸匹配的事件

        由 group 广播触发：
        - 更新数据库“最后验证时间”
        - 将匹配结果回推客户端（包含匹配信息与帧标识）
        """
        await self.update_last_verified()
        await self.send_json({
            'type': 'face_matched',
            'match': event['match'],
            'frame_id': event['frame_id'],
            'timestamp': event['timestamp'],
        })
    
    async def update_last_verified(self):
        """更新人脸的最后验证时间

        在异步环境下通过 `database_sync_to_async` 调用同步 ORM，记录心跳与成功验证痕迹。
        """
        try:
            # 在数据库中更新最后验证时间
            await database_sync_to_async(self._update_face_verified)(self.user_id)
        except Exception as e:
            print(f"Failed to update last_verified: {str(e)}")
    
    @staticmethod
    def _update_face_verified(user_id: int):
        """在线程中更新人脸验证时间

        仅更新当前用户的 `is_primary` 主要人脸条目的 `last_verified` 字段。
        """
        try:
            face_data = FaceData.objects.filter(user_id=user_id, is_primary=True).first()
            if face_data:
                face_data.last_verified = timezone.now()
                face_data.save(update_fields=['last_verified'])
        except Exception as e:
            print(f"Error updating face verified time: {str(e)}")

