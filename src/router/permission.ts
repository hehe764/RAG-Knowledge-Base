import type { Router } from 'vue-router'
import { useAuthStoreWithout } from '@/store/modules/auth'

/**
 * 注册页面守卫，在首屏时拉取当前会话状态。
 */
export function setupPageGuard(router: Router) {
  router.beforeEach(async (to, from, next) => {
    const authStore = useAuthStoreWithout()
    if (!authStore.session) {
      try {
        await authStore.getSession()
        if (to.path === '/500')
          next({ name: 'Root' })
        else
          next()
      }
      catch {
        if (to.path !== '/500')
          next({ name: '500' })
        else
          next()
      }
    }
    else {
      next()
    }
  })
}
