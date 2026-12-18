from marshmallow import Schema, fields, validate, validates, ValidationError
from app.extensions import ma
from marshmallow.validate import Length
from ..models import Ontology, Concept, Attribute, ConceptAttribute, Relation_Type


# 本体模型
class OntologySchema(ma.SQLAlchemyAutoSchema):
    """本体序列化模式（支持模型与字典互转）"""
    create_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")
    update_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")
    class Meta:
        model = Ontology
        load_instance = True


class OntologyCreateSchema(Schema):
    """本体创建验证模式（强校验，必填字段+格式约束）"""
    name = fields.String(
        required=True,
        validate=validate.Length(max=255),
        description="本体名称"
    )
    description = fields.String(
        description="本体描述（可选，支持长文本）"
    )

    @validates("name")
    def validate_name(self, value):
        """验证名称：不能全为空白字符"""
        if not value.strip():
            raise ValidationError("名称不能全为空白字符")


class OntologyUpdateSchema(Schema):
    """本体更新验证模式（弱校验，支持部分字段修改）"""
    name = fields.String(
        validate=validate.Length(max=255),
        description="本体名称（可选，修改时传入）"
    )
    description = fields.String(
        description="本体描述（可选，修改时传入，支持长文本）"
    )

    @validates("name")
    def validate_name_update(self, value):
        """验证名称（更新时兼容空值传入，但非空时需有效）"""
        if value is not None and not value.strip():
            raise ValidationError("名称不能全为空白字符")


# 属性
class AttributeSchema(ma.SQLAlchemyAutoSchema):
    """属性序列化 Schema（支持模型与字典互转）"""
    create_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")
    update_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")
    class Meta:
        model = Attribute  # 关联 Attribute 模型
        load_instance = True  # 启用「字典→模型实例」加载
        # 如需排除字段，可添加：exclude = ("create_time",)


class AttributeCreateSchema(Schema):
    """属性创建校验 Schema（强约束）"""
    name = fields.String(
        required=True,
        validate=Length(max=255),  # 名称最大 255 字符
        description="属性名称"
    )
    unit = fields.String(
        required=True,
        validate=Length(max=255),  # 单位最大 255 字符
        description="属性单位（必填）"
    )
    description = fields.String(
        description="属性描述（可选，支持长文本）"
    )

    @validates("name")
    def validate_name(self, value: str):
        """验证名称：不能全为空白字符"""
        if not value.strip():
            raise ValidationError("名称不能全为空白字符")


class AttributeUpdateSchema(Schema):
    """属性更新校验 Schema（弱约束）"""
    name = fields.String(
        validate=Length(max=255),  # 名称（可选修改）
        description="属性名称（可选）"
    )
    unit = fields.String(
        validate=Length(max=255),  # 单位（可选修改）
        description="属性单位（可选）"
    )
    description = fields.String(
        description="属性描述（可选，支持长文本）"
    )

    @validates("name")
    def validate_name_update(self, value):
        """更新时校验名称（非空时需有效）"""
        if value is not None and not value.strip():
            raise ValidationError("名称不能全为空白字符")


# 概念
class ConceptSchema(ma.SQLAlchemyAutoSchema):
    """概念序列化 Schema（支持模型与字典互转）"""


    # 时间字段格式化（ISO 标准格式）
    create_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")
    update_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")

    class Meta:
        model = Concept  # 关联 Concept 模型
        load_instance = True  # 启用「字典→模型实例」加载
        # 如需排除字段，可添加：exclude = ("parent_id",)


class ConceptCreateSchema(Schema):
    """概念创建校验 Schema（强约束）"""
    ontology_id = fields.Integer(  # 改为整型
        required=True,
        description="所属本体 ID"
    )
    name = fields.String(
        required=True,
        validate=Length(max=255),  # 名称最大 255 字符
        description="概念名称"
    )
    parent_id = fields.Integer(  # 改为整型
        description="父概念 ID（可选）"
    )
    description = fields.String(
        description="概念描述（可选，支持长文本）"
    )
    mapping_rules = fields.Dict(
        description="映射规则"
    )
    attributes = fields.List(  # 内部字段类型改为整型
        fields.Integer(),
        required=False,
        missing=[],
        description="关联的属性ID列表（可选）"
    )

    @validates("name")
    def validate_name(self, value: str):
        """验证名称：不能全为空白字符"""
        if not value.strip():
            raise ValidationError("名称不能全为空白字符")


class ConceptUpdateSchema(Schema):
    """概念更新校验 Schema（弱约束）"""
    ontology_id = fields.Integer(  # 改为整型
        description="所属本体 ID（可选）"
    )
    name = fields.String(
        validate=Length(max=255),  # 名称（可选修改）
        description="概念名称（可选）"
    )
    parent_id = fields.Integer(  # 改为整型
        allow_none=True,
        description="父概念 ID（可选）"
    )
    description = fields.String(
        description="概念描述（可选，支持长文本）"
    )
    mapping_rules = fields.Dict(
        description="映射规则"
    )

    attributes = fields.List(  # 内部字段类型改为整型
        fields.Integer(),
        required=False,
        missing=[],
        description="关联的属性ID列表（可选）"
    )

    @validates("name")
    def validate_name_update(self, value):
        """更新时校验名称（非空时需有效）"""
        if value is not None and not value.strip():
            raise ValidationError("名称不能全为空白字符")

    @validates("attributes")
    def validate_attributes(self, value: list):
        """验证属性ID列表的有效性"""
        # 去重处理
        if len(value) != len(set(value)):
            raise ValidationError("属性ID列表不能包含重复项")

        # 检查列表中是否有重复ID
        duplicates = set()
        for attr_id in value:
            if attr_id in duplicates:
                raise ValidationError(f"属性ID列表包含重复项: {attr_id}")
            duplicates.add(attr_id)


# 关系
class Relation_TypeSchema(ma.SQLAlchemyAutoSchema):
    """关系类型序列化 Schema（支持模型与字典互转）"""

    # 时间字段格式化（ISO 标准格式）
    create_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")
    update_time = fields.DateTime(format="%Y-%m-%d %H:%M:%S")

    class Meta:
        model = Relation_Type  # 关联 Relation_Type 模型
        load_instance = True  # 启用「字典→模型实例」加载


class Relation_TypeCreateSchema(Schema):
    """关系类型创建校验 Schema（强约束）"""
    name = fields.String(
        required=True,
        validate=Length(max=255),
        description="关系类型名称"
    )
    description = fields.String(
        description="关系类型描述（可选）"
    )




class Relation_TypeUpdateSchema(Schema):
    """关系类型更新校验 Schema（弱约束）"""
    name = fields.String(
        validate=Length(max=255),
        description="关系类型名称（可选）"
    )
    description = fields.String(
        description="关系类型描述（可选）"
    )


