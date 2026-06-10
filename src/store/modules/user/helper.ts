import { ss } from '@/utils/storage'
import avatar from '@/assets/user-avatar.png'

const LOCAL_NAME = 'userStorage'

export interface UserInfo {
  avatar: string
  name: string
  description: string
}

export interface UserState {
  userInfo: UserInfo
}

export function defaultSetting(): UserState {
  return {
    userInfo: {
      avatar,
      name: '灵境助手',
      description: '沉浸式知识库问答体验',
    },
  }
}

export function getLocalState(): UserState {
  const localSetting: UserState | undefined = ss.get(LOCAL_NAME)
  const defaults = defaultSetting()
  const mergedUserInfo = {
    ...defaults.userInfo,
    ...(localSetting?.userInfo ?? {}),
  }

  // 兼容旧版本默认头像路径，避免升级后继续显示历史内置头像。
  if (
    typeof mergedUserInfo.avatar !== 'string'
    || mergedUserInfo.avatar.trim() === ''
    || /(^|\/)avatar(-[a-z0-9]+)?\.jpg$/i.test(mergedUserInfo.avatar)
  )
    mergedUserInfo.avatar = defaults.userInfo.avatar

  return {
    ...defaults,
    ...localSetting,
    userInfo: mergedUserInfo,
  }
}

export function setLocalState(setting: UserState): void {
  ss.set(LOCAL_NAME, setting)
}
