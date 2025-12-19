/**
 * API请求工具函数 - 优化版
 */

// 环境变量配置
const API_BASE_URL = (import.meta?.env?.VITE_API_BASE_URL as string) || '/api'
const DEFAULT_TIMEOUT = 15000

// 请求配置接口
interface RequestOptions extends RequestInit {
  data?: any
  params?: Record<string, string | number | boolean>
  timeoutMs?: number
  skipErrorHandler?: boolean
  skipAuth?: boolean
}

// 响应数据接口
interface ApiResponse<T = any> {
  data: T
  status: number
  message?: string
}

// 错误信息映射
const FIELD_NAME_MAP: Record<string, string> = {
  username: '用户名',
  password: '密码',
  email: '邮箱',
  phone: '手机号',
  nickname: '昵称',
  password_confirm: '确认密码'
}

/**
 * 统一请求函数（支持超时与FormData）
 */
export async function request<T = any>(
  url: string,
  options: RequestOptions = {}
): Promise<T> {
  const { 
    data, 
    params, 
    headers = {}, 
    body, 
    timeoutMs = DEFAULT_TIMEOUT, 
    skipErrorHandler = false,
    skipAuth = false,
    ...restOptions 
  } = options

  // 从localStorage获取token（支持在登录/注册等接口跳过）
  const token = skipAuth ? null : localStorage.getItem('access_token')
  // 构建完整URL
  const fullUrl = buildUrlWithParams(url, params)

  // 准备请求体
  const requestBody = prepareRequestBody(body, data)

  // 准备请求头
  const requestHeaders = prepareHeaders(headers, token, body)

  // 设置超时控制
  const { controller, timeoutId } = setupTimeout(timeoutMs)

  // 配置请求
  const config: RequestInit = {
    ...restOptions,
    headers: requestHeaders,
    signal: controller.signal,
    body: requestBody
  }
  try {
    let response = await fetch(`${API_BASE_URL}${fullUrl}`, config)
    clearTimeout(timeoutId)
    if (!response.ok) {
      let shouldRetry = false
      if (!skipAuth && (response.status === 401 || response.status === 403)) {
        try {
          const err = await response.json().catch(() => ({}))
          const code = err?.code || err?.detail || ''
          const refreshToken = localStorage.getItem('refresh_token')
          if (refreshToken) {
            const refreshResp = await fetch(`${API_BASE_URL}/users/token/refresh/`, {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ refresh: refreshToken })
            })
            if (refreshResp.ok) {
              const data = await refreshResp.json()
              if (data?.access) {
                localStorage.setItem('access_token', data.access)
                const retryHeaders: HeadersInit = { ...(requestHeaders as any), Authorization: `Bearer ${data.access}` }
                const retryConfig: RequestInit = { ...restOptions, headers: retryHeaders, signal: controller.signal, body: requestBody }
                response = await fetch(`${API_BASE_URL}${fullUrl}`, retryConfig)
                shouldRetry = true
              }
            }
          }
        } catch {}
      }
      if (!response.ok && !shouldRetry) {
        if (!skipErrorHandler) {
          await handleResponseError(response)
        } else {
          const errorData = await response.json().catch(() => ({}))
          const error: any = new Error(`请求失败 (${response.status})`)
          error.response = { status: response.status, data: errorData }
          if (!skipAuth && (response.status === 401 || response.status === 403)) {
            try {
              localStorage.removeItem('access_token')
              localStorage.removeItem('refresh_token')
              localStorage.removeItem('user')
              try { window.dispatchEvent(new CustomEvent('auth-invalid')) } catch {}
              if (typeof window !== 'undefined') {
                setTimeout(() => { window.location.href = '/login' }, 0)
              }
            } catch {}
          }
          throw error
        }
      }
    }
    if (response.status === 204 || response.status === 205) {
      return undefined as unknown as T
    }
    const contentType = response.headers.get('content-type') || ''
    if (contentType.includes('application/json')) {
      const text = await response.text()
      if (!text) {
        return undefined as unknown as T
      }
      try {
        return JSON.parse(text) as T
      } catch {
        return undefined as unknown as T
      }
    }
    return undefined as unknown as T
  } catch (error: any) {
    clearTimeout(timeoutId)
    if (!options.skipErrorHandler) {
      console.error('请求错误:', error)
    }

    // 如果错误没有 response 属性，添加一个
    if (!error.response) {
      error.response = {
        status: 0,
        data: { error: error.message || '网络错误' }
      }
    }

    throw error
  }
}

export async function refreshAccessToken(): Promise<string | null> {
  const refreshToken = localStorage.getItem('refresh_token')
  if (!refreshToken) return null
  try {
    const resp = await fetch(`${API_BASE_URL}/users/token/refresh/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh: refreshToken })
    })
    if (!resp.ok) return null
    const data = await resp.json()
    if (data?.access) {
      localStorage.setItem('access_token', data.access)
      return data.access
    }
    return null
  } catch {
    return null
  }
}

/**
 * 构建带查询参数的URL
 */
function buildUrlWithParams(url: string, params?: Record<string, string | number | boolean>): string {
  if (!params) return url

  const queryString = new URLSearchParams(
    Object.entries(params).reduce((acc, [key, value]) => {
      acc[key] = String(value)
      return acc
    }, {} as Record<string, string>)
  ).toString()

  return queryString ? `${url}?${queryString}` : url
}

/**
 * 准备请求体
 */
function prepareRequestBody(body?: BodyInit | null, data?: any): BodyInit | undefined {
  if (body !== undefined && body !== null) {
    // 如果提供了body，优先使用body
    return body
  } else if (data !== undefined) {
    // 否则使用data（通常是JSON数据）
    return JSON.stringify(data)
  }

  return undefined
}

/**
 * 准备请求头
 */
function prepareHeaders(
  headers: HeadersInit,
  token: string | null,
  body?: BodyInit | null
): HeadersInit {
  const isFormData = body instanceof FormData

  return {
    ...(isFormData ? {} : { 'Content-Type': 'application/json' }),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...headers
  }
}

/**
 * 设置请求超时
 */
function setupTimeout(timeoutMs: number) {
  const controller = new AbortController()
  const timeoutId = setTimeout(() => controller.abort('请求超时'), timeoutMs)

  return { controller, timeoutId }
}

/**
 * 处理响应错误
 */
async function handleResponseError(response: Response): Promise<void> {
  const errorData = await response.json().catch(() => ({}))

  // 解析错误消息
  const errorMessage = parseErrorMessage(errorData, response.status)

  // 创建类似 axios 的错误结构
  const error: any = new Error(errorMessage)
  error.response = {
    status: response.status,
    data: errorData
  }

  throw error
}

/**
 * 解析错误消息
 */
function parseErrorMessage(errorData: any, status: number): string {
  // 优先处理常见的错误字段
  if (errorData.error) {
    return errorData.error
  } else if (errorData.message) {
    return errorData.message
  } else if (errorData.detail) {
    return errorData.detail
  } else if (errorData.non_field_errors) {
    // DRF 的非字段错误格式
    return Array.isArray(errorData.non_field_errors)
      ? errorData.non_field_errors[0]
      : errorData.non_field_errors
  } else {
    // 尝试提取字段级错误
    const fieldErrors = Object.keys(errorData)
      .filter(key => key !== 'status' && errorData[key])
      .map(key => {
        const value = errorData[key]
        const errorText = Array.isArray(value) ? value[0] : value
        const fieldName = FIELD_NAME_MAP[key] || key
        return `${fieldName}: ${errorText}`
      })

    return fieldErrors.length > 0
      ? fieldErrors.join(', ')
      : `请求失败 (${status})`
  }
}

/**
 * GET请求
 */
export function get<T = any>(url: string, options?: RequestOptions): Promise<T> {
  return request<T>(url, { ...options, method: 'GET' })
}

/**
 * POST请求
 */
export function post<T = any>(url: string, data?: any, options?: RequestOptions): Promise<T> {
  return request<T>(url, { ...options, method: 'POST', data })
}

/**
 * PUT请求
 */
export function put<T = any>(url: string, data?: any, options?: RequestOptions): Promise<T> {
  return request<T>(url, { ...options, method: 'PUT', data })
}

/**
 * DELETE请求
 */
export function del<T = any>(url: string, options?: RequestOptions): Promise<T> {
  return request<T>(url, { ...options, method: 'DELETE' })
}

/**
 * PATCH请求
 */
export function patch<T = any>(url: string, data?: any, options?: RequestOptions): Promise<T> {
  return request<T>(url, { ...options, method: 'PATCH', data })
}

/**
 * 上传文件
 */
export function upload<T = any>(url: string, formData: FormData, options?: RequestOptions): Promise<T> {
  return request<T>(url, {
    ...options,
    method: 'POST',
    body: formData,
    headers: {
      // 不设置Content-Type，让浏览器自动设置multipart/form-data边界
    }
  })
}



