from django.utils import timezone
from rest_framework import status

def recognize_user_by_face(face_image, threshold: float = 0.45):
    from face.utils import face_service
    from face.models import FaceData, ContentStorage
    if not face_image:
        return False, {'error': '请提供人脸图片', 'status': status.HTTP_400_BAD_REQUEST}
    if not face_service.is_available():
        return False, {'error': '人脸识别服务不可用，请使用密码登录', 'status': status.HTTP_503_SERVICE_UNAVAILABLE}
    image = face_service.load_image_from_file(face_image)
    if image is None:
        return False, {'error': '无法加载图片，请重试', 'status': status.HTTP_400_BAD_REQUEST}
    face_locations = face_service.detect_faces(image)
    if not face_locations:
        return False, {'error': '未检测到人脸，请确保面部清晰可见', 'status': status.HTTP_400_BAD_REQUEST}
    if len(face_locations) > 1:
        return False, {'error': f'检测到 {len(face_locations)} 个人脸，请确保只有一个人脸', 'status': status.HTTP_400_BAD_REQUEST}
    all_faces = FaceData.objects.filter(is_primary=True).select_related('user')
    if not all_faces.exists():
        return False, {'error': '暂无已注册的人脸，请先注册或使用密码登录', 'status': status.HTTP_404_NOT_FOUND}
    known_encodings = []
    for face in all_faces:
        if face.face_encoding:
            try:
                encoding_storage = ContentStorage.objects.get(id=int(face.face_encoding), content_type='face_encoding')
                if encoding_storage.content:
                    known_encodings.append({'id': face.id, 'user_id': face.user.id, 'username': face.user.username, 'encoding': encoding_storage.content})
            except (ContentStorage.DoesNotExist, ValueError):
                continue
    match = face_service.find_matching_face(image, known_encodings, threshold)
    if not match:
        return False, {'error': '人脸识别失败，未找到匹配的用户', 'status': status.HTTP_401_UNAUTHORIZED}
    face_data = FaceData.objects.get(id=match['id'])
    face_data.last_verified = timezone.now()
    face_data.save()
    user = face_data.user
    if not user.is_active:
        return False, {'error': '该账户已被禁用', 'status': status.HTTP_403_FORBIDDEN}
    user.last_login = timezone.now()
    user.save(update_fields=['last_login'])
    return True, {'user': user, 'similarity': match['similarity']}

