import { ss } from '@/utils/storage'

const LOCAL_NAME = 'chatState'

export interface PersistedChatState {
  active: string | null
  usingContext: boolean
}

/**
 * 返回会话本地持久化默认值。
 */
export function defaultPersistedState(): PersistedChatState {
  return {
    active: null,
    usingContext: true,
  }
}

/**
 * 获取本地持久化的会话状态。
 */
export function getLocalState(): PersistedChatState {
  const localState = ss.get(LOCAL_NAME)
  return { ...defaultPersistedState(), ...localState }
}

/**
 * 写入本地持久化的会话状态。
 */
export function setLocalState(state: PersistedChatState) {
  ss.set(LOCAL_NAME, state)
}
