<script setup lang='ts'>
import type { CSSProperties } from 'vue'
import { computed, watch } from 'vue'
import { NButton, NLayoutSider, useDialog } from 'naive-ui'
import { useRoute, useRouter } from 'vue-router'
import List from './List.vue'
import Footer from './Footer.vue'
import { useAppStore, useChatStore } from '@/store'
import { useBasicLayout } from '@/hooks/useBasicLayout'
import { SvgIcon } from '@/components/common'

const route = useRoute()
const router = useRouter()
const appStore = useAppStore()
const chatStore = useChatStore()
const dialog = useDialog()

const { isMobile } = useBasicLayout()

const collapsed = computed(() => appStore.siderCollapsed)
const isChatRoute = computed(() => route.name === 'Chat')
const isDocumentRoute = computed(() => route.name === 'Documents')

async function handleAdd() {
  const conversation = await chatStore.createConversation('新对话')
  await router.push({ name: 'Chat', params: { conversationId: conversation.id } })
  if (isMobile.value)
    appStore.setSiderCollapsed(true)
}

function handleUpdateCollapsed() {
  appStore.setSiderCollapsed(!collapsed.value)
}

function handleClearAll() {
  dialog.warning({
    title: '清空会话',
    content: '确定要删除所有会话记录吗？',
    positiveText: '确定',
    negativeText: '取消',
    onPositiveClick: async () => {
      await chatStore.clearAllConversations()
      await router.push({ name: 'Chat' })
      if (isMobile.value)
        appStore.setSiderCollapsed(true)
    },
  })
}

async function goChat() {
  if (chatStore.active)
    await router.push({ name: 'Chat', params: { conversationId: chatStore.active } })
  else
    await router.push({ name: 'Chat' })
}

async function goDocuments() {
  await router.push({ name: 'Documents' })
}

const getMobileClass = computed<CSSProperties>(() => {
  if (isMobile.value) {
    return {
      position: 'fixed',
      zIndex: 50,
    }
  }
  return {}
})

const mobileSafeArea = computed(() => {
  if (isMobile.value) {
    return {
      paddingBottom: 'env(safe-area-inset-bottom)',
    }
  }
  return {}
})

watch(
  isMobile,
  (val) => {
    appStore.setSiderCollapsed(val)
  },
  {
    immediate: true,
    flush: 'post',
  },
)
</script>

<template>
  <NLayoutSider
    :collapsed="collapsed"
    :collapsed-width="0"
    :width="260"
    :show-trigger="isMobile ? false : 'arrow-circle'"
    collapse-mode="transform"
    position="absolute"
    bordered
    :style="getMobileClass"
    @update-collapsed="handleUpdateCollapsed"
  >
    <div class="flex flex-col h-full" :style="mobileSafeArea">
      <main class="flex flex-col flex-1 min-h-0">
        <div class="p-4 space-y-3">
          <div class="grid grid-cols-2 gap-2">
            <NButton :type="isChatRoute ? 'primary' : 'default'" @click="goChat">
              对话问答
            </NButton>
            <NButton :type="isDocumentRoute ? 'primary' : 'default'" @click="goDocuments">
              知识库
            </NButton>
          </div>
          <NButton dashed block @click="handleAdd">
            新建会话
          </NButton>
        </div>
        <div class="flex-1 min-h-0 pb-4 overflow-hidden">
          <List />
        </div>
        <div class="flex items-center justify-end p-4">
          <NButton @click="handleClearAll">
            <SvgIcon icon="ri:close-circle-line" />
          </NButton>
        </div>
      </main>
      <Footer />
    </div>
  </NLayoutSider>
  <template v-if="isMobile">
    <div v-show="!collapsed" class="fixed inset-0 z-40 w-full h-full bg-black/40" @click="handleUpdateCollapsed" />
  </template>
</template>
