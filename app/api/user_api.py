from flask import request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.api import api_bp
from app.models.user import User, Role
from app.extensions import db
from app.schemas.user_schema import UserSchema, UserCreateSchema, UserUpdateSchema
from app.utils.pagination import paginate
from app.utils.decorators import admin_required
from app.utils.response import ApiResponse


# 用户模式实例
user_schema = UserSchema()
users_schema = UserSchema(many=True)
user_create_schema = UserCreateSchema()
user_update_schema = UserUpdateSchema()


@api_bp.route('/users', methods=['GET'])
@jwt_required()
@admin_required
def get_users():
    """获取所有用户列表
    ---
    get:
      summary: 获取用户列表
      description: 获取所有用户的分页列表，需要管理员权限
      responses:
        200:
          description: 成功返回用户列表
    """
    page = request.args.get('page', 1, type=int)
    per_page = min(
        request.args.get('per_page', current_app.config['DEFAULT_PAGE_SIZE'], type=int),
        current_app.config['MAX_PAGE_SIZE']
    )
    
    # 查询用户并分页
    pagination = User.query.paginate(page=page, per_page=per_page, error_out=False)
    
    return paginate(pagination, users_schema)


@api_bp.route('/users/<int:user_id>', methods=['GET'])
@jwt_required()
def get_user(user_id):
    """获取单个用户信息
    ---
    get:
      summary: 获取用户详情
      description: 根据用户ID获取用户详细信息
      parameters:
        - name: user_id
          in: path
          required: true
          schema:
            type: integer
      responses:
        200:
          description: 成功返回用户信息
        404:
          description: 用户不存在
    """
    # 检查权限（只有管理员或用户本人可以查看用户信息）
    current_user_id = int(get_jwt_identity())
    current_user = User.query.get(current_user_id)
    
    if not current_user.is_admin and current_user_id != user_id:
        return ApiResponse.error(message='没有权限访问此资源', code=403)
    
    user = User.query.get_or_404(user_id)
    return ApiResponse.success(data=user_schema.dump(user))


@api_bp.route('/users', methods=['POST'])
@jwt_required()
@admin_required
def create_user():
    """创建新用户
    ---
    post:
      summary: 创建用户
      description: 创建新用户，需要管理员权限
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/UserCreate'
      responses:
        201:
          description: 用户创建成功
        400:
          description: 请求数据无效
    """
    # 验证请求数据
    json_data = request.get_json()
    if not json_data:
        return ApiResponse.error(message='没有提供数据')
    
    # 验证和加载数据
    try:
        data = user_create_schema.load(json_data)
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
        is_active=data.get('is_active', True),
        is_admin=data.get('is_admin', False)
    )
    
    # 添加角色
    if 'roles' in data:
        for role_name in data['roles']:
            role = Role.query.filter_by(name=role_name).first()
            if role:
                user.roles.append(role)
    
    # 保存到数据库
    try:
        user.save()
        return ApiResponse.success(data=user_schema.dump(user), message='用户创建成功', code=201)
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"创建用户失败: {str(e)}")
        return ApiResponse.error(message='创建用户失败', code=500, data={'error': str(e)})


@api_bp.route('/users/<int:user_id>', methods=['PUT'])
@jwt_required()
def update_user(user_id):
    """更新用户信息
    ---
    put:
      summary: 更新用户
      description: 更新用户信息，管理员可以更新任何用户，普通用户只能更新自己
      parameters:
        - name: user_id
          in: path
          required: true
          schema:
            type: integer
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/UserUpdate'
      responses:
        200:
          description: 用户更新成功
        400:
          description: 请求数据无效
        404:
          description: 用户不存在
    """
    # 检查权限（只有管理员或用户本人可以更新用户信息）
    current_user_id = get_jwt_identity()
    current_user = User.query.get(current_user_id)
    
    if not current_user.is_admin and current_user_id != user_id:
        return ApiResponse.error(message='没有权限更新此用户', code=403)
    
    # 获取要更新的用户
    user = User.query.get_or_404(user_id)
    
    # 验证请求数据
    json_data = request.get_json()
    if not json_data:
        return ApiResponse.error(message='没有提供数据')
    
    # 验证和加载数据
    try:
        data = user_update_schema.load(json_data, partial=True)
    except Exception as e:
        return ApiResponse.error(message='数据验证失败', data={'errors': str(e)})
    
    # 检查用户名和邮箱是否已被其他用户使用
    if 'username' in data and data['username'] != user.username:
        existing_user = User.find_by_username(data['username'])
        if existing_user and existing_user.id != user_id:
            return ApiResponse.error(message=f"用户名 '{data['username']}' 已存在")
    
    if 'email' in data and data['email'] != user.email:
        existing_user = User.find_by_email(data['email'])
        if existing_user and existing_user.id != user_id:
            return ApiResponse.error(message=f"邮箱 '{data['email']}' 已存在")
    
    # 更新用户信息
    if 'username' in data:
        user.username = data['username']
    if 'email' in data:
        user.email = data['email']
    if 'password' in data:
        user.password = data['password']  # 密码会通过setter方法自动哈希
    
    # 只有管理员可以更新这些字段
    if current_user.is_admin:
        if 'is_active' in data:
            user.is_active = data['is_active']
        if 'is_admin' in data:
            user.is_admin = data['is_admin']
        
        # 更新角色
        if 'roles' in data:
            # 清除现有角色
            user.roles = []
            # 添加新角色
            for role_name in data['roles']:
                role = Role.query.filter_by(name=role_name).first()
                if role:
                    user.roles.append(role)
    
    # 保存到数据库
    try:
        user.save()
        return ApiResponse.success(data=user_schema.dump(user), message='用户更新成功')
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"更新用户失败: {str(e)}")
        return ApiResponse.error(message='更新用户失败', code=500, data={'error': str(e)})


@api_bp.route('/users/<int:user_id>', methods=['DELETE'])
@jwt_required()
@admin_required
def delete_user(user_id):
    """删除用户
    ---
    delete:
      summary: 删除用户
      description: 删除指定用户，需要管理员权限
      parameters:
        - name: user_id
          in: path
          required: true
          schema:
            type: integer
      responses:
        200:
          description: 用户删除成功
        404:
          description: 用户不存在
    """
    # 获取要删除的用户
    user = User.query.get_or_404(user_id)
    
    # 不允许删除自己
    current_user_id = get_jwt_identity()
    if current_user_id == user_id:
        return ApiResponse.error(message='不能删除当前登录的用户')
    
    # 删除用户
    try:
        user.delete()
        return ApiResponse.success(message=f"用户 '{user.username}' 已成功删除")
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"删除用户失败: {str(e)}")
        return ApiResponse.error(message='删除用户失败', code=500, data={'error': str(e)})


@api_bp.route('/users/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """获取当前登录用户信息
    ---
    get:
      summary: 获取当前用户
      description: 获取当前登录用户的详细信息
      responses:
        200:
          description: 成功返回用户信息
    """
    current_user_id = get_jwt_identity()
    user = User.query.get_or_404(current_user_id)
    return ApiResponse.success(data=user_schema.dump(user), message='获取当前用户信息成功')