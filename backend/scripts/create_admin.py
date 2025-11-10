#!/usr/bin/env python3
"""
创建管理员用户脚本
"""
import sys
import os

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from application.services.auth_service import AuthService
from infrastructure.database import init_db, get_session
from infrastructure.database.models import UserRecord, UserRole

def create_admin_user():
    """创建管理员用户"""

    # 初始化数据库
    print("Initializing database...")
    init_db()

    # 管理员信息
    admin_email = "admin@fusionplatform.com"
    admin_username = "admin"
    admin_password = "admin123"  # 请在生产环境中修改
    admin_full_name = "System Administrator"

    try:
        # 检查管理员是否已存在
        session = get_session()
        try:
            existing_admin = session.query(UserRecord).filter(
                UserRecord.email == admin_email
            ).first()

            if existing_admin:
                print(f"Admin user already exists: {admin_email}")
                print(f"User ID: {existing_admin.id}")
                print(f"Role: {existing_admin.role.value if hasattr(existing_admin.role, 'value') else existing_admin.role}")
                return
        finally:
            session.close()

        # 注册管理员用户
        print(f"Creating admin user: {admin_email}")
        admin_user = AuthService.register_user(
            email=admin_email,
            username=admin_username,
            password=admin_password,
            full_name=admin_full_name
        )

        # 更新角色为管理员
        session = get_session()
        try:
            user = session.query(UserRecord).filter(UserRecord.id == admin_user.id).first()
            user.role = UserRole.ADMIN
            user.is_verified = True  # 管理员自动验证
            session.commit()

            print("✓ Admin user created successfully!")
            print(f"Email: {admin_email}")
            print(f"Username: {admin_username}")
            print(f"Password: {admin_password}")
            print(f"Role: admin")
            print(f"\nPlease change the password after first login.")

        finally:
            session.close()

    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    create_admin_user()
