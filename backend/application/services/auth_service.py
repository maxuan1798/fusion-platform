"""
认证服务
处理用户认证、JWT Token 生成和验证
"""
import jwt
import bcrypt
import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict
from infrastructure.database import get_session
from infrastructure.database.models import UserRecord, UserRole, RefreshTokenRecord
import logging

logger = logging.getLogger(__name__)

# JWT 配置
JWT_SECRET_KEY = "your-secret-key-change-in-production"  # 生产环境应使用环境变量
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60  # 1小时
REFRESH_TOKEN_EXPIRE_DAYS = 30  # 30天


class AuthService:
    """认证服务类"""

    @staticmethod
    def hash_password(password: str) -> str:
        """哈希密码"""
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

    @staticmethod
    def verify_password(password: str, password_hash: str) -> bool:
        """验证密码"""
        try:
            return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))
        except Exception as e:
            logger.error(f"Password verification error: {e}")
            return False

    @staticmethod
    def generate_access_token(user_id: int, email: str, role: str) -> str:
        """生成访问令牌（Access Token）"""
        payload = {
            "sub": str(user_id),
            "email": email,
            "role": role,
            "type": "access",
            "exp": datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
            "iat": datetime.utcnow()
        }
        return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)

    @staticmethod
    def generate_refresh_token(user_id: int, user_agent: Optional[str] = None, ip_address: Optional[str] = None) -> str:
        """生成刷新令牌（Refresh Token）并存储到数据库"""
        session = get_session()
        try:
            # 生成随机令牌
            token = secrets.token_urlsafe(64)

            # 创建刷新令牌记录
            refresh_token = RefreshTokenRecord(
                user_id=user_id,
                token=token,
                expires_at=datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
                user_agent=user_agent,
                ip_address=ip_address
            )

            session.add(refresh_token)
            session.commit()

            logger.info(f"Generated refresh token for user {user_id}")
            return token

        except Exception as e:
            session.rollback()
            logger.error(f"Error generating refresh token: {e}")
            raise
        finally:
            session.close()

    @staticmethod
    def verify_access_token(token: str) -> Optional[Dict]:
        """验证访问令牌"""
        try:
            payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])

            # 验证令牌类型
            if payload.get("type") != "access":
                return None

            return payload

        except jwt.ExpiredSignatureError:
            logger.warning("Access token expired")
            return None
        except jwt.InvalidTokenError as e:
            logger.warning(f"Invalid access token: {e}")
            return None

    @staticmethod
    def verify_refresh_token(token: str) -> Optional[int]:
        """验证刷新令牌并返回用户ID"""
        session = get_session()
        try:
            # 从数据库查找令牌
            refresh_token = session.query(RefreshTokenRecord).filter(
                RefreshTokenRecord.token == token,
                RefreshTokenRecord.is_revoked == False,
                RefreshTokenRecord.expires_at > datetime.utcnow()
            ).first()

            if not refresh_token:
                return None

            return refresh_token.user_id

        finally:
            session.close()

    @staticmethod
    def revoke_refresh_token(token: str) -> bool:
        """撤销刷新令牌"""
        session = get_session()
        try:
            refresh_token = session.query(RefreshTokenRecord).filter(
                RefreshTokenRecord.token == token
            ).first()

            if refresh_token:
                refresh_token.is_revoked = True
                session.commit()
                logger.info(f"Revoked refresh token for user {refresh_token.user_id}")
                return True

            return False

        except Exception as e:
            session.rollback()
            logger.error(f"Error revoking refresh token: {e}")
            return False
        finally:
            session.close()

    @staticmethod
    def revoke_all_user_tokens(user_id: int) -> int:
        """撤销用户的所有刷新令牌"""
        session = get_session()
        try:
            count = session.query(RefreshTokenRecord).filter(
                RefreshTokenRecord.user_id == user_id,
                RefreshTokenRecord.is_revoked == False
            ).update({"is_revoked": True})

            session.commit()
            logger.info(f"Revoked {count} tokens for user {user_id}")
            return count

        except Exception as e:
            session.rollback()
            logger.error(f"Error revoking user tokens: {e}")
            return 0
        finally:
            session.close()

    @staticmethod
    def register_user(email: str, username: str, password: str, full_name: Optional[str] = None) -> UserRecord:
        """注册新用户"""
        session = get_session()
        try:
            # 检查邮箱是否已存在
            existing_email = session.query(UserRecord).filter(UserRecord.email == email).first()
            if existing_email:
                raise ValueError("邮箱已被注册")

            # 检查用户名是否已存在
            existing_username = session.query(UserRecord).filter(UserRecord.username == username).first()
            if existing_username:
                raise ValueError("用户名已被占用")

            # 创建新用户
            user = UserRecord(
                email=email,
                username=username,
                password_hash=AuthService.hash_password(password),
                full_name=full_name,
                role=UserRole.USER,
                is_active=True,
                is_verified=False
            )

            session.add(user)
            session.commit()
            session.refresh(user)

            logger.info(f"Registered new user: {email}")
            return user

        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    @staticmethod
    def authenticate_user(email: str, password: str) -> Optional[UserRecord]:
        """验证用户凭据"""
        session = get_session()
        try:
            # 查找用户
            user = session.query(UserRecord).filter(UserRecord.email == email).first()

            if not user:
                logger.warning(f"Login attempt for non-existent user: {email}")
                return None

            # 验证密码
            if not AuthService.verify_password(password, user.password_hash):
                logger.warning(f"Invalid password for user: {email}")
                return None

            # 检查账户状态
            if not user.is_active:
                logger.warning(f"Login attempt for inactive user: {email}")
                return None

            # 更新最后登录时间
            user.last_login = datetime.utcnow()
            session.commit()
            session.refresh(user)

            logger.info(f"User authenticated: {email}")
            return user

        finally:
            session.close()

    @staticmethod
    def get_user_by_id(user_id: int) -> Optional[UserRecord]:
        """根据ID获取用户"""
        session = get_session()
        try:
            return session.query(UserRecord).filter(UserRecord.id == user_id).first()
        finally:
            session.close()

    @staticmethod
    def get_user_by_email(email: str) -> Optional[UserRecord]:
        """根据邮箱获取用户"""
        session = get_session()
        try:
            return session.query(UserRecord).filter(UserRecord.email == email).first()
        finally:
            session.close()

    @staticmethod
    def generate_reset_token(email: str) -> Optional[str]:
        """生成密码重置令牌"""
        session = get_session()
        try:
            user = session.query(UserRecord).filter(UserRecord.email == email).first()

            if not user:
                return None

            # 生成重置令牌
            reset_token = secrets.token_urlsafe(32)
            user.reset_token = reset_token
            user.reset_token_expires = datetime.utcnow() + timedelta(hours=1)  # 1小时有效

            session.commit()

            logger.info(f"Generated reset token for user: {email}")
            return reset_token

        except Exception as e:
            session.rollback()
            logger.error(f"Error generating reset token: {e}")
            return None
        finally:
            session.close()

    @staticmethod
    def reset_password(reset_token: str, new_password: str) -> bool:
        """使用重置令牌重置密码"""
        session = get_session()
        try:
            user = session.query(UserRecord).filter(
                UserRecord.reset_token == reset_token,
                UserRecord.reset_token_expires > datetime.utcnow()
            ).first()

            if not user:
                logger.warning(f"Invalid or expired reset token")
                return False

            # 保存user_id和email用于后续操作
            user_id = user.id
            user_email = user.email

            # 更新密码
            user.password_hash = AuthService.hash_password(new_password)
            user.reset_token = None
            user.reset_token_expires = None

            session.commit()
            session.close()

            # 撤销所有刷新令牌（在session关闭后）
            AuthService.revoke_all_user_tokens(user_id)

            logger.info(f"Password reset for user: {user_email}")
            return True

        except Exception as e:
            session.rollback()
            logger.error(f"Error resetting password: {e}")
            return False
        finally:
            if session and session.is_active:
                session.close()

    @staticmethod
    def clean_expired_tokens():
        """清理过期的刷新令牌"""
        session = get_session()
        try:
            count = session.query(RefreshTokenRecord).filter(
                RefreshTokenRecord.expires_at < datetime.utcnow()
            ).delete()

            session.commit()
            logger.info(f"Cleaned {count} expired refresh tokens")
            return count

        except Exception as e:
            session.rollback()
            logger.error(f"Error cleaning expired tokens: {e}")
            return 0
        finally:
            session.close()
