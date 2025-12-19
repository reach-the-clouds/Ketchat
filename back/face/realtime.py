"""
实时人脸识别服务 - 处理视频流中的动态人脸识别
支持 WebSocket 实时通信和视频帧处理
"""
import json
import base64
import threading
import time
from collections import deque
from typing import Optional, Dict, List, Any
from io import BytesIO
import numpy as np
from PIL import Image

from django.core.cache import cache
from .models import FaceData, ContentStorage
from .utils import face_service


class RealTimeFaceRecognizer:
    """实时人脸识别处理器"""
    
    def __init__(self, user_id: int, tolerance: float = 0.45):
        self.user_id = user_id
        self.tolerance = tolerance
        
        # 帧缓存和处理配置
        self.frame_buffer = deque(maxlen=5)  # 保持最近5帧
        self.frame_skip = 3  # 每3帧处理一次（减少计算量）
        self.frame_count = 0
        
        # 检测缓存（用于平滑识别结果）
        self.detection_history = deque(maxlen=10)  # 保持最近10次检测结果
        self.last_detection_time = 0
        self.detection_interval = 0.3  # 每0.3秒进行一次检测
        
        # 性能指标
        self.stats = {
            'frames_processed': 0,
            'faces_detected': 0,
            'matches_found': 0,
            'avg_processing_time': 0,
            'confidence': 0,
        }
        
        self._load_known_faces()
    
    def _load_known_faces(self):
        """加载所有已注册的人脸数据"""
        try:
            all_faces = FaceData.objects.select_related('user')
            self.known_faces = []
            
            for face in all_faces:
                if face.face_encoding:
                    try:
                        encoding_storage = ContentStorage.objects.get(
                            id=int(face.face_encoding),
                            content_type='face_encoding'
                        )
                        if encoding_storage.content:
                            self.known_faces.append({
                                'id': face.id,
                                'user_id': face.user.id,
                                'username': face.user.username,
                                'encoding': encoding_storage.content,
                                'avatar_url': self._get_avatar_url(face.user),
                                'nickname': self._get_nickname(face.user),
                            })
                    except (ContentStorage.DoesNotExist, ValueError):
                        continue
        except Exception as e:
            print(f"Failed to load known faces: {str(e)}")
            self.known_faces = []
    
    def _get_avatar_url(self, user) -> Optional[str]:
        """获取用户头像URL"""
        if hasattr(user, 'profile') and user.profile.avatar_storage_id:
            return f"/api/users/avatar/{user.profile.avatar_storage_id}/"
        return None
    
    def _get_nickname(self, user) -> Optional[str]:
        """获取用户昵称"""
        if hasattr(user, 'profile'):
            return user.profile.nickname
        return user.username
    
    def process_frame(self, frame_data: str) -> Dict[str, Any]:
        """
        处理单个视频帧
        
        Args:
            frame_data: Base64编码的图片数据
            
        Returns:
            处理结果字典
        """
        self.frame_count += 1
        start_time = time.time()
        
        result = {
            'frame_id': self.frame_count,
            'timestamp': time.time(),
            'detected': False,
            'faces': [],
            'match': None,
            'stats': self.stats.copy(),
        }
        
        try:
            # 跳帧处理：每N帧处理一次以提高性能
            if self.frame_count % self.frame_skip != 0:
                result['skipped'] = True
                return result
            
            # 检查处理间隔
            current_time = time.time()
            if current_time - self.last_detection_time < self.detection_interval:
                result['skipped'] = True
                return result
            
            self.last_detection_time = current_time
            
            # 解码图片
            image = self._decode_frame(frame_data)
            if image is None:
                result['error'] = '无法解码图片'
                return result
            
            # 检测人脸
            face_locations = face_service.detect_faces(image)
            if face_locations:
                result['detected'] = True
                result['face_count'] = len(face_locations)
                self.stats['faces_detected'] += len(face_locations)
                
                # 处理每个检测到的人脸
                for idx, face_location in enumerate(face_locations):
                    face_result = self._process_single_face(image, face_location, idx)
                    result['faces'].append(face_result)
                    
                    # 尝试匹配
                    if face_result.get('encoding'):
                        match = self._find_match(image)
                        if match:
                            result['match'] = match
                            self.stats['matches_found'] += 1
                            self.detection_history.append(match)
            
            # 更新统计信息
            self.stats['frames_processed'] += 1
            processing_time = time.time() - start_time
            self.stats['avg_processing_time'] = processing_time
            
            # 计算置信度（基于历史匹配）
            if self.detection_history:
                # 如果最近10次检测中有多次匹配同一用户，提高置信度
                matches = {}
                for hist in self.detection_history:
                    user_id = hist.get('user_id')
                    matches[user_id] = matches.get(user_id, 0) + 1
                
                max_matches = max(matches.values())
                self.stats['confidence'] = min(100, (max_matches / len(self.detection_history)) * 100)
            
            result['stats'] = self.stats.copy()
            
        except Exception as e:
            result['error'] = f'处理帧出错: {str(e)}'
        
        return result
    
    def _decode_frame(self, frame_data: str) -> Optional[np.ndarray]:
        """从Base64解码图片"""
        try:
            # 移除data URL前缀（如果有）
            if frame_data.startswith('data:image'):
                frame_data = frame_data.split(',')[1]
            
            # 解码Base64
            image_data = base64.b64decode(frame_data)
            image = Image.open(BytesIO(image_data))
            
            # 确保是RGB格式
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            return np.array(image)
        except Exception as e:
            print(f"Frame decode error: {str(e)}")
            return None
    
    def _process_single_face(self, image: np.ndarray, face_location: tuple, idx: int) -> Dict[str, Any]:
        """处理单个检测到的人脸"""
        top, right, bottom, left = face_location
        
        face_result = {
            'index': idx,
            'location': {
                'top': int(top),
                'right': int(right),
                'bottom': int(bottom),
                'left': int(left),
                'width': int(right - left),
                'height': int(bottom - top),
            },
            'encoding': None,
        }
        
        try:
            # 提取人脸特征
            encoding = face_service.get_face_encoding(image)
            if encoding is not None:
                face_result['encoding'] = face_service.encoding_to_string(encoding)
        except Exception as e:
            print(f"Face encoding error: {str(e)}")
        
        return face_result
    
    def _find_match(self, image: np.ndarray) -> Optional[Dict[str, Any]]:
        """在已知人脸中查找匹配"""
        if not self.known_faces:
            return None
        
        match = face_service.find_matching_face(image, self.known_faces, self.tolerance)
        
        if match:
            # 添加用户头像和昵称
            for known_face in self.known_faces:
                if known_face['user_id'] == match['user_id']:
                    match['avatar_url'] = known_face['avatar_url']
                    match['nickname'] = known_face['nickname']
                    break
        
        return match
    
    def get_stats(self) -> Dict[str, Any]:
        """获取实时统计信息"""
        return self.stats.copy()
    
    def reset_stats(self):
        """重置统计信息"""
        self.stats = {
            'frames_processed': 0,
            'faces_detected': 0,
            'matches_found': 0,
            'avg_processing_time': 0,
            'confidence': 0,
        }
        self.detection_history.clear()


class RealTimeFaceRecognitionManager:
    """实时人脸识别管理器 - 管理所有活跃的识别会话"""
    
    def __init__(self):
        self.sessions = {}  # user_id -> RealTimeFaceRecognizer
        self.lock = threading.Lock()
    
    def get_recognizer(self, user_id: int, tolerance: float = 0.45) -> RealTimeFaceRecognizer:
        """获取或创建用户的识别器"""
        with self.lock:
            if user_id not in self.sessions:
                self.sessions[user_id] = RealTimeFaceRecognizer(user_id, tolerance)
            return self.sessions[user_id]
    
    def remove_session(self, user_id: int):
        """移除用户会话"""
        with self.lock:
            if user_id in self.sessions:
                del self.sessions[user_id]
    
    def get_session_count(self) -> int:
        """获取活跃会话数"""
        return len(self.sessions)


# 全局管理器实例
realtime_manager = RealTimeFaceRecognitionManager()

