import pytz as pytz
from flask_sqlalchemy import SQLAlchemy

from app.extensions import db
from datetime import datetime, timezone
TZ_SHANGHAI = pytz.timezone('Asia/Shanghai')
class TextTask(db.Model):
    __tablename__ = 't_text_task'
    id = db.Column(db.Integer, primary_key=True)
    task_name = db.Column(db.String(255), nullable=False)
    task_name_en = db.Column(db.String(255))
    create_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI),
                            comment='创建时间')
    update_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI),
                            onupdate=lambda: datetime.now(TZ_SHANGHAI), comment='更新时间')
    text_format = db.Column(db.String(100))
    summary_style = db.Column(db.String(100))
    keyword_library = db.Column(db.Text)
    filter_conditions = db.Column(db.Text)
    description = db.Column(db.Text)
    status = db.Column(db.String(20), default="pending")


    def to_dict(self):
        return {col.name: getattr(self, col.name) for col in self.__table__.columns}

class TextTaskResult(db.Model):
    __tablename__ = 't_text_task_result'
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('t_text_task.id'), nullable=False)
    text_summary = db.Column(db.Text)
    text_content = db.Column(db.Text)
    create_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI),
                            comment='创建时间')
    update_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI),
                            onupdate=lambda: datetime.now(TZ_SHANGHAI), comment='更新时间')

class TextEventEntry(db.Model):
    __tablename__ = 't_text_event_entry'
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('t_text_task.id'), nullable=False)
    event_start_time = db.Column(db.DateTime)
    event_end_time = db.Column(db.DateTime)
    event_topic = db.Column(db.String(255))
    event_entity = db.Column(db.String(255))
    description = db.Column(db.Text)
    create_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI),
                            comment='创建时间')
    update_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI),
                            onupdate=lambda: datetime.now(TZ_SHANGHAI), comment='更新时间')
class ImageTask(db.Model):
    __tablename__ = 't_image_task'
    id = db.Column(db.Integer, primary_key=True)
    task_name = db.Column(db.String(255), nullable=False)
    task_name_en = db.Column(db.String(255))
    create_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI),
                            comment='创建时间')
    update_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI),
                            onupdate=lambda: datetime.now(TZ_SHANGHAI), comment='更新时间')
    description = db.Column(db.Text)
    extract_type = db.Column(db.String(255))
    text_format = db.Column(db.String(255))
    status = db.Column(db.String(20), default="pending")

    # 使用 back_populates明确双向关系
    geo_result = db.relationship(
        'ImageTaskResultGeo',
        back_populates='geo_task',
        cascade='all, delete-orphan',
        uselist=False
    )
    scene_result = db.relationship(
        'ImageTaskResultScene',
        back_populates='scene_task',
        cascade='all, delete-orphan',
        uselist=False
    )
    target_result = db.relationship(
        'ImageTaskResultTarget',
        back_populates='target_task',
        cascade='all, delete-orphan',
        uselist=False
    )

    def to_dict(self):
        return {col.name: getattr(self, col.name) for col in self.__table__.columns}


class ImageTaskResultGeo(db.Model):
    __tablename__ = 't_image_task_result_geo'
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('t_image_task.id', ondelete="CASCADE"), nullable=False)
    result_json = db.Column(db.JSON, nullable=False)
    create_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI),
                            comment='创建时间')
    update_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI),
                            onupdate=lambda: datetime.now(TZ_SHANGHAI), comment='更新时间')

    # 明确反向引用
    geo_task = db.relationship(
        'ImageTask',
        back_populates='geo_result'
    )

    def to_dict(self):
        return {col.name: getattr(self, col.name) for col in self.__table__.columns}


class ImageTaskResultScene(db.Model):
    __tablename__ = 't_image_task_result_scene'
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('t_image_task.id', ondelete="CASCADE"), nullable=False)
    result_json = db.Column(db.JSON, nullable=False)
    create_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI),
                            comment='创建时间')
    update_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI),
                            onupdate=lambda: datetime.now(TZ_SHANGHAI), comment='更新时间')

    # 明确反向引用
    scene_task = db.relationship(
        'ImageTask',
        back_populates='scene_result'
    )

    def to_dict(self):
        return {col.name: getattr(self, col.name) for col in self.__table__.columns}


class ImageTaskResultTarget(db.Model):
    __tablename__ = 't_image_task_result_target'
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('t_image_task.id', ondelete="CASCADE"), nullable=False)
    result_json = db.Column(db.JSON, nullable=False)
    create_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI),
                            comment='创建时间')
    update_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI),
                            onupdate=lambda: datetime.now(TZ_SHANGHAI), comment='更新时间')

    # 明确反向引用
    target_task = db.relationship(
        'ImageTask',
        back_populates='target_result'
    )

    def to_dict(self):
        return {col.name: getattr(self, col.name) for col in self.__table__.columns}


class TextFile(db.Model):
    __tablename__ = 't_text_file'
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('t_text_task.id'), nullable=False)
    file_name = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(255), nullable=False)
    file_size = db.Column(db.BigInteger)  # 文件大小（字节）
    file_type = db.Column(db.String(100))  # 文件类型（如 PDF、TXT 等）
    create_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI),
                            comment='创建时间')
    update_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI),
                            onupdate=lambda: datetime.now(TZ_SHANGHAI), comment='更新时间')

    def to_dict(self):
        return {col.name: getattr(self, col.name) for col in self.__table__.columns}

class ImageFile(db.Model):
    __tablename__ = 't_image_file'
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('t_image_task.id'), nullable=False)
    file_name = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(255), nullable=False)
    file_size = db.Column(db.BigInteger)  # 文件大小（字节）
    file_type = db.Column(db.String(100))  # 文件类型（如 PDF、TXT 等）
    create_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI),
                            comment='创建时间')
    update_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI),
                            onupdate=lambda: datetime.now(TZ_SHANGHAI), comment='更新时间')

    def to_dict(self):
        return {col.name: getattr(self, col.name) for col in self.__table__.columns}