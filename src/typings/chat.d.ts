declare namespace Chat {
  interface SourceRef {
    documentId: string
    documentName: string
    chunkId: string
    snippet: string
    page?: number | null
  }

  interface Message {
    id: string
    dateTime: string
    text: string
    role: 'user' | 'assistant'
    inversion: boolean
    error?: boolean
    loading?: boolean
    sources: SourceRef[]
    requestPrompt?: string
  }

  interface ConversationSummary {
    id: string
    title: string
    createdAt: string
    updatedAt: string
    messageCount: number
  }

  interface ChatState {
    active: string | null
    usingContext: boolean
    conversations: ConversationSummary[]
    messagesByConversation: Record<string, Message[]>
    loadedConversationIds: string[]
  }

  interface StreamChunk {
    conversationId: string
    messageId: string
    role: 'assistant'
    text: string
    sources: SourceRef[]
    done: boolean
    error: boolean
  }
}
