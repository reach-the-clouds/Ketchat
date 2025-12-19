import { request } from '@/utils/request'

// ==================== 类型定义 ====================

/**
 * 管理员用户数据结构
 * 包含用户基本信息、个人资料和统计数据
 */
export interface AdminUser {
  /** 用户ID */
  id: number
  /** 用户名 */
  username: string
  /** 电子邮箱，可能为空 */
  email: string | null
  /** 手机号码，可能为空 */
  phone: string | null
  /** 用户角色：管理员或普通用户 */
  role: 'admin' | 'user'
  /** 账户是否激活 */
  is_active: boolean
  /** 注册时间，ISO格式字符串 */
  date_joined: string
  /** 最后登录时间，可能为空 */
  last_login: string | null
  /** 用户个人资料信息 */
  profile: {
    /** 用户昵称，可能为空 */
    nickname: string | null
    /** 性别：男、女或其他 */
    gender: 'male' | 'female' | 'other'
    /** 头像URL，可能为空 */
    avatar_url: string | null
    /** 个人简介，可能为空 */
    bio: string | null
    /** 生日，可能为空 */
    birthday: string | null
    /** 所在地，可能为空 */
    location: string | null
  }
  /** 发布的帖子数量，可选字段 */
  posts_count?: number
  /** 好友数量，可选字段 */
  friends_count?: number
  /** 评论数量，可选字段 */
  comments_count?: number
  /** 消息数量，可选字段 */
  messages_count?: number
}

/**
 * 管理员新闻数据结构
 * 包含新闻的基本信息和统计数据
 */
export interface AdminNews {
  /** 新闻ID */
  id: number
  /** 新闻标题 */
  title: string
  /** 新闻内容 */
  content: string
  /** 新闻来源URL，可能为空 */
  source_url: string | null
  /** 新闻分类：科技、科学、人工智能或其他 */
  category: 'tech' | 'science' | 'ai' | 'other'
  /** 新闻作者，可能为空 */
  author: string | null
  /** 新闻封面图片URL，可能为空 */
  cover_image: string | null
  /** 新闻浏览次数 */
  views_count: number
  /** 新闻创建时间，ISO格式字符串 */
  created_at: string
  /** 新闻是否已过期（超过24小时） */
  is_expired: boolean
}

/**
 * 管理员帖子数据结构
 * 包含帖子基本信息、作者信息和统计数据
 */
export interface AdminPost {
  /** 帖子ID */
  id: number
  /** 帖子作者信息 */
  user: {
    /** 作者用户ID */
    id: number
    /** 作者用户名 */
    username: string
    /** 作者昵称，可能为空 */
    nickname: string | null
    /** 作者头像URL，可能为空 */
    avatar_url: string | null
  }
  /** 帖子内容，可能为空 */
  content: string | null
  /** 媒体元数据ID，可能为空 */
  media_metadata: number | null
  /** 帖子可见性：公开、好友可见或私密 */
  visibility: 'public' | 'friends' | 'private'
  /** 帖子点赞数 */
  likes_count: number
  /** 帖子评论数 */
  comments_count: number
  /** 帖子创建时间，ISO格式字符串 */
  created_at: string
  /** 帖子更新时间，ISO格式字符串 */
  updated_at: string
}

/**
 * 管理员评论数据结构
 * 包含评论基本信息、作者信息和关联信息
 */
export interface AdminComment {
  /** 评论ID */
  id: number
  /** 所属帖子ID */
  post_id: number
  /** 评论作者信息 */
  user: {
    /** 作者用户ID */
    id: number
    /** 作者用户名 */
    username: string
    /** 作者昵称，可能为空 */
    nickname: string | null
    /** 作者头像URL，可能为空 */
    avatar_url: string | null
  }
  /** 评论内容 */
  content: string
  /** 父评论ID，可能为空（为空表示是顶级评论） */
  parent: number | null
  /** 评论创建时间，ISO格式字符串 */
  created_at: string
}

/**
 * 系统统计数据结构
 * 包含系统各方面的统计信息，用于管理员了解系统概况
 */
export interface SystemStats {
  /** 系统总用户数 */
  total_users: number
  /** 活跃用户数 */
  active_users: number
  /** 系统总帖子数 */
  total_posts: number
  /** 系统总评论数 */
  total_comments: number
  /** 系统总新闻数 */
  total_news: number
  /** 系统总消息数 */
  total_messages: number
  /** 今日新增用户数 */
  new_users_today: number
  /** 今日新增帖子数 */
  new_posts_today: number
}

/**
 * 用户增长趋势数据结构
 * 用于展示用户数量随时间的变化
 */
export interface UserTrend {
  /** 日期，格式为YYYY-MM-DD */
  date: string
  /** 该日期的新增用户数量 */
  count: number
}

/**
 * 内容统计数据结构
 * 包含帖子和新闻的分类统计信息
 */
export interface ContentStats {
  /** 帖子可见性统计数组 */
  post_visibility_stats: Array<{ visibility: string; count: number }>
  /** 新闻分类统计数组 */
  news_category_stats: Array<{ category: string; count: number }>
}

// ==================== 用户管理 API ====================

/**
 * 获取管理员用户列表
 * 支持分页、搜索、筛选和排序功能
 * 
 * @param params - 查询参数对象
 * @param params.page - 页码，从1开始，默认为1
 * @param params.page_size - 每页显示数量，默认为20
 * @param params.search - 搜索关键词，可搜索用户名、邮箱、手机号或昵称
 * @param params.role - 按角色筛选：'admin'或'user'
 * @param params.is_active - 按激活状态筛选：true或false
 * @param params.ordering - 排序字段，可使用'-'表示倒序，如'-date_joined'
 * 
 * @returns 返回包含总数和用户列表的Promise对象
 */
export const getAdminUsers = (params?: {
  page?: number
  page_size?: number
  search?: string
  role?: 'admin' | 'user'
  is_active?: boolean
  ordering?: string
}) => {
  return request<{ count: number; results: AdminUser[] }>('/admin/users/', {
    method: 'GET',
    params
  })
}

/**
 * 获取指定用户的详细信息
 * 包含用户基本信息、个人资料和统计数据
 * 
 * @param userId - 用户ID
 * 
 * @returns 返回包含用户详细信息的Promise对象
 */
export const getAdminUserDetail = (userId: number) => {
  return request<AdminUser>(`/admin/users/${userId}/`, {
    method: 'GET'
  })
}

/**
 * 更新用户信息
 */
export const updateAdminUser = (userId: number, data: Partial<AdminUser>) => {
  return request<AdminUser>(`/admin/users/${userId}/`, {
    method: 'PATCH',
    data
  })
}

/**
 * 切换用户启用/禁用状态
 */
export const toggleAdminUserActive = (userId: number) => {
  return request<{ status: string; is_active: boolean; message: string }>(
    `/admin/users/${userId}/toggle_active/`,
    {
      method: 'POST'
    }
  )
}

/**
 * 删除用户
 */
export const deleteAdminUser = async (userId: number) => {
  try {
    const response = await fetch(`/api/admin/users/${userId}/`, {
      method: 'DELETE',
      headers: {
        'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
      }
    })
    
    // DELETE 请求通常返回 204 No Content，这是正常的
    if (response.status === 204 || response.status === 200) {
      return { success: true, message: '删除成功' }
    }
    
    // 如果有响应体，尝试解析 JSON
    if (response.headers.get('content-type')?.includes('application/json')) {
      const data = await response.json()
      if (!response.ok) {
        throw new Error(data.error || data.detail || '删除失败')
      }
      return data
    }
    
    // 如果不是 JSON 但状态码不对，抛出错误
    if (!response.ok) {
      throw new Error(`删除失败 (${response.status})`)
    }
    
    return { success: true }
  } catch (error: any) {
    console.error('删除用户错误:', error)
    throw error
  }
}

/**
 * 获取用户统计
 */
export const getUserStats = () => {
  return request<{
    total_users: number
    active_users: number
    inactive_users: number
    admin_users: number
    regular_users: number
    new_users_today: number
  }>('/admin/users/stats/', {
    method: 'GET'
  })
}

// ==================== 新闻管理 API ====================

/**
 * 获取新闻列表
 */
export const getAdminNews = (params?: {
  page?: number
  page_size?: number
  search?: string
  category?: string
  is_expired?: boolean
  ordering?: string
}) => {
  return request<{ count: number; results: AdminNews[] }>('/admin/news/', {
    method: 'GET',
    params
  })
}

/**
 * 获取新闻详情
 */
export const getAdminNewsDetail = (newsId: number) => {
  return request<AdminNews>(`/admin/news/${newsId}/`, {
    method: 'GET'
  })
}

/**
 * 创建新闻
 */
export const createAdminNews = (data: Partial<AdminNews>) => {
  return request<AdminNews>('/admin/news/', {
    method: 'POST',
    data
  })
}

/**
 * 更新新闻
 */
export const updateAdminNews = (newsId: number, data: Partial<AdminNews>) => {
  return request<AdminNews>(`/admin/news/${newsId}/`, {
    method: 'PATCH',
    data
  })
}

/**
 * 删除新闻
 */
export const deleteAdminNews = (newsId: number) => {
  return request(`/admin/news/${newsId}/`, {
    method: 'DELETE'
  })
}

/**
 * 批量删除新闻
 */
export const batchDeleteNews = (ids: number[]) => {
  return request<{ status: string; deleted_count: number; message: string }>(
    '/admin/news/batch_delete/',
    {
      method: 'POST',
      data: { ids }
    }
  )
}

/**
 * 清除过期新闻
 */
export const clearExpiredNews = () => {
  return request<{ status: string; deleted_count: number; message: string }>(
    '/admin/news/clear_expired/',
    {
      method: 'DELETE'
    }
  )
}

// ==================== 帖子管理 API ====================

/**
 * 获取帖子列表
 */
export const getAdminPosts = (params?: {
  page?: number
  page_size?: number
  search?: string
  user_id?: number
  visibility?: string
  ordering?: string
}) => {
  return request<{ count: number; results: AdminPost[] }>('/admin/posts/', {
    method: 'GET',
    params
  })
}

/**
 * 获取帖子详情
 */
export const getAdminPostDetail = (postId: number) => {
  return request<AdminPost>(`/admin/posts/${postId}/`, {
    method: 'GET'
  })
}

/**
 * 删除帖子
 */
export const deleteAdminPost = (postId: number) => {
  return request(`/admin/posts/${postId}/`, {
    method: 'DELETE'
  })
}

/**
 * 批量删除帖子
 */
export const batchDeletePosts = (ids: number[]) => {
  return request<{ status: string; deleted_count: number; message: string }>(
    '/admin/posts/batch_delete/',
    {
      method: 'POST',
      data: { ids }
    }
  )
}

// ==================== 评论管理 API ====================

/**
 * 获取评论列表
 */
export const getAdminComments = (params?: {
  page?: number
  page_size?: number
  search?: string
  post_id?: number
  user_id?: number
  ordering?: string
}) => {
  return request<{ count: number; results: AdminComment[] }>('/admin/comments/', {
    method: 'GET',
    params
  })
}

/**
 * 删除评论
 */
export const deleteAdminComment = (commentId: number) => {
  return request(`/admin/comments/${commentId}/`, {
    method: 'DELETE'
  })
}

// ==================== 统计数据 API ====================

/**
 * 获取系统概览统计
 */
export const getSystemStats = () => {
  return request<SystemStats>('/admin/stats/overview/', {
    method: 'GET'
  })
}

/**
 * 获取用户增长趋势
 */
export const getUserTrends = () => {
  return request<{ trends: UserTrend[] }>('/admin/stats/user_trends/', {
    method: 'GET'
  })
}

/**
 * 获取内容统计
 */
export const getContentStats = () => {
  return request<ContentStats>('/admin/stats/content_stats/', {
    method: 'GET'
  })
}

