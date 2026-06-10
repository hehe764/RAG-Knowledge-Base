<script setup lang='ts'>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { NButton, NCard, NEmpty, NSpin, NTag, useDialog, useMessage } from 'naive-ui'
import { useDocumentStore } from '@/store'

const documentStore = useDocumentStore()
const dialog = useDialog()
const ms = useMessage()

const fileInputRef = ref<HTMLInputElement | null>(null)
let refreshTimer: number | undefined

const documents = computed(() => documentStore.documents)
const loading = computed(() => documentStore.loading)

/**
 * 打开文件选择框。
 */
function handleChooseFile() {
  fileInputRef.value?.click()
}

/**
 * 上传选中的文件。
 */
async function handleFileChange(event: Event) {
  const target = event.target as HTMLInputElement
  const file = target.files?.[0]
  if (!file)
    return

  try {
    await documentStore.uploadDocument(file)
    ms.success('文档上传成功，正在后台入库')
  }
  catch (error: any) {
    ms.error(error.message ?? '文档上传失败')
  }
  finally {
    target.value = ''
  }
}

/**
 * 删除指定文档。
 */
function handleDelete(documentId: string) {
  dialog.warning({
    title: '删除文档',
    content: '删除后，该文档对应的向量索引也会一并清除，确定继续吗？',
    positiveText: '确定',
    negativeText: '取消',
    onPositiveClick: async () => {
      try {
        await documentStore.deleteDocument(documentId)
        ms.success('文档删除成功')
      }
      catch (error: any) {
        ms.error(error.message ?? '文档删除失败')
      }
    },
  })
}

/**
 * 重新构建文档索引。
 */
async function handleReindex(documentId: string) {
  try {
    await documentStore.reindexDocument(documentId)
    ms.success('文档重建任务已启动')
  }
  catch (error: any) {
    ms.error(error.message ?? '重建索引失败')
  }
}

/**
 * 根据状态返回标签样式。
 */
function tagType(status: Knowledge.DocumentItem['status']) {
  if (status === 'ready')
    return 'success'
  if (status === 'processing')
    return 'warning'
  return 'error'
}

/**
 * 轮询刷新处理中的文档状态。
 */
function startPolling() {
  stopPolling()
  refreshTimer = window.setInterval(async () => {
    if (documentStore.documents.some(item => item.status === 'processing'))
      await documentStore.fetchDocuments()
  }, 5000)
}

/**
 * 停止轮询。
 */
function stopPolling() {
  if (refreshTimer)
    window.clearInterval(refreshTimer)
}

onMounted(async () => {
  await documentStore.fetchDocuments()
  startPolling()
})

onUnmounted(() => {
  stopPolling()
})
</script>

<template>
  <div class="h-full overflow-y-auto">
    <div class="max-w-5xl px-4 py-6 mx-auto space-y-6">
      <NCard title="知识库管理" :bordered="false">
        <div class="flex flex-wrap items-center justify-between gap-4">
          <div class="space-y-1">
            <div class="text-lg font-semibold">
              上传并构建知识索引
            </div>
            <div class="text-sm text-slate-500">
              当前支持 `pdf / docx / md / txt`，上传后系统会自动切片、向量化并写入 Qdrant。
            </div>
          </div>
          <div class="flex items-center gap-3">
            <input ref="fileInputRef" type="file" class="hidden" accept=".pdf,.docx,.md,.txt" @change="handleFileChange">
            <NButton type="primary" @click="handleChooseFile">
              上传文档
            </NButton>
            <NButton @click="documentStore.fetchDocuments()">
              刷新列表
            </NButton>
          </div>
        </div>
      </NCard>

      <NSpin :show="loading">
        <div v-if="documents.length" class="grid gap-4">
          <NCard v-for="item in documents" :key="item.id" :bordered="false">
            <div class="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
              <div class="space-y-2">
                <div class="flex flex-wrap items-center gap-2">
                  <div class="text-lg font-semibold">
                    {{ item.name }}
                  </div>
                  <NTag :type="tagType(item.status)">
                    {{ item.status }}
                  </NTag>
                </div>
                <div class="text-sm text-slate-500">
                  类型：{{ item.extension }} · 大小：{{ (item.sizeBytes / 1024).toFixed(1) }} KB · 切片数：{{ item.chunkCount }}
                </div>
                <div class="text-xs text-slate-400">
                  更新时间：{{ new Date(item.updatedAt).toLocaleString() }}
                </div>
                <div v-if="item.errorMessage" class="text-sm text-red-500">
                  失败原因：{{ item.errorMessage }}
                </div>
              </div>
              <div class="flex flex-wrap items-center gap-2">
                <NButton secondary @click="handleReindex(item.id)">
                  重建索引
                </NButton>
                <NButton type="error" secondary @click="handleDelete(item.id)">
                  删除文档
                </NButton>
              </div>
            </div>
          </NCard>
        </div>
        <NCard v-else :bordered="false">
          <NEmpty description="还没有上传任何知识库文档" />
        </NCard>
      </NSpin>
    </div>
  </div>
</template>
