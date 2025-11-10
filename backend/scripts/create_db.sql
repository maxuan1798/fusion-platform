-- 创建数据库脚本
-- 使用方法: mysql -u root -p < create_db.sql

-- 创建数据库
CREATE DATABASE IF NOT EXISTS fusion_platform CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- 创建用户（可选）
-- CREATE USER IF NOT EXISTS 'fusion_user'@'localhost' IDENTIFIED BY 'your_password';
-- GRANT ALL PRIVILEGES ON fusion_platform.* TO 'fusion_user'@'localhost';
-- FLUSH PRIVILEGES;

-- 使用数据库
USE fusion_platform;

-- 显示数据库信息
SELECT 'Database fusion_platform created successfully!' AS message;
