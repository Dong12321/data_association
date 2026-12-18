from flask import jsonify
from app.api import api_bp
from app.extensions import db
from sqlalchemy import text
from app.utils.response import ApiResponse


@api_bp.route('/health', methods=['GET'])
def health_check():
    """健康检查接口
    ---
    get:
      summary: 健康检查
      description: 检查应用和数据库连接状态
      responses:
        200:
          description: 应用正常运行
        500:
          description: 应用或数据库连接异常
    """
    health_status = {
        'status': 'ok',
        'database': 'ok'
    }
    
    # 检查数据库连接
    try:
        # 执行简单查询以验证数据库连接
        db.session.execute(text('SELECT 1'))
    except Exception as e:
        health_status['status'] = 'error'
        health_status['database'] = 'error'
        health_status['database_error'] = str(e)
        return ApiResponse.error(message='数据库连接异常', code=500, data=health_status)
    
    return ApiResponse.success(data=health_status)