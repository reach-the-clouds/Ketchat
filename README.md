# Ketchat - 智能社交平台

## 项目概述

Ketchat 是一个基于人脸识别的智能社交平台，集成了社交、聊天、新闻和AI功能。该平台允许用户通过人脸识别进行身份验证，分享动态，与好友聊天，获取最新科技新闻，并利用AI技术分析社交数据。

## 技术架构

### 前端技术栈
- **框架**: Vue 3.5.22
- **构建工具**: Vite 7.1.11
- **UI库**: Element Plus 2.11.5
- **路由**: Vue Router 4.6.3
- **HTTP客户端**: Axios 1.13.2
- **图表库**: ECharts 6.0.0
- **开发语言**: TypeScript 5.9.0

### 后端技术栈
- **框架**: Django 5.2.7
- **API**: Django REST Framework
- **认证**: JWT (JSON Web Tokens)
- **WebSocket**: Django Channels
- **数据库**: MySQL
- **缓存**: Redis
- **文件处理**: Django Media Files

### 部署与自动化
- **容器化**: Docker & Docker Compose
- **自动化工作流**: N8N
- **邮件服务**: SMTP (QQ邮箱)

## 项目结构

```
Ketchat/
├── DatabaseDiagram/        # 数据库设计文档
├── Front/                  # 前端项目
│   └── Front/
│       ├── src/
│       │   ├── api/       # API请求封装
│       │   ├── layouts/   # 布局组件
│       │   ├── modules/   # 功能模块
│       │   ├── router/    # 路由配置
│       │   ├── stores/    # 状态管理
│       │   ├── utils/     # 工具函数
│       │   └── views/     # 页面视图
│       └── package.json
├── back/                   # 后端项目
│   ├── admin_panel/        # 管理面板
│   ├── back/              # Django核心配置
│   ├── chat/              # 聊天模块
│   ├── face/              # 人脸识别模块
│   ├── news/              # 新闻模块
│   ├── social/            # 社交模块
│   └── users/             # 用户模块
├── docker-compose.yml     # Docker容器编排
└── n8n-backups/           # N8N工作流备份
```

## 核心功能模块

### 1. 用户模块 (users)
- 用户注册、登录、认证
- 用户资料管理
- 权限控制
- JWT令牌管理

### 2. 人脸识别模块 (face)
- 人脸注册与识别
- 活体检测
- 人脸特征编码与比对
- 实时人脸追踪

### 3. 社交模块 (social)
- 动态发布与浏览
- 点赞、评论、分享
- 好友关系管理
- 通知系统

### 4. 聊天模块 (chat)
- 实时消息收发
- 群聊与私聊
- 消息已读状态
- 文件分享

### 5. 新闻模块 (news)
- 科技新闻抓取
- 新闻分类展示
- AI自动摘要
- 过期数据自动清理

### 6. 管理面板 (admin_panel)
- 用户管理
- 内容审核
- 系统监控
- 数据统计

## 数据库设计

数据库采用MySQL设计，包含以下主要表结构：

1. **用户相关表**
   - `users`: 用户基本信息
   - `user_profile`: 用户详细资料
   - `face_data`: 人脸特征数据

2. **内容存储表**
   - `content_storage`: 大型内容存储
   - `media_metadata`: 媒体文件元数据

3. **社交相关表**
   - `posts`: 用户动态
   - `comments`: 评论
   - `likes`: 点赞记录
   - `friendships`: 好友关系

4. **聊天相关表**
   - `conversations`: 会话
   - `conversation_participants`: 会话参与者
   - `messages`: 消息
   - `message_reads`: 消息已读状态

5. **系统相关表**
   - `notifications`: 通知
   - `notification_types`: 通知类型
   - `notification_settings`: 通知设置
   - `system_logs`: 系统日志

详细数据库设计请参考 `DatabaseDiagram/database_schema.sql` 文件。

## 部署指南

### 环境要求
- Node.js: ^20.19.0 || >=22.12.0
- Python: 3.8+
- MySQL: 5.7+
- Redis: 6.0+

### 本地开发环境搭建

1. **后端设置**
```bash
cd back
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

2. **前端设置**
```bash
cd Front/Front
npm install
npm run dev
```

3. **数据库设置**
```bash
mysql -u root -p
source DatabaseDiagram/database_schema.sql
```

4. **Redis设置**
```bash
redis-server
```

### Docker部署

项目提供了Docker Compose配置，可以快速部署Redis和N8N服务：

```bash
docker-compose up -d
```

## API文档

API文档可以通过访问后端服务获取，通常位于：
- 开发环境: `http://localhost:8000/api/docs/`
- 生产环境: `http://your-domain/api/docs/`

## 主要特性

1. **人脸识别登录**
   - 基于深度学习的人脸检测与识别
   - 活体检测防止照片攻击
   - 支持多角度、多光照条件下的识别

2. **实时聊天**
   - 基于WebSocket的实时通信
   - 支持文字、图片、文件等多种消息类型
   - 群聊与私聊功能

3. **智能社交**
   - 动态发布与互动
   - 好友关系管理
   - 个性化推荐

4. **新闻聚合**
   - 自动抓取科技新闻
   - AI自动分类与摘要
   - 过期数据自动清理

5. **数据分析**
   - 用户行为分析
   - 社交网络分析
   - 可视化数据展示

## 开发规范

1. **代码风格**
   - 前端遵循ESLint + Prettier规范
   - 后端遵循PEP8规范

2. **提交规范**
   - 使用语义化提交信息
   - 每个功能分支独立开发

3. **文档规范**
   - API文档使用Swagger/OpenAPI
   - 代码注释使用JSDoc(前端)和docstring(后端)

## 许可证

本项目采用MIT许可证，详见LICENSE文件。

## 联系方式

- 项目维护者: [维护者姓名]
- 邮箱: [联系邮箱]
- 问题反馈: [GitHub Issues链接]

## 致谢

感谢所有为这个项目做出贡献的开发者和社区成员。
