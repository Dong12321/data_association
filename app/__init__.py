import os
import logging
from logging.handlers import RotatingFileHandler

from flask import Flask
from flask.json.provider import DefaultJSONProvider

from config import config_by_name
from app.extensions import db, migrate, jwt, cors, ma

class CustomJSONProvider(DefaultJSONProvider):
    def dumps(self, obj, **kwargs):
        kwargs.setdefault("ensure_ascii", False)  # 关键设置
        return super().dumps(obj, **kwargs)

    def loads(self, s, **kwargs):
        return super().loads(s, **kwargs)

def create_app(config_name='development'):
    """应用工厂函数"""

    app = Flask(__name__)
    
    # 加载配置
    app.config.from_object(config_by_name[config_name])

    # 让正常输出中文
    app.json_provider_class = CustomJSONProvider
    app.json = app.json_provider_class(app)  # 必须显式重新绑定
    
    # 确保日志目录存在
    log_dir = os.path.dirname(app.config['LOG_FILE'])
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    # 配置日志
    configure_logging(app)
    
    app.logger.info("Flask initialized with API prefix %s", app.config["API_PREFIX"])
    
    # 初始化扩展
    initialize_extensions(app)
    
    # 注册蓝图
    register_blueprints(app)
    
    # 注册错误处理
    register_error_handlers(app)
    
    # 注册Shell上下文
    register_shell_context(app)
    
    return app


def configure_logging(app):
    """配置日志"""
    log_level = getattr(logging, app.config['LOG_LEVEL'])
    
    formatter = logging.Formatter(
        '%(asctime)s [%(levelname)s] [%(pathname)s:%(lineno)d]: %(message)s'
    )
    
    file_handler = RotatingFileHandler(
        app.config['LOG_FILE'],
        maxBytes=10485760,  # 10MB
        backupCount=10
    )
    file_handler.setLevel(log_level)
    file_handler.setFormatter(formatter)
    
    app.logger.addHandler(file_handler)
    app.logger.setLevel(log_level)


def initialize_extensions(app):
    """初始化Flask扩展"""
    # 数据库
    db.init_app(app)
    migrate.init_app(app, db)
    
    # JWT
    jwt.init_app(app)
    
    # CORS
    cors.init_app(app, resources={r"/*": {"origins": app.config['CORS_ORIGINS']}})
    
    # Marshmallow
    ma.init_app(app)


def register_blueprints(c_app):
    """注册蓝图"""
    from app.api import api_bp
    from app.auth import auth_bp
    from app.basic_data_association import bda_bp
    from app.text_extractor import  text_bp    # 注册文本提取的蓝图
    from app.knowledge_graph.api import kg_bp
    from app.associated_retrieval import ar_bp

    c_app.register_blueprint(api_bp, url_prefix=c_app.config['API_PREFIX'])
    c_app.register_blueprint(auth_bp, url_prefix=f"{c_app.config['API_PREFIX']}/auth")
    c_app.register_blueprint(bda_bp, url_prefix=f"{c_app.config['API_PREFIX']}/bda")
    c_app.register_blueprint(text_bp, url_prefix=f"{c_app.config['API_PREFIX']}/text")       # 文本提取蓝图
    c_app.register_blueprint(kg_bp, url_prefix=f"{c_app.config['API_PREFIX']}/kg")
    c_app.register_blueprint(ar_bp, url_prefix=f"{c_app.config['API_PREFIX']}/ar")

def register_error_handlers(c_app):
    """注册错误处理器"""
    from app.utils.error_handlers import (
        handle_400_error,
        handle_404_error,
        handle_500_error
    )
    
    c_app.register_error_handler(400, handle_400_error)
    c_app.register_error_handler(404, handle_404_error)
    c_app.register_error_handler(500, handle_500_error)


def register_shell_context(c_app):
    """注册Shell上下文"""
    from app.models.user import User, Role
    
    def shell_context():
        return {
            'db': db,
            'User': User,
            'Role': Role
        }
    
    c_app.shell_context_processor(shell_context)
