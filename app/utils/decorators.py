from functools import wraps
from flask import jsonify
from flask_jwt_extended import get_jwt_identity

from app.models.user import User
from app.utils.response import ApiResponse


def admin_required(fn):
    """检查用户是否为管理员的装饰器
    
    用法示例:
    @app.route('/admin-only')
    @jwt_required()
    @admin_required
    def admin_only():
        return jsonify({'message': '只有管理员可以访问'})
    """
    @wraps(fn)
    def wrapper(*args, **kwargs):
        # 获取当前用户ID
        current_user_id = get_jwt_identity()
        # 查询用户
        user = User.query.get(current_user_id)
        
        # 检查用户是否为管理员
        if not user or not user.is_admin:
            return ApiResponse.error(message='需要管理员权限', code=403)
        
        return fn(*args, **kwargs)
    return wrapper


def role_required(role_name):
    """检查用户是否拥有指定角色的装饰器
    
    Args:
        role_name: 需要的角色名称
        
    用法示例:
    @app.route('/editor-only')
    @jwt_required()
    @role_required('editor')
    def editor_only():
        return jsonify({'message': '只有编辑可以访问'})
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            # 获取当前用户ID
            current_user_id = get_jwt_identity()
            # 查询用户
            user = User.query.get(current_user_id)
            
            # 检查用户是否拥有指定角色
            if not user or not user.has_role(role_name):
                return ApiResponse.error(message=f'需要{role_name}角色权限', code=403)
            
            return fn(*args, **kwargs)
        return wrapper
    return decorator