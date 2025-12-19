import { request } from '@/utils/request'
/**
 * 人脸识别相关 API 封装
 *
 * 约定：
 * - 所有接口基于统一的 `request` 方法，自动处理基础路径与错误
 * - 上传图片使用 `FormData`，无需手动设置 `Content-Type`
 * - 返回值类型尽量注明，便于 TS 推断与调用方使用
 */

/**
 * 人脸识别 API
 */

/**
 * 注册人脸
 *
 * 用途：将用户上传的人脸图片进行编码并保存为该用户的人脸数据。
 * 参数：`data` 为包含图片文件的 `FormData`（字段名通常为 `face_image`）。
 */
export const registerFace = (data: FormData, options?: { skipErrorHandler?: boolean }) => {
  return request('/face/data/register/', {
    method: 'POST',
    body: data,
    headers: {}, // FormData 会自动设置 Content-Type
    skipErrorHandler: options?.skipErrorHandler
  })
}

/**
 * 验证人脸（识别）
 *
 * 用途：将上传图片与系统已知人脸进行比对，返回是否匹配及相似度。
 * 参数：`data` 为包含图片文件的 `FormData`。
 */
export const verifyFace = (data: FormData) => {
  return request('/face/data/verify/', {
    method: 'POST',
    body: data,
    headers: {}
  })
}

/**
 * 本人身份验证
 *
 * 用途：只与当前登录用户已注册的人脸进行比对，提升安全性与准确性。
 * 参数：`data` 为包含图片文件的 `FormData`。
 */
export const verifySelf = (data: FormData) => {
  return request('/face/data/verify-self/', {
    method: 'POST',
    body: data,
    headers: {}
  })
}

/**
 * 活体检测（单帧）
 *
 * 用途：对单张图片进行活体特征分析（眨眼/嘴部/亮度/运动等综合评分）。
 * 参数：`data` 为包含图片文件的 `FormData`（字段名通常为 `face_image`）。
 */
export const livenessCheck = (
  data: FormData,
  options?: { skipAuth?: boolean; skipErrorHandler?: boolean }
) => {
  return request('/face/data/liveness/', {
    method: 'POST',
    body: data,
    headers: {},
    skipAuth: options?.skipAuth,
    skipErrorHandler: options?.skipErrorHandler
  })
}

/**
 * 比较两张人脸
 *
 * 用途：上传两张图片，判断是否为同一人，并返回相似度与距离。
 * 参数：`data` 为包含两张图片文件的 `FormData`（字段名如 `image1`, `image2`）。
 */
export const compareFaces = (data: FormData) => {
  return request('/face/data/compare/', {
    method: 'POST',
    body: data,
    headers: {}
  })
}

/**
 * 获取我的人脸列表
 *
 * 用途：返回当前用户已注册的人脸数据（包含是否为主要人脸等信息）。
 */
export const getMyFaces = () => {
  return request('/face/data/', {
    method: 'GET'
  })
}

/**
 * 设置主要人脸
 *
 * 用途：将指定的人脸标记为“主要人脸”，用于后续优先比对与展示。
 */
export const setPrimaryFace = (id: number) => {
  return request(`/face/data/${id}/set-primary/`, {
    method: 'POST'
  })
}

/**
 * 删除人脸
 *
 * 用途：移除指定的人脸数据（同时后端会清理关联的内容存储）。
 */
export const deleteFace = (id: number) => {
  return request(`/face/data/${id}/`, {
    method: 'DELETE'
  })
}

/**
 * 获取统计信息（管理员）
 *
 * 用途：仅管理员可用，返回人脸数据的总体统计信息。
 */
export const getFaceStats = () => {
  return request('/face/data/stats/', {
    method: 'GET'
  })
}

/**
 * 根据图片建议好友标签
 *
 * 用途：上传一张图片，对比朋友的人脸编码，在相似度超过阈值时给出建议列表。
 * 参数：
 * - `file`：图片文件
 * - `threshold`：相似度阈值（越小越严格，默认 0.6 为距离阈值）
 * 返回：包含 `user_id/username/nickname/avatar_url/distance/similarity` 的建议列表。
 */
export const suggestTagsForImage = (file: File, threshold = 0.6) => {
  const form = new FormData()
  form.append('image', file)
  form.append('threshold', String(threshold))
  return request<{ suggestions: Array<{ user_id: number, username: string, nickname?: string | null, avatar_url?: string | null, distance: number, similarity: number }> }>(
    '/face/data/tag-friends/',
    {
      method: 'POST',
      body: form,
      headers: {}
    }
  )
}
