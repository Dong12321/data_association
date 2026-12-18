import datetime

from marshmallow import Schema, fields, validate, validates_schema, ValidationError
from marshmallow.validate import OneOf


# class ControlSchema(Schema):
#     page = fields.Int(missing=1, validate=validate.Range(min=1))
#     pageSize = fields.Int(missing=5, validate=validate.Range(min=1))

class ControlSchema(Schema):
    page = fields.Int(missing=1, validate=validate.Range(min=1))
    pageSize = fields.Int(missing=5, validate=validate.Range(min=1))
    fuzzy_mode = fields.Boolean(missing=False, description="是否启用模糊查询")
    pageNo = fields.Int(required=False, validate=validate.Range(min=1), description="页面编号（可选）")


class StringOrIntField(fields.Field):
    """可同时接受字符串或整数的字段"""
    def _deserialize(self, value, attr, data, **kwargs):
        if isinstance(value, (str, int)):
            return str(value)  # 全部转为字符串，后续逻辑一致
        raise ValidationError(f"{attr} 字段必须是字符串或整数类型")


class FlexibleDateTime(fields.DateTime):
    def _deserialize(self, value, attr, data, **kwargs):
        # 1) allow empty / None
        if value is None or value == "":
            return None

        # 2) 正常日期解析
        try:
            return super()._deserialize(value, attr, data, **kwargs)
        except Exception:
            raise ValidationError("Not a valid datetime.")

# 请求体验证 Schema
class TargetAssociationRequestSchema(Schema):
    # targetId = fields.Str(required=False, description="目标ID (与targetName二选一)")
    targetId = StringOrIntField(required=False)
    targetName = fields.Str(required=False, description="目标名称 (与targetId二选一)")
    # id = fields.Str(required=False, description="目标ID别名 (与targetId/targetName二选一)")
    mgrs = StringOrIntField(required=False)
    id = StringOrIntField(required=False)
    currentDataType = fields.Int(required=False, description="当前数据类型，决定查询哪个关联表："
                                                             "10=固定目标(DWD_Fixed_Target_Rel), 11=移动目标(DWD_Mobile_Target_Rel), 16=区域目标(DWD_Area_Target_Rel)")

    # start = fields.DateTime(required=False)
    # end = fields.DateTime(required=False)
    start = FlexibleDateTime(required=False, allow_none=True)
    end = FlexibleDateTime(required=False, allow_none=True)
    relation = fields.List(fields.Str(), required=False)  # 添加 relation 字段
    dataType = fields.List(fields.Int(), required=False)
    control = fields.Nested(ControlSchema, missing=lambda: {"page": 1, "pageSize": 5})

    filter = fields.Dict(
        required=False,
        description="支持 imageDate_ 列表及其他普通过滤字段",
        keys=fields.Str(),
        values=fields.Raw()  # Raw 可以是 str 或 list
    )

    # Schema级别的验证器
    @validates_schema
    def validate_target_identifier(self, data, **kwargs):
        """验证 targetId 和 targetName 至少存在一个"""
        if not data.get('targetId') and not data.get('targetName') and not data.get('id') and not data.get('mgrs') :
            raise ValidationError("必须提供 targetId、id 或 targetName 中的至少一个。")

class ItemSchema(Schema):
    _id = fields.Int()
    TargetID = fields.Str()
    TargetName = fields.Str()
    TargetType = fields.Int()
    DataID = fields.Str()
    DataType = fields.Int()
    dataTypeName = fields.Str()
    DataDate = fields.Date()
    DataSource = fields.Str()
    OperateTime = fields.Date()
    OperateStatus = fields.Int()

class PaginationSchema(Schema):
    total = fields.Int(required=True)
    page = fields.Int(required=True)
    pageSize = fields.Int(required=True)

class TargetAssociationResponseSchema(Schema):
    items = fields.List(fields.Nested(ItemSchema), required=True)
    pagination = fields.Nested(PaginationSchema, required=True)

class BaseResponseSchema(Schema):
    code = fields.Int(required=True, default=200)
    message = fields.Str(required=True, default="success")
    data = fields.Nested(TargetAssociationResponseSchema, required=True)



class TaskAssociationRequestSchema(Schema):
    """任务关联接口请求Schema（核心：taskId必填，复用ControlSchema）"""

    taskId = fields.Str(required=True, description="任务ID（必填，用于关联FDL_SL_WORKPLAN主表）")

    # 将 dataTypes 字段名修改为 dataTypes，接受一个列表，元素是整数
    dataTypes = fields.List(
        fields.Int(validate=OneOf([7, 8, 10, 11])),
        required=True,
        description="数据类型列表（必填，可选值：7=影像产品，8=简报产品，10=固定目标，11=移动目标）"
    )

    # start 和 end 字段改为直接接受 datetime 对象
    start = fields.DateTime(required=False, description="开始时间（格式：2023-01-01T00:00:00+08:00）")
    end = fields.DateTime(required=False, description="结束时间（格式：2023-12-31T23:59:59+08:00）")

    # 复用原有的 ControlSchema 来处理分页参数
    control = fields.Nested(ControlSchema, missing=lambda: {"page": 1, "pageSize": 5})

    @validates_schema
    def validate_task_params(self, data, **kwargs):
        # 校验：开始时间不能晚于结束时间
        if data.get("start") and data.get("end") and data["start"] > data["end"]:
            raise ValidationError("开始时间不能晚于结束时间")

        # 校验：dataTypes不能为空列表
        if not data.get("dataTypes"):
            raise ValidationError("dataTypes不能为空列表，需包含至少一个有效数据类型")

class TaskItemSchema(Schema):
    """任务关联接口响应子项Schema（不拆分子类型，兼容多数据类型返回）"""
    # 公共字段（所有数据类型通用）
    dataType = fields.Int(required=True, description="数据类型：0=影像，8=简报，10=固定目标，11=移动目标")
    dataTypeName = fields.Str(required=True, description="数据类型名称")
    taskId = fields.Str(required=True, description="关联任务ID")
    dataId = fields.Str(required=True, description="数据唯一标识")

    # 影像产品专属字段（可选，无数据时返回null）
    satelliteId = fields.Str(allow_none=True, description="卫星ID（仅影像产品有效）")
    sensorId = fields.Str(allow_none=True, description="传感器ID（仅影像产品有效）")
    dataDate = fields.DateTime(allow_none=True, description="数据时间（影像/简报有效）")
    geoScope = fields.Str(allow_none=True, description="地理范围WKT（仅影像/固定目标有效）")

    # 简报产品专属字段（可选）
    productName = fields.Str(allow_none=True, description="简报名称（仅简报产品有效）")
    targetTypes = fields.List(fields.Str(), allow_none=True, description="目标类型列表（仅简报有效）")
    reportUrl = fields.Str(allow_none=True, description="简报下载URL（仅简报产品有效）")
    keyFindings = fields.Str(allow_none=True, description="关键发现（仅简报产品有效）")

    # 固定目标专属字段（可选）
    targetName = fields.Str(allow_none=True, description="目标名称（仅固定/移动目标有效）")
    targetType = fields.Str(allow_none=True, description="目标类型（仅固定/移动目标有效）")
    coordinates = fields.Dict(allow_none=True, description="坐标信息（仅固定目标有效，含center和boundary）")
    alertStatus = fields.Str(allow_none=True, description="警戒状态（仅固定目标有效）")

    # 移动目标专属字段（可选）
    boardNo = fields.Str(allow_none=True, description="编号（仅移动目标有效，如舰艇舷号）")
    lastTrackTime = fields.DateTime(allow_none=True, description="最后跟踪时间（仅移动目标有效）")
    speed = fields.Float(allow_none=True, description="速度（仅移动目标有效，单位：节）")
    course = fields.Float(allow_none=True, description="航向（仅移动目标有效，单位：度）")
    status = fields.Str(allow_none=True, description="状态（仅移动目标有效，如“巡逻中”）")


class TaskAssociationResponseSchema(Schema):
    """任务关联接口响应Schema（复用PaginationSchema，子项用TaskItemSchema）"""
    items = fields.List(fields.Nested(TaskItemSchema), required=True, description="多类型任务关联数据列表")
    pagination = fields.Nested(PaginationSchema, required=True, description="分页信息")


class TaskBaseResponseSchema(Schema):
    """任务关联接口完整响应Schema（复用BaseResponseSchema结构，仅替换data的NestedSchema）"""
    code = fields.Int(required=True, default=200)
    message = fields.Str(required=True, default="success")
    data = fields.Nested(TaskAssociationResponseSchema, required=True, description="任务关联响应数据主体")




class SatelliteAssociationRequestSchema(Schema):
    """卫星关联接口请求Schema"""
    SatelliteID = fields.Str(required=False, description="卫星ID (与satelliteName二选一)")
    satelliteName = fields.Str(required=False, description="卫星名称 (与SatelliteID二选一)")

    start = fields.DateTime(required=False, description="开始时间")
    end = fields.DateTime(required=False, description="结束时间")
    dataType = fields.List(fields.Int(), required=False, description="数据类型列表")

    control = fields.Nested(ControlSchema, missing=lambda: {"page": 1, "pageSize": 5})

    @validates_schema
    def validate_satellite_identifier(self, data, **kwargs):
        """验证 SatelliteID 和 satelliteName 至少存在一个"""
        if not data.get('SatelliteID') and not data.get('satelliteName'):
            raise ValidationError("必须提供 SatelliteID 或 satelliteName 中的至少一个。")


class EventItemSchema(Schema):
    _id = fields.Int()
    Abstract = fields.Str()
    KeyWords = fields.Str()
    TargetName = fields.Str()
    Description = fields.Str()
    EventType = fields.Int()
    StartTime = fields.Date()
    EndTime = fields.Date()
    OperateTime = fields.Date()
    OperateStatus = fields.Int()
    RelEventId = fields.Str()
    DataID = fields.Str()
    DataType = fields.Int()
    DataSource = fields.Str()



class EventAssociationResponseSchema(Schema):
    items = fields.List(fields.Nested(EventItemSchema), required=True)  # 事件项列表
    pagination = fields.Nested(PaginationSchema, required=True)  # 分页信息


class EventAssociationRequestSchema(Schema):
    # eventId = fields.Str(required=False, description="事件ID (与targetName二选一)")
    eventId = StringOrIntField(required=False)

    # id = fields.Str(required=False, description="事件ID (与targetName二选一)")
    id = StringOrIntField(required=False)

    targetName = fields.Str(required=False, description="目标名称 (与eventId二选一)")

    start = fields.DateTime(required=False, description="事件开始时间")
    end = fields.DateTime(required=False, description="事件结束时间")

    currentDataType = fields.Int(required=False,description="当前数据类型，决定查询哪个关联表：10=固定目标(DWD_Fixed_Target_Rel), 11=移动目标(DWD_Mobile_Target_Rel), 16=区域目标(DWD_Area_Target_Rel)")
    # 新增 fields 定义
    abstract = fields.Str(required=False, description="事件摘要")
    keywords = fields.Str(required=False, description="关键词")
    dataTypes = fields.List(fields.Int(), required=False, description="数据类型列表")
    dataType = fields.List(fields.Int(), required=False, description="数据类型列表")

    # 控制分页
    control = fields.Nested(ControlSchema, missing=lambda: {"page": 1, "pageSize": 5})

    # 添加 fuzzy_mode 字段定义
    fuzzy_mode = fields.Boolean(required=False, default=False, description="是否启用模糊查询")

    # 添加时间过滤器支持
    filter = fields.Dict(
        required=False,
        description="支持 imageDate_ 列表及其他普通过滤字段",
        keys=fields.Str(),
        values=fields.Raw()  # Raw 可以是 str 或 list
    )

    # 额外的字段检查
    @validates_schema
    def validate_event_identifier(self, data, **kwargs):
        """验证 eventId 和 targetName 至少存在一个"""
        if not data.get('eventId') and not data.get('id'):
            raise ValidationError("必须提供 eventId 或 id 中的至少一个。")