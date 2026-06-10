<script setup lang='ts'>
import type { Ref } from 'vue'
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { NButton, NInput, useDialog, useMessage } from 'naive-ui'
import { toPng } from 'html-to-image'
import { Message } from './components'
import HeaderComponent from './components/Header/index.vue'
import { useScroll } from './hooks/useScroll'
import { useUsingContext } from './hooks/useUsingContext'
import type { ChatStreamPayload, SourcePayload } from '@/api'
import { HoverButton, SvgIcon } from '@/components/common'
import { useBasicLayout } from '@/hooks/useBasicLayout'
import { fetchChatStream } from '@/api'
import { useChatStore } from '@/store'

let controller = new AbortController()

const route = useRoute()
const router = useRouter()
const dialog = useDialog()
const ms = useMessage()

const chatStore = useChatStore()

const { isMobile } = useBasicLayout()
const { scrollRef, scrollToBottom, scrollToBottomIfAtBottom } = useScroll()
const { usingContext, toggleUsingContext } = useUsingContext()

const prompt = ref<string>('')
const loading = ref<boolean>(false)
const inputRef = ref<Ref | null>(null)

const conversationId = computed(() => {
  const routeId = route.params.conversationId
  if (typeof routeId === 'string')
    return routeId
  return chatStore.active
})

const dataSources = computed(() => chatStore.getMessagesByConversation(conversationId.value))

watch(
  () => route.params.conversationId,
  async (value) => {
    if (typeof value === 'string')
      await chatStore.setActive(value)
  },
  { immediate: true },
)

onMounted(async () => {
  await chatStore.fetchConversations()

  if (typeof route.params.conversationId === 'string')
    await chatStore.setActive(route.params.conversationId)
  else if (chatStore.active)
    await router.replace({ name: 'Chat', params: { conversationId: chatStore.active } })
  else if (chatStore.conversations[0])
    await router.replace({ name: 'Chat', params: { conversationId: chatStore.conversations[0].id } })

  scrollToBottom()
  if (inputRef.value && !isMobile.value)
    inputRef.value?.focus()
})

onUnmounted(() => {
  if (loading.value)
    controller.abort()
})

function mapStreamSource(source: SourcePayload): Chat.SourceRef {
  return {
    documentId: source.document_id,
    documentName: source.document_name,
    chunkId: source.chunk_id,
    snippet: source.snippet,
    page: source.page ?? null,
  }
}

async function handleSubmit() {
  await sendMessage(prompt.value)
}

async function sendMessage(rawPrompt: string) {
  const message = rawPrompt.trim()
  if (loading.value || !message)
    return

  controller = new AbortController()

  let currentConversationId = conversationId.value
  if (!currentConversationId) {
    const conversation = await chatStore.createConversation(message.slice(0, 24) || '新对话')
    currentConversationId = conversation.id
    await router.replace({ name: 'Chat', params: { conversationId: conversation.id } })
  }

  chatStore.appendUserMessage(currentConversationId, message)
  const placeholderId = chatStore.createAssistantPlaceholder(currentConversationId, message)
  scrollToBottom()

  loading.value = true
  prompt.value = ''

  try {
    await fetchChatStream({
      prompt: message,
      conversationId: currentConversationId,
      useContext: usingContext.value,
      signal: controller.signal,
      onDownloadProgress: ({ event }) => {
        const xhr = event.target as XMLHttpRequest
        const { responseText } = xhr
        const lastIndex = responseText.lastIndexOf('\n', responseText.length - 2)
        let chunk = responseText
        if (lastIndex !== -1)
          chunk = responseText.substring(lastIndex)

        try {
          const data = JSON.parse(chunk) as ChatStreamPayload
          chatStore.updateAssistantMessage(currentConversationId!, {
            messageId: data.messageId,
            placeholderId,
            text: data.text,
            done: data.done,
            error: data.error,
            sources: (data.sources ?? []).map(mapStreamSource),
            requestPrompt: message,
          })
          scrollToBottomIfAtBottom()
        }
        catch {
          // Ignore partial JSON fragments until the stream yields a full payload.
        }
      },
    })

    await chatStore.fetchConversations()
  }
  catch (error: any) {
    const errorMessage = error?.message ?? '请求失败，请稍后重试'
    if (errorMessage === 'canceled') {
      chatStore.updateAssistantMessage(currentConversationId, {
        messageId: placeholderId,
        placeholderId,
        text: chatStore.getMessagesByConversation(currentConversationId).find(item => item.id === placeholderId)?.text ?? '',
        done: true,
        error: false,
        sources: [],
        requestPrompt: message,
      })
      return
    }

    chatStore.markAssistantFailed(currentConversationId, placeholderId, errorMessage, message)
  }
  finally {
    loading.value = false
  }
}

async function onRegenerate(requestPrompt?: string) {
  if (!requestPrompt)
    return
  await sendMessage(requestPrompt)
}

function handleExport() {
  if (loading.value)
    return

  const d = dialog.warning({
    title: '保存会话图片',
    content: '是否将当前会话保存为图片？',
    positiveText: '确定',
    negativeText: '取消',
    onPositiveClick: async () => {
      try {
        d.loading = true
        const ele = document.getElementById('image-wrapper')
        const imgUrl = await toPng(ele as HTMLDivElement)
        const tempLink = document.createElement('a')
        tempLink.style.display = 'none'
        tempLink.href = imgUrl
        tempLink.setAttribute('download', 'chat-shot.png')
        if (typeof tempLink.download === 'undefined')
          tempLink.setAttribute('target', '_blank')
        document.body.appendChild(tempLink)
        tempLink.click()
        document.body.removeChild(tempLink)
        window.URL.revokeObjectURL(imgUrl)
        ms.success('保存成功')
      }
      catch {
        ms.error('保存失败')
      }
      finally {
        d.loading = false
      }
    },
  })
}

function handleClear() {
  if (loading.value || !conversationId.value)
    return

  dialog.warning({
    title: '删除当前会话',
    content: '确定删除当前会话及其全部消息吗？',
    positiveText: '确定',
    negativeText: '取消',
    onPositiveClick: async () => {
      await chatStore.deleteConversation(conversationId.value!)
      if (chatStore.active)
        await router.push({ name: 'Chat', params: { conversationId: chatStore.active } })
      else
        await router.push({ name: 'Chat' })
    },
  })
}

function handleEnter(event: KeyboardEvent) {
  if (!isMobile.value) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      handleSubmit()
    }
  }
  else if (event.key === 'Enter' && event.ctrlKey) {
    event.preventDefault()
    handleSubmit()
  }
}

function handleStop() {
  if (loading.value) {
    controller.abort()
    loading.value = false
  }
}

const placeholder = computed(() => {
  if (isMobile.value)
    return '请输入你的问题，Ctrl + Enter 发送'
  return '请输入你的问题，Shift + Enter 换行'
})

const buttonDisabled = computed(() => loading.value || !prompt.value || prompt.value.trim() === '')

const footerClass = computed(() => {
  let classes = ['p-4']
  if (isMobile.value)
    classes = ['sticky', 'left-0', 'bottom-0', 'right-0', 'p-2', 'pr-3', 'overflow-hidden']
  return classes
})
</script>

<template>
  <div class="flex flex-col w-full h-full">
    <HeaderComponent v-if="isMobile" :using-context="usingContext" @export="handleExport" @handle-clear="handleClear" />
    <main class="flex-1 overflow-hidden">
      <div id="scrollRef" ref="scrollRef" class="h-full overflow-hidden overflow-y-auto">
        <div class="w-full max-w-screen-xl m-auto dark:bg-[#101014]" :class="[isMobile ? 'p-2' : 'p-4']">
          <div id="image-wrapper" class="relative">
            <template v-if="!dataSources.length">
              <div class="flex items-center justify-center mt-4 text-center text-neutral-300">
                <SvgIcon icon="ri:bubble-chart-fill" class="mr-2 text-3xl" />
                <span>开始一次知识库问答吧</span>
              </div>
            </template>
            <template v-else>
              <div>
                <Message
                  v-for="item of dataSources"
                  :key="item.id"
                  :date-time="item.dateTime"
                  :text="item.text"
                  :inversion="item.inversion"
                  :error="item.error"
                  :loading="item.loading"
                  :sources="item.sources"
                  :show-regenerate="item.role === 'assistant' && !!item.requestPrompt"
                  @regenerate="onRegenerate(item.requestPrompt)"
                />
                <div class="sticky bottom-0 left-0 flex justify-center">
                  <NButton v-if="loading" type="warning" @click="handleStop">
                    <template #icon>
                      <SvgIcon icon="ri:stop-circle-line" />
                    </template>
                    {{ $t('common.stopResponding') }}
                  </NButton>
                </div>
              </div>
            </template>
          </div>
        </div>
      </div>
    </main>
    <footer :class="footerClass">
      <div class="w-full max-w-screen-xl m-auto">
        <div class="flex items-center justify-between space-x-2">
          <HoverButton v-if="!isMobile" @click="handleClear">
            <span class="text-xl text-[#4f555e] dark:text-white">
              <SvgIcon icon="ri:delete-bin-line" />
            </span>
          </HoverButton>
          <HoverButton v-if="!isMobile" @click="handleExport">
            <span class="text-xl text-[#4f555e] dark:text-white">
              <SvgIcon icon="ri:download-2-line" />
            </span>
          </HoverButton>
          <HoverButton @click="toggleUsingContext">
            <span class="text-xl" :class="{ 'text-[#4b9e5f]': usingContext, 'text-[#a8071a]': !usingContext }">
              <SvgIcon icon="ri:chat-history-line" />
            </span>
          </HoverButton>
          <NInput
            ref="inputRef"
            v-model:value="prompt"
            type="textarea"
            :placeholder="placeholder"
            :autosize="{ minRows: 1, maxRows: isMobile ? 4 : 8 }"
            @keypress="handleEnter"
          />
          <NButton type="primary" :disabled="buttonDisabled" @click="handleSubmit">
            <template #icon>
              <span class="dark:text-black">
                <SvgIcon icon="ri:send-plane-fill" />
              </span>
            </template>
          </NButton>
        </div>
      </div>
    </footer>
  </div>
</template>
