from app.extensions import db
from sqlalchemy.dialects.mysql import INTEGER
FDL_EO_IMAGE = 'fdl_eo_image'

class DWD_Fixed_Target_Rel(db.Model):
    __tablename__ = 'dwd_fixed_target_rel'
    id = db.Column(db.BigInteger, primary_key=True)
    TargetID = db.Column(db.String(255), nullable=False)
    TargetName = db.Column(db.String(255), nullable=False)
    TargetType = db.Column(db.Integer, nullable=False)
    DataID = db.Column(db.String(255), nullable=False)
    DataType = db.Column(db.Integer, nullable=False)
    DataDate = db.Column(db.Date, nullable=False)
    DataSource = db.Column(db.String(255), nullable=False)
    OperateTime = db.Column(db.Date, nullable=False)
    OperateStatus = db.Column(db.Integer, nullable=False)


class DWD_Task_Rel(db.Model):
    __tablename__ = 'dwd_task_rel'
    # 将 _id 作为主键
    id = db.Column(db.String(255), primary_key=True)
    # 任务相关字段
    task_id = db.Column('TaskId', db.String(255))
    task_name = db.Column('TaskName', db.String(255))
    target_name = db.Column('TargetName', db.String(255))
    # 关联数据相关字段
    data_id = db.Column('DataId', db.String(255))
    data_type = db.Column('DataType', db.Integer)
    data_date = db.Column('DataDate', db.Date)
    data_source = db.Column('DataSource', db.String(255))
    # 操作状态字段
    operate_time = db.Column('OperateTime', db.Date)
    operate_status = db.Column('OperateStatus', db.Integer)

class FDL_EO_Image(db.Model):
    __tablename__ = 'fdl_eo_image'

    id = db.Column(db.BigInteger, primary_key=True)
    data_id = db.Column('data_id', db.Integer, nullable=False)

    satellite_id = db.Column('satellite_id', db.String(10))
    sensor_id = db.Column('sensor_id', db.String(10))
    product_level = db.Column('product_level', db.String(100))
    product_type = db.Column('product_type', db.String(20))

    image_start_date = db.Column('image_start_date', db.DateTime)
    image_end_date = db.Column('image_end_date', db.DateTime)

    rec_station_id = db.Column('rec_station_id', db.String(20))
    orbit_id = db.Column('orbit_id', db.String(30))
    obs_plan_id = db.Column('obs_plan_id', db.String(30))

    image_quality = db.Column('image_quality', db.String(1))
    image_mode = db.Column('image_mode', db.String(10))

    roll_angle = db.Column('roll_angle', db.Float)
    pitch_angle = db.Column('pitch_angle', db.Float)
    yaw_angle = db.Column('yaw_angle', db.Float)

    scene_id = db.Column('scene_id', db.String(20))

    product_date = db.Column('product_date', db.DateTime)
    product_id = db.Column('product_id', db.String(255))

    data_size = db.Column('data_size', db.BigInteger)
    archive_date = db.Column('archive_date', db.DateTime)

    sun_elevation = db.Column('sun_elevation', db.Float)
    sun_azimuth = db.Column('sun_azimuth', db.Float)

    file_name = db.Column('file_name', db.String(255))
    cloud_percent = db.Column('cloud_percent', db.Float)

    favorites_flag = db.Column('favorites_flag', db.Integer)
    recycle_flag = db.Column('recycle_flag', db.Integer)

    data_path = db.Column('data_path', db.String(255))
    thumb = db.Column('thumb', db.String(255))
    thumb_id = db.Column('thumb_id', db.String(255))

    dead_time = db.Column('dead_time', db.String(20))

    sensitive_flag = db.Column('sensitive_flag', db.Integer)
    dss_flag = db.Column('dss_flag', db.Integer)
    ids_flag = db.Column('ids_flag', db.Integer)

    task_id = db.Column('task_id', db.String(100))

    download_count = db.Column('download_count', db.Integer)
    download_size = db.Column('download_size', db.BigInteger)

    browse = db.Column('browse', db.String(255))
    browse_id = db.Column('browse_id', db.String(255))

    data_detail = db.Column('data_detail', db.JSON)

    create_dept = db.Column('create_dept', db.BigInteger)
    create_by = db.Column('create_by', db.BigInteger)
    create_time = db.Column('create_time', db.DateTime)

    update_by = db.Column('update_by', db.BigInteger)
    update_time = db.Column('update_time', db.DateTime)

    fusion_method = db.Column('fusion_method', db.String(20))
    earth_model = db.Column('earth_model', db.String(20))
    pixel_spacing = db.Column('pixel_spacing', db.String(20))

    quality_processing_time = db.Column('quality_processing_time', db.DateTime)

    std_dxy = db.Column('std_dxy', db.Float)
    ce90_dxy = db.Column('ce90_dxy', db.Float)
    avg_dxy = db.Column('avg_dxy', db.Float)

    color_diff_flag = db.Column('color_diff_flag', db.Integer)
    color_diff_nums = db.Column('color_diff_nums', db.Integer)
    color_quality_grade = db.Column('color_quality_grade', db.Integer)

    data_lose_flag = db.Column('data_lose_flag', db.Integer)
    data_lose_nums = db.Column('data_lose_nums', db.Integer)
    data_quality_grade = db.Column('data_quality_grade', db.Integer)

    saturation_overflow_flag = db.Column('saturation_overflow_flag', db.Integer)
    saturation_overflow_nums = db.Column('saturation_overflow_nums', db.Integer)
    saturation_quality_grade = db.Column('saturation_quality_grade', db.Integer)

    avg_mtf_h = db.Column('avg_mtf_h', db.Integer)
    avg_mtf_v = db.Column('avg_mtf_v', db.Integer)
    avg_snr = db.Column('avg_snr', db.Integer)

    quality_detail = db.Column('quality_detail', db.JSON)
    sar_detail = db.Column('sar_detail', db.JSON)

    center_longitude = db.Column('center_longitude', db.String(24))
    center_latitude = db.Column('center_latitude', db.String(24))

    upper_left_longitude = db.Column('upper_left_longitude', db.String(255))
    upper_left_latitude = db.Column('upper_left_latitude', db.String(255))

    upper_right_longitude = db.Column('upper_right_longitude', db.String(255))
    upper_right_latitude = db.Column('upper_right_latitude', db.String(255))

    lower_right_longitude = db.Column('lower_right_longitude', db.String(20))
    lower_right_latitude = db.Column('lower_right_latitude', db.String(20))

    lower_left_longitude = db.Column('lower_left_longitude', db.String(255))
    lower_left_latitude = db.Column('lower_left_latitude', db.String(255))

    segment_id = db.Column('segment_id', db.String(20))
    order_id = db.Column('order_id', db.String(30))
    job_id = db.Column('job_id', db.String(100))

    country_flag = db.Column('country_flag', db.String(50))
    province_flag = db.Column('province_flag', db.String(50))
    city_flag = db.Column('city_flag', db.String(50))

    scene_path = db.Column('scene_path', db.String(255))
    scene_row = db.Column('scene_row', db.String(255))

    l0_data_id = db.Column('l0_data_id', db.String(255))
    raw_data_id = db.Column('raw_data_id', db.String(255))

    dms_store_flag = db.Column('dms_store_flag', db.Integer)
    exist_flag = db.Column('exist_flag', db.Integer)

    area_target = db.Column('area_target', db.String(255))
    target_name = db.Column('target_name', db.String(255))

    isProcessed = db.Column('isProcessed', db.SmallInteger)

    geTerrainType = db.Column('geTerrainType', db.Text)
    geLandCover = db.Column('geLandCover', db.Text)
    geNaturalGeoEntities = db.Column('geNaturalGeoEntities', db.Text)
    kaAreaCategory = db.Column('kaAreaCategory', db.Text)

    targetType = db.Column('targetType', db.Text)
    kafcFacilityCategory = db.Column('kafcFacilityCategory', db.Text)
    targetsState = db.Column('targetsState', db.Text)
    targetsPosition = db.Column('targetsPosition', db.Text)

    description = db.Column('description', db.Text)

    insert_time = db.Column('insert_time', db.DateTime)

    file_id = db.Column('file_id', db.BigInteger)
    mgrs_grids = db.Column('mgrs_grids', db.Text)

    outpuPath = db.Column('outpuPath', db.String(255))

    interpreted = db.Column('interpreted', db.Integer)

    associationTag = db.Column('associationTag', db.Integer)

    batch_job_id = db.Column('batch_job_id', db.BigInteger)
    batch_job_time = db.Column('batch_job_time', db.DateTime)

    parse_source_type = db.Column('parse_source_type', db.Integer)

    data_quality_result = db.Column('data_quality_result', db.Text)
    pk_id = db.Column('pk_id', db.String(255))
    dqm_update_task = db.Column('dqm_update_task', db.BigInteger)

    data_quality_gfxjc_result = db.Column('data_quality_gfxjc_result', db.String(32))
    data_quality_range_result = db.Column('data_quality_range_result', db.String(32))
    data_quality_null_result = db.Column('data_quality_null_result', db.String(32))
    data_quality_yzx_result = db.Column('data_quality_yzx_result', db.String(32))

    station = db.Column('station', db.String(255))
    target_id = db.Column('target_id', db.String(500))

    cross_site_backup = db.Column('cross_site_backup', db.Integer)

    quality_failed_flag = db.Column('quality_failed_flag', db.Integer)

    scene_count = db.Column('scene_count', db.Integer)
    scene_path_bias = db.Column('scene_path_bias', db.String(255))
    scene_row_bias = db.Column('scene_row_bias', db.String(255))

    spatial = db.Column('spatial', db.String(2000))

class ods_rs_target_sample_image(db.Model):
    __tablename__ = 'ods_rs_target_sample_image'
    id = db.Column(db.BigInteger, primary_key=True)
    sample_image_id = db.Column(db.Integer)
    src_image_id = db.Column(db.String(50))
    sample_image_relative_location = db.Column(db.String(255))
    image_channel = db.Column(db.Integer)
    image_width = db.Column(db.Float)
    image_height = db.Column(db.Float)
    center_x = db.Column(db.Float)
    center_y = db.Column(db.Float)
    image_angle = db.Column(db.Float)
    image_geo_wkt = db.Column(db.Text)
    points = db.Column(db.Text)  # JSON -> Text
    slice_points = db.Column(db.Text)  # JSON -> Text
    level = db.Column(db.Integer)
    suitable_direction = db.Column(db.String(255))
    typical = db.Column(db.String(255))
    state = db.Column(db.Integer)
    background = db.Column(db.String(255))
    tiff_slice_dir_map = db.Column(db.Text)  # JSON -> Text
    sample_json = db.Column(db.Text)  # JSON -> Text
    json_reserved = db.Column(db.Text)  # JSON -> Text
    int_reserved = db.Column(db.Integer)
    char_reserved = db.Column(db.String(255))
    audit_status = db.Column(db.Integer)
    auditor = db.Column(db.String(255))
    audit_time = db.Column(db.DateTime)
    audit_fail_reason = db.Column(db.String(50))
    create_time = db.Column(db.DateTime)
    create_user_id = db.Column(db.Integer)
    last_modifytime = db.Column(db.DateTime)
    last_modify_user_id = db.Column(db.Integer)
    target_level_id = db.Column(db.Integer)
    is_delete = db.Column(db.Integer)
    task_id = db.Column(db.Integer)
    image_label = db.Column(db.Integer)
    factor_label = db.Column(db.Integer)
    historical_samples = db.Column(db.Integer)
    azimuth_angle = db.Column(db.Float)
    incident_angle = db.Column(db.Float)
    level_first = db.Column(db.Integer)
    level_second = db.Column(db.Integer)
    level_third = db.Column(db.Integer)
    level_fourth = db.Column(db.Integer)
    level_fifth = db.Column(db.Integer)
    level_all = db.Column(db.String(255))
    image_physical_height = db.Column(db.Float)
    image_physical_width = db.Column(db.Float)
    movement_speed = db.Column(db.Float)
    movement_direction = db.Column(db.Float)
    working_condition = db.Column(db.String(255))
    image_state = db.Column(db.String(255))
    optical_camouflage = db.Column(db.String(255))
    covering_situation = db.Column(db.String(255))
    infrared_camouflage = db.Column(db.String(255))
    sar_camouflage = db.Column(db.String(255))
    hyper_spectral_camouflage = db.Column(db.String(255))
    atmospheric_attenuation = db.Column(db.String(255))
    smoke_type = db.Column(db.String(255))
    terrestrial_environment = db.Column(db.String(255))
    object_name = db.Column(db.String(255))
    insert_time = db.Column(db.DateTime)
    mgrs_grids = db.Column(db.Text)
    associationTag = db.Column(INTEGER(5, unsigned=True, zerofill=True))

    batch_job_id = db.Column(db.BigInteger)
    batch_job_time = db.Column(db.DateTime)
    pk_id = db.Column(db.String(255))

class fdl_meta_event(db.Model):
    __tablename__ = 'fdl_meta_event'
    ID = db.Column(db.String(255), primary_key=True)
    EventName = db.Column(db.String(1024))
    Abstract = db.Column(db.String(1024))
    KeyWords = db.Column(db.String(1024))

    area_target = db.Column(db.String(255))
    target_name = db.Column(db.String(1024))
    targetType = db.Column(db.String(255))
    description = db.Column(db.String(3000))

    StartTime = db.Column(db.Date)
    EndTime = db.Column(db.Date)

    Datasource = db.Column(db.String(255))
    RelDataId = db.Column(db.String(255))
    RelDatabase = db.Column(db.String(255))

    EventType = db.Column(db.Integer, default=1)
    RelEventId = db.Column(db.String(255))

    insert_time = db.Column(db.DateTime)
    file_id = db.Column(db.BigInteger)
    mgrs_grids = db.Column(db.Text)

    associationTag = db.Column(INTEGER(5, unsigned=True, zerofill=True))

    data_id = db.Column(db.Integer)

    EventTypeMain = db.Column(db.String(255))
    EventTypeSub = db.Column(db.String(255))


class fdl_product_information(db.Model):
    __tablename__ = 'fdl_product_information'

    id = db.Column(db.BigInteger, primary_key=True)
    data_id = db.Column(db.Integer, nullable=False)

    satellite_id = db.Column(db.String(10))
    sensor_id = db.Column(db.String(10))
    product_name = db.Column(db.String(500))

    # product_type 对应表结构
    product_type = db.Column(db.String(20))

    target_type = db.Column(db.String(30))
    task_category = db.Column(db.String(30))

    # tracking_id -> meta_task_id
    meta_task_id = db.Column(db.String(30))

    product_date = db.Column(db.DateTime)

    center_latitude = db.Column(db.String(24))
    center_longitude = db.Column(db.String(24))

    product_id = db.Column(db.String(50))
    data_size = db.Column(db.Float)

    lower_left_longitude = db.Column(db.String(20))
    lower_left_latitude = db.Column(db.String(20))
    upper_left_longitude = db.Column(db.String(20))
    upper_left_latitude = db.Column(db.String(20))
    upper_right_longitude = db.Column(db.String(20))
    upper_right_latitude = db.Column(db.String(20))
    lower_right_longitude = db.Column(db.String(20))
    lower_right_latitude = db.Column(db.String(20))

    coordinate_system = db.Column(db.String(255))

    image_start_date = db.Column(db.DateTime)
    archive_date = db.Column(db.DateTime)

    favorites_flag = db.Column(db.Integer)
    recycle_flag = db.Column(db.Integer)

    data_path = db.Column(db.String(255))
    thumb = db.Column(db.String(255))
    thumb_id = db.Column(db.String(255))
    browse = db.Column(db.String(255))
    browse_id = db.Column(db.String(255))

    dead_time = db.Column(db.String(20))

    sensitive_flag = db.Column(db.Integer)
    dss_flag = db.Column(db.Integer)
    ids_flag = db.Column(db.Integer)

    task_id = db.Column(db.String(100))

    spatial = db.Column(db.String(2000))

    download_count = db.Column(db.Integer)
    download_size = db.Column(db.String(50))

    # text 类型
    data_detail = db.Column(db.Text)

    overdue_time = db.Column(db.DateTime)

    create_dept = db.Column(db.BigInteger)
    create_by = db.Column(db.BigInteger)
    create_time = db.Column(db.DateTime)

    update_by = db.Column(db.BigInteger)
    update_time = db.Column(db.DateTime)

    description = db.Column(db.Text)

    order_id = db.Column(db.String(30))
    job_id = db.Column(db.String(255))

    country_flag = db.Column(db.String(1000))
    province_flag = db.Column(db.String(1000))
    city_flag = db.Column(db.String(1000))

    file_name = db.Column(db.String(255))

    dms_store_flag = db.Column(db.Integer)

    # varchar(255)，不是 int
    image_id = db.Column(db.String(255))

    exist_flag = db.Column(db.Integer)
    quality_failed_flag = db.Column(db.Boolean)

    station = db.Column(db.String(255))
    target_id = db.Column(db.String(500))

    cross_site_backup = db.Column(db.Integer)

    image_mode = db.Column(db.String(255))
    product_level = db.Column(db.String(255))

    area_target = db.Column(db.String(255))
    target_name = db.Column(db.String(1024))
    targetType = db.Column(db.String(255))

    equipment_facility_info = db.Column(db.JSON)

    interpreted = db.Column(db.Integer)

    insert_time = db.Column(db.TIMESTAMP)

    file_id = db.Column(db.BigInteger)

    mgrs_grids = db.Column(db.Text)

    associationTag = db.Column(db.Integer)

    batch_job_id = db.Column(db.BigInteger)
    batch_job_time = db.Column(db.DateTime)

    pk_id = db.Column(db.String(255))

    data_quality_result = db.Column(db.String(512))
    data_quality_gfxjc_result = db.Column(db.String(32))
    data_quality_range_result = db.Column(db.String(32))
    data_quality_yzx_result = db.Column(db.String(32))

class fdl_fixed_target(db.Model):
    __tablename__ = 'fdl_fixed_target'

    id = db.Column(db.String(100), primary_key=True)
    fixed_target_code = db.Column(db.String(32))
    fixed_target_name = db.Column(db.String(255))
    fixed_target_area = db.Column(db.Float)
    fixed_version_id = db.Column(db.String(100))
    edit_date = db.Column(db.DateTime)
    is_available = db.Column(db.Boolean)
    color = db.Column(db.String(50))
    remark = db.Column(db.String(3000))
    attention = db.Column(db.Integer)
    source = db.Column(db.String(50))
    target_alt = db.Column(db.Float)
    target_type = db.Column(db.String(255))
    target_country = db.Column(db.BigInteger)
    target_topography = db.Column(db.String(255))
    geom = db.Column(db.Text)
    target_config_id = db.Column(db.Integer)
    create_time = db.Column(db.DateTime)
    alert_num = db.Column(db.Integer)
    fixed_function = db.Column(db.String(100))
    fixed_property = db.Column(db.String(100))
    fixed_target_name_ar = db.Column(db.String(255))
    target_level = db.Column(db.String(10))
    target_knowledge = db.Column(db.String(2000))
    image_id = db.Column(db.Integer)
    alias_name_list = db.Column(db.String(1000))
    insert_time = db.Column(db.DateTime)
    file_id = db.Column('file_id', db.BigInteger)
    mgrs_grids = db.Column(db.Text)
    associationTag = db.Column(INTEGER(5, unsigned=True, zerofill=True))

    fixed_type = db.Column(db.String(255))         # 对应数据库 fixed_type
    mgrs_coordinate = db.Column(db.String(3000))   # 对应数据库 mgrs_coordinate
    thumb_path = db.Column(db.String(255))         # 对应数据库 thumb_path

class fdl_target_knowledge(db.Model):
    __tablename__ = 'fdl_target_knowledge'
    id = db.Column(db.Integer, primary_key=True)
    target_model_name = db.Column(db.String(255))
    details = db.Column(db.String(3000))
    img_url = db.Column(db.String(6096))
    attachment_path = db.Column(db.String(6096))
    target_model_type = db.Column(db.String(255))
    target_model_rank = db.Column(db.String(255))
    board_no = db.Column(db.String(255))
    create_time = db.Column(db.DateTime)
    update_time = db.Column(db.DateTime)
    length = db.Column(db.String(255))
    width = db.Column(db.String(255))
    height = db.Column(db.String(255))
    alias_name_list = db.Column(db.String(1000))
    insert_time = db.Column(db.TIMESTAMP)
    root_pid = db.Column(db.Integer)
    root_en_name = db.Column(db.String(255))
    second_level_id = db.Column(db.Integer)
    second_en_name = db.Column(db.String(255))
    file_id = db.Column(db.BigInteger)
    associationTag = db.Column(INTEGER(5, unsigned=True, zerofill=True))
    batch_job_id = db.Column(db.BigInteger)
    pk_id = db.Column(db.String(255))
    brief_introduction = db.Column(db.String(2550))   # 对应数据库 brief_introduction
    batch_job_time = db.Column(db.DateTime)           # 对应数据库 batch_job_time

class FDL_SL_WORKPLAN(db.Model):
    __tablename__ = 'fdl_sl_workplan'
    MessageID = db.Column(db.String(255), primary_key=True)
    TaskID = db.Column('TaskID', db.String(255), nullable=False, unique=True)
    PlanStartTime = db.Column('PlanStartTime', db.String(100), nullable=False)
    PlanEndTime = db.Column('PlanEndTime', db.String(100), nullable=False)


class dwd_event_rel(db.Model):
    __tablename__ = 'dwd_event_rel'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    abstract = db.Column(db.String(1024), nullable=True)
    KeyWords = db.Column(db.String(255), nullable=True)
    TargetName = db.Column(db.String(255), nullable=True)
    Description = db.Column(db.String(3000), nullable=True)
    EventType = db.Column(db.Integer, nullable=False)
    StartTime = db.Column(db.Date, nullable=True)
    EndTime = db.Column(db.Date, nullable=True)
    OperateTime = db.Column(db.Date, nullable=True)
    OperateStatus = db.Column(db.Integer, nullable=True)
    DataID = db.Column(db.String(255), nullable=True)
    EventID = db.Column(db.String(255), nullable=True)
    DataType = db.Column(db.Integer, nullable=False)
    DataSource = db.Column(db.String(255), nullable=True)


class DWD_Mobile_Target_Rel(db.Model):
    __tablename__ = 'dwd_mobile_target_rel'
    id = db.Column(db.BigInteger, primary_key=True)
    TargetID = db.Column(db.String(255), nullable=False)
    TargetName = db.Column(db.String(255), nullable=False)
    TargetType = db.Column(db.Integer, nullable=False)
    DataID = db.Column(db.String(255), nullable=False)
    DataType = db.Column(db.Integer, nullable=False)
    DataDate = db.Column(db.Date, nullable=False)
    DataSource = db.Column(db.String(255), nullable=False)
    OperateTime = db.Column(db.Date, nullable=False)
    OperateStatus = db.Column(db.Integer, nullable=False)


class DWD_Area_Target_Rel(db.Model):
    __tablename__ = 'dwd_area_target_rel'
    id = db.Column(db.BigInteger, primary_key=True)
    TargetID = db.Column(db.String(255), nullable=False)
    TargetName = db.Column(db.String(255), nullable=False)
    TargetType = db.Column(db.Integer, nullable=False)
    DataID = db.Column(db.String(255), nullable=False)
    DataType = db.Column(db.Integer, nullable=False)
    DataDate = db.Column(db.Date, nullable=False)
    DataSource = db.Column(db.String(255), nullable=False)
    OperateTime = db.Column(db.Date, nullable=False)
    OperateStatus = db.Column(db.Integer, nullable=False)



class ODS_MSG_CF(db.Model):
    __tablename__ = 'ods_msg_cf'
    id = db.Column('id', db.BigInteger, primary_key=True)
    message_id = db.Column('message_id', db.String(255))
    message_type = db.Column('message_type', db.String(255))
    originator = db.Column('originator', db.String(255))
    recipient = db.Column('recipient', db.String(255))
    message_create_time = db.Column('message_create_time', db.String(255))

    orderId = db.Column('order_id', db.String(50))
    orderName = db.Column('order_name', db.String(255))
    operatorName = db.Column('operator_name', db.String(100))
    userName = db.Column('user_name', db.String(100))
    satelliteId = db.Column('satellite_id', db.String(50))
    cameraId = db.Column('camera_id', db.String(50))
    orderLevel = db.Column('order_level', db.String(50))
    orderPriority = db.Column('order_priority', db.Integer)
    acquisitionType = db.Column('acquisition_type', db.String(100))
    imageMode = db.Column('image_mode', db.Integer)
    observationNo = db.Column('observation_no', db.Integer)
    gatherStartTime = db.Column('gather_start_time', db.String(50))
    gatherEndTime = db.Column('gather_end_time', db.String(50))
    maxAverageCloud = db.Column('max_average_cloud', db.String(50))
    satPassType = db.Column('sat_pass_type', db.Integer)
    isQuickProcess = db.Column('is_quick_process', db.Integer)
    allowMerge = db.Column('allow_merge', db.Integer)
    targetCount = db.Column('target_count', db.Integer)
    maxRollAngle = db.Column('max_roll_angle', db.Float)
    maxPitchAngle = db.Column('max_pitch_angle', db.Float)
    combineAngle = db.Column('combine_angle', db.Float)
    overlapRate = db.Column('overlap_rate', db.Integer)
    targetId = db.Column('target_id', db.String(50))
    targetName = db.Column('target_name', db.String(255))
    areaLeftUpLon = db.Column('area_left_up_lon', db.Float)
    areaLeftUpLat = db.Column('area_left_up_lat', db.Float)
    areaRightDownLon = db.Column('area_right_down_lon', db.Float)
    areaRightDownLat = db.Column('area_right_down_lat', db.Float)
    centerLon = db.Column('center_lon', db.Float)
    centerLat = db.Column('center_lat', db.Float)
    length = db.Column('length', db.Float)
    forwardPitchAngle = db.Column('forward_pitch_angle', db.Float)
    centerPitchAngle = db.Column('center_pitch_angle', db.Float)
    backPitchAngle = db.Column('back_pitch_angle', db.Float)
    alongTrackLength = db.Column('along_track_length', db.Float)
    centerModeArea = db.Column('center_mode_area', db.Text)
    arrayAlgorithm = db.Column('array_algorithm', db.Integer)
    framePerSecond = db.Column('frame_per_second', db.String(50))
    arrayExpoTime = db.Column('array_expo_time', db.String(50))
    azSidelobeSup = db.Column('az_sidelobe_sup', db.String(100))
    ambguitySup = db.Column('ambguity_sup', db.String(100))
    multiLook = db.Column('multi_look', db.String(100))
    speckleSup = db.Column('speckle_sup', db.String(100))
    videoProductResolution = db.Column('video_product_resolution', db.String(100))
    productLevel = db.Column('product_level', db.String(50))
    earthModel = db.Column('earth_model', db.String(100))
    mapProjection = db.Column('map_projection', db.String(100))
    resampleTechnique = db.Column('resample_technique', db.String(100))
    productType = db.Column('product_type', db.String(100))
    sceneCount = db.Column('scene_count', db.Integer)
    pgProductFormat = db.Column('pg_product_format', db.String(100))
    taskType = db.Column('task_type', db.String(100))
    isAuto = db.Column('is_auto', db.String(10))
    productName = db.Column('product_name', db.String(255))
    sectorName = db.Column('sector_name', db.String(100))
    cloudCoverage = db.Column('cloud_coverage', db.String(50))
    overlapDegree = db.Column('overlap_degree', db.String(50))
    overlapGProductAm = db.Column('overlap_g_product_am', db.String(100))
    status = db.Column('status', db.String(1))
    reason = db.Column('reason', db.String(255))
    data_quality_result = db.Column('data_quality_result', db.Text)
    insertTime = db.Column('insert_time', db.TIMESTAMP)
    mgrsGrids = db.Column('mgrs_grids', db.Text)
    associationTag = db.Column('associationTag', db.Integer)
    dqm_update_task = db.Column('dqm_update_task', db.BigInteger)
    data_quality_range_result = db.Column('data_quality_range_result', db.String(32))


class ODS_MSG_SL_PLAN(db.Model):
    __tablename__ = 'ods_msg_sl_plan'

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    plan_id = db.Column(db.String(255), nullable=False)
    message_id = db.Column(db.String(255))
    message_type = db.Column(db.String(255))
    originator = db.Column(db.String(100))
    recipient = db.Column(db.String(100))
    message_create_time = db.Column(db.String(255))
    task_id = db.Column(db.String(255), nullable=False)
    satellite_id = db.Column(db.String(255))
    plan_start_time = db.Column(db.String(255))
    plan_end_time = db.Column(db.String(255))
    earliest_sat_task_update_time = db.Column(db.String(255))
    latest_sat_task_update_time = db.Column(db.String(255))
    is_urgent_task = db.Column(db.Integer)
    planning_mode = db.Column(db.Integer)
    urgent_task_delete_start_time = db.Column(db.String(255))
    urgent_task_delete_end_time = db.Column(db.String(255))
    plan_count = db.Column(db.Integer)
    tmtc_station_id = db.Column(db.Integer)
    data_trans_station_id = db.Column(db.Integer)
    work_mode = db.Column(db.Integer)
    target_type = db.Column(db.String(255))
    acquisition_property = db.Column(db.String(100))
    data_trans_property = db.Column(db.String(100))
    orbit_id = db.Column(db.Integer)
    camera_id = db.Column(db.String(255))
    meta_task_id = db.Column(db.String(255))
    order_id = db.Column(db.String(255))
    target_id = db.Column(db.String(255))
    target_name = db.Column(db.String(100))
    surface_reflectance = db.Column(db.Float)
    image_start_time = db.Column(db.String(255))
    image_end_time = db.Column(db.String(255))
    image_middle_time = db.Column(db.String(255))
    storage_file_id = db.Column(db.String(255))
    storage_delete_id = db.Column(db.String(255))
    parameter_id = db.Column(db.String(255))
    storage_replay_file_id = db.Column(db.String(255))
    transmission_antenna_id = db.Column(db.Integer)
    station_id = db.Column(db.Integer)
    station_coord = db.Column(db.String(100))
    data_trans_type = db.Column(db.String(255))
    trans_start_time = db.Column(db.String(255))
    trans_end_time = db.Column(db.String(255))
    frame_rate = db.Column(db.String(255))
    array_expo_time = db.Column(db.String(255))
    is_auto_set = db.Column(db.String(10))
    algorithm_switch = db.Column(db.String(255))
    filter_level = db.Column(db.String(255))
    gain_p = db.Column(db.String(255))
    gain_b1 = db.Column(db.String(255))
    gain_b2 = db.Column(db.String(255))
    gain_b3 = db.Column(db.String(255))
    gain_b4 = db.Column(db.String(255))
    tdi_p = db.Column(db.String(255))
    tdi_b1 = db.Column(db.String(255))
    tdi_b2 = db.Column(db.String(255))
    tdi_b3 = db.Column(db.String(255))
    tdi_b4 = db.Column(db.String(255))
    ck11_p = db.Column(db.String(255))
    cb11_p = db.Column(db.String(255))
    ck11_b1 = db.Column(db.String(255))
    cb11_b1 = db.Column(db.String(255))
    ck11_b2 = db.Column(db.String(255))
    cb11_b2 = db.Column(db.String(255))
    ck11_b3 = db.Column(db.String(255))
    cb11_b3 = db.Column(db.String(255))
    ck11_b4 = db.Column(db.String(255))
    cb11_b4 = db.Column(db.String(255))
    integration_time = db.Column(db.String(255))
    strip_num = db.Column(db.Integer)
    reason = db.Column(db.String(255))
    cancel = db.Column(db.Integer)
    insert_time = db.Column(db.TIMESTAMP)
    task_data_block = db.Column(db.Text)
    mgrs_grids = db.Column(db.Text)
    associationTag = db.Column(db.Integer, default=0)
    dqm_update_task = db.Column(db.BigInteger)
    data_quality_null_result = db.Column(db.String(32))

class ODS_MSG_ST_PLAN(db.Model):
    __tablename__ = 'ods_msg_st_plan'
    id = db.Column('id', db.BigInteger, primary_key=True)
    taskId = db.Column('task_id', db.String(255))
    messageId = db.Column('message_id', db.String(255))
    messageType = db.Column('message_type', db.String(255))
    originator = db.Column('originator', db.String(255))
    recipient = db.Column('recipient', db.String(255))
    messageCreateTime = db.Column('message_create_time', db.String(255))
    orderId = db.Column('order_id', db.String(255))
    stationStatus = db.Column('station_status', db.String(255))
    operatorName = db.Column('operator_name', db.String(255))
    isRanging = db.Column('is_ranging', db.String(255))
    rangingStartTime = db.Column('ranging_start_time', db.String(255))
    rangingEndTime = db.Column('ranging_end_time', db.String(255))
    captureStartTime = db.Column('capture_start_time', db.String(255))
    captureEndTime = db.Column('capture_end_time', db.String(255))
    startReceiveTime = db.Column('start_receive_time', db.String(255))
    endReceiveTime = db.Column('end_receive_time', db.String(255))
    tmStartReceiveTime = db.Column('tm_start_receive_time', db.String(255))
    tmEndReceiveTime = db.Column('tm_end_receive_time', db.String(255))
    tcStartReceiveTime = db.Column('tc_start_receive_time', db.String(255))
    tcEndReceiveTime = db.Column('tc_end_receive_time', db.String(255))
    satelliteId = db.Column('satellite_id', db.String(255))
    stationId = db.Column('station_id', db.String(255))
    channelNum = db.Column('channel_num', db.String(255))
    orbitId = db.Column('orbit_id', db.String(255))
    translateMode = db.Column('translate_mode', db.String(255))
    reason = db.Column('reason', db.String(255))
    cancel = db.Column('cancel', db.Integer)
    insertTime = db.Column('insert_time', db.TIMESTAMP)
    associationTag = db.Column(INTEGER(5, unsigned=True, zerofill=True))
    associationTag = db.Column(INTEGER(5, unsigned=True, zerofill=True), default=0)
    dqm_update_task = db.Column(db.BigInteger)
    data_quality_range_result = db.Column(db.String(32))
    data_quality_null_result = db.Column(db.String(32))

class FDL_SUR_PRODUCTION(db.Model):
    __tablename__ = 'fdl_sur_production'
    # 数据库中的列
    id = db.Column(db.BigInteger, primary_key=True)
    data_id = db.Column(db.Integer)
    satellite_id = db.Column(db.String(10))
    sensor_id = db.Column(db.String(10))
    product_level = db.Column(db.String(20))
    graph_name = db.Column(db.String(200))
    image_start_date = db.Column(db.DateTime)
    image_end_date = db.Column(db.DateTime)
    production_station = db.Column(db.String(20))
    data_format = db.Column(db.String(30))
    product_date = db.Column(db.DateTime)
    pixel_spacing = db.Column(db.String(20))
    image_mode = db.Column(db.String(24))
    center_latitude = db.Column(db.String(24))
    center_longitude = db.Column(db.String(24))
    product_id = db.Column(db.String(50))
    data_size = db.Column(db.Float)
    lower_left_longitude = db.Column(db.String(20))
    lower_left_latitude = db.Column(db.String(20))
    upper_left_longitude = db.Column(db.String(20))
    upper_left_latitude = db.Column(db.String(20))
    upper_right_longitude = db.Column(db.String(20))
    upper_right_latitude = db.Column(db.String(20))
    lower_right_longitude = db.Column(db.String(20))
    lower_right_latitude = db.Column(db.String(20))
    datum = db.Column(db.String(20))
    height_datum = db.Column(db.String(20))
    archive_date = db.Column(db.DateTime)
    favorites_flag = db.Column(db.Integer)
    recycle_flag = db.Column(db.Integer)
    data_path = db.Column(db.String(255))
    thumb = db.Column(db.String(255))
    thumb_id = db.Column(db.String(255)) # 新增字段
    browse = db.Column(db.String(255))
    browse_id = db.Column(db.String(255))
    dead_time = db.Column(db.String(20))
    sensitive_flag = db.Column(db.Integer)
    dss_flag = db.Column(db.Integer)
    ids_flag = db.Column(db.Integer)
    task_id = db.Column(db.String(100))
    spatial = db.Column(db.String(2000))
    download_count = db.Column(db.Integer)
    download_size = db.Column(db.String(50))
    data_detail = db.Column(db.JSON)
    overdue_time = db.Column(db.DateTime)
    create_dept = db.Column(db.BigInteger)
    create_by = db.Column(db.BigInteger)
    create_time = db.Column(db.DateTime)
    update_by = db.Column(db.BigInteger)
    update_time = db.Column(db.DateTime)
    order_id = db.Column(db.String(30))
    file_name = db.Column(db.String(255))
    job_id = db.Column(db.String(255))
    city_flag = db.Column(db.String(1000))
    country_flag = db.Column(db.String(1000))
    province_flag = db.Column(db.String(1000))
    dms_store_flag = db.Column(db.Integer)
    area_target = db.Column(db.String(255))
    target_name = db.Column(db.String(255))
    insert_time = db.Column(db.TIMESTAMP)
    file_id = db.Column(db.BigInteger)
    mgrs_grids = db.Column(db.Text)
    associationTag = db.Column(INTEGER(5, unsigned=True, zerofill=True))
    batch_job_id = db.Column(db.BigInteger)
    batch_job_time = db.Column(db.DateTime)
    pk_id = db.Column(db.String(255))
    data_quality_result = db.Column(db.Text) # 新增字段
    data_quality_gfxjc_result = db.Column(db.Text) # 新增字段
    data_quality_range_result = db.Column(db.Text) # 新增字段
    data_quality_null_result = db.Column(db.Text) # 新增字段
    data_quality_yzx_result = db.Column(db.Text) # 新增字段


class ODS_TEXT_INFO(db.Model):
    __tablename__ = 'ods_text_info'

    # 根据图片中的列进行更新
    id = db.Column('id', db.Integer, primary_key=True)
    title = db.Column('title', db.String(255))
    abstract = db.Column('abstract', db.Text)  # mediumtext 对应 db.Text
    keywords = db.Column('keywords', db.String(255))
    description = db.Column('description', db.Text)  # mediumtext 对应 db.Text
    area_target = db.Column('area_target', db.String(255))
    target_name = db.Column('target_name', db.String(255))
    targetType = db.Column('targetType', db.String(255))
    startTime = db.Column('startTime', db.String(50))
    endTime = db.Column('endTime', db.String(50))
    createTime = db.Column('createTime', db.DateTime)
    news_file_path = db.Column('news_file_path', db.String(1024))
    insert_time = db.Column('insert_time', db.TIMESTAMP)  # timestamp 更精确的映射
    file_id = db.Column('file_id', db.BigInteger)
    associationTag = db.Column('associationTag', INTEGER(5, unsigned=True, zerofill=True))


class FDL_WEB_CRAWLED(db.Model):
    __tablename__ = 'fdl_web_crawled'
    __table_args__ = {'extend_existing': True}
    id = db.Column('id', db.Integer, primary_key=True) # 假设为主键
    data_id = db.Column('data_id', db.BigInteger) # bigint unsigned 映射为 BigInteger
    site = db.Column('site', db.String(255))
    source = db.Column('source', db.String(255))
    news_date = db.Column('news_date', db.DateTime)
    news_file_path = db.Column('news_file_path', db.String(1024))
    url = db.Column('url', db.String(1024))
    title = db.Column('title', db.String(255))
    imageurl = db.Column('imageurl', db.Text) # text 映射为 Text
    abstract = db.Column('abstract', db.Text) # longtext 映射为 Text
    keywords = db.Column('keywords', db.String(255))
    description = db.Column('description', db.Text) # longtext 映射为 Text
    area_target = db.Column('area_target', db.String(255))
    target_name = db.Column('target_name', db.String(255))
    targetType = db.Column('targetType', db.String(255))
    insert_time = db.Column('insert_time', db.DateTime)
    file_id = db.Column('file_id', db.BigInteger)
    mgrs_grids = db.Column(db.Text)
    associationTag = db.Column(INTEGER(5, unsigned=True, zerofill=True))

class FDL_AREA_TARGET(db.Model):
    __tablename__ = 'fdl_area_target'
    id = db.Column(db.String(100), primary_key=True)
    area_code = db.Column(db.String(32))
    area_name = db.Column(db.String(255))
    area_type = db.Column(db.String(100))
    area_version_id = db.Column(db.String(100))
    edit_date = db.Column(db.DateTime)
    is_available = db.Column(db.Boolean)  # tinyint(1) 通常映射为 Boolean
    sector_area = db.Column(db.Numeric(15, 2))  # decimal(15,2) 映射为 Numeric
    remark = db.Column(db.String(3000))
    attention = db.Column(db.Integer)
    source = db.Column(db.String(50))
    color = db.Column(db.String(50))
    region = db.Column(db.String(100))
    create_time = db.Column(db.DateTime)
    geom = db.Column(db.Text)
    alert_num = db.Column(db.Integer)
    area_alias = db.Column(db.String(255))
    area_alias_list = db.Column(db.String(1024))
    insert_time = db.Column(db.TIMESTAMP)
    file_id = db.Column(db.BigInteger)
    mgrs_grids = db.Column(db.Text)
    associationTag = db.Column(INTEGER(5, unsigned=True, zerofill=True))
    dqm_update_task = db.Column(db.BigInteger)

class ODS_AIS_SHIP_INFO(db.Model):
    __tablename__ = 'ods_ais_ship_info'
    id = db.Column(db.BigInteger, primary_key=True)
    shipId = db.Column(db.Integer)

    # posTime 和 eta 都是 bigint，这通常意味着它们存储的是 Unix 时间戳
    posTime = db.Column(db.BigInteger)
    # double(10,6) 精确映射为 Numeric(10, 6)
    lon = db.Column(db.Numeric(10, 6))
    lat = db.Column(db.Numeric(10, 6))
    sog = db.Column(db.Integer)
    cog = db.Column(db.Integer)
    heading = db.Column(db.Integer)
    rot = db.Column(db.Integer)
    aisNavStatus = db.Column(db.String(10))
    mmsi = db.Column(db.String(20))
    shipnameEn = db.Column(db.String(100))
    imo = db.Column(db.String(20))
    callsign = db.Column(db.String(20))
    shiptype = db.Column(db.String(10))
    length = db.Column(db.Integer)
    breadth = db.Column(db.Integer)
    eta = db.Column(db.BigInteger)
    destPort = db.Column(db.String(100))
    draught = db.Column(db.Integer)
    insert_time = db.Column(db.DateTime)
    file_id = db.Column(db.BigInteger)
    mgrs_grids = db.Column(db.Text)
    # 使用 sqlalchemy.dialects.mysql.INTEGER 来定义 unsigned 和 zerofill
    associationTag = db.Column(INTEGER(5, unsigned=True, zerofill=True))


class ODS_MTI_INFO(db.Model):
    __tablename__ = 'ods_mti_info'
    id = db.Column('id', db.CHAR(24), primary_key=True)  # CHAR(24) 主键
    targetType = db.Column('targetType', db.String(100))
    moving_status = db.Column('moving_status', db.String(100))
    lon = db.Column('lon', db.Float)
    lat = db.Column('lat', db.Float)
    insert_time = db.Column('insert_time', db.DateTime)
    file_id = db.Column('file_id', db.BigInteger)
    associationTag = db.Column(INTEGER(5, unsigned=True, zerofill=True))

class DWD_SATELLITE_REL(db.Model):

    id = db.Column('id', db.CHAR(255), primary_key=True)
    satelliteId = db.Column('SatelliteID', db.CHAR(255))
    dataId = db.Column('DataID', db.CHAR(255))
    dataType = db.Column('DataType', db.INTEGER)
    dataDate = db.Column('DataDate', db.DATE)
    dataSource = db.Column('DataSource', db.CHAR(255))
    operateTime = db.Column('OperateTime', db.DATETIME)
    operateStatus = db.Column('OperateStatus', db.INTEGER)

class DWD_RESOURCES_REL(db.Model):
    id = db.Column('id', db.CHAR(255), primary_key=True)
    reStationId = db.Column('ReStationID', db.CHAR(255))
    dataId = db.Column('DataID', db.CHAR(255))
    dataType = db.Column('DataType', db.INTEGER)
    dataDate = db.Column('DataDate', db.DATE)
    dataSource = db.Column('DataSource', db.CHAR(255))
    operateTime = db.Column('OperateTime', db.DATETIME)
    operateStatus = db.Column('OperateStatus', db.INTEGER)


class dwd_mgrs_grids_count_ais_ship(db.Model):
    __tablename__ = 'dwd_mgrs_grids_count_ais_ship'
    id = db.Column(db.Integer, primary_key=True)
    mgrsGrids = db.Column('mgrs_grids', db.String(255))
    dataType = db.Column('data_type', db.String(100))
    dataId = db.Column('data_id', db.String(255))
    insertTime = db.Column('insert_time', db.DateTime)
    dataTime = db.Column('data_time', db.DateTime)

class dwd_mgrs_grids_count_area_target(db.Model):
    __tablename__ = 'dwd_mgrs_grids_count_area_target'
    id = db.Column(db.Integer, primary_key=True)
    mgrsGrids = db.Column('mgrs_grids', db.String(255))
    dataType = db.Column('data_type', db.String(100))
    dataId = db.Column('data_id', db.String(255))
    insertTime = db.Column('insert_time', db.DateTime)
    dataTime = db.Column('data_time', db.DateTime)

class dwd_mgrs_grids_count_eo_image(db.Model):
    __tablename__ = 'dwd_mgrs_grids_count_eo_image'
    id = db.Column(db.Integer, primary_key=True)
    mgrsGrids = db.Column('mgrs_grids', db.String(255))
    dataType = db.Column('data_type', db.String(100))
    dataId = db.Column('data_id', db.String(255))
    insertTime = db.Column('insert_time', db.DateTime)
    dataTime = db.Column('data_time', db.DateTime)

class dwd_mgrs_grids_count_fixed_target(db.Model):
    __tablename__ = 'dwd_mgrs_grids_count_fixed_target'
    id = db.Column(db.Integer, primary_key=True)
    mgrsGrids = db.Column('mgrs_grids', db.String(255))
    dataType = db.Column('data_type', db.String(100))
    dataId = db.Column('data_id', db.String(255))
    insertTime = db.Column('insert_time', db.DateTime)
    dataTime = db.Column('data_time', db.DateTime)

class dwd_mgrs_grids_count_meta_event(db.Model):
    __tablename__ = 'dwd_mgrs_grids_count_meta_event'
    id = db.Column(db.Integer, primary_key=True)
    mgrsGrids = db.Column('mgrs_grids', db.String(255))
    dataType = db.Column('data_type', db.String(100))
    dataId = db.Column('data_id', db.String(255))
    insertTime = db.Column('insert_time', db.DateTime)
    dataTime = db.Column('data_time', db.DateTime)

class dwd_mgrs_grids_count_msg_cf(db.Model):
    __tablename__ = 'dwd_mgrs_grids_count_msg_cf'
    id = db.Column(db.Integer, primary_key=True)
    mgrsGrids = db.Column('mgrs_grids', db.String(255))
    dataType = db.Column('data_type', db.String(100))
    dataId = db.Column('data_id', db.String(255))
    insertTime = db.Column('insert_time', db.DateTime)
    dataTime = db.Column('data_time', db.DateTime)

class dwd_mgrs_grids_count_msg_sl_plan(db.Model):
    __tablename__ = 'dwd_mgrs_grids_count_msg_sl_plan'
    id = db.Column(db.Integer, primary_key=True)
    mgrsGrids = db.Column('mgrs_grids', db.String(255))
    dataType = db.Column('data_type', db.String(100))
    dataId = db.Column('data_id', db.String(255))
    insertTime = db.Column('insert_time', db.DateTime)
    dataTime = db.Column('data_time', db.DateTime)

class dwd_mgrs_grids_count_product_information(db.Model):
    __tablename__ = 'dwd_mgrs_grids_count_product_information'
    id = db.Column(db.Integer, primary_key=True)
    mgrsGrids = db.Column('mgrs_grids', db.String(255))
    dataType = db.Column('data_type', db.String(100))
    dataId = db.Column('data_id', db.String(255))
    insertTime = db.Column('insert_time', db.DateTime)
    dataTime = db.Column('data_time', db.DateTime)

class dwd_mgrs_grids_count_rs_target_sample_image(db.Model):
    __tablename__ = 'dwd_mgrs_grids_count_rs_target_sample_image'
    id = db.Column(db.Integer, primary_key=True)
    mgrsGrids = db.Column('mgrs_grids', db.String(255))
    dataType = db.Column('data_type', db.String(100))
    dataId = db.Column('data_id', db.String(255))
    insertTime = db.Column('insert_time', db.DateTime)
    dataTime = db.Column('data_time', db.DateTime)

class dwd_mgrs_grids_count_sur_production(db.Model):
    __tablename__ = 'dwd_mgrs_grids_count_sur_production'
    id = db.Column(db.Integer, primary_key=True)
    mgrsGrids = db.Column('mgrs_grids', db.String(255))
    dataType = db.Column('data_type', db.String(100))
    dataId = db.Column('data_id', db.String(255))
    insertTime = db.Column('insert_time', db.DateTime)
    dataTime = db.Column('data_time', db.DateTime)

class dwd_mgrs_grids_count_web_crawled(db.Model):
    __tablename__ = 'dwd_mgrs_grids_count_web_crawled'
    id = db.Column(db.Integer, primary_key=True)
    mgrsGrids = db.Column('mgrs_grids', db.String(255))
    dataType = db.Column('data_type', db.String(100))
    dataId = db.Column('data_id', db.String(255))
    insertTime = db.Column('insert_time', db.DateTime)
    dataTime = db.Column('data_time', db.DateTime)

class DwdDatatype(db.Model):

    __tablename__ = 'dwd_datatype'
    __table_args__ = {'extend_existing': True}
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255))
    tableName = db.Column('table_name', db.String(255))

class DwdMgrsCount(db.Model):
    __tablename__ = 'dwd_mgrs_count'

    id = db.Column(db.BigInteger, primary_key=True)
    mgrsGrids = db.Column('mgrs_grids', db.String(20))
    dataType = db.Column('data_type', db.Integer)
    dataId = db.Column('data_id', db.String(50))
    lat = db.Column(db.Integer)
    lon = db.Column(db.Integer)
    count = db.Column(db.Integer)
    insertTime = db.Column('insert_time', db.DateTime)
    dataTime = db.Column('data_time', db.DateTime)

class dwd_mgrs_grids_count_geopdf_parse(db.Model):
    __tablename__ = 'dwd_mgrs_grids_count_geopdf_parse'

    id = db.Column(db.BigInteger, primary_key=True)
    mgrsGrids = db.Column('mgrs_grids', db.String(20))
    dataType = db.Column('data_type', db.Integer)
    dataId = db.Column('data_id', db.String(50))
    lat = db.Column(db.Integer)
    lon = db.Column(db.Integer)
    count = db.Column(db.Integer)
    insertTime = db.Column('insert_time', db.DateTime)
    dataTime = db.Column('data_time', db.DateTime)

class ods_geopdf_parse(db.Model):
    __tablename__ = 'ods_geopdf_parse'

    id = db.Column(db.BigInteger, primary_key=True)
    dataId = db.Column('data_id', db.BigInteger)
    fileName = db.Column('file_name', db.String(255))
    creator = db.Column(db.String(255))
    createTime = db.Column('create_time', db.String(255))
    # 修正：移除 Double 的 precision/scale 参数，直接用 Float 或 Numeric
    leftTopLon = db.Column('left_top_lon', db.Float)
    leftTopLat = db.Column('left_top_lat', db.Float)
    rightTopLon = db.Column('right_top_lon', db.Float)
    rightTopLat = db.Column('right_top_lat', db.Float)
    rightDownLon = db.Column('right_down_lon', db.Float)
    rightDownLat = db.Column('right_down_lat', db.Float)
    leftDownLon = db.Column('left_down_lon', db.Float)
    leftDownLat = db.Column('left_down_lat', db.Float)
    centerLon = db.Column('center_lon', db.Float)
    centerLat = db.Column('center_lat', db.Float)
    dataFormat = db.Column('data_format', db.String(255))
    filePath = db.Column('file_path', db.String(255))
    mgrsGrids = db.Column('mgrs_grids', db.Text)
    areaTarget = db.Column('area_target', db.String(255))
    targetName = db.Column('target_name', db.String(255))
    insertTime = db.Column('insert_time', db.DateTime)