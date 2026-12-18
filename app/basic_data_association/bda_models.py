from app.extensions import db
from datetime import datetime
from sqlalchemy.dialects.mysql import ENUM 
import pytz 
TZ_SHANGHAI = pytz.timezone('Asia/Shanghai')
# 数据类型表
class BasicDataType(db.Model):
    __tablename__ = 't_basic_data_data_types'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment='数据类型唯一标识符')
    name = db.Column(db.String(255), unique=True, nullable=False, comment='数据类型名称')
    description = db.Column(db.Text, nullable=True, comment='数据类型描述（可选）')
    create_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI), comment='创建时间')
    update_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI), onupdate=lambda: datetime.now(TZ_SHANGHAI), comment='更新时间')

    def __repr__(self):
        return f'<BasicDataType {self.name}>'

# --- 时空关联 ---
space_time_correlation_data_type_map = db.Table(
    't_basic_data_space_time_correlation_data_type_map',
    db.Column('map_id', db.Integer, primary_key=True, autoincrement=True, comment='映射记录唯一标识符'),
    db.Column('correlation_id', db.Integer, db.ForeignKey('t_basic_data_space_time_correlation.id', ondelete='CASCADE'), nullable=False, comment='外键, 关联到时空关联主表'),
    db.Column('data_type_id', db.Integer, db.ForeignKey('t_basic_data_data_types.id', ondelete='RESTRICT'), nullable=False, comment='外键, 关联到数据类型表'),
    db.Column('create_time', db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI), comment='创建时间'),
    db.Column('update_time', db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI), onupdate=lambda: datetime.now(TZ_SHANGHAI), comment='更新时间'),
    db.UniqueConstraint('correlation_id', 'data_type_id', name='uk_correlation_datatype_pair'),
    comment='时空关联与数据类型的多对多映射表'
)

class SpaceTimeCorrelation(db.Model):
    __tablename__ = 't_basic_data_space_time_correlation'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment='时空关联记录唯一标识符')
    correlation_name = db.Column(db.String(255), unique=True, nullable=False, comment='关联名称')
    time_value = db.Column(db.DateTime(timezone=True), nullable=True, comment='关联的时间点')
    region_value = db.Column(db.Text, nullable=True, comment='区域要素的具体值 (例如: "北京市海淀区", "POLYGON(...)")')
    status = db.Column(ENUM('已完成', '进行中', '未开始', name='enum_st_status_3states'), nullable=False, default='未开始', comment='记录状态')
    create_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI), comment='创建时间')
    update_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI), onupdate=lambda: datetime.now(TZ_SHANGHAI), comment='更新时间')
    description = db.Column(db.Text, nullable=True, comment='关联描述（可选）')

    data_types = db.relationship(
        'BasicDataType',
        secondary=space_time_correlation_data_type_map,
        backref=db.backref('space_time_correlations', lazy='dynamic'),
        doc='该时空关联所关联的数据类型列表'
    )
    def __repr__(self):
        return f'<SpaceTimeCorrelation {self.correlation_name}>'

# --- 任务关联 ---
task_correlation_data_type_map = db.Table(
    't_basic_data_task_correlation_data_type_map',
    db.Column('map_id', db.Integer, primary_key=True, autoincrement=True, comment='映射记录唯一标识符'),
    db.Column('task_correlation_id', db.Integer, db.ForeignKey('t_basic_data_task_correlation.id', ondelete='CASCADE'), nullable=False, comment='外键, 关联到任务关联主表'),
    db.Column('data_type_id', db.Integer, db.ForeignKey('t_basic_data_data_types.id', ondelete='RESTRICT'), nullable=False, comment='外键, 关联到数据类型表'),
    db.Column('create_time', db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI), comment='映射创建时间'),
    db.Column('update_time', db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI), onupdate=lambda: datetime.now(TZ_SHANGHAI), comment='映射更新时间'),
    db.UniqueConstraint('task_correlation_id', 'data_type_id', name='uk_task_corr_datatype_pair'),
    comment='任务关联与数据类型的多对多映射表'
)
# 任务关联主表
class TaskCorrelation(db.Model):
    __tablename__ = 't_basic_data_task_correlation'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment='任务关联记录唯一标识符')
    correlation_name = db.Column(db.String(255), unique=True, nullable=False, comment='关联名称')
    time_value = db.Column(db.DateTime(timezone=True), nullable=True, comment='关联的时间点')
    region_value = db.Column(db.Text, nullable=True, comment='区域要素的具体值')
    task_id_val = db.Column(db.String(255), nullable=True, comment='此条关联记录对应的任务号')
    task_type = db.Column(db.String(255), nullable=True, comment='任务类型')
    satellite_code = db.Column(db.String(255), nullable=True, comment='卫星代号')
    longitude = db.Column(db.DECIMAL(10, 7), nullable=True, comment='经度')
    latitude = db.Column(db.DECIMAL(10, 7), nullable=True, comment='纬度')
    status = db.Column(ENUM('已完成', '进行中', '未开始', name='enum_task_status_3states'), nullable=False, default='未开始', comment='记录状态')
    create_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI), comment='创建时间')
    update_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI), onupdate=lambda: datetime.now(TZ_SHANGHAI), comment='更新时间')
    description = db.Column(db.Text, nullable=True, comment='关联描述（可选）')

    data_types = db.relationship('BasicDataType', secondary=task_correlation_data_type_map, backref=db.backref('task_correlations', lazy='dynamic'))
    def __repr__(self):
        return f'<TaskCorrelation {self.correlation_name}>'

# --- MB关联 ---
mb_correlation_data_type_map = db.Table(
    't_basic_data_mb_correlation_data_type_map',
    db.Column('map_id', db.Integer, primary_key=True, autoincrement=True, comment='映射记录唯一标识符'),
    db.Column('mb_correlation_id', db.Integer, db.ForeignKey('t_basic_data_mb_correlation.id', ondelete='CASCADE'), nullable=False, comment='外键, 关联到MB关联主表'),
    db.Column('data_type_id', db.Integer, db.ForeignKey('t_basic_data_data_types.id', ondelete='RESTRICT'), nullable=False, comment='外键, 关联到数据类型表'),
    db.Column('create_time', db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI)),
    db.Column('update_time', db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI), onupdate=lambda: datetime.now(TZ_SHANGHAI)),
    db.UniqueConstraint('mb_correlation_id', 'data_type_id', name='uk_mb_corr_datatype_pair'),
    comment='MB关联与数据类型的多对多映射表'
)

class MBCorrelation(db.Model):
    __tablename__ = 't_basic_data_mb_correlation'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment='MB关联记录唯一标识符')
    correlation_name = db.Column(db.String(255), unique=True, nullable=False, comment='关联名称')
    time_value = db.Column(db.DateTime(timezone=True), nullable=True, comment='关联的时间点')
    mb_name = db.Column(db.String(255), nullable=True, comment='MB的名称 (由前端提供)')
    mb_category = db.Column(db.String(100), nullable=True, comment='MB的类型/类别 (例如: "移动MB", "固定MB", 目前为这两个)')
    longitude = db.Column(db.DECIMAL(10, 7), nullable=True, comment='经度')
    latitude = db.Column(db.DECIMAL(9, 7), nullable=True, comment='纬度')
    status = db.Column(ENUM('已完成', '进行中', '未开始', name='enum_mb_status_3states'), nullable=False, default='未开始', comment='记录状态')
    create_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI))
    update_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI), onupdate=lambda: datetime.now(TZ_SHANGHAI))
    description = db.Column(db.Text, nullable=True, comment='关联描述')
    data_types = db.relationship('BasicDataType', secondary=mb_correlation_data_type_map, backref=db.backref('mb_correlations', lazy='dynamic'))
    def __repr__(self):
        return f'<MBCorrelation {self.correlation_name}>'

# --- 事件关联 ---
event_correlation_data_type_map = db.Table(
    't_basic_data_event_correlation_data_type_map',
    db.Column('map_id', db.Integer, primary_key=True, autoincrement=True, comment='映射记录唯一标识符'),
    db.Column('event_correlation_id', db.Integer, db.ForeignKey('t_basic_data_event_correlation.id', ondelete='CASCADE'), nullable=False),
    db.Column('data_type_id', db.Integer, db.ForeignKey('t_basic_data_data_types.id', ondelete='RESTRICT'), nullable=False),
    db.Column('create_time', db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI)),
    db.Column('update_time', db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI), onupdate=lambda: datetime.now(TZ_SHANGHAI)),
    db.UniqueConstraint('event_correlation_id', 'data_type_id', name='uk_event_corr_datatype_pair'),
    comment='事件关联与数据类型的多对多映射表'
)

class EventCorrelation(db.Model):
    __tablename__ = 't_basic_data_event_correlation'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment='事件关联记录唯一标识符')
    correlation_name = db.Column(db.String(255), unique=True, nullable=False, comment='关联名称')
    time_value = db.Column(db.DateTime(timezone=True), nullable=True, comment='关联的时间点')
    region_value = db.Column(db.Text, nullable=True, comment='事件关联的区域描述信息')
    longitude = db.Column(db.DECIMAL(10, 7), nullable=True)
    latitude = db.Column(db.DECIMAL(9, 7), nullable=True)
    event_keywords = db.Column(db.Text, nullable=True, comment='事件关键词')
    mb_name = db.Column(db.String(255), nullable=True, comment='关联的MB名称')
    status = db.Column(ENUM('已完成', '进行中', '未开始', name='enum_event_status_3states'), nullable=False, default='未开始', comment='记录状态')
    create_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI))
    update_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI), onupdate=lambda: datetime.now(TZ_SHANGHAI))
    description = db.Column(db.Text, nullable=True)

    data_types = db.relationship('BasicDataType', secondary=event_correlation_data_type_map, backref=db.backref('event_correlations', lazy='dynamic'))
    def __repr__(self):
        return f'<EventCorrelation {self.correlation_name}>'

# --- 卫星关联 ---
satellite_correlation_data_type_map = db.Table(
    't_basic_data_satellite_correlation_data_type_map',
    db.Column('map_id', db.Integer, primary_key=True, autoincrement=True),
    db.Column('satellite_correlation_id', db.Integer, db.ForeignKey('t_basic_data_satellite_correlation.id', ondelete='CASCADE'), nullable=False),
    db.Column('data_type_id', db.Integer, db.ForeignKey('t_basic_data_data_types.id', ondelete='RESTRICT'), nullable=False),
    db.Column('create_time', db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI)),
    db.Column('update_time', db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI), onupdate=lambda: datetime.now(TZ_SHANGHAI)),
    db.UniqueConstraint('satellite_correlation_id', 'data_type_id', name='uk_satellite_corr_datatype_pair'),
    comment='卫星关联与数据类型的多对多映射表'
)

class SatelliteCorrelation(db.Model):
    __tablename__ = 't_basic_data_satellite_correlation'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment='卫星关联记录唯一标识符')
    correlation_name = db.Column(db.String(255), unique=True, nullable=False)
    time_value = db.Column(db.DateTime(timezone=True), nullable=True, comment='关联的时间点')
    satellite_id_val = db.Column(db.String(255), nullable=True, comment='卫星唯一编号')
    satellite_name = db.Column(db.String(255), nullable=True, comment='卫星名称')
    payload_type = db.Column(db.String(255), nullable=True, comment='载荷类型')
    resolution = db.Column(db.String(100), nullable=True, comment='分辨率')
    longitude = db.Column(db.DECIMAL(10, 7), nullable=True)
    latitude = db.Column(db.DECIMAL(9, 7), nullable=True)
    status = db.Column(ENUM('已完成', '进行中', '未开始', name='enum_sat_status_3states'), nullable=False, default='未开始', comment='记录状态')
    create_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI))
    update_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI), onupdate=lambda: datetime.now(TZ_SHANGHAI))
    description = db.Column(db.Text, nullable=True)

    data_types = db.relationship('BasicDataType', secondary=satellite_correlation_data_type_map, backref=db.backref('satellite_correlations', lazy='dynamic'))
    def __repr__(self):
        return f'<SatelliteCorrelation {self.correlation_name}>'

# --- 接收资源关联 ---
receive_resource_correlation_data_type_map = db.Table(
    't_basic_data_receive_resource_correlation_data_type_map',
    db.Column('map_id', db.Integer, primary_key=True, autoincrement=True),
    db.Column('receive_resource_correlation_id', db.Integer, db.ForeignKey('t_basic_data_receive_resource_correlation.id', ondelete='CASCADE'), nullable=False),
    db.Column('data_type_id', db.Integer, db.ForeignKey('t_basic_data_data_types.id', ondelete='RESTRICT'), nullable=False),
    db.Column('create_time', db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI)),
    db.Column('update_time', db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI), onupdate=lambda: datetime.now(TZ_SHANGHAI)),
    db.UniqueConstraint('receive_resource_correlation_id', 'data_type_id', name='uk_rcv_res_corr_dt_pair'),
    comment='接收资源关联与数据类型的多对多映射表'
)

class ReceiveResourceCorrelation(db.Model):
    __tablename__ = 't_basic_data_receive_resource_correlation'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True, comment='接收资源关联记录唯一标识符')
    correlation_name = db.Column(db.String(255), unique=True, nullable=False)
    time_value = db.Column(db.DateTime(timezone=True), nullable=True, comment='关联的时间点')
    satellite_code = db.Column(db.String(255), nullable=True, comment='关联的卫星代号')
    ground_station_id = db.Column(db.String(255), nullable=True, comment='卫星地面站编号')
    ground_station_name = db.Column(db.String(255), nullable=True, comment='卫星地面站名称')
    antenna_type = db.Column(db.String(255), nullable=True, comment='天线类型')
    feed_source_info = db.Column(db.Text, nullable=True, comment='馈源信息')
    lnb_info = db.Column(db.Text, nullable=True, comment='高频头信息')
    receiver_type = db.Column(db.String(255), nullable=True, comment='接收机类型')
    longitude = db.Column(db.DECIMAL(10, 7), nullable=True)
    latitude = db.Column(db.DECIMAL(9, 7), nullable=True)
    status = db.Column(ENUM('已完成', '进行中', '未开始', name='enum_rcv_status_3states'), nullable=False, default='未开始', comment='记录状态')
    create_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI))
    update_time = db.Column(db.TIMESTAMP(timezone=True), nullable=False, default=lambda: datetime.now(TZ_SHANGHAI), onupdate=lambda: datetime.now(TZ_SHANGHAI))
    description = db.Column(db.Text, nullable=True)

    data_types = db.relationship('BasicDataType', secondary=receive_resource_correlation_data_type_map, backref=db.backref('receive_resource_correlations', lazy='dynamic'))
    def __repr__(self):
        return f'<ReceiveResourceCorrelation {self.correlation_name}>'
