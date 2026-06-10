import type { AxiosProgressEvent, AxiosResponse, GenericAbortSignal } from 'axios'
import request from './axios'
import { useAuthStore } from '@/store'

export interface HttpOption {
  url: string
  data?: any
  method?: string
  headers?: Record<string, string>
  onDownloadProgress?: (progressEvent: AxiosProgressEvent) => void
  signal?: GenericAbortSignal
  beforeRequest?: () => void
  afterRequest?: () => void
}

export interface Response<T = any> {
  data: T
  message: string | null
  status: string
}

/**
 * 提取服务端返回的错误消息。
 */
function resolveErrorMessage(error: any) {
  return error?.response?.data?.message
    || error?.data?.message
    || error?.message
    || 'Error'
}

/**
 * 统一处理接口成功响应。
 */
function successHandler<T>(res: AxiosResponse<Response<T> | string>) {
  const authStore = useAuthStore()

  if (typeof res.data === 'string')
    return res.data

  if (res.data.status === 'Success')
    return res.data

  if (res.data.status === 'Unauthorized') {
    authStore.removeToken()
    authStore.setSession({ authenticated: false, user: null })
  }

  return Promise.reject(res.data)
}

/**
 * 统一处理接口失败响应。
 */
function failHandler(error: any, afterRequest?: () => void) {
  const authStore = useAuthStore()
  afterRequest?.()

  if (error?.response?.status === 401) {
    authStore.removeToken()
    authStore.setSession({ authenticated: false, user: null })
  }

  throw new Error(resolveErrorMessage(error))
}

/**
 * 统一发起 HTTP 请求。
 */
function http<T = any>(
  { url, data, method, headers, onDownloadProgress, signal, beforeRequest, afterRequest }: HttpOption,
) {
  beforeRequest?.()

  const finalMethod = method || 'GET'
  const params = typeof data === 'function' ? data() : (data ?? {})

  if (finalMethod === 'GET') {
    return request
      .get(url, { params, signal, onDownloadProgress })
      .then(res => successHandler<T>(res), error => failHandler(error, afterRequest))
  }

  return request
    .request({
      url,
      method: finalMethod,
      data: params,
      headers,
      signal,
      onDownloadProgress,
    })
    .then(res => successHandler<T>(res), error => failHandler(error, afterRequest))
}

/**
 * 发送 GET 请求。
 */
export function get<T = any>(options: HttpOption): Promise<any> {
  return http<T>({ ...options, method: options.method || 'GET' })
}

/**
 * 发送 POST/DELETE 等写请求。
 */
export function post<T = any>(options: HttpOption): Promise<any> {
  return http<T>({ ...options, method: options.method || 'POST' })
}

export default post
