from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from flask_marshmallow import Marshmallow

# 初始化扩展，但不绑定到特定的应用实例
# 这些扩展将在create_app函数中通过init_app方法绑定到应用实例

# 数据库ORM
db = SQLAlchemy()

# 数据库迁移
migrate = Migrate()

# JWT认证
jwt = JWTManager()

# 跨域资源共享
cors = CORS()

# 序列化/反序列化
ma = Marshmallow()