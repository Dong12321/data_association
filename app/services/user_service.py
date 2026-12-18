from app.models.user import User, Role
from app.extensions import db


class UserService:
    """用户服务类，封装用户相关的业务逻辑"""
    
    @staticmethod
    def get_all_users(page=1, per_page=20):
        """获取所有用户的分页列表
        
        Args:
            page: 页码
            per_page: 每页数量
            
        Returns:
            pagination: 分页对象
        """
        return User.query.paginate(page=page, per_page=per_page, error_out=False)
    
    @staticmethod
    def get_user_by_id(user_id):
        """根据ID获取用户
        
        Args:
            user_id: 用户ID
            
        Returns:
            User: 用户对象，如果不存在则返回None
        """
        return User.query.get(user_id)
    
    @staticmethod
    def create_user(data):
        """创建新用户
        
        Args:
            data: 用户数据字典
            
        Returns:
            User: 创建的用户对象
            
        Raises:
            ValueError: 如果用户名或邮箱已存在
        """
        # 检查用户名和邮箱是否已存在
        if User.find_by_username(data['username']):
            raise ValueError(f"用户名 '{data['username']}' 已存在")
        
        if User.find_by_email(data['email']):
            raise ValueError(f"邮箱 '{data['email']}' 已存在")
        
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
        user.save()
        return user
    
    @staticmethod
    def update_user(user_id, data):
        """更新用户信息
        
        Args:
            user_id: 用户ID
            data: 用户数据字典
            
        Returns:
            User: 更新后的用户对象
            
        Raises:
            ValueError: 如果用户名或邮箱已被其他用户使用
        """
        # 获取要更新的用户
        user = User.query.get(user_id)
        if not user:
            raise ValueError(f"用户ID '{user_id}' 不存在")
        
        # 检查用户名和邮箱是否已被其他用户使用
        if 'username' in data and data['username'] != user.username:
            existing_user = User.find_by_username(data['username'])
            if existing_user and existing_user.id != user_id:
                raise ValueError(f"用户名 '{data['username']}' 已存在")
        
        if 'email' in data and data['email'] != user.email:
            existing_user = User.find_by_email(data['email'])
            if existing_user and existing_user.id != user_id:
                raise ValueError(f"邮箱 '{data['email']}' 已存在")
        
        # 更新用户信息
        if 'username' in data:
            user.username = data['username']
        if 'email' in data:
            user.email = data['email']
        if 'password' in data:
            user.password = data['password']  # 密码会通过setter方法自动哈希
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
        user.save()
        return user
    
    @staticmethod
    def delete_user(user_id):
        """删除用户
        
        Args:
            user_id: 用户ID
            
        Returns:
            bool: 是否成功删除
            
        Raises:
            ValueError: 如果用户不存在
        """
        # 获取要删除的用户
        user = User.query.get(user_id)
        if not user:
            raise ValueError(f"用户ID '{user_id}' 不存在")
        
        # 删除用户
        user.delete()
        return True
    
    @staticmethod
    def get_all_roles():
        """获取所有角色
        
        Returns:
            list: 角色列表
        """
        return Role.query.all()
    
    @staticmethod
    def create_role(name, description=None):
        """创建新角色
        
        Args:
            name: 角色名称
            description: 角色描述
            
        Returns:
            Role: 创建的角色对象
            
        Raises:
            ValueError: 如果角色名称已存在
        """
        # 检查角色名称是否已存在
        if Role.query.filter_by(name=name).first():
            raise ValueError(f"角色名称 '{name}' 已存在")
        
        # 创建新角色
        role = Role(name=name, description=description)
        
        # 保存到数据库
        db.session.add(role)
        db.session.commit()
        return role