<script setup lang='ts'>
import { computed } from 'vue'
import pkg from '../../../../package.json'
import { useAuthStore } from '@/store'

const authStore = useAuthStore()

const username = computed(() => authStore.session?.user?.username ?? '-')
</script>

<template>
  <div class="p-4 space-y-4">
    <h2 class="text-xl font-bold">
      Version - {{ pkg.version }}
    </h2>
    <div class="p-3 space-y-2 rounded-md bg-neutral-100 dark:bg-neutral-700">
      <p>当前项目已重构为 FastAPI + LangChain 的 RAG 知识库问答系统。</p>
      <p>后端能力：单用户登录、MySQL 会话持久化、Qdrant 向量检索、OpenAI-compatible 模型接入。</p>
    </div>
    <p>当前登录用户：{{ username }}</p>
    <p>问答模式：知识库检索增强生成（RAG）</p>
    <p>文档入口：支持上传 pdf / docx / md / txt</p>
  </div>
</template>
