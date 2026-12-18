import json
import pytest
from app.models.user import User


class TestUserAPI:
    """用户API测试类"""
    
    def test_get_users(self, client, auth_headers):
        """测试获取用户列表"""
        # 发送请求
        response = client.get('/api/v1/users', headers=auth_headers)
        data = json.loads(response.data)
        
        # 验证响应
        assert response.status_code == 200
        assert 'data' in data
        assert 'meta' in data
        assert 'links' in data
        assert len(data['data']) >= 2  # 至少有两个用户（admin和testuser）
    
    def test_get_user(self, client, auth_headers):
        """测试获取单个用户"""
        # 发送请求
        response = client.get('/api/v1/users/1', headers=auth_headers)
        data = json.loads(response.data)
        
        # 验证响应
        assert response.status_code == 200
        assert data['username'] == 'admin'
        assert data['email'] == 'admin@example.com'
        assert data['is_admin'] is True
    
    def test_create_user(self, client, auth_headers, app):
        """测试创建用户"""
        # 准备请求数据
        user_data = {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password': 'password123',
            'is_active': True,
            'roles': ['user']
        }
        
        # 发送请求
        response = client.post(
            '/api/v1/users',
            headers=auth_headers,
            json=user_data
        )
        data = json.loads(response.data)
        
        # 验证响应
        assert response.status_code == 201
        assert data['username'] == 'newuser'
        assert data['email'] == 'newuser@example.com'
        
        # 验证数据库
        with app.app_context():
            user = User.query.filter_by(username='newuser').first()
            assert user is not None
            assert user.email == 'newuser@example.com'
    
    def test_update_user(self, client, auth_headers, app):
        """测试更新用户"""
        # 准备请求数据
        update_data = {
            'email': 'updated@example.com'
        }
        
        # 发送请求
        response = client.put(
            '/api/v1/users/2',  # testuser的ID
            headers=auth_headers,
            json=update_data
        )
        data = json.loads(response.data)
        
        # 验证响应
        assert response.status_code == 200
        assert data['email'] == 'updated@example.com'
        
        # 验证数据库
        with app.app_context():
            user = User.query.get(2)
            assert user.email == 'updated@example.com'
    
    def test_delete_user(self, client, auth_headers, app):
        """测试删除用户"""
        # 创建一个要删除的用户
        with app.app_context():
            user = User(
                username='tobedeleted',
                email='delete@example.com',
                password='password'
            )
            user.save()
            user_id = user.id
        
        # 发送请求
        response = client.delete(
            f'/api/v1/users/{user_id}',
            headers=auth_headers
        )
        
        # 验证响应
        assert response.status_code == 200
        
        # 验证数据库
        with app.app_context():
            user = User.query.get(user_id)
            assert user is None