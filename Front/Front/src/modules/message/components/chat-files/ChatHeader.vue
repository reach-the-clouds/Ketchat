<template>
  <div class="chat-header">
    <div class="header-left">
      <el-avatar :size="40" :src="avatar">
        {{ name?.[0] }}
      </el-avatar>
      <div class="header-info">
        <div class="header-name">{{ name }}</div>
        <div class="header-status" :class="{ 'status-online': online }">
          {{ online ? '在线' : '离线' }}
        </div>
      </div>
    </div>
    <div class="header-actions">
      <el-button text circle @click="$emit('close')">
        <el-icon :size="20"><Close /></el-icon>
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { Close } from '@element-plus/icons-vue'

const props = defineProps<{ name: string; avatar: string; online: boolean }>()
</script>

<style scoped>
.chat-header { display: flex; justify-content: space-between; align-items: center; padding: 10px 18px; background: #fff; border-bottom: 1px solid #e4e7ed; box-shadow: 0 1px 4px rgba(0, 0, 0, 0.04); }
.header-left { display: flex; align-items: center; gap: 12px; }
.header-info { display: flex; flex-direction: column; gap: 2px; }
.header-name { font-size: 16px; font-weight: 600; color: #303133; }
.header-status { font-size: 12px; color: #909399; transition: color 0.3s; }
.header-status.status-online { color: #67c23a; }
.header-actions { display: flex; gap: 8px; }
</style>

