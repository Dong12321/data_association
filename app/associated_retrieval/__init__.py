from flask import Blueprint

# 防止重复初始化
if 'ar_bp' not in globals():
    ar_bp = Blueprint('ar_bp', __name__)
    print(f"DEBUG: Initializing 'app.associated_retrieval' and creating 'ar_bp'. Blueprint name: {ar_bp.name}")

# 延迟导入，避免循环依赖
from . import routes

