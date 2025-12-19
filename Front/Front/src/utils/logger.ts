/**
 * 前端日志工具
 * - 开发环境：输出所有日志
 * - 生产环境：只输出错误，并发送到后端
 */

import axios from 'axios'

const isDev = import.meta.env.DEV

/**
 * 发送错误日志到后端
 */
async function sendErrorToBackend(level: string, message: string, error?: any) {
  try {
    const token = localStorage.getItem('access_token')
    if (!token) return // 未登录不发送

    await axios.post('/api/logs/frontend/', {
      level,
      message,
      error: error ? {
        message: error.message,
        stack: error.stack,
        name: error.name
      } : null,
      url: window.location.href,
      userAgent: navigator.userAgent,
      timestamp: new Date().toISOString()
    }, {
      headers: {
        'Authorization': `Bearer ${token}`
      }
    })
  } catch (e) {
    // 发送失败不影响应用
  }
}

/**
 * 日志工具类
 */
export const logger = {
  /**
   * 普通日志 - 生产环境不输出
   */
  log(...args: any[]) {
    if (isDev) {
      console.log(...args)
    }
  },

  /**
   * 信息日志 - 生产环境不输出
   */
  info(...args: any[]) {
    if (isDev) {
      console.info(...args)
    }
  },

  /**
   * 警告日志 - 生产环境不输出
   */
  warn(...args: any[]) {
    if (isDev) {
      console.warn(...args)
    }
  },

  /**
   * 错误日志 - 始终输出并发送到后端
   */
  error(message: string, error?: any) {
    console.error(message, error)
    
    // 发送到后端
    if (!isDev) {
      sendErrorToBackend('ERROR', message, error)
    }
  },

  /**
   * 调试日志 - 生产环境不输出
   */
  debug(...args: any[]) {
    if (isDev) {
      console.debug(...args)
    }
  }
}

/**
 * 全局错误处理
 */
window.addEventListener('error', (event) => {
  logger.error('全局错误', {
    message: event.message,
    filename: event.filename,
    lineno: event.lineno,
    colno: event.colno,
    error: event.error
  })
})

/**
 * Promise未捕获错误
 */
window.addEventListener('unhandledrejection', (event) => {
  logger.error('未捕获的Promise错误', {
    reason: event.reason
  })
})

export default logger
