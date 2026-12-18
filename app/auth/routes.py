from flask import request, jsonify, current_app
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    jwt_required,
    get_jwt_identity,
    get_jwt
)

from app.auth import auth_bp
from app.models.user import User, Role
from app.extensions import db, jwt
from app.schemas.user_schema import UserSchema, UserRegisterSchema
from app.utils.response import ApiResponse


# 用户模式实例
user_schema = UserSchema()
user_register_schema = UserRegisterSchema()


# JWT令牌黑名单（用于注销）
JWT_BLACKLIST = set()


@jwt.token_in_blocklist_loader
def check_if_token_in_blacklist(jwt_header, jwt_payload):
    """检查令牌是否在黑名单中"""
    jti = jwt_payload['jti']
    return jti in JWT_BLACKLIST


@auth_bp.route('/register', methods=['POST'])
def register():
    """用户注册
    ---
    post:
      summary: 用户注册
      description: 注册新用户账号
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/UserRegister'
      responses:
        201:
          description: 用户注册成功
        400:
          description: 请求数据无效
    """
    # 验证请求数据
    json_data = request.get_json()
    if not json_data:
        return ApiResponse.error(message='没有提供数据')
    
    # 验证和加载数据
    try:
        # 设置context以便验证confirm_password
        user_register_schema.context['data'] = json_data
        data = user_register_schema.load(json_data)
    except Exception as e:
        return ApiResponse.error(message='数据验证失败', data={'errors': str(e)})
    
    # 检查用户名和邮箱是否已存在
    if User.find_by_username(data['username']):
        return ApiResponse.error(message=f"用户名 '{data['username']}' 已存在")
    
    if User.find_by_email(data['email']):
        return ApiResponse.error(message=f"邮箱 '{data['email']}' 已存在")
    
    # 创建新用户
    user = User(
        username=data['username'],
        email=data['email'],
        password=data['password'],  # 密码会通过setter方法自动哈希
        is_active=True,
        is_admin=False
    )
    
    # 添加默认角色（普通用户）
    user_role = Role.query.filter_by(name='user').first()
    if user_role:
        user.roles.append(user_role)
    
    # 保存到数据库
    try:
        user.save()
        return ApiResponse.success(
            message='用户注册成功',
            data={'user': user_schema.dump(user)},
            code=201
        )
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"用户注册失败: {str(e)}")
        return ApiResponse.error(message='用户注册失败', code=500, data={'error': str(e)})


@auth_bp.route('/login', methods=['POST'])
def login():
    """用户登录
    ---
    post:
      summary: 用户登录
      description: 用户登录并获取访问令牌
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              properties:
                username:
                  type: string
                password:
                  type: string
              required:
                - username
                - password
      responses:
        200:
          description: 登录成功
        401:
          description: 登录失败
    """
    # 验证请求数据
    json_data = request.get_json()
    if not json_data:
        return ApiResponse.error(message='没有提供数据')
    
    username = json_data.get('username', '')
    password = json_data.get('password', '')
    
    # 查找用户
    user = User.find_by_username(username)
    if not user or not user.verify_password(password):
        return ApiResponse.error(message='用户名或密码错误', code=401)
    
    # 检查用户是否激活
    if not user.is_active:
        return ApiResponse.error(message='账号已被禁用', code=401)
    
    # 创建访问令牌和刷新令牌
    access_token = create_access_token(identity=str(user.id))
    refresh_token = create_refresh_token(identity=str(user.id))
    
    return ApiResponse.success(
        message='登录成功',
        data={
            'user': user_schema.dump(user),
            'access_token': access_token,
            'refresh_token': refresh_token
        }
    )


@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    """刷新访问令牌
    ---
    post:
      summary: 刷新令牌
      description: 使用刷新令牌获取新的访问令牌
      responses:
        200:
          description: 令牌刷新成功
        401:
          description: 刷新令牌无效
    """
    current_user_id = get_jwt_identity()
    access_token = create_access_token(identity=str(current_user_id))
    
    return ApiResponse.success(
        message='令牌刷新成功',
        data={'access_token': access_token}
    )


@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """用户注销
    ---
    post:
      summary: 用户注销
      description: 将当前令牌加入黑名单
      responses:
        200:
          description: 注销成功
    """
    jti = get_jwt()['jti']
    JWT_BLACKLIST.add(jti)
    
    return ApiResponse.success(message='注销成功')


@auth_bp.route('/check-auth', methods=['GET'])
@jwt_required()
def check_auth():
    """检查认证状态
    ---
    get:
      summary: 检查认证
      description: 检查当前用户的认证状态
      responses:
        200:
          description: 用户已认证
        401:
          description: 用户未认证
    """
    current_user_id = get_jwt_identity()
    user = User.query.get(current_user_id)
    
    return ApiResponse.success(
        message='用户已认证',
        data={'user': user_schema.dump(user)}
    )