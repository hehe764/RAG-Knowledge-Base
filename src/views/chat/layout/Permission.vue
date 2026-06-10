<script setup lang='ts'>
import { computed, ref, watch } from 'vue'
import { NButton, NInput, NModal, useMessage } from 'naive-ui'
import { useAuthStore } from '@/store'
import Icon403 from '@/icons/403.vue'

interface Props {
  visible: boolean
}

const props = defineProps<Props>()

const authStore = useAuthStore()
const ms = useMessage()

const loading = ref(false)
const username = ref('hehe')
const password = ref('123456')

const disabled = computed(() => !username.value.trim() || !password.value.trim() || loading.value)

watch(
  () => props.visible,
  (value) => {
    if (value) {
      username.value = 'hehe'
      password.value = '123456'
    }
  },
)

/**
 * 执行登录。
 */
async function handleLogin() {
  if (disabled.value)
    return

  try {
    loading.value = true
    await authStore.login(username.value.trim(), password.value.trim())
    ms.success('登录成功')
  }
  catch (error: any) {
    ms.error(error.message ?? '登录失败')
    authStore.removeToken()
    authStore.setSession({ authenticated: false, user: null })
  }
  finally {
    loading.value = false
  }
}

/**
 * 处理回车登录。
 */
function handlePress(event: KeyboardEvent) {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault()
    handleLogin()
  }
}
</script>

<template>
  <NModal :show="visible" style="width: 90%; max-width: 640px">
    <div class="p-10 bg-white rounded dark:bg-slate-800">
      <div class="space-y-4">
        <header class="space-y-2">
          <h2 class="text-2xl font-bold text-center text-slate-800 dark:text-neutral-200">
            知识库登录
          </h2>
          <p class="text-base text-center text-slate-500 dark:text-slate-500">
            当前项目已改为单用户知识库问答，请先登录后再使用。
          </p>
          <Icon403 class="w-[200px] m-auto" />
        </header>
        <NInput v-model:value="username" placeholder="用户名" @keypress="handlePress" />
        <NInput v-model:value="password" type="password" placeholder="密码" @keypress="handlePress" />
        <NButton block type="primary" :disabled="disabled" :loading="loading" @click="handleLogin">
          登录
        </NButton>
      </div>
    </div>
  </NModal>
</template>
