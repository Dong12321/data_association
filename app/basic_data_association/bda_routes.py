from flask import request, current_app, render_template
from sqlalchemy.exc import IntegrityError, DataError
from marshmallow.exceptions import ValidationError as MarshmallowValidationError
from dateutil import parser 
from datetime import timezone 
from app.extensions import db
from app.utils.response import ApiResponse
from app.utils.pagination import paginate_total
from . import bda_bp

from .bda_models import (
    BasicDataType, SpaceTimeCorrelation, TaskCorrelation, MBCorrelation,
    EventCorrelation, SatelliteCorrelation, ReceiveResourceCorrelation
)
from .bda_schemas import (
    data_type_schema, data_types_schema,
    space_time_correlation_schema, space_time_correlations_schema,
    task_correlation_schema, task_correlations_schema,
    mb_correlation_schema, mb_correlations_schema,
    event_correlation_schema, event_correlations_schema,
    satellite_correlation_schema, satellite_correlations_schema,
    receive_resource_correlation_schema, receive_resource_correlations_schema
)

# API 路由 

# 数据类型 (BasicDataType) API
@bda_bp.route('/data-types', methods=['GET'])
def get_data_types_api():
    current_app.logger.info("API请求：获取所有数据类型")
    try:
        all_data_types = BasicDataType.query.all()
        return ApiResponse.success(data_types_schema.dump(all_data_types), "数据类型列表获取成功")
    except Exception as e:
        current_app.logger.error(f"获取数据类型列表时发生错误: {str(e)}")
        return ApiResponse.error(message="获取数据类型列表失败", code=500)

# 通用 CRUD 处理逻辑函数 
def _create_correlation_generic(model_class, schema_instance_single):
    model_name = model_class.__name__
    json_data = request.get_json()
    if not json_data:
        return ApiResponse.error(f"创建 {model_name} 时未提供任何数据。", code=400)
    current_app.logger.info(f"API请求：创建 {model_name}，原始数据: {json_data}")
    try:
        loadable_data = {k: v for k, v in json_data.items() if k != 'data_types'}
        data = schema_instance_single.load(loadable_data)
    except MarshmallowValidationError as e:
        current_app.logger.warning(f"创建 {model_name} 时数据验证失败: {e.messages}")
        error_message = f"输入数据验证失败: {e.messages}"
        return ApiResponse.error(message=error_message, code=400)
    if model_class.query.filter_by(correlation_name=data['correlation_name']).first():
        current_app.logger.warning(f"尝试创建已存在的 {model_name} 名称: {data['correlation_name']}")
        return ApiResponse.error(f"{model_name} 的关联名称 '{data['correlation_name']}' 已存在。", code=400)
    data_type_ids = data.pop('data_type_ids', []) 
    instance = model_class(**data)
    if data_type_ids:
        valid_types = BasicDataType.query.filter(BasicDataType.id.in_(data_type_ids)).all()
        if len(valid_types) != len(set(data_type_ids)):
             invalid_ids_provided = set(data_type_ids)
             valid_ids_found = {t.id for t in valid_types}
             missing_or_invalid = list(invalid_ids_provided - valid_ids_found)
             current_app.logger.warning(f"创建 {model_name} 时，部分数据类型ID无效或不存在: {missing_or_invalid}")
             return ApiResponse.error(f"一个或多个提供的数据类型ID无效: {missing_or_invalid}", code=400)
        instance.data_types = valid_types
    try:
        db.session.add(instance)
        db.session.commit()
        current_app.logger.info(f"{model_name} '{instance.correlation_name}' 创建成功, ID: {instance.id}")
        return ApiResponse.success(schema_instance_single.dump(instance), message=f'{model_name} 创建成功。', code=200)
    except IntegrityError as e:
        db.session.rollback()
        current_app.logger.error(f"创建 {model_name} 时发生数据库完整性错误: {str(e.orig)}")
        return ApiResponse.error(f"数据库操作失败，可能违反了唯一性约束: {str(e.orig)}", code=400)
    except DataError as e:
        db.session.rollback()
        current_app.logger.error(f"创建 {model_name} 时发生数据库数据错误: {str(e.orig)}")
        return ApiResponse.error(f"数据库数据错误，请检查字段类型和长度: {str(e.orig)}", code=400)
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"创建 {model_name} 时发生未知错误: {str(e)}", exc_info=True)
        return ApiResponse.error(f"创建 {model_name} 失败，服务器内部错误。", code=500)

def _get_correlation_list_generic(model_class, schema_instance_many):
    model_name = model_class.__name__
    current_app.logger.info(f"API请求：获取 {model_name} 列表")
    query = model_class.query.order_by(model_class.create_time.desc())
    search_term = request.args.get('search', type=str)
    if search_term:
        current_app.logger.info(f"对 {model_name} 列表进行搜索，关键词: '{search_term}'")
        query = query.filter(model_class.correlation_name.ilike(f'%{search_term}%'))
    try:
        page = request.args.get('page', 1, type=int)
        if page < 1: page = 1
        pageSize_config = current_app.config.get('ITEMS_PER_PAGE', 10) 
        pageSize = request.args.get('pageSize', pageSize_config, type=int)
        if pageSize < 1: pageSize = pageSize_config
        
        current_app.logger.info(f"对 {model_name} 进行分页，page={page}, pageSize={pageSize}")
        pagination_object = query.paginate(page=page, pageSize=pageSize, error_out=False)
        response_tuple_from_paginate = paginate_total(pagination_object, schema_instance_many)
        
        actual_response_object = response_tuple_from_paginate[0] 
        status_code = response_tuple_from_paginate[1]

        try:
            if status_code == 200: 
                response_data = actual_response_object.get_json() 
                if response_data and response_data.get('code') == 200 and 'data' in response_data:
                    total_items = response_data.get('data', {}).get('total', '未知')
                    current_app.logger.info(f"成功获取 {model_name} 列表，总数: {total_items}")
                else:
                    current_app.logger.warning(f"从paginate获取的响应数据格式不符合预期或未成功(基于code/data检查): {response_data}")
            else:
                current_app.logger.warning(f"Paginate函数返回非200状态码: {status_code}")
        except Exception as log_e:
            current_app.logger.warning(f"记录 {model_name} 列表总数时出错: {str(log_e)}", exc_info=True)
            
        return response_tuple_from_paginate
    except Exception as e:
        current_app.logger.error(f"获取 {model_name} 列表时出错: {str(e)}", exc_info=True)
        return ApiResponse.error(message=f"获取 {model_name} 列表时发生错误。", code=500)

def _get_correlation_item_generic(model_class, schema_instance_single, item_id):
    model_name = model_class.__name__
    current_app.logger.info(f"API请求：获取 {model_name}，ID: {item_id}")
    instance = model_class.query.get(item_id)
    if not instance:
        current_app.logger.warning(f"请求的 {model_name} (ID: {item_id}) 未找到。")
        return ApiResponse.error(f'{model_name} 未找到。', code=404)
    return ApiResponse.success(schema_instance_single.dump(instance), f"{model_name} 获取成功。")

def _update_correlation_generic(model_class, schema_instance_single, item_id):
    model_name = model_class.__name__
    instance = model_class.query.get(item_id)
    if not instance:
        current_app.logger.warning(f"尝试更新 {model_name} 时，ID {item_id} 未找到。")
        return ApiResponse.error(f'{model_name} 未找到。', code=404)
    json_data = request.get_json()
    if not json_data:
        return ApiResponse.error(f"更新 {model_name} 时未提供任何数据。", code=400)
    current_app.logger.info(f"API请求：更新 {model_name} (ID: {item_id})，原始数据: {json_data}")
    try:
        loadable_data = {k: v for k, v in json_data.items() if k != 'data_types'}
        data = schema_instance_single.load(loadable_data, partial=True)
    except MarshmallowValidationError as e:
        current_app.logger.warning(f"更新 {model_name} (ID: {item_id}) 时数据验证失败: {e.messages}")
        error_message = f"输入数据验证失败: {e.messages}"
        return ApiResponse.error(message=error_message, code=400)
    new_name = data.get('correlation_name')
    if new_name and new_name != instance.correlation_name:
        if model_class.query.filter(model_class.id != item_id, model_class.correlation_name == new_name).first():
            current_app.logger.warning(f"更新 {model_name} (ID: {item_id}) 时，新名称 '{new_name}' 已被其他记录占用。")
            return ApiResponse.error(f"{model_name} 的关联名称 '{new_name}' 已被其他记录使用。", code=400)
    data_type_ids = data.pop('data_type_ids', None)
    for key, value in data.items():
        setattr(instance, key, value)
    if data_type_ids is not None:
        instance.data_types.clear()
        if data_type_ids:
            valid_types = BasicDataType.query.filter(BasicDataType.id.in_(data_type_ids)).all()
            if len(valid_types) != len(set(data_type_ids)):
                invalid_ids_provided = set(data_type_ids)
                valid_ids_found = {t.id for t in valid_types}
                missing_or_invalid = list(invalid_ids_provided - valid_ids_found)
                current_app.logger.warning(f"更新 {model_name} (ID: {item_id}) 时，部分数据类型ID无效: {missing_or_invalid}")
                return ApiResponse.error(f"一个或多个提供的数据类型ID无效: {missing_or_invalid}", code=400)
            instance.data_types = valid_types
    try:
        db.session.commit()
        current_app.logger.info(f"{model_name} (ID: {item_id}) 更新成功。")
        return ApiResponse.success(schema_instance_single.dump(instance), message=f'{model_name} 更新成功。')
    except IntegrityError as e:
        db.session.rollback()
        current_app.logger.error(f"更新 {model_name} (ID: {item_id}) 时发生数据库完整性错误: {str(e.orig)}")
        return ApiResponse.error(f"数据库操作失败: {str(e.orig)}", code=400)
    except DataError as e:
        db.session.rollback()
        current_app.logger.error(f"更新 {model_name} (ID: {item_id}) 时发生数据库数据错误: {str(e.orig)}")
        return ApiResponse.error(f"数据库数据错误: {str(e.orig)}", code=400)
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"更新 {model_name} (ID: {item_id}) 时发生未知错误: {str(e)}", exc_info=True)
        return ApiResponse.error(f"更新 {model_name} 失败，服务器内部错误。", code=500)

def _delete_correlation_generic(model_class, item_id):
    model_name = model_class.__name__
    instance = model_class.query.get(item_id)
    if not instance:
        current_app.logger.warning(f"尝试删除 {model_name} 时，ID {item_id} 未找到。")
        return ApiResponse.error(f'{model_name} 未找到。', code=404)
    current_app.logger.info(f"API请求：删除 {model_name} (ID: {item_id})")
    try:
        db.session.delete(instance)
        db.session.commit()
        current_app.logger.info(f"{model_name} (ID: {item_id}) 已成功删除。")
        return ApiResponse.success(message=f'{model_name} 删除成功。')
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"删除 {model_name} (ID: {item_id}) 时发生错误: {str(e)}", exc_info=True)
        return ApiResponse.error(f"删除 {model_name} 失败，服务器内部错误。", code=500)

# --- 辅助函数：处理时间范围查询 ---
def _apply_time_range_filter(query, model_class, query_time_after_str, query_time_before_str):
    query_time_after_str, query_time_before_str =  query_time_before_str, query_time_after_str
    query_time_after_dt, query_time_before_dt = None, None
    if query_time_after_str:
        try: 
            dt = parser.parse(query_time_after_str)
            query_time_after_dt = dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
        except (ValueError, TypeError): 
            current_app.logger.warning(f"无效的查询开始时间格式: {query_time_after_str}")
            raise ValueError(f"无效的查询开始时间格式: {query_time_after_str}")
    if query_time_before_str:
        try: 
            dt = parser.parse(query_time_before_str)
            query_time_before_dt = dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
        except (ValueError, TypeError): 
            current_app.logger.warning(f"无效的查询结束时间格式: {query_time_before_str}")
            raise ValueError(f"无效的查询结束时间格式: {query_time_before_str}")

    if query_time_after_dt and query_time_before_dt:
        if query_time_before_dt < query_time_after_dt: 
            raise ValueError("查询结束时间不能早于查询开始时间。")
        query = query.filter(model_class.time_value.between(query_time_after_dt, query_time_before_dt))
        current_app.logger.info(f"过滤条件: time_value 在 [{query_time_after_dt}, {query_time_before_dt}] 之间")
    elif query_time_after_dt:
        query = query.filter(model_class.time_value >= query_time_after_dt)
        current_app.logger.info(f"过滤条件: time_value >= {query_time_after_dt}")
    elif query_time_before_dt:
        query = query.filter(model_class.time_value <= query_time_before_dt)
        current_app.logger.info(f"过滤条件: time_value <= {query_time_before_dt}")
    return query

# --- 辅助函数：处理地理范围查询 ---
def _apply_geo_range_filter(query, model_class, min_lon_str, max_lon_str, min_lat_str, max_lat_str):
    min_lon, max_lon, min_lat, max_lat = None, None, None, None
    try:
        if min_lon_str is not None: min_lon = float(min_lon_str)
        if max_lon_str is not None: max_lon = float(max_lon_str)
        if min_lat_str is not None: min_lat = float(min_lat_str)
        if max_lat_str is not None: max_lat = float(max_lat_str)
    except ValueError:
        current_app.logger.warning("一个或多个地理范围参数无法转换为浮点数。")
        raise ValueError("一个或多个地理范围参数无法转换为浮点数。")

    if all(v is not None for v in [min_lon, max_lon, min_lat, max_lat]):
        if not (min_lon <= max_lon and min_lat <= max_lat):
            current_app.logger.warning("提供的地理范围参数逻辑无效。")
            raise ValueError("提供的地理范围参数逻辑无效 (例如最小经度大于最大经度)。")
        query = query.filter(
            model_class.longitude.between(min_lon, max_lon),
            model_class.latitude.between(min_lat, max_lat)
        )
        current_app.logger.info(f"应用地理范围过滤: 经度 [{min_lon}, {max_lon}], 纬度 [{min_lat}, {max_lat}]")
    elif any(v is not None for v in [min_lon, max_lon, min_lat, max_lat]):
        current_app.logger.warning("地理范围参数不完整。")
        raise ValueError("地理范围参数不完整，需要提供所有四个边界值。")
    return query


# 时空关联 (SpaceTimeCorrelation) API
@bda_bp.route('/space-time-correlations/add', methods=['POST'])
def create_stc_api():
    return _create_correlation_generic(SpaceTimeCorrelation, space_time_correlation_schema)

@bda_bp.route('/space-time-correlations', methods=['GET'])
def get_stc_list_api():
    model_class = SpaceTimeCorrelation
    schema_instance_many = space_time_correlations_schema
    model_name = model_class.__name__
    current_app.logger.info(f"API请求：获取 {model_name} 列表")
    try:
        # 基础查询
        query = model_class.query
        correlation_name_like = request.args.get('correlation_name_like', type=str) # 按关联名称模糊搜索
        # search_time = request.args.get('time_like', type=str) # 按时间值模糊搜索
        # search_region = request.args.get('region_like', type=str) # 按区域值模糊搜索
        # filter_status = request.args.get('status', type=str) # 按状态精确匹配
        if correlation_name_like:
            query = query.filter(model_class.correlation_name.ilike(f'%{correlation_name_like}%'))
            current_app.logger.info(f"过滤条件: correlation_name LIKE '%{correlation_name_like}%'")
        # if search_time:
        #     query = query.filter(model_class.time_value.ilike(f'%{search_time}%'))
        #     current_app.logger.info(f"过滤条件: time_value LIKE '%{search_time}%'")
        # if search_region:
        #     query = query.filter(model_class.region_value.ilike(f'%{search_region}%'))
        #     current_app.logger.info(f"过滤条件: region_value LIKE '%{search_region}%'")
        # if filter_status and filter_status in ['已完成', '进行中', '未开始']: # 确保是有效状态
        #     query = query.filter(model_class.status == filter_status)
        #     current_app.logger.info(f"过滤条件: status == '{filter_status}'")
        # 排序 
        query = query.order_by(model_class.create_time.desc())
        # 分页参数
        try:
            page = request.args.get('page', 1, type=int)
            if page < 1: page = 1
        except (TypeError, ValueError):
            page = 1

        try:
            pageSize_config = current_app.config.get('ITEMS_PER_PAGE', 10) 
            pageSize = request.args.get('pageSize', pageSize_config, type=int)
            if pageSize < 1: pageSize = pageSize_config
        except (TypeError, ValueError):
            pageSize = current_app.config.get('ITEMS_PER_PAGE', 10)       
        current_app.logger.info(f"对 {model_name} 进行分页，page={page}, pageSize={pageSize}")       
        # 执行分页
        pagination_object = query.paginate(page=page, per_page=pageSize, error_out=False)      
        # 调用paginate_total工具函数处理序列化和响应封装
        response_tuple_from_paginate = paginate_total(pagination_object, schema_instance_many)           
        return response_tuple_from_paginate

    except Exception as e:
        current_app.logger.error(f"获取 {model_name} 列表时发生严重错误: {str(e)}", exc_info=True)
        return ApiResponse.error(message=f"获取 {model_name} 列表时发生错误。", code=500)

@bda_bp.route('/space-time-correlations/<int:item_id>', methods=['GET'])
def get_stc_item_api(item_id):
    return _get_correlation_item_generic(SpaceTimeCorrelation, space_time_correlation_schema, item_id)

@bda_bp.route('/space-time-correlations/update/<int:item_id>', methods=['PUT'])
def update_stc_api(item_id):
    return _update_correlation_generic(SpaceTimeCorrelation, space_time_correlation_schema, item_id)

@bda_bp.route('/space-time-correlations/delete/<int:item_id>', methods=['DELETE'])
def delete_stc_api(item_id):
    return _delete_correlation_generic(SpaceTimeCorrelation, item_id)


# 任务关联 (TaskCorrelation) API 
@bda_bp.route('/task-correlations/add', methods=['POST'])
def create_task_corr_api():
    return _create_correlation_generic(TaskCorrelation, task_correlation_schema)

@bda_bp.route('/task-correlations', methods=['GET'])
def get_task_corr_list_api():
    model_class = TaskCorrelation
    schema_instance_many = task_correlations_schema
    model_name = model_class.__name__
    current_app.logger.info(f"API请求：获取 {model_name} 列表")
    try:
        query = model_class.query
        correlation_name_like = request.args.get('correlation_name_like', type=str)
        # status_filter = request.args.get('status', type=str)
        query_time_after_str = request.args.get('query_time_after', type=str)
        query_time_before_str = request.args.get('query_time_before', type=str)
        task_id_val_filter = request.args.get('task_id_val', type=str)
        task_type_filter = request.args.get('task_type', type=str)
        satellite_code_filter = request.args.get('satellite_code', type=str)
        # region_value_like = request.args.get('region_value_like', type=str) # 任务关联有 region_value
        
        min_lon_str = request.args.get('min_lon', type=str)
        max_lon_str = request.args.get('max_lon', type=str)
        min_lat_str = request.args.get('min_lat', type=str)
        max_lat_str = request.args.get('max_lat', type=str)

        if correlation_name_like:
            query = query.filter(model_class.correlation_name.ilike(f'%{correlation_name_like}%'))
        # if status_filter and status_filter in ['已完成', '进行中', '未开始']:
        #     query = query.filter(model_class.status == status_filter)
        if task_id_val_filter:
            query = query.filter(model_class.task_id_val == task_id_val_filter)
        if task_type_filter:
            query = query.filter(model_class.task_type == task_type_filter)
        if satellite_code_filter:
            query = query.filter(model_class.satellite_code == satellite_code_filter)
        # if region_value_like and hasattr(model_class, 'region_value'):
        #     query = query.filter(model_class.region_value.ilike(f'%{region_value_like}%'))
        
        # 应用时间范围过滤
        if hasattr(model_class, 'time_value'):
            try:
                query = _apply_time_range_filter(query, model_class, query_time_after_str, query_time_before_str)
            except ValueError as ve:
                return ApiResponse.error(str(ve), code=400)
        
        # 应用地理范围过滤
        if hasattr(model_class, 'longitude') and hasattr(model_class, 'latitude'):
            try:
                query = _apply_geo_range_filter(query, model_class, min_lon_str, max_lon_str, min_lat_str, max_lat_str)
            except ValueError as ve:
                return ApiResponse.error(str(ve), code=400) 

        query = query.order_by(model_class.create_time.desc())
        
        # 分页和返回 
        page = request.args.get('page', 1, type=int)
        if page < 1: page = 1
        pageSize_config = current_app.config.get('ITEMS_PER_PAGE', 10)
        pageSize = request.args.get('pageSize', pageSize_config, type=int)
        if pageSize < 1: pageSize = pageSize_config
        current_app.logger.info(f"对 {model_name} 进行分页，page={page}, pageSize={pageSize}")
        
        pagination_object = query.paginate(page=page, per_page=pageSize, error_out=False)
        response_tuple = paginate_total(pagination_object, schema_instance_many)
        return response_tuple

    except Exception as e:
        current_app.logger.error(f"获取 {model_name} 列表时发生严重错误: {str(e)}", exc_info=True)
        return ApiResponse.error(message=f"获取 {model_name} 列表时发生错误。", code=500)

@bda_bp.route('/task-correlations/<int:item_id>', methods=['GET'])
def get_task_corr_item_api(item_id):
    return _get_correlation_item_generic(TaskCorrelation, task_correlation_schema, item_id)

@bda_bp.route('/task-correlations/update/<int:item_id>', methods=['PUT'])
def update_task_corr_api(item_id):
    return _update_correlation_generic(TaskCorrelation, task_correlation_schema, item_id)

@bda_bp.route('/task-correlations/delete/<int:item_id>', methods=['DELETE'])
def delete_task_corr_api(item_id):
    return _delete_correlation_generic(TaskCorrelation, item_id)


# MB关联 (MBCorrelation) API 
@bda_bp.route('/mb-correlations/add', methods=['POST'])
def create_mb_corr_api():
    return _create_correlation_generic(MBCorrelation, mb_correlation_schema)

@bda_bp.route('/mb-correlations', methods=['GET'])
def get_mb_corr_list_api():
    model_class = MBCorrelation
    schema_instance_many = mb_correlations_schema
    model_name = model_class.__name__
    current_app.logger.info(f"API请求：获取 {model_name} 列表")
    try:
        query = model_class.query
        # 通用查询参数
        correlation_name_like = request.args.get('correlation_name_like', type=str)
        # status_filter = request.args.get('status', type=str)
        query_time_after_str = request.args.get('query_time_after', type=str)
        query_time_before_str = request.args.get('query_time_before', type=str)

        # 特定查询参数 for MBCorrelation
        mb_name_like = request.args.get('mb_name_like', type=str)
        mb_category_is = request.args.get('mb_category_is', type=str)
        min_lon_str = request.args.get('min_lon', type=str)
        max_lon_str = request.args.get('max_lon', type=str)
        min_lat_str = request.args.get('min_lat', type=str)
        max_lat_str = request.args.get('max_lat', type=str)

        if correlation_name_like:
            query = query.filter(model_class.correlation_name.ilike(f'%{correlation_name_like}%'))
        # if status_filter and status_filter in ['已完成', '进行中', '未开始']:
        #     query = query.filter(model_class.status == status_filter)
        if mb_name_like:
            query = query.filter(model_class.mb_name.ilike(f'%{mb_name_like}%'))
        if mb_category_is:
            query = query.filter(model_class.mb_category == mb_category_is)
        
        if hasattr(model_class, 'time_value'):
            try:
                query = _apply_time_range_filter(query, model_class, query_time_after_str, query_time_before_str)
            except ValueError as ve:
                return ApiResponse.error(str(ve), code=400)
        
        if hasattr(model_class, 'longitude') and hasattr(model_class, 'latitude'):
            try:
                query = _apply_geo_range_filter(query, model_class, min_lon_str, max_lon_str, min_lat_str, max_lat_str)
            except ValueError as ve:
                return ApiResponse.error(str(ve), code=400)

        query = query.order_by(model_class.create_time.desc())

        page = request.args.get('page', 1, type=int) 
        pageSize_config = current_app.config.get('ITEMS_PER_PAGE', 10)
        pageSize = request.args.get('pageSize', pageSize_config, type=int)
        if page < 1: page = 1
        if pageSize < 1: pageSize = pageSize_config
        current_app.logger.info(f"对 {model_name} 进行分页，page={page}, pageSize={pageSize}")
        pagination_object = query.paginate(page=page, per_page=pageSize, error_out=False)
        response_tuple = paginate_total(pagination_object, schema_instance_many)
        return response_tuple

    except Exception as e:
        current_app.logger.error(f"获取 {model_name} 列表时出错: {str(e)}", exc_info=True)
        return ApiResponse.error(message=f"获取 {model_name} 列表时发生错误。", code=500)

@bda_bp.route('/mb-correlations/<int:item_id>', methods=['GET'])
def get_mb_corr_item_api(item_id):
    return _get_correlation_item_generic(MBCorrelation, mb_correlation_schema, item_id)

@bda_bp.route('/mb-correlations/update/<int:item_id>', methods=['PUT'])
def update_mb_corr_api(item_id):
    return _update_correlation_generic(MBCorrelation, mb_correlation_schema, item_id)

@bda_bp.route('/mb-correlations/delete/<int:item_id>', methods=['DELETE'])
def delete_mb_corr_api(item_id):
    return _delete_correlation_generic(MBCorrelation, item_id)


# 事件关联 (EventCorrelation) API 
@bda_bp.route('/event-correlations/add', methods=['POST'])
def create_event_corr_api():
    return _create_correlation_generic(EventCorrelation, event_correlation_schema)

@bda_bp.route('/event-correlations', methods=['GET'])
def get_event_corr_list_api():
    model_class = EventCorrelation
    schema_instance_many = event_correlations_schema
    model_name = model_class.__name__
    current_app.logger.info(f"API请求：获取 {model_name} 列表")
    try:
        query = model_class.query
        # 通用查询参数
        correlation_name_like = request.args.get('correlation_name_like', type=str)
        status_filter = request.args.get('status', type=str)
        query_time_after_str = request.args.get('query_time_after', type=str)
        query_time_before_str = request.args.get('query_time_before', type=str)

        # 特定查询参数 for EventCorrelation
        event_keywords_like = request.args.get('event_keywords_like', type=str)
        mb_name_is = request.args.get('mb_name_is', type=str)
        # region_value_like = request.args.get('region_value_like', type=str) 
        min_lon_str = request.args.get('min_lon', type=str)
        max_lon_str = request.args.get('max_lon', type=str)
        min_lat_str = request.args.get('min_lat', type=str)
        max_lat_str = request.args.get('max_lat', type=str)
        
        if correlation_name_like:
            query = query.filter(model_class.correlation_name.ilike(f'%{correlation_name_like}%'))
        if status_filter and status_filter in ['已完成', '进行中', '未开始']:
            query = query.filter(model_class.status == status_filter)
        if event_keywords_like and hasattr(model_class, 'event_keywords'):
            query = query.filter(model_class.event_keywords.ilike(f'%{event_keywords_like}%'))
        if mb_name_is and hasattr(model_class, 'mb_name'):
            query = query.filter(model_class.mb_name == mb_name_is)
        # if region_value_like and hasattr(model_class, 'region_value'):
        #     query = query.filter(model_class.region_value.ilike(f'%{region_value_like}%'))

        if hasattr(model_class, 'time_value'):
            try:
                query = _apply_time_range_filter(query, model_class, query_time_after_str, query_time_before_str)
            except ValueError as ve:
                return ApiResponse.error(str(ve), code=400)
        
        if hasattr(model_class, 'longitude') and hasattr(model_class, 'latitude'):
            try:
                query = _apply_geo_range_filter(query, model_class, min_lon_str, max_lon_str, min_lat_str, max_lat_str)
            except ValueError as ve:
                return ApiResponse.error(str(ve), code=400)

        query = query.order_by(model_class.create_time.desc())
        page = request.args.get('page', 1, type=int) 
        pageSize_config = current_app.config.get('ITEMS_PER_PAGE', 10)
        pageSize = request.args.get('pageSize', pageSize_config, type=int)
        if page < 1: page = 1
        if pageSize < 1: pageSize = pageSize_config
        current_app.logger.info(f"对 {model_name} 进行分页，page={page}, pageSize={pageSize}")
        pagination_object = query.paginate(page=page, per_page=pageSize, error_out=False)
        response_tuple = paginate_total(pagination_object, schema_instance_many)
        return response_tuple
        
    except Exception as e:
        current_app.logger.error(f"获取 {model_name} 列表时出错: {str(e)}", exc_info=True)
        return ApiResponse.error(message=f"获取 {model_name} 列表时发生错误。", code=500)

@bda_bp.route('/event-correlations/<int:item_id>', methods=['GET'])
def get_event_corr_item_api(item_id):
    return _get_correlation_item_generic(EventCorrelation, event_correlation_schema, item_id)

@bda_bp.route('/event-correlations/update/<int:item_id>', methods=['PUT'])
def update_event_corr_api(item_id):
    return _update_correlation_generic(EventCorrelation, event_correlation_schema, item_id)

@bda_bp.route('/event-correlations/delete/<int:item_id>', methods=['DELETE'])
def delete_event_corr_api(item_id):
    return _delete_correlation_generic(EventCorrelation, item_id)


# 卫星关联 (SatelliteCorrelation) API
@bda_bp.route('/satellite-correlations/add', methods=['POST'])
def create_satellite_corr_api():
    return _create_correlation_generic(SatelliteCorrelation, satellite_correlation_schema)

@bda_bp.route('/satellite-correlations', methods=['GET'])
def get_satellite_corr_list_api():
    model_class = SatelliteCorrelation
    schema_instance_many = satellite_correlations_schema
    model_name = model_class.__name__
    current_app.logger.info(f"API请求：获取 {model_name} 列表")
    try:
        query = model_class.query
        # 通用查询参数
        correlation_name_like = request.args.get('correlation_name_like', type=str)
        # status_filter = request.args.get('status', type=str)
        query_time_after_str = request.args.get('query_time_after', type=str)
        query_time_before_str = request.args.get('query_time_before', type=str)

        # 特定查询参数 for SatelliteCorrelation
        satellite_id_val_is = request.args.get('satellite_id_val_is', type=str)
        satellite_name_like = request.args.get('satellite_name_like', type=str)
        payload_type_is = request.args.get('payload_type_is', type=str)
        # resolution_like = request.args.get('resolution_like', type=str)
        min_lon_str = request.args.get('min_lon', type=str)
        max_lon_str = request.args.get('max_lon', type=str)
        min_lat_str = request.args.get('min_lat', type=str)
        max_lat_str = request.args.get('max_lat', type=str)

        if correlation_name_like:
            query = query.filter(model_class.correlation_name.ilike(f'%{correlation_name_like}%'))
        # if status_filter and status_filter in ['已完成', '进行中', '未开始']:
        #     query = query.filter(model_class.status == status_filter)
        if satellite_id_val_is:
            query = query.filter(model_class.satellite_id_val == satellite_id_val_is)
        if satellite_name_like:
            query = query.filter(model_class.satellite_name.ilike(f'%{satellite_name_like}%'))
        if payload_type_is:
            query = query.filter(model_class.payload_type == payload_type_is)
        # if resolution_like:
        #     query = query.filter(model_class.resolution.ilike(f'%{resolution_like}%'))

        if hasattr(model_class, 'time_value'):
            try:
                query = _apply_time_range_filter(query, model_class, query_time_after_str, query_time_before_str)
            except ValueError as ve:
                return ApiResponse.error(str(ve), code=400)
        
        if hasattr(model_class, 'longitude') and hasattr(model_class, 'latitude'):
            try:
                query = _apply_geo_range_filter(query, model_class, min_lon_str, max_lon_str, min_lat_str, max_lat_str)
            except ValueError as ve:
                return ApiResponse.error(str(ve), code=400)
                
        query = query.order_by(model_class.create_time.desc())
        page = request.args.get('page', 1, type=int)
        pageSize_config = current_app.config.get('ITEMS_PER_PAGE', 10)
        pageSize = request.args.get('pageSize', pageSize_config, type=int)
        if page < 1: page = 1
        if pageSize < 1: pageSize = pageSize_config
        current_app.logger.info(f"对 {model_name} 进行分页，page={page}, pageSize={pageSize}")
        pagination_object = query.paginate(page=page, per_page=pageSize, error_out=False)
        response_tuple = paginate_total(pagination_object, schema_instance_many)
        return response_tuple
        
    except Exception as e:
        current_app.logger.error(f"获取 {model_name} 列表时出错: {str(e)}", exc_info=True)
        return ApiResponse.error(message=f"获取 {model_name} 列表时发生错误。", code=500)

@bda_bp.route('/satellite-correlations/<int:item_id>', methods=['GET'])
def get_satellite_corr_item_api(item_id):
    return _get_correlation_item_generic(SatelliteCorrelation, satellite_correlation_schema, item_id)

@bda_bp.route('/satellite-correlations/update/<int:item_id>', methods=['PUT'])
def update_satellite_corr_api(item_id):
    return _update_correlation_generic(SatelliteCorrelation, satellite_correlation_schema, item_id)

@bda_bp.route('/satellite-correlations/delete/<int:item_id>', methods=['DELETE'])
def delete_satellite_corr_api(item_id):
    return _delete_correlation_generic(SatelliteCorrelation, item_id)


# 接收资源关联 (ReceiveResourceCorrelation) API 
@bda_bp.route('/receive-resource-correlations/add', methods=['POST'])
def create_rr_corr_api(): 
    return _create_correlation_generic(ReceiveResourceCorrelation, receive_resource_correlation_schema)

@bda_bp.route('/receive-resource-correlations', methods=['GET'])
def get_rr_corr_list_api():
    model_class = ReceiveResourceCorrelation
    schema_instance_many = receive_resource_correlations_schema
    model_name = model_class.__name__
    current_app.logger.info(f"API请求：获取 {model_name} 列表")
    try:
        query = model_class.query

        # 按接收资源关联名称模糊搜索
        correlation_name_like = request.args.get('correlation_name_like', type=str)
        if correlation_name_like:
            query = query.filter(model_class.correlation_name.ilike(f'%{correlation_name_like}%'))
            current_app.logger.info(f"过滤条件: correlation_name LIKE '%{correlation_name_like}%'")

        # 按卫星代号模糊搜索 
        satellite_code_filter_like = request.args.get('satellite_code_like', type=str) 
        if satellite_code_filter_like:
            # 使用 ilike 进行不区分大小写的模糊匹配
            query = query.filter(model_class.satellite_code.ilike(f'%{satellite_code_filter_like}%'))
            current_app.logger.info(f"过滤条件: satellite_code ILIKE '%{satellite_code_filter_like}%'")
        
        
        # 按时间范围查询 (使用 time_value 字段)
        query_time_after_str = request.args.get('query_time_after', type=str)
        query_time_before_str = request.args.get('query_time_before', type=str)
        if hasattr(model_class, 'time_value'):
            try:
                query = _apply_time_range_filter(query, model_class, query_time_after_str, query_time_before_str)
            except ValueError as ve:
                return ApiResponse.error(str(ve), code=400)
        
        # 按经纬度范围查询
        min_lon_str = request.args.get('min_lon', type=str)
        max_lon_str = request.args.get('max_lon', type=str)
        min_lat_str = request.args.get('min_lat', type=str)
        max_lat_str = request.args.get('max_lat', type=str)
        if hasattr(model_class, 'longitude') and hasattr(model_class, 'latitude'):
            try:
                query = _apply_geo_range_filter(query, model_class, min_lon_str, max_lon_str, min_lat_str, max_lat_str)
            except ValueError as ve:
                return ApiResponse.error(str(ve), code=400)

        # 排序 
        query = query.order_by(model_class.create_time.desc())
        
        # 分页参数
        try:
            page = request.args.get('page', 1, type=int)
            if page < 1: page = 1
        except (TypeError, ValueError):
            page = 1

        try:
            pageSize_config = current_app.config.get('ITEMS_PER_PAGE', 10) 
            pageSize = request.args.get('pageSize', pageSize_config, type=int) 
            if pageSize < 1: pageSize = pageSize_config
        except (TypeError, ValueError):
            pageSize = current_app.config.get('ITEMS_PER_PAGE', 10)
        
        current_app.logger.info(f"对 {model_name} 进行分页，page={page}, pageSize={pageSize}")
        
        # 执行分页 (注意：SQLAlchemy 的 paginate 方法参数是 pageSize 而不是 pageSize)
        pagination_object = query.paginate(page=page, per_page=pageSize, error_out=False) 
        
        # 调用 paginate_total 工具函数处理序列化和响应封装
        response_tuple_from_paginate = paginate_total(pagination_object, schema_instance_many)
            
        return response_tuple_from_paginate

    except ValueError as ve: # 捕获来自 _apply_..._filter 的 ValueError
        current_app.logger.error(f"获取 {model_name} 列表时参数错误: {str(ve)}")
        return ApiResponse.error(message=str(ve), code=400)
    except Exception as e:
        current_app.logger.error(f"获取 {model_name} 列表时发生严重错误: {str(e)}", exc_info=True)
        return ApiResponse.error(message=f"获取 {model_name} 列表时发生错误。", code=500)

@bda_bp.route('/receive-resource-correlations/<int:item_id>', methods=['GET'])
def get_rr_corr_item_api(item_id):
    return _get_correlation_item_generic(ReceiveResourceCorrelation, receive_resource_correlation_schema, item_id)

@bda_bp.route('/receive-resource-correlations/update/<int:item_id>', methods=['PUT'])
def update_rr_corr_api(item_id):
    return _update_correlation_generic(ReceiveResourceCorrelation, receive_resource_correlation_schema, item_id)

@bda_bp.route('/receive-resource-correlations/delete/<int:item_id>', methods=['DELETE'])
def delete_rr_corr_api(item_id):
    return _delete_correlation_generic(ReceiveResourceCorrelation, item_id)