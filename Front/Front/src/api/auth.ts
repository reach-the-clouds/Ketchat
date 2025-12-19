/**
 * 用户认证相关API
 */
import { post, get, put, request } from '@/utils/request'

export interface RegisterData {
  username: string
  email?: string
  phone?: string
  password: string
  password_confirm: string
}

export interface LoginData {
  username: string
  password: string
}

export interface AuthResponse {
  message: string
  user: {
    id: number
    username: string
    email: string
    phone: string
    role: string
    is_active: boolean
    date_joined: string
  }
  tokens: {
    access: string
    refresh: string
  }
}

/**
 * 用户注册
 */
export function register(data: RegisterData) {
  return post<AuthResponse>('/users/register/', data, { skipAuth: true })
}

/**
 * 用户登录
 */
export function login(data: LoginData) {
  return post<AuthResponse>('/users/login/', data, { skipAuth: true })
}

/**
 * 人脸登录
 */
export function faceLogin(faceImage: File, threshold = 0.4) {
  const formData = new FormData()
  formData.append('face_image', faceImage)
  formData.append('threshold', String(threshold))
  
  return request<AuthResponse & { similarity: number }>('/users/face-login/', {
    method: 'POST',
    body: formData,
    headers: {},
    skipAuth: true
  })
}

/**
 * 获取当前用户信息
 */
export function getUserInfo() {
  return get('/users/me/')
}

/**
 * 用户登出
 */
export function logout(refreshToken: string) {
  return post('/users/logout/', { refresh: refreshToken })
}

/**
 * 用户资料接口
 */
export interface UserProfile {
  id?: number
  nickname: string
  gender: 'male' | 'female' | 'other'
  avatar_url?: string
  bio?: string
  birthday?: string
  location?: string
  created_at?: string
  updated_at?: string
}

/**
 * 获取用户资料
 */
export function getUserProfile() {
  return get<UserProfile>('/users/profile/')
}

/**
 * 更新用户资料
 */
export function updateUserProfile(data: Partial<UserProfile>) {
  return put<{ message: string; profile: UserProfile }>('/users/profile/', data)
}

/**
 * 修改密码接口
 */
export interface ChangePasswordData {
  old_password: string
  new_password: string
  new_password_confirm: string
}

/**
 * 修改密码
 */
export function changePassword(data: ChangePasswordData) {
  return post<{ message: string }>('/users/change-password/', data)
}

export function changePasswordWithFace(data: ChangePasswordData, faceImage: File, threshold = 0.6) {
  const form = new FormData()
  form.append('old_password', data.old_password)
  form.append('new_password', data.new_password)
  form.append('new_password_confirm', data.new_password_confirm)
  form.append('face_image', faceImage)
  form.append('threshold', String(threshold))
  return request<{ message: string }>('/users/change-password/', {
    method: 'POST',
    body: form,
    headers: {}
  })
}

/**
 * 更新联系方式接口
 */
export interface UpdateContactData {
  email?: string
  phone?: string
}

/**
 * 更新联系方式（邮箱和手机号）
 */
export function updateContact(data: UpdateContactData) {
  return put<{ message: string; user: any }>('/users/update-contact/', data)
}

/**
 * 上传头像
 */
export function uploadAvatar(file: File) {
  const formData = new FormData()
  formData.append('avatar', file)
  
  return request<{ avatar_url: string; message: string }>('/users/upload-avatar/', {
    method: 'POST',
    body: formData
  })
}

/**
 * 注销账户接口
 */
export interface DeleteAccountData {
  password: string
}

/**
 * 注销账户（删除账户）
 */
export function deleteAccount(data: DeleteAccountData) {
  return post<{ message: string }>('/users/delete-account/', data)
}

export function deleteAccountWithFace(data: DeleteAccountData, faceImage: File, threshold = 0.6) {
  const form = new FormData()
  form.append('password', data.password)
  form.append('face_image', faceImage)
  form.append('threshold', String(threshold))
  return request<{ message: string }>('/users/delete-account/', {
    method: 'POST',
    body: form,
    headers: {}
  })
}

export interface PrivacySettings {
  allow_face_tag: boolean
  require_face_for_friend_requests: boolean
}

export function getPrivacySettings() {
  return get<PrivacySettings>('/users/privacy-settings/')
}

export function updatePrivacySettings(data: PrivacySettings) {
  return put<{ message: string; settings: PrivacySettings }>('/users/privacy-settings/', data)
}

/**
 * 发送验证码（邮箱或手机号）
 */
export function sendVerificationCode(payload: { email?: string; phone?: string }) {
  return post<{ message: string; debug_code?: string }>('/users/send-code/', payload, { skipAuth: true })
}

/**
 * 校验验证码
 */
export function verifyCode(payload: { email?: string; phone?: string; code: string }) {
  return post<{ message: string }>('/users/verify-code/', payload, { skipAuth: true })
}
