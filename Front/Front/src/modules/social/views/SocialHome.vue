<template>
  <div class="social-home">
    <el-row :gutter="20">
      <!-- 左侧：好友列表 -->
      <el-col :span="6">
        <FriendsList />
      </el-col>

      <!-- 中间：动态流 -->
      <el-col :span="12">
        <PostFeed />
      </el-col>

      <!-- 右侧：用户信息和快捷操作 -->
      <el-col :span="6">
        <UserWidget />
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import FriendsList from '../components/FriendsList.vue'
import PostFeed from '../components/PostFeed.vue'
import UserWidget from '../components/UserWidget.vue'
</script>

<style scoped>
.social-home {
  padding: 20px;
  background-color: #f5f7fa;
  min-height: 100vh;
}
</style>


