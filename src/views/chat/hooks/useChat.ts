import { useChatStore } from '@/store'

/**
 * 保留的聊天仓库辅助钩子，便于后续继续拆分页面逻辑。
 */
export function useChat() {
  const chatStore = useChatStore()

  return {
    /**
     * 获取指定会话的消息列表。
     */
    getMessagesByConversation: (conversationId?: string | null) => chatStore.getMessagesByConversation(conversationId),
    /**
     * 获取当前激活会话。
     */
    activeConversation: () => chatStore.activeConversation,
  }
}
