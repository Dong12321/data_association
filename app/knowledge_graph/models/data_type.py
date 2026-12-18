from app.extensions import db
from datetime import datetime
import pytz
TZ_SHANGHAI = pytz.timezone('Asia/Shanghai')


class DataType(db.Model):
    """数据类型模型 - 对应dwd_datatype表"""
    __tablename__ = 'dwd_datatype'
    __table_args__ = {'extend_existing': True}

    # 根据实际数据库结构（您提供的表结构）
    id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment='数据类型的唯一标识')
    name = db.Column(db.String(255), nullable=True, comment='数据类型的英文名')
    table_name = db.Column(db.String(255), nullable=True, comment='数据表的名称')
    ontology_id = db.Column(db.Integer, nullable=True, comment='标记数据的处理后可归属的本体模型')
    description = db.Column(db.String(255), nullable=True, comment='描述信息')
    create_time = db.Column(db.TIMESTAMP, nullable=False, default=lambda: datetime.now(TZ_SHANGHAI), comment='数据创建时间')
    update_time = db.Column(db.TIMESTAMP, nullable=False, default=lambda: datetime.now(TZ_SHANGHAI), onupdate=lambda: datetime.now(TZ_SHANGHAI), comment='数据更新时间')
    name_cn = db.Column(db.String(255), nullable=True, comment='中文名，便于查看')

    # 由于ads_concept_entity_mapping.datatype_id是varchar类型，而dwd_datatype.id是int类型
    # 我们需要创建一个属性来建立关系，但不使用传统的外键约束
    @property
    def id_str(self):
        """返回id的字符串表示，用于与ConceptEntityMapping的datatype_id匹配"""
        return str(self.id)

    def __repr__(self):
        return f'<DataType {self.id} ({self.name})>'

    def to_dict(self):
        """将模型转换为字典格式"""
        return {
            'id': self.id,
            'name': self.name,
            'table_name': self.table_name,
            'ontology_id': self.ontology_id,
            'description': self.description,
            'name_cn': self.name_cn,
            'create_time': self.create_time.strftime('%Y-%m-%d %H:%M:%S') if self.create_time else None,
            'update_time': self.update_time.strftime('%Y-%m-%d %H:%M:%S') if self.update_time else None
        }

class ConceptEntityMapping(db.Model):
    """概念实体映射模型 - 对应ads_concept_entity_mapping表"""
    __tablename__ = 'ads_concept_entity_mapping'
    __table_args__ = {'extend_existing': True}

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True, comment='主键')
    concept_id = db.Column(db.Integer, db.ForeignKey('ads_concept.id'), nullable=False, comment='概念id，参照表ads_concept_attribute')
    attribute_id = db.Column(db.Integer, db.ForeignKey('ads_attribute.id'), nullable=False, comment='属性id，参照表ads_concept_attribute')
    datatype_id = db.Column(db.String(255), nullable=False, comment='数据类型id，参照表dwd_datatype')
    column_name = db.Column(db.String(255), nullable=False, comment='映射的列名，具体参照数据类型id对应的表')
    defaultvalue = db.Column(db.String(255), comment='默认值，用于判断该字段数据属于哪一类')
    create_time = db.Column(db.TIMESTAMP, default=lambda: datetime.now(TZ_SHANGHAI), nullable=False, comment='创建时间')
    update_time = db.Column(db.TIMESTAMP, default=lambda: datetime.now(TZ_SHANGHAI), onupdate=lambda: datetime.now(TZ_SHANGHAI), nullable=False, comment='更新时间')


    def __repr__(self):
        return f'<ConceptEntityMapping {self.id} (concept:{self.concept_id}, datatype:{self.datatype_id})>'

    def to_dict(self):
        """将模型转换为字典格式"""
        return {
            'id': self.id,
            'concept_id': self.concept_id,
            'attribute_id': self.attribute_id,
            'datatype_id': self.datatype_id,
            'column_name': self.column_name,
            'defaultvalue': self.defaultvalue,
            'create_time': self.create_time.strftime('%Y-%m-%d %H:%M:%S') if self.create_time else None,
            'update_time': self.update_time.strftime('%Y-%m-%d %H:%M:%S') if self.update_time else None
        }


class ConceptRelationsMapping(db.Model):
    """概念关系映射模型 - 对应ads_concept_relations_mapping表"""
    __tablename__ = 'ads_concept_relations_mapping'
    __table_args__ = {'extend_existing': True}

    id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment='主键')
    head_concept_attribute_mapping_id = db.Column(db.Integer, nullable=False, comment='头部概念属性映射ID')
    tail_concept_attribute_mapping_id = db.Column(db.Integer, nullable=False, comment='尾部概念属性映射ID')
    relationtype_id = db.Column(db.Integer, nullable=False, comment='关系类型ID')
    created_at = db.Column(db.TIMESTAMP, default=lambda: datetime.now(TZ_SHANGHAI), nullable=False, comment='创建时间')
    updated_at = db.Column(db.TIMESTAMP, default=lambda: datetime.now(TZ_SHANGHAI), onupdate=lambda: datetime.now(TZ_SHANGHAI), nullable=False, comment='更新时间')

    def __repr__(self):
        return f'<ConceptRelationsMapping {self.id} (head:{self.head_concept_attribute_mapping_id}→tail:{self.tail_concept_attribute_mapping_id})>'

    def to_dict(self):
        """将模型转换为字典格式"""
        return {
            'id': self.id,
            'head_concept_attribute_mapping_id': self.head_concept_attribute_mapping_id,
            'tail_concept_attribute_mapping_id': self.tail_concept_attribute_mapping_id,
            'relationtype_id': self.relationtype_id,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None
        }
