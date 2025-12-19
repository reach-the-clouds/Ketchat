"""
WebSocket 消费者 - 处理实时聊天的 WebSocket 连接
"""
import json
import asyncio
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.utils import timezone
from django.db.models import Q

from .models import Conversation, ConversationParticipant, Message, MessageRead
from users.models import User


class ChatConsumer(AsyncWebsocketConsumer):
    """实时聊天 WebSocket 消费者"""
    
    async def connect(self):
        """处理 WebSocket 连接"""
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
        self.user_group_name = f'chat_user_{self.user_id}'
        
        # 加入用户个人组（用于接收所有会话的消息）
        await self.channel_layer.group_add(
            self.user_group_name,
            self.channel_name
        )
        
        await self.accept()
        
        # 发送连接成功消息
        await self.send_json({
            'type': 'connection',
            'status': 'connected',
            'message': '实时聊天连接已建立',
            'user_id': self.user_id,
        })
        
        # 广播用户上线状态
        await self.broadcast_user_status('online')
    
    async def disconnect(self, close_code):
        """处理 WebSocket 断开连接"""
        # 广播用户离线状态
        if hasattr(self, 'user_id'):
            await self.broadcast_user_status('offline')
        
        # 移除用户组
        if hasattr(self, 'user_group_name'):
            await self.channel_layer.group_discard(
                self.user_group_name,
                self.channel_name
            )
    
    async def receive(self, text_data=None, bytes_data=None):
        """接收来自客户端的消息"""
        try:
            data = json.loads(text_data)
            message_type = data.get('type')
            
            if message_type == 'send_message':
                # 发送消息
                await self.handle_send_message(data)
            
            elif message_type == 'typing':
                # 正在输入状态
                await self.handle_typing(data)
            
            elif message_type == 'mark_read':
                # 标记消息已读
                await self.handle_mark_read(data)
            
            elif message_type == 'join_conversation':
                # 加入会话组
                await self.handle_join_conversation(data)
            
            elif message_type == 'leave_conversation':
                # 离开会话组
                await self.handle_leave_conversation(data)
            
            else:
                await self.send_error(f'Unknown message type: {message_type}')
        
        except json.JSONDecodeError:
            await self.send_error('Invalid JSON format')
        except Exception as e:
            await self.send_error(f'Error: {str(e)}')
    
    async def handle_send_message(self, data):
        """处理发送消息"""
        try:
            conversation_id = data.get('conversation_id')
            content = data.get('content', '').strip()
            message_type = data.get('message_type', 'text')
            media_url = data.get('media_url')
            
            if not conversation_id or not content:
                await self.send_error('conversation_id and content are required')
                return
            
            # 验证用户是否为会话参与者
            is_participant = await self.check_conversation_participant(conversation_id)
            if not is_participant:
                await self.send_error('You are not a participant of this conversation')
                return
            
            # 创建消息
            message = await self.create_message(
                conversation_id,
                content,
                message_type,
                media_url
            )
            
            # 获取会话的所有参与者
            participant_ids = await self.get_conversation_participants(conversation_id)
            
            # 广播消息到会话的所有参与者
            message_data = await self.serialize_message(message)
            for participant_id in participant_ids:
                await self.channel_layer.group_send(
                    f'chat_user_{participant_id}',
                    {
                        'type': 'new_message',
                        'message': message_data,
                    }
                )
        
        except Exception as e:
            await self.send_error(f'Send message error: {str(e)}')
    
    async def handle_typing(self, data):
        """处理正在输入状态"""
        try:
            conversation_id = data.get('conversation_id')
            is_typing = data.get('is_typing', False)
            
            if not conversation_id:
                return
            
            # 验证用户是否为会话参与者
            is_participant = await self.check_conversation_participant(conversation_id)
            if not is_participant:
                return
            
            # 获取会话的其他参与者
            participant_ids = await self.get_conversation_participants(conversation_id, exclude_self=True)
            
            # 广播输入状态到其他参与者
            for participant_id in participant_ids:
                await self.channel_layer.group_send(
                    f'chat_user_{participant_id}',
                    {
                        'type': 'user_typing',
                        'conversation_id': conversation_id,
                        'user_id': self.user_id,
                        'is_typing': is_typing,
                    }
                )
        
        except Exception as e:
            print(f'Typing status error: {str(e)}')
    
    async def handle_mark_read(self, data):
        """处理标记已读"""
        try:
            conversation_id = data.get('conversation_id')
            message_id = data.get('message_id')
            
            if not conversation_id:
                return
            
            # 标记会话为已读
            await self.mark_conversation_read(conversation_id)
            
            # 获取会话的其他参与者
            participant_ids = await self.get_conversation_participants(conversation_id, exclude_self=True)
            
            # 广播已读状态到其他参与者
            for participant_id in participant_ids:
                await self.channel_layer.group_send(
                    f'chat_user_{participant_id}',
                    {
                        'type': 'message_read',
                        'conversation_id': conversation_id,
                        'user_id': self.user_id,
                        'message_id': message_id,
                    }
                )
        
        except Exception as e:
            print(f'Mark read error: {str(e)}')
    
    async def handle_join_conversation(self, data):
        """加入会话组（可选功能，用于更精细的消息控制）"""
        conversation_id = data.get('conversation_id')
        if conversation_id:
            await self.channel_layer.group_add(
                f'chat_conversation_{conversation_id}',
                self.channel_name
            )
    
    async def handle_leave_conversation(self, data):
        """离开会话组"""
        conversation_id = data.get('conversation_id')
        if conversation_id:
            await self.channel_layer.group_discard(
                f'chat_conversation_{conversation_id}',
                self.channel_name
            )
    
    async def broadcast_user_status(self, status):
        """广播用户在线状态"""
        try:
            # 获取用户的所有会话
            conversation_ids = await self.get_user_conversations()
            
            # 获取所有会话的参与者（去重）
            all_participant_ids = set()
            for conv_id in conversation_ids:
                participant_ids = await self.get_conversation_participants(conv_id, exclude_self=True)
                all_participant_ids.update(participant_ids)
            
            # 广播状态到所有相关用户
            for participant_id in all_participant_ids:
                await self.channel_layer.group_send(
                    f'chat_user_{participant_id}',
                    {
                        'type': 'user_status',
                        'user_id': self.user_id,
                        'status': status,
                    }
                )
        except Exception as e:
            print(f'Broadcast status error: {str(e)}')
    
    # Channel Layer 事件处理器
    
    async def new_message(self, event):
        """处理新消息事件"""
        await self.send_json({
            'type': 'new_message',
            'message': event['message'],
        })
    
    async def user_typing(self, event):
        """处理用户正在输入事件"""
        await self.send_json({
            'type': 'user_typing',
            'conversation_id': event['conversation_id'],
            'user_id': event['user_id'],
            'is_typing': event['is_typing'],
        })
    
    async def message_read(self, event):
        """处理消息已读事件"""
        await self.send_json({
            'type': 'message_read',
            'conversation_id': event['conversation_id'],
            'user_id': event['user_id'],
            'message_id': event.get('message_id'),
        })

    async def message_recalled(self, event):
        await self.send_json({
            'type': 'message_recalled',
            'message': event['message'],
        })
    
    async def user_status(self, event):
        """处理用户状态变化事件"""
        await self.send_json({
            'type': 'user_status',
            'user_id': event['user_id'],
            'status': event['status'],
        })

    async def user_updated(self, event):
        """处理用户资料更新事件"""
        
        await self.send_json({
            'type': 'user_updated',
            'user_id': event.get('user_id'),
            'avatar_url': event.get('avatar_url'),
            'nickname': event.get('nickname'),
        })
    
    # 数据库操作方法
    
    @database_sync_to_async
    def check_conversation_participant(self, conversation_id):
        """检查用户是否为会话参与者"""
        return ConversationParticipant.objects.filter(
            conversation_id=conversation_id,
            user_id=self.user_id,
            is_deleted=False
        ).exists()
    
    @database_sync_to_async
    def create_message(self, conversation_id, content, message_type, media_url):
        """创建消息"""
        from django.db import transaction
        
        with transaction.atomic():
            # 创建消息
            message = Message.objects.create(
                conversation_id=conversation_id,
                sender_id=self.user_id,
                content=content,
                message_type=message_type,
                media_url=media_url
            )
            
            # 更新会话的最后消息时间
            Conversation.objects.filter(id=conversation_id).update(
                last_message_at=message.created_at
            )
            
            # 自动标记发送者已读
            MessageRead.objects.create(message=message, user_id=self.user_id)
            
            # 更新其他参与者的未读计数
            ConversationParticipant.objects.filter(
                conversation_id=conversation_id,
                is_deleted=False
            ).exclude(user_id=self.user_id).update(
                unread_count=models.F('unread_count') + 1
            )
            
            return message
    
    @database_sync_to_async
    def get_conversation_participants(self, conversation_id, exclude_self=False):
        """获取会话的所有参与者ID"""
        query = ConversationParticipant.objects.filter(
            conversation_id=conversation_id,
            is_deleted=False
        )
        
        if exclude_self:
            query = query.exclude(user_id=self.user_id)
        
        return list(query.values_list('user_id', flat=True))
    
    @database_sync_to_async
    def get_user_conversations(self):
        """获取用户的所有会话ID"""
        return list(
            ConversationParticipant.objects.filter(
                user_id=self.user_id,
                is_deleted=False
            ).values_list('conversation_id', flat=True)
        )
    
    @database_sync_to_async
    def mark_conversation_read(self, conversation_id):
        """标记会话为已读"""
        from django.db import transaction
        from django.db.models import F
        
        with transaction.atomic():
            # 更新参与者的未读计数
            participant = ConversationParticipant.objects.filter(
                conversation_id=conversation_id,
                user_id=self.user_id
            ).first()
            
            if participant:
                participant.unread_count = 0
                participant.last_read_at = timezone.now()
                participant.save()
            
            # 批量创建已读记录
            unread_messages = Message.objects.filter(
                conversation_id=conversation_id
            ).exclude(
                read_receipts__user_id=self.user_id
            )
            
            read_receipts = [
                MessageRead(message=message, user_id=self.user_id)
                for message in unread_messages
            ]
            
            if read_receipts:
                MessageRead.objects.bulk_create(read_receipts, ignore_conflicts=True)
    
    @database_sync_to_async
    def serialize_message(self, message):
        """序列化消息对象"""
        from .serializers import MessageSerializer
        serializer = MessageSerializer(message)
        return serializer.data
    
    # 辅助方法
    
    async def send_error(self, error_message: str):
        """发送错误消息"""
        await self.send_json({
            'type': 'error',
            'message': error_message,
        })
    
    async def send_json(self, data):
        """发送 JSON 消息"""
        await self.send(text_data=json.dumps(data))

    async def conversation_deleted(self, event):
        await self.send_json({
            'type': 'conversation_deleted',
            'conversation_id': event.get('conversation_id'),
        })


# 导入models用于F表达式
from django.db import models

