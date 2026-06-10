<script setup lang='ts'>
import { computed, ref } from 'vue'
import { NDropdown, useMessage } from 'naive-ui'
import AvatarComponent from './Avatar.vue'
import TextComponent from './Text.vue'
import { SvgIcon } from '@/components/common'
import { useIconRender } from '@/hooks/useIconRender'
import { t } from '@/locales'
import { useBasicLayout } from '@/hooks/useBasicLayout'
import { copyToClip } from '@/utils/copy'

interface Props {
  dateTime?: string
  text?: string
  inversion?: boolean
  error?: boolean
  loading?: boolean
  sources?: Chat.SourceRef[]
  showRegenerate?: boolean
}

interface Emit {
  (ev: 'regenerate'): void
}

const props = defineProps<Props>()
const emit = defineEmits<Emit>()

const { isMobile } = useBasicLayout()
const { iconRender } = useIconRender()
const message = useMessage()
const textRef = ref<HTMLElement>()
const asRawText = ref(props.inversion)
const messageRef = ref<HTMLElement>()

const options = computed(() => {
  const common = [
    {
      label: t('chat.copy'),
      key: 'copyText',
      icon: iconRender({ icon: 'ri:file-copy-2-line' }),
    },
  ]

  if (!props.inversion) {
    common.unshift({
      label: asRawText.value ? t('chat.preview') : t('chat.showRawText'),
      key: 'toggleRenderType',
      icon: iconRender({ icon: asRawText.value ? 'ic:outline-code-off' : 'ic:outline-code' }),
    })
  }

  return common
})

/**
 * 处理菜单选择。
 */
function handleSelect(key: 'copyText' | 'toggleRenderType') {
  switch (key) {
    case 'copyText':
      handleCopy()
      return
    case 'toggleRenderType':
      asRawText.value = !asRawText.value
  }
}

/**
 * 触发重新生成。
 */
function handleRegenerate() {
  messageRef.value?.scrollIntoView()
  emit('regenerate')
}

/**
 * 复制当前消息文本。
 */
async function handleCopy() {
  try {
    await copyToClip(props.text || '')
    message.success(t('chat.copied'))
  }
  catch {
    message.error(t('chat.copyFailed'))
  }
}

/**
 * 判断当前来源是否包含可直接展示的知识片段。
 */
const hasSnippetSources = computed(() =>
  (props.sources ?? []).some(item => !!item.snippet?.trim()),
)

/**
 * 生成当前回答的检索过程摘要。
 */
const retrievalSummary = computed(() => {
  const count = props.sources?.length ?? 0
  const documentNames = Array.from(new Set((props.sources ?? []).map(item => item.documentName).filter(Boolean)))

  if (props.loading) {
    return [
      '已发起知识库检索请求，正在召回相关片段。',
      '命中片段会与问题一起发送给模型，答案会持续流式输出。',
    ]
  }

  if (count && hasSnippetSources.value) {
    return [
      '已根据当前问题完成向量检索。',
      `命中 ${count} 个知识片段，覆盖 ${documentNames.length} 份文档。`,
      '已将命中片段拼接进提示词，并基于检索结果生成答案。',
    ]
  }

  if (count) {
    return [
      '已完成知识库检索，但未命中足够相关的可引用片段。',
      '本次回答已切换为模型通用回答模式。',
      `下方仅展示 ${documentNames.length} 份候选文档标题，不展示具体引用片段。`,
    ]
  }

  if (props.error) {
    return [
      '本次回答已进入检索与生成流程。',
      '当前未返回可用知识片段，或检索 / 生成阶段发生了异常。',
    ]
  }

  return [
    '已完成知识库检索，但当前没有命中可用知识片段。',
    '本次回答由模型直接生成，因此没有可展示的来源标题。',
  ]
})
</script>

<template>
  <div ref="messageRef" class="flex w-full mb-6 overflow-hidden" :class="[{ 'flex-row-reverse': inversion }]">
    <div
      class="flex items-center justify-center flex-shrink-0 h-8 overflow-hidden rounded-full basis-8"
      :class="[inversion ? 'ml-2' : 'mr-2']"
    >
      <AvatarComponent :image="inversion" />
    </div>
    <div class="overflow-hidden text-sm " :class="[inversion ? 'items-end' : 'items-start']">
      <p class="text-xs text-[#b4bbc4]" :class="[inversion ? 'text-right' : 'text-left']">
        {{ dateTime }}
      </p>
      <div class="flex items-end gap-1 mt-2" :class="[inversion ? 'flex-row-reverse' : 'flex-row']">
        <div class="space-y-3">
          <TextComponent
            ref="textRef"
            :inversion="inversion"
            :error="error"
            :text="text"
            :loading="loading"
            :as-raw-text="asRawText"
          />
          <div v-if="!inversion" class="space-y-2">
            <div class="text-xs font-semibold text-slate-500 dark:text-slate-300">
              检索过程
            </div>
            <div class="p-3 text-xs border rounded-md bg-white/70 dark:bg-[#161618] dark:border-neutral-700">
              <div
                v-for="(step, index) in retrievalSummary"
                :key="step"
                class="leading-5 text-slate-600 dark:text-slate-300"
              >
                {{ index + 1 }}. {{ step }}
              </div>
            </div>
            <div class="text-xs font-semibold text-slate-500 dark:text-slate-300">
              引用来源
            </div>
            <div
              v-if="!sources?.length"
              class="p-3 text-xs border rounded-md bg-white/70 text-slate-500 dark:bg-[#161618] dark:border-neutral-700 dark:text-slate-300"
            >
              本次回答没有可展示的引用片段。
            </div>
            <div
              v-for="source in sources"
              :key="source.chunkId"
              class="p-3 text-xs border rounded-md bg-white/70 dark:bg-[#161618] dark:border-neutral-700"
            >
              <div class="font-semibold text-slate-700 dark:text-slate-100">
                {{ source.documentName }}
                <span v-if="source.page">· 第 {{ source.page }} 页</span>
              </div>
              <div v-if="source.snippet" class="mt-1 leading-5 text-slate-500 dark:text-slate-300">
                {{ source.snippet }}
              </div>
            </div>
          </div>
        </div>
        <div class="flex flex-col">
          <button
            v-if="!inversion && showRegenerate"
            class="mb-2 transition text-neutral-300 hover:text-neutral-800 dark:hover:text-neutral-300"
            @click="handleRegenerate"
          >
            <SvgIcon icon="ri:restart-line" />
          </button>
          <NDropdown
            :trigger="isMobile ? 'click' : 'hover'"
            :placement="!inversion ? 'right' : 'left'"
            :options="options"
            @select="handleSelect"
          >
            <button class="transition text-neutral-300 hover:text-neutral-800 dark:hover:text-neutral-200">
              <SvgIcon icon="ri:more-2-fill" />
            </button>
          </NDropdown>
        </div>
      </div>
    </div>
  </div>
</template>
