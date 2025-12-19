from rest_framework import serializers
from .models import Conversation, ConversationParticipant, Message, MessageRead
from users.serializers import UserSerializer


class MessageReadSerializer(serializers.ModelSerializer):
    """消息已读状态序列化器"""
    user = UserSerializer(read_only=True)

    class Meta:
        model = MessageRead
        fields = ['id', 'message', 'user', 'read_at']
        read_only_fields = ['id', 'read_at']


class MessageSerializer(serializers.ModelSerializer):
    """消息序列化器"""
    sender = UserSerializer(read_only=True)
    read_receipts = MessageReadSerializer(many=True, read_only=True)
    is_read = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = [
            'id', 'conversation', 'sender', 'content', 
            'message_type', 'media_url', 'is_recalled', 
            'created_at', 'read_receipts', 'is_read'
        ]
        read_only_fields = ['id', 'sender', 'created_at']

    def get_is_read(self, obj):
        """检查当前用户是否已读该消息"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.read_receipts.filter(user=request.user).exists()
        return False


class ConversationParticipantSerializer(serializers.ModelSerializer):
    """会话参与者序列化器"""
    user = UserSerializer(read_only=True)

    class Meta:
        model = ConversationParticipant
        fields = [
            'id', 'conversation', 'user', 'unread_count', 
            'last_read_at', 'joined_at', 'is_deleted'
        ]
        read_only_fields = ['id', 'joined_at']


class ConversationSerializer(serializers.ModelSerializer):
    """会话序列化器"""
    participants = ConversationParticipantSerializer(many=True, read_only=True)
    last_message = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = [
            'id', 'created_at', 'updated_at', 'conversation_type', 'last_message_at',
            'participants', 'last_message', 'unread_count'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'last_message_at']

    def get_last_message(self, obj):
        """获取最后一条消息"""
        last_message = obj.messages.filter(is_recalled=False).last()
        if last_message:
            return MessageSerializer(last_message, context=self.context).data
        return None

    def get_unread_count(self, obj):
        """获取当前用户在该会话中的未读消息数"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            participant = obj.participants.filter(user=request.user).first()
            if participant:
                return participant.unread_count
        return 0
class ConversationCreateSerializer(serializers.Serializer):
    """创建会话序列化器"""
    participant_ids = serializers.ListField(
        child=serializers.IntegerField(),
        min_length=1,
        help_text="参与者用户ID列表"
    )
    conversation_type = serializers.ChoiceField(
        choices=['normal', 'private'],
        default='normal',
        required=False,
        help_text="会话类型：normal普通 / private私密"
    )

    def validate_participant_ids(self, value):
        """验证参与者ID"""
        from users.models import User
        
        # 检查所有用户是否存在
        existing_users = User.objects.filter(id__in=value).count()
        if existing_users != len(value):
            raise serializers.ValidationError("部分用户不存在")
        return value
class MessageCreateSerializer(serializers.ModelSerializer):
    """创建消息序列化器"""
    class Meta:
        model = Message
        fields = ['conversation', 'content', 'message_type', 'media_url']
    def validate_conversation(self, value):
        """验证当前用户是否为会话参与者"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            if not value.participants.filter(user=request.user, is_deleted=False).exists():
                raise serializers.ValidationError("您不是该会话的参与者")
        return value

