from marshmallow import Schema, fields, validate, validates, ValidationError
from app.extensions import ma
from ..models import Entity, RelationInstance, FusionTask



#实体
class EntitySchema(ma.SQLAlchemyAutoSchema):
    """实体序列化 Schema"""
    # 时间字段格式化
    create_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")
    update_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")
    class Meta:
        model = Entity
        load_instance = True




class EntityCreateSchema(Schema):
    """实体创建校验 Schema"""
    concept_id = fields.Integer(  # 改为整型
        required=True,
        description="关联概念ID"
    )
    # 新增字段：实体名称
    name = fields.String(
        required=True,
        validate=validate.Length(max=255),
        description="实体名称"
    )
    # 新增字段：实体内容
    content = fields.String(
        validate=validate.Length(max=255),
        description="实体内容"
    )
    properties = fields.List(
        fields.Dict(),
        description="实体属性列表"
    )




class EntityUpdateSchema(Schema):
    """实体更新校验 Schema"""
    # 新增字段：实体名称
    name = fields.String(
        validate=validate.Length(max=255),
        description="实体名称"
    )
    # 新增字段：实体内容
    content = fields.String(
        validate=validate.Length(max=255),
        description="实体内容"
    )
    properties = fields.List(
        fields.Dict(),
        description="实体属性列表"
    )



#关系
class RelationInstanceSchema(ma.SQLAlchemyAutoSchema):
    """关系实例序列化 Schema"""
    # 时间字段格式化
    create_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")
    update_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")
    class Meta:
        model = RelationInstance
        load_instance = True




class RelationInstanceCreateSchema(Schema):
    """关系实例创建校验 Schema"""
    graph_id = fields.Integer(  # 改为整型
        required=True,
        description="关联图谱ID"
    )
    relation_id = fields.Integer(  # 改为整型
        required=True,
        description="关联关系类型ID"
    )
    head_entity = fields.Integer(  # 改为整型
        required=True,
        description="头实体ID"
    )
    tail_entity = fields.Integer(  # 改为整型
        required=True,
        description="尾实体ID"
    )
    # 新增字段：关系名称
    name = fields.String(
        required=True,
        validate=validate.Length(max=255),
        description="关系名称"
    )
    # 新增字段：关系内容
    content = fields.String(
        validate=validate.Length(max=255),
        description="关系内容"
    )




class RelationInstanceUpdateSchema(Schema):
    """关系实例更新校验 Schema"""
    # 新增字段：关系名称
    name = fields.String(
        validate=validate.Length(max=255),
        description="关系名称"
    )
    # 新增字段：关系内容
    content = fields.String(
        validate=validate.Length(max=255),
        description="关系内容"
    )



# 融合任务
class FusionTaskSchema(ma.SQLAlchemyAutoSchema):
    """融合任务序列化 Schema"""
    # 时间字段格式化
    create_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")
    update_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")
    start_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")  # 新增开始时间
    end_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")  # 新增结束时间
    #显式声明graph_id，否则不可见
    graph_id = fields.Integer(dump_only=True)  # 改为整型
    extractiontask_id = fields.Integer(dump_only=True)
    class Meta:
        model = FusionTask
        load_instance = True




class FusionTaskCreateSchema(Schema):
    """融合任务创建校验 Schema"""
    extractiontask_id = fields.Integer(  # 改为整型
        required=True,
        description="关联抽取任务ID"
    )
    ontology_id = fields.Integer(  # 改为整型
        description="关联本体ID"
    )
    name = fields.String(
        required=True,
        validate=validate.Length(min=1, max=255),
        description="任务名称"
    )
    description = fields.String(
        description="任务描述"
    )
    auto_fusion = fields.Boolean(
        missing=False,
        description="是否自动融合"
    )

    # 新增状态字段（创建时可能不需要，但保留接口）
    status = fields.String(
        validate=validate.Length(min=1, max=50),
        description="任务状态"
    )
    start_time = fields.DateTime(
        description="任务开始时间"
    )
    end_time = fields.DateTime(
        description="任务结束时间"
    )

    @validates("name")
    def validate_name(self, value):
        """验证任务名称不能为空"""
        if not value.strip():
            raise ValidationError("融合任务名称不能为空")

    @validates("status")
    def validate_status(self, value):
        """验证状态值是否有效（如果提供了状态）"""
        if value:
            valid_statuses = ["pending", "running", "completed", "failed"]
            if value not in valid_statuses:
                raise ValidationError(f"无效的任务状态值，可选值: {', '.join(valid_statuses)}")


class FusionTaskUpdateSchema(Schema):
    """融合任务更新校验 Schema"""
    status = fields.String(
        validate=validate.Length(min=1, max=50),
        description="任务状态"
    )
    name = fields.String(
        validate=validate.Length(min=1, max=255),
        description="任务名称"
    )
    description = fields.String(
        description="任务描述"
    )
    auto_fusion = fields.Boolean(
        description="是否自动融合"
    )
    start_time = fields.DateTime(
        description="任务开始时间"
    )
    end_time = fields.DateTime(
        description="任务结束时间"
    )

    @validates("status")
    def validate_status(self, value):
        """验证状态值是否有效"""
        valid_statuses = ["pending", "running", "completed", "failed"]
        if value and value not in valid_statuses:
            raise ValidationError(f"无效的任务状态值，可选值: {', '.join(valid_statuses)}")