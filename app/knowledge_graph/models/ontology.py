from datetime import datetime
from app.extensions import db
import pytz
TZ_SHANGHAI = pytz.timezone('Asia/Shanghai')

class Ontology(db.Model):
    """本体模型"""
    __tablename__ = 'ads_ontology'
    __table_args__ = {'extend_existing': True}
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)  # 改为自增整数
    name = db.Column(db.String(255), nullable=False)  # 合并name_zh和name_en为统一的name字段
    description = db.Column(db.Text)
    create_time = db.Column(db.TIMESTAMP, default=lambda: datetime.now(TZ_SHANGHAI))
    update_time = db.Column(db.TIMESTAMP, default=lambda: datetime.now(TZ_SHANGHAI), onupdate=lambda: datetime.now(TZ_SHANGHAI))

    # 关系定义
    concepts = db.relationship('Concept', backref='ontology', cascade='all, delete-orphan')
    # attributes 关系已移除 - 属性现在作为独立实体存在，不与特定本体绑定

    def __repr__(self):
        return f'<Ontology {self.name}>'

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'create_time': self.create_time.strftime('%Y-%m-%d %H:%M:%S') if self.create_time else None,
            'update_time': self.update_time.strftime('%Y-%m-%d %H:%M:%S') if self.update_time else None
        }


class Attribute(db.Model):
    """属性模型 - 独立属性，不与特定本体绑定"""
    __tablename__ = 'ads_attribute'
    __table_args__ = {'extend_existing': True}
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)  # 改为自增整数
    name = db.Column(db.String(255), nullable=False)  # 合并name_zh和name_en为统一的name字段
    unit = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)
    create_time = db.Column(db.TIMESTAMP, default=lambda: datetime.now(TZ_SHANGHAI))
    update_time = db.Column(db.TIMESTAMP, default=lambda: datetime.now(TZ_SHANGHAI), onupdate=lambda: datetime.now(TZ_SHANGHAI))

    # 关系定义 - 通过概念属性关联表与概念关联
    concept_attributes = db.relationship('ConceptAttribute', backref='attribute', cascade='all, delete-orphan')
    # 概念实体映射关系
    concept_entity_mappings = db.relationship('ConceptEntityMapping', backref='attribute', cascade='all, delete-orphan')


    def __repr__(self):
        return f'<Attribute {self.name}>'

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'unit': self.unit,
            'description': self.description,
            'create_time': self.create_time.strftime('%Y-%m-%d %H:%M:%S') if self.create_time else None,
            'update_time': self.update_time.strftime('%Y-%m-%d %H:%M:%S') if self.update_time else None
        }


class Concept(db.Model):
    """概念模型"""
    __tablename__ = 'ads_concept'
    __table_args__ = {'extend_existing': True}
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)  # 改为自增整数
    ontology_id = db.Column(db.Integer, db.ForeignKey('ads_ontology.id'), nullable=False)  # 改为整数
    name = db.Column(db.String(255), nullable=False)  # 合并name_zh和name_en为统一的name字段
    parent_id = db.Column(db.Integer)  # 改为整数
    description = db.Column(db.Text)
    create_time = db.Column(db.TIMESTAMP, default=lambda: datetime.now(TZ_SHANGHAI))
    update_time = db.Column(db.TIMESTAMP, default=lambda: datetime.now(TZ_SHANGHAI), onupdate=lambda: datetime.now(TZ_SHANGHAI))

    # 关系定义
    concept_attributes = db.relationship('ConceptAttribute', backref='concept', cascade='all, delete-orphan')
    # 概念实体映射关系
    concept_entity_mappings = db.relationship('ConceptEntityMapping', backref='concept', cascade='all, delete-orphan')


    def __repr__(self):
        return f'<Concept {self.name}>'

    def to_dict(self, include_attributes=False):
        result = {
            'id': self.id,
            'ontology_id': self.ontology_id,
            'name': self.name,
            'parent_id': self.parent_id,
            'description': self.description,
            'create_time': self.create_time.strftime('%Y-%m-%d %H:%M:%S'),
            'update_time': self.update_time.strftime('%Y-%m-%d %H:%M:%S')
        }
        if include_attributes:
            # 返回属性的详细信息，包含名称
            result['attributes'] = [
                {
                    'id': attr.attribute_id,
                    'name': attr.attribute.name if attr.attribute else None
                }
                for attr in self.concept_attributes
            ]
        return result



class Relation_Type(db.Model):
    """关系类型模型"""
    __tablename__ = 'dwd_relationtype'
    __table_args__ = {'extend_existing': True}
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)  # 改为自增整数
    name = db.Column(db.String(255), nullable=False)  # 合并name_zh和name_en为统一的name字段
    description = db.Column(db.Text)
    create_time = db.Column(db.TIMESTAMP, default=lambda: datetime.now(TZ_SHANGHAI))
    update_time = db.Column(db.TIMESTAMP, default=lambda: datetime.now(TZ_SHANGHAI), onupdate=lambda: datetime.now(TZ_SHANGHAI))


    def to_dict(self):
        result = {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'create_time': self.create_time.isoformat(),
            'update_time': self.update_time.isoformat()
        }
        return result


class ConceptAttribute(db.Model):
    """概念-属性关联表"""
    __tablename__ = 'ads_concept_attribute'
    __table_args__ = {'extend_existing': True}
    concept_id = db.Column(db.Integer, db.ForeignKey('ads_concept.id'), primary_key=True)  # 改为整数
    attribute_id = db.Column(db.Integer, db.ForeignKey('ads_attribute.id'), primary_key=True)  # 改为整数
    create_time = db.Column(db.TIMESTAMP, default=lambda: datetime.now(TZ_SHANGHAI))
    update_time = db.Column(db.TIMESTAMP, default=lambda: datetime.now(TZ_SHANGHAI), onupdate=lambda: datetime.now(TZ_SHANGHAI))

    def __repr__(self):
        return f'<ConceptAttribute concept:{self.concept_id} attr:{self.attribute_id}>'
