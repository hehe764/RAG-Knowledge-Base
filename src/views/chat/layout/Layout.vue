<script setup lang='ts'>
import { computed } from 'vue'
import { NLayout, NLayoutContent } from 'naive-ui'
import Sider from './sider/index.vue'
import Permission from './Permission.vue'
import pageBackground from '@/assets/page-background.jpg'
import { useBasicLayout } from '@/hooks/useBasicLayout'
import { useAppStore, useAuthStore } from '@/store'

const appStore = useAppStore()
const authStore = useAuthStore()

const { isMobile } = useBasicLayout()

const collapsed = computed(() => appStore.siderCollapsed)

const needPermission = computed(() => authStore.session !== null && !authStore.session.authenticated)

/**
 * 页面主容器的背景图样式。
 */
const shellStyle = computed(() => {
  return {
    backgroundImage: `url(${pageBackground})`,
  }
})

const getMobileClass = computed(() => {
  if (isMobile.value)
    return ['rounded-none', 'shadow-none']
  return ['border', 'rounded-md', 'shadow-2xl', 'border-white/20']
})

const getContainerClass = computed(() => {
  return [
    'h-full',
    { 'pl-[260px]': !isMobile.value && !collapsed.value },
  ]
})
</script>

<template>
  <div class="rag-shell h-full transition-all" :style="shellStyle" :class="[isMobile ? 'p-0' : 'p-4']">
    <div class="rag-shell__overlay" />
    <div class="rag-shell__panel h-full overflow-hidden" :class="getMobileClass">
      <NLayout class="z-40 transition rag-layout" :class="getContainerClass" has-sider>
        <Sider />
        <NLayoutContent class="h-full">
          <RouterView v-slot="{ Component, route }">
            <component :is="Component" :key="route.fullPath" />
          </RouterView>
        </NLayoutContent>
      </NLayout>
    </div>
    <Permission :visible="needPermission" />
  </div>
</template>

<style scoped>
.rag-shell {
  position: relative;
  overflow: hidden;
  background-position: center;
  background-repeat: no-repeat;
  background-size: cover;
}

.rag-shell__overlay {
  position: absolute;
  inset: 0;
  background:
    linear-gradient(135deg, rgba(6, 12, 24, 0.2), rgba(6, 12, 24, 0.65)),
    radial-gradient(circle at top left, rgba(255, 255, 255, 0.55), transparent 32%);
  pointer-events: none;
}

.rag-shell__panel {
  position: relative;
  background: rgba(244, 247, 252, 0.14);
  backdrop-filter: blur(20px);
}

.rag-layout {
  background: transparent !important;
}

.rag-layout :deep(.n-layout),
.rag-layout :deep(.n-layout-content),
.rag-layout :deep(.n-layout-scroll-container),
.rag-layout :deep(.n-layout-sider),
.rag-layout :deep(.n-layout-sider-content) {
  background: transparent !important;
}

.rag-layout :deep(.n-layout-sider) {
  backdrop-filter: blur(18px);
  background: rgba(10, 22, 34, 0.2) !important;
}

:global(html.dark) .rag-shell__overlay {
  background:
    linear-gradient(135deg, rgba(4, 10, 18, 0.32), rgba(4, 10, 18, 0.74)),
    radial-gradient(circle at top left, rgba(134, 224, 255, 0.18), transparent 35%);
}

:global(html.dark) .rag-shell__panel {
  background: rgba(3, 12, 20, 0.22);
}

:global(html.dark) .rag-layout :deep(.n-layout-sider) {
  background: rgba(3, 12, 20, 0.28) !important;
}
</style>
