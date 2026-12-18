from marshmallow import Schema, fields, validate, ValidationError
# from .bda_models import DataType # 确保从正确的模型文件导入
from dateutil.parser import parse as dateutil_parse
from datetime import datetime, date
class FlexibleDateTimeField(fields.DateTime):
    """
    自定义DateTime 字段，在反序列化（加载数据）时,使用dateutil.parser来灵活处理多种日期格式。
    """
    def _deserialize(self, value, attr, data, **kwargs):
        if value is None:
            return None
        if isinstance(value, (datetime, date)):
            return value
        try:
            return dateutil_parse(value)
        except (ValueError, TypeError):
            raise ValidationError(f"'{value}' 不是一个有效的日期或时间格式。")
        
class DataTypeSchema(Schema):
    """数据类型 Schema，用于序列化和反序列化数据类型对象"""
    id = fields.Int(dump_only=True, description="数据类型ID (只读)")
    name = fields.Str(required=True, description="数据类型名称 (必填)")
    description = fields.Str(allow_none=True, description="描述 (可选)")
    create_time = fields.DateTime(dump_only=True, format='%Y-%m-%d %H:%M:%S', description="创建时间 (只读)")
    update_time = fields.DateTime(dump_only=True, format='%Y-%m-%d %H:%M:%S', description="更新时间 (只读)")

class BaseCorrelationSchema(Schema):
    """所有关联类型的基础 Schema，包含通用字段"""
    id = fields.Int(dump_only=True, description="关联记录ID (只读)")
    correlation_name = fields.Str(required=True, description="关联名称 (必填)")
    status = fields.Str(
        required=True, 
        validate=validate.OneOf(['已完成', '进行中', '未开始']),
        description="记录状态 (已完成/进行中/未开始, 必填)"
    )
    description = fields.Str(allow_none=True, description="关联描述 (可选)")
    create_time = fields.DateTime(dump_only=True, format='%Y-%m-%d %H:%M:%S', description="创建时间 (只读)")
    update_time = fields.DateTime(dump_only=True, format='%Y-%m-%d %H:%M:%S', description="更新时间 (只读)")
    data_type_ids = fields.List(fields.Int(), load_only=True, required=False, allow_none=True, description="关联的数据类型ID列表 (用于创建/更新, 可选)")
    data_types = fields.Nested(DataTypeSchema, many=True, dump_only=True, description="关联的数据类型详细信息 (只读)")
    
class SpaceTimeCorrelationSchema(BaseCorrelationSchema):
    """时空关联 Schema"""
    time_value = FlexibleDateTimeField(format='%Y-%m-%d %H:%M:%S', allow_none=True, description='关联的时间点 (输入接受多种格式, 例如（2025-01-01）输出为 YYYY-MM-DD HH:MM:SS)')
    region_value = fields.Str(allow_none=True, description='区域要素的具体值 (例如: "北京市海淀区", "POLYGON(...)")')

class TaskCorrelationSchema(BaseCorrelationSchema):
    """任务关联 Schema"""
    time_value = FlexibleDateTimeField(format='%Y-%m-%d %H:%M:%S', allow_none=True, description='关联的时间点 (输入接受多种格式, 例如（2025-01-01）输出为 YYYY-MM-DD HH:MM:SS)')
    region_value = fields.Str(allow_none=True, description='区域要素的具体值') 
    task_id_val = fields.Str(allow_none=True, description="此条关联记录对应的任务号 (可选)")
    task_type = fields.Str(allow_none=True, description="任务类型 (可选)")
    satellite_code = fields.Str(allow_none=True, description="卫星代号 (可选)")
    longitude = fields.Decimal(as_string=True, allow_none=True, places=7, description="经度 (可选)") 
    latitude = fields.Decimal(as_string=True, allow_none=True, places=7, description="纬度 (可选)")

class MBCorrelationSchema(BaseCorrelationSchema):
    """MB关联 Schema"""
    time_value = FlexibleDateTimeField(format='%Y-%m-%d %H:%M:%S', allow_none=True, description='关联的时间点 (输入接受多种格式, 例如（2025-01-01）输出为 YYYY-MM-DD HH:MM:SS)')
    mb_name = fields.Str(allow_none=True, description="MB的名称 (可选, 由前端提供)")
    mb_category = fields.Str(allow_none=True, description='MB的类型/类别 (例如: "移动MB", "固定MB", 可选)')
    longitude = fields.Decimal(as_string=True, allow_none=True, places=7, description="经度 (可选)")
    latitude = fields.Decimal(as_string=True, allow_none=True, places=7, description="纬度 (可选)")

class EventCorrelationSchema(BaseCorrelationSchema):
    """事件关联 Schema"""
    time_value = FlexibleDateTimeField(format='%Y-%m-%d %H:%M:%S', allow_none=True, description='关联的时间点 (输入接受多种格式, 例如（2025-01-01）输出为 YYYY-MM-DD HH:MM:SS)')
    region_value = fields.Str(allow_none=True, description='事件关联的区域描述信息 (可选)')
    longitude = fields.Decimal(as_string=True, allow_none=True, places=7, description="经度 (可选)")
    latitude = fields.Decimal(as_string=True, allow_none=True, places=7, description="纬度 (可选)")
    event_keywords = fields.Str(allow_none=True, description="事件关键词 (可选)")
    mb_name = fields.Str(allow_none=True, description="MB名称 (可选)")

class SatelliteCorrelationSchema(BaseCorrelationSchema):
    """卫星关联 Schema"""
    time_value = FlexibleDateTimeField(format='%Y-%m-%d %H:%M:%S', allow_none=True, description='关联的时间点 (输入接受多种格式, 例如（2025-01-01）输出为 YYYY-MM-DD HH:MM:SS)')
    satellite_id_val = fields.Str(allow_none=True, description="卫星的唯一编号 (可选)")
    satellite_name = fields.Str(allow_none=True, description="卫星的名称 (可选)")
    payload_type = fields.Str(allow_none=True, description="卫星的载荷类型 (可选)")
    resolution = fields.Str(allow_none=True, description='卫星的分辨率 (可选)')
    longitude = fields.Decimal(as_string=True, allow_none=True, places=7, description="经度 (可选)")
    latitude = fields.Decimal(as_string=True, allow_none=True, places=7, description="纬度 (可选)")

class ReceiveResourceCorrelationSchema(BaseCorrelationSchema):
    """接收资源关联 Schema"""
    time_value = FlexibleDateTimeField(format='%Y-%m-%d %H:%M:%S', allow_none=True, description='关联的时间点 (输入接受多种格式, 例如（2025-01-01）输出为 YYYY-MM-DD HH:MM:SS)')
    satellite_code = fields.Str(allow_none=True, description="关联的卫星代号 (可选)")   
    ground_station_id = fields.Str(allow_none=True, description="卫星地面站编号 (可选)")
    ground_station_name = fields.Str(allow_none=True, description="卫星地面站名称 (可选)")
    antenna_type = fields.Str(allow_none=True, description="天线类型 (可选)")
    feed_source_info = fields.Str(allow_none=True, description="馈源信息 (可选)") 
    lnb_info = fields.Str(allow_none=True, description="高频头信息 (可选)")       
    receiver_type = fields.Str(allow_none=True, description="接收机类型 (可选)")
    longitude = fields.Decimal(as_string=True, allow_none=True, places=7, description="经度 (可选)")
    latitude = fields.Decimal(as_string=True, allow_none=True, places=7, description="纬度 (可选)")

data_type_schema = DataTypeSchema()
data_types_schema = DataTypeSchema(many=True)

space_time_correlation_schema = SpaceTimeCorrelationSchema()
space_time_correlations_schema = SpaceTimeCorrelationSchema(many=True)

task_correlation_schema = TaskCorrelationSchema()
task_correlations_schema = TaskCorrelationSchema(many=True)

mb_correlation_schema = MBCorrelationSchema()
mb_correlations_schema = MBCorrelationSchema(many=True)

event_correlation_schema = EventCorrelationSchema()
event_correlations_schema = EventCorrelationSchema(many=True)

satellite_correlation_schema = SatelliteCorrelationSchema()
satellite_correlations_schema = SatelliteCorrelationSchema(many=True)

receive_resource_correlation_schema = ReceiveResourceCorrelationSchema()
receive_resource_correlations_schema = ReceiveResourceCorrelationSchema(many=True)