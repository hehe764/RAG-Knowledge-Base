import { defineStore } from 'pinia'
import { getLocalState, setLocalState } from './helper'
import type { ConversationDetailPayload, ConversationPayload, MessagePayload, SourcePayload } from '@/api'
import { fetchConversationDetail, fetchConversations, fetchCreateConversation, fetchDeleteConversation } from '@/api'

/**
 * 将后端来源结构映射为前端结构。
 */
function mapSource(source: SourcePayload): Chat.SourceRef {
  return {
    documentId: source.document_id,
    documentName: source.document_name,
    chunkId: source.chunk_id,
    snippet: source.snippet,
    page: source.page ?? null,
  }
}

/**
 * 将后端消息结构映射为前端结构。
 */
function mapMessage(message: MessagePayload): Chat.Message {
  return {
    id: message.id,
    dateTime: new Date(message.created_at).toLocaleString(),
    text: message.content,
    role: message.role,
    inversion: message.role === 'user',
    error: false,
    loading: false,
    sources: (message.sources ?? []).map(mapSource),
  }
}

/**
 * 将后端会话结构映射为前端结构。
 */
function mapConversation(conversation: ConversationPayload): Chat.ConversationSummary {
  return {
    id: conversation.id,
    title: conversation.title,
    createdAt: conversation.created_at,
    updatedAt: conversation.updated_at,
    messageCount: conversation.message_count,
  }
}

/**
 * 会话与消息状态仓库。
 */
export const useChatStore = defineStore('chat-store', {
  state: (): Chat.ChatState => ({
    ...getLocalState(),
    conversations: [],
    messagesByConversation: {},
    loadedConversationIds: [],
  }),

  getters: {
    /**
     * 当前激活会话。
     */
    activeConversation(state): Chat.ConversationSummary | null {
      return state.conversations.find(item => item.id === state.active) ?? null
    },

    /**
     * 按会话 ID 获取消息列表。
     */
    getMessagesByConversation(state) {
      return (conversationId?: string | null) => {
        if (!conversationId)
          return []
        return state.messagesByConversation[conversationId] ?? []
      }
    },
  },

  actions: {
    /**
     * 更新上下文开关。
     */
    setUsingContext(usingContext: boolean) {
      this.usingContext = usingContext
      this.recordState()
    },

    /**
     * 获取会话列表并同步当前激活项。
     */
    async fetchConversations() {
      const { data } = await fetchConversations()
      this.conversations = data.map(mapConversation)
      if (this.active && !this.conversations.find(item => item.id === this.active))
        this.active = this.conversations[0]?.id ?? null
      this.recordState()
      return this.conversations
    },

    /**
     * 创建新会话。
     */
    async createConversation(title?: string) {
      const { data } = await fetchCreateConversation(title)
      const conversation = mapConversation(data)
      this.conversations.unshift(conversation)
      this.messagesByConversation[conversation.id] = []
      this.active = conversation.id
      this.recordState()
      return conversation
    },

    /**
     * 激活某个会话并按需拉取消息。
     */
    async setActive(conversationId: string | null) {
      this.active = conversationId
      this.recordState()
      if (conversationId)
        await this.fetchMessages(conversationId)
    },

    /**
     * 拉取指定会话消息。
     */
    async fetchMessages(conversationId: string) {
      const { data } = await fetchConversationDetail(conversationId)
      this.messagesByConversation[conversationId] = data.messages.map(mapMessage)
      if (!this.loadedConversationIds.includes(conversationId))
        this.loadedConversationIds.push(conversationId)

      const existingConversation = this.conversations.find(item => item.id === conversationId)
      if (existingConversation) {
        existingConversation.title = data.title
        existingConversation.updatedAt = data.updated_at
      }
      else {
        this.conversations.unshift({
          id: data.id,
          title: data.title,
          createdAt: data.created_at,
          updatedAt: data.updated_at,
          messageCount: data.messages.length,
        })
      }
    },

    /**
     * 删除会话。
     */
    async deleteConversation(conversationId: string) {
      await fetchDeleteConversation(conversationId)
      this.conversations = this.conversations.filter(item => item.id !== conversationId)
      delete this.messagesByConversation[conversationId]
      this.loadedConversationIds = this.loadedConversationIds.filter(item => item !== conversationId)
      if (this.active === conversationId)
        this.active = this.conversations[0]?.id ?? null
      this.recordState()
    },

    /**
     * 清空全部会话。
     */
    async clearAllConversations() {
      const ids = this.conversations.map(item => item.id)
      for (const conversationId of ids)
        await fetchDeleteConversation(conversationId)

      this.conversations = []
      this.messagesByConversation = {}
      this.loadedConversationIds = []
      this.active = null
      this.recordState()
    },

    /**
     * 追加本地用户消息。
     */
    appendUserMessage(conversationId: string, prompt: string) {
      const message: Chat.Message = {
        id: `local-user-${Date.now()}`,
        dateTime: new Date().toLocaleString(),
        text: prompt,
        role: 'user',
        inversion: true,
        error: false,
        loading: false,
        sources: [],
      }
      this.ensureMessageBucket(conversationId)
      this.messagesByConversation[conversationId].push(message)
    },

    /**
     * 创建本地助手占位消息。
     */
    createAssistantPlaceholder(conversationId: string, prompt: string) {
      const placeholderId = `local-assistant-${Date.now()}`
      const message: Chat.Message = {
        id: placeholderId,
        dateTime: new Date().toLocaleString(),
        text: '正在检索知识库并生成回答...',
        role: 'assistant',
        inversion: false,
        error: false,
        loading: true,
        sources: [],
        requestPrompt: prompt,
      }
      this.ensureMessageBucket(conversationId)
      this.messagesByConversation[conversationId].push(message)
      return placeholderId
    },

    /**
     * 更新流式返回中的助手消息。
     */
    updateAssistantMessage(conversationId: string, payload: {
      messageId: string
      text: string
      done: boolean
      error: boolean
      sources: Chat.SourceRef[]
      requestPrompt: string
      placeholderId?: string
    }) {
      this.ensureMessageBucket(conversationId)
      const messages = this.messagesByConversation[conversationId]
      let targetIndex = messages.findIndex(item => item.id === payload.messageId)

      if (targetIndex === -1 && payload.placeholderId)
        targetIndex = messages.findIndex(item => item.id === payload.placeholderId)

      if (targetIndex === -1)
        targetIndex = messages.findIndex(item => item.loading && item.role === 'assistant')

      const nextMessage: Chat.Message = {
        id: payload.messageId,
        dateTime: new Date().toLocaleString(),
        text: payload.text,
        role: 'assistant',
        inversion: false,
        error: payload.error,
        loading: !payload.done,
        sources: payload.sources,
        requestPrompt: payload.requestPrompt,
      }

      if (targetIndex === -1)
        messages.push(nextMessage)
      else
        messages[targetIndex] = nextMessage
    },

    /**
     * 标记当前流式消息失败。
     */
    markAssistantFailed(conversationId: string, placeholderId: string, message: string, prompt: string) {
      this.updateAssistantMessage(conversationId, {
        messageId: placeholderId,
        placeholderId,
        text: message,
        done: true,
        error: true,
        sources: [],
        requestPrompt: prompt,
      })
    },

    /**
     * 用后端最新消息覆盖本地缓存。
     */
    replaceConversationDetail(conversationId: string, detail: ConversationDetailPayload) {
      this.messagesByConversation[conversationId] = detail.messages.map(mapMessage)
      const conversation = this.conversations.find(item => item.id === conversationId)
      if (conversation) {
        conversation.title = detail.title
        conversation.updatedAt = detail.updated_at
        conversation.messageCount = detail.messages.length
      }
    },

    /**
     * 持久化当前激活会话与上下文设置。
     */
    recordState() {
      setLocalState({
        active: this.active,
        usingContext: this.usingContext,
      })
    },

    /**
     * 确保会话消息桶存在。
     */
    ensureMessageBucket(conversationId: string) {
      if (!this.messagesByConversation[conversationId])
        this.messagesByConversation[conversationId] = []
    },
  },
})
