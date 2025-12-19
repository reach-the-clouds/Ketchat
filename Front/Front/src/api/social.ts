import { request } from '@/utils/request'

// ==================== 动态相关 API ====================

/**
 * 获取动态列表
 */
export const getPosts = async () => {
  const response: any = await request('/social/posts/', {
    method: 'GET'
  })
  // 处理可能的分页格式
  return Array.isArray(response) ? response : (response.results || [])
}

/**
 * 创建动态
 */
export const createPost = (data: {
  content: string
  media_metadata_id?: number | null
  visibility: 'public' | 'friends' | 'private'
}) => {
  return request<Post>('/social/posts/', {
    method: 'POST',
    data
  })
}

/**
 * 获取单个动态
 */
export const getPost = (id: number) => {
  return request(`/social/posts/${id}/`, {
    method: 'GET'
  })
}

/**
 * 更新动态
 */
export const updatePost = (id: number, data: any) => {
  return request(`/social/posts/${id}/`, {
    method: 'PUT',
    data
  })
}

/**
 * 删除动态
 */
export const deletePost = (id: number) => {
  return request(`/social/posts/${id}/`, {
    method: 'DELETE'
  })
}

/**
 * 点赞动态
 */
export const likePost = (id: number) => {
  return request(`/social/posts/${id}/like/`, {
    method: 'POST'
  })
}

/**
 * 取消点赞
 */
export const unlikePost = (id: number) => {
  return request(`/social/posts/${id}/unlike/`, {
    method: 'POST'
  })
}

/**
 * 获取动态评论
 */
export const getPostComments = async (id: number) => {
  const response: any = await request(`/social/posts/${id}/comments/`, {
    method: 'GET'
  })
  // 处理可能的分页格式
  return Array.isArray(response) ? response : (response.results || [])
}

/**
 * 评论动态
 */
export const commentPost = (id: number, content: string, parent?: number | null) => {
  return request<Comment>(`/social/posts/${id}/comment/`, {
    method: 'POST',
    data: { 
      post: id,  // 添加 post 字段
      content, 
      parent 
    }
  })
}

/**
 * 获取我的动态
 */
export const getMyPosts = async () => {
  const response: any = await request('/social/posts/my_posts/', {
    method: 'GET'
  })
  // 处理可能的分页格式
  return Array.isArray(response) ? response : (response.results || [])
}

/**
 * 获取时间线（好友动态）
 */
export const getTimeline = async () => {
  const response: any = await request('/social/posts/timeline/', {
    method: 'GET'
  })
  // 处理可能的分页格式
  return Array.isArray(response) ? response : (response.results || [])
}

// ==================== 评论相关 API ====================

/**
 * 获取评论列表
 */
export const getComments = async () => {
  const response: any = await request('/social/comments/', {
    method: 'GET'
  })
  // 处理可能的分页格式
  return Array.isArray(response) ? response : (response.results || [])
}

/**
 * 创建评论
 */
export const createComment = (data: {
  post: number
  content: string
  parent?: number | null
}) => {
  return request('/social/comments/', {
    method: 'POST',
    data
  })
}

/**
 * 删除评论
 */
export const deleteComment = (id: number) => {
  return request(`/social/comments/${id}/`, {
    method: 'DELETE'
  })
}

/**
 * 获取评论的回复
 */
export const getCommentReplies = async (id: number) => {
  const response: any = await request(`/social/comments/${id}/replies/`, {
    method: 'GET'
  })
  // 处理可能的分页格式
  return Array.isArray(response) ? response : (response.results || [])
}

// ==================== 好友相关 API ====================

/**
 * 获取好友关系列表
 */
export const getFriendships = async () => {
  const response: any = await request('/social/friendships/', {
    method: 'GET'
  })
  // 处理可能的分页格式
  return Array.isArray(response) ? response : (response.results || [])
}

/**
 * 发送好友请求
 */
export const sendFriendRequest = (friendId: number) => {
  const form = new FormData()
  form.append('friend_id', String(friendId))
  return request('/social/friendships/send_request/', {
    method: 'POST',
    body: form,
    headers: {}
  })
}

export const sendFriendRequestWithFace = (friendId: number, faceImage: File, threshold = 0.6) => {
  const form = new FormData()
  form.append('friend_id', String(friendId))
  form.append('face_image', faceImage)
  form.append('threshold', String(threshold))
  return request('/social/friendships/send_request/', {
    method: 'POST',
    body: form,
    headers: {}
  })
}

/**
 * 接受好友请求
 */
export const acceptFriendRequest = (id: number) => {
  return request(`/social/friendships/${id}/accept/`, {
    method: 'POST'
  })
}

export const acceptFriendRequestWithFace = (id: number, faceImage: File, threshold = 0.6) => {
  const form = new FormData()
  form.append('face_image', faceImage)
  form.append('threshold', String(threshold))
  return request(`/social/friendships/${id}/accept/`, {
    method: 'POST',
    body: form,
    headers: {}
  })
}

/**
 * 拒绝好友请求
 */
export const rejectFriendRequest = (id: number) => {
  return request(`/social/friendships/${id}/reject/`, {
    method: 'POST'
  })
}

/**
 * 拉黑用户
 */
export const blockUser = (id: number) => {
  return request(`/social/friendships/${id}/block/`, {
    method: 'POST'
  })
}

/**
 * 删除好友/取消好友请求（任一方均可删除该好友关系或待处理请求）
 */
export const deleteFriendship = (id: number) => {
  return request(`/social/friendships/${id}/`, {
    method: 'DELETE'
  })
}

/**
 * 解除好友关系（后端unfriend动作，双方可执行）
 */
export const unfriend = (id: number) => {
  return request(`/social/friendships/${id}/unfriend/`, {
    method: 'POST'
  })
}

/**
 * 获取好友列表
 */
export const getFriendsList = async () => {
  const response: any = await request('/social/friendships/friends_list/', {
    method: 'GET'
  })
  // 处理可能的分页格式
  return Array.isArray(response) ? response : (response.results || [])
}

/**
 * 获取待处理的好友请求
 */
export const getPendingRequests = async () => {
  const response: any = await request('/social/friendships/pending_requests/', {
    method: 'GET'
  })
  // 处理可能的分页格式
  return Array.isArray(response) ? response : (response.results || [])
}

// ==================== 用户相关 API ====================

/**
 * 搜索用户
 */
export const searchUsers = async (query: string) => {
  const response: any = await request(`/users/search/?q=${encodeURIComponent(query)}`, {
    method: 'GET'
  })
  // 处理可能的分页格式
  return Array.isArray(response) ? response : (response.results || [])
}

/**
 * 获取推荐用户
 */
export const getRecommendedUsers = async () => {
  const response: any = await request('/users/recommendations/', {
    method: 'GET'
  })
  // 处理可能的分页格式
  return Array.isArray(response) ? response : (response.results || [])
}

/**
 * 获取用户社交统计数据
 */
export const getUserStats = () => {
  return request<{ posts: number, friends: number, likes: number }>('/social/stats/', {
    method: 'GET'
  })
}

/**
 * 获取指定用户的资料
 */
export const getUserProfileById = (userId: number) => {
  return request<any>(`/users/${userId}/profile/`, {
    method: 'GET'
  })
}

/**
 * 获取指定用户的动态
 */
export const getUserPosts = async (userId: number) => {
  const response: any = await request(`/social/posts/?user_id=${userId}`, {
    method: 'GET'
  })
  // 处理可能的分页格式
  return Array.isArray(response) ? response : (response.results || [])
}

/**
 * 获取指定用户的统计数据
 */
export const getUserStatsByUserId = (userId: number) => {
  return request<{ posts: number, friends: number, likes: number }>(`/social/stats/?user_id=${userId}`, {
    method: 'GET'
  })
}

/**
 * 上传图片
 */
export const uploadImage = (file: File) => {
  const formData = new FormData()
  formData.append('image', file)
  
  return request<{ media_metadata_id: number, url: string, filename: string }>('/social/upload-image/', {
    method: 'POST',
    body: formData
  })
}

// ==================== 类型定义 ====================

export interface User {
  id: number
  username: string
  nickname?: string
  avatar_url?: string
}

export interface Post {
  id: number
  user: User
  content: string
  media_metadata_id?: number | null
  media_url?: string | null
  visibility: 'public' | 'friends' | 'private'
  likes_count: number
  comments_count: number
  created_at: string
  updated_at: string
  is_liked: boolean
  recent_comments: Comment[]
}

export interface Comment {
  id: number
  post: number
  user: User
  content: string
  parent?: number | null
  created_at: string
  replies_count: number
}

export interface Friendship {
  id: number
  user: User
  friend: User
  status: 'pending' | 'accepted' | 'blocked'
  created_at: string
  updated_at: string
}
