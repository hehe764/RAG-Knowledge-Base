import { get, post } from '@/utils/request'
import { useAuthStoreWithout } from '@/store/modules/auth'

export interface AuthUserPayload {
  id: number
  username: string
  created_at: string
}

export interface SessionPayload {
  authenticated: boolean
  user: AuthUserPayload | null
}

export interface LoginPayload {
  access_token: string
  token_type: string
  user: AuthUserPayload
}

export interface ConversationPayload {
  id: string
  title: string
  created_at: string
  updated_at: string
  message_count: number
}

export interface SourcePayload {
  document_id: string
  document_name: string
  chunk_id: string
  snippet: string
  page?: number | null
}

export interface MessagePayload {
  id: string
  role: 'user' | 'assistant'
  content: string
  sources: SourcePayload[]
  created_at: string
}

export interface ConversationDetailPayload {
  id: string
  title: string
  created_at: string
  updated_at: string
  messages: MessagePayload[]
}

export interface DocumentPayload {
  id: string
  name: string
  content_type: string
  extension: string
  size_bytes: number
  status: 'processing' | 'ready' | 'failed'
  chunk_count: number
  error_message?: string | null
  created_at: string
  updated_at: string
}

export interface ChatStreamPayload {
  conversationId: string
  messageId: string
  role: 'assistant'
  text: string
  sources: SourcePayload[]
  done: boolean
  error: boolean
}

interface FetchErrorPayload {
  detail?: string
  message?: string
}

/**
 * 统一处理流式接口失败响应，并清理失效登录态。
 */
async function resolveStreamError(response: globalThis.Response) {
  if (response.status === 401) {
    const authStore = useAuthStoreWithout()
    authStore.removeToken()
    authStore.setSession({ authenticated: false, user: null })
  }

  let errorMessage = `请求失败：${response.status}`

  try {
    const data = await response.json() as FetchErrorPayload
    errorMessage = data.detail || data.message || errorMessage
  }
  catch {
    // Ignore invalid JSON error payloads and use the fallback message.
  }

  throw new Error(errorMessage)
}

/**
 * 逐行解析 NDJSON 流，并在每条完整消息到达时触发回调。
 */
async function consumeNdjsonStream(
  stream: ReadableStream<Uint8Array>,
  onChunk?: (payload: ChatStreamPayload) => void,
) {
  const reader = stream.getReader()
  const decoder = new TextDecoder('utf-8')
  let buffer = ''

  while (true) {
    const { value, done } = await reader.read()
    if (done)
      break

    buffer += decoder.decode(value, { stream: true })
    const lines = buffer.split('\n')
    buffer = lines.pop() || ''

    for (const line of lines) {
      const trimmed = line.trim()
      if (!trimmed)
        continue
      onChunk?.(JSON.parse(trimmed) as ChatStreamPayload)
    }
  }

  const remain = `${buffer}${decoder.decode()}`
  if (remain.trim())
    onChunk?.(JSON.parse(remain.trim()) as ChatStreamPayload)
}

/**
 * 获取当前登录会话。
 */
export function fetchSession() {
  return get<SessionPayload>({
    url: '/auth/session',
  })
}

/**
 * 执行用户名密码登录。
 */
export function fetchLogin(username: string, password: string) {
  return post<LoginPayload>({
    url: '/auth/login',
    data: { username, password },
  })
}

/**
 * 执行登出。
 */
export function fetchLogout() {
  return post<boolean>({
    url: '/auth/logout',
  })
}

/**
 * 拉取会话列表。
 */
export function fetchConversations() {
  return get<ConversationPayload[]>({
    url: '/conversations',
  })
}

/**
 * 创建新会话。
 */
export function fetchCreateConversation(title?: string) {
  return post<ConversationPayload>({
    url: '/conversations',
    data: { title },
  })
}

/**
 * 获取单个会话的消息详情。
 */
export function fetchConversationDetail(conversationId: string) {
  return get<ConversationDetailPayload>({
    url: `/conversations/${conversationId}/messages`,
  })
}

/**
 * 删除会话。
 */
export function fetchDeleteConversation(conversationId: string) {
  return post<boolean>({
    url: `/conversations/${conversationId}`,
    method: 'DELETE',
  })
}

/**
 * 发起流式知识库问答。
 */
export function fetchChatStream(params: {
  prompt: string
  conversationId?: string
  useContext: boolean
  signal?: AbortSignal
  onChunk?: (payload: ChatStreamPayload) => void
}) {
  const authStore = useAuthStoreWithout()

  return fetch(`${import.meta.env.VITE_GLOB_API_URL}/chat/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...(authStore.token ? { Authorization: `Bearer ${authStore.token}` } : {}),
    },
    body: JSON.stringify({
      prompt: params.prompt,
      conversation_id: params.conversationId,
      use_context: params.useContext,
    }),
    signal: params.signal,
  })
    .then(async (response) => {
      if (!response.ok)
        await resolveStreamError(response)

      if (!response.body)
        throw new Error('流式响应体为空')

      await consumeNdjsonStream(response.body, params.onChunk)
    })
    .catch((error: any) => {
      if (params.signal?.aborted || error?.name === 'AbortError')
        throw new Error('canceled')
      throw error
    })
}

/**
 * 获取知识库文档列表。
 */
export function fetchDocuments() {
  return get<DocumentPayload[]>({
    url: '/documents',
  })
}

/**
 * 上传知识库文档。
 */
export function fetchUploadDocument(file: File) {
  const formData = new FormData()
  formData.append('file', file)
  return post<DocumentPayload>({
    url: '/documents/upload',
    data: formData,
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  })
}

/**
 * 删除知识库文档。
 */
export function fetchDeleteDocument(documentId: string) {
  return post<boolean>({
    url: `/documents/${documentId}`,
    method: 'DELETE',
  })
}

/**
 * 重新构建指定文档索引。
 */
export function fetchReindexDocument(documentId: string) {
  return post<DocumentPayload>({
    url: `/documents/${documentId}/reindex`,
  })
}
