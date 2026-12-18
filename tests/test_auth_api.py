import json
import pytest
from app.models.user import User


class TestAuthAPI:
    """认证API测试类"""
    
    def test_register(self, client, app):
        """测试用户注册"""
        # 准备请求数据
        user_data = {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password': 'password123',
            'confirm_password': 'password123'
        }
        
        # 发送请求
        response = client.post(
            '/api/v1/auth/register',
            json=user_data
        )
        data = json.loads(response.data)
        
        # 验证响应
        assert response.status_code == 201
        assert 'message' in data
        assert 'user' in data
        assert data['user']['username'] == 'newuser'
        assert data['user']['email'] == 'newuser@example.com'
        
        # 验证数据库
        with app.app_context():
            user = User.query.filter_by(username='newuser').first()
            assert user is not None
            assert user.email == 'newuser@example.com'
            assert user.verify_password('password123')
    
    def test_login(self, client):
        """测试用户登录"""
        # 准备请求数据
        login_data = {
            'username': 'admin',
            'password': 'password'
        }
        
        # 发送请求
        response = client.post(
            '/api/v1/auth/login',
            json=login_data
        )
        data = json.loads(response.data)
        
        # 验证响应
        assert response.status_code == 200
        assert 'message' in data
        assert 'user' in data
        assert 'access_token' in data
        assert 'refresh_token' in data
        assert data['user']['username'] == 'admin'
    
    def test_login_invalid_credentials(self, client):
        """测试使用无效凭据登录"""
        # 准备请求数据
        login_data = {
            'username': 'admin',
            'password': 'wrongpassword'
        }
        
        # 发送请求
        response = client.post(
            '/api/v1/auth/login',
            json=login_data
        )
        data = json.loads(response.data)
        
        # 验证响应
        assert response.status_code == 401
        assert 'message' in data
    
    def test_refresh_token(self, client, app):
        """测试刷新令牌"""
        # 先登录获取刷新令牌
        login_response = client.post(
            '/api/v1/auth/login',
            json={
                'username': 'admin',
                'password': 'password'
            }
        )
        login_data = json.loads(login_response.data)
        refresh_token = login_data['refresh_token']
        
        # 使用刷新令牌获取新的访问令牌
        response = client.post(
            '/api/v1/auth/refresh',
            headers={
                'Authorization': f'Bearer {refresh_token}'
            }
        )
        data = json.loads(response.data)
        
        # 验证响应
        assert response.status_code == 200
        assert 'message' in data
        assert 'access_token' in data
    
    def test_check_auth(self, client, auth_headers):
        """测试检查认证状态"""
        # 发送请求
        response = client.get(
            '/api/v1/auth/check-auth',
            headers=auth_headers
        )
        data = json.loads(response.data)
        
        # 验证响应
        assert response.status_code == 200
        assert 'message' in data
        assert 'user' in data
        assert data['user']['username'] == 'admin'
    
    def test_logout(self, client, auth_headers):
        """测试用户注销"""
        # 发送请求
        response = client.post(
            '/api/v1/auth/logout',
            headers=auth_headers
        )
        data = json.loads(response.data)
        
        # 验证响应
        assert response.status_code == 200
        assert 'message' in data
        
        # 验证令牌已失效
        check_response = client.get(
            '/api/v1/auth/check-auth',
            headers=auth_headers
        )
        assert check_response.status_code == 401