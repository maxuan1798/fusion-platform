"""
认证 API 路由
实现 OAuth 2.0 认证接口
"""
from flask import Blueprint, request, jsonify
from application.services.auth_service import AuthService
from functools import wraps
import logging

logger = logging.getLogger(__name__)

auth_bp = Blueprint('auth', __name__, url_prefix='/api/v1/auth')


def token_required(f):
    """
    JWT Token 验证装饰器
    用于保护需要认证的端点
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None

        # 从 Authorization header 获取 token
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            try:
                token = auth_header.split(" ")[1]  # Bearer <token>
            except IndexError:
                return jsonify({
                    'success': False,
                    'message': 'Invalid token format'
                }), 401

        if not token:
            return jsonify({
                'success': False,
                'message': 'Token is missing'
            }), 401

        # 验证 token
        payload = AuthService.verify_access_token(token)
        if not payload:
            return jsonify({
                'success': False,
                'message': 'Token is invalid or expired'
            }), 401

        # 将用户信息传递给路由函数
        return f(payload, *args, **kwargs)

    return decorated


def admin_required(f):
    """
    管理员权限验证装饰器
    """
    @wraps(f)
    @token_required
    def decorated(payload, *args, **kwargs):
        if payload.get('role') != 'admin':
            return jsonify({
                'success': False,
                'message': 'Admin permission required'
            }), 403

        return f(payload, *args, **kwargs)

    return decorated


@auth_bp.route('/login', methods=['POST'])
def login():
    """
    用户登录
    ---
    tags:
      - Auth
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - email
            - password
          properties:
            email:
              type: string
              example: user@example.com
              description: 用户邮箱
            password:
              type: string
              example: password123
              description: 用户密码
    responses:
      200:
        description: 登录成功
        schema:
          type: object
          properties:
            access_token:
              type: string
              description: 访问令牌
            refresh_token:
              type: string
              description: 刷新令牌
            token_type:
              type: string
              example: Bearer
            expires_in:
              type: integer
              example: 3600
            user:
              type: object
              properties:
                id:
                  type: integer
                email:
                  type: string
                username:
                  type: string
                full_name:
                  type: string
                role:
                  type: string
                avatar_url:
                  type: string
      400:
        description: 缺少必需参数
      401:
        description: 邮箱或密码错误
      500:
        description: 服务器错误
    """
    try:
        data = request.get_json()

        # 验证请求参数
        if not data or not data.get('email') or not data.get('password'):
            return jsonify({
                'success': False,
                'message': 'Email and password are required'
            }), 400

        email = data.get('email')
        password = data.get('password')

        # 认证用户
        user = AuthService.authenticate_user(email, password)

        if not user:
            return jsonify({
                'success': False,
                'message': 'Invalid email or password'
            }), 401

        # 生成访问令牌
        access_token = AuthService.generate_access_token(
            user_id=user.id,
            email=user.email,
            role=user.role.value if hasattr(user.role, 'value') else user.role
        )

        # 生成刷新令牌
        user_agent = request.headers.get('User-Agent')
        ip_address = request.remote_addr
        refresh_token = AuthService.generate_refresh_token(
            user_id=user.id,
            user_agent=user_agent,
            ip_address=ip_address
        )

        logger.info(f"User logged in: {email}")

        return jsonify({
            'access_token': access_token,
            'refresh_token': refresh_token,
            'token_type': 'Bearer',
            'expires_in': 3600,  # 1 hour in seconds
            'user': {
                'id': user.id,
                'email': user.email,
                'username': user.username,
                'full_name': user.full_name,
                'role': user.role.value if hasattr(user.role, 'value') else user.role,
                'avatar_url': user.avatar_url
            }
        }), 200

    except Exception as e:
        logger.error(f"Login error: {e}")
        return jsonify({
            'success': False,
            'message': 'Login failed',
            'error': str(e)
        }), 500


@auth_bp.route('/register', methods=['POST'])
def register():
    """
    用户注册
    ---
    tags:
      - Auth
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - email
            - username
            - password
          properties:
            email:
              type: string
              example: user@example.com
              description: 用户邮箱
            username:
              type: string
              example: johndoe
              description: 用户名
            password:
              type: string
              example: password123
              description: 密码（至少6位）
            full_name:
              type: string
              example: John Doe
              description: 全名（可选）
    responses:
      201:
        description: 注册成功
        schema:
          type: object
          properties:
            success:
              type: boolean
            message:
              type: string
            user:
              type: object
      400:
        description: 参数验证失败
      409:
        description: 邮箱或用户名已存在
      500:
        description: 服务器错误
    """
    try:
        data = request.get_json()

        # 验证请求参数
        if not data or not all(k in data for k in ['email', 'username', 'password']):
            return jsonify({
                'success': False,
                'message': 'Email, username and password are required'
            }), 400

        email = data.get('email')
        username = data.get('username')
        password = data.get('password')
        full_name = data.get('full_name')

        # 验证密码强度
        if len(password) < 6:
            return jsonify({
                'success': False,
                'message': 'Password must be at least 6 characters long'
            }), 400

        # 注册用户
        try:
            user = AuthService.register_user(
                email=email,
                username=username,
                password=password,
                full_name=full_name
            )

            logger.info(f"New user registered: {email}")

            return jsonify({
                'success': True,
                'message': 'User registered successfully',
                'user': {
                    'id': user.id,
                    'email': user.email,
                    'username': user.username,
                    'full_name': user.full_name
                }
            }), 201

        except ValueError as e:
            # 邮箱或用户名已存在
            return jsonify({
                'success': False,
                'message': str(e)
            }), 409

    except Exception as e:
        logger.error(f"Registration error: {e}")
        return jsonify({
            'success': False,
            'message': 'Registration failed',
            'error': str(e)
        }), 500


@auth_bp.route('/refresh', methods=['POST'])
def refresh():
    """
    刷新访问令牌
    ---
    tags:
      - Auth
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - refresh_token
          properties:
            refresh_token:
              type: string
              description: 刷新令牌
    responses:
      200:
        description: 令牌刷新成功
        schema:
          type: object
          properties:
            access_token:
              type: string
            token_type:
              type: string
            expires_in:
              type: integer
      400:
        description: 缺少刷新令牌
      401:
        description: 刷新令牌无效或已过期
      404:
        description: 用户不存在
      500:
        description: 服务器错误
    """
    try:
        data = request.get_json()

        if not data or not data.get('refresh_token'):
            return jsonify({
                'success': False,
                'message': 'Refresh token is required'
            }), 400

        refresh_token = data.get('refresh_token')

        # 验证刷新令牌
        user_id = AuthService.verify_refresh_token(refresh_token)

        if not user_id:
            return jsonify({
                'success': False,
                'message': 'Invalid or expired refresh token'
            }), 401

        # 获取用户信息
        user = AuthService.get_user_by_id(user_id)

        if not user:
            return jsonify({
                'success': False,
                'message': 'User not found'
            }), 404

        # 生成新的访问令牌
        access_token = AuthService.generate_access_token(
            user_id=user.id,
            email=user.email,
            role=user.role.value if hasattr(user.role, 'value') else user.role
        )

        return jsonify({
            'access_token': access_token,
            'token_type': 'Bearer',
            'expires_in': 3600
        }), 200

    except Exception as e:
        logger.error(f"Token refresh error: {e}")
        return jsonify({
            'success': False,
            'message': 'Token refresh failed',
            'error': str(e)
        }), 500


@auth_bp.route('/logout', methods=['POST'])
@token_required
def logout(payload):
    """
    用户登出
    ---
    tags:
      - Auth
    security:
      - Bearer: []
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - refresh_token
          properties:
            refresh_token:
              type: string
              description: 要撤销的刷新令牌
    responses:
      200:
        description: 登出成功
        schema:
          type: object
          properties:
            success:
              type: boolean
            message:
              type: string
      400:
        description: 缺少刷新令牌
      401:
        description: 未授权
      404:
        description: 令牌不存在
      500:
        description: 服务器错误
    """
    try:
        data = request.get_json()

        if not data or not data.get('refresh_token'):
            return jsonify({
                'success': False,
                'message': 'Refresh token is required'
            }), 400

        refresh_token = data.get('refresh_token')

        # 撤销刷新令牌
        success = AuthService.revoke_refresh_token(refresh_token)

        if success:
            logger.info(f"User logged out: {payload.get('email')}")
            return jsonify({
                'success': True,
                'message': 'Logged out successfully'
            }), 200
        else:
            return jsonify({
                'success': False,
                'message': 'Token not found'
            }), 404

    except Exception as e:
        logger.error(f"Logout error: {e}")
        return jsonify({
            'success': False,
            'message': 'Logout failed',
            'error': str(e)
        }), 500


@auth_bp.route('/reset-password/request', methods=['POST'])
def request_password_reset():
    """
    请求密码重置
    ---
    tags:
      - Auth
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - email
          properties:
            email:
              type: string
              example: user@example.com
              description: 用户邮箱
    responses:
      200:
        description: 重置请求已处理
        schema:
          type: object
          properties:
            success:
              type: boolean
            message:
              type: string
            reset_token:
              type: string
              description: 重置令牌（仅开发环境）
      400:
        description: 缺少邮箱参数
      500:
        description: 服务器错误
    """
    try:
        data = request.get_json()

        if not data or not data.get('email'):
            return jsonify({
                'success': False,
                'message': 'Email is required'
            }), 400

        email = data.get('email')

        # 生成重置令牌
        reset_token = AuthService.generate_reset_token(email)

        if not reset_token:
            # 即使用户不存在，也返回成功（安全考虑）
            return jsonify({
                'success': True,
                'message': 'If the email exists, a password reset link has been sent'
            }), 200

        # 生产环境应该发送邮件
        # TODO: 集成邮件服务发送重置链接

        logger.info(f"Password reset requested for: {email}")

        # 开发环境直接返回 token（生产环境应该移除）
        return jsonify({
            'success': True,
            'message': 'Password reset token generated',
            'reset_token': reset_token  # 生产环境应该移除此字段
        }), 200

    except Exception as e:
        logger.error(f"Password reset request error: {e}")
        return jsonify({
            'success': False,
            'message': 'Password reset request failed',
            'error': str(e)
        }), 500


@auth_bp.route('/reset-password/confirm', methods=['POST'])
def confirm_password_reset():
    """
    确认密码重置
    ---
    tags:
      - Auth
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - reset_token
            - new_password
          properties:
            reset_token:
              type: string
              description: 重置令牌
            new_password:
              type: string
              example: newpassword123
              description: 新密码（至少6位）
    responses:
      200:
        description: 密码重置成功
        schema:
          type: object
          properties:
            success:
              type: boolean
            message:
              type: string
      400:
        description: 参数错误或令牌无效
      500:
        description: 服务器错误
    """
    try:
        data = request.get_json()

        if not data or not all(k in data for k in ['reset_token', 'new_password']):
            return jsonify({
                'success': False,
                'message': 'Reset token and new password are required'
            }), 400

        reset_token = data.get('reset_token')
        new_password = data.get('new_password')

        # 验证密码强度
        if len(new_password) < 6:
            return jsonify({
                'success': False,
                'message': 'Password must be at least 6 characters long'
            }), 400

        # 重置密码
        success = AuthService.reset_password(reset_token, new_password)

        if success:
            logger.info("Password reset successfully")
            return jsonify({
                'success': True,
                'message': 'Password reset successfully'
            }), 200
        else:
            return jsonify({
                'success': False,
                'message': 'Invalid or expired reset token'
            }), 400

    except Exception as e:
        logger.error(f"Password reset confirmation error: {e}")
        return jsonify({
            'success': False,
            'message': 'Password reset failed',
            'error': str(e)
        }), 500


@auth_bp.route('/me', methods=['GET'])
@token_required
def get_current_user(payload):
    """
    获取当前用户信息
    ---
    tags:
      - Auth
    security:
      - Bearer: []
    responses:
      200:
        description: 成功获取用户信息
        schema:
          type: object
          properties:
            success:
              type: boolean
            user:
              type: object
              properties:
                id:
                  type: integer
                email:
                  type: string
                username:
                  type: string
                full_name:
                  type: string
                role:
                  type: string
                avatar_url:
                  type: string
      401:
        description: 未授权
      404:
        description: 用户不存在
      500:
        description: 服务器错误
    """
    try:
        user_id = int(payload.get('sub'))
        user = AuthService.get_user_by_id(user_id)

        if not user:
            return jsonify({
                'success': False,
                'message': 'User not found'
            }), 404

        return jsonify({
            'success': True,
            'user': user.to_dict()
        }), 200

    except Exception as e:
        logger.error(f"Get current user error: {e}")
        return jsonify({
            'success': False,
            'message': 'Failed to get user information',
            'error': str(e)
        }), 500


@auth_bp.route('/change-password', methods=['POST'])
@token_required
def change_password(payload):
    """
    修改密码
    ---
    tags:
      - Auth
    security:
      - Bearer: []
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - old_password
            - new_password
          properties:
            old_password:
              type: string
              description: 旧密码
            new_password:
              type: string
              example: newpassword123
              description: 新密码（至少6位）
    responses:
      200:
        description: 密码修改成功
        schema:
          type: object
          properties:
            success:
              type: boolean
            message:
              type: string
      400:
        description: 参数验证失败
      401:
        description: 旧密码错误或未授权
      404:
        description: 用户不存在
      500:
        description: 服务器错误
    """
    try:
        data = request.get_json()

        if not data or not all(k in data for k in ['old_password', 'new_password']):
            return jsonify({
                'success': False,
                'message': 'Old password and new password are required'
            }), 400

        old_password = data.get('old_password')
        new_password = data.get('new_password')

        # 验证新密码强度
        if len(new_password) < 6:
            return jsonify({
                'success': False,
                'message': 'Password must be at least 6 characters long'
            }), 400

        # 获取用户
        user_id = int(payload.get('sub'))
        user = AuthService.get_user_by_id(user_id)

        if not user:
            return jsonify({
                'success': False,
                'message': 'User not found'
            }), 404

        # 验证旧密码
        if not AuthService.verify_password(old_password, user.password_hash):
            return jsonify({
                'success': False,
                'message': 'Invalid old password'
            }), 401

        # 更新密码
        from infrastructure.database import get_session
        session = get_session()
        try:
            user.password_hash = AuthService.hash_password(new_password)
            session.commit()

            # 撤销所有刷新令牌
            AuthService.revoke_all_user_tokens(user_id)

            logger.info(f"Password changed for user: {user.email}")

            return jsonify({
                'success': True,
                'message': 'Password changed successfully. Please login again.'
            }), 200

        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    except Exception as e:
        logger.error(f"Change password error: {e}")
        return jsonify({
            'success': False,
            'message': 'Password change failed',
            'error': str(e)
        }), 500
