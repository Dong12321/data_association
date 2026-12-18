from marshmallow import Schema, fields, validate, validates, ValidationError
from app.extensions import ma
from ..models import Dataset, MappingConfig, ExtractionTask


# #数据项目
# class DataProjectSchema(ma.SQLAlchemyAutoSchema):
#     """数据工程项目序列化 Schema"""
#     # 时间字段格式化
#     create_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")
#     update_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")
#     class Meta:
#         model = DataProject
#         load_instance = True
#
#
#
#
# class DataProjectCreateSchema(Schema):
#     """数据工程项目创建校验 Schema"""
#     name_zh = fields.String(
#         required=True,
#         validate=validate.Length(min=1, max=255),
#         description="项目中文名称"
#     )
#     name_en = fields.String(
#         required=True,
#         validate=validate.Length(min=1,max=255),
#         description="项目英文名称"
#     )
#     status = fields.Boolean(
#         required=False,
#         default=False,
#         description="项目状态（默认false）"
#     )
#     description = fields.String(
#         required=False,
#         description="项目描述"
#     )
#
#     @validates("name_zh")
#     def validate_name_zh(self, value):
#         """验证中文名称不能为空"""
#         if not value.strip():
#             raise ValidationError("中文名称不能为空")
#
#
# class DataProjectUpdateSchema(Schema):
#     """数据工程项目更新校验 Schema"""
#     name_zh = fields.String(
#         validate=validate.Length(min=1, max=255),
#         description="项目中文名称"
#     )
#     name_en = fields.String(
#         validate=validate.Length(min=1, max=255),
#         description="项目英文名称"
#     )
#     status = fields.Boolean(
#         description="项目状态"
#     )
#     description = fields.String(
#         description="项目描述"
#     )
#
#     @validates("name_zh")
#     def validate_name_zh_update(self, value):
#         """更新时校验中文名称"""
#         if value is not None and not value.strip():
#             raise ValidationError("中文名称不能为空")


#数据集
class DatasetSchema(ma.SQLAlchemyAutoSchema):
    """数据集序列化 Schema"""
    # 时间字段格式化
    create_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")
    update_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")
    class Meta:
        model = Dataset
        load_instance = True





class DatasetCreateSchema(Schema):
    """数据集创建校验 Schema"""
    description = fields.String(
        description="数据集描述"
    )
    data_id = fields.Integer(
        description="对应数据ID"
    )



class DatasetUpdateSchema(Schema):
    """数据集更新校验 Schema"""
    description = fields.String(
        description="数据集描述"
    )
    data_id = fields.Integer(  # 改为整型
        description="对应数据ID"
    )



#映射配置
class MappingConfigSchema(ma.SQLAlchemyAutoSchema):
    """映射配置序列化 Schema"""
    # 时间字段格式化
    create_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")
    update_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")
    class Meta:
        model = MappingConfig
        load_instance = True




class MappingConfigCreateSchema(Schema):
    """映射配置创建校验 Schema"""
    ontology_id = fields.Integer(  # 改为整型
        required=True,
        description="关联本体ID"
    )
    name = fields.String(
        required=True,
        validate=validate.Length(min=1, max=255),
        description="配置名称"
    )
    mapping_rules = fields.Dict(
        description="映射规则"
    )
    description = fields.String(
        description="配置描述"
    )

    @validates("name")
    def validate_name(self, value):
        """验证配置名称不能为空"""
        if not value.strip():
            raise ValidationError("配置名称不能为空")


class MappingConfigUpdateSchema(Schema):
    """映射配置更新校验 Schema"""
    ontology_id = fields.Integer(  # 改为整型
        required=True,
        description="关联本体ID"
    )
    name = fields.String(
        validate=validate.Length(min=1, max=255),
        description="配置名称"
    )
    mapping_rules = fields.Dict(
        description="映射规则"
    )
    description = fields.String(
        description="配置描述"
    )

    @validates("name")
    def validate_name_update(self, value):
        """更新时校验配置名称"""
        if value is not None and not value.strip():
            raise ValidationError("配置名称不能为空")



#抽取任务
class ExtractionTaskSchema(ma.SQLAlchemyAutoSchema):
    """抽取任务序列化 Schema"""

    # 时间字段格式化
    create_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")
    update_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")
    start_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")
    end_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")

    class Meta:
        model = ExtractionTask
        load_instance = True



class ExtractionTaskCreateSchema(Schema):
    """抽取任务创建校验 Schema"""
    config_id = fields.Integer(  # 改为整型
        required=True,
        description="关联配置ID"
    )
    project_id = fields.Integer(  # 改为整型
        required=True,
        description="关联项目ID"
    )
    dataset_id = fields.Integer(  # 改为整型
        required=True,
        description="关联数据集ID"
    )
    name_task = fields.String(
        required=True,
        validate=validate.Length(min=1, max=255),
        description="任务名称"
    )
    status = fields.String(
        validate=validate.Length(min=1, max=50),
        description="任务状态"
    )
    description = fields.String(
        description="任务描述"
    )
    @validates("name_task")
    def validate_name_task(self, value):
        """验证任务名称不能为空"""
        if not value.strip():
            raise ValidationError("任务名称不能为空")

    @validates("status")
    def validate_status(self, value):
        """验证状态值是否有效"""
        if value and value not in ["pending", "running", "completed", "failed"]:
            raise ValidationError("无效的任务状态值")


class ExtractionTaskUpdateSchema(Schema):
    """抽取任务更新校验 Schema"""
    status = fields.String(
        validate=validate.Length(min=1, max=50),
        description="任务状态"
    )
    name_task = fields.String(
        validate=validate.Length(min=1, max=255),
        description="任务名称"
    )
    start_time = fields.DateTime(
        description="任务开始时间"
    )
    end_time = fields.DateTime(
        description="任务结束时间"
    )
    extracted_triples = fields.Dict(
        description="抽取的三元组结果"
    )
    description = fields.String(
        description="任务描述"
    )
    @validates("status")
    def validate_status(self, value):
        """验证状态值是否有效"""
        if value and value not in ["pending", "running", "completed", "failed"]:
            raise ValidationError("无效的任务状态值")