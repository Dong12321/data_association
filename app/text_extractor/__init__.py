from flask import Blueprint

# 创建text蓝图
text_bp = Blueprint('text', __name__)

from app.text_extractor import text_tasks
from app.text_extractor import image_tasks
