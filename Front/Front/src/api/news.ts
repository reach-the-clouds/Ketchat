/**
 * 新闻模块API
 */
import { request } from '@/utils/request'

// ===== 类型定义 =====

export interface News {
  id: number
  title: string
  content: string
  source_url?: string
  category: 'tech' | 'science' | 'ai' | 'other'
  author?: string
  cover_image?: string
  views_count: number
  created_at: string
  is_expired: boolean
}

export interface NewsListItem {
  id: number
  title: string
  content_preview: string
  source_url?: string
  category: 'tech' | 'science' | 'ai' | 'other'
  author?: string
  cover_image?: string
  views_count: number
  created_at: string
  is_expired: boolean
}

export interface NewsCategory {
  category: string
  count: number
}

export interface NewsCreateData {
  title: string
  content: string
  source_url?: string
  category: 'tech' | 'science' | 'ai' | 'other'
  author?: string
  cover_image?: string
}

// ===== API 函数 =====

/**
 * 获取新闻列表
 */
export const getNewsList = async (params?: {
  category?: string
  search?: string
  ordering?: string
  page?: number
  page_size?: number
}) => {
  const response: any = await request('/news/', {
    method: 'GET',
    params
  })
  // 处理分页响应，返回results数组
  return response.results || response
}

/**
 * 获取新闻列表（包含总数，用于分页场景）
 */
export const getNewsListWithCount = async (params?: {
  category?: string
  search?: string
  ordering?: string
  page?: number
  page_size?: number
}) => {
  const response: any = await request('/news/', {
    method: 'GET',
    params
  })
  if (Array.isArray(response)) {
    return { results: response, count: response.length }
  }
  return { results: response.results || [], count: response.count || response.total || 0 }
}

/**
 * 获取新闻详情
 */
export const getNewsDetail = (newsId: number) => {
  return request<News>(`/news/${newsId}/`, {
    method: 'GET'
  })
}

/**
 * 获取热门新闻
 */
export const getHotNews = async () => {
  const response: any = await request('/news/hot/', {
    method: 'GET'
  })
  // 处理分页响应，返回results数组
  return response.results || response
}

/**
 * 获取新闻分类统计
 */
export const getNewsCategories = () => {
  return request<NewsCategory[]>('/news/categories/', {
    method: 'GET'
  })
}

/**
 * 创建新闻（仅管理员）
 */
export const createNews = (data: NewsCreateData) => {
  return request<News>('/news/', {
    method: 'POST',
    data
  })
}

/**
 * 批量创建新闻（仅管理员，用于n8n导入）
 */
export const bulkCreateNews = (newsList: NewsCreateData[]) => {
  return request('/news/bulk_create/', {
    method: 'POST',
    data: newsList
  })
}

/**
 * 更新新闻（仅管理员）
 */
export const updateNews = (newsId: number, data: Partial<NewsCreateData>) => {
  return request<News>(`/news/${newsId}/`, {
    method: 'PUT',
    data
  })
}

/**
 * 删除新闻（仅管理员）
 */
export const deleteNews = (newsId: number) => {
  return request(`/news/${newsId}/`, {
    method: 'DELETE'
  })
}

/**
 * 获取分类中文名称
 */
export const getCategoryName = (category: string): string => {
  const categoryMap: Record<string, string> = {
    tech: '科技',
    science: '科学',
    ai: '人工智能',
    other: '其他'
  }
  return categoryMap[category] || category
}

