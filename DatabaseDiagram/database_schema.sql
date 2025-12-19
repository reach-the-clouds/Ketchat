
-- 创建数据库
CREATE DATABASE IF NOT EXISTS face_social_ai CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci; 
USE face_social_ai; 

-- ============================= 
-- 1️⃣ 用户模块（users） 
-- ============================= 
CREATE TABLE users ( 
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '用户唯一ID', 
    username VARCHAR(50) NOT NULL UNIQUE COMMENT '用户名（唯一）', 
    password_hash VARCHAR(255) NOT NULL COMMENT '加密后的密码', 
    email VARCHAR(100) COMMENT '邮箱', 
    phone VARCHAR(20) COMMENT '手机号', 
    role ENUM('admin', 'user') DEFAULT 'user' COMMENT '用户角色：admin管理员 / user普通用户', 
    is_active BOOLEAN DEFAULT TRUE COMMENT '账号是否启用', 
    date_joined DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '注册时间', 
    last_login DATETIME COMMENT '上次登录时间',
    INDEX idx_email (email),  -- 添加邮箱索引
    INDEX idx_phone (phone),  -- 添加手机号索引
    INDEX idx_date_joined (date_joined)  -- 添加注册时间索引
) COMMENT='用户基础表'; 

-- ============================= 
-- 2️⃣ 内容存储（storage）- 存储大型二进制数据和文本数据
-- 必须在user_profile之前创建，因为user_profile引用了它
-- ============================= 
CREATE TABLE content_storage (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '存储ID',
    content_type VARCHAR(50) NOT NULL COMMENT '内容类型（face_image/face_encoding/avatar/post_content等）',
    reference_table VARCHAR(50) NOT NULL COMMENT '引用表名（face_data/user_profile/posts等）',
    reference_id BIGINT NOT NULL COMMENT '引用ID（对应表的主键）',
    content LONGTEXT COMMENT '文本内容（用于存储编码字符串、长文本等）',
    binary_content LONGBLOB COMMENT '二进制内容（用于存储图片、文件等）',
    file_size BIGINT COMMENT '文件大小（字节）',
    mime_type VARCHAR(100) COMMENT 'MIME类型（image/jpeg, image/png等）',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    UNIQUE KEY unique_reference (content_type, reference_table, reference_id),
    INDEX idx_content_type (content_type),
    INDEX idx_reference (reference_table, reference_id)  -- 添加引用索引，加速查询
) COMMENT='大型内容存储表（安全存储敏感数据如人脸图片、编码等）';

-- ============================= 
-- 3️⃣ 用户档案（user_profile） 
-- ============================= 
CREATE TABLE user_profile ( 
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '档案ID', 
    user_id BIGINT NOT NULL UNIQUE COMMENT '关联用户ID', 
    nickname VARCHAR(100) COMMENT '昵称', 
    gender ENUM('male', 'female', 'other') DEFAULT 'other' COMMENT '性别', 
    avatar_storage_id BIGINT COMMENT '头像存储ID（关联content_storage）', 
    bio VARCHAR(255) COMMENT '个人简介', 
    birthday DATE COMMENT '生日', 
    location VARCHAR(100) COMMENT '所在地', 
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间', 
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间', 
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (avatar_storage_id) REFERENCES content_storage(id) ON DELETE SET NULL,
    INDEX idx_nickname (nickname),  -- 添加昵称索引，用于搜索
    INDEX idx_location (location)   -- 添加地理位置索引，用于地区筛选
) COMMENT='用户档案表'; 

-- ============================= 
-- 4️⃣ 媒体文件（media）
-- ============================= 
CREATE TABLE media_metadata (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '媒体ID',
    file_url VARCHAR(255) NOT NULL COMMENT '文件URL',
    file_type ENUM('image', 'video', 'audio','document') NOT NULL COMMENT '文件类型',
    mime_type VARCHAR(100) NOT NULL COMMENT 'MIME类型',
    file_size BIGINT NOT NULL COMMENT '文件大小(字节)',
    width INT COMMENT '宽度(像素)',
    height INT COMMENT '高度(像素)',
    duration INT COMMENT '时长(秒)',
    thumbnail_url VARCHAR(255) COMMENT '缩略图URL',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    INDEX idx_file_type (file_type),
    INDEX idx_created_at (created_at)
) COMMENT='媒体文件元数据表';

-- ============================= 
-- 5️⃣ 人脸识别模块（face） 
-- ============================= 
CREATE TABLE face_data ( 
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '人脸数据ID', 
    user_id BIGINT NOT NULL COMMENT '关联用户ID',  -- 移除UNIQUE约束，支持多个人脸
    face_image_url VARCHAR(255) COMMENT '人脸图片存储ID（关联content_storage，类型为face_image）',  -- 存储storage ID，图片在content_storage表
    face_encoding VARCHAR(255) COMMENT '特征向量引用ID（关联content_storage，类型为face_encoding）', 
    is_primary BOOLEAN DEFAULT FALSE COMMENT '是否为主要人脸',
    registered_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '注册时间', 
    last_verified DATETIME COMMENT '上次识别时间', 
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),  -- 添加用户ID索引，用于快速查询用户的人脸
    INDEX idx_last_verified (last_verified),  -- 添加验证时间索引
    INDEX idx_is_primary (is_primary),  -- 添加主要人脸索引
    UNIQUE KEY unique_primary_face (user_id, is_primary)  -- 确保每个用户只有一个主要人脸
) COMMENT='用户人脸特征数据表（图片和编码均存储在content_storage）'; 

-- ============================= 
-- 6️⃣ 社交模块（social） 
-- ============================= 
CREATE TABLE posts ( 
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '动态ID', 
    user_id BIGINT NOT NULL COMMENT '发布者ID', 
    content VARCHAR(255) COMMENT '内容引用ID（关联content_storage）', 
    media_metadata_id BIGINT COMMENT '媒体元数据ID',
    visibility ENUM('public', 'friends', 'private') DEFAULT 'public' COMMENT '可见性', 
    likes_count INT DEFAULT 0 COMMENT '点赞数',  -- 添加计数器
    comments_count INT DEFAULT 0 COMMENT '评论数',  -- 添加计数器
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '发布时间', 
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间', 
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (media_metadata_id) REFERENCES media_metadata(id),
    INDEX idx_visibility (visibility),  -- 添加可见性索引
    INDEX idx_created_at (created_at)   -- 添加创建时间索引
) COMMENT='用户动态表'; 

CREATE TABLE comments ( 
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '评论ID', 
    post_id BIGINT NOT NULL COMMENT '对应动态ID', 
    user_id BIGINT NOT NULL COMMENT '评论者ID', 
    content TEXT NOT NULL COMMENT '评论内容', 
    parent_id BIGINT DEFAULT NULL COMMENT '父评论ID，用于回复功能',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '评论时间', 
    FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE CASCADE, 
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (parent_id) REFERENCES comments(id) ON DELETE CASCADE,
    INDEX idx_created_at (created_at)  -- 添加创建时间索引
) COMMENT='动态评论表'; 

CREATE TABLE likes ( 
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '点赞ID', 
    post_id BIGINT NOT NULL COMMENT '动态ID', 
    user_id BIGINT NOT NULL COMMENT '点赞用户ID', 
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '点赞时间', 
    UNIQUE KEY unique_like (post_id, user_id), 
    FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE CASCADE, 
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_created_at (created_at)  -- 添加创建时间索引
) COMMENT='点赞记录表'; 

CREATE TABLE friendships (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '关系ID',
    user_id BIGINT NOT NULL COMMENT '用户ID',
    friend_id BIGINT NOT NULL COMMENT '好友ID',
    status ENUM('pending', 'accepted', 'blocked') DEFAULT 'pending' COMMENT '好友状态',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    UNIQUE KEY unique_friendship (user_id, friend_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (friend_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_status (status)  -- 添加状态索引
) COMMENT='好友关系表';

-- ============================= 
-- 7️⃣ 通知系统（notifications）
-- ============================= 
CREATE TABLE notification_types (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '通知类型ID',
    type_code VARCHAR(50) NOT NULL UNIQUE COMMENT '类型代码',
    name VARCHAR(100) NOT NULL COMMENT '类型名称',
    template TEXT NOT NULL COMMENT '通知模板',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    INDEX idx_type_code (type_code)
) COMMENT='通知类型表';

CREATE TABLE notifications (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '通知ID',
    type_id INT NOT NULL COMMENT '通知类型ID',
    user_id BIGINT NOT NULL COMMENT '接收用户ID',
    sender_id BIGINT COMMENT '发送者ID',
    reference_id BIGINT COMMENT '相关内容ID',
    reference_type VARCHAR(50) COMMENT '相关内容类型(post/comment/like/friend_request)',
    content TEXT NOT NULL COMMENT '通知内容',
    is_read BOOLEAN DEFAULT FALSE COMMENT '是否已读',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    read_at DATETIME COMMENT '阅读时间',
    FOREIGN KEY (type_id) REFERENCES notification_types(id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (sender_id) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_user_read (user_id, is_read),
    INDEX idx_created_at (created_at)
) COMMENT='用户通知表';

CREATE TABLE notification_settings (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '设置ID',
    user_id BIGINT NOT NULL COMMENT '用户ID',
    type_id INT NOT NULL COMMENT '通知类型ID',
    is_enabled BOOLEAN DEFAULT TRUE COMMENT '是否启用',
    email_enabled BOOLEAN DEFAULT FALSE COMMENT '是否发送邮件',
    push_enabled BOOLEAN DEFAULT TRUE COMMENT '是否发送推送',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    UNIQUE KEY unique_user_type (user_id, type_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (type_id) REFERENCES notification_types(id)
) COMMENT='用户通知设置表';

-- =============================
-- 8️⃣ 新闻模块（news）
-- =============================
CREATE TABLE news (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '新闻ID',
    title VARCHAR(200) NOT NULL COMMENT '新闻标题',
    content TEXT NOT NULL COMMENT '新闻内容',
    source_url VARCHAR(255) COMMENT '来源链接',
    category ENUM('tech', 'science', 'ai', 'other') DEFAULT 'other' COMMENT '新闻分类',
    author VARCHAR(100) COMMENT '作者',
    cover_image VARCHAR(255) COMMENT '封面图片URL',
    views_count INT DEFAULT 0 COMMENT '浏览次数',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '发布时间',
    expire_at DATETIME GENERATED ALWAYS AS (DATE_ADD(created_at, INTERVAL 1 DAY)) STORED COMMENT '过期时间（自动计算）',
    INDEX idx_category (category),  -- 添加分类索引
    INDEX idx_expire_at (expire_at)  -- 添加过期时间索引
) COMMENT='科研新闻表（仅保存一天）';

-- =============================
-- 9️⃣ AI模块（ai_core）
-- =============================
CREATE TABLE ai_topic_summary (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT 'AI总结ID',
    summary_date DATE NOT NULL COMMENT '总结日期',
    hot_topics JSON COMMENT '热门话题列表（JSON格式）',
    sentiment_analysis JSON COMMENT '情感分析结果（JSON格式）',  -- 添加情感分析
    generated_by VARCHAR(100) DEFAULT 'n8n' COMMENT '生成来源（n8n / Django / AI模型）',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '生成时间',
    UNIQUE KEY unique_date (summary_date)  -- 确保每天只有一个总结
) COMMENT='AI自动总结的每日热门话题表';

-- =============================
-- 🔟 用户行为分析（analytics）
-- =============================
CREATE TABLE user_activities (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '活动ID',
    user_id BIGINT NOT NULL COMMENT '用户ID',
    activity_type VARCHAR(50) NOT NULL COMMENT '活动类型',
    target_type VARCHAR(50) COMMENT '目标类型',
    target_id BIGINT COMMENT '目标ID',
    device_info JSON COMMENT '设备信息',
    location_info JSON COMMENT '位置信息',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '活动时间',
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_type (user_id, activity_type),
    INDEX idx_created_at (created_at)
) COMMENT='用户活动记录表';

CREATE TABLE user_preferences (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '偏好ID',
    user_id BIGINT NOT NULL COMMENT '用户ID',
    preference_type VARCHAR(50) NOT NULL COMMENT '偏好类型',
    preference_value JSON NOT NULL COMMENT '偏好值',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    UNIQUE KEY unique_user_pref (user_id, preference_type),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) COMMENT='用户偏好表';

-- =============================
-- 1️⃣1️⃣ 系统日志模块（logs）
-- =============================
CREATE TABLE system_logs (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '日志ID',
    user_id BIGINT COMMENT '关联用户',
    action_type VARCHAR(100) COMMENT '操作类型',
    description TEXT COMMENT '描述信息',
    ip_address VARCHAR(45) COMMENT 'IP地址',  -- 添加IP地址字段
    user_agent VARCHAR(255) COMMENT '用户代理',  -- 添加用户代理字段
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '操作时间',
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_action_type (action_type),  -- 添加操作类型索引
    INDEX idx_created_at (created_at),    -- 添加创建时间索引
    INDEX idx_ip_address (ip_address)     -- 添加IP地址索引
) COMMENT='系统操作日志表';

-- ============================= 
-- 1️⃣2️⃣ 消息模块（messages）
-- ============================= 
-- 会话表
CREATE TABLE conversations (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '会话ID',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    conversation_type ENUM('normal', 'private') DEFAULT 'normal' COMMENT '会话类型：normal普通 / private私密',
    last_message_at DATETIME COMMENT '最后一条消息时间',
    INDEX idx_updated_at (updated_at),
    INDEX idx_last_message_at (last_message_at)
) COMMENT='会话表';

-- 会话参与者表（支持多人会话）
CREATE TABLE conversation_participants (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '参与者ID',
    conversation_id BIGINT NOT NULL COMMENT '会话ID',
    user_id BIGINT NOT NULL COMMENT '用户ID',
    unread_count INT DEFAULT 0 COMMENT '未读消息数',
    last_read_at DATETIME COMMENT '最后阅读时间',
    joined_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '加入时间',
    is_deleted BOOLEAN DEFAULT FALSE COMMENT '是否删除（软删除）',
    UNIQUE KEY unique_conversation_user (conversation_id, user_id),
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_unread (user_id, unread_count),
    INDEX idx_conversation (conversation_id)
) COMMENT='会话参与者表';

-- 消息表
CREATE TABLE messages (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '消息ID',
    conversation_id BIGINT NOT NULL COMMENT '会话ID',
    sender_id BIGINT NOT NULL COMMENT '发送者ID',
    content TEXT NOT NULL COMMENT '消息内容',
    message_type ENUM('text', 'image', 'file', 'system') DEFAULT 'text' COMMENT '消息类型',
    media_url VARCHAR(255) COMMENT '媒体文件URL（图片/文件）',
    is_recalled BOOLEAN DEFAULT FALSE COMMENT '是否已撤回',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '发送时间',
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE,
    FOREIGN KEY (sender_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_conversation_time (conversation_id, created_at),
    INDEX idx_sender (sender_id)
) COMMENT='消息表';

-- 消息已读状态表
CREATE TABLE message_reads (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '已读记录ID',
    message_id BIGINT NOT NULL COMMENT '消息ID',
    user_id BIGINT NOT NULL COMMENT '用户ID',
    read_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '阅读时间',
    UNIQUE KEY unique_message_user (message_id, user_id),
    FOREIGN KEY (message_id) REFERENCES messages(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_message (message_id),
    INDEX idx_user (user_id)
) COMMENT='消息已读状态表';

-- ============================= 
-- 初始化数据
-- ============================= 
-- 初始化通知类型
INSERT INTO notification_types (type_code, name, template) VALUES
('friend_request', '好友请求', '{sender_name} 向您发送了好友请求'),
('friend_accept', '好友接受', '{sender_name} 接受了您的好友请求'),
('post_like', '动态点赞', '{sender_name} 赞了您的动态'),
('post_comment', '动态评论', '{sender_name} 评论了您的动态: {comment_preview}'),
('comment_reply', '评论回复', '{sender_name} 回复了您的评论: {reply_preview}'),
('new_message', '新消息', '{sender_name} 给您发送了一条消息');

-- ============================= 
-- 自动化维护
-- ============================= 
-- 删除旧事件（如果存在）
DROP EVENT IF EXISTS clean_expired_data;

-- 创建清理事件
DELIMITER //
CREATE EVENT clean_expired_data
ON SCHEDULE EVERY 1 DAY
DO
BEGIN
    -- 清理过期新闻
    DELETE FROM news WHERE expire_at < NOW();
    -- 清理7天前的活动记录
    DELETE FROM user_activities WHERE created_at < DATE_SUB(NOW(), INTERVAL 7 DAY);
    -- 清理已读通知（30天前）
    DELETE FROM notifications WHERE is_read = TRUE AND created_at < DATE_SUB(NOW(), INTERVAL 30 DAY);
END //
DELIMITER ;
-- 通用附件关联表（不干扰任何现有表）
CREATE TABLE attachments (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    attachable_type VARCHAR(50) NOT NULL COMMENT '关联类型(post/comment/message)',
    attachable_id BIGINT NOT NULL COMMENT '关联ID',
    media_metadata_id BIGINT NOT NULL COMMENT '媒体ID',
    sort_order INT DEFAULT 0 COMMENT '排序',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (media_metadata_id) REFERENCES media_metadata(id) ON DELETE CASCADE,
    INDEX idx_attachable (attachable_type, attachable_id),
    INDEX idx_created_at (created_at)
) COMMENT='通用附件关联表';

-- 使用方法：查询时JOIN即可，原表无需任何改动