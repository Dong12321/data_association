import pytest
from app import create_app
from app.extensions import db
from app.models.user import User, Role


@pytest.fixture
def app():
    """创建并配置一个Flask应用实例用于测试"""
    app = create_app('testing')
    
    # 创建测试数据库表结构
    with app.app_context():
        db.create_all()
        
        # 创建测试角色
        admin_role = Role(name='admin', description='管理员角色')
        user_role = Role(name='user', description='普通用户角色')
        db.session.add(admin_role)
        db.session.add(user_role)
        
        # 创建测试用户
        admin_user = User(
            username='admin',
            email='admin@example.com',
            password='password',
            is_active=True,
            is_admin=True
        )
        admin_user.roles.append(admin_role)
        
        test_user = User(
            username='testuser',
            email='test@example.com',
            password='password',
            is_active=True,
            is_admin=False
        )
        test_user.roles.append(user_role)
        
        db.session.add(admin_user)
        db.session.add(test_user)
        db.session.commit()
    
    yield app
    
    # 清理测试数据库
    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """创建测试客户端"""
    return app.test_client()


@pytest.fixture
def runner(app):
    """创建测试CLI运行器"""
    return app.test_cli_runner()


@pytest.fixture
def auth_headers(app, client):
    """获取认证头信息"""
    with app.app_context():
        # 登录获取令牌
        response = client.post('/api/v1/auth/login', json={
            'username': 'admin',
            'password': 'password'
        })
        access_token = response.json['access_token']
        
        # 返回带有认证头的字典
        return {'Authorization': f'Bearer {access_token}'}