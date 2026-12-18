from marshmallow import Schema, fields
from datetime import datetime

class ImageTaskSchema(Schema):
    id = fields.Int()
    task_name = fields.Str()
    task_name_en = fields.Str()
    # 使用 fields.Method 自定义序列化
    create_time = fields.DateTime(format='%Y-%m-%d %H:%M:%S')
    description = fields.Str()
    status = fields.Str()

# 实例化 schema
image_task_schema = ImageTaskSchema()
image_tasks_schema = ImageTaskSchema(many=True)
