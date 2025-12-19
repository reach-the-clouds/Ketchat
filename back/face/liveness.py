"""
活体检测模块 - 检测是否为真实人脸
支持眨眼检测、面部肌肉运动检测等
"""
import os
import numpy as np
from typing import Optional, Tuple, List
from collections import deque

try:
    import cv2
    OPENCV_AVAILABLE = True
except ImportError:
    OPENCV_AVAILABLE = False

try:
    import dlib
    DLIB_AVAILABLE = True
except ImportError:
    DLIB_AVAILABLE = False

# OpenCV 级联分类器
EYE_CASCADE = None
FACE_CASCADE = None
if OPENCV_AVAILABLE:
    eye_cascade_path = cv2.data.haarcascades + 'haarcascade_eye.xml'
    face_cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
    if os.path.exists(eye_cascade_path):
        EYE_CASCADE = cv2.CascadeClassifier(eye_cascade_path)
    if os.path.exists(face_cascade_path):
        FACE_CASCADE = cv2.CascadeClassifier(face_cascade_path)


class LivenessDetector:
    """活体检测器 - 检测人脸是否为活体"""
    
    def __init__(self, window_size: int = 10):
        """
        初始化活体检测器
        
        Args:
            window_size: 用于平滑的历史帧数
        """
        self.window_size = window_size
        self.eye_aspect_ratio_history = deque(maxlen=window_size)
        self.mouth_aspect_ratio_history = deque(maxlen=window_size)
        self.face_motion_history = deque(maxlen=window_size)
        
        # 眨眼检测参数
        self.EYE_AR_THRESH = 0.2  # 眼睛宽高比阈值
        self.EYE_AR_CONSEC_FRAMES = 3  # 连续帧数阈值
        self.blink_count = 0
        self.consecutive_frames = 0
        
        # 面部运动检测
        self.prev_face_center = None
        self.motion_threshold = 5  # 像素运动阈值
        
        # 允许在仅 OpenCV 可用的环境下工作
        self.available = OPENCV_AVAILABLE or DLIB_AVAILABLE
        
        if self.available:
            # 初始化 dlib 检测器和特征点预测器
            self.detector = dlib.get_frontal_face_detector()
            try:
                self.predictor = dlib.shape_predictor(
                    'back/face/shape_predictor_68_face_landmarks.dat'
                )
            except:
                # 如果没有预训练模型，使用备选方案
                self.predictor = None
    
    def is_available(self) -> bool:
        """检查活体检测是否可用"""
        return self.available
    
    def get_eye_aspect_ratio(self, eye: np.ndarray) -> float:
        """
        计算眼睛宽高比（眼睛睁开程度）
        
        Args:
            eye: 眼睛关键点数组 (6, 2)
            
        Returns:
            宽高比值
        """
        # 计算眼睛的竖直距离
        A = np.linalg.norm(eye[1] - eye[5])
        B = np.linalg.norm(eye[2] - eye[4])
        
        # 计算眼睛的水平距离
        C = np.linalg.norm(eye[0] - eye[3])
        
        # 计算宽高比
        ear = (A + B) / (2.0 * C)
        return ear
    
    def get_mouth_aspect_ratio(self, mouth: np.ndarray) -> float:
        """
        计算嘴部宽高比（嘴部开合程度）
        
        Args:
            mouth: 嘴部关键点数组
            
        Returns:
            宽高比值
        """
        # 计算嘴部竖直距离
        A = np.linalg.norm(mouth[2] - mouth[9])
        B = np.linalg.norm(mouth[4] - mouth[7])
        
        # 计算嘴部水平距离
        C = np.linalg.norm(mouth[0] - mouth[6])
        
        # 计算宽高比
        mar = (A + B) / (2.0 * C + 1e-6)
        return mar
    
    def get_face_motion(self, face_rect, image_width: int, image_height: int) -> Tuple[float, bool]:
        """
        检测面部运动
        
        Args:
            face_rect: dlib 矩形对象
            image_width: 图像宽度
            image_height: 图像高度
            
        Returns:
            (运动距离, 是否有显著运动)
        """
        # 计算脸部中心
        face_center_x = (face_rect.left() + face_rect.right()) / 2.0
        face_center_y = (face_rect.top() + face_rect.bottom()) / 2.0
        
        if self.prev_face_center is None:
            self.prev_face_center = (face_center_x, face_center_y)
            return 0, False
        
        # 计算运动距离
        motion_x = abs(face_center_x - self.prev_face_center[0])
        motion_y = abs(face_center_y - self.prev_face_center[1])
        motion_distance = np.sqrt(motion_x**2 + motion_y**2)
        
        self.prev_face_center = (face_center_x, face_center_y)
        
        # 检测是否有显著运动
        has_motion = motion_distance > self.motion_threshold
        
        return motion_distance, has_motion
    
    def analyze_frame(self, image: np.ndarray) -> dict:
        """
        分析单个帧的活体特征
        
        Args:
            image: 输入图像 (numpy array)
            
        Returns:
            {
                'blinks': 眨眼次数,
                'mouth_open': 嘴巴是否张开,
                'motion': 面部运动距离,
                'has_motion': 是否有显著运动,
                'liveness_score': 活体分数 (0-1)
            }
        """
        if not self.available:
            return {
                'blinks': 0,
                'mouth_open': False,
                'motion': 0,
                'has_motion': False,
                'liveness_score': 0.3,
                'bbox': None,
                'error': '活体检测模块不可用'
            }
        
        try:
            # 转换为灰度图
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image
            
            h, w = gray.shape[:2]

            # 优先使用 dlib 检测器；否则用 OpenCV 级联检测人脸
            face = None
            bbox = None
            if DLIB_AVAILABLE:
                faces = self.detector(gray, 1)
                if len(faces) > 0:
                    face = faces[0]
                    x = max(0, face.left())
                    y = max(0, face.top())
                    rw = max(0, face.right() - face.left())
                    rh = max(0, face.bottom() - face.top())
                    bbox = {
                        'x': float(x),
                        'y': float(y),
                        'w': float(rw),
                        'h': float(rh),
                        'image_w': float(w),
                        'image_h': float(h)
                    }
            if bbox is None and FACE_CASCADE is not None:
                faces_cv = FACE_CASCADE.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(60, 60))
                if len(faces_cv) > 0:
                    (x_cv, y_cv, rw_cv, rh_cv) = faces_cv[0]
                    bbox = {
                        'x': float(x_cv),
                        'y': float(y_cv),
                        'w': float(rw_cv),
                        'h': float(rh_cv),
                        'image_w': float(w),
                        'image_h': float(h)
                    }
            
            if bbox is None:
                return {
                    'blinks': self.blink_count,
                    'mouth_open': False,
                    'motion': 0,
                    'has_motion': False,
                    'liveness_score': 0,
                    'bbox': None,
                    'error': '未检测到人脸'
                }

            # 计算跨帧中心位移（用于无 dlib 的场景）
            class _Rect:
                def __init__(self, x, y, w, h):
                    self._x, self._y, self._w, self._h = x, y, w, h
                def left(self): return int(self._x)
                def top(self): return int(self._y)
                def right(self): return int(self._x + self._w)
                def bottom(self): return int(self._y + self._h)

            rect_for_motion = face if face is not None else _Rect(bbox['x'], bbox['y'], bbox['w'], bbox['h'])
            motion_distance, has_motion = self.get_face_motion(rect_for_motion, w, h)
            
            result = {
                'blinks': self.blink_count,
                'mouth_open': False,
                'motion': motion_distance,
                'has_motion': has_motion,
                'bbox': bbox
            }
            
            # 对于没有预测器的情况，使用 OpenCV 眼睛检测或亮度分析
            if self.predictor is None:
                # 先尝试使用 OpenCV 级联分类器检测眼睛
                try:
                    face_roi = gray[max(0, face.top()):min(gray.shape[0], face.bottom()), 
                                       max(0, face.left()):min(gray.shape[1], face.right())]
                    if face_roi.size > 0 and EYE_CASCADE is not None:
                        # 使用 Haarcascade 检测眼睛
                        eyes = EYE_CASCADE.detectMultiScale(face_roi, scaleFactor=1.1, minNeighbors=5, minSize=(15, 15))
                        
                        if len(eyes) >= 2:
                            # 检测到至少两只眼睛，计算眼睛区域的平均亮度
                            eye_brightness = []
                            for (x, y, w, h) in eyes[:2]:  # 只处理前两个检测到的眼睛
                                eye_region = face_roi[max(0, y):min(face_roi.shape[0], y+h), 
                                                      max(0, x):min(face_roi.shape[1], x+w)]
                                if eye_region.size > 0:
                                    eye_brightness.append(float(np.mean(eye_region)))
                            
                            if eye_brightness:
                                # 眼睛亮度的变异表示眨眼（眼睛闭合时更暗）
                                brightness_variation = max(eye_brightness) - min(eye_brightness) if len(eye_brightness) > 1 else 0
                                result['liveness_score'] = min((brightness_variation / 50.0) + 0.3, 1.0)
                                result['mouth_open'] = brightness_variation > 30  # 大的亮度变化表示活跃
                        else:
                            # 眼睛检测失败，降级到亮度分析
                            brightness_std = float(np.std(face_roi))
                            result['liveness_score'] = min(brightness_std / 100.0, 1.0)
                            result['mouth_open'] = brightness_std > 20
                    else:
                        # 没有级联分类器，使用亮度分析
                        brightness_std = float(np.std(face_roi))
                        result['liveness_score'] = min(brightness_std / 100.0, 1.0)
                        result['mouth_open'] = brightness_std > 20
                except Exception as e:
                    # 异常处理，设置低分数
                    result['liveness_score'] = 0.1
            
            # 如果有特征点预测器，进行详细分析
            elif self.predictor is not None and face is not None:
                shape = self.predictor(gray, face)
                landmarks = np.array([(p.x, p.y) for p in shape.parts()])
                
                # 提取眼睛关键点 (左眼: 36-41, 右眼: 42-47)
                left_eye = landmarks[36:42]
                right_eye = landmarks[42:48]
                
                # 计算眼睛宽高比
                left_ear = self.get_eye_aspect_ratio(left_eye)
                right_ear = self.get_eye_aspect_ratio(right_eye)
                avg_ear = (left_ear + right_ear) / 2.0
                
                self.eye_aspect_ratio_history.append(avg_ear)
                
                # 检测眨眼
                if avg_ear < self.EYE_AR_THRESH:
                    self.consecutive_frames += 1
                else:
                    if self.consecutive_frames >= self.EYE_AR_CONSEC_FRAMES:
                        self.blink_count += 1
                    self.consecutive_frames = 0
                
                # 提取嘴部关键点 (48-67)
                mouth = landmarks[48:68]
                mouth_ar = self.get_mouth_aspect_ratio(mouth)
                self.mouth_aspect_ratio_history.append(mouth_ar)
                
                mouth_open = mouth_ar > 0.5
                result['mouth_open'] = mouth_open
                result['blinks'] = self.blink_count
                
                # 计算活体分数
                # 综合考虑：眼睛运动、嘴巴运动、面部运动
                blink_score = min(self.blink_count / 3.0, 1.0)  # 最多计3次眨眼
                motion_score = min(motion_distance / 50.0, 1.0) if has_motion else 0
                variation_score = self._calculate_variation_score()
                liveness_score = (blink_score * 0.4 + motion_score * 0.3 + variation_score * 0.3)
                result['liveness_score'] = float(liveness_score)
            else:
                # 无特征点预测器：基于眼睛亮度变化与运动
                if EYE_CASCADE is not None and bbox is not None:
                    x = int(bbox['x']); y = int(bbox['y']); rw = int(bbox['w']); rh = int(bbox['h'])
                    face_roi = gray[max(0, y):min(h, y+rh), max(0, x):min(w, x+rw)]
                    eyes = EYE_CASCADE.detectMultiScale(face_roi, scaleFactor=1.1, minNeighbors=5, minSize=(15, 15))
                    brightness_std = float(np.std(face_roi)) if face_roi.size > 0 else 0.0
                    activity = brightness_std / 100.0
                    motion_score = min(motion_distance / 50.0, 1.0) if has_motion else 0.0
                    result['liveness_score'] = float(min(activity * 0.5 + motion_score * 0.5, 1.0))
                    result['mouth_open'] = brightness_std > 20
                else:
                    result['liveness_score'] = float(min(motion_distance / 50.0, 1.0) if has_motion else 0.2)
            
            return result
            
        except Exception as e:
            return {
                'blinks': self.blink_count,
                'mouth_open': False,
                'motion': 0,
                'has_motion': False,
                'liveness_score': 0.5,
                'error': str(e)
            }
    
    def _calculate_variation_score(self) -> float:
        """计算特征变化分数"""
        if len(self.eye_aspect_ratio_history) < 3:
            return 0.0
        
        # 计算眼睛宽高比的变化
        eye_std = np.std(list(self.eye_aspect_ratio_history))
        mouth_std = np.std(list(self.mouth_aspect_ratio_history)) if self.mouth_aspect_ratio_history else 0
        
        # 变化越大说明越活跃
        variation = eye_std + mouth_std
        return min(variation * 10, 1.0)  # 归一化到 0-1
    
    def reset(self):
        """重置检测器状态"""
        self.eye_aspect_ratio_history.clear()
        self.mouth_aspect_ratio_history.clear()
        self.face_motion_history.clear()
        self.blink_count = 0
        self.consecutive_frames = 0
        self.prev_face_center = None


# 全局实例
liveness_detector = LivenessDetector()

