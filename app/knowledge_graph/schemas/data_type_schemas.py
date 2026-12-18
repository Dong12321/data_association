from marshmallow import Schema, fields, validate, validates, ValidationError
from app.extensions import ma
from ..models.data_type import DataType,ConceptEntityMapping,ConceptRelationsMapping


class DataTypeSchema(ma.SQLAlchemyAutoSchema):
    """数据类型序列化 Schema"""
    # 时间字段格式化
    create_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")
    update_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")

    class Meta:
        model = DataType
        load_instance = True


class DataTypeCreateSchema(Schema):
    """数据类型创建校验 Schema"""
    name = fields.String(
        required=True,
        validate=validate.Length(max=255),
        description="数据类型名称"
    )
    table_name = fields.String(
        required=True,
        validate=validate.Length(max=255),
        description="关联表名"
    )
    ontology_id = fields.Integer(
        description="关联本体ID",
        allow_none=True
    )
    description = fields.String(
        description="数据类型描述",
        allow_none=True
    )
    name_cn = fields.String(
        validate=validate.Length(max=255),
        description="中文名称",
        allow_none=True
    )


class DataTypeUpdateSchema(Schema):
    """数据类型更新校验 Schema"""
    name = fields.String(
        validate=validate.Length(max=255),
        description="数据类型名称"
    )
    table_name = fields.String(
        validate=validate.Length(max=255),
        description="关联表名"
    )
    ontology_id = fields.Integer(
        description="关联本体ID",
        allow_none=True
    )
    description = fields.String(
        description="数据类型描述",
        allow_none=True
    )
    name_cn = fields.String(
        validate=validate.Length(max=255),
        description="中文名称",
        allow_none=True
    )


class DataTypeSearchSchema(Schema):
    """数据类型查询参数 Schema"""
    keyword = fields.String(
        description="搜索关键词，会在名称和描述中搜索"
    )
    page = fields.Integer(
        validate=validate.Range(min=1),
        missing=1,
        description="页码，默认1"
    )
    pageSize = fields.Integer(
        validate=validate.Range(min=1, max=100),
        missing=10,
        description="每页数量，默认10，最大100"
    )


class TableColumnSchema(Schema):
    """表列查询参数 Schema"""
    table_name = fields.String(
        required=True,
        description="表名"
    )


class ColumnOptionSchema(Schema):
    """列选项 Schema"""
    name = fields.String(description="列名")
    data_type = fields.String(description="数据类型")


class TableColumnResponseSchema(Schema):
    """表列响应 Schema"""
    options = fields.List(fields.Nested(ColumnOptionSchema), description="列名选项列表")


class ConceptEntityMappingSchema(ma.SQLAlchemyAutoSchema):
    """概念实体映射序列化 Schema"""
    class Meta:
        model = ConceptEntityMapping
        load_instance = True
        include_fk = True

    # 时间字段格式化
    create_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")
    update_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")

    # 关联字段，用于展示
    attribute_name = fields.String(attribute='attribute.name', dump_only=True, description="属性名称")
    concept_name = fields.String(attribute='concept.name', dump_only=True, description="概念名称")
    # 注意：由于datatype_id是varchar而dwd_datatype.id是int，无法使用传统外键关系，datatype_name需要手动获取


class ConceptEntityMappingCreateSchema(Schema):
    """创建概念实体映射校验 Schema"""
    concept_id = fields.Integer(
        required=True,
        description="概念ID"
    )
    attribute_id = fields.Integer(
        required=True,
        description="属性ID"
    )
    datatype_id = fields.Raw(
        required=True,
        description="数据类型ID，支持整数或字符串"
    )
    column_name = fields.String(
        required=True,
        validate=validate.Length(min=1, max=255),
        description="映射的列名"
    )
    defaultvalue = fields.String(
        validate=validate.Length(max=255),
        description="默认值",
        missing=None,
        allow_none=True
    )


class ConceptEntityMappingUpdateSchema(Schema):
    """更新概念实体映射校验 Schema"""
    concept_id = fields.Integer(
        description="概念ID"
    )
    attribute_id = fields.Integer(
        description="属性ID"
    )
    datatype_id = fields.Raw(
        description="数据类型ID，支持整数或字符串"
    )
    column_name = fields.String(
        validate=validate.Length(min=1, max=255),
        description="映射的列名"
    )
    defaultvalue = fields.String(
        validate=validate.Length(max=255),
        description="默认值",
        allow_none=True
    )


class ConceptEntityMappingQuerySchema(Schema):
    """概念实体映射查询参数 Schema"""
    concept_id = fields.Integer(
        description="概念ID",
        missing=None
    )
    datatype_id = fields.String(
        description="数据类型ID",
        missing=None
    )
    keyword = fields.String(
        description="搜索关键词，会在属性名和列名中搜索",
        missing=None
    )
    page = fields.Integer(
        validate=validate.Range(min=1),
        missing=1,
        description="页码，默认1"
    )
    pageSize = fields.Integer(
        validate=validate.Range(min=1, max=100),
        missing=10,
        description="每页数量，默认10，最大100"
    )


class ConceptRelationsMappingSchema(ma.SQLAlchemyAutoSchema):
    """概念关系映射序列化 Schema"""
    class Meta:
        model = ConceptRelationsMapping
        load_instance = True
        include_fk = True

    # 时间字段格式化
    created_at = fields.DateTime(format="%Y-%m-%d %H:%M:%S")
    updated_at = fields.DateTime(format="%Y-%m-%d %H:%M:%S")


class ConceptRelationsMappingCreateSchema(Schema):
    """创建概念关系映射校验 Schema"""
    head_concept_attribute_mapping_id = fields.Integer(
        required=True,
        description="头部概念属性映射ID"
    )
    tail_concept_attribute_mapping_id = fields.Integer(
        required=True,
        description="尾部概念属性映射ID"
    )
    relationtype_id = fields.Integer(
        required=True,
        description="关系类型ID"
    )


class ConceptRelationsMappingUpdateSchema(Schema):
    """更新概念关系映射校验 Schema"""
    head_concept_attribute_mapping_id = fields.Integer(
        description="头部概念属性映射ID"
    )
    tail_concept_attribute_mapping_id = fields.Integer(
        description="尾部概念属性映射ID"
    )
    relationtype_id = fields.Integer(
        description="关系类型ID"
    )


class ConceptRelationsMappingQuerySchema(Schema):
    """概念关系映射查询参数 Schema"""
    head_mapping_id = fields.Integer(
        description="头部概念属性映射ID",
        missing=None
    )
    tail_mapping_id = fields.Integer(
        description="尾部概念属性映射ID",
        missing=None
    )
    relationtype_id = fields.Integer(
        description="关系类型ID",
        missing=None
    )
    keyword = fields.String(
        description="搜索关键词，会在关系类型名称中搜索",
        missing=None
    )
    page = fields.Integer(
        validate=validate.Range(min=1),
        missing=1,
        description="页码，默认1"
    )
    pageSize = fields.Integer(
        validate=validate.Range(min=1, max=100),
        missing=10,
        description="每页数量，默认10，最大100"
    )