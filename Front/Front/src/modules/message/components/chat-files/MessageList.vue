<template>
  <div class="messages-list">
    <MessageBubble
      v-for="message in messages"
      :key="message.id"
      :message="message"
      :isMine="message.sender.id === currentUserId"
      @recall="$emit('recall', message.id)"
      @delete="$emit('delete', message.id)"
    />
    <div v-if="otherUserTyping" class="typing-indicator">
      <span></span>
      <span></span>
      <span></span>
      <span class="typing-text">{{ typingText }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import MessageBubble from '@/modules/message/components/MessageBubble.vue'
import type { Message } from '@/api/message'

const props = defineProps<{ messages: Message[]; currentUserId: number; otherUserTyping: boolean; typingText: string }>()
defineEmits<{ recall: [number]; delete: [number] }>()
</script>

<style scoped>
.messages-list { display: flex; flex-direction: column; min-height: 100%; }
.typing-indicator { display: flex; align-items: center; gap: 4px; padding: 8px 12px; margin: 8px 0; }
.typing-indicator span { width: 8px; height: 8px; background: #909399; border-radius: 50%; animation: typing 1.4s infinite; }
.typing-indicator span:nth-child(2) { animation-delay: 0.2s; }
.typing-indicator span:nth-child(3) { animation-delay: 0.4s; }
.typing-text { margin-left: 8px; font-size: 12px; color: #909399; }
@keyframes typing { 0%, 60%, 100% { transform: translateY(0); opacity: 0.7; } 30% { transform: translateY(-10px); opacity: 1; } }
</style>

