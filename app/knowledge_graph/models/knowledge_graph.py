from app.extensions import db
from datetime import datetime
import pytz
TZ_SHANGHAI = pytz.timezone('Asia/Shanghai')


class Entity(db.Model):
    """实体模型"""
    __tablename__ = 'ads_entity'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)  # 改为自增整数
    concept_id = db.Column(db.Integer, db.ForeignKey('ads_concept.id'))  # 改为整数
    name = db.Column(db.String(255))
    content = db.Column(db.String(255))
    properties = db.Column(db.JSON)
    create_time = db.Column(db.TIMESTAMP, default=lambda: datetime.now(TZ_SHANGHAI))
    update_time = db.Column(db.TIMESTAMP, default=lambda: datetime.now(TZ_SHANGHAI), onupdate=lambda: datetime.now(TZ_SHANGHAI))

    # 关系定义
    concept = db.relationship('Concept', backref='entities')

    def __repr__(self):
        return f'<Entity {self.id} ({self.name})>'

    def to_dict(self, include_properties=True):
        result = {
            'id': self.id,
            'concept_id': self.concept_id,
            'name': self.name,
            'content': self.content,
            'create_time': self.create_time.isoformat(),
            'update_time': self.update_time.isoformat()
        }
        if include_properties:
            result['properties'] = self.properties
        return result

class RelationInstance(db.Model):
    """关系实例模型"""
    __tablename__ = 'ads_relation'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)  # 改为自增整数
    relationType = db.Column(db.Integer, db.ForeignKey('dwd_relationtype.id'))
    head_entity = db.Column(db.Integer, db.ForeignKey('ads_entity.id'))  # 改为整数
    tail_entity = db.Column(db.Integer, db.ForeignKey('ads_entity.id'))  # 改为整数
    name = db.Column(db.String(255))
    content = db.Column(db.String(255))
    create_time = db.Column(db.TIMESTAMP, default=lambda: datetime.now(TZ_SHANGHAI))
    update_time = db.Column(db.TIMESTAMP, default=lambda: datetime.now(TZ_SHANGHAI), onupdate=lambda: datetime.now(TZ_SHANGHAI))


    def __repr__(self):
        return f'<RelationInstance {self.id} ({self.name})>'

    def to_dict(self):
        result = {
            'id': self.id,
            'relationType': self.relationType,
            'head_entity': self.head_entity,
            'tail_entity': self.tail_entity,
            'name': self.name,
            'content': "",  # 数据库字段已删除，用空字符串保持前端兼容
            'create_time': self.create_time.isoformat(),
            'update_time': self.update_time.isoformat()
        }
        return result

class FusionTask(db.Model):
    """实体融合任务模型"""
    __tablename__ = 'ads_fusion_task'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)  # 改为自增整数
    extractiontask_id = db.Column(  # 改为整数
        db.Integer,
        db.ForeignKey('ads_extraction_task.id', ondelete='SET NULL')  # 外键类型改为整数
    )
    status = db.Column(db.String(255))
    name = db.Column(db.String(255))
    description = db.Column(db.Text)
    auto_fusion = db.Column(db.Boolean, default=False)
    start_time = db.Column(db.DateTime)
    end_time = db.Column(db.DateTime)
    create_time = db.Column(db.TIMESTAMP, default=lambda: datetime.now(TZ_SHANGHAI))
    update_time = db.Column(db.TIMESTAMP, default=lambda: datetime.now(TZ_SHANGHAI), onupdate=lambda: datetime.now(TZ_SHANGHAI))


    def __repr__(self):
        return f'<FusionTask {self.name} (status: {self.status})>'

    def to_dict(self, include_extended=False):
        result = {
            'id': self.id,
            'extractiontask_id': self.extractiontask_id,
            'status': self.status,
            'name': self.name,
            'auto_fusion': self.auto_fusion,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'create_time': self.create_time.isoformat(),
            'update_time': self.update_time.isoformat()
        }
        if include_extended:
            result['description'] = self.description
        return result