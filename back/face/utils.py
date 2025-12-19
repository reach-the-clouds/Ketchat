"""
人脸识别服务工具类
"""
import numpy as np
from typing import Optional, List, Dict, Any

try:
    import face_recognition
    FACE_RECOGNITION_AVAILABLE = True
except ImportError:
    FACE_RECOGNITION_AVAILABLE = False


class FaceRecognitionService:
    """人脸识别服务"""
    
    def __init__(self):
        self.available = FACE_RECOGNITION_AVAILABLE
    
    def is_available(self) -> bool:
        """检查人脸识别功能是否可用"""
        return self.available
    
    def load_image_from_file(self, image_file) -> Optional[np.ndarray]:
        """
        从上传的文件加载图片
        
        Args:
            image_file: Django UploadedFile 对象
            
        Returns:
            numpy数组格式的图片，如果失败返回None
        """
        if not self.available:
            return None
        
        try:
            # 将文件内容读取为numpy数组，并处理EXIF方向
            import PIL.Image
            import PIL.ImageOps
            import io
            
            image_data = image_file.read()
            image = PIL.Image.open(io.BytesIO(image_data))
            
            # 根据EXIF自动纠正方向（部分手机拍照需要旋转）
            try:
                image = PIL.ImageOps.exif_transpose(image)
            except Exception:
                pass
            
            # 转换为RGB（face_recognition需要RGB格式）
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            # 转换为numpy数组
            return np.array(image)
        except Exception:
            return None
    
    def detect_faces(self, image: np.ndarray) -> List[tuple]:
        """
        检测图片中的人脸位置
        
        Args:
            image: numpy数组格式的图片
            
        Returns:
            人脸位置列表 [(top, right, bottom, left), ...]
        """
        if not self.available:
            return []
        
        try:
            # 依次尝试多种检测配置：优先HOG，再回退CNN
            attempts = [
                ('hog', 0),
                ('hog', 1),
                ('hog', 2),
                ('hog', 3),
                ('cnn', 1),
                ('cnn', 2),
            ]

            for model, upsample in attempts:
                try:
                    face_locations = face_recognition.face_locations(
                        image,
                        number_of_times_to_upsample=upsample,
                        model=model
                    )
                    if face_locations:
                        return face_locations
                except Exception:
                    # 某些环境下CNN不可用，忽略异常继续回退
                    continue

            # 若仍未检测到，尝试对较小图进行放大后再次检测（覆盖远距/小人脸）
            try:
                h, w = image.shape[:2]
                if min(h, w) < 480:
                    from PIL import Image
                    scaled = Image.fromarray(image).resize((w * 2, h * 2), Image.BILINEAR)
                    scaled_np = np.array(scaled)
                    for model, upsample in [('hog', 1), ('hog', 2), ('cnn', 1)]:
                        try:
                            face_locations = face_recognition.face_locations(
                                scaled_np,
                                number_of_times_to_upsample=upsample,
                                model=model
                            )
                            if face_locations:
                                # 将放大后的坐标缩放回原始尺寸
                                scaled_back = []
                                for (top, right, bottom, left) in face_locations:
                                    scaled_back.append((top // 2, right // 2, bottom // 2, left // 2))
                                return scaled_back
                        except Exception:
                            continue
            except Exception:
                pass

            return []
        except Exception:
            return []
    
    def get_face_encoding(self, image: np.ndarray) -> Optional[np.ndarray]:
        """
        提取图片中人脸的特征向量（编码）
        
        Args:
            image: numpy数组格式的图片
        Returns:
            128维的人脸特征向量，如果失败返回None
        """
        if not self.available:
            return None
        
        try:
            # 先使用检测到的人脸位置提高编码成功率
            locations = self.detect_faces(image)
            if not locations:
                return None
            face_encodings = face_recognition.face_encodings(image, known_face_locations=locations)
            if len(face_encodings) > 0:
                return face_encodings[0]
            return None
        except Exception:
            return None

    def get_face_encodings(self, image: np.ndarray) -> List[np.ndarray]:
        if not self.available:
            return []
        try:
            locations = self.detect_faces(image)
            if not locations:
                return []
            encodings = face_recognition.face_encodings(image, known_face_locations=locations)
            return encodings or []
        except Exception:
            return []
    
    def compare_faces(
        self, 
        known_encoding: np.ndarray, 
        face_encoding: np.ndarray, 
        tolerance: float = 0.6
    ) -> bool:
        """
        比较两个人脸编码是否匹配
        
        Args:
            known_encoding: 已知的人脸编码
            face_encoding: 待比较的人脸编码
            tolerance: 容差值，越小越严格（默认0.6）
            
        Returns:
            True表示匹配，False表示不匹配
        """
        if not self.available:
            return False
        
        try:
            results = face_recognition.compare_faces([known_encoding], face_encoding, tolerance=tolerance)
            return results[0] if results else False
        except Exception:
            return False
    
    def face_distance(self, known_encoding: np.ndarray, face_encoding: np.ndarray) -> float:
        """
        计算两个人脸编码之间的距离
        
        Args:
            known_encoding: 已知的人脸编码
            face_encoding: 待比较的人脸编码
            
        Returns:
            距离值，越小表示越相似
        """
        if not self.available:
            return 1.0
        
        try:
            distances = face_recognition.face_distance([known_encoding], face_encoding)
            return float(distances[0]) if len(distances) > 0 else 1.0
        except Exception:
            return 1.0
    
    def encoding_to_string(self, encoding: np.ndarray) -> str:
        """
        将numpy数组编码转换为字符串（用于存储到数据库）
        
        Args:
            encoding: numpy数组格式的人脸编码
            
        Returns:
            逗号分隔的字符串
        """
        return ','.join(str(x) for x in encoding)
    
    def string_to_encoding(self, encoding_str: str) -> np.ndarray:
        """
        将字符串转换回numpy数组编码
        
        Args:
            encoding_str: 逗号分隔的字符串
            
        Returns:
            numpy数组格式的人脸编码
        """
        # 支持内容存储引用：当传入的是纯数字ID时，从ContentStorage加载真实编码
        try:
            ref = (encoding_str or '').strip()
            if ref.isdigit():
                try:
                    from .models import ContentStorage
                    cs = ContentStorage.objects.filter(id=int(ref)).first()
                    if cs and cs.content:
                        encoding_str = cs.content
                except Exception:
                    pass
        except Exception:
            pass
        return np.array([float(x) for x in encoding_str.split(',') if x])
    
    def find_matching_face(
        self, 
        image: np.ndarray, 
        known_faces: List[Dict[str, Any]], 
        threshold: float = 0.6
    ) -> Optional[Dict[str, Any]]:
        """
        在已知人脸列表中查找匹配的人脸
        
        Args:
            image: 待识别的图片
            known_faces: 已知人脸列表，每个元素包含 'id', 'user_id', 'username', 'encoding'
            threshold: 识别阈值
            
        Returns:
            匹配的人脸信息（包含similarity和distance），如果没有匹配返回None
        """
        if not self.available:
            return None
        
        # 提取待识别图片的人脸编码
        face_encoding = self.get_face_encoding(image)
        if face_encoding is None:
            return None
        
        best_match = None
        best_distance = float('inf')
        
        for known_face in known_faces:
            try:
                # 将字符串编码转换为numpy数组
                known_encoding = self.string_to_encoding(known_face['encoding'])
                
                # 计算距离
                distance = self.face_distance(known_encoding, face_encoding)
                
                # 检查是否匹配（距离小于阈值）
                if distance < threshold and distance < best_distance:
                    best_distance = distance
                    best_match = {
                        'id': known_face['id'],
                        'user_id': known_face['user_id'],
                        'username': known_face['username'],
                        'distance': distance,
                        'similarity': 1 - distance
                    }
            except Exception:
                continue
        
        return best_match
    
    def compare_two_faces(self, image1: np.ndarray, image2: np.ndarray) -> Optional[Dict[str, Any]]:
        """
        比较两张图片中的人脸是否为同一人
        
        Args:
            image1: 第一张图片
            image2: 第二张图片
            
        Returns:
            包含比较结果的字典 {'is_same_person': bool, 'similarity': float, 'distance': float}
        """
        if not self.available:
            return None
        
        # 提取两张图片的人脸编码
        encoding1 = self.get_face_encoding(image1)
        encoding2 = self.get_face_encoding(image2)
        
        if encoding1 is None or encoding2 is None:
            return None
        
        # 计算距离和相似度
        distance = self.face_distance(encoding1, encoding2)
        similarity = 1 - distance
        is_same_person = distance < 0.6  # 默认阈值0.6
        
        return {
            'is_same_person': is_same_person,
            'similarity': float(similarity),
            'distance': float(distance)
        }


# 全局单例
face_service = FaceRecognitionService()


# 活体检测接口
def check_liveness(image_frames: list) -> dict:
    """
    检查多个连续帧中的活体特征
    
    Args:
        image_frames: 图像帧列表 (list of numpy arrays)
        
    Returns:
        {
            'is_alive': 是否为活体,
            'liveness_score': 活体分数 (0-1),
            'details': 详细信息
        }
    """
    from .liveness import liveness_detector
    
    if not image_frames:
        return {
            'is_alive': False,
            'liveness_score': 0,
            'details': {'error': '没有提供图像'}
        }
    
    if not liveness_detector.is_available():
        # 如果模块不可用，拒绝验证（要求安装依赖）
        return {
            'is_alive': False,  # 严格模式：模块不可用时拒绝
            'liveness_score': 0,
            'details': {'error': '活体检测模块不可用，请安装必需的依赖包: pip install opencv-python dlib'}
        }
    
    liveness_detector.reset()
    
    # 分析每一帧
    for frame in image_frames:
        liveness_detector.analyze_frame(frame)
    
    # 获取最终结果
    result = liveness_detector.analyze_frame(image_frames[-1]) if image_frames else {}
    
    # 判断是否为活体
    liveness_score = result.get('liveness_score', 0)
    blinks = result.get('blinks', 0)
    has_motion = result.get('has_motion', False)
    mouth_open = result.get('mouth_open', False)
    
    # 活体判断标准 - 对单张图片采用严格标准
    # 防止用户用照片晃动来欺骗系统
    # 要求必须有真实的眼睛活动（亮度变化表示眼睛开闭）或表情
    if len(image_frames) == 1:
        # 单张图片模式：要求活体分数 > 0.4（表示检测到眼睛亮度变化）
        # 或者嘴巴张开（真实表情）
        is_alive = liveness_score > 0.4 or mouth_open
    else:
        # 多帧模式：可以检测到眨眼、运动等
        is_alive = liveness_score > 0.3 and (
            blinks >= 1 or  # 眨眼
            has_motion  # 面部运动
        )
    
    return {
        'is_alive': is_alive,
        'liveness_score': float(liveness_score),
        'details': {
            'blinks': blinks,
            'mouth_open': result.get('mouth_open', False),
            'motion': result.get('motion', 0),
            'has_motion': has_motion,
            'message': '检测到活体' if is_alive else '未检测到活体特征'
        }
    }