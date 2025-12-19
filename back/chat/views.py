from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser
from django.db.models import Q, Max, Prefetch, F
from django.utils import timezone
from django.db import transaction
from django.conf import settings
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock
import logging
import os
from django.http import HttpResponse
from django.db import IntegrityError
import time
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from face.models import ContentStorage
from .models import Conversation, ConversationParticipant, Message, MessageRead
from .serializers import (
    ConversationSerializer, 
    ConversationCreateSerializer,
    MessageSerializer, 
    MessageCreateSerializer,
    ConversationParticipantSerializer,
    MessageReadSerializer
)

logger = logging.getLogger(__name__)

# 创建线程池执行器（最多5个工作线程）
thread_pool = ThreadPoolExecutor(max_workers=5, thread_name_prefix='chat_worker')
update_lock = Lock()


class ConversationViewSet(viewsets.ModelViewSet):
    """会话视图集"""
    serializer_class = ConversationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """获取当前用户的所有会话"""
        return Conversation.objects.filter(
            participants__user=self.request.user,
            participants__is_deleted=False
        ).prefetch_related(
            'participants__user__profile',
            'messages'
        ).distinct().order_by('-last_message_at', '-updated_at')

    def create(self, request, *args, **kwargs):
        """创建新会话"""
        serializer = ConversationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        participant_ids = serializer.validated_data['participant_ids']
        conversation_type = serializer.validated_data.get('conversation_type', 'normal')
        
        # 将当前用户添加到参与者列表
        if request.user.id not in participant_ids:
            participant_ids.append(request.user.id)
        
        # 检查是否已存在相同参与者的会话（仅针对双人会话）
        if len(participant_ids) == 2:
            existing_conversation = self._find_existing_conversation(participant_ids)
            if existing_conversation:
                response_serializer = ConversationSerializer(
                    existing_conversation, 
                    context={'request': request}
                )
                return Response(response_serializer.data, status=status.HTTP_200_OK)
        
        # 创建新会话
        conversation = Conversation.objects.create(conversation_type=conversation_type)
        
        # 添加参与者
        from users.models import User
        users = User.objects.filter(id__in=participant_ids)
        for user in users:
            ConversationParticipant.objects.create(
                conversation=conversation,
                user=user
            )
        
        response_serializer = ConversationSerializer(conversation, context={'request': request})
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)

    def _find_existing_conversation(self, participant_ids):
        """查找已存在的双人会话"""
        conversations = Conversation.objects.annotate(
            participant_count=Max('participants__id')
        ).filter(
            participants__user_id__in=participant_ids
        ).distinct()
        
        for conv in conversations:
            conv_participant_ids = set(
                conv.participants.filter(is_deleted=False).values_list('user_id', flat=True)
            )
            if conv_participant_ids == set(participant_ids):
                return conv
        return None

    @action(detail=True, methods=['post'])
    def mark_as_read(self, request, pk=None):
        """标记会话为已读（多线程优化版本）"""
        conversation = self.get_object()
        participant = conversation.participants.filter(user=request.user).first()
        
        if not participant:
            return Response(
                {'error': '您不是该会话的参与者'}, 
                status=status.HTTP_403_FORBIDDEN
            )
        
        try:
            with transaction.atomic():
                # 更新未读计数
                participant.unread_count = 0
                participant.last_read_at = timezone.now()
                participant.save()
                
                # 批量获取未读消息
                unread_messages = conversation.messages.exclude(
                    read_receipts__user=request.user
                ).only('id')
                
                # 使用bulk_create批量创建已读记录（性能更好）
                read_receipts_to_create = [
                    MessageRead(message=message, user=request.user)
                    for message in unread_messages
                ]
                
                if read_receipts_to_create:
                    MessageRead.objects.bulk_create(
                        read_receipts_to_create, 
                        ignore_conflicts=True  # 忽略已存在的记录
                    )
                    logger.info(f"User {request.user.id} marked {len(read_receipts_to_create)} messages as read in conversation {conversation.id}")
            
            return Response({'status': 'success'}, status=status.HTTP_200_OK)
        
        except Exception as e:
            logger.error(f"Error marking conversation {pk} as read: {str(e)}")
            return Response(
                {'error': '标记已读失败'}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=['delete'])
    def leave_conversation(self, request, pk=None):
        """离开会话"""
        conversation = self.get_object()
        participant = conversation.participants.filter(user=request.user).first()

        if not participant:
            return Response(
                {'error': '您不是该会话的参与者'},
                status=status.HTTP_403_FORBIDDEN
            )

        participant.is_deleted = True
        participant.save()

        participant_count = conversation.participants.count()

        if participant_count == 2:
            self._hard_delete_conversation_with_files(conversation)
            return Response({'status': 'success'}, status=status.HTTP_200_OK)

        has_active_participants = conversation.participants.filter(is_deleted=False).exists()
        if not has_active_participants:
            self._hard_delete_conversation_with_files(conversation)

        return Response({'status': 'success'}, status=status.HTTP_200_OK)

    def _hard_delete_conversation_with_files(self, conversation):
        # 收集参与者ID用于广播
        participant_ids = list(conversation.participants.values_list('user_id', flat=True))
        try:
            ContentStorage.objects.filter(
                reference_table='conversations',
                reference_id=conversation.id,
                content_type__startswith='chat_'
            ).delete()
        except Exception:
            pass
        try:
            conversation.delete()
        except Exception:
            pass
        # 广播会话删除事件
        try:
            layer = get_channel_layer()
            data = {'type': 'conversation_deleted', 'conversation_id': conversation.id}
            for uid in participant_ids:
                async_to_sync(layer.group_send)(f'chat_user_{uid}', data)
        except Exception:
            pass


class MessageViewSet(viewsets.ModelViewSet):
    """消息视图集"""
    serializer_class = MessageSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """获取消息列表 / 明细操作的基础查询集"""

        # 明细动作（单条消息）：需要根据 pk 获取消息
        # 此时不依赖 conversation_id 查询参数，而是基于当前用户参与的会话做权限过滤
        if getattr(self, 'action', None) in ['retrieve', 'destroy', 'recall', 'mark_as_read']:
            return Message.objects.filter(
                conversation__participants__user=self.request.user,
                conversation__participants__is_deleted=False
            ).select_related('sender', 'sender__profile').prefetch_related(
                'read_receipts__user'
            ).distinct()

        # 列表动作：按会话加载消息
        conversation_id = self.request.query_params.get('conversation_id')

        if conversation_id:
            # 验证用户是否为该会话的参与者
            try:
                conversation = Conversation.objects.get(id=conversation_id)
                if not conversation.participants.filter(
                    user=self.request.user,
                    is_deleted=False
                ).exists():
                    return Message.objects.none()
            except Conversation.DoesNotExist:
                return Message.objects.none()

            return Message.objects.filter(
                conversation_id=conversation_id
            ).select_related('sender', 'sender__profile').prefetch_related(
                'read_receipts__user'
            ).order_by('created_at')

        return Message.objects.none()

    def _update_participant_unread_count(self, participant_id):
        """更新单个参与者的未读计数（在独立线程中执行）"""
        try:
            ConversationParticipant.objects.filter(id=participant_id).update(
                unread_count=F('unread_count') + 1
            )
            return True
        except Exception as e:
            logger.error(f"Error updating participant {participant_id} unread count: {str(e)}")
            return False

    def create(self, request, *args, **kwargs):
        """发送消息"""
        serializer = MessageCreateSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        
        try:
            with transaction.atomic():
                message = serializer.save(sender=request.user)
                conversation = message.conversation
                conversation.last_message_at = message.created_at
                conversation.save()
                MessageRead.objects.create(message=message, user=request.user)

            response_serializer = MessageSerializer(message, context={'request': request})
            message_data = response_serializer.data

            try:
                channel_layer = get_channel_layer()
                user_ids = list(conversation.participants.filter(is_deleted=False).values_list('user_id', flat=True))
                for uid in user_ids:
                    async_to_sync(channel_layer.group_send)(
                        f'chat_user_{uid}',
                        {
                            'type': 'new_message',
                            'message': message_data,
                        }
                    )
            except Exception as e:
                logger.error(f"Broadcast new message failed: {str(e)}")

            other_ids = list(conversation.participants.exclude(user=request.user).filter(is_deleted=False).values_list('id', flat=True))
            if other_ids:
                ConversationParticipant.objects.filter(id__in=other_ids).update(unread_count=F('unread_count') + 1)

            return Response(message_data, status=status.HTTP_201_CREATED)
        
        except Exception as e:
            logger.error(f"Error creating message: {str(e)}")
            return Response({'error': '发送失败'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['post'])
    def recall(self, request, pk=None):
        """撤回消息"""
        try:
            message = self.get_object()
        except Exception:
            # 消息不存在或已被删除
            return Response(
                {'error': '消息不存在或已被删除，无法撤回'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # 只能撤回自己的消息
        if message.sender != request.user:
            return Response(
                {'error': '您只能撤回自己的消息'}, 
                status=status.HTTP_403_FORBIDDEN
            )

        message.is_recalled = True
        message.content = '[消息已撤回]'
        message.save()
        try:
            serializer = MessageSerializer(message, context={'request': request})
            data = serializer.data
            layer = get_channel_layer()
            user_ids = list(message.conversation.participants.filter(is_deleted=False).values_list('user_id', flat=True))
            for uid in user_ids:
                async_to_sync(layer.group_send)(
                    f'chat_user_{uid}',
                    {
                        'type': 'message_recalled',
                        'message': data,
                    }
                )
        except Exception as e:
            logger.error(f"Broadcast recall failed: {str(e)}")
        return Response({'status': 'success'}, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def mark_as_read(self, request, pk=None):
        """标记单条消息为已读（优化版本）"""
        message = self.get_object()
        
        # 验证用户是否为会话参与者
        if not message.conversation.participants.filter(
            user=request.user, 
            is_deleted=False
        ).exists():
            return Response(
                {'error': '您不是该会话的参与者'}, 
                status=status.HTTP_403_FORBIDDEN
            )
        
        try:
            with transaction.atomic():
                # 创建已读记录
                read_receipt, created = MessageRead.objects.get_or_create(
                    message=message,
                    user=request.user
                )
                
                if created:
                    # 使用F表达式原子更新未读计数（避免竞态条件）
                    updated = message.conversation.participants.filter(
                        user=request.user,
                        unread_count__gt=0
                    ).update(unread_count=F('unread_count') - 1)
                    
                    if updated:
                        logger.info(f"User {request.user.id} marked message {message.id} as read")
            
            return Response({'status': 'success'}, status=status.HTTP_200_OK)
        
        except Exception as e:
            logger.error(f"Error marking message {pk} as read: {str(e)}")
            return Response(
                {'error': '标记已读失败'}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def destroy(self, request, *args, **kwargs):
        """删除消息（只能删除自己的消息）"""
        try:
            message = self.get_object()
        except Exception:
            # 消息不存在或已被删除，视为删除成功（幂等操作）
            return Response({'status': 'success'}, status=status.HTTP_200_OK)

        # 只能删除自己的消息
        if message.sender != request.user:
            return Response(
                {'error': '您只能删除自己的消息'}, 
                status=status.HTTP_403_FORBIDDEN
            )

        # 删除消息
        message.delete()
        
        return Response({'status': 'success'}, status=status.HTTP_200_OK)


class ChatFileUploadView(APIView):
    """聊天文件上传接口：保存文件并返回 URL，不直接创建消息"""
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        file_obj = request.FILES.get('file')
        conversation_id = request.data.get('conversation_id')

        if not file_obj or not conversation_id:
            return Response(
                {'error': '缺少必要参数：file 或 conversation_id'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            conversation = Conversation.objects.get(id=conversation_id)
        except Conversation.DoesNotExist:
            return Response({'error': '会话不存在'}, status=status.HTTP_404_NOT_FOUND)

        # 验证当前用户是否为会话参与者
        if not conversation.participants.filter(user=request.user, is_deleted=False).exists():
            return Response({'error': '您不是该会话的参与者'}, status=status.HTTP_403_FORBIDDEN)

        # 读取文件二进制内容
        file_binary = file_obj.read()

        # 根据 MIME 类型区分图片与普通文件
        if file_obj.content_type and file_obj.content_type.startswith('image/'):
            base_type = 'chat_image'
            file_type = 'image'
        else:
            base_type = 'chat_file'
            file_type = 'file'

        # 避免 content_storage 的唯一约束冲突：
        # 使用带时间戳后缀的 content_type，保持 reference_id=conversation.id 便于权限校验
        suffix = int(time.time() * 1000) % 1000000
        storage_content_type = f"{base_type}_{suffix}"

        try:
            storage = ContentStorage.objects.create(
                content_type=storage_content_type,
                reference_table='conversations',
                reference_id=conversation.id,
                content=file_obj.name,  # 原始文件名
                binary_content=file_binary,
                file_size=file_obj.size,
                mime_type=file_obj.content_type,
            )
        except IntegrityError:
            # 极少数情况下后缀冲突，重试一次
            suffix = (suffix + 1) % 1000000
            storage_content_type = f"{base_type}_{suffix}"
            storage = ContentStorage.objects.create(
                content_type=storage_content_type,
                reference_table='conversations',
                reference_id=conversation.id,
                content=file_obj.name,
                binary_content=file_binary,
                file_size=file_obj.size,
                mime_type=file_obj.content_type,
            )

        # 生成文件访问 URL（通过新的下载接口按 ID 读取二进制）
        file_url = f"/api/chat/file/{storage.id}/"

        return Response(
            {
                'url': file_url,
                'storage_id': storage.id,
                'filename': file_obj.name,
                'content_type': file_obj.content_type,
                'size': file_obj.size,
                'file_type': file_type,
            },
            status=status.HTTP_201_CREATED
        )


class ChatFileDownloadView(APIView):
    """聊天文件下载接口：从数据库读取二进制并返回文件流（支持token查询参数）"""
    permission_classes = []

    def get(self, request, storage_id: int):
        # 认证：优先使用DRF默认，若未认证则从查询参数token进行JWT认证
        try:
            user = request.user
            if not getattr(user, 'is_authenticated', False):
                token = request.query_params.get('token')
                if token:
                    from rest_framework_simplejwt.authentication import JWTAuthentication
                    validated = JWTAuthentication().get_validated_token(token)
                    user = JWTAuthentication().get_user(validated)
                    request.user = user
        except Exception:
            pass
        if not getattr(request.user, 'is_authenticated', False):
            return Response({'error': '未认证'}, status=status.HTTP_401_UNAUTHORIZED)
        try:
            storage = ContentStorage.objects.get(id=storage_id)
        except ContentStorage.DoesNotExist:
            return Response({'error': '文件不存在'}, status=status.HTTP_404_NOT_FOUND)

        # 权限校验：仅允许会话参与者下载
        if storage.reference_table == 'conversations' and storage.reference_id:
            is_participant = ConversationParticipant.objects.filter(
                conversation_id=storage.reference_id,
                user=request.user,
                is_deleted=False
            ).exists()
            if not is_participant:
                return Response({'error': '您不是该会话的参与者'}, status=status.HTTP_403_FORBIDDEN)

        if not storage.binary_content:
            return Response({'error': '文件内容为空'}, status=status.HTTP_404_NOT_FOUND)

        # 默认使用存储的 MIME 类型，没有则回退为 application/octet-stream
        mime_type = storage.mime_type or 'application/octet-stream'
        filename = storage.content or f'file_{storage_id}'

        response = HttpResponse(storage.binary_content, content_type=mime_type)
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response


class ChatFileListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        conversation_id = request.query_params.get('conversation_id')
        if not conversation_id:
            return Response({'error': '缺少会话ID'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            conversation = Conversation.objects.get(id=conversation_id)
        except Conversation.DoesNotExist:
            return Response({'error': '会话不存在'}, status=status.HTTP_404_NOT_FOUND)

        if not ConversationParticipant.objects.filter(
            conversation_id=conversation.id,
            user=request.user,
            is_deleted=False
        ).exists():
            return Response({'error': '您不是该会话的参与者'}, status=status.HTTP_403_FORBIDDEN)

        items = ContentStorage.objects.filter(
            reference_table='conversations',
            reference_id=conversation.id,
            content_type__startswith='chat_'
        ).order_by('-created_at')

        data = [
            {
                'id': s.id,
                'filename': s.content or f'file_{s.id}',
                'mime_type': s.mime_type,
                'size': s.file_size,
                'created_at': s.created_at,
                'url': f"/api/chat/file/{s.id}/",
            }
            for s in items
        ]

        return Response({'results': data}, status=status.HTTP_200_OK)

class ChannelsHealthView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        layer = get_channel_layer()
        backend = layer.__class__.__name__
        using_redis = layer.__class__.__module__.startswith('channels_redis')
        connected = False
        error = None
        try:
            ch = async_to_sync(layer.new_channel)()
            async_to_sync(layer.send)(ch, {'type': 'health'})
            connected = True
        except Exception as e:
            error = str(e)
        return Response({
            'backend': backend,
            'using_redis': using_redis,
            'connected': connected,
            'error': error,
        }, status=status.HTTP_200_OK if connected else status.HTTP_503_SERVICE_UNAVAILABLE)
