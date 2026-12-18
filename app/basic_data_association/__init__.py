from flask import Blueprint

# 蓝图配置
# 'bda_bp' 是此蓝图的内部名称。
bda_bp = Blueprint(
    'bda_bp', __name__,
    template_folder='templates', 
    static_folder='static',     
    static_url_path='/bda/static'
)
from . import bda_models, bda_routes