/**
 * 消息模块API - 匹配后端 DRF ViewSet
 */
import { request } from '@/utils/request'

// ===== 类型定义 =====

export interface User {
  id: number
  username: string
  email?: string
  phone?: string
  role?: string
  is_active?: boolean
  date_joined?: string
  profile?: {
    id: number
    nickname?: string
    gender?: string
    avatar_url?: string
    bio?: string
    birthday?: string
    location?: string
  }
}

export interface MessageRead {
  id: number
  message: number
  user: User
  read_at: string
}

export interface Message {
  id: number
  conversation: number
  sender: User
  content: string
  message_type: 'text' | 'image' | 'file' | 'system'
  media_url?: string
  is_recalled: boolean
  created_at: string
  read_receipts?: MessageRead[]
  is_read?: boolean
}

export interface ConversationParticipant {
  id: number
  conversation: number
  user: User
  unread_count: number
  last_read_at?: string
  joined_at: string
  is_deleted: boolean
}

export interface Conversation {
  id: number
  created_at: string
  updated_at: string
  conversation_type: 'normal' | 'private'
  last_message_at?: string
  participants: ConversationParticipant[]
  last_message?: Message
  unread_count?: number
}

// ===== API 函数 =====

/**
 * 获取会话列表
 */
export const getConversations = async () => {
  const response: any = await request('/chat/conversations/', {
    method: 'GET'
  })
  // 处理可能的分页格式
  return Array.isArray(response) ? response : (response.results || [])
}

/**
 * 创建新会话
 */
export const createConversation = (params: {
  participantIds: number[]
  conversationType?: 'normal' | 'private'
}) => {
  return request<Conversation>('/chat/conversations/', {
    method: 'POST',
    data: {
      participant_ids: params.participantIds,
      conversation_type: params.conversationType || 'normal'
    }
  })
}

/**
 * 获取会话详情
 */
export const getConversation = (conversationId: number) => {
  return request<Conversation>(`/chat/conversations/${conversationId}/`, {
    method: 'GET'
  })
}

/**
 * 标记会话为已读
 */
export const markConversationAsRead = (conversationId: number) => {
  return request(`/chat/conversations/${conversationId}/mark_as_read/`, {
    method: 'POST'
  })
}

/**
 * 离开会话（软删除）
 */
export const leaveConversation = (conversationId: number) => {
  return request(`/chat/conversations/${conversationId}/leave_conversation/`, {
    method: 'DELETE'
  })
}

/**
 * 获取会话中的消息
 */
export const getMessages = async (conversationId: number) => {
  const response: any = await request('/chat/messages/', {
    method: 'GET',
    params: { conversation_id: conversationId, page_size: 200 }
  })
  // 处理可能的分页格式
  return Array.isArray(response) ? response : (response.results || [])
}

/**
 * 发送消息
 */
export const sendMessage = (data: {
  conversation: number
  content: string
  message_type?: 'text' | 'image' | 'file' | 'system'
  media_url?: string
}) => {
  return request<Message>('/chat/messages/', {
    method: 'POST',
    data: {
      conversation: data.conversation,
      content: data.content,
      message_type: data.message_type || 'text',
      media_url: data.media_url
    }
  })
}

/**
 * 上传聊天文件（图片/普通文件）
 */
export const uploadChatFile = (params: {
  conversationId: number
  file: File
}) => {
  const formData = new FormData()
  formData.append('file', params.file)
  formData.append('conversation_id', String(params.conversationId))

  return request<{ url: string; filename: string; content_type: string; size: number }>(
    '/chat/upload/',
    {
      method: 'POST',
      body: formData,
      headers: {}
    }
  )
}

/**
 * 撤回消息
 */
export const recallMessage = (messageId: number) => {
  return request(`/chat/messages/${messageId}/recall/`, {
    method: 'POST'
  })
}

/**
 * 标记单条消息为已读
 */
export const markMessageAsRead = (messageId: number) => {
  return request(`/chat/messages/${messageId}/mark_as_read/`, {
    method: 'POST'
  })
}

/**
 * 删除消息（只能删除自己的消息）
 */
export const deleteMessage = (messageId: number) => {
  return request(`/chat/messages/${messageId}/`, {
    method: 'DELETE'
  })
}

/**
 * 删除会话（只删除当前用户的会话记录）
 */
export const deleteConversation = (conversationId: number) => {
  return request(`/chat/conversations/${conversationId}/leave_conversation/`, {
    method: 'DELETE'
  })
}

/**
 * 获取未读消息总数
 */
export const getUnreadCount = async () => {
  const response: any = await request('/chat/conversations/', {
    method: 'GET'
  })
  // 处理可能的分页格式
  const conversations = Array.isArray(response) ? response : (response.results || [])
  const total = conversations.reduce((sum: number, conv: Conversation) => sum + (conv.unread_count || 0), 0)
  return { total_unread: total }
}

// ===== WebSocket 相关 =====

/**
 * 创建聊天 WebSocket 连接
 */
export const createChatWebSocket = (onMessage: (data: any) => void, onError?: (error: any) => void) => {
  const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  const wsHost = import.meta.env.VITE_WS_HOST || window.location.host
  const buildUrl = () => {
    const token = localStorage.getItem('access_token') || ''
    return `${wsProtocol}//${wsHost}/ws/chat/?token=${token}`
  }
  const connect = () => new WebSocket(buildUrl())
  // 如果没有token，优先尝试刷新，否则不连接并抛错
  const initialToken = localStorage.getItem('access_token')
  if (!initialToken) {
    const refresh = localStorage.getItem('refresh_token')
    if (!refresh) {
      onError && onError(new Error('未登录，无法建立实时连接'))
      return connect() // 返回一个会失败的WS，外层会处理close，不做无限重连
    }
  }
  let ws = connect()
  ws.onopen = () => {}
  ws.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data)
      onMessage(data)
    } catch (error) {}
  }
  ws.onerror = async (error) => {
    if (onError) onError(error)
  }
  ws.onclose = async (event) => {
    if (event.code === 4001) {
      try {
        const resp = await fetch(`/api/users/token/refresh/`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ refresh: localStorage.getItem('refresh_token') })
        })
        if (resp.ok) {
          const data = await resp.json()
          if (data?.access) localStorage.setItem('access_token', data.access)
          else { throw new Error('refresh failed') }
        }
        else { throw new Error('refresh http error') }
      } catch {}
    }
    const hasToken = !!localStorage.getItem('access_token')
    if (!hasToken) {
      onError && onError(new Error('认证失效，已退出实时连接'))
      return
    }
    setTimeout(() => {
      ws = connect()
      ws.onmessage = (e) => {
        try { onMessage(JSON.parse(e.data)) } catch {}
      }
      ws.onerror = (err) => { if (onError) onError(err) }
    }, 1000)
  }
  return ws
}

/**
 * 通过 WebSocket 发送消息
 */
export const sendMessageViaWebSocket = (ws: WebSocket, data: {
  conversation_id: number
  content: string
  message_type?: 'text' | 'image' | 'file' | 'system'
  media_url?: string
}) => {
  if (ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify({
      type: 'send_message',
      ...data
    }))
  } else {
    throw new Error('WebSocket is not connected')
  }
}

/**
 * 发送正在输入状态
 */
export const sendTypingStatus = (ws: WebSocket, conversationId: number, isTyping: boolean) => {
  if (ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify({
      type: 'typing',
      conversation_id: conversationId,
      is_typing: isTyping
    }))
  }
}

/**
 * 发送标记已读
 */
export const sendMarkReadViaWebSocket = (ws: WebSocket, conversationId: number, messageId?: number) => {
  if (ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify({
      type: 'mark_read',
      conversation_id: conversationId,
      message_id: messageId
    }))
  }
}

export const getConversationFiles = async (conversationId: number) => {
  const response: any = await request('/chat/files/', {
    method: 'GET',
    params: { conversation_id: conversationId }
  })
  return Array.isArray(response) ? response : (response.results || [])
}
