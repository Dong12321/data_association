# -*- coding: utf-8 -*-
# @Time    : 2025/6/8 09:43
# @Author  : HuLei
# @File    :data_extraction.py
# @Project : data-association
# License: MIT

from datetime import datetime
from app.extensions import db
from sqlalchemy.dialects.mysql import JSON
import pytz
TZ_SHANGHAI = pytz.timezone('Asia/Shanghai')

# class DataProject(db.Model):
#     """数据工程项目模型"""
#     __tablename__ =  'ads_data_project'
#     __table_args__ = {'extend_existing': True}
#
#     id = db.Column(db.Integer, primary_key=True, autoincrement=True)  # 改为自增整数
#     name_zh = db.Column(db.String(255))
#     name_en = db.Column(db.String(255))
#     status = db.Column(db.Boolean, default=False)
#     description = db.Column(db.Text)
#     create_time = db.Column(db.TIMESTAMP, default=lambda: datetime.now(TZ_SHANGHAI))
#     update_time = db.Column(
#         db.TIMESTAMP,
#         default=lambda: datetime.now(TZ_SHANGHAI),
#         onupdate=lambda: datetime.now(TZ_SHANGHAI)
#     )
#
#     # 关系定义
#     datasets = db.relationship('Dataset', backref='project', cascade='all, delete-orphan')
#     extraction_tasks = db.relationship('ExtractionTask', backref='project', cascade='all, delete-orphan')
#
#     def __repr__(self):
#         return f'<DataProject {self.name_zh}>'
#
#     def to_dict(self):
#         return {
#             'id': self.id,
#             'name_zh': self.name_zh,
#             'name_en': self.name_en,
#             'status': self.status,
#             'description': self.description,
#             'create_time': self.create_time.isoformat(),
#             'update_time': self.update_time.isoformat()
#         }


class Dataset(db.Model):
    """数据集模型"""
    __tablename__ =  'fdl_web_crawled'
    __table_args__ = {'extend_existing': True}

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)  # 改为自增整数
    description = db.Column(db.Text)
    data_id = db.Column(db.Integer)


    def __repr__(self):
        return f'<Dataset {self.name_zh}>'

    def to_dict(self):
        return {
            'id': self.id,
            'description': self.description,
            'data_id': self.data_id
        }

class MappingConfig(db.Model):
    """映射配置模型"""
    __tablename__ =  'ads_mapping_config'
    __table_args__ = {'extend_existing': True}

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)  # 改为自增整数
    ontology_id = db.Column(db.Integer, db.ForeignKey('ads_ontology.id'), nullable=False)  # 改为整数
    name = db.Column(db.String(255), nullable=False)  # 合并name_zh和name_en为统一的name字段
    mapping_rules = db.Column(JSON)  # 存储映射规则
    description = db.Column(db.Text)
    create_time =db.Column(db.TIMESTAMP, default=lambda: datetime.now(TZ_SHANGHAI))
    update_time = db.Column(
        db.TIMESTAMP,
        default=lambda: datetime.now(TZ_SHANGHAI),
        onupdate=lambda: datetime.now(TZ_SHANGHAI)
    )


    def __repr__(self):
        return f'<MappingConfig {self.name}>'

    def to_dict(self):
        return {
            'id': self.id,
            'ontology_id': self.ontology_id,
            'name': self.name,  # 统一使用name字段
            'mapping_rules': self.mapping_rules,
            'description': self.description,
            'create_time': self.create_time.isoformat(),
            'update_time': self.update_time.isoformat()
        }

class ExtractionTask(db.Model):
    """抽取任务模型"""
    __tablename__ =  'ads_extraction_task'
    __table_args__ = {'extend_existing': True}

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)  # 改为自增整数
    config_id = db.Column(db.Integer, db.ForeignKey('ads_mapping_config.id'), nullable=False)  # 改为整数
    project_id = db.Column(db.Integer)  # 改为整数
    dataset_id = db.Column(db.Integer)  # 改为整数
    name_task = db.Column(db.String(255))
    status = db.Column(db.String(50))  # 添加长度限制提高效率
    start_time = db.Column(db.DateTime)
    end_time = db.Column(db.DateTime)
    extracted_triples = db.Column(JSON)  # 存储抽取的三元组
    description = db.Column(db.Text)
    create_time = db.Column(db.TIMESTAMP, default=lambda: datetime.now(TZ_SHANGHAI))
    update_time = db.Column(
        db.TIMESTAMP,
        default=lambda: datetime.now(TZ_SHANGHAI),
        onupdate=lambda: datetime.now(TZ_SHANGHAI)
    )

    def __repr__(self):
        return f'<ExtractionTask {self.name_task}>'

    def to_dict(self):
        return {
            'id': self.id,
            'config_id': self.config_id,
            'project_id': self.project_id,
            'dataset_id': self.dataset_id,
            'name_task': self.name_task,
            'status': self.status,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'extracted_triples': self.extracted_triples,
            'description': self.description,
            'create_time': self.create_time.isoformat(),
            'update_time': self.update_time.isoformat()
        }