from flask import Blueprint

# 创建认证蓝图
auth_bp = Blueprint('auth', __name__)

# 导入路由
from app.auth import routes