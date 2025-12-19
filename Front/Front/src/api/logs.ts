import { request } from '@/utils/request'

export interface AdminLog {
  id: number
  action_type: string
  description: string | null
  ip_address: string | null
  user_agent: string | null
  created_at: string
  user: { id: number | null; username: string | null }
}

export const getAdminLogs = (params?: {
  page?: number
  page_size?: number
  start_time?: string
  end_time?: string
  action_type?: string
  user_id?: number
  ip?: string
  search?: string
}) => {
  return request<{ count: number; results: AdminLog[] }>('/logs/admin/', {
    method: 'GET',
    params
  })
}

export const deleteAdminLogs = (ids: number[]) => {
  return request<{ status: string; deleted_count: number }>('/logs/admin/delete/', {
    method: 'POST',
    data: { ids }
  })
}

export const clearAdminLogs = () => {
  return request<{ status: string; deleted_count: number }>('/logs/admin/clear/', {
    method: 'DELETE'
  })
}

export const getAdminLogStats = (params?: {
  start_time?: string
  end_time?: string
  action_type?: string
  user_id?: number
  ip?: string
  search?: string
}) => {
  return request<{ results: Array<{ action_type: string | null; count: number }> }>(
    '/logs/admin/stats/',
    {
      method: 'GET',
      params
    }
  )
}
