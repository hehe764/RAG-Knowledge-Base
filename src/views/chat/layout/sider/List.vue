<script setup lang='ts'>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { NPopconfirm, NScrollbar } from 'naive-ui'
import { SvgIcon } from '@/components/common'
import { useAppStore, useChatStore } from '@/store'
import { useBasicLayout } from '@/hooks/useBasicLayout'

const router = useRouter()
const { isMobile } = useBasicLayout()
const appStore = useAppStore()
const chatStore = useChatStore()

const dataSources = computed(() => chatStore.conversations)

/**
 * 切换到目标会话。
 */
async function handleSelect(conversationId: string) {
  if (chatStore.active === conversationId)
    return

  await chatStore.setActive(conversationId)
  await router.push({ name: 'Chat', params: { conversationId } })
  if (isMobile.value)
    appStore.setSiderCollapsed(true)
}

/**
 * 删除会话并自动切换路由。
 */
async function handleDelete(conversationId: string, event?: MouseEvent | TouchEvent) {
  event?.stopPropagation()
  await chatStore.deleteConversation(conversationId)
  if (chatStore.active)
    await router.push({ name: 'Chat', params: { conversationId: chatStore.active } })
  else
    await router.push({ name: 'Chat' })

  if (isMobile.value)
    appStore.setSiderCollapsed(true)
}

/**
 * 判断当前项是否为激活会话。
 */
function isActive(conversationId: string) {
  return chatStore.active === conversationId
}
</script>

<template>
  <NScrollbar class="px-4">
    <div class="flex flex-col gap-2 text-sm">
      <template v-if="!dataSources.length">
        <div class="flex flex-col items-center mt-4 text-center text-neutral-300">
          <SvgIcon icon="ri:inbox-line" class="mb-2 text-3xl" />
          <span>{{ $t('common.noData') }}</span>
        </div>
      </template>
      <template v-else>
        <div v-for="item of dataSources" :key="item.id">
          <a
            class="relative flex items-center gap-3 px-3 py-3 break-all border rounded-md cursor-pointer hover:bg-neutral-100 group dark:border-neutral-800 dark:hover:bg-[#24272e]"
            :class="isActive(item.id) && ['border-[#4b9e5f]', 'bg-neutral-100', 'text-[#4b9e5f]', 'dark:bg-[#24272e]', 'dark:border-[#4b9e5f]', 'pr-14']"
            @click="handleSelect(item.id)"
          >
            <span>
              <SvgIcon icon="ri:message-3-line" />
            </span>
            <div class="relative flex-1 overflow-hidden break-all text-ellipsis whitespace-nowrap">
              <span>{{ item.title }}</span>
            </div>
            <div v-if="isActive(item.id)" class="absolute z-10 flex visible right-1">
              <NPopconfirm placement="bottom" @positive-click="handleDelete(item.id, $event)">
                <template #trigger>
                  <button class="p-1">
                    <SvgIcon icon="ri:delete-bin-line" />
                  </button>
                </template>
                删除当前会话？
              </NPopconfirm>
            </div>
          </a>
        </div>
      </template>
    </div>
  </NScrollbar>
</template>
