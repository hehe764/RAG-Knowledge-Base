import { defineStore } from 'pinia'
import type { SessionPayload } from '@/api'
import { fetchLogin, fetchLogout, fetchSession } from '@/api'
import { getToken, removeToken, setToken } from './helper'
import { store } from '@/store/helper'

export interface AuthState {
  token: string | undefined
  session: SessionPayload | null
}

/**
 * 认证状态仓库。
 */
export const useAuthStore = defineStore('auth-store', {
  state: (): AuthState => ({
    token: getToken(),
    session: null,
  }),

  getters: {
    /**
     * 是否已经登录。
     */
    isAuthenticated(state): boolean {
      return !!state.session?.authenticated
    },

    /**
     * 当前用户名。
     */
    username(state): string {
      return state.session?.user?.username ?? ''
    },
  },

  actions: {
    /**
     * 主动设置当前会话信息。
     */
    setSession(session: SessionPayload) {
      this.session = session
    },

    /**
     * 向后端获取当前登录态。
     */
    async getSession() {
      const { data } = await fetchSession()
      this.session = data
      if (!data.authenticated)
        this.removeToken()
      return data
    },

    /**
     * 执行登录。
     */
    async login(username: string, password: string) {
      const { data } = await fetchLogin(username, password)
      this.setToken(data.access_token)
      this.session = {
        authenticated: true,
        user: data.user,
      }
      return data
    },

    /**
     * 执行登出。
     */
    async logout() {
      try {
        await fetchLogout()
      }
      finally {
        this.removeToken()
        this.session = { authenticated: false, user: null }
      }
    },

    /**
     * 持久化 JWT。
     */
    setToken(token: string) {
      this.token = token
      setToken(token)
    },

    /**
     * 清理 JWT。
     */
    removeToken() {
      this.token = undefined
      removeToken()
    },
  },
})

/**
 * 在非 setup 环境中读取认证仓库。
 */
export function useAuthStoreWithout() {
  return useAuthStore(store)
}
