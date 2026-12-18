# routes.py
from datetime import datetime
from . import ar_bp
from flask import Blueprint, request, jsonify, app
from marshmallow import ValidationError
from flask import Response
import json
import os
import requests
from urllib.parse import urljoin
from .models import (
    DWD_Fixed_Target_Rel, FDL_EO_Image, ods_rs_target_sample_image, fdl_meta_event, fdl_product_information,
    fdl_fixed_target, fdl_target_knowledge, FDL_SL_WORKPLAN, dwd_event_rel, DWD_Mobile_Target_Rel,
    DWD_Area_Target_Rel, ODS_MSG_CF, ODS_MSG_SL_PLAN,ODS_MSG_ST_PLAN,DWD_RESOURCES_REL,DWD_SATELLITE_REL,
    FDL_SUR_PRODUCTION, ODS_TEXT_INFO, FDL_WEB_CRAWLED, FDL_AREA_TARGET, ODS_AIS_SHIP_INFO, ODS_MTI_INFO, DWD_Task_Rel,
    dwd_mgrs_grids_count_ais_ship,
    dwd_mgrs_grids_count_area_target,
    dwd_mgrs_grids_count_eo_image,
    dwd_mgrs_grids_count_fixed_target,
    dwd_mgrs_grids_count_meta_event,
    dwd_mgrs_grids_count_msg_cf,
    dwd_mgrs_grids_count_msg_sl_plan,
    dwd_mgrs_grids_count_product_information,
    dwd_mgrs_grids_count_rs_target_sample_image,
    dwd_mgrs_grids_count_sur_production,
    dwd_mgrs_grids_count_web_crawled,
    dwd_mgrs_grids_count_geopdf_parse,
    DwdDatatype,DwdMgrsCount,ods_geopdf_parse
)
from .schemas import (
    TaskAssociationRequestSchema, TaskBaseResponseSchema,
    TargetAssociationRequestSchema, BaseResponseSchema,
    EventAssociationRequestSchema, EventAssociationResponseSchema,
    SatelliteAssociationRequestSchema,
)
import traceback
from shapely import wkb
from app.extensions import db
from sqlalchemy import or_, and_
from app.knowledge_graph.models.knowledge_graph import Entity, RelationInstance
from app.knowledge_graph.models.ontology import Relation_Type
from app.knowledge_graph.models.data_type import ConceptEntityMapping, DataType
from app.utils.response import ApiResponse
from datetime import datetime

from sqlalchemy import or_, func





DATA_TYPE_MAP = {
    0: "图像文本化数据", 1: "Surveying and Mapping Product Data", 2: "Observation Requirement Data", 3: "Observation Mission Data",
    4: "Tracking and Reception Plan", 5: "Information Text Data", 6: "Web Open Source Data", 7: "Image Data",
    8: "Intelligence Product", 9: "Comprehensive Intelligence Product", 10: "fdl_fixed_target", 11: "Mobile Target Knowledge",12: "Target Sample Data", 13: "Event Data",
    14: "AIS Data",  16: "Area Target Knowledge", 17: "MTI data"
}

def get_table_model_by_current_data_type(current_data_type):
    """根据currentDataType返回对应的表模型和表名"""
    if current_data_type == 11:  # 移动目标
        return DWD_Mobile_Target_Rel, DWD_Mobile_Target_Rel
    elif current_data_type == 16:  # 区域目标
        return DWD_Area_Target_Rel, DWD_Area_Target_Rel
    else:  # 默认10：固定目标
        return DWD_Fixed_Target_Rel, DWD_Fixed_Target_Rel

def safe_parse_datetime(dt_str):
    if not dt_str:
        return None
    for fmt in ("%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(dt_str, fmt)
        except ValueError:
            continue
    return None


#
# @ar_bp.route('/target-associations', methods=['POST'])
# def query_target_associations():
#     """根据目标ID进行关联查询并进行时间过滤筛选"""
#     request_schema = TargetAssociationRequestSchema()
#     try:
#         params = request_schema.load(request.get_json())
#     except ValidationError as err:
#         return jsonify({"code": 400, "message": "参数校验失败", "errors": err.messages}), 400
#     except Exception:
#         return jsonify({"code": 400, "message": "请求体必须是JSON格式"}), 400
#
#     try:
#         # 获取数据类型，默认为多个数据类型
#         data_types = params.get('dataType', [1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13])
#
#         # 数据集合初始化
#         all_items = []
#
#         # 查询测绘产品数据（DataType 1）
#         if 1 in data_types:
#             # 查询 DWD_Fixed_Target_Rel 表的测绘产品数据
#             fixed_target_result = query_fdl_sur_production_internal(params, target_type='normal', _internal_call=True)
#             if fixed_target_result['code'] == 200:
#                 for item in fixed_target_result['data']['items']:
#                     item['sourceType'] = 'fixed_target'
#                 all_items.extend(fixed_target_result['data']['items'])
#
#             # 查询 DWD_Mobile_Target_Rel 表的测绘产品数据
#             mobile_target_result = query_fdl_sur_production_internal(params, target_type='mobile', _internal_call=True)
#             if mobile_target_result['code'] == 200:
#                 for item in mobile_target_result['data']['items']:
#                     item['sourceType'] = 'mobile_target'
#                 all_items.extend(mobile_target_result['data']['items'])
#
#             # 查询 DWD_Area_Target_Rel 表的测绘产品数据
#             area_target_result = query_fdl_sur_production_internal(params, target_type='area', _internal_call=True)
#             if area_target_result['code'] == 200:
#                 for item in area_target_result['data']['items']:
#                     item['sourceType'] = 'area_target'
#                 all_items.extend(area_target_result['data']['items'])
#
#         # 查询观测需求数据（DataType 2）
#         if 2 in data_types:
#             # 查询 DWD_Fixed_Target_Rel 表的观测需求数据
#             fixed_target_result = query_ods_msg_cf_internal(params, target_type='normal', _internal_call=True)
#             if fixed_target_result['code'] == 200:
#                 for item in fixed_target_result['data']['items']:
#                     item['sourceType'] = 'fixed_target'
#                 all_items.extend(fixed_target_result['data']['items'])
#
#             # 查询 DWD_Mobile_Target_Rel 表的观测需求数据
#             mobile_target_result = query_ods_msg_cf_internal(params, target_type='mobile', _internal_call=True)
#             if mobile_target_result['code'] == 200:
#                 for item in mobile_target_result['data']['items']:
#                     item['sourceType'] = 'mobile_target'
#                 all_items.extend(mobile_target_result['data']['items'])
#
#             # 查询 DWD_Area_Target_Rel 表的观测需求数据
#             area_target_result = query_ods_msg_cf_internal(params, target_type='area', _internal_call=True)
#             if area_target_result['code'] == 200:
#                 for item in area_target_result['data']['items']:
#                     item['sourceType'] = 'area_target'
#                 all_items.extend(area_target_result['data']['items'])
#
#         # 查询站计划数据（DataType 3）
#         if 3 in data_types:
#             # 查询 DWD_Fixed_Target_Rel 表的站计划数据
#             fixed_target_result = query_ods_msg_st_plan_internal(params, target_type='normal', _internal_call=True)
#             if fixed_target_result['code'] == 200:
#                 for item in fixed_target_result['data']['items']:
#                     item['sourceType'] = 'fixed_target'
#                 all_items.extend(fixed_target_result['data']['items'])
#
#             # 查询 DWD_Mobile_Target_Rel 表的站计划数据
#             mobile_target_result = query_ods_msg_st_plan_internal(params, target_type='mobile', _internal_call=True)
#             if mobile_target_result['code'] == 200:
#                 for item in mobile_target_result['data']['items']:
#                     item['sourceType'] = 'mobile_target'
#                 all_items.extend(mobile_target_result['data']['items'])
#
#             # 查询 DWD_Area_Target_Rel 表的站计划数据
#             area_target_result = query_ods_msg_st_plan_internal(params, target_type='area', _internal_call=True)
#             if area_target_result['code'] == 200:
#                 for item in area_target_result['data']['items']:
#                     item['sourceType'] = 'area_target'
#                 all_items.extend(area_target_result['data']['items'])
#
#         # 查询卫星计划数据（DataType 4）
#         if 4 in data_types:
#             # 查询 DWD_Fixed_Target_Rel 表的卫星计划数据
#             fixed_target_result = query_ods_msg_sl_plan_internal(params, target_type='normal', _internal_call=True)
#             if fixed_target_result['code'] == 200:
#                 for item in fixed_target_result['data']['items']:
#                     item['sourceType'] = 'fixed_target'
#                 all_items.extend(fixed_target_result['data']['items'])
#
#             # 查询 DWD_Mobile_Target_Rel 表的卫星计划数据
#             mobile_target_result = query_ods_msg_sl_plan_internal(params, target_type='mobile', _internal_call=True)
#             if mobile_target_result['code'] == 200:
#                 for item in mobile_target_result['data']['items']:
#                     item['sourceType'] = 'mobile_target'
#                 all_items.extend(mobile_target_result['data']['items'])
#
#             # 查询 DWD_Area_Target_Rel 表的卫星计划数据
#             area_target_result = query_ods_msg_sl_plan_internal(params, target_type='area', _internal_call=True)
#             if area_target_result['code'] == 200:
#                 for item in area_target_result['data']['items']:
#                     item['sourceType'] = 'area_target'
#                 all_items.extend(area_target_result['data']['items'])
#
#         # 查询信息文本数据（DataType 5）
#         if 5 in data_types:
#             # 查询 DWD_Fixed_Target_Rel 表的信息文本数据
#             fixed_target_result = query_ods_text_info_internal(params, target_type='normal', _internal_call=True)
#             if fixed_target_result['code'] == 200:
#                 for item in fixed_target_result['data']['items']:
#                     item['sourceType'] = 'fixed_target'
#                 all_items.extend(fixed_target_result['data']['items'])
#
#             # 查询 DWD_Mobile_Target_Rel 表的信息文本数据
#             mobile_target_result = query_ods_text_info_internal(params, target_type='mobile', _internal_call=True)
#             if mobile_target_result['code'] == 200:
#                 for item in mobile_target_result['data']['items']:
#                     item['sourceType'] = 'mobile_target'
#                 all_items.extend(mobile_target_result['data']['items'])
#
#             # 查询 DWD_Area_Target_Rel 表的信息文本数据
#             area_target_result = query_ods_text_info_internal(params, target_type='area', _internal_call=True)
#             if area_target_result['code'] == 200:
#                 for item in area_target_result['data']['items']:
#                     item['sourceType'] = 'area_target'
#                 all_items.extend(area_target_result['data']['items'])
#
#         # 查询网络开源数据（DataType 6）
#         if 6 in data_types:
#             # 查询 DWD_Fixed_Target_Rel 表的网络开源数据
#             fixed_target_result = query_fdl_web_crawled_internal(params, target_type='normal', _internal_call=True)
#             if fixed_target_result['code'] == 200:
#                 for item in fixed_target_result['data']['items']:
#                     item['sourceType'] = 'fixed_target'
#                 all_items.extend(fixed_target_result['data']['items'])
#
#             # 查询 DWD_Mobile_Target_Rel 表的网络开源数据
#             mobile_target_result = query_fdl_web_crawled_internal(params, target_type='mobile', _internal_call=True)
#             if mobile_target_result['code'] == 200:
#                 for item in mobile_target_result['data']['items']:
#                     item['sourceType'] = 'mobile_target'
#                 all_items.extend(mobile_target_result['data']['items'])
#
#             # 查询 DWD_Area_Target_Rel 表的网络开源数据
#             area_target_result = query_fdl_web_crawled_internal(params, target_type='area', _internal_call=True)
#             if area_target_result['code'] == 200:
#                 for item in area_target_result['data']['items']:
#                     item['sourceType'] = 'area_target'
#                 all_items.extend(area_target_result['data']['items'])
#
#         # 查询EO影像数据（DataType 7）
#         if 7 in data_types:
#             # 查询 DWD_Fixed_Target_Rel 表的EO影像数据
#             fixed_target_result = query_eo_images_internal(params, target_type='normal', _internal_call=True)
#             if fixed_target_result['code'] == 200:
#                 for item in fixed_target_result['data']['items']:
#                     item['sourceType'] = 'fixed_target'
#                 all_items.extend(fixed_target_result['data']['items'])
#
#             # 查询 DWD_Mobile_Target_Rel 表的EO影像数据
#             mobile_target_result = query_eo_images_internal(params, target_type='mobile', _internal_call=True)
#             if mobile_target_result['code'] == 200:
#                 for item in mobile_target_result['data']['items']:
#                     item['sourceType'] = 'mobile_target'
#                 all_items.extend(mobile_target_result['data']['items'])
#
#             # 查询 DWD_Area_Target_Rel 表的EO影像数据
#             area_target_result = query_eo_images_internal(params, target_type='area', _internal_call=True)
#             if area_target_result['code'] == 200:
#                 for item in area_target_result['data']['items']:
#                     item['sourceType'] = 'area_target'
#                 all_items.extend(area_target_result['data']['items'])
#
#         # 查询产品信息数据（DataType 8和9）
#         if 8 in data_types or 9 in data_types:
#             # 查询 DWD_Fixed_Target_Rel 表的产品信息数据
#             fixed_target_result = query_target_product_information_internal(params, target_type='normal', _internal_call=True)
#             if fixed_target_result['code'] == 200:
#                 for item in fixed_target_result['data']['items']:
#                     item['sourceType'] = 'fixed_target'
#                 all_items.extend(fixed_target_result['data']['items'])
#
#             # 查询 DWD_Mobile_Target_Rel 表的产品信息数据
#             mobile_target_result = query_target_product_information_internal(params, target_type='mobile', _internal_call=True)
#             if mobile_target_result['code'] == 200:
#                 for item in mobile_target_result['data']['items']:
#                     item['sourceType'] = 'mobile_target'
#                 all_items.extend(mobile_target_result['data']['items'])
#
#             # 查询 DWD_Area_Target_Rel 表的产品信息数据
#             area_target_result = query_target_product_information_internal(params, target_type='area', _internal_call=True)
#             if area_target_result['code'] == 200:
#                 for item in area_target_result['data']['items']:
#                     item['sourceType'] = 'area_target'
#                 all_items.extend(area_target_result['data']['items'])
#
#         # 查询目标固定数据（DataType 10）
#         if 10 in data_types:
#             # 查询 DWD_Fixed_Target_Rel 表的目标固定数据
#             fixed_target_result = query_target_fixed_targets_internal(params, target_type='normal', _internal_call=True)
#             if fixed_target_result['code'] == 200:
#                 for item in fixed_target_result['data']['items']:
#                     item['sourceType'] = 'fixed_target'
#                 all_items.extend(fixed_target_result['data']['items'])
#
#             # 查询 DWD_Mobile_Target_Rel 表的目标固定数据
#             mobile_target_result = query_target_fixed_targets_internal(params, target_type='mobile', _internal_call=True)
#             if mobile_target_result['code'] == 200:
#                 for item in mobile_target_result['data']['items']:
#                     item['sourceType'] = 'mobile_target'
#                 all_items.extend(mobile_target_result['data']['items'])
#
#             # 查询 DWD_Area_Target_Rel 表的目标固定数据
#             area_target_result = query_target_fixed_targets_internal(params, target_type='area', _internal_call=True)
#             if area_target_result['code'] == 200:
#                 for item in area_target_result['data']['items']:
#                     item['sourceType'] = 'area_target'
#                 all_items.extend(area_target_result['data']['items'])
#
#         # 查询目标知识数据（DataType 11）
#         if 11 in data_types:
#             # 查询 DWD_Fixed_Target_Rel 表的目标知识数据
#             fixed_target_result = query_target_knowledge_internal(params, target_type='normal', _internal_call=True)
#             if fixed_target_result['code'] == 200:
#                 for item in fixed_target_result['data']['items']:
#                     item['sourceType'] = 'fixed_target'
#                 all_items.extend(fixed_target_result['data']['items'])
#
#             # 查询 DWD_Mobile_Target_Rel 表的目标知识数据
#             mobile_target_result = query_target_knowledge_internal(params, target_type='mobile', _internal_call=True)
#             if mobile_target_result['code'] == 200:
#                 for item in mobile_target_result['data']['items']:
#                     item['sourceType'] = 'mobile_target'
#                 all_items.extend(mobile_target_result['data']['items'])
#
#             # 查询 DWD_Area_Target_Rel 表的目标知识数据
#             area_target_result = query_target_knowledge_internal(params, target_type='area', _internal_call=True)
#             if area_target_result['code'] == 200:
#                 for item in area_target_result['data']['items']:
#                     item['sourceType'] = 'area_target'
#                 all_items.extend(area_target_result['data']['items'])
#
#         # 查询目标样本数据（DataType 12）
#         if 12 in data_types:
#             # 查询 DWD_Mobile_Target_Rel 表的目标样本数据
#             mobile_target_result = query_target_sample_images_internal(params, target_type='mobile', _internal_call=True)
#             if mobile_target_result['code'] == 200:
#                 for item in mobile_target_result['data']['items']:
#                     item['sourceType'] = 'mobile_target'
#                 all_items.extend(mobile_target_result['data']['items'])
#
#             # 查询 DWD_Area_Target_Rel 表的目标样本数据
#             area_target_result = query_target_sample_images_internal(params, target_type='area', _internal_call=True)
#             if area_target_result['code'] == 200:
#                 for item in area_target_result['data']['items']:
#                     item['sourceType'] = 'area_target'
#                 all_items.extend(area_target_result['data']['items'])
#
#         # 查询事件关联数据（DataType 13）
#         if 13 in data_types:
#             # 查询 DWD_Fixed_Target_Rel 表的事件关联数据
#             fixed_target_result = query_events_internal(params, target_type='normal', _internal_call=True)
#             if fixed_target_result['code'] == 200:
#                 for item in fixed_target_result['data']['items']:
#                     item['sourceType'] = 'fixed_target'
#                 all_items.extend(fixed_target_result['data']['items'])
#
#             # 查询 DWD_Mobile_Target_Rel 表的事件关联数据
#             mobile_target_result = query_events_internal(params, target_type='mobile', _internal_call=True)
#             if mobile_target_result['code'] == 200:
#                 for item in mobile_target_result['data']['items']:
#                     item['sourceType'] = 'mobile_target'
#                 all_items.extend(mobile_target_result['data']['items'])
#
#             # 查询 DWD_Area_Target_Rel 表的事件关联数据
#             area_target_result = query_events_internal(params, target_type='area', _internal_call=True)
#             if area_target_result['code'] == 200:
#                 for item in area_target_result['data']['items']:
#                     item['sourceType'] = 'area_target'
#                 all_items.extend(area_target_result['data']['items'])
#
#         # 最终分页
#         page_no = params['control'].get('pageNo')
#         page = page_no if page_no is not None else params['control'].get('page', 1)
#         page_size = params['control'].get('pageSize', 5)
#
#         total_count = len(all_items)
#         start_index = (page - 1) * page_size
#         end_index = start_index + page_size
#         paginated_items = all_items[start_index:end_index]
#
#         return jsonify({
#             "data": {"items": paginated_items,
#                      "pagination": {"total": total_count, "page": page, "pageSize": page_size}},
#             "code": 200, "message": "success"
#         })
#
#     except Exception as e:
#         print(f"目标关联ID查询内部错误: {e}")
#         print(traceback.format_exc())
#         return jsonify({"code": 500, "message": "Internal Server Error"}), 500


def format_datetime(obj):
    """
    递归处理字典或列表中的 datetime，将其格式化为 'YYYY-MM-DD HH:MM:SS'。
    """
    from datetime import datetime

    if isinstance(obj, dict):
        return {k: format_datetime(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [format_datetime(i) for i in obj]
    elif isinstance(obj, datetime):
        return obj.strftime("%Y-%m-%d %H:%M:%S")
    else:
        return obj


def query_type_task_eo_images_association(params):
    """查询任务关联的EO影像数据"""
    try:
        query = FDL_EO_Image.query

        # 根据 taskId 过滤
        if params.get('taskId'):
            query = query.filter(FDL_EO_Image.task_id == params['taskId'])

        # 时间过滤
        if params.get('start') and params.get('end'):
            query = query.filter(
                FDL_EO_Image.image_start_date.between(params['start'].date(), params['end'].date())
            )

        # 分页
        page = params['control'].get('page', 1)
        page_size = params['control'].get('pageSize', 5)
        pagination = query.paginate(page=page, per_page=page_size, error_out=False)

        # 查询结果列表
        items_list = []
        for rel in pagination.items:
            geometry_wkt = None
            if rel.spatial:
                try:
                    geom_bytes = rel.spatial
                    if isinstance(geom_bytes, str):
                        geom_bytes = bytes.fromhex(geom_bytes)

                    if len(geom_bytes) > 4:
                        geom_bytes = geom_bytes[4:]

                    geom_obj = wkb.loads(geom_bytes)
                    geometry_wkt = geom_obj.wkt  # 转 WKT
                except Exception as e:
                    print(f"spatial 转 WKT 出错: {e}")
                    geometry_wkt = None

            items_list.append({
                "Id": rel.id,
                "dataId": rel.data_id,
                "satelliteId": rel.satellite_id,
                "sensorId": rel.sensor_id,
                "productLevel": rel.product_level,
                "productType": rel.product_type,
                "imageStartDate": rel.image_start_date.isoformat() if rel.image_start_date else None,
                "imageEndDate": rel.image_end_date.isoformat() if rel.image_end_date else None,
                "recStationId": rel.rec_station_id,
                "orbitId": rel.orbit_id,
                "obsPlanId": rel.obs_plan_id,
                "imageQuality": rel.image_quality,
                "imageMode": rel.image_mode,
                "rollAngle": rel.roll_angle,
                "pitchAngle": rel.pitch_angle,
                "yawAngle": rel.yaw_angle,
                "sceneId": rel.scene_id,
                "productDate": rel.product_date.isoformat() if rel.product_date else None,
                "productId": rel.product_id,
                "dataSize": rel.data_size,
                "archiveDate": rel.archive_date.isoformat() if rel.archive_date else None,
                "sunElevation": rel.sun_elevation,
                "sunAzimuth": rel.sun_azimuth,
                "fileName": rel.file_name,
                "cloudPercent": rel.cloud_precent,
                "favoritesFlag": rel.favorites_flag,
                "recycleFlag": rel.recycle_flag,
                "dataPath": rel.data_path,
                "thumb": rel.thumb,
                "thumbId": rel.thumb_id,
                "deadTime": rel.dead_time,
                "sensitiveFlag": rel.sensitive_flag,
                "dssFlag": rel.dss_flag,
                "idsFlag": rel.ids_flag,
                "taskId": rel.task_id,
                "geoScope": geometry_wkt,
                "downloadCount": rel.download_count,
                "downloadSize": rel.download_size,
                "browse": rel.browse,
                "browseId": rel.browse_id,
                "dataDetail": rel.data_detail,
                "fusionMethod": rel.fusion_method,
                "earthModel": rel.earth_model,
                "pixelSpacing": rel.pixel_spacing,
                "qualityProcessingTime": rel.quality_processing_time.isoformat() if rel.quality_processing_time else None,
                "stdDxy": rel.std_dxy,
                "ce90Dxy": rel.ce90_dxy,
                "avgDxy": rel.avg_dxy,
                "colorDiffFlag": rel.color_diff_flag,
                "colorDiffNums": rel.color_diff_nums,
                "colorQualityGrade": rel.color_quality_grade,
                "dataLoseFlag": rel.data_lose_flag,
                "dataLoseNums": rel.data_lose_nums,
                "dataQualityGrade": rel.data_quality_grade,
                "saturationOverflowFlag": rel.saturation_overflow_flag,
                "saturationOverflowNums": rel.saturation_overflow_nums,
                "saturationQualityGrade": rel.saturation_quality_grade,
                "avgMtfH": rel.avg_mtf_h,
                "avgMtfV": rel.avg_mtf_v,
                "avgSnr": rel.avg_snr,
                "qualityDetail": rel.quality_detail,
                "sarDetail": rel.sar_detail,
                "centerLat": rel.center_lat,
                "centerLong": rel.center_long,
                "upperLeftLat": rel.upper_left_lat,
                "upperLeftLong": rel.upper_left_long,
                "upperRightLat": rel.upper_right_lat,
                "upperRightLong": rel.upper_right_long,
                "lowerLeftLat": rel.lower_left_lat,
                "lowerLeftLong": rel.lower_left_long,
                "lowerRightLat": rel.lower_right_lat,
                "lowerRightLong": rel.lower_right_long,
                "segmentId": rel.segment_id,
                "areaTarget": rel.area_target,
                "targetName": rel.targetName,
                # "isProcessedQB": rel.is_processed_QB,
                "isProcessed": rel.is_processed,
                "geTerrainType": rel.geTerrainType,
                "geLandCover": rel.geLandCover,
                "geNaturalGeographicEntities": rel.geNaturalGeographicEntities,
                "kaAreaCategory": rel.kaAreaCategory,
                "targetsType": rel.targetsType,
                "kaFacilityConditions": rel.kaFacilityConditions,
                "targetsState": rel.targetsState,
                "targetsPosition": rel.targetsPosition,
                "description": rel.description,
                "insertTime": rel.insert_time.isoformat() if rel.insert_time else None,
            })

        final_data = {
            "data": {
                "items": items_list,
                "pagination": {
                    "total": pagination.total,
                    "page": page,
                    "pageSize": page_size
                }
            },
            "code": 200,
            "message": "success"
        }

        return final_data  # 返回一个字典

    except Exception as e:
        print(f"服务器内部错误: {e}")
        return {"code": 500, "message": "Internal Server Error"}

def query_type_task_product_information_association(params):
    """查询任务关联的产品信息"""
    try:
        query = fdl_product_information.query

        # 时间过滤
        if params.get('start') and params.get('end'):
            query = query.filter(
                fdl_product_information.production_date.between(params['start'].date(), params['end'].date())
            )

        # taskId过滤，确保只查询与特定taskId相关的产品信息
        if params.get('taskId'):
            query = query.filter(fdl_product_information.task_id == params['taskId'])

        # 分页
        page = params['control'].get('page', 1)
        page_size = params['control'].get('pageSize', 5)
        pagination = query.paginate(page=page, per_page=page_size, error_out=False)

        # 查询结果列表
        items_list = []
        for rel in pagination.items:
            items_list.append({
                "Id": rel.data_id,  # 来自原始表产品信息的data_id
                "TargetName": None,  # 需要在后续多层查询中处理
                "productId": rel.data_id,
                "productName": rel.product_name,
                "productionDate": rel.production_date.isoformat() if rel.production_date else None,
                "satelliteId": rel.satellite_id,
                "targetTypes": rel.target_type if rel.target_type else [],  # 保持原始数据，不转换为中文
                "browseImageUrl": rel.Browse,
            })

        final_data = {
            "data": {
                "items": items_list,
                "pagination": {
                    "total": pagination.total,
                    "page": page,
                    "pageSize": page_size
                }
            },
            "code": 200,
            "message": "success"
        }

        return final_data  # 返回一个字典

    except Exception as e:
        print(f"服务器内部错误: {e}")
        return {"code": 500, "message": "Internal Server Error"}


@ar_bp.route('/task-multi-target', methods=['POST'])
def query_type_task_multi_target_association():
    """多目标任务查询接口"""
    request_schema = TaskAssociationRequestSchema()
    try:
        params = request_schema.load(request.get_json())
    except ValidationError as err:
        print(f"参数校验失败: {err.messages}")  # 打印具体的错误信息
        return jsonify({"code": 400, "message": "参数校验失败", "errors": err.messages}), 400
    except Exception as ex:
        print(f"请求体必须是JSON格式，错误: {str(ex)}")
        return jsonify({"code": 400, "message": "请求体必须是JSON格式"}), 400

    try:
        # 获取查询的 dataTypes，默认是空列表
        data_types = params.get('dataTypes', [])
        result_items = []
        total_items = 0  # 用于存储总的条目数

        # 查询影像产品数据（dataType: 0）
        if 0 in data_types:
            eo_images_result = query_type_task_eo_images_association(params)  # 调用现有函数
            eo_images_items = eo_images_result['data']['items']
            total_items += len(eo_images_items)  # 累加总条目数

            for item in eo_images_items:
                item['dataType'] = 0
                item['dataTypeName'] = "影像产品数据"
                result_items.append(item)

        # 查询解译简报情报产品数据（dataType: 8）
        if 8 in data_types:
            product_info_result = query_type_task_product_information_association(params)  # 调用现有函数
            product_info_items = product_info_result['data']['items']
            total_items += len(product_info_items)  # 累加总条目数

            for item in product_info_items:
                item['dataType'] = 8
                item['dataTypeName'] = "解译简报情报产品"
                result_items.append(item)

        # 分页数据处理
        page = params['control'].get('page', 1)
        page_size = params['control'].get('pageSize', 5)
        start_index = (page - 1) * page_size
        end_index = start_index + page_size

        # 对结果按分页要求进行切割
        paginated_items = result_items[start_index:end_index]

        # 返回结果
        final_data = {
            "data": {
                "items": paginated_items,
                "pagination": {
                    "total": total_items,  # 总条目数
                    "page": page,
                    "pageSize": page_size
                }
            },
            "code": 200,
            "message": "success"
        }

        return jsonify(final_data)

    except Exception as e:
        print(f"服务器内部错误: {e}")
        print(traceback.format_exc())
        return jsonify({"code": 500, "message": "Internal Server Error"}), 500

# @ar_bp.route('/event-eo-images', methods=['POST'])
def event_eo_images_internal(params):
    """事件与影像数据关联接口(内部函数)"""
    try:
        # 从dwd_event_rel表中根据给定参数进行查询
        query = dwd_event_rel.query

        # 时间过滤
        if params.get('start') and params.get('end'):
            query = query.filter(
                dwd_event_rel.StartTime.between(params['start'].date(), params['end'].date())  # 修正字段名
            )

        # 事件ID或目标名称过滤
        if params.get('eventId'):
            query = query.filter(dwd_event_rel.RelEventId == params['eventId'])  # 使用RelEventId进行关联查询
        elif params.get('targetName'):
            query = query.filter(dwd_event_rel.TargetName.like(f"%{params['targetName']}%"))  # 更新目标名称字段

        # 数据类型过滤
        if params.get('dataTypes'):
            query = query.filter(dwd_event_rel.DataType.in_(params['dataTypes']))  # 更新数据类型字段

        # --- BUG修复和逻辑优化 ---
        is_internal_call = params.get('_internal_call', False)

        # ✅ 修正1：在分支判断前就定义 page 和 pageSize，确保它们总是存在
        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)

        total_count = 0
        results = []

        if is_internal_call:
            # 内部调用：不分页，获取所有结果
            results = query.all()
        else:
            # 外部直接调用：执行分页查询
            pagination = query.paginate(page=page, per_page=page_size, error_out=False)
            total_count = pagination.total  # ✅ 修正2：对于分页调用，总数应该来自pagination对象
            results = pagination.items

        # 收集查询结果
        items_list = []
        for event in results:
            # 如果事件类型为7，则查找相关的影像数据
            if event.DataType == 7:  # 更新数据类型字段
                # 查找与事件关联的EO影像数据
                eo_image = FDL_EO_Image.query.filter_by(data_id=event.DataID).first()
                if eo_image:
                    geometry_wkt = None
                    # 处理spatial字段，转换为WKT格式
                    if eo_image.spatial:
                        try:
                            geom_bytes = eo_image.spatial
                            # 去掉 MySQL GEOMETRY 的 SRID 前缀 (前 4 字节)
                            if len(geom_bytes) > 4:
                                geom_bytes = geom_bytes[4:]

                            geom_obj = wkb.loads(geom_bytes)
                            geometry_wkt = geom_obj.wkt  # 转 WKT
                        except Exception as e:
                            print(f"spatial 转 WKT 出错: {e}")
                            geometry_wkt = None

                    items_list.append({
                        "Id": eo_image.id,
                        "dataId": eo_image.data_id,
                        "TargetName": event.TargetName,  # 来自关联表dwd_event_rel的目标名称
                        "dataType": event.DataType,  # 更新数据类型字段
                        "dataTypeName": DATA_TYPE_MAP.get(event.DataType, "未知类型"),
                        "satelliteId": eo_image.satellite_id,
                        "sensorId": eo_image.sensor_id,
                        "productLevel": eo_image.product_level,
                        "productType": eo_image.product_type,
                        "imageStartDate": eo_image.image_start_date.strftime("%Y-%m-%d %H:%M:%S") if eo_image.image_start_date else None,
                        "imageEndDate": eo_image.image_end_date.strftime("%Y-%m-%d %H:%M:%S") if eo_image.image_end_date else None,
                        "recStationId": eo_image.rec_station_id,
                        "orbitId": eo_image.orbit_id,
                        "obsPlanId": eo_image.obs_plan_id,
                        "imageQuality": eo_image.image_quality,
                        "imageMode": eo_image.image_mode,
                        "rollAngle": eo_image.roll_angle,
                        "pitchAngle": eo_image.pitch_angle,
                        "yawAngle": eo_image.yaw_angle,
                        "sceneId": eo_image.scene_id,
                        "productDate": eo_image.product_date.isoformat() if eo_image.product_date else None,
                        "productId": eo_image.product_id,
                        "dataSize": eo_image.data_size,
                        "archiveDate": eo_image.archive_date.isoformat() if eo_image.archive_date else None,
                        "sunElevation": eo_image.sun_elevation,
                        "sunAzimuth": eo_image.sun_azimuth,
                        "fileName": eo_image.file_name,
                        "cloudPercent": eo_image.cloud_precent,
                        "favoritesFlag": eo_image.favorites_flag,
                        "recycleFlag": eo_image.recycle_flag,
                        "dataPath": eo_image.data_path,
                        "thumb": eo_image.thumb,
                        "thumbId": eo_image.thumb_id,
                        "deadTime": eo_image.dead_time,
                        "sensitiveFlag": eo_image.sensitive_flag,
                        "dssFlag": eo_image.dss_flag,
                        "idsFlag": eo_image.ids_flag,
                        "taskId": eo_image.task_id,
                        "geoScope": geometry_wkt,
                        "downloadCount": eo_image.download_count,
                        "downloadSize": eo_image.download_size,
                        "browse": eo_image.browse,
                        "browseId": eo_image.browse_id,
                        "dataDetail": eo_image.data_detail,
                        "fusionMethod": eo_image.fusion_method,
                        "earthModel": eo_image.earth_model,
                        "pixelSpacing": eo_image.pixel_spacing,
                        "qualityProcessingTime": eo_image.quality_processing_time.isoformat() if eo_image.quality_processing_time else None,
                        "stdDxy": eo_image.std_dxy,
                        "ce90Dxy": eo_image.ce90_dxy,
                        "avgDxy": eo_image.avg_dxy,
                        "colorDiffFlag": eo_image.color_diff_flag,
                        "colorDiffNums": eo_image.color_diff_nums,
                        "colorQualityGrade": eo_image.color_quality_grade,
                        "dataLoseFlag": eo_image.data_lose_flag,
                        "dataLoseNums": eo_image.data_lose_nums,
                        "dataQualityGrade": eo_image.data_quality_grade,
                        "saturationOverflowFlag": eo_image.saturation_overflow_flag,
                        "saturationOverflowNums": eo_image.saturation_overflow_nums,
                        "saturationQualityGrade": eo_image.saturation_quality_grade,
                        "avgMtfH": eo_image.avg_mtf_h,
                        "avgMtfV": eo_image.avg_mtf_v,
                        "avgSnr": eo_image.avg_snr,
                        "qualityDetail": eo_image.quality_detail,
                        "sarDetail": eo_image.sar_detail,
                        "centerLat": eo_image.center_lat,
                        "centerLong": eo_image.center_long,
                        "upperLeftLat": eo_image.upper_left_lat,
                        "upperLeftLong": eo_image.upper_left_long,
                        "upperRightLat": eo_image.upper_right_lat,
                        "upperRightLong": eo_image.upper_right_long,
                        "lowerLeftLat": eo_image.lower_left_lat,
                        "lowerLeftLong": eo_image.lower_left_long,
                        "lowerRightLat": eo_image.lower_right_lat,
                        "lowerRightLong": eo_image.lower_right_long,
                        "segmentId": eo_image.segment_id,
                        "areaTarget": eo_image.area_target,
                        "targetName": eo_image.targetName,
                        # "isProcessedQB": eo_image.is_processed_QB,
                        "isProcessed": eo_image.is_processed,
                        "geTerrainType": eo_image.geTerrainType,
                        "geLandCover": eo_image.geLandCover,
                        "geNaturalGeographicEntities": eo_image.geNaturalGeographicEntities,
                        "kaAreaCategory": eo_image.kaAreaCategory,
                        "targetsType": eo_image.targetsType,
                        "kaFacilityConditions": eo_image.kaFacilityConditions,
                        "targetsState": eo_image.targetsState,
                        "targetsPosition": eo_image.targetsPosition,
                        "description": eo_image.description,
                        "insertTime": eo_image.insert_time.isoformat() if eo_image.insert_time else None,
                    })

        # ✅ 修正3：对于内部调用，总数是最终处理完的列表长度
        if is_internal_call:
            total_count = len(items_list)

        # 构建响应数据
        final_data = {
            "data": {
                "items": items_list,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }

        return final_data

    except Exception as e:
        print(f"事件EO影像查询内部错误: {e}")
        print(traceback.format_exc())
        return {"code": 500, "message": "Internal Server Error"}

# @ar_bp.route('/event-product-information', methods=['POST'])
def event_product_information_internal(params):
    """事件与简报信息数据关联接口(内部函数)"""
    try:
        # 从dwd_event_rel表中根据给定参数进行查询
        query = dwd_event_rel.query

        # 时间过滤
        if params.get('start') and params.get('end'):
            query = query.filter(
                dwd_event_rel.StartTime.between(params['start'].date(), params['end'].date())
            )

        # 事件ID或目标名称过滤
        if params.get('eventId'):
            query = query.filter(dwd_event_rel.RelEventId == params['eventId'])
        elif params.get('targetName'):
            query = query.filter(dwd_event_rel.TargetName.like(f"%{params['targetName']}%"))

        # 数据类型过滤
        if params.get('dataTypes'):
            query = query.filter(dwd_event_rel.DataType.in_(params['dataTypes']))

        # --- BUG修复和逻辑优化 ---
        is_internal_call = params.get('_internal_call', False)

        # ✅ 修正1：在分支判断前就定义 page 和 pageSize，确保它们总是存在
        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)

        total_count = 0
        results = []

        if is_internal_call:
            # 内部调用：不分页，获取所有结果
            results = query.all()
        else:
            # 外部直接调用：执行分页查询
            pagination = query.paginate(page=page, per_page=page_size, error_out=False)
            total_count = pagination.total  # ✅ 修正2：对于分页调用，总数应该来自pagination对象
            results = pagination.items

        # 收集查询结果
        items_list = []
        for event in results:
            # 如果事件类型为8，则查找相关的简报信息
            if event.DataType == 8:
                # 查找与事件关联的简报信息
                report_info = fdl_product_information.query.filter_by(data_id=event.DataID).first()
                if report_info:
                    items_list.append({
                        "Id": report_info.data_id,  # 来自原始表fdl_product_information的data_id
                        "TargetName": event.TargetName,  # 来自关联表dwd_event_rel的目标名称
                        "dataType": event.DataType,
                        "dataTypeName": DATA_TYPE_MAP.get(event.DataType, "未知类型"),
                        "dataId": report_info.data_id,
                        "productName": report_info.product_name,
                        "productionDate": report_info.production_date.isoformat() if report_info.production_date else None,
                        "satelliteId": report_info.satellite_id,
                        "targetType": report_info.target_type,
                        "browseUrl": report_info.Browse,
                    })

        # ✅ 修正3：对于内部调用，总数是最终处理完的列表长度
        if is_internal_call:
            total_count = len(items_list)

        # 构建响应数据
        final_data = {
            "data": {
                "items": items_list,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }

        return final_data

    except Exception as e:
        print(f"事件简报信息查询内部错误: {e}")
        print(traceback.format_exc())
        return {"code": 500, "message": "Internal Server Error"}


@ar_bp.route('/event-multi-association', methods=['POST'])
def event_multi_association():
    """事件与多种数据类型的关联接口"""
    request_schema = EventAssociationRequestSchema()
    try:
        # 请求参数校验
        params = request_schema.load(request.get_json())
        print("请求参数:", params)  # 打印传递的参数，便于调试
    except ValidationError as err:
        return jsonify({"code": 400, "message": "参数校验失败", "errors": err.messages}), 400
    except Exception:
        return jsonify({"code": 400, "message": "请求体必须是JSON格式"}), 400

    try:
        # 分析 dataTypes 中的内容，调用对应接口
        data_type_7_results = []
        data_type_8_results = []

        if 7 in params['dataTypes']:
            # 调用 event_eo_images 接口逻辑
            event_eo_images_result = event_eo_images_internal(params)
            data_type_7_results = event_eo_images_result.get('data', {}).get('items', [])

        if 8 in params['dataTypes']:
            # 调用 event_product_information 接口逻辑
            event_product_information_result = event_product_information_internal(params)
            data_type_8_results = event_product_information_result.get('data', {}).get('items', [])
        total_results = len(data_type_7_results) + len(data_type_8_results)
        if total_results == 0:
            return jsonify({
                "code": 200,
                "message": "dwd关联表中没有找到数据",
                "data": {
                "items": [],
                 "pagination": {
                 "page": params['control'].get('page', 1),
                 "pageSize": params['control'].get('pageSize', 5),
                 "total": 0
                 }
                }
            })
        # 整合结果
        items_list = []

        # 假设你有个事件的基本信息
        event_info = {
            "eventId": "EVENT_20230520_001",
            "abstract": params['abstract'],
            "keywords": params['keywords'],
            "targetName": params['targetName'],
            "associations": []
        }

        # 将 data_type 7 和 data_type 8 的数据合并
        for item in data_type_7_results:
            event_info["associations"].append({
                "dataType": 7,
                "dataTypeName": item.get("dataTypeName", "图像文本化数据"),
                "dataId": item.get("dataId"),
                "satelliteId": item.get("satelliteId"),
                "imageStartDate": item.get("imageStartDate"),
                "geoScope": item.get("geoScope"),
            })

        for item in data_type_8_results:
            event_info["associations"].append({
                "dataType": 8,
                "dataTypeName": item.get("dataTypeName", "解译简报情报产品"),
                "dataId": item.get("dataId"),
                "productName": item.get("productName"),
                "satelliteId": item.get("satelliteId"),
                "targetTypes": item.get("targetType"),
                "browseUrl": item.get("browseUrl"),
            })

        # 构建返回的数据
        final_data = {
            "code": 200,
            "message": "success",
            "data": {
                "items": [event_info],  # 事件信息和其关联的内容
                "pagination": {
                    "page": params['control'].get('page', 1),
                    "pageSize": params['control'].get('pageSize', 5),
                    "total": len(event_info["associations"])
                }
            }
        }

        return jsonify(final_data)

    except Exception as e:
        print(f"服务器内部错误: {e}")
        print(traceback.format_exc())
        return jsonify({"code": 500, "message": "Internal Server Error"}), 500


def query_events_internal(params, target_type='normal', _internal_call=False):
    """事件数据查询内部函数"""
    try:
        # print(11111111)
        if target_type == 'mobile':
            query, table_model = DWD_Mobile_Target_Rel.query, DWD_Mobile_Target_Rel
        elif target_type == 'area':
            query, table_model = DWD_Area_Target_Rel.query, DWD_Area_Target_Rel
        else:
            query, table_model = DWD_Fixed_Target_Rel.query, DWD_Fixed_Target_Rel

        # 过滤条件
        if params.get('start') and params.get('end'):
            # 确保 start 和 end 是日期对象
            query = query.filter(table_model.DataDate.between(params['start'].date(), params['end'].date()))
        if not params.get('targetId') and params.get('id'):
            params['targetId'] = params['id']
        if params.get('targetId'):
            query = query.filter(table_model.TargetID == params['targetId'])
        elif params.get('targetName'):
            query = query.filter(table_model.TargetName.like(f"%{params['targetName']}%"))
        if params.get('dataType'):
            query = query.filter(table_model.DataType.in_(params['dataType']))

        query = query.filter(table_model.DataType == 13)

        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)
        results = []
        total_count = 0

        # JOIN with fdl_meta_event based on DataID
        if target_type == 'mobile':
            query = query.join(fdl_meta_event, fdl_meta_event.ID == DWD_Mobile_Target_Rel.DataID)
        elif target_type == 'area':
            query = query.join(fdl_meta_event, fdl_meta_event.ID == DWD_Area_Target_Rel.DataID)
        else:
            query = query.join(fdl_meta_event, fdl_meta_event.ID == DWD_Fixed_Target_Rel.DataID)

        # Add ordering by insert_time in descending order
        if not _internal_call:
            pagination = query.order_by(fdl_meta_event.insert_time.desc()).paginate(page=page, per_page=page_size,
                                                                                    error_out=False)
            results = pagination.items
            total_count = pagination.total
        else:
            results = query.order_by(fdl_meta_event.insert_time.desc()).all()

        items_list = []
        for event in results: # 'event' is a record from the DWD_*_Target_Rel table
            if event.DataType == 13:
                meta_event = fdl_meta_event.query.filter_by(ID=str(event.DataID)).first()
                if meta_event:
                    # ✅ 核心修正: 只从 meta_event (子表) 构建返回数据
                    item_data = {
                        "id": meta_event.ID,
                        "eventName": meta_event.EventName,
                        "abstract": meta_event.Abstract,
                        "keyWords": meta_event.KeyWords,

                        "areaTarget": meta_event.area_target,
                        "targetName": meta_event.target_name,
                        "targetType": meta_event.targetType,
                        "description": meta_event.description,

                        "startTime": meta_event.StartTime.isoformat() if meta_event.StartTime else None,
                        "endTime": meta_event.EndTime.isoformat() if meta_event.EndTime else None,

                        "dataSource": meta_event.Datasource,
                        "relDataId": meta_event.RelDataId,
                        "relDatabase": meta_event.RelDatabase,

                        "eventType": meta_event.EventType,
                        "relEventId": meta_event.RelEventId,

                        "insertTime": meta_event.insert_time.isoformat() if meta_event.insert_time else None,
                        "fileId": meta_event.file_id,
                        "mgrsGrids": meta_event.mgrs_grids,
                        "associationTag": meta_event.associationTag,

                        "dataId": meta_event.data_id,
                        "eventTypeMain": meta_event.EventTypeMain,
                        "eventTypeSub": meta_event.EventTypeSub,
                    }
                    items_list.append(item_data)

        if _internal_call:
            total_count = len(items_list)

        return {
            "data": { "items": items_list, "pagination": {"total": total_count, "page": page, "pageSize": page_size}},
            "code": 200, "message": "success"
        }
    except Exception as e:
        print(f"事件数据查询内部错误: {e}")
        return {"code": 500, "message": "Internal Server Error"}


def query_eo_images_internal(params, target_type='normal', _internal_call=False):
    """EO影像数据查询内部函数，返回 datetime 不带 T"""
    import json
    import traceback
    try:
        current_data_type = params.get('currentDataType')
        # 选择表
        if target_type == 'mobile':
            query = DWD_Mobile_Target_Rel.query
            table_model = DWD_Mobile_Target_Rel
            if current_data_type is not None and current_data_type != 11:
                result = {"code": 400, "message": "currentDataType mismatch..."}
                return result if _internal_call else Response(json.dumps(result, ensure_ascii=False), mimetype="application/json")
        elif target_type == 'area':
            query = DWD_Area_Target_Rel.query
            table_model = DWD_Area_Target_Rel
            if current_data_type is not None and current_data_type != 16:
                result = {"code": 400, "message": "currentDataType mismatch..."}
                return result if _internal_call else Response(json.dumps(result, ensure_ascii=False), mimetype="application/json")
        else:
            query = DWD_Fixed_Target_Rel.query
            table_model = DWD_Fixed_Target_Rel
            if current_data_type is not None and current_data_type != 10:
                result = {"code": 400, "message": "currentDataType mismatch..."}
                return result if _internal_call else Response(json.dumps(result, ensure_ascii=False), mimetype="application/json")

        # 过滤条件
        # 过滤条件
        if params.get('start') and params.get('end'):
            # 确保 start 和 end 是日期对象
            query = query.filter(table_model.DataDate.between(params['start'].date(), params['end'].date()))

        # 处理 id 映射到 targetId
        if params.get('id') and not params.get('targetId'):
            params['targetId'] = params['id']

        # 使用 targetId 进行过滤
        if params.get('targetId'):
            query = query.filter(table_model.TargetID == params['targetId'])

        # 使用 targetName 进行模糊查询
        elif params.get('targetName'):
            query = query.filter(table_model.TargetName.like(f"%{params['targetName']}%"))

        # 使用 dataType 进行过滤
        if params.get('dataType'):
            query = query.filter(table_model.DataType.in_(params['dataType']))

        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)

        if target_type == 'mobile':
            query = query.join(FDL_EO_Image, FDL_EO_Image.data_id == DWD_Mobile_Target_Rel.DataID)
        elif target_type == 'area':
            query = query.join(FDL_EO_Image, FDL_EO_Image.data_id == DWD_Area_Target_Rel.DataID)
        else:
            query = query.join(FDL_EO_Image, FDL_EO_Image.data_id == DWD_Fixed_Target_Rel.DataID)

        # 按 imageStartDate 字段降序排序
        if not _internal_call:
            pagination = query.order_by(FDL_EO_Image.image_start_date.desc()).paginate(page=page,
                                                                                       per_page=page_size,
                                                                                       error_out=False)
            results = pagination.items
            total_count = pagination.total
        else:
            results = query.order_by(FDL_EO_Image.image_start_date.desc()).all()
            total_count = len(results)

        items_list = []
        for rel in results:
            eo_image = FDL_EO_Image.query.filter_by(data_id=rel.DataID).first()
            if eo_image:
                geometry_wkt = None
                if eo_image.spatial:
                    try:
                        raw = eo_image.spatial

                        # 如果是 bytes/memoryview，直接解析
                        if isinstance(raw, (bytes, bytearray, memoryview)):
                            geom_obj = wkb.loads(bytes(raw))
                            geometry_wkt = geom_obj.wkt

                        # 如果是字符串
                        elif isinstance(raw, str):
                            s = raw.strip()

                            # 若看起来是 WKT（POINT/POLYGON/...）
                            if s[:10].upper().startswith(
                                    ("POINT", "LINESTRING", "POLYGON",
                                     "MULTIPOINT", "MULTILINESTRING", "MULTIPOLYGON")
                            ):
                                geometry_wkt = s

                            else:
                                import binascii

                                # 移除 0x 前缀
                                if s.lower().startswith("0x"):
                                    s = s[2:]
                                # 判断是否是合法十六进制
                                if all(c in "0123456789abcdefABCDEF" for c in s):
                                    geom_bytes = binascii.unhexlify(s)

                                    # 去掉 SRID 前缀 4 字节
                                    if len(geom_bytes) > 4:
                                        geom_bytes = geom_bytes[4:]

                                    geom_obj = wkb.loads(geom_bytes)
                                    geometry_wkt = geom_obj.wkt
                                else:
                                    # 不合法 hex，也不是 WKT → 不报错
                                    geometry_wkt = None

                    except Exception as e:
                        print(f"spatial 转 WKT 出错: {e}")
                        geometry_wkt = None
                # ---------------------------------------------------------------------
                items_list.append({
                    "id": eo_image.id,
                    "dataId": eo_image.data_id,
                    "satelliteId": eo_image.satellite_id,
                    "sensorId": eo_image.sensor_id,
                    "productLevel": eo_image.product_level,
                    "productType": eo_image.product_type,

                    "imageStartDate": eo_image.image_start_date.strftime("%Y-%m-%d %H:%M:%S")
                    if eo_image.image_start_date and not isinstance(eo_image.image_start_date,
                                                                    str) else eo_image.image_start_date,
                    "imageEndDate": eo_image.image_end_date.strftime("%Y-%m-%d %H:%M:%S")
                    if eo_image.image_end_date and not isinstance(eo_image.image_end_date,
                                                                  str) else eo_image.image_end_date,
                    "productDate": eo_image.product_date.strftime("%Y-%m-%d %H:%M:%S")
                    if eo_image.product_date and not isinstance(eo_image.product_date, str) else eo_image.product_date,
                    "archiveDate": eo_image.archive_date.strftime("%Y-%m-%d %H:%M:%S")
                    if eo_image.archive_date and not isinstance(eo_image.archive_date, str) else eo_image.archive_date,
                    "qualityProcessingTime": eo_image.quality_processing_time.strftime("%Y-%m-%d %H:%M:%S")
                    if eo_image.quality_processing_time and not isinstance(eo_image.quality_processing_time, str)
                    else eo_image.quality_processing_time,
                    "insertTime": eo_image.insert_time.strftime("%Y-%m-%d %H:%M:%S")
                    if eo_image.insert_time and not isinstance(eo_image.insert_time, str) else eo_image.insert_time,

                    "recStationId": eo_image.rec_station_id,
                    "orbitId": eo_image.orbit_id,
                    "obsPlanId": eo_image.obs_plan_id,
                    "imageQuality": eo_image.image_quality,
                    "imageMode": eo_image.image_mode,
                    "rollAngle": eo_image.roll_angle,
                    "pitchAngle": eo_image.pitch_angle,
                    "yawAngle": eo_image.yaw_angle,
                    "sceneId": eo_image.scene_id,
                    "productId": eo_image.product_id,
                    "dataSize": eo_image.data_size,
                    "sunElevation": eo_image.sun_elevation,
                    "sunAzimuth": eo_image.sun_azimuth,
                    "fileName": eo_image.file_name,
                    "cloudPercent": eo_image.cloud_percent,
                    "favoritesFlag": eo_image.favorites_flag,
                    "recycleFlag": eo_image.recycle_flag,
                    "dataPath": eo_image.data_path,
                    "thumb": eo_image.thumb,
                    "thumbId": eo_image.thumb_id,
                    "sensitiveFlag": eo_image.sensitive_flag,
                    "dssFlag": eo_image.dss_flag,
                    "idsFlag": eo_image.ids_flag,
                    "taskId": eo_image.task_id,

                    "spatial": geometry_wkt,  # 保留你原来的字段名
                    "downloadCount": eo_image.download_count,
                    "downloadSize": eo_image.download_size,
                    "browse": eo_image.browse,
                    "browseId": eo_image.browse_id,
                    "dataDetail": eo_image.data_detail,

                    "fusionMethod": eo_image.fusion_method,
                    "earthModel": eo_image.earth_model,
                    "pixelSpacing": eo_image.pixel_spacing,
                    "stdDxy": eo_image.std_dxy,
                    "ce90Dxy": eo_image.ce90_dxy,
                    "avgDxy": eo_image.avg_dxy,
                    "colorDiffFlag": eo_image.color_diff_flag,
                    "colorDiffNums": eo_image.color_diff_nums,
                    "colorQualityGrade": eo_image.color_quality_grade,
                    "dataLoseFlag": eo_image.data_lose_flag,
                    "dataLoseNums": eo_image.data_lose_nums,
                    "dataQualityGrade": eo_image.data_quality_grade,
                    "saturationOverflowFlag": eo_image.saturation_overflow_flag,
                    "saturationOverflowNums": eo_image.saturation_overflow_nums,
                    "saturationQualityGrade": eo_image.saturation_quality_grade,
                    "avgMtfH": eo_image.avg_mtf_h,
                    "avgMtfV": eo_image.avg_mtf_v,
                    "avgSnr": eo_image.avg_snr,
                    "qualityDetail": eo_image.quality_detail,
                    "sarDetail": eo_image.sar_detail,

                    "centerLatitude": eo_image.center_latitude,
                    "centerLongitude": eo_image.center_longitude,
                    "upperLeftLatitude": eo_image.upper_left_latitude,
                    "upperLeftLongitude": eo_image.upper_left_longitude,
                    "upperRightLatitude": eo_image.upper_right_latitude,
                    "upperRightLongitude": eo_image.upper_right_longitude,
                    "lowerLeftLatitude": eo_image.lower_left_latitude,
                    "lowerLeftLongitude": eo_image.lower_left_longitude,
                    "lowerRightLatitude": eo_image.lower_right_latitude,
                    "lowerRightLongitude": eo_image.lower_right_longitude,

                    "segmentId": eo_image.segment_id,
                    "orderId": eo_image.order_id,
                    "jobId": eo_image.job_id,

                    "countryFlag": eo_image.country_flag,
                    "provinceFlag": eo_image.province_flag,
                    "cityFlag": eo_image.city_flag,

                    "scenePath": eo_image.scene_path,
                    "sceneRow": eo_image.scene_row,
                    "l0DataId": eo_image.l0_data_id,
                    "rawDataId": eo_image.raw_data_id,

                    "dmsStoreFlag": eo_image.dms_store_flag,
                    "existFlag": eo_image.exist_flag,

                    "areaTarget": eo_image.area_target,
                    "targetName": eo_image.target_name,
                    "isProcessed": eo_image.isProcessed,
                    "geTerrainType": eo_image.geTerrainType,
                    "geLandCover": eo_image.geLandCover,
                    "geNaturalGeoEntities": eo_image.geNaturalGeoEntities,
                    "kaAreaCategory": eo_image.kaAreaCategory,
                    "targetType": eo_image.targetType,
                    "kafcFacilityCategory": eo_image.kafcFacilityCategory,
                    "targetsState": eo_image.targetsState,
                    "targetsPosition": eo_image.targetsPosition,
                    "description": eo_image.description,

                    "fileId": eo_image.file_id,
                    "mgrsGrids": eo_image.mgrs_grids,
                    "outpuPath": eo_image.outpuPath,
                    "interpreted": eo_image.interpreted,
                    "associationTag": eo_image.associationTag
                })

        result = {
            "data": {
                "items": items_list,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }

        if _internal_call:
            return result
        else:
            return Response(json.dumps(result, ensure_ascii=False), mimetype="application/json")

    except Exception as e:
        print(f"EO影像查询内部错误: {e}")
        print(traceback.format_exc())
        error_result = {"code": 500, "message": "Internal Server Error"}
        return error_result if _internal_call else Response(json.dumps(error_result, ensure_ascii=False), mimetype="application/json")

def query_target_sample_images_internal(params, target_type=None, is_mobile=False, is_area=False, _internal_call=False):
    """目标样本影像数据查询内部函数（支持固定/移动/区域目标）"""
    try:
        current_data_type = params.get('currentDataType')
        if is_mobile:
            query, table_model = DWD_Mobile_Target_Rel.query, DWD_Mobile_Target_Rel
            if current_data_type is not None and current_data_type != 11:
                return {"code": 400, "message": "currentDataType mismatch..."}
        elif is_area:
            query, table_model = DWD_Area_Target_Rel.query, DWD_Area_Target_Rel
            if current_data_type is not None and current_data_type != 16:
                return {"code": 400, "message": "currentDataType mismatch..."}
        else:
            query, table_model = DWD_Fixed_Target_Rel.query, DWD_Fixed_Target_Rel
            if current_data_type is not None and current_data_type != 10:
                return {"code": 400, "message": "currentDataType mismatch..."}

        # 过滤条件
        if params.get('start') and params.get('end'):
            # 确保 start 和 end 是日期对象
            query = query.filter(table_model.DataDate.between(params['start'].date(), params['end'].date()))

        # 如果没有 targetId，且传入了 id，将 id 映射为 targetId
        if not params.get('targetId') and params.get('id'):
            params['targetId'] = params['id']

        # 使用 targetId 进行过滤
        if params.get('targetId'):
            query = query.filter(table_model.TargetID == params['targetId'])

        # 使用 targetName 进行模糊查询
        elif params.get('targetName'):
            query = query.filter(table_model.TargetName.like(f"%{params['targetName']}%"))

        # 使用 dataType 进行过滤
        if params.get('dataType'):
            query = query.filter(table_model.DataType.in_(params['dataType']))

        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)
        results = []
        total_count = 0

        if is_mobile:
            query = query.join(ods_rs_target_sample_image,
                               ods_rs_target_sample_image.sample_image_id == DWD_Mobile_Target_Rel.DataID)
        elif is_area:
            query = query.join(ods_rs_target_sample_image,
                               ods_rs_target_sample_image.sample_image_id == DWD_Area_Target_Rel.DataID)
        else:
            query = query.join(ods_rs_target_sample_image,
                               ods_rs_target_sample_image.sample_image_id == DWD_Fixed_Target_Rel.DataID)

        if not _internal_call:
            pagination = query.order_by(ods_rs_target_sample_image.create_time.desc()).paginate(page=page,
                                                                                                per_page=page_size,
                                                                                                error_out=False)
            results = pagination.items
            total_count = pagination.total
        else:
            results = query.order_by(ods_rs_target_sample_image.create_time.desc()).all()

        items_list = []
        for rel in results:
            try:
                sample = ods_rs_target_sample_image.query.filter_by(sample_image_id=rel.DataID).first()
                if not sample:
                    continue
                items_list.append({
                    "Id": getattr(sample, "sample_image_id", None),
                    # "TargetName": getattr(rel, "TargetName", None),
                    # "dataType": getattr(rel, "DataType", None),
                    "dataTypeName": DATA_TYPE_MAP.get(getattr(rel, "DataType", None), "未知类型"),
                    "sampleId": getattr(sample, "sample_image_id", None),
                    "imageUrl": getattr(sample, "sample_image_relative_location", None),
                    "imageSize": {
                        "width": getattr(sample, "image_width", None),
                        "height": getattr(sample, "image_height", None)
                    },
                    "targetBox": {
                        "type": getattr(sample, "typical", None),
                        "centerX": getattr(sample, "center_x", None),
                        "centerY": getattr(sample, "center_y", None),
                        "angle": getattr(sample, "image_angle", None)
                    },
                    "targetState": getattr(sample, "state", None),
                    "background": getattr(sample, "background", None),
                    "createTime": sample.create_time.isoformat() if isinstance(sample.create_time, datetime) else None,
                    "imageChannel": getattr(sample, "image_channel", None),
                    "srcImageId": getattr(sample, "src_image_id", None),
                    "imageGeoWkt": getattr(sample, "image_geo_wkt", None),
                    "points": getattr(sample, "points", None),
                    "slicePoints": getattr(sample, "slice_points", None),
                    "level": getattr(sample, "level", None),
                    "suitableDirection": getattr(sample, "suitable_direction", None),
                    "tiffSliceDirMap": getattr(sample, "tiff_slice_dir_map", None),
                    "sampleJson": getattr(sample, "sample_json", None),
                    "jsonReserved": getattr(sample, "json_reserved", None),
                    "intReserved": getattr(sample, "int_reserved", None),
                    "charReserved": getattr(sample, "char_reserved", None),
                    "auditStatus": getattr(sample, "audit_status", None),
                    "auditor": getattr(sample, "auditor", None),
                    "auditTime": sample.audit_time.isoformat() if isinstance(sample.audit_time, datetime) else None,
                    "auditFailReason": getattr(sample, "audit_fail_reason", None),
                    "lastModifyTime": sample.last_modifytime.isoformat() if isinstance(sample.last_modifytime,
                                                                                       datetime) else None,
                    "lastModifyUserId": getattr(sample, "last_modify_user_id", None),
                    "targetLevelId": getattr(sample, "target_level_id", None),
                    "isDelete": getattr(sample, "is_delete", None),
                    "taskId": getattr(sample, "task_id", None),
                    "imageLabel": getattr(sample, "image_label", None),
                    "factorLabel": getattr(sample, "factor_label", None),
                    "historicalSamples": getattr(sample, "historical_samples", None),
                    "azimuthAngle": getattr(sample, "azimuth_angle", None),
                    "incidentAngle": getattr(sample, "incident_angle", None),
                    "levelFirst": getattr(sample, "level_first", None),
                    "levelSecond": getattr(sample, "level_second", None),
                    "levelThird": getattr(sample, "level_third", None),
                    "levelFourth": getattr(sample, "level_fourth", None),
                    "levelFifth": getattr(sample, "level_fifth", None),
                    "levelAll": getattr(sample, "level_all", None),
                    "imagePhysicalHeight": getattr(sample, "image_physical_height", None),
                    "imagePhysicalWidth": getattr(sample, "image_physical_width", None),
                    "movementSpeed": getattr(sample, "movement_speed", None),
                    "movementDirection": getattr(sample, "movement_direction", None),
                    "workingCondition": getattr(sample, "working_condition", None),
                    "imageState": getattr(sample, "image_state", None),
                    "opticalCamouflage": getattr(sample, "optical_camouflage", None),
                    "coveringSituation": getattr(sample, "covering_situation", None),
                    "infraredCamouflage": getattr(sample, "infrared_camouflage", None),
                    "sarCamouflage": getattr(sample, "sar_camouflage", None),
                    "hyperSpectralCamouflage": getattr(sample, "hyper_spectral_camouflage", None),
                    "atmosphericAttenuation": getattr(sample, "atmospheric_attenuation", None),
                    "smokeType": getattr(sample, "smoke_type", None),
                    "terrestrialEnvironment": getattr(sample, "terrestrial_environment", None),
                    "objectName": getattr(sample, "object_name", None),
                    "insertTime": sample.insert_time.isoformat() if isinstance(sample.insert_time, datetime) else None,
                    "mgrsGrids": getattr(sample, "mgrs_grids", None),  # Added mgrs_grids field
                    "associationTag": getattr(sample, "associationTag", None)  # Added associationTag field
                })
            except Exception as e:
                print(f"sample {rel.DataID} 构建失败: {e}")
                continue

        if _internal_call:
            total_count = len(items_list)

        return {
            "data": {
                "items": items_list,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }

    except Exception as e:
        print(f"目标样本查询内部错误: {e}")
        return {"code": 500, "message": "Internal Server Error"}

def query_target_product_information_internal(params, target_type='normal', _internal_call=False):
    """目标关联产品信息查询内部函数 (DataType 8/9) - 已修正"""

    def safe_bytes_to_str(val):
        if isinstance(val, bytes):
            try:
                return val.decode("utf-8")
            except Exception:
                return None
        return val
    try:
        # 根据目标类型选择表
        if target_type == 'mobile':
            query = DWD_Mobile_Target_Rel.query
            table_model = DWD_Mobile_Target_Rel
        elif target_type == 'area':
            query = DWD_Area_Target_Rel.query
            table_model = DWD_Area_Target_Rel
        else:
            query = DWD_Fixed_Target_Rel.query
            table_model = DWD_Fixed_Target_Rel

        # 查询过滤条件
        if params.get('start') and params.get('end'):
            # 确保 start 和 end 是日期对象
            query = query.filter(table_model.DataDate.between(params['start'].date(), params['end'].date()))
        if not params.get('targetId') and params.get('id'):
            params['targetId'] = params['id']
        if params.get('targetId'):
            query = query.filter(table_model.TargetID == params['targetId'])
        elif params.get('targetName'):
            query = query.filter(table_model.TargetName.like(f"%{params['targetName']}%"))
        if params.get('dataType'):
            query = query.filter(table_model.DataType.in_(params['dataType']))

        # --- 分页逻辑 ---
        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)
        results = []
        total_count = 0

        # 进行 join 操作
        if target_type == 'mobile':
            query = query.join(fdl_product_information, fdl_product_information.data_id == DWD_Mobile_Target_Rel.DataID)
        elif target_type == 'area':
            query = query.join(fdl_product_information, fdl_product_information.data_id == DWD_Area_Target_Rel.DataID)
        else:
            query = query.join(fdl_product_information, fdl_product_information.data_id == DWD_Fixed_Target_Rel.DataID)

        # 按 createTime 字段降序排序
        if not _internal_call:
            pagination = query.order_by(fdl_product_information.product_date.desc()).paginate(page=page,
                                                                                             per_page=page_size,
                                                                                             error_out=False)
            results = pagination.items
            total_count = pagination.total
        else:
            results = query.order_by(fdl_product_information.product_date.desc()).all()

        # 数据处理逻辑
        items_list = []
        for rel in results:
            if rel.DataType in [8, 9]:
                sample = fdl_product_information.query.filter_by(data_id=rel.DataID).first()
                if sample:
                    # ✅ spatial 转换逻辑（WKB → WKT）
                    geometry_wkt = None
                    spatial_val = getattr(sample, "spatial", None)
                    if spatial_val:
                        try:
                            geom_bytes = spatial_val
                            if isinstance(geom_bytes, str):
                                geom_bytes = binascii.unhexlify(geom_bytes)
                            if len(geom_bytes) > 4:
                                geom_bytes = geom_bytes[4:]
                            geom_obj = wkb.loads(geom_bytes)
                            geometry_wkt = geom_obj.wkt
                        except Exception as e:
                            print(f"spatial 转 WKT 出错: {e}")
                    items_list.append({
                        "id": getattr(sample, "id", None),
                        "dataId": getattr(sample, "data_id", None),

                        # 基础信息
                        "satelliteId": getattr(sample, "satellite_id", None),
                        "sensorId": getattr(sample, "sensor_id", None),
                        "productName": getattr(sample, "product_name", None),
                        "productType": getattr(sample, "product_type", None),
                        "productLevel": getattr(sample, "product_level", None),

                        # 目标 / 任务
                        "targetType": getattr(sample, "target_type", None),
                        "targetTypeCustom": getattr(sample, "targetType", None),
                        "targetName": getattr(sample, "target_name", None),
                        "targetId": getattr(sample, "target_id", None),
                        "areaTarget": getattr(sample, "area_target", None),
                        "taskCategory": getattr(sample, "task_category", None),
                        "metaTaskId": getattr(sample, "meta_task_id", None),
                        "taskId": getattr(sample, "task_id", None),

                        # 时间
                        "productDate": getattr(sample.product_date, "isoformat", lambda: None)(),
                        "imageStartDate": getattr(sample.image_start_date, "isoformat", lambda: None)(),
                        "archiveDate": getattr(sample.archive_date, "isoformat", lambda: None)(),
                        "overdueTime": getattr(sample.overdue_time, "isoformat", lambda: None)(),
                        "insertTime": getattr(sample.insert_time, "isoformat", lambda: None)(),
                        "batchJobTime": getattr(sample.batch_job_time, "isoformat", lambda: None)(),

                        # 影像信息
                        "imageId": getattr(sample, "image_id", None),
                        "imageMode": getattr(sample, "image_mode", None),
                        "productId": getattr(sample, "product_id", None),
                        "dataSize": getattr(sample, "data_size", None),

                        # 中心点
                        "centerLatitude": getattr(sample, "center_latitude", None),
                        "centerLongitude": getattr(sample, "center_longitude", None),

                        # 四角坐标
                        "lowerLeftLongitude": getattr(sample, "lower_left_longitude", None),
                        "lowerLeftLatitude": getattr(sample, "lower_left_latitude", None),
                        "upperLeftLongitude": getattr(sample, "upper_left_longitude", None),
                        "upperLeftLatitude": getattr(sample, "upper_left_latitude", None),
                        "upperRightLongitude": getattr(sample, "upper_right_longitude", None),
                        "upperRightLatitude": getattr(sample, "upper_right_latitude", None),
                        "lowerRightLongitude": getattr(sample, "lower_right_longitude", None),
                        "lowerRightLatitude": getattr(sample, "lower_right_latitude", None),

                        # 空间信息
                        "coordinateSystem": getattr(sample, "coordinate_system", None),
                        "spatial": geometry_wkt,

                        # 路径 / 浏览
                        "dataPath": getattr(sample, "data_path", None),
                        "thumb": getattr(sample, "thumb", None),
                        "thumbId": getattr(sample, "thumb_id", None),
                        "browse": getattr(sample, "browse", None),
                        "browseId": getattr(sample, "browse_id", None),
                        "fileName": getattr(sample, "file_name", None),
                        "fileId": getattr(sample, "file_id", None),

                        # 状态 / 标志
                        "favoritesFlag": getattr(sample, "favorites_flag", None),
                        "recycleFlag": getattr(sample, "recycle_flag", None),
                        "sensitiveFlag": getattr(sample, "sensitive_flag", None),
                        "dssFlag": getattr(sample, "dss_flag", None),
                        "idsFlag": getattr(sample, "ids_flag", None),
                        "existFlag": getattr(sample, "exist_flag", None),
                        "qualityFailedFlag": getattr(sample, "quality_failed_flag", None),
                        "interpreted": getattr(sample, "interpreted", None),
                        "dmsStoreFlag": getattr(sample, "dms_store_flag", None),
                        "crossSiteBackup": getattr(sample, "cross_site_backup", None),
                        "associationTag": getattr(sample, "associationTag", None),

                        # 下载统计
                        "downloadCount": getattr(sample, "download_count", None),
                        "downloadSize": getattr(sample, "download_size", None),

                        # 区域标志
                        "countryFlag": getattr(sample, "country_flag", None),
                        "provinceFlag": getattr(sample, "province_flag", None),
                        "cityFlag": getattr(sample, "city_flag", None),

                        # 详情
                        "dataDetail": safe_bytes_to_str(getattr(sample, "data_detail", None)),
                        "description": getattr(sample, "description", None),
                        "equipmentFacilityInfo": getattr(sample, "equipment_facility_info", None),

                        # 业务字段
                        "orderId": getattr(sample, "order_id", None),
                        "jobId": getattr(sample, "job_id", None),
                        "batchJobId": getattr(sample, "batch_job_id", None),
                        "pkId": getattr(sample, "pk_id", None),

                        # 站点 / 其他
                        "station": getattr(sample, "station", None),
                        "deadTime": getattr(sample, "dead_time", None),
                        "mgrsGrids": getattr(sample, "mgrs_grids", None),

                        # 质量结果
                        "dataQualityResult": getattr(sample, "data_quality_result", None),
                        "dataQualityGfxjcResult": getattr(sample, "data_quality_gfxjc_result", None),
                        "dataQualityRangeResult": getattr(sample, "data_quality_range_result", None),
                        "dataQualityYzxResult": getattr(sample, "data_quality_yzx_result", None),
                    })

        # 对于内部调用，总数是最终处理完的列表长度
        if _internal_call:
            total_count = len(items_list)

        # 返回
        return {
            "data": {
                "items": items_list,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }

    except Exception as e:
        print(f"目标产品信息查询内部错误: {e}")
        return {"code": 500, "message": "Internal Server Error"}

def query_target_knowledge_internal(params, target_type='normal', _internal_call=False):
    """目标关联知识查询内部函数 (DataType 11)"""
    try:
        # 根据目标类型参数选择查询的表
        if target_type == 'mobile':
            query = DWD_Mobile_Target_Rel.query
            table_model = DWD_Mobile_Target_Rel
        elif target_type == 'area':
            query = DWD_Area_Target_Rel.query
            table_model = DWD_Area_Target_Rel
        else:  # target_type == 'normal' (fixed)
            query = DWD_Fixed_Target_Rel.query
            table_model = DWD_Fixed_Target_Rel

        if params.get('start') and params.get('end'):
            # 确保 start 和 end 是日期对象
            query = query.filter(table_model.DataDate.between(params['start'].date(), params['end'].date()))
        if not params.get('targetId') and params.get('id'):
            params['targetId'] = params['id']
        if params.get('targetId'):
            query = query.filter(table_model.TargetID == params['targetId'])
        elif params.get('targetName'):
            query = query.filter(table_model.TargetName.like(f"%{params['targetName']}%"))
        if params.get('dataType'):
            query = query.filter(table_model.DataType.in_(params['dataType']))

        # 重构分页逻辑
        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)
        results = []
        total_count = 0
        # --- 加入 JOIN 操作 ---
        if target_type == 'mobile':
            query = query.join(fdl_target_knowledge, fdl_target_knowledge.id == DWD_Mobile_Target_Rel.DataID)
        elif target_type == 'area':
            query = query.join(fdl_target_knowledge, fdl_target_knowledge.id == DWD_Area_Target_Rel.DataID)
        else:
            query = query.join(fdl_target_knowledge, fdl_target_knowledge.id == DWD_Fixed_Target_Rel.DataID)
        if not _internal_call:
            pagination = query.order_by(fdl_target_knowledge.create_time.desc()).paginate(page=page,
                                                                                        per_page=page_size,
                                                                                        error_out=False)
            results = pagination.items
            total_count = pagination.total
        else:
            results = query.order_by(fdl_target_knowledge.create_time.desc()).all()

        items_list = []
        for rel in results:
            print(33333333)
            if rel.DataType == 11:
                try:
                    data_id_int = int(rel.DataID) if rel.DataID and rel.DataID.isdigit() else None
                    if data_id_int:
                        knowledge_info = fdl_target_knowledge.query.filter_by(id=data_id_int).first()
                        if knowledge_info:
                            items_list.append({
                                "id": getattr(knowledge_info, "id", None),
                                "targetModelName": getattr(knowledge_info, "target_model_name", None),
                                "details": getattr(knowledge_info, "details", None),
                                "imgUrl": getattr(knowledge_info, "img_url", None),
                                "attachmentPath": getattr(knowledge_info, "attachment_path", None),
                                "targetModelType": getattr(knowledge_info, "target_model_type", None),
                                "targetModelRank": getattr(knowledge_info, "target_model_rank", None),
                                "boardNo": getattr(knowledge_info, "board_no", None),
                                "createTime": knowledge_info.create_time.isoformat() if knowledge_info.create_time else None,
                                "updateTime": knowledge_info.update_time.isoformat() if knowledge_info.update_time else None,
                                "length": getattr(knowledge_info, "length", None),
                                "width": getattr(knowledge_info, "width", None),
                                "height": getattr(knowledge_info, "height", None),
                                "aliasNameList": getattr(knowledge_info, "alias_name_list", None),
                                "insertTime": knowledge_info.insert_time.isoformat() if knowledge_info.insert_time else None,
                                "rootPid": getattr(knowledge_info, "root_pid", None),
                                "rootEnName": getattr(knowledge_info, "root_en_name", None),
                                "secondLevelId": getattr(knowledge_info, "second_level_id", None),
                                "secondEnName": getattr(knowledge_info, "second_en_name", None),
                                "fileId": getattr(knowledge_info, "file_id", None),
                                "associationTag": getattr(knowledge_info, "associationTag", None),
                                "batchJobId": getattr(knowledge_info, "batch_job_id", None),
                                "batchJobTime": knowledge_info.batch_job_time.isoformat() if knowledge_info.batch_job_time else None,
                                "pkId": getattr(knowledge_info, "pk_id", None),
                                "briefIntroduction": getattr(knowledge_info, "brief_introduction", None)
                            })
                            print(items_list)
                except (ValueError, TypeError):
                    continue
        if _internal_call:
            total_count = len(items_list)
        return {
            "data": {
                "items": items_list,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }

    except Exception as e:
        print(f"目标知识查询内部错误: {e}")
        return {"code": 500, "message": "Internal Server Error"}


@ar_bp.route('/target-multi-association', methods=['POST'])
def query_target_multi_association():
    """目标与多种数据类型的关联接口"""
    request_schema = TargetAssociationRequestSchema()
    try:
        params = request_schema.load(request.get_json())
    except ValidationError as err:
        return jsonify({"code": 400, "message": "参数校验失败", "errors": err.messages}), 400
    except Exception:
        return jsonify({"code": 400, "message": "请求体必须是JSON格式"}), 400

    try:
        # 获取查询的 dataTypes，默认是空列表
        data_types = params.get('dataType', [])
        result_items = []
        total_items = 0

        # EO影像数据（DataType 0）- 提供详细信息
        if 0 in data_types:
            eo_images_result = query_eo_images_internal(params)
            if eo_images_result['code'] == 200:
                eo_images_items = eo_images_result['data']['items']
                total_items += len(eo_images_items)
                for item in eo_images_items:
                    item['dataType'] = 0
                    item['dataTypeName'] = "影像产品数据"
                    result_items.append(item)

        # 目标样本数据（DataType 12）- 提供详细信息
        if 12 in data_types:
            sample_result = query_target_sample_images_internal(params)
            if sample_result['code'] == 200:
                sample_items = sample_result['data']['items']
                total_items += len(sample_items)
                for item in sample_items:
                    item['dataType'] = 12
                    item['dataTypeName'] = "目标样本数据"
                    result_items.append(item)

        if 13 in data_types:
            event_detail_result = query_events_internal(params)
            if event_detail_result['code'] == 200:
                event_items = event_detail_result['data']['items']
                total_items += len(event_items)
                for item in event_items:
                    item['dataType'] = 13
                    item['dataTypeName'] = "事件关联"
                    result_items.append(item)

        # 分页数据处理
        page = params['control'].get('page', 1)
        page_size = params['control'].get('pageSize', 5)
        start_index = (page - 1) * page_size
        end_index = start_index + page_size

        # 对结果按分页要求进行切割
        paginated_items = result_items[start_index:end_index]

        # 返回结果
        final_data = {
            "data": {
                "items": paginated_items,
                "pagination": {
                    "total": total_items,
                    "pageNo": page,
                    "pageSize": page_size
                }
            },
            "code": 200,
            "message": "success"
        }

        return jsonify(final_data)

    except Exception as e:
        print(f"服务器内部错误: {e}")
        print(traceback.format_exc())
        return jsonify({"code": 500, "message": "Internal Server Error"}), 500


@ar_bp.route('/target-fixed-id-association', methods=['POST'])
def query_target_fixed_id_association():
    """根据目标ID进行关联查询并进行时间过滤筛选"""
    request_schema = TargetAssociationRequestSchema()
    try:
        params = request_schema.load(request.get_json())

    except ValidationError as err:
        return jsonify({"code": 400, "message": "参数校验失败", "errors": err.messages}), 400
    except Exception:
        return jsonify({"code": 400, "message": "请求体必须是JSON格式"}), 400

    try:
        data_types = params.get('dataType', [1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13])
        filter_params = params.get('filter', {})

        # if 'id' in params and params['id']:
        #     params['targetId'] = params['id']
        # 统一将 id / targetId 转换为字符串
        if 'id' in params and params['id'] is not None:
            params['id'] = str(params['id'])
        if 'targetId' in params and params['targetId'] is not None:
            params['targetId'] = str(params['targetId'])
        current_data_type = params.get('currentDataType')
        all_items = []
        print(11111111)

        # 目标知识数据（DataType 11）filter字段：targetModelName、targetModelType、targetModelRank、boardNo、createDate_
        if 11 in data_types:
            if current_data_type is not None and current_data_type != 10:
                return jsonify({"code": 400, "message": "currentDataType mismatch..."}), 400

            knowledge_result = query_target_knowledge_internal(params, _internal_call=True)
            if knowledge_result['code'] == 200:
                items_to_process = knowledge_result['data']['items']
                filters = filter_params or {}
                filtered_items = []
                for item in items_to_process:
                    keep = True
                    # 1️⃣ createDate_ 时间过滤
                    date_range = filters.get('createDate_')
                    if keep and date_range and isinstance(date_range, list) and len(date_range) == 2 and all(
                            date_range):
                        try:
                            start_filter = datetime.fromisoformat(date_range[0])
                            end_filter = datetime.fromisoformat(date_range[1])
                            create_time_str = item.get('createTime')
                            create_time_dt = datetime.fromisoformat(create_time_str) if create_time_str else None
                            if create_time_dt:
                                keep = keep and (start_filter <= create_time_dt <= end_filter)
                            else:
                                keep = False
                        except Exception:
                            keep = False
                    # 2️⃣ 精确匹配字段 boardNo
                    board_no_filter = filters.get('boardNo')
                    if keep and board_no_filter not in [None, '']:
                        if item.get('boardNo') != board_no_filter:
                            keep = False
                    # 3️⃣ 模糊匹配字段 targetModelName、targetModelType、targetModelRank
                    for key in ['targetModelName', 'targetModelType', 'targetModelRank']:
                        filter_val = filters.get(key)
                        if keep and filter_val not in [None, '']:
                            value = item.get(key, '')
                            if filter_val not in value:
                                keep = False
                    # 4️⃣ 符合条件加入结果列表
                    if keep:
                        filtered_items.append(item)
                all_items.extend(filtered_items)

        # 测绘产品数据（DataType 1）filter字段：satelliteId（精确）、sensorId（精确）、productName（模糊）、graphName（模糊）、imageDate_（时间区间）
        if 1 in data_types:
            if current_data_type is not None and current_data_type != 10:
                return jsonify({"code": 400, "message": "currentDataType mismatch..."}), 400
            sur_production_result = query_fdl_sur_production_internal(params, _internal_call=True)
            if sur_production_result['code'] == 200:
                items_to_process = sur_production_result['data']['items']
                filters = filter_params or {}
                filtered_items = []

                for item in items_to_process:
                    keep = True
                    # 过滤字段名称和返回字段名称可能存在不一致，将过滤键名映射到实际的字段名
                    field_mapping = {
                        'satelliteId': 'satelliteId',
                        'sensorId': 'sensorId',
                        'productName': 'productName',
                        'graphName': 'graphName'
                    }
                    # 1️⃣ 时间区间过滤 imageDate
                    date_range = filters.get('imageDate_')
                    if keep and date_range and isinstance(date_range, list) and len(date_range) == 2 and all(
                            date_range):
                        try:
                            start_filter = datetime.fromisoformat(date_range[0])
                            end_filter = datetime.fromisoformat(date_range[1])
                            date_str = item.get('imageStartDate')
                            date_dt = datetime.fromisoformat(date_str) if date_str else None
                            if date_dt:
                                keep = keep and (start_filter <= date_dt <= end_filter)
                            else:
                                keep = False
                        except Exception:
                            keep = False
                    # 2️⃣ 精确匹配 satelliteId 和 sensorId
                    for key in ['satelliteId', 'sensorId']:
                        filter_val = filters.get(key)
                        if keep and filter_val not in [None, '']:
                            return_field = field_mapping.get(key, key)
                            # print("测试",key, filter_val, item.get(key))
                            if item.get(return_field) != filter_val:
                                keep = False
                    # 3️⃣ 模糊匹配 productName 和 graphName
                    for key in ['productName', 'graphName']:
                        filter_val = filters.get(key)
                        if keep and filter_val not in [None, '']:
                            return_field = field_mapping.get(key, key) # 第一个key为查找键，第二个key为默认键，如果第一个没有找到映射，则默认用key
                            value = item.get(return_field, '')
                            if filter_val not in value:
                                keep = False
                    # 4️⃣ 符合条件加入结果列表
                    if keep:
                        filtered_items.append(item)

                all_items.extend(filtered_items)

        # 观测需求（采集单）数据（DataType 2）
        if 2 in data_types:
            if current_data_type is not None and current_data_type != 10:
                return jsonify({"code": 400, "message": "currentDataType mismatch..."}), 400
            cf_result = query_ods_msg_cf_internal(params, _internal_call=True)
            if cf_result['code'] == 200:
                items_to_process = cf_result['data']['items']
                if 'Date_' in filter_params and len(filter_params['Date_']) >= 2:
                    start_filter = datetime.fromisoformat(filter_params['Date_'][0])
                    end_filter = datetime.fromisoformat(filter_params['Date_'][1])
                    for item in items_to_process:
                        data_date_str = item.get('gatherStartTime')
                        if data_date_str:
                            try:
                                data_date_dt = datetime.fromisoformat(data_date_str)
                                if start_filter <= data_date_dt <= end_filter:
                                    all_items.append(item)
                            except ValueError:
                                continue
                else:
                    all_items.extend(items_to_process)

        # 站计划数据（DataType 3）
        if 3 in data_types:
            if current_data_type is not None and current_data_type != 10:
                return jsonify({"code": 400, "message": "currentDataType mismatch..."}), 400
            st_plan_result = query_ods_msg_st_plan_internal(params, _internal_call=True)
            if st_plan_result['code'] == 200:
                items_to_process = st_plan_result['data']['items']
                if 'Date_' in filter_params and len(filter_params['Date_']) >= 2:
                    start_filter = datetime.fromisoformat(filter_params['Date_'][0])
                    end_filter = datetime.fromisoformat(filter_params['Date_'][1])
                    for item in items_to_process:
                        data_date_str = item.get('captureStartTime')
                        if data_date_str:
                            try:
                                data_date_dt = datetime.fromisoformat(data_date_str)
                                if start_filter <= data_date_dt <= end_filter:
                                    all_items.append(item)
                            except ValueError:
                                continue
                else:
                    all_items.extend(items_to_process)

        # 卫星计划数据（DataType 4）
        if 4 in data_types:
            if current_data_type is not None and current_data_type != 10:
                return jsonify({"code": 400, "message": "currentDataType mismatch..."}), 400
            sl_plan_result = query_ods_msg_sl_plan_internal(params, _internal_call=True)
            if sl_plan_result['code'] == 200:
                items_to_process = sl_plan_result['data']['items']
                if 'Date_' in filter_params and len(filter_params['Date_']) >= 2:
                    start_filter = safe_parse_datetime(filter_params['Date_'][0])
                    end_filter = safe_parse_datetime(filter_params['Date_'][1])
                    for item in items_to_process:
                        data_date_dt = safe_parse_datetime(item.get('imageStartTime'))
                        if data_date_dt and start_filter <= data_date_dt <= end_filter:
                            all_items.append(item)
                else:
                    all_items.extend(items_to_process)


        # 信息文本数据（DataType 5）
        if 5 in data_types:
            if current_data_type is not None and current_data_type != 10:
                return jsonify({"code": 400, "message": "currentDataType mismatch..."}), 400
            text_info_result = query_ods_text_info_internal(params, _internal_call=True)
            if text_info_result['code'] == 200:
                items_to_process = text_info_result['data']['items']
                if 'Date_' in filter_params and len(filter_params['Date_']) >= 2:
                    start_filter = datetime.fromisoformat(filter_params['Date_'][0])
                    end_filter = datetime.fromisoformat(filter_params['Date_'][1])
                    for item in items_to_process:
                        create_time_str = item.get('createTime')
                        if create_time_str:
                            try:
                                create_time_dt = datetime.fromisoformat(create_time_str)
                                if start_filter <= create_time_dt <= end_filter:
                                    all_items.append(item)
                            except ValueError:
                                continue
                else:
                    all_items.extend(items_to_process)

        # 网络开源数据（DataType 6）
        if 6 in data_types:
            print(1111111)
            if current_data_type is not None and current_data_type != 10:
                return jsonify({"code": 400, "message": "currentDataType mismatch..."}), 400
            web_crawled_result = query_fdl_web_crawled_internal(params, _internal_call=True)
            if web_crawled_result['code'] == 200:
                web_items = web_crawled_result['data']['items']
                filters = filter_params or {} # 前端传来的filter可为空
                filtered_items = []
                for item in web_items:
                    keep = True # keep=true表示假设这条记录可以保留
                    # 过滤字段名称和返回字段名称可能存在不一致，将过滤键名映射到实际的字段名
                    field_mapping = {
                        'title': 'title',
                        'abstract': 'abstract',
                        'keywords': 'keywords',
                        'targetName': 'targetName'
                    }
                    # 1️⃣ newsDate_ 时间区间过滤
                    news_date_range = filters.get('newsDate_')
                    if keep and news_date_range and isinstance(news_date_range, list) and len(news_date_range) == 2 and all(news_date_range):
                        news_date = item.get('newsDate')
                        if news_date:
                            try:
                                start_dt = datetime.fromisoformat(news_date_range[0])
                                end_dt = datetime.fromisoformat(news_date_range[1])
                                news_date_dt = datetime.fromisoformat(news_date)
                                keep = keep and (start_dt <= news_date_dt <= end_dt)
                            except Exception:
                                keep = False
                        else:
                            keep = False
                    # 2️⃣ 模糊匹配字段（title、abstract、keywords、targetName）
                    for key in ['title', 'abstract', 'keywords', 'targetName']:
                        filter_val = filters.get(key)
                        if keep and filter_val:
                            return_field = field_mapping.get(key, key)
                            value = item.get(return_field)
                            if value: # 只有 filter_val 非空才匹配
                                if filter_val.lower() not in value.lower():
                                    keep = False
                            else:
                                # item 字段为空，但 filter_val 有值，则不匹配
                                keep = False
                    # 3️⃣ 如果符合条件，加入结果列表
                    if keep:
                        filtered_items.append(item)
                # 返回过滤后的列表，如果 filters 为空，则返回所有
                all_items.extend(filtered_items if filters else web_items)

        # EO影像数据（DataType 7）
        # if 7 in data_types:
        if 7 in data_types or 20 in data_types:
            print(222)
            if current_data_type is not None and current_data_type != 10:
                return jsonify({"code": 400, "message": "currentDataType mismatch"}), 400
            # ✅ 修改点: 调用子函数时增加 _internal_call=True
            eo_images_result = query_eo_images_internal(params, _internal_call=True)
            if eo_images_result['code'] == 200:
                eo_images_items = eo_images_result['data']['items']
                filters = filter_params or {}  # 前端传来的 filter，可为空
                filtered_items = []

                for item in eo_images_items:
                    keep = True
                    # 过滤字段名称和返回字段名称可能存在不一致，将过滤键名映射到实际的字段名
                    field_mapping = {
                        'productLevel': 'productLevel',
                        'satelliteId': 'satelliteId',
                        'productType': 'productType',
                        'sensorId': 'sensorId'
                    }
                    # 1️⃣ 时间区间过滤
                    image_date_range = filters.get('imageDate_')
                    if keep and image_date_range and isinstance(image_date_range, list) and len(
                            image_date_range) == 2 and all(image_date_range):
                        try:
                            start_filter = datetime.fromisoformat(image_date_range[0])
                            end_filter = datetime.fromisoformat(image_date_range[1])
                            image_start_str = item.get('imageStartDate')
                            image_end_str = item.get('imageEndDate')
                            in_range = False
                            try:
                                if image_start_str and start_filter <= datetime.fromisoformat(
                                        image_start_str) <= end_filter:
                                    in_range = True
                                if not in_range and image_end_str and start_filter <= datetime.fromisoformat(
                                        image_end_str) <= end_filter:
                                    in_range = True
                            except (ValueError, TypeError):
                                in_range = False
                            keep = keep and in_range
                        except (ValueError, TypeError):
                            keep = False

                    # 2️⃣ 精确匹配字段
                    for key in ['productLevel', 'satelliteId', 'productType', 'sensorId']:
                        filter_val = filters.get(key)
                        if keep and filter_val not in [None, '', ' ']:
                            return_field = field_mapping.get(key, key)
                            value = item.get(return_field)
                            if value != filter_val:
                                keep = False

                    # 3️⃣ 符合条件加入结果列表
                    if keep:
                        filtered_items.append(item)

                # 返回过滤后的结果，如果 filters 为空，则返回全部
                all_items.extend(filtered_items if filters else eo_images_items)

        # 目标样本数据（ods_rs_target_sample_image DataType 12） sampleImageId、auditStatus、auditor（模糊）、coveringSituation（模糊）、auditDate
        if 12 in data_types:
            sample_result = query_target_sample_images_internal(params, _internal_call=True)
            # if sample_result['code'] == 200:
            #     items_to_process = sample_result['data']['items']
            #     if 'auditDate_' in filter_params and len(filter_params['auditDate_']) >= 2:
            #         start_filter = datetime.fromisoformat(filter_params['auditDate_'][0])
            #         end_filter = datetime.fromisoformat(filter_params['auditDate_'][1])
            #         for item in items_to_process:
            #             sample_time_str = item.get('sampleTime')
            #             if sample_time_str:
            #                 try:
            #                     sample_time_dt = datetime.fromisoformat(sample_time_str)
            #                     if start_filter <= sample_time_dt <= end_filter:
            #                         all_items.append(item)
            #                 except ValueError:
            #                     continue
            #     else:
            #         all_items.extend(items_to_process)
            if sample_result['code'] == 200:
                items_to_process = sample_result['data']['items']
                filters = filter_params or {}
                filtered_items = []
                for item in items_to_process:
                    keep = True
                    # 过滤字段名称和返回字段名称可能存在不一致，将过滤键名映射到实际的字段名
                    field_mapping = {
                        'sampleImageId': 'sampleId',
                        'auditStatus': 'auditStatus',
                        'auditor': 'auditor',
                        'coveringSituation': 'coveringSituation'
                    }
                    # 1️⃣ 时间区间过滤
                    audit_date_range = filters.get('auditDate_')
                    if keep and audit_date_range and isinstance(audit_date_range, list) and len(
                            audit_date_range) == 2 and all(audit_date_range):
                        try:
                            start_filter = datetime.fromisoformat(audit_date_range[0])
                            end_filter = datetime.fromisoformat(audit_date_range[1])
                            sample_time_str = item.get('sampleTime')
                            if sample_time_str:
                                sample_time_dt = datetime.fromisoformat(sample_time_str)
                                if not (start_filter <= sample_time_dt <= end_filter):
                                    keep = False
                            else:
                                keep = False
                        except (ValueError, TypeError):
                            keep = False
                    # 2️⃣ 精确匹配字段
                    for key in ['sampleImageId', 'auditStatus']:
                        filter_val = filters.get(key)
                        return_field = field_mapping.get(key, key)
                        if keep and filter_val not in [None, '', ' ']:
                            value = item.get(return_field)
                            if value != filter_val and str(value) != str(filter_val): # 有可能出现int和str匹配的情况
                                keep = False
                    # 3️⃣ 模糊匹配字段
                    for key in ['auditor', 'coveringSituation']:
                        filter_val = filters.get(key)
                        return_field = field_mapping.get(key, key)
                        if keep and filter_val not in [None, '', ' ']:
                            value = item.get(return_field, '')
                            if filter_val not in value:
                                keep = False
                    # 4️⃣ 符合条件加入结果
                    if keep:
                        filtered_items.append(item)

                all_items.extend(filtered_items if filters else items_to_process)

        # 产品信息数据（DataType 8和9）
        if 8 in data_types or 9 in data_types:
            product_data_types = [dt for dt in [8, 9] if dt in data_types]
            if product_data_types:
                original_data_types = params.get('dataType', [])
                params['dataType'] = product_data_types
                product_result = query_target_product_information_internal(params, _internal_call=True)
                params['dataType'] = original_data_types
                # if product_result['code'] == 200:
                #     items_to_process = product_result['data']['items']
                #     if 'imageDate_' in filter_params and len(filter_params['imageDate_']) >= 2:
                #         start_filter = datetime.fromisoformat(filter_params['imageDate_'][0])
                #         end_filter = datetime.fromisoformat(filter_params['imageDate_'][1])
                #         for item in items_to_process:
                #             imageStartDate_str = item.get('imageStartDate')
                #             if imageStartDate_str:
                #                 try:
                #                     imageStartDate_dt = datetime.fromisoformat(imageStartDate_str)
                #                     if start_filter <= imageStartDate_dt <= end_filter:
                #                         all_items.append(item)
                #                 except ValueError:
                #                     continue
                #     else:
                #         all_items.extend(items_to_process)
                if product_result['code'] == 200:
                    product_items = product_result['data']['items']
                    filters = filter_params or {}
                    filtered_items = []
                    for item in product_items:
                        keep = True
                        field_mapping = {
                            'satelliteId': 'satelliteId',
                            'productId': 'productId',
                            'sensorId': 'sensorId',
                            'targetType': 'targetType'
                        }
                        # 1️⃣ imageDate_ 时间过滤（使用 imageStartDate 字段）
                        image_date_range = filters.get('imageDate_')
                        if keep and image_date_range and isinstance(image_date_range, list) and len(
                                image_date_range) == 2 and all(image_date_range):
                            try:
                                start_filter = datetime.fromisoformat(image_date_range[0])
                                end_filter = datetime.fromisoformat(image_date_range[1])
                                image_start = item.get('imageStartDate')
                                image_start_dt = datetime.fromisoformat(image_start) if image_start else None

                                if image_start_dt:
                                    keep = keep and (start_filter <= image_start_dt <= end_filter)
                            except Exception:
                                keep = False
                        # 2️⃣ 精确匹配字段（satelliteId、productId、sensorId）
                        for key in ['satelliteId', 'productId', 'sensorId']:
                            filter_val = filters.get(key)
                            if keep and filter_val not in [None, '', ' ']:
                                return_field = field_mapping.get(key, key)
                                value = item.get(return_field)
                                if value != filter_val:
                                    keep = False

                        # 3️⃣ targetType 模糊匹配
                        target_filter = filters.get('targetType')
                        if keep and target_filter not in [None, '', ' ']:
                            target_value = item.get('targetType', '')
                            if target_filter not in target_value:
                                keep = False
                        # 4️⃣ 符合条件加入结果列表
                        if keep:
                            filtered_items.append(item)
                    all_items.extend(filtered_items)
        # 事件关联数据（fdl_meta_event DataType 13） filter字段：eventName（模糊）、keyWords（模糊）、targetName（模糊）、description（模糊）、Date_（时间区间）
        if 13 in data_types:
            event_result = query_events_internal(params, _internal_call=True)

            if event_result['code'] == 200:
                items_to_process = event_result['data']['items']
                filters = filter_params or {}
                filtered_items = []
                for item in items_to_process:
                    keep = True
                    field_mapping = {
                        'eventName': 'eventName',
                        'keyWords': 'keyWords',
                        'targetName': 'targetName',
                        'description': 'description'
                    }
                    # 1️⃣ 时间区间过滤
                    date_range = filters.get('Date_')
                    if keep and date_range and isinstance(date_range, list) and len(date_range) == 2 and all(
                            date_range):
                        try:
                            start_filter = datetime.fromisoformat(date_range[0])
                            end_filter = datetime.fromisoformat(date_range[1])
                            event_start_str = item.get('startTime')
                            event_end_str = item.get('endTime')
                            event_in_range = False
                            try:
                                if event_start_str and start_filter <= datetime.fromisoformat(
                                        event_start_str) <= end_filter:
                                    event_in_range = True
                                if not event_in_range and event_end_str and start_filter <= datetime.fromisoformat(
                                        event_end_str) <= end_filter:
                                    event_in_range = True
                                keep = keep and event_in_range
                            except (ValueError, TypeError):
                                keep = False
                        except (ValueError, TypeError):
                            keep = False
                    # 2️⃣ 模糊匹配字段
                    for key in ['eventName', 'keyWords', 'targetName', 'description']:
                        filter_val = filters.get(key)
                        if keep and filter_val not in [None, '', ' ']:
                            return_field = field_mapping.get(key, key)
                            value = item.get(return_field, '')
                            if filter_val not in value:
                                keep = False
                    # 3️⃣ 符合条件加入结果
                    if keep:
                        filtered_items.append(item)

                all_items.extend(filtered_items if filters else items_to_process)
        # 最终分页
        page_no = params['control'].get('pageNo')
        page = page_no if page_no is not None else params['control'].get('page', 1)
        page_size = params['control'].get('pageSize', 5)

        total_count = len(all_items)
        start_index = (page - 1) * page_size
        end_index = start_index + page_size
        paginated_items = all_items[start_index:end_index]

        return jsonify({
            "data": {"items": paginated_items,
                     "pagination": {"total": total_count, "page": page, "pageSize": page_size}},
            "code": 200, "message": "success"
        })

    except Exception as e:
        print(f"目标关联ID查询内部错误: {e}")
        print(traceback.format_exc())
        return jsonify({"code": 500, "message": "Internal Server Error"}), 500


@ar_bp.route('/target-mobile-id-association', methods=['POST'])
def query_target_mobile_id_association():
    """根据移动目标ID进行关联查询并进行时间过滤筛选"""
    request_schema = TargetAssociationRequestSchema()
    try:
        params = request_schema.load(request.get_json())

    except ValidationError as err:
        return jsonify({"code": 400, "message": "参数校验失败", "errors": err.messages}), 400
    except Exception:
        return jsonify({"code": 400, "message": "请求体必须是JSON格式"}), 400

    try:
        print(11111)
        data_types = params.get('dataType', [5, 6, 7, 8, 9, 10, 12, 13, 14, 16, 17])
        filter_params = params.get('filter', {})

        # if 'id' in params and params['id']:
        #     params['targetId'] = params['id']
        if 'id' in params and params['id'] is not None:
            params['id'] = str(params['id'])
        if 'targetId' in params and params['targetId'] is not None:
            params['targetId'] = str(params['targetId'])

        current_data_type = params.get('currentDataType')
        page_no = params['control'].get('pageNo')
        page = page_no if page_no is not None else params['control'].get('page', 1)
        page_size = params['control'].get('pageSize', 5)

        all_items = []

        # 文本信息数据（DataType 5）
        if 5 in data_types:
            # ✅ 修改点: 调用子函数时增加 _internal_call=True
            text_info_result = query_ods_text_info_internal(params, target_type='mobile', _internal_call=True)
            if text_info_result['code'] == 200:
                text_items = text_info_result['data']['items']
                if 'Date_' in filter_params and len(filter_params['Date_']) >= 2:
                    try:
                        start_filter = datetime.fromisoformat(filter_params['Date_'][0])
                        end_filter = datetime.fromisoformat(filter_params['Date_'][1])
                        for item in text_items:
                            create_time = item.get('createTime')
                            if create_time:
                                try:
                                    create_dt = datetime.fromisoformat(create_time)
                                    if start_filter <= create_dt <= end_filter:
                                        item['dataType'] = 5
                                        item['dataTypeName'] = "移动目标信息文本数据"
                                        all_items.append(item)
                                except (ValueError, TypeError):
                                    continue
                    except (ValueError, TypeError):
                        for item in text_items:
                            item['dataType'] = 5
                            item['dataTypeName'] = "移动目标信息文本数据"
                            all_items.append(item)
                else:
                    for item in text_items:
                        item['dataType'] = 5
                        item['dataTypeName'] = "移动目标信息文本数据"
                        all_items.append(item)

        # 网络爬取数据（DataType 6）
        if 6 in data_types:
            # ✅ 修改点: 调用子函数时增加 _internal_call=True
            web_crawled_result = query_fdl_web_crawled_internal(params, target_type='mobile', _internal_call=True)
            # if web_crawled_result['code'] == 200:
            #     web_items = web_crawled_result['data']['items']
            #     if 'Date_' in filter_params and len(filter_params['Date_']) >= 2:
            #         try:
            #             start_filter = datetime.fromisoformat(filter_params['Date_'][0])
            #             end_filter = datetime.fromisoformat(filter_params['Date_'][1])
            #             for item in web_items:
            #                 news_date = item.get('newsDate')
            #                 if news_date:
            #                     try:
            #                         news_date_dt = datetime.fromisoformat(news_date)
            #                         if start_filter <= news_date_dt <= end_filter:
            #                             item['dataType'] = 6
            #                             item['dataTypeName'] = "移动目标网络开源数据"
            #                             all_items.append(item)
            #                     except (ValueError, TypeError):
            #                         continue
            #         except (ValueError, TypeError):
            #             for item in web_items:
            #                 item['dataType'] = 6
            #                 item['dataTypeName'] = "移动目标网络开源数据"
            #                 all_items.append(item)
            #     else:
            #         for item in web_items:
            #             item['dataType'] = 6
            #             item['dataTypeName'] = "移动目标网络开源数据"
            #             all_items.append(item)
            if web_crawled_result['code'] == 200:
                web_items = web_crawled_result['data']['items']
                filters = filter_params or {} # 前端传来的filter可为空
                filtered_items = []
                for item in web_items:
                    keep = True # keep=true表示假设这条记录可以保留
                    # 过滤字段名称和返回字段名称可能存在不一致，将过滤键名映射到实际的字段名
                    field_mapping = {
                        'title': 'title',
                        'abstract': 'abstract',
                        'keywords': 'keywords',
                        'targetName': 'TargetName'
                    }
                    # 1️⃣ newsDate_ 时间区间过滤
                    news_date_range = filters.get('newsDate_')
                    if keep and news_date_range and isinstance(news_date_range, list) and len(news_date_range) == 2 and all(news_date_range):
                        news_date = item.get('newsDate')
                        if news_date:
                            try:
                                start_dt = datetime.fromisoformat(news_date_range[0])
                                end_dt = datetime.fromisoformat(news_date_range[1])
                                news_date_dt = datetime.fromisoformat(news_date)
                                keep = keep and (start_dt <= news_date_dt <= end_dt)
                            except Exception:
                                keep = False
                        else:
                            keep = False
                    # 2️⃣ 模糊匹配字段（title、abstract、keywords、targetName）
                    for key in ['title', 'abstract', 'keywords', 'targetName']:
                        filter_val = filters.get(key)
                        if keep and filter_val not in [None, '', ' ']:
                            return_field = field_mapping.get(key, key)
                            value = item.get(return_field)
                            if value: # 只有 filter_val 非空才匹配
                                if filter_val.lower() not in value.lower():
                                    keep = False
                            else:
                                # item 字段为空，但 filter_val 有值，则不匹配
                                keep = False
                    # 3️⃣ 如果符合条件，加入结果列表
                    if keep:
                        item['dataType'] = 6
                        item['dataTypeName'] = "移动目标-网页开源数据"
                        filtered_items.append(item)
                # 返回过滤后的列表，如果 filters 为空，则返回所有
                all_items.extend(filtered_items if filters else web_items)

        # if 7 in data_types:
        #     print(11111)
        #     if current_data_type is not None and current_data_type != 11:
        #         return jsonify({"code": 400, "message": "currentDataType mismatch"}), 400
        #     # ✅ 修改点: 调用子函数时增加 _internal_call=True
        #     eo_images_result = query_eo_images_internal(params, target_type='mobile', _internal_call=True)
        #
        #     if eo_images_result['code'] == 200:
        #         eo_images_items = eo_images_result['data']['items']
        #         filters = filter_params or {}  # 前端传来的 filter，可为空
        #         filtered_items = []
        #
        #
        #         start_filter = end_filter = None
        #         if isinstance(filters.get('imageDate_'), list) and len(filters['imageDate_']) == 2:
        #             try:
        #                 start_filter = datetime.fromisoformat(filters['imageDate_'][0])
        #                 end_filter = datetime.fromisoformat(filters['imageDate_'][1])
        #             except (ValueError, TypeError):
        #                 start_filter = end_filter = None
        #
        #
        #         for item in eo_images_items:
        #             # 1) imageDate_ 时间过滤（如果传了范围）
        #             if start_filter and end_filter:
        #                 create_time_str = item.get('imageStartDate')
        #                 if not create_time_str:
        #                     # 没有时间字段的 item 直接跳过
        #                     continue
        #                 try:
        #                     create_dt = datetime.fromisoformat(create_time_str)
        #                 except (ValueError, TypeError):
        #                     # 无法解析则跳过该条
        #                     continue
        #                 if not (start_filter <= create_dt <= end_filter):
        #                     continue
        #
        #             # 2) productLevel 精确匹配（如果传了）
        #             if product_level_val is not None and product_level_val != '':
        #                 if item.get('productLevel') is None or str(item.get('productLevel')) != str(product_level_val):
        #                     continue
        #
        #             # 3) satelliteId 精确匹配（如果传了）
        #             if satellite_id_val is not None and satellite_id_val != '':
        #                 if item.get('satelliteId') is None or str(item.get('satelliteId')) != str(satellite_id_val):
        #                     continue
        #
        #             # 4) productType 精确匹配（如果传了）
        #             if product_type_val is not None and product_type_val != '':
        #                 if item.get('productType') is None or str(item.get('productType')) != str(product_type_val):
        #                     continue
        #
        #             # 5) sensorId 精确匹配（如果传了）
        #             if sensor_id_val is not None and sensor_id_val != '':
        #                 if item.get('sensorId') is None or str(item.get('sensorId')) != str(sensor_id_val):
        #                     continue
        #
        #             # 全部检查通过，加入结果
        #             filtered_items.append(item)
        #
        #         # 返回过滤后的结果，如果 filters 为空，则返回全部
        #         all_items.extend(filtered_items if filters else eo_images_items)
        # EO影像数据（DataType 7）
        # if 7 in data_types:
        if 7 in data_types or 20 in data_types:
            if current_data_type is not None and current_data_type != 11:
                return jsonify({"code": 400, "message": "currentDataType mismatch"}), 400
            # ✅ 修改点: 调用子函数时增加 _internal_call=True
            eo_images_result = query_eo_images_internal(params, target_type='mobile', _internal_call=True)
            if eo_images_result['code'] == 200:
                eo_images_items = eo_images_result['data']['items']
                filters = filter_params or {}  # 前端传来的 filter，可为空
                filtered_items = []

                for item in eo_images_items:
                    keep = True
                    # 过滤字段名称和返回字段名称可能存在不一致，将过滤键名映射到实际的字段名

                    # 1️⃣ 时间区间过滤
                    image_date_range = filters.get('imageDate_')
                    if keep and image_date_range and isinstance(image_date_range, list) and len(
                            image_date_range) == 2 and all(image_date_range):
                        try:
                            start_filter = datetime.fromisoformat(image_date_range[0])
                            end_filter = datetime.fromisoformat(image_date_range[1])
                            image_start_str = item.get('imageStartDate')
                            image_end_str = item.get('imageEndDate')
                            in_range = False
                            try:
                                if image_start_str and start_filter <= datetime.fromisoformat(
                                        image_start_str) <= end_filter:
                                    in_range = True
                                if not in_range and image_end_str and start_filter <= datetime.fromisoformat(
                                        image_end_str) <= end_filter:
                                    in_range = True
                            except (ValueError, TypeError):
                                in_range = False
                            keep = keep and in_range
                        except (ValueError, TypeError):
                            keep = False

                    # 2️⃣ 模糊匹配过滤字段
                    fuzzy_fields = ['productLevel', 'satelliteId', 'productType', 'sensorId']
                    for field in fuzzy_fields:
                        if keep and filters.get(field):
                            filter_val = str(filters[field]).lower().strip()
                            item_val = str(item.get(field, '')).lower()
                            if filter_val not in item_val:  # 模糊匹配判断
                                keep = False
                                break
                    # 3️⃣ 符合条件加入结果列表
                    if keep:
                        filtered_items.append(item)
                # 返回过滤后的结果，如果 filters 为空，则返回全部
                all_items.extend(filtered_items if filters else eo_images_items)

        if 10 in data_types:
            # ✅ 修改点: 调用子函数时增加 _internal_call=True
            fixed_target_result = query_target_fixed_targets_internal(params, target_type='mobile', _internal_call=True)

            if fixed_target_result['code'] == 200:
                fixed_items = fixed_target_result['data']['items']
                filters = filter_params or {}
                filtered_items = []

                for item in fixed_items:
                    keep = True
                    field_mapping = {
                        'fixedTargetCode': 'fixedTargetCode',
                        'fixedTargetName': 'fixedTargetName',
                        'source': 'source',
                        'fixedType': 'targetType'
                    }
                    # 1️⃣ 时间区间过滤
                    date_range = filters.get('editDate_')
                    if keep and date_range and isinstance(date_range, list) and len(date_range) == 2 and all(
                            date_range):
                        try:
                            start_filter = datetime.fromisoformat(date_range[0])
                            end_filter = datetime.fromisoformat(date_range[1])
                            edit_date_str = item.get('editDate') or item.get('lastUpdateTime')
                            if edit_date_str:
                                edit_date_dt = datetime.fromisoformat(edit_date_str)
                                keep = keep and (start_filter <= edit_date_dt <= end_filter)
                            else:
                                keep = False
                        except (ValueError, TypeError):
                            keep = False

                    # 2️⃣ 精确匹配字段
                    fixed_type_filter = filters.get('fixedType')
                    if keep and fixed_type_filter not in [None, '', ' ']:
                        return_field = field_mapping.get('fixedType', 'fixedType')
                        if item.get(return_field) != fixed_type_filter:
                            keep = False

                    # 3️⃣ 模糊匹配字段
                    for key in ['fixedTargetCode', 'fixedTargetName', 'source']:
                        filter_val = filters.get(key)
                        if keep and filter_val not in [None, '', ' ']:
                            return_field = field_mapping.get(key, key)
                            value = item.get(return_field, '')
                            if filter_val not in value:
                                keep = False

                    # 4️⃣ 符合条件加入结果
                    if keep:
                        filtered_items.append(item)

                all_items.extend(filtered_items if filters else fixed_items)

        # 目标样本数据 (DataType 12)
        if 12 in data_types:
            # ✅ 修改点: 调用子函数时增加 _internal_call=True
            sample_result = query_target_sample_images_internal(params, is_mobile=True, _internal_call=True)
            # if sample_result['code'] == 200:
            #     sample_items = sample_result['data']['items']
            #     if 'auditDate_' in filter_params and len(filter_params['auditDate_']) >= 2:
            #         try:
            #             start_filter = datetime.fromisoformat(filter_params['auditDate_'][0])
            #             end_filter = datetime.fromisoformat(filter_params['auditDate_'][1])
            #             for item in sample_items:
            #                 sample_time = item.get('sampleTime')
            #                 if sample_time:
            #                     try:
            #                         sample_time_dt = datetime.fromisoformat(sample_time)
            #                         if start_filter <= sample_time_dt <= end_filter:
            #                             item['dataType'] = 12
            #                             item['dataTypeName'] = "移动目标样本数据"
            #                             all_items.append(item)
            #                     except (ValueError, TypeError):
            #                         continue
            #         except (ValueError, TypeError):
            #             for item in sample_items:
            #                 item['dataType'] = 12
            #                 item['dataTypeName'] = "移动目标样本数据"
            #                 all_items.append(item)
            #     else:
            #         for item in sample_items:
            #             item['dataType'] = 12
            #             item['dataTypeName'] = "移动目标样本数据"
            #             all_items.append(item)
            if sample_result['code'] == 200:
                items_to_process = sample_result['data']['items']
                filters = filter_params or {}
                filtered_items = []
                for item in items_to_process:
                    keep = True
                    field_mapping = {
                        'sampleImageId': 'sampleId',
                        'auditStatus': 'auditStatus',
                        'auditor': 'auditor',
                        'coveringSituation': 'coveringSituation'
                    }
                    # 1️⃣ 时间区间过滤
                    audit_date_range = filters.get('auditDate_')
                    if keep and audit_date_range and isinstance(audit_date_range, list) and len(
                            audit_date_range) == 2 and all(audit_date_range):
                        try:
                            start_filter = datetime.fromisoformat(audit_date_range[0])
                            end_filter = datetime.fromisoformat(audit_date_range[1])
                            sample_time_str = item.get('sampleTime')
                            if sample_time_str:
                                sample_time_dt = datetime.fromisoformat(sample_time_str)
                                if not (start_filter <= sample_time_dt <= end_filter):
                                    keep = False
                            else:
                                keep = False
                        except (ValueError, TypeError):
                            keep = False
                    # 2️⃣ 精确匹配字段
                    for key in ['sampleImageId', 'auditStatus']:
                        filter_val = filters.get(key)
                        return_field = field_mapping.get(key, key)
                        if keep and filter_val not in [None, '', ' ']:
                            value = item.get(return_field)
                            if value != filter_val:
                                keep = False
                    # 3️⃣ 模糊匹配字段
                    for key in ['auditor', 'coveringSituation']:
                        filter_val = filters.get(key)
                        return_field = field_mapping.get(key, key)
                        if keep and filter_val not in [None, '', ' ']:
                            value = item.get(return_field, '')
                            if filter_val not in value:
                                keep = False
                    # 4️⃣ 符合条件加入结果
                    if keep:
                        filtered_items.append(item)

                all_items.extend(filtered_items if filters else items_to_process)

        # 产品信息数据（DataType 8和9）
        if 8 in data_types or 9 in data_types:
            product_data_types = [dt for dt in [8, 9] if dt in data_types]
            if product_data_types:
                original_data_types = params.get('dataType', [])
                params['dataType'] = product_data_types
                # ✅ 修改点: 调用子函数时增加 _internal_call=True
                product_result = query_target_product_information_internal(params, target_type='mobile',
                                                                           _internal_call=True)
                params['dataType'] = original_data_types
                # if product_result['code'] == 200:
                #     product_items = product_result['data']['items']
                #     if 'imageDate_' in filter_params and len(filter_params['imageDate_']) >= 2:
                #         try:
                #             start_filter = datetime.fromisoformat(filter_params['imageDate_'][0])
                #             end_filter = datetime.fromisoformat(filter_params['imageDate_'][1])
                #             for item in product_items:
                #                 image_start = item.get('imageStartDate') or item.get('productionDate')
                #                 if image_start:
                #                     try:
                #                         image_start_dt = datetime.fromisoformat(image_start)
                #                         if start_filter <= image_start_dt <= end_filter:
                #                             item['dataType'] = item.get('dataType', 8)
                #                             item['dataTypeName'] = "移动目标产品信息数据"
                #                             all_items.append(item)
                #                     except (ValueError, TypeError):
                #                         continue
                #         except (ValueError, TypeError):
                #             for item in product_items:
                #                 item['dataType'] = item.get('dataType', 8)
                #                 item['dataTypeName'] = "移动目标产品信息数据"
                #                 all_items.append(item)
                #     else:
                #         for item in product_items:
                #             item['dataType'] = item.get('dataType', 8)
                #             item['dataTypeName'] = "移动目标产品信息数据"
                #             all_items.append(item)
                if product_result['code'] == 200:
                    product_items = product_result['data']['items']
                    filters = filter_params or {}
                    filtered_items = []
                    for item in product_items:
                        keep = True
                        field_mapping = {
                            'satelliteId': 'satelliteId',
                            'productId': 'productId',
                            'sensorId': 'sensorId',
                            'targetType': 'targetType'
                        }
                        # 1️⃣ imageDate_ 时间过滤（使用 imageStartDate 字段）
                        image_date_range = filters.get('imageDate_')
                        if keep and image_date_range and isinstance(image_date_range, list) and len(
                                image_date_range) == 2 and all(image_date_range):
                            try:
                                start_filter = datetime.fromisoformat(image_date_range[0])
                                end_filter = datetime.fromisoformat(image_date_range[1])
                                image_start = item.get('imageStartDate')
                                image_start_dt = datetime.fromisoformat(image_start) if image_start else None

                                if image_start_dt:
                                    keep = keep and (start_filter <= image_start_dt <= end_filter)
                            except Exception:
                                keep = False
                        # 2️⃣ 精确匹配字段（satelliteId、productId、sensorId）
                        for key in ['satelliteId', 'productId', 'sensorId']:
                            filter_val = filters.get(key)
                            if keep and filter_val not in [None, '', ' ']:
                                return_field = field_mapping.get(key, key)
                                value = item.get(return_field)
                                if value != filter_val:
                                    keep = False

                        # 3️⃣ targetType 模糊匹配
                        target_filter = filters.get('targetType')
                        if keep and target_filter not in [None, '', ' ']:
                            target_value = item.get('targetType', '')
                            if target_filter not in target_value:
                                keep = False
                        # 4️⃣ 符合条件加入结果列表
                        if keep:
                            item['dataTypeName'] = "移动目标产品信息数据"
                            filtered_items.append(item)
                    all_items.extend(filtered_items)
        # 事件关联数据（DataType 13）
        if 13 in data_types:
            event_result = query_events_internal(params, target_type='mobile', _internal_call=True)
            if event_result['code'] == 200:
                items_to_process = event_result['data']['items']
                filters = filter_params or {}
                filtered_items = []
                for item in items_to_process:
                    keep = True

                    # 1️⃣ 时间区间过滤
                    date_range = filters.get('Date_')
                    if keep and date_range and isinstance(date_range, list) and len(date_range) == 2 and all(
                            date_range):
                        try:
                            start_filter = datetime.fromisoformat(date_range[0])
                            end_filter = datetime.fromisoformat(date_range[1])
                            event_start_str = item.get('startTime')
                            event_end_str = item.get('endTime')
                            event_in_range = False
                            try:
                                if event_start_str and start_filter <= datetime.fromisoformat(
                                        event_start_str) <= end_filter:
                                    event_in_range = True
                                if not event_in_range and event_end_str and start_filter <= datetime.fromisoformat(
                                        event_end_str) <= end_filter:
                                    event_in_range = True
                                keep = keep and event_in_range
                            except (ValueError, TypeError):
                                keep = False
                        except (ValueError, TypeError):
                            keep = False
                    # 2️⃣ 模糊匹配字段
                    fuzzy_fields = ['eventName', 'keyWords', 'targetName', 'description']
                    for field in fuzzy_fields:
                        if keep and filters.get(field):
                            filter_val = str(filters[field]).lower().strip()
                            item_val = str(item.get(field, '')).lower()
                            if filter_val not in item_val:  # 模糊匹配判断
                                keep = False
                                break
                    # 3️⃣ 符合条件加入结果
                    if keep:
                        filtered_items.append(item)

                all_items.extend(filtered_items if filters else items_to_process)

        # if 13 in data_types:
        #     # ✅ 修改点: 调用子函数时增加 _internal_call=True
        #     event_result = query_events_internal(params, target_type='mobile', _internal_call=True)
        #     if event_result['code'] == 200:
        #         items_to_process = event_result['data']['items']
        #         filters = filter_params or {}
        #         filtered_items = []
        #         for item in items_to_process:
        #             keep = True
        #             field_mapping = {
        #                 'eventName': 'EventName',
        #                 'keyWords': 'KeyWords',
        #                 'targetName': 'TargetName',
        #                 'description': 'Description'
        #             }
        #
        #             # 1️⃣ 时间区间过滤
        #             date_range = filters.get('Date_')
        #             if keep and date_range and isinstance(date_range, list) and len(date_range) == 2 and all(
        #                     date_range):
        #                 try:
        #                     start_filter = datetime.fromisoformat(date_range[0])
        #                     end_filter = datetime.fromisoformat(date_range[1])
        #                     event_start_str = item.get('startTime')
        #                     event_end_str = item.get('endTime')
        #                     event_in_range = False
        #                     try:
        #                         if event_start_str and start_filter <= datetime.fromisoformat(
        #                                 event_start_str) <= end_filter:
        #                             event_in_range = True
        #                         if not event_in_range and event_end_str and start_filter <= datetime.fromisoformat(
        #                                 event_end_str) <= end_filter:
        #                             event_in_range = True
        #                         keep = keep and event_in_range
        #                     except (ValueError, TypeError):
        #                         keep = False
        #                 except (ValueError, TypeError):
        #                     keep = False
        #             # 2️⃣ 模糊匹配字段
        #             for key in ['eventName', 'keyWords', 'targetName', 'description']:
        #                 filter_val = filters.get(key)
        #                 if keep and filter_val not in [None, '', ' ']:
        #                     return_field = field_mapping.get(key, key)
        #                     value = item.get(return_field , '')
        #                     if filter_val not in value:
        #                         keep = False
        #             # 3️⃣ 符合条件加入结果
        #             if keep:
        #                 filtered_items.append(item)
        #
        #         all_items.extend(filtered_items if filters else items_to_process)

        # 区域目标数据 (DataType 16)
        if 16 in data_types:
            # ✅ 修改点: 调用子函数时增加 _internal_call=True
            area_target_result = query_fd_area_target_internal(params, target_type='mobile', _internal_call=True)
            if area_target_result['code'] == 200:
                area_items = area_target_result['data']['items']
                filters = filter_params or {}
                filtered_items = []

                for item in area_items:
                    keep = True
                    field_mapping = {
                        'areaType': 'areaType',
                        'region': 'region',
                        'areaCode': 'areaCode',
                        'areaName': 'areaName'
                    }
                    # 1️⃣ editDate_ 时间过滤
                    edit_date_range = filters.get('editDate_')
                    if keep and edit_date_range and isinstance(edit_date_range, list) and len(
                            edit_date_range) == 2 and all(edit_date_range):
                        try:
                            start_filter = datetime.fromisoformat(edit_date_range[0])
                            end_filter = datetime.fromisoformat(edit_date_range[1])
                            edit_date = item.get('editDate')
                            edit_date_dt = datetime.fromisoformat(edit_date) if edit_date else None
                            if edit_date_dt:
                                keep = keep and (start_filter <= edit_date_dt <= end_filter)
                        except Exception:
                            keep = False

                    # 2️⃣ 精确匹配字段 areaType、region
                    for key in ['areaType', 'region']:
                        filter_val = filters.get(key)
                        if keep and filter_val not in [None, '', ' ']:
                            return_field = field_mapping.get(key, key)
                            value = item.get(return_field)
                            if value != filter_val and str(value) != str(filter_val):
                                keep = False

                    # 3️⃣ 模糊匹配字段 areaCode、areaName
                    for key in ['areaCode', 'areaName']:
                        filter_val = filters.get(key)
                        if keep and filter_val not in [None, '', ' ']:
                            return_field = field_mapping.get(key, key)
                            value = item.get(return_field, '')
                            if filter_val not in value:
                                keep = False

                    # 4️⃣ 符合条件加入结果列表
                    if keep:
                        item['dataType'] = 16
                        item['dataTypeName'] = "移动目标重点区域目标数据"
                        filtered_items.append(item)

                all_items.extend(filtered_items)
        # AIS船舶数据（DataType 14）filter：mmsi（精确）、shipName（模糊）、shipType（模糊）、country（模糊）、insertDate_（时间区域）
        if 14 in data_types:
            # ✅ 修改点: 调用子函数时增加 _internal_call=True
            ais_result = query_ods_ais_ship_info_internal(params, target_type='mobile', _internal_call=True)

            if ais_result['code'] == 200:
                ais_items = ais_result['data']['items']
                filters = filter_params or {}
                filtered_items = []

                for item in ais_items:
                    keep = True
                    field_mapping = {
                        'mmsi': 'mmsi',
                        'shipName': 'shipName',
                        'shipType': 'shipType',
                        'country': 'country'
                    }
                    # 1️⃣ 时间区间过滤
                    date_range = filters.get('insertDate_')
                    if keep and date_range and isinstance(date_range, list) and len(date_range) == 2 and all(
                            date_range):
                        try:
                            start_filter = datetime.fromisoformat(date_range[0])
                            end_filter = datetime.fromisoformat(date_range[1])
                            insert_time_str = item.get('insertTime')
                            if insert_time_str:
                                insert_time_dt = datetime.fromisoformat(insert_time_str)
                                keep = keep and (start_filter <= insert_time_dt <= end_filter)
                            else:
                                keep = False
                        except (ValueError, TypeError):
                            keep = False

                    # 2️⃣ 精确匹配字段
                    mmsi_filter = filters.get('mmsi')
                    if keep and mmsi_filter not in [None, '', ' ']:
                        if item.get('mmsi') != mmsi_filter:
                            keep = False

                    # 3️⃣ 模糊匹配字段
                    for key in ['shipName', 'shipType', 'country']:
                        filter_val = filters.get(key)
                        return_field = field_mapping.get(key, key)
                        if keep and filter_val not in [None, '', ' ']:
                            value = item.get(return_field, '')
                            if filter_val not in value:
                                keep = False

                    # 4️⃣ 符合条件加入结果
                    if keep:
                        item['dataType'] = 14
                        item['dataTypeName'] = "AIS船舶数据"
                        filtered_items.append(item)

                all_items.extend(filtered_items if filters else ais_items)
        # MTI移动目标指示数据 (DataType 17)
        if 17 in data_types:
            # ✅ 修改点: 调用子函数时增加 _internal_call=True
            mti_result = query_ods_mti_info_internal(params, target_type='mobile', _internal_call=True)
            if mti_result['code'] == 200:
                mti_items = mti_result['data']['items']
                if 'insertDate_' in filter_params and len(filter_params['insertDate_']) >= 2:
                    try:
                        start_filter = datetime.fromisoformat(filter_params['insertDate_'][0])
                        end_filter = datetime.fromisoformat(filter_params['insertDate_'][1])
                        for item in mti_items:
                            insert_time = item.get('insertTime')
                            if insert_time:
                                try:
                                    insert_time_dt = datetime.fromisoformat(insert_time)
                                    if start_filter <= insert_time_dt <= end_filter:
                                        item['dataType'] = 17
                                        item['dataTypeName'] = "MTI移动目标指示数据"
                                        all_items.append(item)
                                except (ValueError, TypeError):
                                    continue
                    except (ValueError, TypeError):
                        for item in mti_items:
                            item['dataType'] = 17
                            item['dataTypeName'] = "MTI移动目标指示数据"
                            all_items.append(item)
                else:
                    for item in mti_items:
                        item['dataType'] = 17
                        item['dataTypeName'] = "MTI移动目标指示数据"
                        all_items.append(item)

        # ✅ 最终分页逻辑
        total_count = len(all_items)
        start_index = (page - 1) * page_size
        end_index = start_index + page_size
        paginated_items = all_items[start_index:end_index]

        return jsonify({
            "data": {
                "items": paginated_items,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        })

    except Exception as e:
        print(f"移动目标关联ID查询内部错误: {e}")
        print(traceback.format_exc())
        return jsonify({"code": 500, "message": "Internal Server Error"}), 500

@ar_bp.route('/target-area-id-association', methods=['POST'])
def query_target_area_id_association():
    """根据区域目标ID进行关联查询并进行时间过滤筛选"""
    request_schema = TargetAssociationRequestSchema()
    try:
        params = request_schema.load(request.get_json())
    except ValidationError as err:
        return jsonify({"code": 400, "message": "参数校验失败", "errors": err.messages}), 400
    except Exception:
        return jsonify({"code": 400, "message": "请求体必须是JSON格式"}), 400

    try:
        data_types = params.get('dataType', [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13])
        filter_params = params.get('filter', {})

        # if 'id' in params and params['id']:
        #     params['targetId'] = params['id']

        if 'id' in params and params['id'] is not None:
            params['id'] = str(params['id'])
        if 'targetId' in params and params['targetId'] is not None:
            params['targetId'] = str(params['targetId'])

        current_data_type = params.get('currentDataType')
        page_no = params['control'].get('pageNo')
        page = page_no if page_no is not None else params['control'].get('page', 1)
        page_size = params['control'].get('pageSize', 5)

        all_items = []

        # 测绘产品数据（DataType 1）
        if 1 in data_types:
            if current_data_type is not None and current_data_type != 16:
                return jsonify({"code": 400, "message": "currentDataType mismatch"}), 400

            sur_production_result = query_fdl_sur_production_internal(params, target_type='area', _internal_call=True)
            # if sur_production_result['code'] == 200:
            #     sur_items = sur_production_result['data']['items']
            #     if 'imageDate_' in filter_params and len(filter_params['imageDate_']) >= 2:
            #         try:
            #             start_filter = datetime.fromisoformat(filter_params['imageDate_'][0])
            #             end_filter = datetime.fromisoformat(filter_params['imageDate_'][1])
            #             for item in sur_items:
            #                 image_start_str = item.get('image_start_date')
            #                 image_end_str = item.get('image_end_date')
            #                 in_range = False
            #                 try:
            #                     if image_start_str and start_filter <= datetime.fromisoformat(
            #                             image_start_str) <= end_filter:
            #                         in_range = True
            #                     if not in_range and image_end_str and start_filter <= datetime.fromisoformat(
            #                             image_end_str) <= end_filter:
            #                         in_range = True
            #                 except (ValueError, TypeError):
            #                     continue
            #
            #                 if in_range:
            #                     item['dataType'] = 1
            #                     item['dataTypeName'] = "区域目标测绘产品数据"
            #                     all_items.append(item)
            #         except (ValueError, TypeError):
            #             for item in sur_items:
            #                 item['dataType'] = 1
            #                 item['dataTypeName'] = "区域目标测绘产品数据"
            #                 all_items.append(item)
            #     else:
            #         for item in sur_items:
            #             item['dataType'] = 1
            #             item['dataTypeName'] = "区域目标测绘产品数据"
            #             all_items.append(item)
            if sur_production_result['code'] == 200:
                items_to_process = sur_production_result['data']['items']
                filters = filter_params or {}
                filtered_items = []

                for item in items_to_process:
                    keep = True
                    field_mapping = {
                        'satelliteId': 'satelliteId',
                        'sensorId': 'satelliteId',
                        'productName': 'satelliteId',
                        'graphName': 'satelliteId'
                    }
                    # 1️⃣ 时间区间过滤 imageDate
                    date_range = filters.get('imageDate')
                    if keep and date_range and isinstance(date_range, list) and len(date_range) == 2 and all(
                            date_range):
                        try:
                            start_filter = datetime.fromisoformat(date_range[0])
                            end_filter = datetime.fromisoformat(date_range[1])
                            date_str = item.get('collectionStartTime')
                            date_dt = datetime.fromisoformat(date_str) if date_str else None
                            if date_dt:
                                keep = keep and (start_filter <= date_dt <= end_filter)
                            else:
                                keep = False
                        except Exception:
                            keep = False

                    # 2️⃣ 精确匹配 satelliteId 和 sensorId
                    for key in ['satelliteId', 'sensorId']:
                        filter_val = filters.get(key)
                        if keep and filter_val not in [None, '']:
                            return_field = field_mapping.get(key, key)
                            if item.get(return_field) != filter_val:
                                keep = False

                    # 3️⃣ 模糊匹配 productName 和 graphName
                    for key in ['productName', 'graphName']:
                        filter_val = filters.get(key)
                        if keep and filter_val not in [None, '']:
                            return_field = field_mapping.get(key, key)
                            value = item.get(return_field, '')
                            if filter_val not in value:
                                keep = False

                    # 4️⃣ 符合条件加入结果列表
                    if keep:
                        filtered_items.append(item)

                all_items.extend(filtered_items)

        # 观测需求数据（DataType 2）
        if 2 in data_types:
            if current_data_type is not None and current_data_type != 16:
                return jsonify({"code": 400, "message": "currentDataType mismatch"}), 400
            cf_result = query_ods_msg_cf_internal(params, target_type='area', _internal_call=True)
            if cf_result['code'] == 200:
                cf_items = cf_result['data']['items']
                if 'Date_' in filter_params and len(filter_params['Date_']) >= 2:
                    try:
                        start_filter = datetime.fromisoformat(filter_params['Date_'][0])
                        end_filter = datetime.fromisoformat(filter_params['Date_'][1])
                        for item in cf_items:
                            data_date = item.get('gatherStartTime')
                            if data_date:
                                try:
                                    if start_filter <= datetime.fromisoformat(data_date) <= end_filter:
                                        all_items.append(item)
                                except (ValueError, TypeError):
                                    continue
                    except (ValueError, TypeError):
                        for item in cf_items:

                            all_items.append(item)
                else:
                    for item in cf_items:

                        all_items.append(item)

        # 站计划数据（DataType 3）
        if 3 in data_types:
            if current_data_type is not None and current_data_type != 16:
                return jsonify({"code": 400, "message": "currentDataType mismatch"}), 400
            st_plan_result = query_ods_msg_st_plan_internal(params, target_type='area', _internal_call=True)
            if st_plan_result['code'] == 200:
                st_items = st_plan_result['data']['items']
                if 'Date_' in filter_params and len(filter_params['Date_']) >= 2:
                    try:
                        start_filter = datetime.fromisoformat(filter_params['Date_'][0])
                        end_filter = datetime.fromisoformat(filter_params['Date_'][1])
                        for item in st_items:
                            data_date = item.get('captureStartTime')
                            if data_date:
                                try:
                                    if start_filter <= datetime.fromisoformat(data_date) <= end_filter:
                                        all_items.append(item)
                                except (ValueError, TypeError):
                                    continue
                    except (ValueError, TypeError):
                        all_items.extend(st_items)
                else:
                    all_items.extend(st_items)

        # 卫星计划数据（DataType 4）
        if 4 in data_types:
            if current_data_type is not None and current_data_type != 16:
                return jsonify({"code": 400, "message": "currentDataType mismatch"}), 400
            sl_plan_result = query_ods_msg_sl_plan_internal(params, target_type='area', _internal_call=True)
            if sl_plan_result['code'] == 200:
                sl_items = sl_plan_result['data']['items']
                if 'Date_' in filter_params and len(filter_params['Date_']) >= 2:
                    try:
                        start_filter = datetime.fromisoformat(filter_params['Date_'][0])
                        end_filter = datetime.fromisoformat(filter_params['Date_'][1])
                        for item in sl_items:
                            data_date = item.get('imageStartTime')
                            if data_date:
                                try:
                                    if start_filter <= datetime.fromisoformat(data_date) <= end_filter:
                                        all_items.append(item)
                                except (ValueError, TypeError):
                                    continue
                    except (ValueError, TypeError):
                        all_items.extend(sl_items)
                else:
                    all_items.extend(sl_items)
        # 重点区域文本信息数据（DataType 5）
        if 5 in data_types:
            text_info_result = query_ods_text_info_internal(params, target_type='area', _internal_call=True)
            if text_info_result['code'] == 200:
                text_items = text_info_result['data']['items']
                if 'Date_' in filter_params and len(filter_params['Date_']) >= 2:
                    try:
                        start_filter = datetime.fromisoformat(filter_params['Date_'][0])
                        end_filter = datetime.fromisoformat(filter_params['Date_'][1])
                        for item in text_items:
                            create_time = item.get('createTime')
                            if create_time:
                                try:
                                    if start_filter <= datetime.fromisoformat(create_time) <= end_filter:

                                        all_items.append(item)
                                except (ValueError, TypeError):
                                    continue
                    except (ValueError, TypeError):
                        for item in text_items:

                            all_items.append(item)
                else:
                    for item in text_items:

                        all_items.append(item)

        # 网络爬取数据（DataType 6）
        if 6 in data_types:
            web_crawled_result = query_fdl_web_crawled_internal(params, target_type='area', _internal_call=True)
            # if web_crawled_result['code'] == 200:
            #     web_items = web_crawled_result['data']['items']
            #     if 'Date_' in filter_params and len(filter_params['Date_']) >= 2:
            #         try:
            #             start_filter = datetime.fromisoformat(filter_params['Date_'][0])
            #             end_filter = datetime.fromisoformat(filter_params['Date_'][1])
            #             for item in web_items:
            #                 news_date = item.get('newsDate')
            #                 if news_date:
            #                     try:
            #                         if start_filter <= datetime.fromisoformat(news_date) <= end_filter:
            #                             item['dataType'] = 6
            #                             item['dataTypeName'] = "区域目标网络开源数据"
            #                             all_items.append(item)
            #                     except (ValueError, TypeError):
            #                         continue
            #         except (ValueError, TypeError):
            #             for item in web_items:
            #                 item['dataType'] = 6
            #                 item['dataTypeName'] = "区域目标网络开源数据"
            #                 all_items.append(item)
            #     else:
            #         for item in web_items:
            #             item['dataType'] = 6
            #             item['dataTypeName'] = "区域目标网络开源数据"
            #             all_items.append(item)
            if web_crawled_result['code'] == 200:
                web_items = web_crawled_result['data']['items']
                filters = filter_params or {} # 前端传来的filter可为空
                filtered_items = []
                for item in web_items:
                    keep = True # keep=true表示假设这条记录可以保留
                    field_mapping = {
                        'title': 'title',
                        'abstract': 'abstract',
                        'keywords': 'keywords',
                        'targetName': 'TargetName'
                    }
                    # 1️⃣ newsDate_ 时间区间过滤
                    news_date_range = filters.get('newsDate_')
                    if keep and news_date_range and isinstance(news_date_range, list) and len(news_date_range) == 2 and all(news_date_range):
                        news_date = item.get('newsDate')
                        if news_date:
                            try:
                                start_dt = datetime.fromisoformat(news_date_range[0])
                                end_dt = datetime.fromisoformat(news_date_range[1])
                                news_date_dt = datetime.fromisoformat(news_date)
                                keep = keep and (start_dt <= news_date_dt <= end_dt)
                            except Exception:
                                keep = False
                        else:
                            keep = False
                    # 2️⃣ 模糊匹配字段（title、abstract、keywords、targetName）
                    for key in ['title', 'abstract', 'keywords', 'targetName']:
                        filter_val = filters.get(key)
                        if keep and filter_val not in [None, '', ' ']:
                            return_field = field_mapping.get(key, key)
                            value = item.get(return_field)
                            if value: # 只有 filter_val 非空才匹配
                                if filter_val.lower() not in value.lower():
                                    keep = False
                            else:
                                # item 字段为空，但 filter_val 有值，则不匹配
                                keep = False
                    # 3️⃣ 如果符合条件，加入结果列表
                    if keep:
                        filtered_items.append(item)
                # 返回过滤后的列表，如果 filters 为空，则返回所有
                all_items.extend(filtered_items if filters else web_items)

        # EO影像数据（DataType 7）
        # if 7 in data_types:
        if 7 in data_types or 20 in data_types:
            print(111)
            if current_data_type is not None and current_data_type != 16:
                return jsonify({"code": 400, "message": "currentDataType mismatch"}), 400
            eo_images_result = query_eo_images_internal(params, target_type='area', _internal_call=True)
            if eo_images_result['code'] == 200:
                eo_images_items = eo_images_result['data']['items']
                filters = filter_params or {}  # 前端传来的 filter，可为空
                filtered_items = []

                for item in eo_images_items:
                    keep = True
                    # 1️⃣ 时间区间过滤
                    image_date_range = filters.get('imageDate_')
                    if keep and image_date_range and isinstance(image_date_range, list) and len(
                            image_date_range) == 2 and all(image_date_range):
                        try:
                            start_filter = datetime.fromisoformat(image_date_range[0])
                            end_filter = datetime.fromisoformat(image_date_range[1])
                            image_start_str = item.get('imageStartDate')
                            image_end_str = item.get('imageEndDate')
                            in_range = False
                            try:
                                if image_start_str and start_filter <= datetime.fromisoformat(
                                        image_start_str) <= end_filter:
                                    in_range = True
                                if not in_range and image_end_str and start_filter <= datetime.fromisoformat(
                                        image_end_str) <= end_filter:
                                    in_range = True
                            except (ValueError, TypeError):
                                in_range = False
                            keep = keep and in_range
                        except (ValueError, TypeError):
                            keep = False
                    fuzzy_fields = ['productLevel', 'satelliteId', 'productType', 'sensorId']
                    for field in fuzzy_fields:
                        if keep and filters.get(field):
                            filter_val = str(filters[field]).lower().strip()
                            item_val = str(item.get(field, '')).lower()
                            if filter_val not in item_val:  # 模糊匹配判断
                                keep = False
                                break

                    # 3️⃣ 符合条件加入结果列表
                    if keep:
                        filtered_items.append(item)
                    # 3️⃣ 符合条件加入结果列表
                    if keep:
                        filtered_items.append(item)

                # 返回过滤后的结果，如果 filters 为空，则返回全部
                all_items.extend(filtered_items if filters else eo_images_items)

        if 8 in data_types or 9 in data_types:
            product_data_types = [dt for dt in [8, 9] if dt in data_types]
            if product_data_types:
                original_data_types = params.get('dataType', [])
                params['dataType'] = product_data_types
                # ✅ 修改点: 调用子函数时增加 _internal_call=True
                product_result = query_target_product_information_internal(params, target_type='area',
                                                                           _internal_call=True)
                params['dataType'] = original_data_types
                if product_result['code'] == 200:
                    product_items = product_result['data']['items']
                    filters = filter_params or {}
                    filtered_items = []
                    for item in product_items:
                        keep = True
                        field_mapping = {
                            'satelliteId': 'satelliteId',
                            'productId': 'productId',
                            'sensorId': 'sensorId',
                            'targetType': 'targetType'
                        }
                        # 1️⃣ imageDate_ 时间过滤（使用 imageStartDate 字段）
                        image_date_range = filters.get('imageDate_')
                        if keep and image_date_range and isinstance(image_date_range, list) and len(
                                image_date_range) == 2 and all(image_date_range):
                            try:
                                start_filter = datetime.fromisoformat(image_date_range[0])
                                end_filter = datetime.fromisoformat(image_date_range[1])
                                image_start = item.get('imageStartDate')
                                image_start_dt = datetime.fromisoformat(image_start) if image_start else None

                                if image_start_dt:
                                    keep = keep and (start_filter <= image_start_dt <= end_filter)
                            except Exception:
                                keep = False
                        # 2️⃣ 精确匹配字段（satelliteId、productId、sensorId）
                        for key in ['satelliteId', 'productId', 'sensorId']:
                            filter_val = filters.get(key)
                            if keep and filter_val not in [None, '', ' ']:
                                return_field = field_mapping.get(key, key)
                                value = item.get(return_field)
                                if value != filter_val:
                                    keep = False

                        # 3️⃣ targetType 模糊匹配
                        target_filter = filters.get('targetType')
                        if keep and target_filter not in [None, '', ' ']:
                            target_value = item.get('targetType', '')
                            if target_filter not in target_value:
                                keep = False
                        # 4️⃣ 符合条件加入结果列表
                        if keep:
                            filtered_items.append(item)
                    all_items.extend(filtered_items)

        # 固定目标数据（DataType 10）
        if 10 in data_types:
            fixed_target_result = query_target_fixed_targets_internal(params, target_type='area', _internal_call=True)
            if fixed_target_result['code'] == 200:
                fixed_items = fixed_target_result['data']['items']
                filters = filter_params or {}
                filtered_items = []

                for item in fixed_items:
                    keep = True
                    field_mapping = {
                        'fixedTargetCode': 'fixedTargetCode',
                        'fixedTargetName': 'fixedTargetName',
                        'source': 'source',
                        'fixedType': 'targetType'
                    }
                    # 1️⃣ 时间区间过滤
                    date_range = filters.get('editDate_')
                    if keep and date_range and isinstance(date_range, list) and len(date_range) == 2 and all(
                            date_range):
                        try:
                            start_filter = datetime.fromisoformat(date_range[0])
                            end_filter = datetime.fromisoformat(date_range[1])
                            edit_date_str = item.get('editDate') or item.get('lastUpdateTime')
                            if edit_date_str:
                                edit_date_dt = datetime.fromisoformat(edit_date_str)
                                keep = keep and (start_filter <= edit_date_dt <= end_filter)
                            else:
                                keep = False
                        except (ValueError, TypeError):
                            keep = False

                    # 3️⃣ 模糊匹配字段
                    for key in ['fixedTargetCode', 'fixedTargetName', 'source', 'fixedType']:
                        filter_val = filters.get(key)
                        if keep and filter_val not in [None, '', ' ']:
                            return_field = field_mapping.get(key, key)
                            value = item.get(return_field, '')
                            if filter_val not in value:
                                keep = False

                    # 4️⃣ 符合条件加入结果
                    if keep:
                        filtered_items.append(item)

                all_items.extend(filtered_items if filters else fixed_items)

        # 目标知识数据（DataType 11）filter字段：targetModelName、targetModelType、targetModelRank、boardNo、createDate_
        if 11 in data_types:
            knowledge_result = query_target_knowledge_internal(params, target_type='area', _internal_call=True)
            # if knowledge_result['code'] == 200:
            #     knowledge_items = knowledge_result['data']['items']
            #     if 'knowledgeDate_' in filter_params and len(filter_params['knowledgeDate_']) >= 2:
            #         try:
            #             start_filter = datetime.fromisoformat(filter_params['knowledgeDate_'][0])
            #             end_filter = datetime.fromisoformat(filter_params['knowledgeDate_'][1])
            #             for item in knowledge_items:
            #                 create_time = item.get('createTime')
            #                 if create_time:
            #                     try:
            #                         if start_filter <= datetime.fromisoformat(create_time) <= end_filter:
            #                             item['dataType'] = 11
            #                             item['dataTypeName'] = "区域目标知识数据"
            #                             all_items.append(item)
            #                     except (ValueError, TypeError):
            #                         continue
            #         except (ValueError, TypeError):
            #             for item in knowledge_items:
            #                 item['dataType'] = 11
            #                 item['dataTypeName'] = "区域目标知识数据"
            #                 all_items.append(item)
            #     else:
            #         for item in knowledge_items:
            #             item['dataType'] = 11
            #             item['dataTypeName'] = "区域目标知识数据"
            #             all_items.append(item)
            if knowledge_result['code'] == 200:
                knowledge_items = knowledge_result['data']['items']
                filters = filter_params or {}
                filtered_items = []

                for item in knowledge_items:
                    keep = True

                    # 1️⃣ knowledgeDate_ 时间过滤
                    knowledge_date_range = filters.get('createDate_')
                    if keep and knowledge_date_range and isinstance(knowledge_date_range, list) and len(
                            knowledge_date_range) == 2 and all(knowledge_date_range):
                        try:
                            start_filter = datetime.fromisoformat(knowledge_date_range[0])
                            end_filter = datetime.fromisoformat(knowledge_date_range[1])
                            create_time = item.get('createTime')
                            create_time_dt = datetime.fromisoformat(create_time) if create_time else None

                            if create_time_dt:
                                keep = keep and (start_filter <= create_time_dt <= end_filter)
                        except Exception:
                            keep = False

                    # 2️⃣ 精确匹配字段 boardNo
                    board_no_filter = filters.get('boardNo')
                    if keep and board_no_filter not in [None, '', ' ']:
                        value = item.get('boardNo')
                        if value != board_no_filter:
                            keep = False

                    # 3️⃣ 模糊匹配字段 targetModelName、targetModelType、targetModelRank
                    for key in ['targetModelName', 'targetModelType', 'targetModelRank']:
                        filter_val = filters.get(key)
                        if keep and filter_val not in [None, '', ' ']:
                            value = item.get(key, '')
                            if filter_val not in value:
                                keep = False

                    # 4️⃣ 符合条件加入结果列表
                    if keep:
                        filtered_items.append(item)

                all_items.extend(filtered_items)

        # 事件关联数据（DataType 13）
        if 13 in data_types:
            event_result = query_events_internal(params, target_type='area', _internal_call=True)
            if event_result['code'] == 200:
                items_to_process = event_result['data']['items']
                filters = filter_params or {}
                filtered_items = []
                for item in items_to_process:
                    keep = True

                    # 1️⃣ 时间区间过滤
                    date_range = filters.get('Date_')
                    if keep and date_range and isinstance(date_range, list) and len(date_range) == 2 and all(
                            date_range):
                        try:
                            start_filter = datetime.fromisoformat(date_range[0])
                            end_filter = datetime.fromisoformat(date_range[1])
                            event_start_str = item.get('startTime')
                            event_end_str = item.get('endTime')
                            event_in_range = False
                            try:
                                if event_start_str and start_filter <= datetime.fromisoformat(
                                        event_start_str) <= end_filter:
                                    event_in_range = True
                                if not event_in_range and event_end_str and start_filter <= datetime.fromisoformat(
                                        event_end_str) <= end_filter:
                                    event_in_range = True
                                keep = keep and event_in_range
                            except (ValueError, TypeError):
                                keep = False
                        except (ValueError, TypeError):
                            keep = False
                        # 2️⃣ 模糊匹配过滤字段
                    fuzzy_fields = ['eventName', 'keyWords', 'targetName', 'description']
                    for field in fuzzy_fields:
                        if keep and filters.get(field):
                            filter_val = str(filters[field]).lower().strip()
                            item_val = str(item.get(field, '')).lower()
                            if filter_val not in item_val:  # 模糊匹配判断
                                keep = False
                                break
                    # 3️⃣ 符合条件加入结果
                    if keep:
                        filtered_items.append(item)

                all_items.extend(filtered_items if filters else items_to_process)

        # 最终分页
        total_count = len(all_items)
        start_index = (page - 1) * page_size
        end_index = start_index + page_size
        paginated_items = all_items[start_index:end_index]

        return jsonify({
            "data": {
                "items": paginated_items,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        })

    except Exception as e:
        print(f"区域目标关联ID查询内部错误: {e}")
        print(traceback.format_exc())
        return jsonify({"code": 500, "message": "Internal Server Error"}), 500


@ar_bp.route('/mobile-target-multi-association', methods=['POST'])
def query_target_mobile_multi_association():
    """移动目标与多种数据类型的关联接口"""
    request_schema = TargetAssociationRequestSchema()
    try:
        params = request_schema.load(request.get_json())
    except ValidationError as err:
        return jsonify({"code": 400, "message": "参数校验失败", "errors": err.messages}), 400
    except Exception:
        return jsonify({"code": 400, "message": "请求体必须是JSON格式"}), 400

    try:
        # 获取查询的 dataTypes，默认是空列表
        data_types = params.get('dataType', [])
        result_items = []
        total_items = 0

        # EO影像数据（DataType 0）
        if 0 in data_types:
            eo_images_result = query_eo_images_internal(params, target_type='mobile')
            if eo_images_result['code'] == 200:
                eo_images_items = eo_images_result['data']['items']
                total_items += len(eo_images_items)
                for item in eo_images_items:
                    item['dataType'] = 0
                    item['dataTypeName'] = "移动目标影像产品数据"
                    result_items.append(item)

        # 目标样本数据（DataType 12）
        if 12 in data_types:
            sample_result = query_target_sample_images_internal(params, is_mobile=True)
            if sample_result['code'] == 200:
                sample_items = sample_result['data']['items']
                total_items += len(sample_items)
                for item in sample_items:
                    item['dataType'] = 12
                    item['dataTypeName'] = "移动目标样本数据"
                    result_items.append(item)

        # 事件关联数据（DataType 13）- 提供详细的移动目标事件信息
        if 13 in data_types:
            event_result = query_events_internal(params, target_type='mobile')
            if event_result['code'] == 200:
                event_items = event_result['data']['items']
                total_items += len(event_items)
                for item in event_items:
                    item['dataType'] = 13
                    item['dataTypeName'] = "移动目标事件关联"  # 针对移动目标的特定事件关联显示
                    result_items.append(item)

        # 分页数据处理
        page = params['control'].get('page', 1)
        page_size = params['control'].get('pageSize', 5)
        start_index = (page - 1) * page_size
        end_index = start_index + page_size

        # 对结果按分页要求进行切割
        paginated_items = result_items[start_index:end_index]

        # 返回结果
        final_data = {
            "data": {
                "items": paginated_items,
                "pagination": {
                    "total": total_items,
                    "pageNo": page,
                    "pageSize": page_size
                }
            },
            "code": 200,
            "message": "success"
        }

        return jsonify(final_data)

    except Exception as e:
        print(f"服务器内部错误: {e}")
        print(traceback.format_exc())
        return jsonify({"code": 500, "message": "Internal Server Error"}), 500

@ar_bp.route('/area-target-multi-association', methods=['POST'])
def query_fd_area_target_internal(params, target_type='normal', _internal_call=False):
    """
    FDL_AREA_TARGET区域目标数据查询内部函数 (DataType 16)
    - 内嵌了一个专门的地理数据解析函数。
    - 对 geom 和 mgrs_grids 字段都尝试进行WKT转换。
    """

    def _parse_geometry_to_wkt(raw_geom_data):
        """
        一个内嵌的辅助函数，用于将多种格式的地理空间数据解析为 WKT 字符串。
        此函数的作用域仅限于 query_fd_area_target_internal。
        """
        if not raw_geom_data:
            return None

        try:
            # 1. 如果是 bytes/memoryview 类型 (最常见的情况)
            if isinstance(raw_geom_data, (bytes, bytearray, memoryview)):
                return wkb.loads(bytes(raw_geom_data)).wkt

            # 2. 如果是字符串类型，需要进一步判断
            elif isinstance(raw_geom_data, str):
                s = raw_geom_data.strip()
                if not s:
                    return None

                # 2a. 检查是否已经是 WKT 格式
                if s[:10].upper().startswith(
                        ("POINT", "LINESTRING", "POLYGON", "MULTIPOINT",
                         "MULTILINESTRING", "MULTIPOLYGON", "GEOMETRYCOLLECTION")
                ):
                    return s

                # 2b. 尝试作为十六进制编码的 WKB 字符串处理
                else:
                    if s.lower().startswith("0x"):
                        s = s[2:]

                    if all(c in "0123456789abcdefABCDEF" for c in s):
                        geom_bytes = binascii.unhexlify(s)
                        # 尝试跳过可能存在的4字节SRID前缀
                        try:
                            return wkb.loads(geom_bytes).wkt
                        except Exception:
                            if len(geom_bytes) > 4:
                                return wkb.loads(geom_bytes[4:]).wkt
                    return None  # 不是有效格式
        except Exception as e:
            print(f"内嵌函数 _parse_geometry_to_wkt 解析错误: {e}")
            return None

        return None

    # --- 主函数逻辑开始 ---
    try:
        # 根据 target_type 选择关联关系表
        if target_type == 'mobile':
            query, table_model = DWD_Mobile_Target_Rel.query, DWD_Mobile_Target_Rel
        elif target_type == 'area':
            query, table_model = DWD_Area_Target_Rel.query, DWD_Area_Target_Rel
        else:
            query, table_model = DWD_Fixed_Target_Rel.query, DWD_Fixed_Target_Rel

        if params.get('start') and params.get('end'):
            # 确保 start 和 end 是日期对象
            query = query.filter(table_model.DataDate.between(params['start'].date(), params['end'].date()))
        if not params.get('targetId') and params.get('id'):
            params['targetId'] = params['id']
        if params.get('targetId'):
            query = query.filter(table_model.TargetID == params['targetId'])
        elif params.get('targetName'):
            query = query.filter(table_model.TargetName.like(f"%{params['targetName']}%"))
        if params.get('dataType'):
            query = query.filter(table_model.DataType.in_(params['dataType']))

        # 固定查询 DataType 为 16 (区域目标)
        query = query.filter(table_model.DataType == 16)

        # 分页参数
        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)

        # 执行查询和分页
        if not _internal_call:
            pagination = query.paginate(page=page, per_page=page_size, error_out=False)
            results = pagination.items
            total_count = pagination.total
        else:
            results = query.all()
            total_count = len(results)

        # 遍历关联结果，查询并格式化最终数据
        items_list = []
        for rel in results:
            area_data = FDL_AREA_TARGET.query.filter_by(id=rel.DataID).first()
            if area_data:
                # 调用内嵌的辅助函数来处理地理字段
                geom_wkt = _parse_geometry_to_wkt(area_data.geom)
                mgrs_grids_wkt = _parse_geometry_to_wkt(area_data.mgrs_grids)

                items_list.append({
                    "id": area_data.id,
                    "areaCode": area_data.area_code,
                    "areaName": area_data.area_name,
                    "areaType": area_data.area_type,
                    "areaVersionId": area_data.area_version_id,
                    "editDate": area_data.edit_date.isoformat() if area_data.edit_date else None,
                    "isAvailable": area_data.is_available,
                    "sectorArea": float(area_data.sector_area) if area_data.sector_area is not None else None,
                    "remark": area_data.remark,
                    "attention": area_data.attention,
                    "source": area_data.source,
                    "color": area_data.color,
                    "region": area_data.region,
                    "createTime": area_data.create_time.isoformat() if area_data.create_time else None,
                    "geom": geom_wkt,  # 返回解析后的 geom 字段
                    "alertNum": area_data.alert_num,
                    "areaAlias": area_data.area_alias,
                    "areaAliasList": area_data.area_alias_list,
                    "insertTime": area_data.insert_time.isoformat() if area_data.insert_time else None,
                    "fileId": area_data.file_id,
                    # 如果 mgrs_grids 解析成功，则返回 WKT，否则返回原始文本
                    "mgrsGrids": mgrs_grids_wkt if mgrs_grids_wkt else area_data.mgrs_grids,
                    "associationTag": area_data.associationTag,
                })

        # 如果是内部调用，重新计算 total_count
        if _internal_call:
            total_count = len(items_list)

        return {
            "data": {
                "items": items_list,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }

    except Exception as e:
        print(f"FDL_AREA_TARGET区域目标查询内部错误: {e}")
        traceback.print_exc()
        return {"code": 500, "message": "Internal Server Error"}

def query_ods_ais_ship_info_internal(params, target_type='normal', _internal_call=False):
    """ODS_AIS_SHIP_INFO船舶信息数据查询内部函数 (DataType 14)"""
    try:
        if target_type == 'mobile':
            query, table_model = DWD_Mobile_Target_Rel.query, DWD_Mobile_Target_Rel
        elif target_type == 'area':
            query, table_model = DWD_Area_Target_Rel.query, DWD_Area_Target_Rel
        else:
            query, table_model = DWD_Fixed_Target_Rel.query, DWD_Fixed_Target_Rel

        if params.get('start') and params.get('end'):
            # 确保 start 和 end 是日期对象
            query = query.filter(table_model.DataDate.between(params['start'].date(), params['end'].date()))
        if not params.get('targetId') and params.get('id'):
            params['targetId'] = params['id']
        if params.get('targetId'):
            query = query.filter(table_model.TargetID == params['targetId'])
        elif params.get('targetName'):
            query = query.filter(table_model.TargetName.like(f"%{params['targetName']}%"))
        if params.get('dataType'):
            query = query.filter(table_model.DataType.in_(params['dataType']))

        query = query.filter(table_model.DataType == 14)

        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)
        results = []
        total_count = 0

        if not _internal_call:
            pagination = query.paginate(page=page, per_page=page_size, error_out=False)
            results = pagination.items
            total_count = pagination.total
        else:
            results = query.all()

        items_list = []
        for rel in results:
            if rel.DataType == 14:
                ais_data = ODS_AIS_SHIP_INFO.query.filter_by(id=rel.DataID).first()
                if ais_data:
                    items_list.append({
                        "Id": ais_data.id,
                        "TargetName": rel.TargetName,
                        "dataType": rel.DataType,
                        "dataTypeName": DATA_TYPE_MAP.get(rel.DataType, "未知类型"),
                        "mmsi": ais_data.mmsi,
                        "imo": ais_data.imo,
                        "callsign": ais_data.callsign,
                        "shipName": ais_data.shipnameEn,  # 对应模型字段
                        "shipType": ais_data.shiptype,
                        "breadth": ais_data.breadth,
                        "length": ais_data.length,
                        "draught": ais_data.draught,
                        "lon": float(ais_data.lon) if ais_data.lon is not None else None,
                        "lat": float(ais_data.lat) if ais_data.lat is not None else None,
                        "sog": ais_data.sog,
                        "cog": ais_data.cog,
                        "heading": ais_data.heading,
                        "rot": ais_data.rot,
                        "aisNavStatus": ais_data.aisNavStatus,
                        "posTime": ais_data.posTime,
                        "eta": ais_data.eta,
                        "insertTime": ais_data.insert_time.isoformat() if ais_data.insert_time else None,
                        "fileId": ais_data.file_id,
                        "mgrsGrids": ais_data.mgrs_grids,
                        "associationTag": ais_data.associationTag,
                        "DataDate": rel.DataDate.isoformat() if rel.DataDate else None
                    })

        if _internal_call:
            total_count = len(items_list)

        return {
            "data": {
                "items": items_list,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }
    except Exception as e:
        print(f"ODS_AIS_SHIP_INFO船舶信息查询内部错误: {e}")
        return {"code": 500, "message": "Internal Server Error"}


def query_ods_mti_info_internal(params, target_type='normal', _internal_call=False):
    """ODS_MTI_INFO移动目标指示数据查询内部函数 (DataType 17)"""
    try:
        if target_type == 'mobile':
            query, table_model = DWD_Mobile_Target_Rel.query, DWD_Mobile_Target_Rel
        elif target_type == 'area':
            query, table_model = DWD_Area_Target_Rel.query, DWD_Area_Target_Rel
        else:
            query, table_model = DWD_Fixed_Target_Rel.query, DWD_Fixed_Target_Rel

        if params.get('start') and params.get('end'):
            # 确保 start 和 end 是日期对象
            query = query.filter(table_model.DataDate.between(params['start'].date(), params['end'].date()))
        if not params.get('targetId') and params.get('id'):
            params['targetId'] = params['id']
        if params.get('targetId'):
            query = query.filter(table_model.TargetID == params['targetId'])
        elif params.get('targetName'):
            query = query.filter(table_model.TargetName.like(f"%{params['targetName']}%"))
        if params.get('dataType'):
            query = query.filter(table_model.DataType.in_(params['dataType']))

        query = query.filter(table_model.DataType == 17)

        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)
        results = []
        total_count = 0

        if not _internal_call:
            pagination = query.paginate(page=page, per_page=page_size, error_out=False)
            results = pagination.items
            total_count = pagination.total
        else:
            results = query.all()

        items_list = []
        for rel in results:
            if rel.DataType == 17:
                mti_data = ODS_MTI_INFO.query.filter_by(id=rel.DataID).first()
                if mti_data:
                    items_list.append({
                        "Id": mti_data.id,
                        "TargetName": rel.TargetName,
                        "dataType": rel.DataType,
                        "dataTypeName": DATA_TYPE_MAP.get(rel.DataType, "未知类型"),
                        "targetType": mti_data.targetType,
                        "movingStatus": mti_data.moving_status,
                        "longitude": mti_data.lon,
                        "latitude": mti_data.lat,
                        "insertTime": mti_data.insert_time.isoformat() if mti_data.insert_time else None,
                        "fileId": mti_data.file_id,
                        "associationTag": mti_data.associationTag,
                        "DataDate": rel.DataDate.isoformat() if rel.DataDate else None
                    })

        if _internal_call:
            total_count = len(items_list)

        return {
            "data": {
                "items": items_list,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }
    except Exception as e:
        print(f"ODS_MTI_INFO移动目标查询内部错误: {e}")
        return {"code": 500, "message": "Internal Server Error"}
# def query_target_area_multi_association():

def query_satellite_eo_images_internal(params):
    """卫星关联EO影像数据查询内部函数"""
    try:
        query = DWD_Satellite_Rel.query

        # 卫星ID过滤 - 兼容新schema的参数名
        satellite_identifier = params.get('SatelliteID') or params.get('satelliteName')
        if satellite_identifier:
            query = query.filter(DWD_Satellite_Rel.SatelliteID == satellite_identifier)

        # 数据类型过滤 - DataType为0表示影像产品数据
        if params.get('dataType'):
            query = query.filter(DWD_Satellite_Rel.DataType.in_(params['dataType']))

        page = params['control'].get('page', 1)
        page_size = params['control'].get('pageSize', 5)
        pagination = query.paginate(page=page, per_page=page_size, error_out=False)

        items_list = []
        for rel in pagination.items:
            # 只处理影像数据 (DataType 0)
            if rel.DataType == 0:
                eo_image = FDL_EO_Image.query.filter_by(data_id=rel.DataID).first()
                if eo_image:
                    geometry_wkt = None
                    if eo_image.spatial:
                        try:
                            geom_bytes = eo_image.spatial
                            if isinstance(geom_bytes, str):
                                import binascii
                                geom_bytes = binascii.unhexlify(geom_bytes)

                            if len(geom_bytes) > 4:
                                geom_bytes = geom_bytes[4:]

                            geom_obj = wkb.loads(geom_bytes)
                            geometry_wkt = geom_obj.wkt
                        except Exception as e:
                            print(f"spatial 转 WKT 出错: {e}")
                            geometry_wkt = None

                    items_list.append({
                        "Id": eo_image.id,
                        "dataId": eo_image.data_id,
                        "TargetName": rel.SatelliteID,  # 使用SatelliteID作为目标名称
                        "dataType": rel.DataType,
                        "dataTypeName": DATA_TYPE_MAP.get(rel.DataType, "未知类型"),
                        "satelliteId": eo_image.satellite_id,
                        "sensorId": eo_image.sensor_id,
                        "productLevel": eo_image.product_level,
                        "productType": eo_image.product_type,
                        "imageStartDate": eo_image.image_start_date.strftime("%Y-%m-%d %H:%M:%S") if eo_image.image_start_date else None,
                        "imageEndDate": eo_image.image_end_date.strftime("%Y-%m-%d %H:%M:%S") if eo_image.image_end_date else None,
                        "recStationId": eo_image.rec_station_id,
                        "orbitId": eo_image.orbit_id,
                        "obsPlanId": eo_image.obs_plan_id,
                        "imageQuality": eo_image.image_quality,
                        "imageMode": eo_image.image_mode,
                        "rollAngle": eo_image.roll_angle,
                        "pitchAngle": eo_image.pitch_angle,
                        "yawAngle": eo_image.yaw_angle,
                        "sceneId": eo_image.scene_id,
                        "productDate": eo_image.product_date.isoformat() if eo_image.product_date else None,
                        "productId": eo_image.product_id,
                        "dataSize": eo_image.data_size,
                        "archiveDate": eo_image.archive_date.isoformat() if eo_image.archive_date else None,
                        "sunElevation": eo_image.sun_elevation,
                        "sunAzimuth": eo_image.sun_azimuth,
                        "fileName": eo_image.file_name,
                        "cloudPercent": eo_image.cloud_precent,
                        "favoritesFlag": eo_image.favorites_flag,
                        "recycleFlag": eo_image.recycle_flag,
                        "dataPath": eo_image.data_path,
                        "thumb": eo_image.thumb,
                        "thumbId": eo_image.thumb_id,
                        "deadTime": eo_image.dead_time,
                        "sensitiveFlag": eo_image.sensitive_flag,
                        "dssFlag": eo_image.dss_flag,
                        "idsFlag": eo_image.ids_flag,
                        "taskId": eo_image.task_id,
                        "geoScope": geometry_wkt,
                        "downloadCount": eo_image.download_count,
                        "downloadSize": eo_image.download_size,
                        "browse": eo_image.browse,
                        "browseId": eo_image.browse_id,
                        "dataDetail": eo_image.data_detail,
                        "fusionMethod": eo_image.fusion_method,
                        "earthModel": eo_image.earth_model,
                        "pixelSpacing": eo_image.pixel_spacing,
                        "qualityProcessingTime": eo_image.quality_processing_time.isoformat() if eo_image.quality_processing_time else None,
                        "stdDxy": eo_image.std_dxy,
                        "ce90Dxy": eo_image.ce90_dxy,
                        "avgDxy": eo_image.avg_dxy,
                        "colorDiffFlag": eo_image.color_diff_flag,
                        "colorDiffNums": eo_image.color_diff_nums,
                        "colorQualityGrade": eo_image.color_quality_grade,
                        "dataLoseFlag": eo_image.data_lose_flag,
                        "dataLoseNums": eo_image.data_lose_nums,
                        "dataQualityGrade": eo_image.data_quality_grade,
                        "saturationOverflowFlag": eo_image.saturation_overflow_flag,
                        "saturationOverflowNums": eo_image.saturation_overflow_nums,
                        "saturationQualityGrade": eo_image.saturation_quality_grade,
                        "avgMtfH": eo_image.avg_mtf_h,
                        "avgMtfV": eo_image.avg_mtf_v,
                        "avgSnr": eo_image.avg_snr,
                        "qualityDetail": eo_image.quality_detail,
                        "sarDetail": eo_image.sar_detail,
                        "centerLat": eo_image.center_lat,
                        "centerLong": eo_image.center_long,
                        "upperLeftLat": eo_image.upper_left_lat,
                        "upperLeftLong": eo_image.upper_left_long,
                        "upperRightLat": eo_image.upper_right_lat,
                        "upperRightLong": eo_image.upper_right_long,
                        "lowerLeftLat": eo_image.lower_left_lat,
                        "lowerLeftLong": eo_image.lower_left_long,
                        "lowerRightLat": eo_image.lower_right_lat,
                        "lowerRightLong": eo_image.lower_right_long,
                        "segmentId": eo_image.segment_id,
                        "areaTarget": eo_image.area_target,
                        "targetName": eo_image.targetName,
                        # "isProcessedQB": eo_image.is_processed_QB,
                        "isProcessed": eo_image.is_processed,
                        "geTerrainType": eo_image.geTerrainType,
                        "geLandCover": eo_image.geLandCover,
                        "geNaturalGeographicEntities": eo_image.geNaturalGeographicEntities,
                        "kaAreaCategory": eo_image.kaAreaCategory,
                        "targetsType": eo_image.targetsType,
                        "kaFacilityConditions": eo_image.kaFacilityConditions,
                        "targetsState": eo_image.targetsState,
                        "targetsPosition": eo_image.targetsPosition,
                        "description": eo_image.description,
                        "insertTime": eo_image.insert_time.isoformat() if eo_image.insert_time else None,
                    })

        return {
            "data": {
                "items": items_list,
                "pagination": {"total": len(items_list), "pageNo": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }

    except Exception as e:
        print(f"卫星EO影像查询内部错误: {e}")
        return {"code": 500, "message": "Internal Server Error"}


def query_target_fixed_targets_internal(params, target_type='normal', _internal_call=False):
    """目标关联固定目标数据查询内部函数 (DataType 10)"""
    try:
        if target_type == 'mobile':
            query, table_model = DWD_Mobile_Target_Rel.query, DWD_Mobile_Target_Rel
        elif target_type == 'area':
            query, table_model = DWD_Area_Target_Rel.query, DWD_Area_Target_Rel
        else:
            query, table_model = DWD_Fixed_Target_Rel.query, DWD_Fixed_Target_Rel

        if params.get('start') and params.get('end'):
            # 确保 start 和 end 是日期对象
            query = query.filter(table_model.DataDate.between(params['start'].date(), params['end'].date()))
        if not params.get('targetId') and params.get('id'):
            params['targetId'] = params['id']
        if params.get('targetId'):
            query = query.filter(table_model.TargetID == params['targetId'])
        elif params.get('targetName'):
            query = query.filter(table_model.TargetName.like(f"%{params['targetName']}%"))
        if params.get('dataType'):
            query = query.filter(table_model.DataType.in_(params['dataType']))
        query = query.filter(table_model.DataType == 10)
        print("here")
        print(query)

        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)
        results = []
        total_count = 0

        print(1111)
        # --- 加入 JOIN 操作 ---
        if target_type == 'mobile':
            query = query.join(fdl_fixed_target, fdl_fixed_target.id == DWD_Mobile_Target_Rel.DataID)
        elif target_type == 'area':
            query = query.join(fdl_fixed_target, fdl_fixed_target.id == DWD_Area_Target_Rel.DataID)
        else:
            query = query.join(fdl_fixed_target, fdl_fixed_target.id == DWD_Fixed_Target_Rel.DataID)
        if not _internal_call:
            pagination = query.order_by(fdl_fixed_target.insert_time.desc()).paginate(page=page,
                                                                                    per_page=page_size,
                                                                                    error_out=False)
            results = pagination.items
            total_count = pagination.total
        else:
            results = query.order_by(fdl_fixed_target.insert_time.desc()).all()
        items_list = []
        for rel in results:
            if rel.DataType == 10:
                fixed_target = fdl_fixed_target.query.filter_by(id=rel.DataID).first()
                if fixed_target:
                    items_list.append({
                        "Id": fixed_target.id,
                        "TargetName": rel.TargetName,
                        "dataType": rel.DataType,
                        "dataTypeName": DATA_TYPE_MAP.get(rel.DataType, "未知类型"),
                        "targetId": fixed_target.id,
                        "targetName": fixed_target.fixed_target_name,
                        "targetType": fixed_target.target_type,
                        "editDate": fixed_target.edit_date.isoformat() if fixed_target.edit_date else None,
                        "DataDate": rel.DataDate.isoformat() if rel.DataDate else None,
                        "fixedTargetCode": fixed_target.fixed_target_code,
                        "fixedTargetName": fixed_target.fixed_target_name,
                        "fixedTargetArea": fixed_target.fixed_target_area,
                        "fixedVersionId": fixed_target.fixed_version_id,
                        "color": fixed_target.color,
                        "remark": fixed_target.remark,
                        "source": fixed_target.source,
                        "targetAlt": fixed_target.target_alt,
                        "targetCountry": fixed_target.target_country,
                        "targetTopography": fixed_target.target_topography,
                        "targetLevel": fixed_target.target_level,
                        "fixedFunction": fixed_target.fixed_function,
                        "fixedProperty": fixed_target.fixed_property,
                        "fixedTargetNameAr": fixed_target.fixed_target_name_ar,
                        "targetKnowledge": fixed_target.target_knowledge,
                        "aliasNameList": fixed_target.alias_name_list,
                        "insert_time": fixed_target.insert_time,
                        "fileId": fixed_target.file_id,  # Added file_id field
                        "mgrsGrids": fixed_target.mgrs_grids,  # Added mgrs_grids field
                        "associationTag": fixed_target.associationTag  # Added associationTag field
                    })

        if _internal_call:
            total_count = len(items_list)

        return {
            "data": {
                "items": items_list,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }

    except Exception as e:
        print(f"目标固定目标查询内部错误: {e}")
        return {"code": 500, "message": "Internal Server Error"}

def query_satellite_fixed_targets_internal(params):
    """卫星关联固定目标数据查询内部函数"""
    try:
        query = DWD_Satellite_Rel.query

        # 卫星ID过滤 - 兼容新schema的参数名
        satellite_identifier = params.get('SatelliteID') or params.get('satelliteName')
        if satellite_identifier:
            query = query.filter(DWD_Satellite_Rel.SatelliteID == satellite_identifier)

        # 数据类型过滤
        if params.get('dataType'):
            query = query.filter(DWD_Satellite_Rel.DataType.in_(params['dataType']))

        page = params['control'].get('page', 1)
        page_size = params['control'].get('pageSize', 5)
        pagination = query.paginate(page=page, per_page=page_size, error_out=False)

        items_list = []
        for rel in pagination.items:
            # 处理固定目标数据
            fixed_target = fdl_fixed_target.query.filter_by(target_id=rel.DataID).first()
            if fixed_target:
                items_list.append({
                    "Id": rel._id,  # 使用卫星关联表的主键作为ID
                    "TargetName": rel.SatelliteID,  # 使用卫星ID作为目标名称
                    "dataType": rel.DataType,
                    "dataTypeName": DATA_TYPE_MAP.get(rel.DataType, "未知类型"),
                    "targetId": fixed_target.target_id,
                    "targetName": fixed_target.target_name,
                    "targetType": fixed_target.target_type,
                    "deploymentStatus": fixed_target.deployment_status,
                    "alertStatus": fixed_target.alert_status,
                    "lastUpdateTime": fixed_target.last_update_time.isoformat() if fixed_target.last_update_time else None,
                })

        return {
            "data": {
                "items": items_list,
                "pagination": {"total": len(items_list), "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }

    except Exception as e:
        print(f"卫星固定目标查询内部错误: {e}")
        return {"code": 500, "message": "Internal Server Error"}


def query_ods_msg_cf_internal(params, target_type='normal', _internal_call=False):
    """ODS_MSG_CF观测需求数据查询内部函数 (DataType 2)"""
    try:
        if target_type == 'mobile':
            query = DWD_Mobile_Target_Rel.query
            table_model = DWD_Mobile_Target_Rel
        elif target_type == 'area':
            query = DWD_Area_Target_Rel.query
            table_model = DWD_Area_Target_Rel
        else:
            query = DWD_Fixed_Target_Rel.query
            table_model = DWD_Fixed_Target_Rel

        if params.get('start') and params.get('end'):
            # 确保 start 和 end 是日期对象
            query = query.filter(table_model.DataDate.between(params['start'].date(), params['end'].date()))
        if not params.get('targetId') and params.get('id'):
            params['targetId'] = params['id']
        if params.get('targetId'):
            query = query.filter(table_model.TargetID == params['targetId'])
        elif params.get('targetName'):
            query = query.filter(table_model.TargetName.like(f"%{params['targetName']}%"))
        if params.get('dataType'):
            query = query.filter(table_model.DataType.in_(params['dataType']))

        query = query.filter(table_model.DataType == 2)

        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)
        results = []
        total_count = 0

        # Join 操作
        if target_type == 'mobile':
            query = query.join(ODS_MSG_CF, ODS_MSG_CF.orderId == DWD_Mobile_Target_Rel.DataID)
        elif target_type == 'area':
            query = query.join(ODS_MSG_CF, ODS_MSG_CF.orderId == DWD_Area_Target_Rel.DataID)
        else:
            query = query.join(ODS_MSG_CF, ODS_MSG_CF.orderId == DWD_Fixed_Target_Rel.DataID)

        if not _internal_call:
            # 按 gatherStartTime 降序排序
            pagination = query.order_by(ODS_MSG_CF.gatherStartTime.desc()).paginate(page=page, per_page=page_size,
                                                                                    error_out=False)
            results = pagination.items
            total_count = pagination.total
        else:
            # 无分页，按 gatherStartTime 降序排序
            results = query.order_by(ODS_MSG_CF.gatherStartTime.desc()).all()


        items_list = []
        for rel in results:
            if rel.DataType == 2:
                cf_data = ODS_MSG_CF.query.filter_by(orderId=rel.DataID).first()
                if cf_data:
                    items_list.append({
                        "id": getattr(cf_data, "id", None),
                        "orderId": getattr(cf_data, "orderId", None),
                        "orderName": getattr(cf_data, "orderName", None),
                        "operatorName": getattr(cf_data, "operatorName", None),
                        "userName": getattr(cf_data, "userName", None),
                        "satelliteId": getattr(cf_data, "satelliteId", None),
                        "cameraId": getattr(cf_data, "cameraId", None),
                        "orderLevel": getattr(cf_data, "orderLevel", None),
                        "orderPriority": getattr(cf_data, "orderPriority", None),
                        "acquisitionType": getattr(cf_data, "acquisitionType", None),
                        "imageMode": getattr(cf_data, "imageMode", None),
                        "observationNo": getattr(cf_data, "observationNo", None),

                        "gatherStartTime": getattr(cf_data, "gatherStartTime", None),
                        "gatherEndTime": getattr(cf_data, "gatherEndTime", None),

                        "maxAverageCloud": getattr(cf_data, "maxAverageCloud", None),
                        "satPassType": getattr(cf_data, "satPassType", None),
                        "isQuickProcess": getattr(cf_data, "isQuickProcess", None),
                        "allowMerge": getattr(cf_data, "allowMerge", None),
                        "targetCount": getattr(cf_data, "targetCount", None),

                        "maxRollAngle": float(cf_data.maxRollAngle) if cf_data.maxRollAngle is not None else None,
                        "maxPitchAngle": float(cf_data.maxPitchAngle) if cf_data.maxPitchAngle is not None else None,
                        "combineAngle": float(cf_data.combineAngle) if cf_data.combineAngle is not None else None,

                        "overlapRate": getattr(cf_data, "overlapRate", None),
                        "targetId": getattr(cf_data, "targetId", None),
                        "targetName": getattr(cf_data, "targetName", None),
                        "areaLeftUpLon": getattr(cf_data, "areaLeftUpLon", None),
                        "areaLeftUpLat": getattr(cf_data, "areaLeftUpLat", None),
                        "areaRightDownLon": getattr(cf_data, "areaRightDownLon", None),
                        "areaRightDownLat": getattr(cf_data, "areaRightDownLat", None),

                        "centerLon": getattr(cf_data, "centerLon", None),
                        "centerLat": getattr(cf_data, "centerLat", None),
                        "length": getattr(cf_data, "length", None),
                        "forwardPitchAngle": getattr(cf_data, "forwardPitchAngle", None),
                        "centerPitchAngle": getattr(cf_data, "centerPitchAngle", None),
                        "backPitchAngle": getattr(cf_data, "backPitchAngle", None),
                        "alongTrackLength": getattr(cf_data, "alongTrackLength", None),
                        "centerModeArea": getattr(cf_data, "centerModeArea", None),

                        "arrayAlgorithm": getattr(cf_data, "arrayAlgorithm", None),
                        "framePerSecond": getattr(cf_data, "framePerSecond", None),
                        "arrayExpoTime": getattr(cf_data, "arrayExpoTime", None),
                        "azSidelobeSup": getattr(cf_data, "azSidelobeSup", None),
                        "ambguitySup": getattr(cf_data, "ambguitySup", None),
                        "multiLook": getattr(cf_data, "multiLook", None),
                        "speckleSup": getattr(cf_data, "speckleSup", None),
                        "videoProductResolution": getattr(cf_data, "videoProductResolution", None),
                        "productLevel": getattr(cf_data, "productLevel", None),
                        "earthModel": getattr(cf_data, "earthModel", None),
                        "mapProjection": getattr(cf_data, "mapProjection", None),
                        "resampleTechnique": getattr(cf_data, "resampleTechnique", None),
                        "productType": getattr(cf_data, "productType", None),
                        "sceneCount": getattr(cf_data, "sceneCount", None),
                        "pgProductFormat": getattr(cf_data, "pgProductFormat", None),

                        "taskType": getattr(cf_data, "taskType", None),
                        "isAuto": getattr(cf_data, "isAuto", None),
                        "productName": getattr(cf_data, "productName", None),
                        "sectorName": getattr(cf_data, "sectorName", None),
                        "cloudCoverage": getattr(cf_data, "cloudCoverage", None),
                        "overlapDegree": getattr(cf_data, "overlapDegree", None),
                        "overlapGProductAm": getattr(cf_data, "overlapGProductAm", None),

                        "status": getattr(cf_data, "status", None),
                        "reason": getattr(cf_data, "reason", None),
                        "insertTime": cf_data.insertTime.isoformat() if cf_data.insertTime else None,
                        "mgrsGrids": getattr(cf_data, "mgrsGrids", None),
                        "associationTag": getattr(cf_data, "associationTag", None),
                        "dataQualityResult": getattr(cf_data, "data_quality_result", None),
                        "dataQualityRangeResult": getattr(cf_data, "data_quality_range_result", None)
                    })
        if _internal_call:
            total_count = len(items_list)

        return {
            "data": {
                "items": items_list,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }

    except Exception as e:
        print(f"ODS_MSG_CF观测需求查询内部错误: {e}")
        return {"code": 500, "message": "Internal Server Error"}

def query_ods_msg_sl_plan_internal(params, target_type='normal', _internal_call=False):
    """ODS_MSG_SL_PLAN计划数据查询内部函数 (DataType 4)"""
    try:
        if target_type == 'mobile':
            query = DWD_Mobile_Target_Rel.query
            table_model = DWD_Mobile_Target_Rel
        elif target_type == 'area':
            query = DWD_Area_Target_Rel.query
            table_model = DWD_Area_Target_Rel
        else:
            query = DWD_Fixed_Target_Rel.query
            table_model = DWD_Fixed_Target_Rel

        if params.get('start') and params.get('end'):
            # 确保 start 和 end 是日期对象
            query = query.filter(table_model.DataDate.between(params['start'].date(), params['end'].date()))
        if not params.get('targetId') and params.get('id'):
            params['targetId'] = params['id']
        if params.get('targetId'):
            query = query.filter(table_model.TargetID == params['targetId'])
        elif params.get('targetName'):
            query = query.filter(table_model.TargetName.like(f"%{params['targetName']}%"))
        if params.get('dataType'):
            query = query.filter(table_model.DataType.in_(params['dataType']))

        query = query.filter(table_model.DataType == 4)

        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)
        results = []
        total_count = 0

        # 进行 join 操作
        if target_type == 'mobile':
            query = query.join(ODS_MSG_SL_PLAN, ODS_MSG_SL_PLAN.plan_id == DWD_Mobile_Target_Rel.DataID)
        elif target_type == 'area':
            query = query.join(ODS_MSG_SL_PLAN, ODS_MSG_SL_PLAN.plan_id == DWD_Area_Target_Rel.DataID)
        else:
            query = query.join(ODS_MSG_SL_PLAN, ODS_MSG_SL_PLAN.plan_id == DWD_Fixed_Target_Rel.DataID)

        if not _internal_call:
            # 按 messageCreateTime 字段降序排序
            pagination = query.order_by(ODS_MSG_SL_PLAN.message_create_time.desc()).paginate(page=page,
                                                                                           per_page=page_size,
                                                                                           error_out=False)
            results = pagination.items
            total_count = pagination.total
        else:
            # 无分页，按 messageCreateTime 字段降序排序
            results = query.order_by(ODS_MSG_SL_PLAN.message_create_time.desc()).all()

        items_list = []
        for rel in results:
            if rel.DataType == 4:
                sl_plan_data = ODS_MSG_SL_PLAN.query.filter_by(plan_id=rel.DataID).first()
                if sl_plan_data:
                    items_list.append({
                        "id": getattr(sl_plan_data, "id", None),
                        "planId": getattr(sl_plan_data, "plan_id", None),
                        "messageId": getattr(sl_plan_data, "message_id", None),
                        "messageType": getattr(sl_plan_data, "message_type", None),
                        "originator": getattr(sl_plan_data, "originator", None),
                        "recipient": getattr(sl_plan_data, "recipient", None),
                        "messageCreateTime": getattr(sl_plan_data, "message_create_time", None),
                        "taskId": getattr(sl_plan_data, "task_id", None),
                        "satelliteId": getattr(sl_plan_data, "satellite_id", None),
                        "planStartTime": getattr(sl_plan_data, "plan_start_time", None),
                        "planEndTime": getattr(sl_plan_data, "plan_end_time", None),
                        "earliestSatTaskUpdateTime": getattr(sl_plan_data, "earliest_sat_task_update_time", None),
                        "latestSatTaskUpdateTime": getattr(sl_plan_data, "latest_sat_task_update_time", None),
                        "isUrgentTask": getattr(sl_plan_data, "is_urgent_task", None),
                        "urgentTaskDeleteStartTime": getattr(sl_plan_data, "urgent_task_delete_start_time", None),
                        "urgentTaskDeleteEndTime": getattr(sl_plan_data, "urgent_task_delete_end_time", None),
                        "planningMode": getattr(sl_plan_data, "planning_mode", None),
                        "planCount": getattr(sl_plan_data, "plan_count", None),
                        "tmtcStationId": getattr(sl_plan_data, "tmtc_station_id", None),
                        "dataTransStationId": getattr(sl_plan_data, "data_trans_station_id", None),
                        "workMode": getattr(sl_plan_data, "work_mode", None),
                        "targetType": getattr(sl_plan_data, "target_type", None),
                        "acquisitionProperty": getattr(sl_plan_data, "acquisition_property", None),
                        "dataTransProperty": getattr(sl_plan_data, "data_trans_property", None),
                        "orbitId": getattr(sl_plan_data, "orbit_id", None),
                        "cameraId": getattr(sl_plan_data, "camera_id", None),
                        "metaTaskId": getattr(sl_plan_data, "meta_task_id", None),
                        "orderId": getattr(sl_plan_data, "order_id", None),
                        "targetId": getattr(sl_plan_data, "target_id", None),
                        "targetName": getattr(sl_plan_data, "target_name", None),
                        "surfaceReflectance": getattr(sl_plan_data, "surface_reflectance", None),
                        "imageStartTime": getattr(sl_plan_data, "image_start_time", None),
                        "imageEndTime": getattr(sl_plan_data, "image_end_time", None),
                        "imageMiddleTime": getattr(sl_plan_data, "image_middle_time", None),
                        "storageFileId": getattr(sl_plan_data, "storage_file_id", None),
                        "storageDeleteId": getattr(sl_plan_data, "storage_delete_id", None),
                        "parameterId": getattr(sl_plan_data, "parameter_id", None),
                        "storageReplayFileId": getattr(sl_plan_data, "storage_replay_file_id", None),
                        "transmissionAntennaId": getattr(sl_plan_data, "transmission_antenna_id", None),
                        "stationId": getattr(sl_plan_data, "station_id", None),
                        "stationCoord": getattr(sl_plan_data, "station_coord", None),
                        "dataTransType": getattr(sl_plan_data, "data_trans_type", None),
                        "transStartTime": getattr(sl_plan_data, "trans_start_time", None),
                        "transEndTime": getattr(sl_plan_data, "trans_end_time", None),
                        "frameRate": getattr(sl_plan_data, "frame_rate", None),
                        "arrayExpoTime": getattr(sl_plan_data, "array_expo_time", None),
                        "isAutoSet": getattr(sl_plan_data, "is_auto_set", None),
                        "algorithmSwitch": getattr(sl_plan_data, "algorithm_switch", None),
                        "filterLevel": getattr(sl_plan_data, "filter_level", None),
                        "gainP": getattr(sl_plan_data, "gain_p", None),
                        "gainB1": getattr(sl_plan_data, "gain_b1", None),
                        "gainB2": getattr(sl_plan_data, "gain_b2", None),
                        "gainB3": getattr(sl_plan_data, "gain_b3", None),
                        "gainB4": getattr(sl_plan_data, "gain_b4", None),
                        "tdiP": getattr(sl_plan_data, "tdi_p", None),
                        "tdiB1": getattr(sl_plan_data, "tdi_b1", None),
                        "tdiB2": getattr(sl_plan_data, "tdi_b2", None),
                        "tdiB3": getattr(sl_plan_data, "tdi_b3", None),
                        "tdiB4": getattr(sl_plan_data, "tdi_b4", None),
                        "ck11P": getattr(sl_plan_data, "ck11_p", None),
                        "cb11P": getattr(sl_plan_data, "cb11_p", None),
                        "ck11B1": getattr(sl_plan_data, "ck11_b1", None),
                        "cb11B1": getattr(sl_plan_data, "cb11_b1", None),
                        "ck11B2": getattr(sl_plan_data, "ck11_b2", None),
                        "cb11B2": getattr(sl_plan_data, "cb11_b2", None),
                        "ck11B3": getattr(sl_plan_data, "ck11_b3", None),
                        "cb11B3": getattr(sl_plan_data, "cb11_b3", None),
                        "ck11B4": getattr(sl_plan_data, "ck11_b4", None),
                        "cb11B4": getattr(sl_plan_data, "cb11_b4", None),
                        "integrationTime": getattr(sl_plan_data, "integration_time", None),
                        "stripNum": getattr(sl_plan_data, "strip_num", None),
                        "reason": getattr(sl_plan_data, "reason", None),
                        "cancel": getattr(sl_plan_data, "cancel", None),
                        "insertTime": sl_plan_data.insert_time.isoformat() if getattr(sl_plan_data, "insert_time",
                                                                                      None) else None,
                        "taskDataBlock": getattr(sl_plan_data, "task_data_block", None),
                        "mgrsGrids": getattr(sl_plan_data, "mgrs_grids", None),
                        "associationTag": getattr(sl_plan_data, "associationTag", 0),
                        "dqmUpdateTask": getattr(sl_plan_data, "dqm_update_task", None),
                        "dataQualityNullResult": getattr(sl_plan_data, "data_quality_null_result", None)
                    })

        if _internal_call:
            total_count = len(items_list)

        return {
            "data": {
                "items": items_list,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }

    except Exception as e:
        print(f"ODS_MSG_SL_PLAN计划查询内部错误: {e}")
        return {"code": 500, "message": "Internal Server Error"}


def query_ods_msg_st_plan_internal(params, target_type='normal', _internal_call=False):
    """ODS_MSG_ST_PLAN站计划数据查询内部函数 (DataType 3)"""
    try:
        if target_type == 'mobile':
            query = DWD_Mobile_Target_Rel.query
            table_model = DWD_Mobile_Target_Rel
        elif target_type == 'area':
            query = DWD_Area_Target_Rel.query
            table_model = DWD_Area_Target_Rel
        else:
            query = DWD_Fixed_Target_Rel.query
            table_model = DWD_Fixed_Target_Rel

        if params.get('start') and params.get('end'):
            # 确保 start 和 end 是日期对象
            query = query.filter(table_model.DataDate.between(params['start'].date(), params['end'].date()))
        if not params.get('targetId') and params.get('id'):
            params['targetId'] = params['id']
        if params.get('targetId'):
            query = query.filter(table_model.TargetID == params['targetId'])
        elif params.get('targetName'):
            query = query.filter(table_model.TargetName.like(f"%{params['targetName']}%"))
        if params.get('dataType'):
            query = query.filter(table_model.DataType.in_(params['dataType']))
        query = query.filter(table_model.DataType == 3)

        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)
        results = []
        total_count = 0

        # 进行 join 操作
        if target_type == 'mobile':
            query = query.join(ODS_MSG_ST_PLAN, ODS_MSG_ST_PLAN.taskId == DWD_Mobile_Target_Rel.DataID)
        elif target_type == 'area':
            query = query.join(ODS_MSG_ST_PLAN, ODS_MSG_ST_PLAN.taskId == DWD_Area_Target_Rel.DataID)
        else:
            query = query.join(ODS_MSG_ST_PLAN, ODS_MSG_ST_PLAN.taskId == DWD_Fixed_Target_Rel.DataID)

        if not _internal_call:
            # 按 messageCreateTime 字段降序排序
            pagination = query.order_by(ODS_MSG_ST_PLAN.messageCreateTime.desc()).paginate(page=page,
                                                                                           per_page=page_size,
                                                                                           error_out=False)
            results = pagination.items
            total_count = pagination.total
        else:
            # 无分页，按 messageCreateTime 字段降序排序
            results = query.order_by(ODS_MSG_ST_PLAN.messageCreateTime.desc()).all()

        items_list = []
        for rel in results:
            if rel.DataType == 3:
                st_plan_data = ODS_MSG_ST_PLAN.query.filter_by(taskId=rel.DataID).first()
                if st_plan_data:
                    items_list.append({
                        "id": getattr(st_plan_data, "id", None),
                        "taskId": getattr(st_plan_data, "taskId", None),
                        "messageId": getattr(st_plan_data, "messageId", None),
                        "messageType": getattr(st_plan_data, "messageType", None),
                        "originator": getattr(st_plan_data, "originator", None),
                        "recipient": getattr(st_plan_data, "recipient", None),
                        "messageCreateTime": getattr(st_plan_data, "messageCreateTime", None),
                        "orderId": getattr(st_plan_data, "orderId", None),
                        "stationStatus": getattr(st_plan_data, "stationStatus", None),
                        "operatorName": getattr(st_plan_data, "operatorName", None),
                        "isRanging": getattr(st_plan_data, "isRanging", None),
                        "rangingStartTime": getattr(st_plan_data, "rangingStartTime", None),
                        "rangingEndTime": getattr(st_plan_data, "rangingEndTime", None),
                        "captureStartTime": getattr(st_plan_data, "captureStartTime", None),
                        "captureEndTime": getattr(st_plan_data, "captureEndTime", None),
                        "startReceiveTime": getattr(st_plan_data, "startReceiveTime", None),
                        "endReceiveTime": getattr(st_plan_data, "endReceiveTime", None),
                        "tmStartReceiveTime": getattr(st_plan_data, "tmStartReceiveTime", None),
                        "tmEndReceiveTime": getattr(st_plan_data, "tmEndReceiveTime", None),
                        "tcStartReceiveTime": getattr(st_plan_data, "tcStartReceiveTime", None),
                        "tcEndReceiveTime": getattr(st_plan_data, "tcEndReceiveTime", None),
                        "satelliteId": getattr(st_plan_data, "satelliteId", None),
                        "stationId": getattr(st_plan_data, "stationId", None),
                        "channelNum": getattr(st_plan_data, "channelNum", None),
                        "orbitId": getattr(st_plan_data, "orbitId", None),
                        "translateMode": getattr(st_plan_data, "translateMode", None),
                        "reason": getattr(st_plan_data, "reason", None),
                        "cancel": getattr(st_plan_data, "cancel", None),
                        "insertTime": st_plan_data.insertTime.isoformat() if st_plan_data.insertTime else None,
                        "associationTag": getattr(st_plan_data, "associationTag", 0),
                        "dqmUpdateTask": getattr(st_plan_data, "dqm_update_task", None),
                        "dataQualityRangeResult": getattr(st_plan_data, "data_quality_range_result", None),
                        "dataQualityNullResult": getattr(st_plan_data, "data_quality_null_result", None)
                    })

        if _internal_call:
            total_count = len(items_list)

        return {
            "data": {
                "items": items_list,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }

    except Exception as e:
        print(f"ODS_MSG_ST_PLAN站计划查询内部错误: {e}")
        return {"code": 500, "message": "Internal Server Error"}


def query_fdl_sur_production_internal(params, target_type='normal', _internal_call=False):
    """FDL_SUR_PRODUCTION测绘产品数据查询内部函数 (DataType 1)"""
    try:
        if target_type == 'mobile':
            query = DWD_Mobile_Target_Rel.query
            table_model = DWD_Mobile_Target_Rel
        elif target_type == 'area':
            query = DWD_Area_Target_Rel.query
            table_model = DWD_Area_Target_Rel
        else:
            query = DWD_Fixed_Target_Rel.query
            table_model = DWD_Fixed_Target_Rel

        if params.get('start') and params.get('end'):
            # 确保 start 和 end 是日期对象
            query = query.filter(table_model.DataDate.between(params['start'].date(), params['end'].date()))
        if not params.get('targetId') and params.get('id'):
            params['targetId'] = params['id']
        if params.get('targetId'):
            query = query.filter(table_model.TargetID == params['targetId'])
        elif params.get('targetName'):
            query = query.filter(table_model.TargetName.like(f"%{params['targetName']}%"))
        if params.get('dataType'):
            query = query.filter(table_model.DataType.in_(params['dataType']))

        query = query.filter(table_model.DataType == 1)

        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)
        results = []
        total_count = 0

        # Join logic
        if target_type == 'mobile':
            query = query.join(FDL_SUR_PRODUCTION, FDL_SUR_PRODUCTION.data_id == DWD_Mobile_Target_Rel.DataID)
        elif target_type == 'area':
            query = query.join(FDL_SUR_PRODUCTION, FDL_SUR_PRODUCTION.data_id == DWD_Area_Target_Rel.DataID)
        else:
            query = query.join(FDL_SUR_PRODUCTION, FDL_SUR_PRODUCTION.data_id == DWD_Fixed_Target_Rel.DataID)

        if not _internal_call:
            # Sorting by `image_start_date` in descending order
            pagination = query.order_by(FDL_SUR_PRODUCTION.image_start_date.desc()).paginate(page=page,
                                                                                             per_page=page_size,
                                                                                             error_out=False)
            results = pagination.items
            total_count = pagination.total
        else:
            # Without pagination, return all results sorted by `image_start_date`
            results = query.order_by(FDL_SUR_PRODUCTION.image_start_date.desc()).all()

        items_list = []
        for rel in results:
            if rel.DataType == 1:
                sur_data = FDL_SUR_PRODUCTION.query.filter_by(data_id=rel.DataID).first()
                # sur_data = FDL_SUR_PRODUCTION.query.filter_by(data_id=rel.DataID).order_by(FDL_SUR_PRODUCTION.image_start_date.desc()).first()
                print(1111)
                if sur_data:
                    items_list.append({
                        "id": sur_data.id,
                        "dataId": sur_data.data_id,
                        "satelliteId": sur_data.satellite_id,
                        "sensorId": sur_data.sensor_id,
                        "productLevel": sur_data.product_level,
                        "graphName": sur_data.graph_name,
                        "imageStartDate": sur_data.image_start_date.isoformat() if sur_data.image_start_date else None,
                        "imageEndDate": sur_data.image_end_date.isoformat() if sur_data.image_end_date else None,
                        "productionStation": sur_data.production_station,
                        "dataFormat": sur_data.data_format,
                        "productDate": sur_data.product_date.isoformat() if sur_data.product_date else None,
                        "pixelSpacing": sur_data.pixel_spacing,
                        "imageMode": sur_data.image_mode,
                        "centerLatitude": sur_data.center_latitude,
                        "centerLongitude": sur_data.center_longitude,
                        "productId": sur_data.product_id,
                        "dataSize": sur_data.data_size,
                        "lowerLeftLongitude": sur_data.lower_left_longitude,
                        "lowerLeftLatitude": sur_data.lower_left_latitude,
                        "upperLeftLongitude": sur_data.upper_left_longitude,
                        "upperLeftLatitude": sur_data.upper_left_latitude,
                        "upperRightLongitude": sur_data.upper_right_longitude,
                        "upperRightLatitude": sur_data.upper_right_latitude,
                        "lowerRightLongitude": sur_data.lower_right_longitude,
                        "lowerRightLatitude": sur_data.lower_right_latitude,
                        "datum": sur_data.datum,
                        "heightDatum": sur_data.height_datum,
                        "archiveDate": sur_data.archive_date.isoformat() if sur_data.archive_date else None,
                        "favoritesFlag": sur_data.favorites_flag,
                        "recycleFlag": sur_data.recycle_flag,
                        "dataPath": sur_data.data_path,
                        "thumb": sur_data.thumb,
                        "thumbId": sur_data.thumb_id,
                        "browse": sur_data.browse,
                        "browseId": sur_data.browse_id,
                        "deadTime": sur_data.dead_time,
                        "sensitiveFlag": sur_data.sensitive_flag,
                        "dssFlag": sur_data.dss_flag,
                        "idsFlag": sur_data.ids_flag,
                        "taskId": sur_data.task_id,
                        "spatial": parse_geometry_field(sur_data.spatial) if sur_data.spatial else None,
                        "downloadCount": sur_data.download_count,
                        "downloadSize": sur_data.download_size,
                        "dataDetail": sur_data.data_detail,
                        "overdueTime": sur_data.overdue_time.isoformat() if sur_data.overdue_time else None,
                        "createDept": sur_data.create_dept,
                        "createBy": sur_data.create_by,
                        "createTime": sur_data.create_time.isoformat() if sur_data.create_time else None,
                        "updateBy": sur_data.update_by,
                        "updateTime": sur_data.update_time.isoformat() if sur_data.update_time else None,
                        "orderId": sur_data.order_id,
                        "fileName": sur_data.file_name,
                        "jobId": sur_data.job_id,
                        "cityFlag": sur_data.city_flag,
                        "countryFlag": sur_data.country_flag,
                        "provinceFlag": sur_data.province_flag,
                        "dmsStoreFlag": sur_data.dms_store_flag,
                        "areaTarget": sur_data.area_target,
                        "targetName": sur_data.target_name,
                        "insertTime": sur_data.insert_time.isoformat() if sur_data.insert_time else None,
                        "fileId": sur_data.file_id,
                        "mgrsGrids": sur_data.mgrs_grids,
                        "associationTag": sur_data.associationTag,
                        "batchJobId": sur_data.batch_job_id,
                        "batchJobTime": sur_data.batch_job_time.isoformat() if sur_data.batch_job_time else None,
                        "pkId": sur_data.pk_id,
                        "dataQualityResult": sur_data.data_quality_result,
                        "dataQualityGfxjcResult": sur_data.data_quality_gfxjc_result,
                        "dataQualityRangeResult": sur_data.data_quality_range_result,
                        "dataQualityNullResult": sur_data.data_quality_null_result,
                        "dataQualityYzxResult": sur_data.data_quality_yzx_result
                    })

        if _internal_call:
            total_count = len(items_list)

        return {
            "data": {
                "items": items_list,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }
    except Exception as e:
        print(f"FDL_SUR_PRODUCTION测绘产品查询内部错误: {e}")
        return {"code": 500, "message": "Internal Server Error"}

def query_ods_text_info_internal(params, target_type='normal', _internal_call=False):
    """ODS_TEXT_INFO文本信息数据查询内部函数 (DataType 5)"""
    try:
        if target_type == 'mobile':
            query = DWD_Mobile_Target_Rel.query
            table_model = DWD_Mobile_Target_Rel
        elif target_type == 'area':
            query = DWD_Area_Target_Rel.query
            table_model = DWD_Area_Target_Rel
        else:
            query = DWD_Fixed_Target_Rel.query
            table_model = DWD_Fixed_Target_Rel

        if params.get('start') and params.get('end'):
            # 确保 start 和 end 是日期对象
            query = query.filter(table_model.DataDate.between(params['start'].date(), params['end'].date()))
        if not params.get('targetId') and params.get('id'):
            params['targetId'] = params['id']
        if params.get('targetId'):
            query = query.filter(table_model.TargetID == params['targetId'])
        elif params.get('targetName'):
            query = query.filter(table_model.TargetName.like(f"%{params['targetName']}%"))
        if params.get('dataType'):
            query = query.filter(table_model.DataType.in_(params['dataType']))

        query = query.filter(table_model.DataType == 5)

        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)
        results = []
        total_count = 0

        if target_type == 'mobile':
            query = query.join(ODS_TEXT_INFO, ODS_TEXT_INFO.id == DWD_Mobile_Target_Rel.DataID)
        elif target_type == 'area':
            query = query.join(ODS_TEXT_INFO, ODS_TEXT_INFO.id == DWD_Area_Target_Rel.DataID)
        else:
            query = query.join(ODS_TEXT_INFO, ODS_TEXT_INFO.id == DWD_Fixed_Target_Rel.DataID)

        # 先根据 createTime 排序
        if not _internal_call:
            pagination = query.order_by(ODS_TEXT_INFO.startTime.desc()).paginate(page=page, per_page=page_size,
                                                                                  error_out=False)
            results = pagination.items
            total_count = pagination.total
        else:
            results = query.order_by(ODS_TEXT_INFO.startTime.desc()).all()
        items_list = []
        for rel in results:
            if rel.DataType == 5:
                # print(22222)
                # print(rel.DataID)
                text_data = ODS_TEXT_INFO.query.filter_by(id=rel.DataID).first()
                if text_data:
                    items_list.append({
                        "id": getattr(text_data, "id", None),
                        "title": getattr(text_data, "title", None),
                        "abstract": getattr(text_data, "abstract", None),
                        "keywords": getattr(text_data, "keywords", None),
                        "description": getattr(text_data, "description", None),
                        "areaTarget": getattr(text_data, "area_target", None),
                        "targetName": getattr(text_data, "target_name", None),
                        "targetType": getattr(text_data, "targetType", None),
                        "startTime": getattr(text_data, "startTime", None),
                        "endTime": getattr(text_data, "endTime", None),
                        "createTime": getattr(text_data.createTime, "isoformat", lambda: None)(),
                        "newsFilePath": getattr(text_data, "news_file_path", None),
                        "insertTime": getattr(text_data.insert_time, "isoformat", lambda: None)(),
                        "fileId": getattr(text_data, "file_id", None),
                        "associationTag": getattr(text_data, "associationTag", None)
                    })
        if _internal_call:
            total_count = len(items_list)

        return {
            "data": {
                "items": items_list,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }
    except Exception as e:
        print(f"ODS_TEXT_INFO文本信息查询内部错误: {e}")
        return {"code": 500, "message": "Internal Server Error"}

def query_fdl_web_crawled_internal(params, target_type='normal', _internal_call=False):
    """FDL_WEB_CRAWLED网络爬取数据查询内部函数 (DataType 6)"""
    try:
        if target_type == 'mobile':
            query = DWD_Mobile_Target_Rel.query
            table_model = DWD_Mobile_Target_Rel
        elif target_type == 'area':
            query = DWD_Area_Target_Rel.query
            table_model = DWD_Area_Target_Rel
        else:
            query = DWD_Fixed_Target_Rel.query
            table_model = DWD_Fixed_Target_Rel

        if params.get('start') and params.get('end'):
            # 确保 start 和 end 是日期对象
            query = query.filter(table_model.DataDate.between(params['start'].date(), params['end'].date()))
        if not params.get('targetId') and params.get('id'):
            params['targetId'] = params['id']
        if params.get('targetId'):
            query = query.filter(table_model.TargetID == params['targetId'])
        elif params.get('targetName'):
            query = query.filter(table_model.TargetName.like(f"%{params['targetName']}%"))
        if params.get('dataType'):
            query = query.filter(table_model.DataType.in_(params['dataType']))

        query = query.filter(table_model.DataType == 6)

        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)
        results = []
        total_count = 0

        # 进行 join 操作
        if target_type == 'mobile':
            query = query.join(FDL_WEB_CRAWLED, FDL_WEB_CRAWLED.data_id == DWD_Mobile_Target_Rel.DataID)
        elif target_type == 'area':
            query = query.join(FDL_WEB_CRAWLED, FDL_WEB_CRAWLED.data_id == DWD_Area_Target_Rel.DataID)
        else:
            query = query.join(FDL_WEB_CRAWLED, FDL_WEB_CRAWLED.data_id == DWD_Fixed_Target_Rel.DataID)

        if not _internal_call:
            # ✅ 修改点：按 news_date 字段降序排序（替代原 insert_time）
            pagination = query.order_by(FDL_WEB_CRAWLED.news_date.desc()).paginate(page=page,
                                                                                    per_page=page_size,
                                                                                    error_out=False)
            results = pagination.items
            total_count = pagination.total
        else:
            # ✅ 修改点：无分页时也按 news_date 降序排序
            results = query.order_by(FDL_WEB_CRAWLED.news_date.desc()).all()

        items_list = []
        for rel in results:
            if rel.DataType == 6:
                web_data = FDL_WEB_CRAWLED.query.filter_by(data_id=rel.DataID).first()
                if web_data:
                    items_list.append({
                        "id": str(web_data.id),  # 确保使用的是 id
                        "dataId": web_data.data_id,
                        "site": web_data.site,
                        "source": web_data.source,
                        "title": web_data.title,
                        "abstract": web_data.abstract,
                        "keywords": web_data.keywords,
                        "description": web_data.description,
                        "url": web_data.url,
                        "targetName": web_data.target_name,
                        "targetType": web_data.targetType,
                        "areaTarget": web_data.area_target,
                        "newsDate": web_data.news_date.isoformat() if web_data.news_date else None,
                        "imageUrl": web_data.imageurl,
                        "newsFilePath": web_data.news_file_path,
                        "insertTime": web_data.insert_time.isoformat() if web_data.insert_time else None,
                        "fileId": web_data.file_id,
                        "mgrsGrids": web_data.mgrs_grids,
                        "associationTag": web_data.associationTag  # 新增 associationTag 字段
                    })

        if _internal_call:
            total_count = len(items_list)

        return {
            "data": {
                "items": items_list,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }
    except Exception as e:
        print(f"FDL_WEB_CRAWLED网络爬取查询内部错误: {e}")
        return {"code": 500, "message": "Internal Server Error"}

@ar_bp.route('/satellite-multi-association', methods=['POST'])
def query_satellite_multi_association():
    """卫星与多种数据类型的关联接口"""
    request_schema = SatelliteAssociationRequestSchema()
    try:
        params = request_schema.load(request.get_json())
    except ValidationError as err:
        return jsonify({"code": 400, "message": "参数校验失败", "errors": err.messages}), 400
    except Exception:
        return jsonify({"code": 400, "message": "请求体必须是JSON格式"}), 400

    try:
        # 获取查询的 dataTypes，默认是空列表
        data_types = params.get('dataType', [])
        result_items = []
        total_items = 0

        # EO影像数据（DataType 0）
        if 0 in data_types:
            eo_images_result = query_satellite_eo_images_internal(params)
            if eo_images_result['code'] == 200:
                eo_images_items = eo_images_result['data']['items']
                total_items += len(eo_images_items)
                for item in eo_images_items:
                    item['dataType'] = 0
                    item['dataTypeName'] = "卫星影像产品数据"
                    result_items.append(item)

        # 固定目标数据（根据合适的dataType值）
        if 1 in data_types:  # 假设1或2表示固定目标，您可以根据实际dataType调整
            fixed_target_result = query_satellite_fixed_targets_internal(params)
            if fixed_target_result['code'] == 200:
                fixed_target_items = fixed_target_result['data']['items']
                total_items += len(fixed_target_items)
                for item in fixed_target_items:
                    item['dataType'] = 1
                    item['dataTypeName'] = "卫星固定目标数据"
                    result_items.append(item)

        # 产品信息数据（DataType 8）
        if 8 in data_types:
            product_result = query_satellite_product_information_internal(params)
            if product_result['code'] == 200:
                product_items = product_result['data']['items']
                total_items += len(product_items)
                for item in product_items:
                    item['dataType'] = 8
                    item['dataTypeName'] = "卫星解译简报情报产品"
                    result_items.append(item)

        # 分页数据处理
        page = params['control'].get('page', 1)
        page_size = params['control'].get('pageSize', 5)
        start_index = (page - 1) * page_size
        end_index = start_index + page_size

        # 对结果按分页要求进行切割
        paginated_items = result_items[start_index:end_index]

        # 返回结果
        final_data = {
            "data": {
                "items": paginated_items,
                "pagination": {
                    "total": total_items,
                    "pageNo": page,
                    "pageSize": page_size
                }
            },
            "code": 200,
            "message": "success"
        }

        return jsonify(final_data)

    except Exception as e:
        print(f"服务器内部错误: {e}")
        print(traceback.format_exc())
        return jsonify({"code": 500, "message": "Internal Server Error"}), 500

def query_event_msg_cf_internal(params, _internal_call=False):
    """ODS_MSG_CF采集单数据查询内部函数(DataType 2)"""
    try:
        query = dwd_event_rel.query
        table_model = dwd_event_rel
        if params.get('start') and params.get('end'):
            query = query.filter(table_model.StartTime.between(params['start'].date(), params['end'].date()))
            query = query.filter(
                or_(
                    table_model.EndTime.between(params['start'].date(), params['end'].date()),
                    table_model.EndTime == None
                )
            )
        if params.get('eventId'):
            query = query.filter(table_model.EventID == params['eventId'])
        if params.get('abstract'):
            # 模糊搜索 abstract 字段，不区分大小写
            query = query.filter(table_model.abstract.ilike(f"%{params['abstract']}%"))
        if params.get('keywords'):
            # 模糊搜索 KeyWords 字段，不区分大小写
            query = query.filter(table_model.KeyWords.ilike(f"%{params['keywords']}%"))
        query = query.filter(table_model.DataType == 2)

        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)
        results = []
        total_count = 0

        if not _internal_call:
            pagination = query.paginate(page=page, per_page=page_size, error_out=False)
            results = pagination.items
            total_count = pagination.total
        else:
            results = query.all()

        print(results) # 打印查询结果

        items_list = []
        for rel in results:
            if rel.DataType == 2:
                cf_data = ODS_MSG_CF.query.filter_by(orderId=str(rel.DataID)).first()
                if cf_data:
                    items_list.append({
                        "id": cf_data.id,
                        "orderId": cf_data.orderId,
                        "orderName": cf_data.orderName,
                        "operatorName": cf_data.operatorName,
                        "userName": cf_data.userName,
                        "satelliteId": cf_data.satelliteId,
                        "cameraId": cf_data.cameraId,
                        "orderLevel": cf_data.orderLevel,
                        "orderPriority": cf_data.orderPriority,
                        "acquisitionType": cf_data.acquisitionType,
                        "imageMode": cf_data.imageMode,
                        "observationNo": cf_data.observationNo,
                        "gatherStartTime": cf_data.gatherStartTime,
                        "gatherEndTime": cf_data.gatherEndTime,
                        "maxAverageCloud": cf_data.maxAverageCloud,
                        "satPassType": cf_data.satPassType,
                        "isQuickProcess": cf_data.isQuickProcess,
                        "allowMerge": cf_data.allowMerge,
                        "targetCount": cf_data.targetCount,
                        "maxRollAngle": float(cf_data.maxRollAngle) if cf_data.maxRollAngle is not None else None,
                        "maxPitchAngle": float(cf_data.maxPitchAngle) if cf_data.maxPitchAngle is not None else None,
                        "combineAngle": float(cf_data.combineAngle) if cf_data.combineAngle is not None else None,
                        "overlapRate": cf_data.overlapRate,
                        "targetId": cf_data.targetId,
                        "targetName": cf_data.targetName,
                        "areaLeftUpLon": cf_data.areaLeftUpLon,
                        "areaLeftUpLat": cf_data.areaLeftUpLat,
                        "areaRightDownLon": cf_data.areaRightDownLon,
                        "areaRightDownLat": cf_data.areaRightDownLat,
                        "centerLon": cf_data.centerLon,
                        "centerLat": cf_data.centerLat,
                        "length": cf_data.length,
                        "forwardPitchAngle": cf_data.forwardPitchAngle,
                        "centerPitchAngle": cf_data.centerPitchAngle,
                        "backPitchAngle": cf_data.backPitchAngle,
                        "alongTrackLength": cf_data.alongTrackLength,
                        "centerModeArea": cf_data.centerModeArea.decode('utf-8') if isinstance(cf_data.centerModeArea,
                                                                                               bytes) else cf_data.centerModeArea,
                        "arrayAlgorithm": cf_data.arrayAlgorithm,
                        "framePerSecond": cf_data.framePerSecond,
                        "arrayExpoTime": cf_data.arrayExpoTime,
                        "azSidelobeSup": cf_data.azSidelobeSup,
                        "ambiguitySup": cf_data.ambguitySup,  # 修正拼写，和类字段一致
                        "multiLook": cf_data.multiLook,
                        "speckleSup": cf_data.speckleSup,
                        "videoProductResolution": cf_data.videoProductResolution,
                        "productLevel": cf_data.productLevel,
                        "earthModel": cf_data.earthModel,
                        "mapProjection": cf_data.mapProjection,
                        "resampleTechnique": cf_data.resampleTechnique,
                        "productType": cf_data.productType,
                        "sceneCount": cf_data.sceneCount,
                        "pgProductFormat": cf_data.pgProductFormat,
                        "taskType": cf_data.taskType,
                        "isAuto": cf_data.isAuto,
                        "productName": cf_data.productName,
                        "sectorName": cf_data.sectorName,
                        "cloudCoverage": cf_data.cloudCoverage,
                        "overlapDegree": cf_data.overlapDegree,
                        "overlapGProductAm": cf_data.overlapGProductAm,
                        "status": cf_data.status,
                        "reason": cf_data.reason,
                        "insertTime": cf_data.insertTime.isoformat() if cf_data.insertTime else None,
                        "mgrsGrids": cf_data.mgrsGrids.decode('utf-8') if isinstance(cf_data.mgrsGrids,
                                                                                     bytes) else cf_data.mgrsGrids,
                        "associationTag": cf_data.associationTag,
                        "dataQualityResult": cf_data.data_quality_result,
                        "dataQmualityRangeResult": cf_data.data_quality_range_result,
                    })
        if _internal_call:
            total_count = len(items_list)

        return {
            "data": {
                "items": items_list,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }
    except Exception as e:
        print(f"ODS_MSG_CF采集单数据信息查询内部错误: {e}")
        return {"code": 500, "message": "Internal Server Error"}

def query_event_msg_st_plan_internal(params, _internal_call=False):
    """ODS_MSG_ST_PLAN站工作计划数据查询内部函数(DataType 3)"""
    try:
        query = dwd_event_rel.query
        table_model = dwd_event_rel
        if params.get('start') and params.get('end'):
            query = query.filter(table_model.StartTime.between(params['start'].date(), params['end'].date()))
            query = query.filter(
                or_(
                    table_model.EndTime.between(params['start'].date(), params['end'].date()),
                    table_model.EndTime == None
                )
            )
        if params.get('eventId'):
            query = query.filter(table_model.EventID == params['eventId'])
        if params.get('abstract'):
            # 模糊搜索 abstract 字段，不区分大小写
            query = query.filter(table_model.abstract.ilike(f"%{params['abstract']}%"))
        if params.get('keywords'):
            # 模糊搜索 KeyWords 字段，不区分大小写
            query = query.filter(table_model.KeyWords.ilike(f"%{params['keywords']}%"))
        query = query.filter(table_model.DataType == 3)

        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)
        results = []
        total_count = 0

        if not _internal_call:
            pagination = query.paginate(page=page, per_page=page_size, error_out=False)
            results = pagination.items
            total_count = pagination.total
        else:
            results = query.all()

        print(results) # 打印查询结果

        items_list = []
        for rel in results:
            if rel.DataType == 3:
                st_plan_data = ODS_MSG_ST_PLAN.query.filter_by(taskId=rel.DataID).first()
                if st_plan_data:
                    items_list.append({
                        "id": st_plan_data.id,
                        "taskId": st_plan_data.taskId,
                        "messageId": st_plan_data.messageId,
                        "messageType": st_plan_data.messageType,
                        "originator": st_plan_data.originator,
                        "recipient": st_plan_data.recipient,
                        "messageCreateTime": st_plan_data.messageCreateTime,
                        "orderId": st_plan_data.orderId,
                        "stationStatus": st_plan_data.stationStatus,
                        "operatorName": st_plan_data.operatorName,
                        "isRanging": st_plan_data.isRanging,
                        "rangingStartTime": st_plan_data.rangingStartTime,
                        "rangingEndTime": st_plan_data.rangingEndTime,
                        "captureStartTime": st_plan_data.captureStartTime,
                        "captureEndTime": st_plan_data.captureEndTime,
                        "startReceiveTime": st_plan_data.startReceiveTime,
                        "endReceiveTime": st_plan_data.endReceiveTime,
                        "tmStartReceiveTime": st_plan_data.tmStartReceiveTime,
                        "tmEndReceiveTime": st_plan_data.tmEndReceiveTime,
                        "tcStartReceiveTime": st_plan_data.tcStartReceiveTime,
                        "tcEndReceiveTime": st_plan_data.tcEndReceiveTime,
                        "satelliteId": st_plan_data.satelliteId,
                        "stationId": st_plan_data.stationId,
                        "channelNum": st_plan_data.channelNum,
                        "orbitId": st_plan_data.orbitId,
                        "translateMode": st_plan_data.translateMode,
                        "reason": st_plan_data.reason,
                        "cancel": st_plan_data.cancel,
                        "insertTime": st_plan_data.insertTime.isoformat() if st_plan_data.insertTime else None,
                        "associationTag": str(
                            st_plan_data.associationTag) if st_plan_data.associationTag is not None else None,
                        "dqmUpdateTask": st_plan_data.dqm_update_task,
                        "dataQualityRangeResult": st_plan_data.data_quality_range_result,
                        "dataQualityNullResult": st_plan_data.data_quality_null_result
                    })

        if _internal_call:
            total_count = len(items_list)

        return {
            "data": {
                "items": items_list,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }
    except Exception as e:
        print(f"ODS_MSG_ST_PLAN站工作计划数据信息查询内部错误: {e}")
        return {"code": 500, "message": "Internal Server Error"}

def query_event_msg_sl_plan_internal(params, _internal_call=False):
    """ODS_MSG_SL_PLAN站工作计划数据查询内部函数(DataType 4)"""
    try:
        query = dwd_event_rel.query
        table_model = dwd_event_rel
        if params.get('start') and params.get('end'):
            query = query.filter(table_model.StartTime.between(params['start'].date(), params['end'].date()))
            query = query.filter(
                or_(
                    table_model.EndTime.between(params['start'].date(), params['end'].date()),
                    table_model.EndTime == None
                )
            )
        if params.get('eventId'):
            print(111)
            query = query.filter(table_model.EventID == params['eventId'])
        if params.get('abstract'):
            # 模糊搜索 abstract 字段，不区分大小写
            query = query.filter(table_model.abstract.ilike(f"%{params['abstract']}%"))
        if params.get('keywords'):
            # 模糊搜索 KeyWords 字段，不区分大小写
            query = query.filter(table_model.KeyWords.ilike(f"%{params['keywords']}%"))
        query = query.filter(table_model.DataType == 4)

        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)
        results = []
        total_count = 0
        if not _internal_call:
            pagination = query.paginate(page=page, per_page=page_size, error_out=False)
            results = pagination.items
            total_count = pagination.total
        else:
            results = query.all()

        print("here")
        print(results) # 打印查询结果

        items_list = []
        for rel in results:
            if rel.DataType == 4:
                sl_plan_data = ODS_MSG_SL_PLAN.query.filter_by(plan_id=rel.DataID).first()
                if sl_plan_data:
                    items_list.append({
                        "id": sl_plan_data.id,
                        "planId": sl_plan_data.plan_id,
                        "messageId": sl_plan_data.message_id,
                        "messageType": sl_plan_data.message_type,
                        "originator": sl_plan_data.originator,
                        "recipient": sl_plan_data.recipient,
                        "messageCreateTime": sl_plan_data.message_create_time,
                        "taskId": sl_plan_data.task_id,
                        "satelliteId": sl_plan_data.satellite_id,
                        "cameraId": sl_plan_data.camera_id,
                        "planStartTime": sl_plan_data.plan_start_time,
                        "planEndTime": sl_plan_data.plan_end_time,
                        "earliestSatTaskUpdateTime": sl_plan_data.earliest_sat_task_update_time,
                        "latestSatTaskUpdateTime": sl_plan_data.latest_sat_task_update_time,
                        "isUrgentTask": sl_plan_data.is_urgent_task,
                        "urgentTaskDeleteStartTime": sl_plan_data.urgent_task_delete_start_time,
                        "urgentTaskDeleteEndTime": sl_plan_data.urgent_task_delete_end_time,
                        "planningMode": sl_plan_data.planning_mode,
                        "planCount": sl_plan_data.plan_count,
                        "tmtcStationId": sl_plan_data.tmtc_station_id,
                        "dataTransStationId": sl_plan_data.data_trans_station_id,
                        "taskDataBlock": sl_plan_data.task_data_block,
                        "workMode": sl_plan_data.work_mode,
                        "targetType": sl_plan_data.target_type,
                        "acquisitionProperty": sl_plan_data.acquisition_property,
                        "dataTransProperty": sl_plan_data.data_trans_property,
                        "orbitId": sl_plan_data.orbit_id,
                        "metaTaskId": sl_plan_data.meta_task_id,
                        "orderId": sl_plan_data.order_id,
                        "targetId": sl_plan_data.target_id,
                        "targetName": sl_plan_data.target_name,
                        "surfaceReflectance": sl_plan_data.surface_reflectance,
                        "imageStartTime": sl_plan_data.image_start_time,
                        "imageEndTime": sl_plan_data.image_end_time,
                        "imageMiddleTime": sl_plan_data.image_middle_time,
                        "storageFileId": sl_plan_data.storage_file_id,
                        "storageDeleteId": sl_plan_data.storage_delete_id,
                        "parameterId": sl_plan_data.parameter_id,
                        "storageReplayFileId": sl_plan_data.storage_replay_file_id,
                        "transmissionAntennaId": sl_plan_data.transmission_antenna_id,
                        "stationId": sl_plan_data.station_id,
                        "stationCoord": sl_plan_data.station_coord,
                        "dataTransType": sl_plan_data.data_trans_type,
                        "transStartTime": sl_plan_data.trans_start_time,
                        "transEndTime": sl_plan_data.trans_end_time,
                        "frameRate": sl_plan_data.frame_rate,
                        "arrayExpoTime": sl_plan_data.array_expo_time,
                        "isAutoSet": sl_plan_data.is_auto_set,
                        "algorithmSwitch": sl_plan_data.algorithm_switch,
                        "filterLevel": sl_plan_data.filter_level,
                        "gainP": sl_plan_data.gain_p,
                        "gainB1": sl_plan_data.gain_b1,
                        "gainB2": sl_plan_data.gain_b2,
                        "gainB3": sl_plan_data.gain_b3,
                        "gainB4": sl_plan_data.gain_b4,
                        "tdiP": sl_plan_data.tdi_p,
                        "tdiB1": sl_plan_data.tdi_b1,
                        "tdiB2": sl_plan_data.tdi_b2,
                        "tdiB3": sl_plan_data.tdi_b3,
                        "tdiB4": sl_plan_data.tdi_b4,
                        "ck11P": sl_plan_data.ck11_p,
                        "cb11P": sl_plan_data.cb11_p,
                        "ck11B1": sl_plan_data.ck11_b1,
                        "cb11B1": sl_plan_data.cb11_b1,
                        "ck11B2": sl_plan_data.ck11_b2,
                        "cb11B2": sl_plan_data.cb11_b2,
                        "ck11B3": sl_plan_data.ck11_b3,
                        "cb11B3": sl_plan_data.cb11_b3,
                        "ck11B4": sl_plan_data.ck11_b4,
                        "cb11B4": sl_plan_data.cb11_b4,
                        "integrationTime": sl_plan_data.integration_time,
                        "stripNum": sl_plan_data.strip_num,
                        "reason": sl_plan_data.reason,
                        "cancel": sl_plan_data.cancel,
                        "insertTime": sl_plan_data.insert_time.isoformat() if sl_plan_data.insert_time else None,
                        "mgrsGrids": sl_plan_data.mgrs_grids,
                        "associationTag": str(
                            sl_plan_data.associationTag) if sl_plan_data.associationTag is not None else None,
                        "dqmUpdateTask": sl_plan_data.dqm_update_task,
                        "dataQualityNullResult": sl_plan_data.data_quality_null_result
                    })
        if _internal_call:
            total_count = len(items_list)

        return {
            "data": {
                "items": items_list,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }
    except Exception as e:
        print(f"ODS_MSG_SL_PLAN卫星工作计划数据信息查询内部错误: {e}")
        return {"code": 500, "message": "Internal Server Error"}


def query_event_text_info_internal(params, _internal_call=False):
    """ODS_TEXT_INFO文本信息数据查询内部函数 (DataType 5)"""
    try:
        print(112211)
        query = dwd_event_rel.query
        table_model = dwd_event_rel
        if params.get('start') and params.get('end'):
            query = query.filter(table_model.StartTime.between(params['start'].date(), params['end'].date()))
            query = query.filter(
                or_(
                    table_model.EndTime.between(params['start'].date(), params['end'].date()),
                    table_model.EndTime == None
                )
            )
        if params.get('eventId'):
            query = query.filter(table_model.EventID == params['eventId'])
        if params.get('abstract'):
            # 模糊搜索 abstract 字段，不区分大小写
            query = query.filter(table_model.abstract.ilike(f"%{params['abstract']}%"))
        if params.get('keywords'):
            # 模糊搜索 KeyWords 字段，不区分大小写
            query = query.filter(table_model.KeyWords.ilike(f"%{params['keywords']}%"))
        query = query.filter(table_model.DataType == 5)

        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)
        results = []
        total_count = 0

        if not _internal_call:
            pagination = query.paginate(page=page, per_page=page_size, error_out=False)
            results = pagination.items
            total_count = pagination.total
        else:
            results = query.all()

        print(results) # 打印查询结果

        items_list = []
        for rel in results:
            if rel.DataType == 5:
                text_data = ODS_TEXT_INFO.query.filter_by(id=rel.DataID).first()
                if text_data:
                    items_list.append({
                        "id": text_data.id,
                        "title": text_data.title,
                        "abstract": text_data.abstract,
                        "keywords": text_data.keywords,
                        "description": text_data.description,
                        "areaTarget": text_data.area_target,  # 新增字段
                        "targetName": text_data.target_name,
                        "targetType": text_data.targetType,  # 从 dataTypes 重命名而来
                        "startTime": text_data.startTime,
                        "endTime": text_data.endTime,
                        "createTime": text_data.createTime.isoformat() if text_data.createTime else None,
                        "newsFilePath": text_data.news_file_path,  # 新增字段
                        "insertTime": text_data.insert_time.isoformat() if text_data.insert_time else None,
                        "fileId": text_data.file_id,
                        "associationTag": text_data.associationTag,
                    })

        if _internal_call:
            total_count = len(items_list)

        return {
            "data": {
                "items": items_list,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }
    except Exception as e:
        print(f"ODS_TEXT_INFO文本信息查询内部错误: {e}")
        return {"code": 500, "message": "Internal Server Error"}

def query_event_web_crawled_internal(params, _internal_call=False):
    """FDL_WEB_CRAWLED网页开源数据查询内部函数(DataType 6)"""
    try:
        query = dwd_event_rel.query
        table_model = dwd_event_rel
        if params.get('start') and params.get('end'):
            query = query.filter(table_model.StartTime.between(params['start'].date(), params['end'].date()))
            query = query.filter(
                or_(
                    table_model.EndTime.between(params['start'].date(), params['end'].date()),
                    table_model.EndTime == None
                )
            )
        if params.get('eventId'):
            query = query.filter(table_model.EventID == params['eventId'])
        if params.get('abstract'):
            # 模糊搜索 abstract 字段，不区分大小写
            query = query.filter(table_model.abstract.ilike(f"%{params['abstract']}%"))
        if params.get('keywords'):
            # 模糊搜索 KeyWords 字段，不区分大小写
            query = query.filter(table_model.KeyWords.ilike(f"%{params['keywords']}%"))
        query = query.filter(table_model.DataType == 6)
        # 在查询之前添加这行代码
        print("FDL_WEB_CRAWLED 列名:", [col.name for col in FDL_WEB_CRAWLED.__table__.columns])
        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)
        results = []
        total_count = 0

        if not _internal_call:
            pagination = query.paginate(page=page, per_page=page_size, error_out=False)
            results = pagination.items
            total_count = pagination.total
        else:
            results = query.all()

        print(results) # 打印查询结果

        items_list = []
        for rel in results:
            if rel.DataType == 6:
                web_data = FDL_WEB_CRAWLED.query.filter_by(data_id=rel.DataID).first()
                if web_data:
                    items_list.append({
                        "id": str(web_data.id),  # 确保使用的是 _id
                        "dataId": web_data.data_id,
                        "site": web_data.site,
                        "source": web_data.source,
                        "title": web_data.title,
                        "abstract": web_data.abstract,
                        "keywords": web_data.keywords,
                        "description": web_data.description,
                        "url": web_data.url,
                        "targetName": web_data.target_name,
                        "targetType": web_data.targetType,
                        "areaTarget": web_data.area_target,
                        "newsDate": web_data.news_date.isoformat() if web_data.news_date else None,
                        "imageUrl": web_data.imageurl,
                        "newsFilePath": web_data.news_file_path,
                        "insertTime": web_data.insert_time.isoformat() if web_data.insert_time else None,
                        "fileId": web_data.file_id,
                        "mgrsGrids": web_data.mgrs_grids,
                        "associationTag": web_data.associationTag  # 新增 associationTag 字段
                    })

        if _internal_call:
            total_count = len(items_list)

        return {
            "data": {
                "items": items_list,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }
    except Exception as e:
        print(f"FDL_WEB_CRAWLED网页开源数据信息查询内部错误: {e}")
        return {"code": 500, "message": "Internal Server Error"}

def query_event_eo_images_internal(params, _internal_call=False):
    """FDL_EO_IMAGE网页开源数据查询内部函数(DataType 7)"""
    import traceback
    import json
    from sqlalchemy import or_
    from shapely import wkb

    try:
        query = dwd_event_rel.query
        table_model = dwd_event_rel

        # 时间过滤
        if params.get('start') and params.get('end'):
            query = query.filter(table_model.StartTime.between(params['start'].date(), params['end'].date()))
            query = query.filter(
                or_(
                    table_model.EndTime.between(params['start'].date(), params['end'].date()),
                    table_model.EndTime == None
                )
            )

        # eventId过滤
        if params.get('eventId'):
            query = query.filter(table_model.EventID == params['eventId'])

        # abstract模糊搜索
        if params.get('abstract'):
            query = query.filter(table_model.abstract.ilike(f"%{params['abstract']}%"))

        # keywords模糊搜索
        if params.get('keywords'):
            query = query.filter(table_model.KeyWords.ilike(f"%{params['keywords']}%"))

        query = query.filter(table_model.DataType == 7)

        # 分页参数
        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)

        if not _internal_call:
            pagination = query.paginate(page=page, per_page=page_size, error_out=False)
            results = pagination.items
            total_count = pagination.total
        else:
            results = query.all()
            total_count = len(results)

        items_list = []

        for rel in results:
            if rel.DataType != 7:
                continue
            eo_image = FDL_EO_Image.query.filter_by(data_id=rel.DataID).first()
            if not eo_image:
                continue

            # ----------------- spatial字段解析为WKT -----------------
            geometry_wkt = None
            if eo_image.spatial:
                try:
                    raw = eo_image.spatial
                    if isinstance(raw, (bytes, bytearray, memoryview)):
                        geom_obj = wkb.loads(bytes(raw))
                        geometry_wkt = geom_obj.wkt
                    elif isinstance(raw, str):
                        s = raw.strip()
                        if s[:10].upper().startswith(("POINT", "LINESTRING", "POLYGON",
                                                      "MULTIPOINT", "MULTILINESTRING", "MULTIPOLYGON")):
                            geometry_wkt = s
                        else:
                            import binascii
                            if s.lower().startswith("0x"):
                                s = s[2:]
                            if all(c in "0123456789abcdefABCDEF" for c in s):
                                geom_bytes = binascii.unhexlify(s)
                                if len(geom_bytes) > 4:
                                    geom_bytes = geom_bytes[4:]
                                geom_obj = wkb.loads(geom_bytes)
                                geometry_wkt = geom_obj.wkt
                except Exception as e:
                    print(f"spatial 转 WKT 出错: {e}")
                    geometry_wkt = None
            # ------------------------------------------------------

            items_list.append({
                "id": eo_image.id,
                "dataId": eo_image.data_id,
                "satelliteId": eo_image.satellite_id,
                "sensorId": eo_image.sensor_id,
                "productLevel": eo_image.product_level,
                "productType": eo_image.product_type,
                "imageStartDate": eo_image.image_start_date.strftime("%Y-%m-%d %H:%M:%S") if eo_image.image_start_date else None,
                "imageEndDate": eo_image.image_end_date.strftime("%Y-%m-%d %H:%M:%S") if eo_image.image_end_date else None,
                "productDate": eo_image.product_date.strftime("%Y-%m-%d %H:%M:%S") if eo_image.product_date else None,
                "archiveDate": eo_image.archive_date.strftime("%Y-%m-%d %H:%M:%S") if eo_image.archive_date else None,
                "qualityProcessingTime": eo_image.quality_processing_time.strftime("%Y-%m-%d %H:%M:%S") if eo_image.quality_processing_time else None,
                "insertTime": eo_image.insert_time.strftime("%Y-%m-%d %H:%M:%S") if eo_image.insert_time else None,
                "recStationId": eo_image.rec_station_id,
                "orbitId": eo_image.orbit_id,
                "obsPlanId": eo_image.obs_plan_id,
                "imageQuality": eo_image.image_quality,
                "imageMode": eo_image.image_mode,
                "rollAngle": eo_image.roll_angle,
                "pitchAngle": eo_image.pitch_angle,
                "yawAngle": eo_image.yaw_angle,
                "sceneId": eo_image.scene_id,
                "productId": eo_image.product_id,
                "dataSize": eo_image.data_size,
                "sunElevation": eo_image.sun_elevation,
                "sunAzimuth": eo_image.sun_azimuth,
                "fileName": eo_image.file_name,
                "cloudPercent": eo_image.cloud_percent,
                "favoritesFlag": eo_image.favorites_flag,
                "recycleFlag": eo_image.recycle_flag,
                "dataPath": eo_image.data_path,
                "thumb": eo_image.thumb,
                "thumbId": eo_image.thumb_id,
                "deadTime": eo_image.dead_time,
                "sensitiveFlag": eo_image.sensitive_flag,
                "dssFlag": eo_image.dss_flag,
                "idsFlag": eo_image.ids_flag,
                "taskId": eo_image.task_id,
                "spatial": geometry_wkt,  # 新增 spatial字段
                "downloadCount": eo_image.download_count,
                "downloadSize": eo_image.download_size,
                "browse": eo_image.browse,
                "browseId": eo_image.browse_id,
                "dataDetail": eo_image.data_detail,
                "fusionMethod": eo_image.fusion_method,
                "earthModel": eo_image.earth_model,
                "pixelSpacing": eo_image.pixel_spacing,
                "stdDxy": eo_image.std_dxy,
                "ce90Dxy": eo_image.ce90_dxy,
                "avgDxy": eo_image.avg_dxy,
                "colorDiffFlag": eo_image.color_diff_flag,
                "colorDiffNums": eo_image.color_diff_nums,
                "colorQualityGrade": eo_image.color_quality_grade,
                "dataLoseFlag": eo_image.data_lose_flag,
                "dataLoseNums": eo_image.data_lose_nums,
                "dataQualityGrade": eo_image.data_quality_grade,
                "saturationOverflowFlag": eo_image.saturation_overflow_flag,
                "saturationOverflowNums": eo_image.saturation_overflow_nums,
                "saturationQualityGrade": eo_image.saturation_quality_grade,
                "avgMtfH": eo_image.avg_mtf_h,
                "avgMtfV": eo_image.avg_mtf_v,
                "avgSnr": eo_image.avg_snr,
                "qualityDetail": eo_image.quality_detail,
                "sarDetail": eo_image.sar_detail,
                "centerLatitude": eo_image.center_latitude,
                "centerLongitude": eo_image.center_longitude,
                "upperLeftLatitude": eo_image.upper_left_latitude,
                "upperLeftLongitude": eo_image.upper_left_longitude,
                "upperRightLatitude": eo_image.upper_right_latitude,
                "upperRightLongitude": eo_image.upper_right_longitude,
                "lowerLeftLatitude": eo_image.lower_left_latitude,
                "lowerLeftLongitude": eo_image.lower_left_longitude,
                "lowerRightLatitude": eo_image.lower_right_latitude,
                "lowerRightLongitude": eo_image.lower_right_longitude,
                "segmentId": eo_image.segment_id,
                "areaTarget": eo_image.area_target,
                "targetName": eo_image.target_name,
                "isProcessed": eo_image.isProcessed,
                "geTerrainType": eo_image.geTerrainType,
                "geLandCover": eo_image.geLandCover,
                "geNaturalGeoEntities": eo_image.geNaturalGeoEntities,
                "kaAreaCategory": eo_image.kaAreaCategory,
                "targetType": eo_image.targetType,
                "kafcFacilityCategory": eo_image.kafcFacilityCategory,
                "targetsState": eo_image.targetsState,
                "targetsPosition": eo_image.targetsPosition,
                "description": eo_image.description,
                "fileId": eo_image.file_id,
                "mgrsGrids": eo_image.mgrs_grids,
                "dmsStoreFlag": eo_image.dms_store_flag,
                "existFlag": eo_image.exist_flag,
                "interpreted": eo_image.interpreted,
            })

        return {
            "data": {
                "items": items_list,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }

    except Exception as e:
        print(f"FDL_EO_IMAGE光学影像数据信息查询内部错误: {e}")
        print(traceback.format_exc())
        return {"code": 500, "message": "Internal Server Error"}

def query_event_product_info_internal(params, _internal_call=False):
    """FDL_PRODUCT_INFORMATION 情报数据查询内部函数(DataType 8和9)"""
    try:
        query = dwd_event_rel.query
        table_model = dwd_event_rel
        if params.get('start') and params.get('end'):
            query = query.filter(table_model.StartTime.between(params['start'].date(), params['end'].date()))
            query = query.filter(
                or_(
                    table_model.EndTime.between(params['start'].date(), params['end'].date()),
                    table_model.EndTime == None
                )
            )
        if params.get('eventId'):
            query = query.filter(table_model.EventID == params['eventId'])
        if params.get('abstract'):
            # 模糊搜索 abstract 字段，不区分大小写
            query = query.filter(table_model.abstract.ilike(f"%{params['abstract']}%"))
        if params.get('keywords'):
            # 模糊搜索 KeyWords 字段，不区分大小写
            query = query.filter(table_model.KeyWords.ilike(f"%{params['keywords']}%"))
        query = query.filter(table_model.DataType.in_([8, 9])) # table_model.DataType == 8 or table_model.DataType == 9 这种写法错误

        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)
        results = []
        total_count = 0

        if not _internal_call:
            pagination = query.paginate(page=page, per_page=page_size, error_out=False)
            results = pagination.items
            total_count = pagination.total
        else:
            results = query.all()

        print(results) # 打印查询结果

        def safe_bytes_to_str(val):
            if isinstance(val, bytes):
                try:
                    return val.decode("utf-8")
                except Exception:
                    return None
            return val

        items_list = []
        for rel in results:
            if rel.DataType in [8, 9]:
                report_info = fdl_product_information.query.filter_by(data_id=rel.DataID).first()
                if report_info:
                    items_list.append({
                        "id": report_info.id,
                        "dataId": getattr(report_info, "data_id", None),
                        "productId": getattr(report_info, "product_id", None),
                        "productName": getattr(report_info, "product_name", None),
                        "satelliteId": getattr(report_info, "satellite_id", None),
                        "sensorId": getattr(report_info, "sensor_id", None),
                        "productLevel": getattr(report_info, "product_level", None),
                        "targetType": getattr(report_info, "target_type", None),
                        "taskCategory": getattr(report_info, "task_category", None),
                        "trackingId": getattr(report_info, "meta_task_id", None),  # 对应 trackingId

                        "productDate": getattr(report_info.product_date, "isoformat", lambda: None)(),
                        "imageStartDate": getattr(report_info.image_start_date, "isoformat", lambda: None)(),
                        "archiveDate": getattr(report_info.archive_date, "isoformat", lambda: None)(),
                        "overdueTime": getattr(report_info.overdue_time, "isoformat", lambda: None)(),
                        "insertTime": getattr(report_info.insert_time, "isoformat", lambda: None)(),
                        "createTime": getattr(report_info.create_time, "isoformat", lambda: None)(),
                        "updateTime": getattr(report_info.update_time, "isoformat", lambda: None)(),

                        "browseUrl": getattr(report_info, "browse", None),
                        "browseId": getattr(report_info, "browse_id", None),
                        "thumb": getattr(report_info, "thumb", None),
                        "thumbId": getattr(report_info, "thumb_id", None),

                        "taskId": getattr(report_info, "task_id", None),
                        "spatial": safe_bytes_to_str(getattr(report_info, "spatial", None)),
                        "dataDetail": getattr(report_info, "data_detail", None),
                        "equipmentFacilityInfo": getattr(report_info, "equipment_facility_info", None),

                        "dataSize": getattr(report_info, "data_size", None),
                        "downloadCount": getattr(report_info, "download_count", None),
                        "downloadSize": getattr(report_info, "download_size", None),

                        "coordinateSystem": getattr(report_info, "coordinate_system", None),
                        "centerLatitude": getattr(report_info, "center_latitude", None),
                        "centerLongitude": getattr(report_info, "center_longitude", None),

                        # 四角坐标（lower_left / upper_left / upper_right / lower_right）
                        "lowerLeftLongitude": getattr(report_info, "lower_left_longitude", None),
                        "lowerLeftLatitude": getattr(report_info, "lower_left_latitude", None),
                        "upperLeftLongitude": getattr(report_info, "upper_left_longitude", None),
                        "upperLeftLatitude": getattr(report_info, "upper_left_latitude", None),
                        "upperRightLongitude": getattr(report_info, "upper_right_longitude", None),
                        "upperRightLatitude": getattr(report_info, "upper_right_latitude", None),
                        "lowerRightLongitude": getattr(report_info, "lower_right_longitude", None),
                        "lowerRightLatitude": getattr(report_info, "lower_right_latitude", None),

                        "favoritesFlag": getattr(report_info, "favorites_flag", None),
                        "recycleFlag": getattr(report_info, "recycle_flag", None),
                        "sensitiveFlag": getattr(report_info, "sensitive_flag", None),
                        "dssFlag": getattr(report_info, "dss_flag", None),
                        "idsFlag": getattr(report_info, "ids_flag", None),

                        "dataPath": getattr(report_info, "data_path", None),
                        "deadTime": getattr(report_info, "dead_time", None),

                        "countryFlag": getattr(report_info, "country_flag", None),
                        "provinceFlag": getattr(report_info, "province_flag", None),
                        "cityFlag": getattr(report_info, "city_flag", None),

                        "description": getattr(report_info, "description", None),
                        "areaTarget": getattr(report_info, "area_target", None),
                        "targetName": getattr(report_info, "target_name", None),

                        "interpreted": getattr(report_info, "interpreted", None),
                        "createDept": getattr(report_info, "create_dept", None),
                        "createBy": getattr(report_info, "create_by", None),
                        "updateBy": getattr(report_info, "update_by", None),

                        "fileName": getattr(report_info, "file_name", None),
                        "orderId": getattr(report_info, "order_id", None),
                        "jobId": getattr(report_info, "job_id", None),
                        "fileId": getattr(report_info, "file_id", None),
                        "mgrsGrids": getattr(report_info, "mgrs_grids", None),
                        "imageId": getattr(report_info, "image_id", None),

                        # 模型中还存在一个驼峰 targetType
                        "targetType": getattr(report_info, "targetType", None),

                        "pixelSpacing": getattr(report_info, "pixel_spacing", None),
                        "imageMode": getattr(report_info, "image_mode", None),
                    })

        if _internal_call:
            total_count = len(items_list)

        return {
            "data": {
                "items": items_list,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }
    except Exception as e:
        print(f"FDL_PRODUCT_INFORMATION 情报数据信息查询内部错误: {e}")
        return {"code": 500, "message": "Internal Server Error"}

# def query_event_fixed_target_internal(params, _internal_call=False):
#     """FDL_FIXED_TARGET 固定目标查询内部函数(DataType 10)"""
#     try:
#         query = dwd_event_rel.query
#         table_model = dwd_event_rel
#         if params.get('start') and params.get('end'):
#             query = query.filter(table_model.StartTime.between(params['start'].date(), params['end'].date()))
#             query = query.filter(
#                 or_(
#                     table_model.EndTime.between(params['start'].date(), params['end'].date()),
#                     table_model.EndTime == None
#                 )
#             )
#         if params.get('eventId'):
#             query = query.filter(table_model.EventID == params['eventId'])
#         if params.get('abstract'):
#             # 模糊搜索 abstract 字段，不区分大小写
#             query = query.filter(table_model.abstract.ilike(f"%{params['abstract']}%"))
#         if params.get('keywords'):
#             # 模糊搜索 KeyWords 字段，不区分大小写
#             query = query.filter(table_model.KeyWords.ilike(f"%{params['keywords']}%"))
#         query = query.filter(table_model.DataType == 10)
#
#         control_params = params.get('control', {})
#         page = control_params.get('page', 1)
#         page_size = control_params.get('pageSize', 5)
#         results = []
#         total_count = 0
#
#         if not _internal_call:
#             pagination = query.paginate(page=page, per_page=page_size, error_out=False)
#             results = pagination.items
#             total_count = pagination.total
#         else:
#             results = query.all()
#
#         print(results) # 打印查询结果
#
#         items_list = []
#         for rel in results:
#             if rel.DataType == 10:
#                 fixed_target = fdl_fixed_target.query.filter_by(id=rel.DataID).first()
#                 if fixed_target:
#                     items_list.append({
#                         "id": fixed_target.id,
#                         "fixed_target_code": fixed_target.fixed_target_code,
#                         "fixed_target_name": fixed_target.fixed_target_name,
#                         "fixed_target_area": fixed_target.fixed_target_area,
#                         "fixed_version_id": fixed_target.fixed_version_id,
#                         "edit_date": fixed_target.edit_date.isoformat() if fixed_target.edit_date else None,
#                         "is_available": fixed_target.is_available,
#                         "color": fixed_target.color,
#                         "remark": fixed_target.remark,
#                         "attention": fixed_target.attention,
#                         "source": fixed_target.source,
#                         "target_alt": fixed_target.target_alt,
#                         "target_type": fixed_target.target_type,
#                         "target_country": fixed_target.target_country,
#                         "target_topography": fixed_target.target_topography,
#                         "geom": fixed_target.geom,
#                         "target_config_id": fixed_target.target_config_id,
#                         "create_time": fixed_target.create_time.isoformat() if fixed_target.create_time else None,
#                         "alert_num": fixed_target.alert_num,
#                         "fixed_function": fixed_target.fixed_function,
#                         "fixed_property": fixed_target.fixed_property,
#                         "fixed_target_name_ar": fixed_target.fixed_target_name_ar,
#                         "target_level": fixed_target.target_level,
#                         "target_knowledge": fixed_target.target_knowledge,
#                         "image_id": fixed_target.image_id,
#                         "alias_name_list": fixed_target.alias_name_list,
#                         "insert_time": fixed_target.insert_time.isoformat() if fixed_target.insert_time else None,
#                         "file_id": fixed_target.file_id,
#                         "mgrs_grids": fixed_target.mgrs_grids,
#                         "associationTag": fixed_target.associationTag,
#                         "fixed_type": fixed_target.fixed_type,
#                         "mgrs_coordinate": fixed_target.mgrs_coordinate,
#                         "thumb_path": fixed_target.thumb_path
#                     })
#
#         if _internal_call:
#             total_count = len(items_list)
#         return {
#             "data": {
#                 "items": items_list,
#                 "pagination": {"total": total_count, "page": page, "pageSize": page_size}
#             },
#             "code": 200,
#             "message": "success"
#         }
#     except Exception as e:
#         print(f"FDL_FIXED_TARGET 固定目标数据信息查询内部错误: {e}")
#         return {"code": 500, "message": "Internal Server Error"}
def query_event_fixed_target_internal(params, _internal_call=False):
    """FDL_FIXED_TARGET 固定目标查询内部函数(DataType 10)"""
    try:
        query = dwd_event_rel.query
        table_model = dwd_event_rel
        if params.get('start') and params.get('end'):
            query = query.filter(table_model.StartTime.between(params['start'].date(), params['end'].date()))
            query = query.filter(
                or_(
                    table_model.EndTime.between(params['start'].date(), params['end'].date()),
                    table_model.EndTime == None
                )
            )
        if params.get('eventId'):
            query = query.filter(table_model.EventID == params['eventId'])
        if params.get('abstract'):
            # 模糊搜索 abstract 字段，不区分大小写
            query = query.filter(table_model.abstract.ilike(f"%{params['abstract']}%"))
        if params.get('keywords'):
            # 模糊搜索 KeyWords 字段，不区分大小写
            query = query.filter(table_model.KeyWords.ilike(f"%{params['keywords']}%"))
        query = query.filter(table_model.DataType == 10)

        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)
        results = []
        total_count = 0

        if not _internal_call:
            pagination = query.paginate(page=page, per_page=page_size, error_out=False)
            results = pagination.items
            total_count = pagination.total
        else:
            results = query.all()

        print(results) # 打印查询结果

        # 定义bytes转字符串的工具函数
        def bytes_to_str(value):
            """将bytes类型转换为utf-8字符串，非bytes类型直接返回"""
            if isinstance(value, bytes):
                try:
                    return value.decode('utf-8')
                except:
                    # 解码失败则返回空字符串
                    return ""
            return value

        items_list = []
        for rel in results:
            if rel.DataType == 10:
                fixed_target = fdl_fixed_target.query.filter_by(id=rel.DataID).first()
                if fixed_target:
                    items_list.append({
                        "id": fixed_target.id,
                        "fixedTargetCode": fixed_target.fixed_target_code,
                        "fixedTargetName": fixed_target.fixed_target_name,
                        "fixedTargetArea": fixed_target.fixed_target_area,
                        "fixedVersionId": fixed_target.fixed_version_id,
                        "editDate": fixed_target.edit_date.isoformat() if fixed_target.edit_date else None,
                        "isAvailable": fixed_target.is_available,
                        "color": fixed_target.color,
                        "remark": fixed_target.remark,
                        "attention": fixed_target.attention,
                        "source": fixed_target.source,
                        "targetAlt": fixed_target.target_alt,
                        "targetType": fixed_target.target_type,
                        "targetCountry": fixed_target.target_country,
                        "targetTopography": fixed_target.target_topography,
                        # 修复geom字段（bytes转字符串）+ 驼峰命名
                        "geom": bytes_to_str(fixed_target.geom),
                        "targetConfigId": fixed_target.target_config_id,
                        "createTime": fixed_target.create_time.isoformat() if fixed_target.create_time else None,
                        "alertNum": fixed_target.alert_num,
                        "fixedFunction": fixed_target.fixed_function,
                        "fixedProperty": fixed_target.fixed_property,
                        "fixedTargetNameAr": fixed_target.fixed_target_name_ar,
                        "targetLevel": fixed_target.target_level,
                        "targetKnowledge": fixed_target.target_knowledge,
                        "imageId": fixed_target.image_id,
                        "aliasNameList": bytes_to_str(fixed_target.alias_name_list),
                        "insertTime": fixed_target.insert_time.isoformat() if fixed_target.insert_time else None,
                        "fileId": fixed_target.file_id,
                        "mgrsGrids": bytes_to_str(fixed_target.mgrs_grids),
                        # 修复associationTag字段（bytes转字符串）+ 驼峰命名
                        "associationTag": bytes_to_str(fixed_target.associationTag),
                        "fixedType": fixed_target.fixed_type,
                        "mgrsCoordinate": bytes_to_str(fixed_target.mgrs_coordinate),
                        "thumbPath": fixed_target.thumb_path
                    })

        if _internal_call:
            total_count = len(items_list)
        return {
            "data": {
                "items": items_list,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }
    except Exception as e:
        print(f"FDL_FIXED_TARGET 固定目标数据信息查询内部错误: {e}")
        import traceback
        traceback.print_exc()
        return {"code": 500, "message": "Internal Server Error"}

def query_event_target_knowledge_internal(params, _internal_call=False):
    """FDL_TARGET_KNOWLEDGE 移动目标查询内部函数(DataType 11)"""
    try:
        query = dwd_event_rel.query
        table_model = dwd_event_rel
        if params.get('start') and params.get('end'):
            query = query.filter(table_model.StartTime.between(params['start'].date(), params['end'].date()))
            query = query.filter(
                or_(
                    table_model.EndTime.between(params['start'].date(), params['end'].date()),
                    table_model.EndTime == None
                )
            )
        if params.get('eventId'):
            query = query.filter(table_model.EventID == params['eventId'])
        if params.get('abstract'):
            # 模糊搜索 abstract 字段，不区分大小写
            query = query.filter(table_model.abstract.ilike(f"%{params['abstract']}%"))
        if params.get('keywords'):
            # 模糊搜索 KeyWords 字段，不区分大小写
            query = query.filter(table_model.KeyWords.ilike(f"%{params['keywords']}%"))
        query = query.filter(table_model.DataType == 11)

        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)
        results = []
        total_count = 0

        if not _internal_call:
            pagination = query.paginate(page=page, per_page=page_size, error_out=False)
            results = pagination.items
            total_count = pagination.total
        else:
            results = query.all()

        print(results) # 打印查询结果

        items_list = []
        for rel in results:
            if rel.DataType == 11:
                knowledge_info = fdl_target_knowledge.query.filter_by(id=rel.DataID).first()
                if knowledge_info:
                    items_list.append({
                        "id": knowledge_info.id,
                        "targetModelName": knowledge_info.target_model_name,
                        "details": knowledge_info.details,
                        "imgUrl": knowledge_info.img_url,
                        "attachmentPath": knowledge_info.attachment_path,
                        "targetModelType": knowledge_info.target_model_type,
                        "targetModelRank": knowledge_info.target_model_rank,
                        "boardNo": knowledge_info.board_no,
                        "createTime": knowledge_info.create_time.isoformat() if knowledge_info.create_time else None,
                        "updateTime": knowledge_info.update_time.isoformat() if knowledge_info.update_time else None,
                        "length": knowledge_info.length,
                        "width": knowledge_info.width,
                        "height": knowledge_info.height,
                        "aliasNameList": knowledge_info.alias_name_list,
                        "insertTime": knowledge_info.insert_time.isoformat() if knowledge_info.insert_time else None,
                        "rootPid": knowledge_info.root_pid,
                        "rootEnName": knowledge_info.root_en_name,
                        "secondLevelId": knowledge_info.second_level_id,
                        "secondEnName": knowledge_info.second_en_name,
                        "fileId": knowledge_info.file_id,
                        "associationTag": knowledge_info.associationTag,  # 原字段已是驼峰，保持不变
                        "batchJobId": knowledge_info.batch_job_id,
                        "pkId": knowledge_info.pk_id,
                        "briefIntroduction": knowledge_info.brief_introduction,
                        "batchJobTime": knowledge_info.batch_job_time.isoformat() if knowledge_info.batch_job_time else None
                    })
        if _internal_call:
            total_count = len(items_list)

        return {
            "data": {
                "items": items_list,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }
    except Exception as e:
        print(f"FDL_TARGET_KNOWLEDGE 移动目标数据信息查询内部错误: {e}")
        return {"code": 500, "message": "Internal Server Error"}

def query_event_area_target_internal(params, _internal_call=False):
    """FDL_AREA_TARGET 重点区域目标查询内部函数(DataType 16)"""
    try:
        query = dwd_event_rel.query
        table_model = dwd_event_rel
        if params.get('start') and params.get('end'):
            query = query.filter(table_model.StartTime.between(params['start'].date(), params['end'].date()))
            query = query.filter(
                or_(
                    table_model.EndTime.between(params['start'].date(), params['end'].date()),
                    table_model.EndTime == None
                )
            )
        if params.get('eventId'):
            query = query.filter(table_model.EventID == params['eventId'])
        if params.get('abstract'):
            # 模糊搜索 abstract 字段，不区分大小写
            query = query.filter(table_model.abstract.ilike(f"%{params['abstract']}%"))
        if params.get('keywords'):
            # 模糊搜索 KeyWords 字段，不区分大小写
            query = query.filter(table_model.KeyWords.ilike(f"%{params['keywords']}%"))
        query = query.filter(table_model.DataType == 16)

        control_params = params.get('control', {})
        page = control_params.get('page', 1)
        page_size = control_params.get('pageSize', 5)
        results = []
        total_count = 0

        if not _internal_call:
            pagination = query.paginate(page=page, per_page=page_size, error_out=False)
            results = pagination.items
            total_count = pagination.total
        else:
            results = query.all()

        print(results) # 打印查询结果

        items_list = []
        for rel in results:
            if rel.DataType == 16:
                area_data = FDL_AREA_TARGET.query.filter_by(id=rel.DataID).first()
                if area_data:
                    items_list.append({
                        "Id": area_data.id,
                        "areaCode": area_data.area_code,
                        "areaName": area_data.area_name,
                        "areaType": area_data.area_type,
                        "areaVersionId": area_data.area_version_id,
                        "editDate": area_data.edit_date.isoformat() if area_data.edit_date else None,
                        "isAvailable": area_data.is_available,
                        "sectorArea": float(area_data.sector_area) if area_data.sector_area else None,
                        "remark": area_data.remark,
                        "attention": area_data.attention,
                        "source": area_data.source,
                        "color": area_data.color,
                        "region": area_data.region,
                        "createTime": area_data.create_time.isoformat() if area_data.create_time else None,
                        # "geom": area_data.geom,
                        "alertNum": area_data.alert_num,
                        "areaAlias": area_data.area_alias,
                        "areaAliasList": area_data.area_alias_list,
                        "insertTime": area_data.insert_time.isoformat() if area_data.insert_time else None,
                        "fileId": area_data.file_id,
                        "mgrsGrids": area_data.mgrs_grids,
                        "associationTag": area_data.associationTag,
                        "dqmUpdateTask": area_data.dqm_update_task

                    })

        if _internal_call:
            total_count = len(items_list)

        return {
            "data": {
                "items": items_list,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        }
    except Exception as e:
        print(f"FDL_AREA_TARGET 重点区域目标数据信息查询内部错误: {e}")
        return {"code": 500, "message": "Internal Server Error"}

@ar_bp.route('/events-id-association', methods=['POST'])
def query_events_id_association():
    """根据事件ID进行多类型数据关联查询 (最终修正版 - 严格依赖EventID)"""
    request_schema = EventAssociationRequestSchema()
    try:
        params = request_schema.load(request.get_json())
        if 'id' in params and 'eventId' not in params:
            params['eventId'] = params['id']
        # if 'id' in params and params['id'] is not None:
        #     params['id'] = str(params['id'])
        if 'eventId' in params and params['eventId'] is not None:
            params['eventId'] = str(params['eventId'])
        current_data_type = params.get('currentDataType')
    except ValidationError as err:
        return jsonify({"code": 400, "message": "参数校验失败", "errors": err.messages}), 400
    except Exception as e:
        return jsonify({"code": 400, "message": f"请求体解析失败: {e}"}), 400

    try:
        # 2 采集单数据 3 站工作计划 4 卫星工作计划 5 信息文本数据 6 网页开源数据 7 光学影像数据 8 解译情报产品 9 综合情报产品 10 固定目标 11 移动目标 16 重点区域
        # data_types = params.get('dataType', [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 16])
        data_types = params.get('dataTypes') or params.get('dataType', [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 16])
        filter_params = params.get('filter', {})
        all_items = []
        total_count = 0

        if 2 in data_types:
            cf_result = query_event_msg_cf_internal(params)
            if cf_result['code'] == 200:
                cf_items = cf_result['data']['items']
                # ✅ 应用Date_过滤（针对createTime字段）
                if 'Date_' in filter_params and len(filter_params['Date_']) >= 2:
                    start_filter = datetime.fromisoformat(filter_params['Date_'][0])
                    end_filter = datetime.fromisoformat(filter_params['Date_'][1])
                    filtered_items = []
                    for item in cf_items:
                        data_date = item.get('gatherStartTime')  # 采集单数据的创建时间字段
                        if data_date:
                            try:
                                data_date_dt = datetime.fromisoformat(data_date)
                                # 检查时间是否在过滤区间内
                                if start_filter <= data_date_dt <= end_filter:
                                    filtered_items.append(item)
                            except Exception:
                                # 如果DataDate格式非法，则忽略该条记录
                                continue

                    all_items.extend(filtered_items)
                else:
                    # 没有过滤条件，返回所有结果
                    all_items.extend(cf_items)

        if 3 in data_types:
            st_plan_result = query_event_msg_st_plan_internal(params)
            if st_plan_result['code'] == 200:
                st_items = st_plan_result['data']['items']
                # ✅ 应用Date_过滤（针对DataDate字段，与DataType 2相同）
                if 'Date_' in filter_params and len(filter_params['Date_']) >= 2:
                    start_filter = datetime.fromisoformat(filter_params['Date_'][0])
                    end_filter = datetime.fromisoformat(filter_params['Date_'][1])

                    filtered_items = []
                    for item in st_items:
                        data_date = item.get('captureStartTime')  # 站计划的时间字段
                        if data_date:
                            try:
                                data_date_dt = datetime.fromisoformat(data_date)
                                # 检查时间是否在过滤区间内
                                if start_filter <= data_date_dt <= end_filter:
                                    filtered_items.append(item)
                            except Exception:
                                # 如果DataDate格式非法，则忽略该条记录
                                continue

                    all_items.extend(filtered_items)
                else:
                    # 没有过滤条件，返回所有结果
                    all_items.extend(st_items)

        if 4 in data_types:
            sl_plan_result = query_event_msg_sl_plan_internal(params)
            if sl_plan_result['code'] == 200:
                sl_items = sl_plan_result['data']['items']
                # ✅ 应用Date_过滤（针对DataDate字段，与DataType 2相同）
                if 'Date_' in filter_params and len(filter_params['Date_']) >= 2:
                    start_filter = safe_parse_datetime(filter_params['Date_'][0])
                    end_filter = safe_parse_datetime(filter_params['Date_'][1])
                    for item in sl_items:
                        data_date_dt = safe_parse_datetime(item.get('imageStartTime'))
                        if data_date_dt and start_filter <= data_date_dt <= end_filter:
                            all_items.append(item)
                else:
                    all_items.extend(sl_items)


        if 5 in data_types:
            text_info_result = query_event_text_info_internal(params)
            if text_info_result['code'] == 200:
                text_items = text_info_result['data']['items']
                # ✅ 应用 Date_ 过滤（针对 createTime 字段）
                if 'Date_' in filter_params and len(filter_params['Date_']) >= 2:
                    try:
                        start_filter = datetime.fromisoformat(filter_params['Date_'][0])
                        end_filter = datetime.fromisoformat(filter_params['Date_'][1])
                    except Exception:
                        # 如果时间格式异常，直接返回全部结果
                        all_items.extend(text_items)
                    else:
                        filtered_items = []
                        for item in text_items:
                            create_time = item.get('createTime')
                            if create_time:
                                try:
                                    create_time_dt = datetime.fromisoformat(create_time)
                                    if start_filter <= create_time_dt <= end_filter:
                                        filtered_items.append(item)
                                except Exception:
                                    # 时间格式解析失败则跳过
                                    continue
                        all_items.extend(filtered_items)
                else:
                    # 没有时间过滤参数则返回所有结果
                    all_items.extend(text_items)
        # 6 网页开源数据（fdl_web_crawled）
        if 6 in data_types:
            web_crawled_result = query_event_web_crawled_internal(params)
            if web_crawled_result['code'] == 200:
                web_items = web_crawled_result['data']['items']
                filters = filter_params or {} # 前端传来的filter可为空
                filtered_items = []
                for item in web_items:
                    keep = True # keep=true表示假设这条记录可以保留
                    # 1️⃣ newsDate_ 时间区间过滤
                    news_date_range = filters.get('newsDate_')
                    if keep and news_date_range and isinstance(news_date_range, list) and len(news_date_range) == 2 and all(news_date_range):
                        news_date = item.get('newsDate')
                        if news_date:
                            try:
                                start_dt = datetime.fromisoformat(news_date_range[0])
                                end_dt = datetime.fromisoformat(news_date_range[1])
                                news_date_dt = datetime.fromisoformat(news_date)
                                keep = keep and (start_dt <= news_date_dt <= end_dt)
                            except Exception:
                                keep = False
                        else:
                            keep = False
                    # 2️⃣ 模糊匹配字段（title、abstract、keywords、targetName）
                    for key in ['title', 'abstract', 'keywords', 'targetName']:
                        filter_val = filters.get(key)
                        if keep and filter_val:
                            value = item.get(key)
                            if value: # 只有 filter_val 非空才匹配
                                if filter_val.lower() not in value.lower():
                                    keep = False
                            else:
                                # item 字段为空，但 filter_val 有值，则不匹配
                                keep = False
                    # 3️⃣ 如果符合条件，加入结果列表
                    if keep:
                        filtered_items.append(item)
                # 返回过滤后的列表，如果 filters 为空，则返回所有
                all_items.extend(filtered_items if filters else web_items)

        # 7 影像数据（fdl_eo_image）添加filter字段：productLevel、satelliteId、productType、sensorId、imageDate_
        # if 7 in data_types:
        if 7 in data_types or 20 in data_types:
            eo_images_result = query_event_eo_images_internal(params)
            if eo_images_result['code'] == 200:
                eo_images_items = eo_images_result['data']['items']
                filters = filter_params or {}  # 前端传来的 filter 可为空
                filtered_items = []
                for item in eo_images_items:
                    keep = True  # 假设记录可以保留
                    # 1️⃣ imageDate_ 时间区间过滤
                    image_date_range = filters.get('imageDate_')
                    if keep and image_date_range and isinstance(image_date_range, list) and len(image_date_range) == 2 and all(image_date_range):
                        start_filter = datetime.fromisoformat(image_date_range[0])
                        end_filter = datetime.fromisoformat(image_date_range[1])
                        image_start = item.get('imageStartDate')
                        image_end = item.get('imageEndDate')
                        try:
                            image_start_dt = datetime.fromisoformat(image_start) if image_start else None
                            image_end_dt = datetime.fromisoformat(image_end) if image_end else None
                            in_range = False
                            if image_start_dt and start_filter <= image_start_dt <= end_filter:
                                in_range = True
                            if image_end_dt and start_filter <= image_end_dt <= end_filter:
                                in_range = True
                            keep = keep and in_range
                        except Exception:
                            keep = False
                    # 2️⃣ 精确匹配字段（productLevel、satelliteId、productType、sensorId）
                    for key in ['productLevel', 'satelliteId', 'productType', 'sensorId']:
                        filter_val = filters.get(key)
                        if keep and filter_val not in [None, '',' ']:  # 只要不为 None 才做匹配
                            value = item.get(key)
                            if value != filter_val:
                                keep = False
                        # filter_val 为 None 或空，则不做过滤，保持 keep=True
                    # 3️⃣ 符合条件加入结果列表
                    if keep:
                        filtered_items.append(item)
                # 返回过滤后的列表，如果 filters 为空，则返回所有
                all_items.extend(filtered_items if filters else eo_images_items)
        # 8或9 情报产品数据 satelliteId、targetType、productId、sensorId、imageDate_
        if 8 in data_types or 9 in data_types:
            product_result = query_event_product_info_internal(params)
            if product_result['code'] == 200:
                product_items = product_result['data']['items']
                filters = filter_params or {}
                filtered_items = []
                for item in product_items:
                    keep = True
                    # 1️⃣ imageDate_ 时间过滤（使用 imageStartDate 字段）
                    image_date_range = filters.get('imageDate_')
                    if keep and image_date_range and isinstance(image_date_range, list) and len(image_date_range) == 2:
                        start_filter = safe_parse_datetime(image_date_range[0])
                        end_filter = safe_parse_datetime(image_date_range[1])
                        image_start_str = item.get('imageStartDate')

                        image_start_dt = safe_parse_datetime(image_start_str)

                        # 只要其中任何一个解析失败，则视为不匹配
                        if not (start_filter and end_filter and image_start_dt):
                            keep = False
                        else:
                            if not (start_filter <= image_start_dt <= end_filter):
                                keep = False

                    # 3️⃣ targetType 模糊匹配
                    target_filter = filters.get('targetType')
                    if keep and target_filter not in [None, '', ' ']:
                        target_value = item.get('targetType', '')
                        if target_filter not in target_value:
                            keep = False
                    # 4️⃣ 符合条件加入结果列表
                    if keep:
                        filtered_items.append(item)
                all_items.extend(filtered_items)

        # 10 固定目标（fdl_fixed_target） filter字段：fixedTargetCode、fixedTargetName、source、fixedType、editDate_
        if 10 in data_types:
            fixed_target_result = query_event_fixed_target_internal(params)
            if fixed_target_result['code'] == 200:
                fixed_items = fixed_target_result['data']['items']
                filters = filter_params or {}
                filtered_items = []

                for item in fixed_items:
                    keep = True
                    # 1️⃣ editDate_ 时间过滤
                    edit_date_range = filters.get('editDate_')
                    if keep and edit_date_range and isinstance(edit_date_range, list) and len(
                            edit_date_range) == 2 and all(edit_date_range):
                        try:
                            start_filter = datetime.fromisoformat(edit_date_range[0])
                            end_filter = datetime.fromisoformat(edit_date_range[1])
                            edit_date = item.get('editDate') or item.get('editTime')
                            edit_date_dt = datetime.fromisoformat(edit_date) if edit_date else None

                            if edit_date_dt:
                                keep = keep and (start_filter <= edit_date_dt <= end_filter)
                        except Exception:
                            keep = False

                    # 2️⃣ 精确匹配字段 fixedType
                    fixed_type_filter = filters.get('fixedType')
                    if keep and fixed_type_filter not in [None, '', ' ']:
                        value = item.get('fixedType')
                        if value != fixed_type_filter:
                            keep = False

                    # 3️⃣ 模糊匹配字段 fixedTargetCode、fixedTargetName、source
                    for key in ['fixedTargetCode', 'fixedTargetName', 'source']:
                        filter_val = filters.get(key)
                        if keep and filter_val not in [None, '', ' ']:
                            value = item.get(key, '')
                            if filter_val not in value:
                                keep = False

                    # 4️⃣ 符合条件加入结果列表
                    if keep:
                        filtered_items.append(item)
                total_count += len(filtered_items)
                all_items.extend(filtered_items)


        # 11 移动目标（fdl_target_knowledge） filter字段：targetModelName、targetModelType、targetModelRank、boardNo、createDate_
        if 11 in data_types:
            knowledge_result = query_event_target_knowledge_internal(params)
            if knowledge_result['code'] == 200:
                knowledge_items = knowledge_result['data']['items']
                filters = filter_params or {}
                filtered_items = []

                for item in knowledge_items:
                    keep = True

                    # 1️⃣ knowledgeDate_ 时间过滤
                    knowledge_date_range = filters.get('createDate_')
                    if keep and knowledge_date_range and isinstance(knowledge_date_range, list) and len(
                            knowledge_date_range) == 2 and all(knowledge_date_range):
                        try:
                            start_filter = datetime.fromisoformat(knowledge_date_range[0])
                            end_filter = datetime.fromisoformat(knowledge_date_range[1])
                            create_time = item.get('createTime')
                            create_time_dt = datetime.fromisoformat(create_time) if create_time else None

                            if create_time_dt:
                                keep = keep and (start_filter <= create_time_dt <= end_filter)
                        except Exception:
                            keep = False

                    # 2️⃣ 精确匹配字段 boardNo
                    board_no_filter = filters.get('boardNo')
                    if keep and board_no_filter not in [None, '', ' ']:
                        value = item.get('boardNo')
                        if value != board_no_filter:
                            keep = False

                    # 3️⃣ 模糊匹配字段 targetModelName、targetModelType、targetModelRank
                    for key in ['targetModelName', 'targetModelType', 'targetModelRank']:
                        filter_val = filters.get(key)
                        if keep and filter_val not in [None, '', ' ']:
                            value = item.get(key, '')
                            if filter_val not in value:
                                keep = False

                    # 4️⃣ 符合条件加入结果列表
                    if keep:
                        filtered_items.append(item)

                all_items.extend(filtered_items)
        # 16 重点区域（fdl_area_target） filter字段：areaCode、areaName、areaType、region、editDate_
        if 16 in data_types:
            area_result = query_event_area_target_internal(params)
            if area_result['code'] == 200:
                area_items = area_result['data']['items']
                filters = filter_params or {}
                filtered_items = []

                for item in area_items:
                    keep = True

                    # 1️⃣ editDate_ 时间过滤
                    edit_date_range = filters.get('editDate_')
                    if keep and edit_date_range and isinstance(edit_date_range, list) and len(
                            edit_date_range) == 2 and all(edit_date_range):
                        try:
                            start_filter = datetime.fromisoformat(edit_date_range[0])
                            end_filter = datetime.fromisoformat(edit_date_range[1])
                            edit_date = item.get('editDate')
                            edit_date_dt = datetime.fromisoformat(edit_date) if edit_date else None
                            if edit_date_dt:
                                keep = keep and (start_filter <= edit_date_dt <= end_filter)
                        except Exception:
                            keep = False
                    # 2️⃣ 精确匹配字段 areaType、region
                    for key in ['areaType', 'region']:
                        filter_val = filters.get(key)
                        if keep and filter_val not in [None, '', ' ']:
                            value = item.get(key)
                            if value != filter_val:
                                keep = False

                    # 3️⃣ 模糊匹配字段 areaCode、areaName
                    for key in ['areaCode', 'areaName']:
                        filter_val = filters.get(key)
                        if keep and filter_val not in [None, '', ' ']:
                            value = item.get(key, '')
                            if filter_val not in value:
                                keep = False

                    # 4️⃣ 符合条件加入结果列表
                    if keep:
                        filtered_items.append(item)
                all_items.extend(filtered_items)

        # --- 分页并返回结果 ---
        # 计算总记录数
        total_count = len(all_items)
        page = params['control'].get('page', 1)
        page_size = params['control'].get('pageSize', 5)
        start_index = (page - 1) * page_size
        end_index = start_index + page_size
        paginated_items = all_items[start_index:end_index]

        return jsonify({
            "data": {
                "items": paginated_items,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        })

    except Exception as e:
        print(f"事件关联ID查询错误: {e}")
        traceback.print_exc()
        return jsonify({"code": 500, "message": "Internal Server Error"}), 500

import re
def parse_geometry_field(geom_value):
    """
    统一几何字段转换为WKT字符串
    兼容：1. WKB十六进制字符串（带/不带前缀） 2. 已有的WKT字符串 3. 空值/无效格式
    """
    if not geom_value:
        return None

    # 1. 若已为WKT字符串（直接返回，避免重复解析）
    # WKT开头通常是几何类型（如POINT、LINESTRING、POLYGON等），用正则匹配
    wkt_pattern = re.compile(r'^[A-Z]+', re.IGNORECASE)
    if isinstance(geom_value, str) and wkt_pattern.match(geom_value.strip()):
        return geom_value.strip()

    try:
        # 2. 处理WKB格式（十六进制字符串 → 字节流 → WKT）
        geom_bytes = geom_value
        # 若为字符串，先转十六进制字节流（忽略非十六进制字符的异常）
        if isinstance(geom_bytes, str):
            # 去除字符串中的空格、前缀（如0x），只保留十六进制字符
            geom_str = re.sub(r'[^0-9a-fA-F]', '', geom_bytes)
            if not geom_str:  # 无有效十六进制字符
                return None
            geom_bytes = bytes.fromhex(geom_str)

        # 3. 解析WKB（自动处理标准WKB前缀，不盲目截取）
        # 标准WKB格式：前4字节是SRID（可选），后面是几何数据；wkb.loads会自动识别
        geom_obj = wkb.loads(geom_bytes)
        return geom_obj.wkt

    except Exception as e:
        print(f"Geometry转WKT出错: {e}")
        return None

@ar_bp.route('/eo-image-asociations', methods=['POST'])
def query_eo_image_asociations():
    """
    EO影像关联查询 - 修改任务关联查询逻辑，其余10/11/16目标逻辑保持不变
    """
    import traceback

    # ----------------------------
    # 数据类型映射表
    # ----------------------------
    TABLE_MAP = {
        2: ODS_MSG_CF,
        3: ODS_MSG_ST_PLAN,
        4: ODS_MSG_SL_PLAN,
        7: FDL_EO_Image,
        8: fdl_product_information,
        9: fdl_product_information,
        12: ods_rs_target_sample_image,
    }

    # ----------------------------
    # 参数校验
    # ----------------------------
    request_schema = TargetAssociationRequestSchema()
    try:
        params = request_schema.load(request.get_json())
    except ValidationError as err:
        return jsonify({"code": 400, "message": "参数校验失败", "errors": err.messages}), 400
    except Exception:
        return jsonify({"code": 400, "message": "请求体必须是JSON格式"}), 400

    try:
        data_types = params.get('dataType', [])
        filter_params = params.get('filter', {})

        if 'id' in params and params['id']:
            params['targetId'] = params['id']

        params['currentDataType'] = 7
        all_items = []
        # ⚡ 统一去重集合，全局可见
        seen_data_ids = set()

        # =====================================================
        # 固定目标 (DataType=10)
        # =====================================================
        if 10 in data_types and params.get('targetId'):
            is_qualified = DWD_Fixed_Target_Rel.query.filter_by(TargetID=params['targetId'], DataType=7).first()
            if is_qualified:
                query = DWD_Fixed_Target_Rel.query.filter_by(DataType=10)
                if params.get('start') and params.get('end'):
                    query = query.filter(DWD_Fixed_Target_Rel.DataDate.between(
                        params['start'].date(), params['end'].date()))
                rel_results = query.all()

                items_to_process = []
                for rel in rel_results:
                    fixed_target = fdl_fixed_target.query.filter_by(id=rel.DataID).first()
                    if fixed_target:
                        item = {
                            "DataID": fixed_target.id,
                            "Id": fixed_target.id,
                            "TargetName": rel.TargetName,
                            "dataType": 10,
                            "dataTypeName": DATA_TYPE_MAP.get(10, "固定目标数据"),
                            "DataDate": rel.DataDate.isoformat() if rel.DataDate else None,
                            "fixed_target_code": fixed_target.fixed_target_code,
                            "fixed_target_name": fixed_target.fixed_target_name,
                            "fixed_target_area": fixed_target.fixed_target_area,
                            "fixed_version_id": fixed_target.fixed_version_id,
                            "edit_date": fixed_target.edit_date.isoformat() if fixed_target.edit_date else None,
                            "is_available": fixed_target.is_available,
                            "color": fixed_target.color,
                            "remark": fixed_target.remark,
                            "attention": fixed_target.attention,
                            "source": fixed_target.source,
                            "target_alt": fixed_target.target_alt,
                            "target_type": fixed_target.target_type,
                            "target_country": fixed_target.target_country,
                            "target_topography": fixed_target.target_topography,
                            "target_config_id": fixed_target.target_config_id,
                            "alert_num": fixed_target.alert_num,
                            "fixed_function": fixed_target.fixed_function,
                            "fixed_property": fixed_target.fixed_property,
                            "fixed_target_name_ar": fixed_target.fixed_target_name_ar,
                            "target_level": fixed_target.target_level,
                            "target_knowledge": fixed_target.target_knowledge,
                            "image_id": fixed_target.image_id,
                            "alias_name_list": fixed_target.alias_name_list,
                            "create_time": fixed_target.create_time.isoformat() if fixed_target.create_time else None,
                            "insert_time": fixed_target.insert_time.isoformat() if fixed_target.insert_time else None,
                            # ✅ 转换 geom 到 WKT 格式
                            "geoScope": parse_geometry_field(fixed_target.geom),
                            "fileId": fixed_target.file_id,  # Added file_id field
                            "mgrsGrids": fixed_target.mgrs_grids,  # Added mgrs_grids field
                            "associationTag": fixed_target.associationTag  # Added associationTag field
                        }
                        items_to_process.append(item)

                # 时间过滤
                if 'Date_' in filter_params and len(filter_params['Date_']) >= 2:
                    try:
                        start_filter = datetime.fromisoformat(filter_params['Date_'][0])
                        end_filter = datetime.fromisoformat(filter_params['Date_'][1])
                        for item in items_to_process:
                            create_time_str = item.get('create_time')
                            if create_time_str:
                                create_dt = datetime.fromisoformat(create_time_str)
                                if start_filter <= create_dt <= end_filter:
                                    all_items.append(item)
                    except (ValueError, TypeError):
                        all_items.extend(items_to_process)
                else:
                    all_items.extend(items_to_process)

        # ----------------------------
        # 处理 DataType=11 目标知识
        # ----------------------------
        if 11 in data_types and params.get('targetId'):
            is_qualified = DWD_Mobile_Target_Rel.query.filter_by(TargetID=params['targetId'], DataType=7).first()
            if is_qualified:
                query = DWD_Mobile_Target_Rel.query.filter_by(DataType=11)
                if params.get('start') and params.get('end'):
                    query = query.filter(DWD_Mobile_Target_Rel.DataDate.between(
                        params['start'].date(), params['end'].date()))
                rel_results = query.all()

                items_to_process = []
                for rel in rel_results:
                    knowledge_data = fdl_target_knowledge.query.filter_by(id=rel.DataID).first()
                    if knowledge_data:
                        item = {
                            "DataID": knowledge_data.id,
                            "Id": knowledge_data.id,
                            "TargetName": rel.TargetName,
                            "dataType": 11,
                            "dataTypeName": DATA_TYPE_MAP.get(11, "目标知识数据"),
                            "DataDate": rel.DataDate.isoformat() if rel.DataDate else None,
                            "target_model_name": knowledge_data.target_model_name,
                            "target_model_name_cn": knowledge_data.target_model_name_cn,
                            "details": knowledge_data.details,
                            "img_url": knowledge_data.img_url,
                            "attachment_path": knowledge_data.attachment_path,
                            "target_model_type": knowledge_data.target_model_type,
                            "target_model_rank": knowledge_data.target_model_rank,
                            "board_no": knowledge_data.board_no,
                            "create_time": knowledge_data.create_time.isoformat() if knowledge_data.create_time else None,
                            "update_time": knowledge_data.update_time.isoformat() if knowledge_data.update_time else None,
                            "length": knowledge_data.length,
                            "width": knowledge_data.width,
                            "height": knowledge_data.height,
                            "alias_name_list": knowledge_data.alias_name_list,
                            "insert_time": knowledge_data.insert_time.isoformat() if knowledge_data.insert_time else None
                        }
                        items_to_process.append(item)

                # 时间过滤
                if 'Date_' in filter_params and len(filter_params['Date_']) >= 2:
                    try:
                        start_filter = datetime.fromisoformat(filter_params['Date_'][0])
                        end_filter = datetime.fromisoformat(filter_params['Date_'][1])
                        for item in items_to_process:
                            create_time_str = item.get('create_time')
                            if create_time_str:
                                create_dt = datetime.fromisoformat(create_time_str)
                                if start_filter <= create_dt <= end_filter:
                                    all_items.append(item)
                    except (ValueError, TypeError):
                        all_items.extend(items_to_process)
                else:
                    all_items.extend(items_to_process)

        # ----------------------------
        # 处理 DataType=16 区域目标
        # ----------------------------
        if 16 in data_types and params.get('targetId'):
            is_qualified = DWD_Area_Target_Rel.query.filter_by(TargetID=params['targetId'], DataType=7).first()
            if is_qualified:
                query = DWD_Area_Target_Rel.query.filter_by(DataType=16)
                if params.get('start') and params.get('end'):
                    query = query.filter(DWD_Area_Target_Rel.DataDate.between(
                        params['start'].date(), params['end'].date()))
                rel_results = query.all()

                items_to_process = []
                for rel in rel_results:
                    area_data = FDL_AREA_TARGET.query.filter_by(id=rel.DataID).first()

                    if area_data:
                        item_data = {
                            "DataID": area_data.id,
                            "Id": area_data.id,
                            "TargetName": rel.TargetName,
                            "dataType": 16,
                            "dataTypeName": DATA_TYPE_MAP.get(16, "区域目标数据"),
                            "DataDate": rel.DataDate.isoformat() if rel.DataDate else None,
                            "area_code": area_data.area_code,
                            "area_name": area_data.area_name,
                            "area_type": area_data.area_type,
                            "area_version_id": area_data.area_version_id,
                            "edit_date": area_data.edit_date.isoformat() if area_data.edit_date else None,
                            "is_available": area_data.is_available,
                            "sector_area": str(area_data.sector_area) if area_data.sector_area is not None else None,
                            "remark": area_data.remark,
                            "attention": area_data.attention,
                            "source": area_data.source,
                            "color": area_data.color,
                            "region": area_data.region,
                            "create_time": area_data.create_time.isoformat() if area_data.create_time else None,
                            # "geom": area_data.geom,
                            "geom": parse_geometry_field(area_data.geom),

                            "alert_num": area_data.alert_num,
                            "area_alias": area_data.area_alias,
                            "area_alias_list": area_data.area_alias_list,
                            "insert_time": area_data.insert_time.isoformat() if area_data.insert_time else None
                        }
                        items_to_process.append(item_data)

                # 时间过滤
                if 'Date_' in filter_params and len(filter_params['Date_']) >= 2:
                    try:
                        start_filter = datetime.fromisoformat(filter_params['Date_'][0])
                        end_filter = datetime.fromisoformat(filter_params['Date_'][1])
                        for item in items_to_process:
                            create_time_str = item.get('create_time')
                            if create_time_str:
                                create_dt = datetime.fromisoformat(create_time_str)
                                if start_filter <= create_dt <= end_filter:
                                    all_items.append(item)
                    except (ValueError, TypeError):
                        all_items.extend(items_to_process)
                else:
                    all_items.extend(items_to_process)

        if 7 in data_types and params.get('targetId'):
            # ✅ 资格验证：判断 targetId 是否存在于任务表
            # is_qualified = DWD_Task_Rel.query.filter_by(_id=params['targetId']).first()
            is_qualified = DWD_Task_Rel.query.filter_by(_id=params['targetId'], data_type=7).first()


            if is_qualified:
                query = FDL_EO_Image.query

                if params.get('taskId'):
                    query = query.filter(FDL_EO_Image.task_id == params['taskId'])

                # 时间范围过滤（第一层：任务查询过滤）
                if params.get('start') and params.get('end'):
                    query = query.filter(
                        FDL_EO_Image.image_start_date.between(params['start'], params['end'])
                    )

                image_results = query.all()
                items_to_process = []

                for image in image_results:
                    item = {
                        "DataID": image.id,
                        "Id": image.id,
                        "dataType": 7,
                        "dataTypeName": DATA_TYPE_MAP.get(7, "EO影像数据"),
                        "task_id": image.task_id,
                        "satellite_id": image.satellite_id,
                        "sensor_id": image.sensor_id,
                        "image_start_date": image.image_start_date.isoformat() if image.image_start_date else None,
                        "image_end_date": image.image_end_date.isoformat() if image.image_end_date else None,
                        "product_level": image.product_level,
                        "product_type": image.product_type,
                        "image_quality": image.image_quality,
                        "cloud_precent": image.cloud_precent,
                        "product_date": image.product_date.isoformat() if image.product_date else None,
                        "archive_date": image.archive_date.isoformat() if image.archive_date else None,
                        "data_size": image.data_size,
                        "file_name": image.file_name,
                        "thumb": image.thumb,
                        "data_path": image.data_path,
                        "create_time": image.create_time.isoformat() if image.create_time else None,
                        "insert_time": image.insert_time.isoformat() if image.insert_time else None,
                        "target_name": image.targetName,
                        "targetsType": image.targetsType,
                        "targetsState": image.targetsState,
                        "description": image.description,
                        "spatial": parse_geometry_field(image.spatial)
                    }
                    items_to_process.append(item)

                # 第二层时间过滤（来自 filter_params['Date_']）
                if 'Date_' in filter_params and len(filter_params['Date_']) >= 2:
                    try:
                        start_filter = datetime.fromisoformat(filter_params['Date_'][0])
                        end_filter = datetime.fromisoformat(filter_params['Date_'][1])

                        for item in items_to_process:
                            create_time_str = item.get('create_time')
                            if create_time_str:
                                create_dt = datetime.fromisoformat(create_time_str)
                                if start_filter <= create_dt <= end_filter:
                                    all_items.append(item)
                    except (ValueError, TypeError):
                        all_items.extend(items_to_process)
                else:
                    all_items.extend(items_to_process)

        for dt in [2, 3, 4, 5, 12]:
            if dt not in data_types:
                continue

            # ✅ 前置资格验证
            # is_qualified = DWD_Task_Rel.query.filter_by(_id=params.get('targetId')).first()
            is_qualified = DWD_Task_Rel.query.filter_by(_id=params['targetId'], data_type=7).first()

            if not is_qualified:
                continue

            task_rel_query = DWD_Task_Rel.query.filter(DWD_Task_Rel.data_type == dt)
            if params.get('id'):
                task_rel_query = task_rel_query.filter(DWD_Task_Rel._id == params['id'])
            elif params.get('taskId'):
                task_rel_query = task_rel_query.filter(DWD_Task_Rel.task_id == params['taskId'])

            if params.get('start') and params.get('end'):
                task_rel_query = task_rel_query.filter(
                    DWD_Task_Rel.data_date.between(params['start'].date(), params['end'].date())
                )

            for rel in task_rel_query.all():
                data_id = str(rel.data_id).strip() if rel.data_id else None
                if not data_id or data_id in seen_data_ids:
                    continue
                seen_data_ids.add(data_id)

                # 根据 DataType 对应子表
                model_cls = {
                    2: ODS_MSG_CF,
                    3: ODS_MSG_ST_PLAN,
                    4: ODS_MSG_SL_PLAN,
                    12: ods_rs_target_sample_image
                }.get(dt)

                if not model_cls:
                    continue
                items_to_process = []

                # 查询子表
                if dt == 2:
                    items = model_cls.query.filter_by(demandsId=data_id).all()
                elif dt in [3, 4]:
                    items = model_cls.query.filter_by(MessageID=data_id).all()
                elif dt == 12:
                    items = model_cls.query.filter_by(sample_image_id=data_id).all()
                else:
                    items = []

                for item in items:
                    # ORM 转字典
                    item_dict = {c.key: getattr(item, c.key) for c in inspect(item).mapper.column_attrs}
                    # 保证 DataID 用于统一去重
                    if dt == 2:
                        item_dict['DataID'] = item.demandsId
                    elif dt in [3, 4]:
                        item_dict['DataID'] = item.MessageID
                    elif dt == 5:
                        item_dict['DataID'] = item.DataID
                    elif dt == 12:
                        item_dict['DataID'] = item.sample_image_id
                    items_to_process.append(item_dict)  # ✅ 改成字典
                # 时间过滤
                # 第二层时间过滤（来自 filter_params['Date_']）
                if 'Date_' in filter_params and len(filter_params['Date_']) >= 2:
                    try:
                        start_filter = parse_datetime(filter_params['Date_'][0])
                        end_filter = parse_datetime(filter_params['Date_'][1])
                        if not start_filter or not end_filter:
                            all_items.extend(items_to_process)
                        else:
                            for item in items_to_process:
                                # 兼容多种可能的时间字段
                                time_candidates = [
                                    item.get('create_time'),
                                    item.get('insert_time'),
                                    item.get('image_start_date'),
                                    item.get('ImageStartTime'),
                                    item.get('DataDate'),
                                    item.get('MessageCreateTime')
                                ]
                                time_str = next((t for t in time_candidates if t), None)
                                dt_value = parse_datetime(time_str)
                                if dt_value and start_filter <= dt_value <= end_filter:
                                    all_items.append(item)
                    except Exception:
                        all_items.extend(items_to_process)
                else:
                    all_items.extend(items_to_process)


        # ----------------------------
        # 处理任务关联 DataType=8,9
        # ----------------------------
        task_based_types = [dt for dt in [8, 9] if dt in data_types]
        if task_based_types:
            # ✅ 前置资格验证
            # is_qualified = DWD_Task_Rel.query.filter_by(_id=params.get('targetId')).first()
            is_qualified = DWD_Task_Rel.query.filter_by(_id=params['targetId'], data_type=7).first()

            if is_qualified:

                query = DWD_Task_Rel.query
                if params.get('start') and params.get('end'):
                    query = query.filter(DWD_Task_Rel.data_date.between(
                        params['start'].date(), params['end'].date()))

                if params.get('id'):  # 如果请求中提供了 _id
                    query = query.filter(DWD_Task_Rel._id == params['id'])
                elif params.get('taskId'):  # 如果请求中提供了 TaskID
                    query = query.filter(DWD_Task_Rel.task_id == params['taskId'])

                rel_results = query.filter(DWD_Task_Rel.data_type.in_(task_based_types)).all()

                # 映射 DataType 对应子表字段
                TASK_FIELD_MAP = {
                    7: 'data_id',
                    8: 'data_id',
                    9: 'data_id',
                }

                for rel in rel_results:
                    data_type = rel.data_type
                    model_cls = TABLE_MAP.get(data_type)
                    if not model_cls:
                        continue
                    lookup_field = TASK_FIELD_MAP.get(data_type)
                    if not lookup_field:
                        continue

                    # 统一使用关联表的 data_id 对应子表字段
                    data_value = getattr(rel, 'data_id', None)
                    if data_value is None:
                        continue

                    try:
                        data_item = model_cls.query.filter_by(**{lookup_field: data_value}).first()
                    except Exception:
                        data_item = None

                    if not data_item:
                        continue

                    # 序列化
                    item_dict = {}
                    for col in inspect(model_cls).mapper.column_attrs:
                        val = getattr(data_item, col.key)
                        if isinstance(val, datetime):
                            item_dict[col.key] = val.isoformat()
                        elif isinstance(val, bytes):
                            try:
                                item_dict[col.key] = val.decode('utf-8')
                            except Exception:
                                import base64
                                item_dict[col.key] = base64.b64encode(val).decode('utf-8')
                        else:
                            try:
                                item_dict[col.key] = val
                            except Exception:
                                item_dict[col.key] = str(val)
                    # 加上 DataID 用于去重
                    if hasattr(data_item, 'id'):
                        item_dict['DataID'] = data_item.id
                    elif hasattr(data_item, 'DataId'):
                        item_dict['DataID'] = data_item.DataId
                    all_items.append(item_dict)

                # 时间过滤
                if 'Date_' in filter_params and len(filter_params['Date_']) >= 2:
                    try:
                        start_filter = datetime.fromisoformat(filter_params['Date_'][0])
                        end_filter = datetime.fromisoformat(filter_params['Date_'][1])
                        filtered = []
                        for item in all_items:
                            time_candidates = [
                                item.get('insert_time'), item.get('create_time'), item.get('DataDate'),
                                item.get('ImageStartTime'), item.get('image_start_date'),
                                item.get('MessageCreateTime')
                            ]
                            time_str = next((t for t in time_candidates if t), None)
                            if not time_str:
                                filtered.append(item)
                                continue
                            try:
                                dt = datetime.fromisoformat(time_str)
                                if start_filter <= dt <= end_filter:
                                    filtered.append(item)
                            except Exception:
                                filtered.append(item)
                        all_items = filtered
                    except (ValueError, TypeError):
                        pass

        # ----------------------------
        # 去重处理（只限制关联表中的 DataID 不重复）
        # ----------------------------
        seen_data_ids = set()
        unique_items = []
        for item in all_items:
            data_id = item.get('DataID')
            if data_id is not None and data_id not in seen_data_ids:
                seen_data_ids.add(data_id)
                unique_items.append(item)
        all_items = unique_items

        for item in all_items:
            item.pop('DataID', None)

        # ----------------------------
        # 最终分页（最外层，保证任何情况都返回）
        # ----------------------------
        control_params = params.get('control', {})
        page = control_params.get('pageNo', control_params.get('page', 1))
        page_size = control_params.get('pageSize', 5)

        total_count = len(all_items)
        start_index = (page - 1) * page_size
        paginated_items = all_items[start_index: start_index + page_size]

        return jsonify({
            "data": {
                "items": paginated_items,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200, "message": "success"
        })

    except Exception as e:
        print(f"EO影像关联查询内部错误: {e}")
        print(traceback.format_exc())
        return jsonify({"code": 500, "message": "Internal Server Error"}), 500





# def parse_geometry_field(geom_value):
#     """统一几何字段转换为WKT字符串"""
#     if not geom_value:
#         return None
#     try:
#         geom_bytes = geom_value
#         if isinstance(geom_bytes, str):
#             geom_bytes = bytes.fromhex(geom_bytes)
#         if len(geom_bytes) > 4:
#             geom_bytes = geom_bytes[4:]
#         geom_obj = wkb.loads(geom_bytes)
#         return geom_obj.wkt
#     except Exception as e:
#         print(f"Geometry 转 WKT 出错: {e}")
#         return None


@ar_bp.route('/multi-task-id-association', methods=['POST'])
def query_multi_task_id_association():
    """
    多任务ID关联查询：
    1. 首先判断目标ID是否在任务表中存在（id + currentDataType）；
    2. 若存在，获取对应 TaskID 集合；
    3. 再根据这些 TaskID 和目标 dataType，从 DWD_Task_Rel 找出所有 DataID；
    4. 最后到对应子表中查出详细数据。
    """


    # ----------------------------
    # 数据类型映射表（根据需要可继续扩展）
    # ----------------------------
    TABLE_MAP = {
        7: FDL_EO_Image,
        8: fdl_product_information,
        20: FDL_EO_Image,

    }

    # ----------------------------
    # 参数校验
    # ----------------------------
    request_schema = TargetAssociationRequestSchema()
    try:
        params = request_schema.load(request.get_json())
    except ValidationError as err:
        return jsonify({"code": 400, "message": "参数校验失败", "errors": err.messages}), 400
    except Exception:
        return jsonify({"code": 400, "message": "请求体必须是JSON格式"}), 400

    try:
        if 'id' in params and params['id'] is not None:
            params['id'] = str(params['id'])

        # 参数准备
        data_types = params.get('dataType', [])
        filter_params = params.get('filter', {})
        all_items = []
        # ---------------------------------------
        # 仅当 dataType 中包含 7 且有 id 时执行任务关联逻辑
        # ---------------------------------------
        if 7 in data_types  and params.get('id'):
            # 1️⃣ 资格验证：id + currentDataType 是否存在于任务关联表
            rels = DWD_Task_Rel.query.filter_by(
                data_id=params['id'],
                data_type=params.get('currentDataType')
            ).all()
            if rels:
                # 2️⃣ 拿到 TaskID 集合
                taskid_set = {rel.task_id for rel in rels if rel.task_id is not None}
                print(taskid_set)
                # 3️⃣ 基于 TaskID + dataType 查询所有符合条件的 DataID
                # rel_records = DWD_Task_Rel.query.filter(
                #     DWD_Task_Rel.task_id.in_(taskid_set),
                #     DWD_Task_Rel.data_type.in_(data_types)
                # ).all()
                # 3️⃣ 先基于时间范围过滤关联表（按 DataDate）
                rel_filter_query = DWD_Task_Rel.query.filter(
                    DWD_Task_Rel.task_id.in_(taskid_set),
                    DWD_Task_Rel.data_type.in_(data_types)
                )

                # ✅ 新增：基于 DataDate 进行第一层过滤
                if params.get('start') and params.get('end'):
                    rel_filter_query = rel_filter_query.filter(
                        DWD_Task_Rel.data_date.between(params['start'], params['end'])
                    )

                rel_records = rel_filter_query.all()
                dataid_set = {rel.data_id for rel in rel_records if rel.data_id is not None}

                # 4️⃣ 遍历每种目标 dataType，对应不同子表查询
                for dtype in data_types:
                    model = TABLE_MAP.get(dtype)
                    if not model:
                        continue  # 没有对应模型则跳过

                    # 查询子表数据
                    sub_query = model.query.filter(model.data_id.in_(dataid_set))
                    # 如果有时间范围，进行第一层过滤

                    sub_results = sub_query.all()
                    items_to_process = []
                    # 5️⃣ 组装结果项（此处以 EO影像为例）
                    for image in sub_results:
                        # print(1111111111111)
                        item = {
                            # ===== 基础标识 =====
                            "id": image.id,
                            "dataId": image.data_id,
                            "dataType": dtype,
                            "dataTypeName": DATA_TYPE_MAP.get(dtype, "未知类型"),

                            # ===== 任务与文件 =====
                            "taskId": image.task_id,
                            "fileName": image.file_name,
                            "dataPath": image.data_path,
                            "dataSize": image.data_size,
                            "fileId": image.file_id,

                            # ===== 卫星 / 传感器 =====
                            "satelliteId": image.satellite_id,
                            "sensorId": image.sensor_id,

                            # ===== 产品信息 =====
                            "productLevel": image.product_level,
                            "productType": image.product_type,
                            "productId": image.product_id,
                            "productDate": image.product_date.isoformat() if image.product_date else None,

                            # ===== 成像时间 =====
                            "imageStartDate": image.image_start_date.isoformat() if image.image_start_date else None,
                            "imageEndDate": image.image_end_date.isoformat() if image.image_end_date else None,

                            # ===== 成像质量 / 模式 =====
                            "imageQuality": image.image_quality,
                            "imageMode": image.image_mode,

                            # ===== 轨道 / 计划 =====
                            "recStationId": image.rec_station_id,
                            "orbitId": image.orbit_id,
                            "obsPlanId": image.obs_plan_id,
                            "sceneId": image.scene_id,

                            # ===== 姿态角 =====
                            "rollAngle": image.roll_angle,
                            "pitchAngle": image.pitch_angle,
                            "yawAngle": image.yaw_angle,

                            # ===== 太阳角 =====
                            "sunElevation": image.sun_elevation,
                            "sunAzimuth": image.sun_azimuth,

                            # ===== 归档 / 云量 =====
                            "archiveDate": image.archive_date.isoformat() if image.archive_date else None,
                            "cloudPercent": image.cloud_percent,

                            # ===== 状态标记 =====
                            "favoritesFlag": image.favorites_flag,
                            "recycleFlag": image.recycle_flag,
                            "sensitiveFlag": image.sensitive_flag,
                            "dssFlag": image.dss_flag,
                            "idsFlag": image.ids_flag,
                            "existFlag": image.exist_flag,

                            # ===== 预览 =====
                            "thumb": image.thumb,
                            "thumbId": image.thumb_id,
                            "browse": image.browse,
                            "browseId": image.browse_id,

                            # ===== 数据生命周期 =====
                            "deadTime": image.dead_time,
                            "createDept": image.create_dept,
                            "createBy": image.create_by,
                            "createTime": image.create_time.isoformat() if image.create_time else None,
                            "updateBy": image.update_by,
                            "updateTime": image.update_time.isoformat() if image.update_time else None,
                            "insertTime": image.insert_time.isoformat() if image.insert_time else None,

                            # ===== 空间信息 =====
                            "spatial": parse_geometry_field(image.spatial),
                            "mgrsGrids": image.mgrs_grids,

                            # ===== 下载 =====
                            "downloadCount": image.download_count,
                            "downloadSize": image.download_size,

                            # ===== 融合 / 地球模型 =====
                            "fusionMethod": image.fusion_method,
                            "earthModel": image.earth_model,
                            "pixelSpacing": image.pixel_spacing,
                            "qualityProcessingTime": image.quality_processing_time.isoformat()
                            if image.quality_processing_time else None,

                            # ===== 精度指标 =====
                            "stdDxy": image.std_dxy,
                            "ce90Dxy": image.ce90_dxy,
                            "avgDxy": image.avg_dxy,

                            # ===== 质量指标 =====
                            "colorDiffFlag": image.color_diff_flag,
                            "colorDiffNums": image.color_diff_nums,
                            "colorQualityGrade": image.color_quality_grade,

                            "dataLoseFlag": image.data_lose_flag,
                            "dataLoseNums": image.data_lose_nums,
                            "dataQualityGrade": image.data_quality_grade,

                            "saturationOverflowFlag": image.saturation_overflow_flag,
                            "saturationOverflowNums": image.saturation_overflow_nums,
                            "saturationQualityGrade": image.saturation_quality_grade,

                            # ===== MTF / SNR =====
                            "avgMtfH": image.avg_mtf_h,
                            "avgMtfV": image.avg_mtf_v,
                            "avgSnr": image.avg_snr,

                            # ===== JSON 明细 =====
                            "dataDetail": image.data_detail,
                            "qualityDetail": image.quality_detail,
                            "sarDetail": image.sar_detail,

                            # ===== 中心 / 四角 =====
                            "centerLatitude": image.center_latitude,
                            "centerLongitude": image.center_longitude,
                            "upperLeftLatitude": image.upper_left_latitude,
                            "upperLeftLongitude": image.upper_left_longitude,
                            "upperRightLatitude": image.upper_right_latitude,
                            "upperRightLongitude": image.upper_right_longitude,
                            "lowerLeftLatitude": image.lower_left_latitude,
                            "lowerLeftLongitude": image.lower_left_longitude,
                            "lowerRightLatitude": image.lower_right_latitude,
                            "lowerRightLongitude": image.lower_right_longitude,

                            # ===== 订单 / 任务 =====
                            "segmentId": image.segment_id,
                            "orderId": image.order_id,
                            "jobId": image.job_id,

                            # ===== 区域标记 =====
                            "countryFlag": image.country_flag,
                            "provinceFlag": image.province_flag,
                            "cityFlag": image.city_flag,

                            # ===== 行列号 =====
                            "scenePath": image.scene_path,
                            "sceneRow": image.scene_row,
                            "scenePathBias": image.scene_path_bias,
                            "sceneRowBias": image.scene_row_bias,
                            "sceneCount": image.scene_count,

                            # ===== 原始数据 =====
                            "l0DataId": image.l0_data_id,
                            "rawDataId": image.raw_data_id,

                            # ===== 存储 =====
                            "dmsStoreFlag": image.dms_store_flag,

                            # ===== 目标 / 解译 =====
                            "areaTarget": image.area_target,
                            "targetName": image.target_name,
                            "targetId": image.target_id,
                            "isProcessed": image.isProcessed,
                            "interpreted": image.interpreted,

                            # ===== 地理语义 =====
                            "geTerrainType": image.geTerrainType,
                            "geLandCover": image.geLandCover,
                            "geNaturalGeoEntities": image.geNaturalGeoEntities,
                            "kaAreaCategory": image.kaAreaCategory,

                            "targetType": image.targetType,
                            "kafcFacilityCategory": image.kafcFacilityCategory,
                            "targetsState": image.targetsState,
                            "targetsPosition": image.targetsPosition,

                            # ===== 说明 =====
                            "description": image.description,

                            # ===== 质量 / 批次 =====
                            "associationTag": image.associationTag,
                            "batchJobId": image.batch_job_id,
                            "batchJobTime": image.batch_job_time.isoformat() if image.batch_job_time else None,
                            "parseSourceType": image.parse_source_type,

                            "dataQualityResult": image.data_quality_result,
                            "dataQualityGfxjcResult": image.data_quality_gfxjc_result,
                            "dataQualityRangeResult": image.data_quality_range_result,
                            "dataQualityNullResult": image.data_quality_null_result,
                            "dataQualityYzxResult": image.data_quality_yzx_result,

                            "pkId": image.pk_id,
                            "dqmUpdateTask": image.dqm_update_task,

                            # ===== 站点 / 质量 =====
                            "station": image.station,
                            "crossSiteBackup": image.cross_site_backup,
                            "qualityFailedFlag": image.quality_failed_flag,
                        }
                        items_to_process.append(item)

                    start_filter = end_filter = None
                    if isinstance(filter_params.get('imageDate_'), list) and len(filter_params['imageDate_']) == 2:
                        try:
                            # 支持 "YYYY-MM-DD HH:MM:SS" 或 ISO 字符串
                            start_filter = datetime.fromisoformat(filter_params['imageDate_'][0])
                            end_filter = datetime.fromisoformat(filter_params['imageDate_'][1])
                        except (ValueError, TypeError):
                            start_filter = end_filter = None

                    # 读取其它筛选条件（保持原有命名）
                    product_level_val = filter_params.get('productLevel')
                    satellite_id_val = filter_params.get('satelliteId')
                    product_type_val = filter_params.get('productType')
                    sensor_id_val = filter_params.get('sensorId')

                    # 逐条对 items_to_process 做过滤，并把通过的加入 all_items
                    for item in items_to_process:
                        # 1) imageDate_ 时间过滤（如果传了范围）
                        if start_filter and end_filter:
                            create_time_str = item.get('imageStartDate')
                            if not create_time_str:
                                # 没有时间字段的 item 直接跳过（如果你希望保留，可改为 pass）
                                continue
                            try:
                                create_dt = datetime.fromisoformat(create_time_str)
                            except (ValueError, TypeError):
                                # 无法解析则跳过该条（或可改为放行，视需求）
                                continue
                            if not (start_filter <= create_dt <= end_filter):
                                continue

                        # 2) productLevel 精确匹配（如果传了）
                        if product_level_val is not None and product_level_val != '':
                            # 使用字符串比较以兼容 int/str 混合情况
                            if item.get('productLevel') is None or str(item.get('productLevel')) != str(
                                    product_level_val):
                                continue

                        # 3) satelliteId 精确匹配（如果传了）
                        if satellite_id_val is not None and satellite_id_val != '':
                            if item.get('satelliteId') is None or str(item.get('satelliteId')) != str(satellite_id_val):
                                continue

                        # 4) productType 精确匹配（如果传了）
                        if product_type_val is not None and product_type_val != '':
                            if item.get('productType') is None or str(item.get('productType')) != str(product_type_val):
                                continue

                        # 5) sensorId 精确匹配（如果传了）
                        if sensor_id_val is not None and sensor_id_val != '':
                            if item.get('sensorId') is None or str(item.get('sensorId')) != str(sensor_id_val):
                                continue

                        # 通过全部过滤后加入最终列表
                        all_items.append(item)

        if 20 in data_types  and params.get('id'):
            print(5555555555555555555)
            # 1️⃣ 资格验证：id + currentDataType 是否存在于任务关联表
            rels = DWD_Task_Rel.query.filter_by(
                data_id=params['id'],
                data_type=params.get('currentDataType')
            ).all()
            if rels:
                # 2️⃣ 拿到 TaskID 集合
                taskid_set = {rel.task_id for rel in rels if rel.task_id is not None}
                print(taskid_set)
                rel_filter_query = DWD_Task_Rel.query.filter(
                    DWD_Task_Rel.task_id.in_(taskid_set),
                    DWD_Task_Rel.data_type.in_(data_types)
                )

                # ✅ 新增：基于 DataDate 进行第一层过滤
                if params.get('start') and params.get('end'):
                    rel_filter_query = rel_filter_query.filter(
                        DWD_Task_Rel.data_date.between(params['start'], params['end'])
                    )
                rel_records = rel_filter_query.all()
                print(rel_records)
                dataid_set = {rel.data_id for rel in rel_records if rel.data_id is not None}
                print(dataid_set)
                # 4️⃣ 遍历每种目标 dataType，对应不同子表查询
                for dtype in data_types:
                    model = TABLE_MAP.get(dtype)
                    if not model:
                        continue  # 没有对应模型则跳过

                    # 查询子表数据
                    sub_query = model.query.filter(model.data_id.in_(dataid_set))
                    # 如果有时间范围，进行第一层过滤

                    sub_results = sub_query.all()
                    items_to_process = []
                    # 5️⃣ 组装结果项（此处以 EO影像为例）
                    for image in sub_results:
                        item = {
                            # ===== 基础标识 =====
                            "id": image.id,
                            "dataId": image.data_id,
                            "dataType": dtype,
                            "dataTypeName": DATA_TYPE_MAP.get(dtype, "未知类型"),

                            # ===== 任务与文件 =====
                            "taskId": image.task_id,
                            "fileName": image.file_name,
                            "dataPath": image.data_path,
                            "dataSize": image.data_size,
                            "fileId": image.file_id,

                            # ===== 卫星 / 传感器 =====
                            "satelliteId": image.satellite_id,
                            "sensorId": image.sensor_id,

                            # ===== 产品信息 =====
                            "productLevel": image.product_level,
                            "productType": image.product_type,
                            "productId": image.product_id,
                            "productDate": image.product_date.isoformat() if image.product_date else None,

                            # ===== 成像时间 =====
                            "imageStartDate": image.image_start_date.isoformat() if image.image_start_date else None,
                            "imageEndDate": image.image_end_date.isoformat() if image.image_end_date else None,

                            # ===== 成像质量 / 模式 =====
                            "imageQuality": image.image_quality,
                            "imageMode": image.image_mode,

                            # ===== 轨道 / 计划 =====
                            "recStationId": image.rec_station_id,
                            "orbitId": image.orbit_id,
                            "obsPlanId": image.obs_plan_id,
                            "sceneId": image.scene_id,

                            # ===== 姿态角 =====
                            "rollAngle": image.roll_angle,
                            "pitchAngle": image.pitch_angle,
                            "yawAngle": image.yaw_angle,

                            # ===== 太阳角 =====
                            "sunElevation": image.sun_elevation,
                            "sunAzimuth": image.sun_azimuth,

                            # ===== 归档 / 云量 =====
                            "archiveDate": image.archive_date.isoformat() if image.archive_date else None,
                            "cloudPercent": image.cloud_percent,

                            # ===== 状态标记 =====
                            "favoritesFlag": image.favorites_flag,
                            "recycleFlag": image.recycle_flag,
                            "sensitiveFlag": image.sensitive_flag,
                            "dssFlag": image.dss_flag,
                            "idsFlag": image.ids_flag,
                            "existFlag": image.exist_flag,

                            # ===== 预览 =====
                            "thumb": image.thumb,
                            "thumbId": image.thumb_id,
                            "browse": image.browse,
                            "browseId": image.browse_id,

                            # ===== 数据生命周期 =====
                            "deadTime": image.dead_time,
                            "createDept": image.create_dept,
                            "createBy": image.create_by,
                            "createTime": image.create_time.isoformat() if image.create_time else None,
                            "updateBy": image.update_by,
                            "updateTime": image.update_time.isoformat() if image.update_time else None,
                            "insertTime": image.insert_time.isoformat() if image.insert_time else None,

                            # ===== 空间信息 =====
                            "spatial": parse_geometry_field(image.spatial),
                            "mgrsGrids": image.mgrs_grids,

                            # ===== 下载 =====
                            "downloadCount": image.download_count,
                            "downloadSize": image.download_size,

                            # ===== 融合 / 地球模型 =====
                            "fusionMethod": image.fusion_method,
                            "earthModel": image.earth_model,
                            "pixelSpacing": image.pixel_spacing,
                            "qualityProcessingTime": image.quality_processing_time.isoformat()
                            if image.quality_processing_time else None,

                            # ===== 精度指标 =====
                            "stdDxy": image.std_dxy,
                            "ce90Dxy": image.ce90_dxy,
                            "avgDxy": image.avg_dxy,

                            # ===== 质量指标 =====
                            "colorDiffFlag": image.color_diff_flag,
                            "colorDiffNums": image.color_diff_nums,
                            "colorQualityGrade": image.color_quality_grade,

                            "dataLoseFlag": image.data_lose_flag,
                            "dataLoseNums": image.data_lose_nums,
                            "dataQualityGrade": image.data_quality_grade,

                            "saturationOverflowFlag": image.saturation_overflow_flag,
                            "saturationOverflowNums": image.saturation_overflow_nums,
                            "saturationQualityGrade": image.saturation_quality_grade,

                            # ===== MTF / SNR =====
                            "avgMtfH": image.avg_mtf_h,
                            "avgMtfV": image.avg_mtf_v,
                            "avgSnr": image.avg_snr,

                            # ===== JSON 明细 =====
                            "dataDetail": image.data_detail,
                            "qualityDetail": image.quality_detail,
                            "sarDetail": image.sar_detail,

                            # ===== 中心 / 四角 =====
                            "centerLatitude": image.center_latitude,
                            "centerLongitude": image.center_longitude,
                            "upperLeftLatitude": image.upper_left_latitude,
                            "upperLeftLongitude": image.upper_left_longitude,
                            "upperRightLatitude": image.upper_right_latitude,
                            "upperRightLongitude": image.upper_right_longitude,
                            "lowerLeftLatitude": image.lower_left_latitude,
                            "lowerLeftLongitude": image.lower_left_longitude,
                            "lowerRightLatitude": image.lower_right_latitude,
                            "lowerRightLongitude": image.lower_right_longitude,

                            # ===== 订单 / 任务 =====
                            "segmentId": image.segment_id,
                            "orderId": image.order_id,
                            "jobId": image.job_id,

                            # ===== 区域标记 =====
                            "countryFlag": image.country_flag,
                            "provinceFlag": image.province_flag,
                            "cityFlag": image.city_flag,

                            # ===== 行列号 =====
                            "scenePath": image.scene_path,
                            "sceneRow": image.scene_row,
                            "scenePathBias": image.scene_path_bias,
                            "sceneRowBias": image.scene_row_bias,
                            "sceneCount": image.scene_count,

                            # ===== 原始数据 =====
                            "l0DataId": image.l0_data_id,
                            "rawDataId": image.raw_data_id,

                            # ===== 存储 =====
                            "dmsStoreFlag": image.dms_store_flag,

                            # ===== 目标 / 解译 =====
                            "areaTarget": image.area_target,
                            "targetName": image.target_name,
                            "targetId": image.target_id,
                            "isProcessed": image.isProcessed,
                            "interpreted": image.interpreted,

                            # ===== 地理语义 =====
                            "geTerrainType": image.geTerrainType,
                            "geLandCover": image.geLandCover,
                            "geNaturalGeoEntities": image.geNaturalGeoEntities,
                            "kaAreaCategory": image.kaAreaCategory,

                            "targetType": image.targetType,
                            "kafcFacilityCategory": image.kafcFacilityCategory,
                            "targetsState": image.targetsState,
                            "targetsPosition": image.targetsPosition,

                            # ===== 说明 =====
                            "description": image.description,

                            # ===== 质量 / 批次 =====
                            "associationTag": image.associationTag,
                            "batchJobId": image.batch_job_id,
                            "batchJobTime": image.batch_job_time.isoformat() if image.batch_job_time else None,
                            "parseSourceType": image.parse_source_type,

                            "dataQualityResult": image.data_quality_result,
                            "dataQualityGfxjcResult": image.data_quality_gfxjc_result,
                            "dataQualityRangeResult": image.data_quality_range_result,
                            "dataQualityNullResult": image.data_quality_null_result,
                            "dataQualityYzxResult": image.data_quality_yzx_result,

                            "pkId": image.pk_id,
                            "dqmUpdateTask": image.dqm_update_task,

                            # ===== 站点 / 质量 =====
                            "station": image.station,
                            "crossSiteBackup": image.cross_site_backup,
                            "qualityFailedFlag": image.quality_failed_flag,
                        }
                        items_to_process.append(item)

                    start_filter = end_filter = None
                    if isinstance(filter_params.get('imageDate_'), list) and len(filter_params['imageDate_']) == 2:
                        try:
                            # 支持 "YYYY-MM-DD HH:MM:SS" 或 ISO 字符串
                            start_filter = datetime.fromisoformat(filter_params['imageDate_'][0])
                            end_filter = datetime.fromisoformat(filter_params['imageDate_'][1])
                        except (ValueError, TypeError):
                            start_filter = end_filter = None

                    # 读取其它筛选条件（保持原有命名）
                    product_level_val = filter_params.get('productLevel')
                    satellite_id_val = filter_params.get('satelliteId')
                    product_type_val = filter_params.get('productType')
                    sensor_id_val = filter_params.get('sensorId')

                    # 逐条对 items_to_process 做过滤，并把通过的加入 all_items
                    for item in items_to_process:
                        # 1) imageDate_ 时间过滤（如果传了范围）
                        if start_filter and end_filter:
                            create_time_str = item.get('imageStartDate')
                            if not create_time_str:
                                # 没有时间字段的 item 直接跳过（如果你希望保留，可改为 pass）
                                continue
                            try:
                                create_dt = datetime.fromisoformat(create_time_str)
                            except (ValueError, TypeError):
                                # 无法解析则跳过该条（或可改为放行，视需求）
                                continue
                            if not (start_filter <= create_dt <= end_filter):
                                continue

                        # 2) productLevel 精确匹配（如果传了）
                        if product_level_val is not None and product_level_val != '':
                            # 使用字符串比较以兼容 int/str 混合情况
                            if item.get('productLevel') is None or str(item.get('productLevel')) != str(
                                    product_level_val):
                                continue

                        # 3) satelliteId 精确匹配（如果传了）
                        if satellite_id_val is not None and satellite_id_val != '':
                            if item.get('satelliteId') is None or str(item.get('satelliteId')) != str(satellite_id_val):
                                continue

                        # 4) productType 精确匹配（如果传了）
                        if product_type_val is not None and product_type_val != '':
                            if item.get('productType') is None or str(item.get('productType')) != str(product_type_val):
                                continue

                        # 5) sensorId 精确匹配（如果传了）
                        if sensor_id_val is not None and sensor_id_val != '':
                            if item.get('sensorId') is None or str(item.get('sensorId')) != str(sensor_id_val):
                                continue

                        # 通过全部过滤后加入最终列表
                        all_items.append(item)

        # ----------------------------
        # FDL_Product_Information (8) 处理逻辑
        # ----------------------------

        if 8 in data_types and params.get('id'):
            print("******************")
            rels = DWD_Task_Rel.query.filter_by(
                data_id=params['id'],
                data_type=params.get('currentDataType')
            ).all()
            if rels:
                print("+++++++++++++++++++++++++++")
                taskid_set = {rel.task_id for rel in rels if rel.task_id is not None}

                if taskid_set:
                    rel_records = DWD_Task_Rel.query.filter(
                        DWD_Task_Rel.task_id.in_(taskid_set),
                        DWD_Task_Rel.data_type == 8
                    )
                    # ✅ 新增：基于 DataDate 进行第一层过滤
                    if params.get('start') and params.get('end'):
                        rel_records = rel_records.filter(
                            DWD_Task_Rel.data_date.between(params['start'], params['end'])
                        )

                    rel_records = rel_records.all()

                    print(taskid_set)
                    dataid_set = {rel.data_id for rel in rel_records if rel.data_id is not None}
                    if dataid_set:
                        # 4️⃣ fdl_product_information 初步查询
                        sub_query = fdl_product_information.query.filter(
                            fdl_product_information.data_id.in_(dataid_set)
                        )
                        # ✅ 首次过滤：按照 image_start_date 范围过滤
                        if params.get('start') and params.get('end') and hasattr(fdl_product_information,
                                                                                 'imageStartDate'):
                            try:
                                # 兼容带时区的时间格式（+08:00）
                                def parse_time(t):
                                    from datetime import datetime
                                    if isinstance(t, str):
                                        t = t.replace("Z", "+00:00")
                                        return datetime.fromisoformat(t).replace(tzinfo=None)
                                    return t

                                start_time = parse_time(params['start'])
                                end_time = parse_time(params['end'])

                                print(f"时间过滤区间: {start_time} ~ {end_time}")

                                sub_query = sub_query.filter(
                                    fdl_product_information.image_start_date.between(start_time, end_time)
                                )
                            except Exception as e:
                                print(f"时间过滤解析失败: {e}")

                        # 执行查询
                        sub_results = sub_query.all()

                        items_to_process = []

                        for record in sub_results:
                            item = {
                                "id": record.id,
                                "dataId": record.data_id,

                                # ========= 基础信息 =========
                                "satelliteId": record.satellite_id,
                                "sensorId": record.sensor_id,
                                "productName": record.product_name,
                                "productType": record.product_type,
                                "productLevel": record.product_level,

                                # ========= 目标 / 任务 =========
                                "targetType": record.target_type,
                                "targetTypeCustom": record.targetType,
                                "targetName": record.target_name,
                                "targetId": record.target_id,
                                "areaTarget": record.area_target,
                                "taskCategory": record.task_category,
                                "metaTaskId": record.meta_task_id,
                                "taskId": record.task_id,

                                # ========= 时间 =========
                                "productDate": record.product_date.isoformat() if record.product_date else None,
                                "imageStartDate": record.image_start_date.isoformat() if record.image_start_date else None,
                                "archiveDate": record.archive_date.isoformat() if record.archive_date else None,
                                "overdueTime": record.overdue_time.isoformat() if record.overdue_time else None,
                                "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                                "batchJobTime": record.batch_job_time.isoformat() if record.batch_job_time else None,
                                "createTime": record.create_time.isoformat() if record.create_time else None,  # ✅ 新增

                                # ========= 影像信息 =========
                                "imageId": record.image_id,
                                "imageMode": record.image_mode,
                                "productId": record.product_id,
                                "dataSize": record.data_size,

                                # ========= 中心点 =========
                                "centerLatitude": record.center_latitude,
                                "centerLongitude": record.center_longitude,

                                # ========= 四角坐标 =========
                                "lowerLeftLongitude": record.lower_left_longitude,
                                "lowerLeftLatitude": record.lower_left_latitude,
                                "upperLeftLongitude": record.upper_left_longitude,
                                "upperLeftLatitude": record.upper_left_latitude,
                                "upperRightLongitude": record.upper_right_longitude,
                                "upperRightLatitude": record.upper_right_latitude,
                                "lowerRightLongitude": record.lower_right_longitude,
                                "lowerRightLatitude": record.lower_right_latitude,

                                # ========= 空间 =========
                                "coordinateSystem": record.coordinate_system,
                                "spatial": parse_geometry_field(record.spatial),

                                # ========= 路径 / 浏览 =========
                                "dataPath": record.data_path,
                                "thumb": record.thumb,
                                "thumbId": record.thumb_id,
                                "browse": record.browse,
                                "browseId": record.browse_id,
                                "fileName": record.file_name,
                                "fileId": record.file_id,

                                # ========= 状态 / 标志 =========
                                "favoritesFlag": record.favorites_flag,
                                "recycleFlag": record.recycle_flag,
                                "sensitiveFlag": record.sensitive_flag,
                                "dssFlag": record.dss_flag,
                                "idsFlag": record.ids_flag,
                                "existFlag": record.exist_flag,
                                "qualityFailedFlag": record.quality_failed_flag,
                                "interpreted": record.interpreted,
                                "dmsStoreFlag": record.dms_store_flag,
                                "crossSiteBackup": record.cross_site_backup,
                                "associationTag": record.associationTag,

                                # ========= 下载 =========
                                "downloadCount": record.download_count,
                                "downloadSize": record.download_size,

                                # ========= 区域 =========
                                "countryFlag": record.country_flag,
                                "provinceFlag": record.province_flag,
                                "cityFlag": record.city_flag,

                                # ========= 详情 =========
                                "dataDetail": record.data_detail,
                                "description": record.description,
                                "equipmentFacilityInfo": record.equipment_facility_info,

                                # ========= 业务 =========
                                "orderId": record.order_id,
                                "jobId": record.job_id,
                                "batchJobId": record.batch_job_id,
                                "pkId": record.pk_id,

                                # ========= 站点 / 其他 =========
                                "station": record.station,
                                "deadTime": record.dead_time,
                                "mgrsGrids": record.mgrs_grids,

                                # ========= 质量 =========
                                "dataQualityResult": record.data_quality_result,
                                "dataQualityGfxjcResult": record.data_quality_gfxjc_result,
                                "dataQualityRangeResult": record.data_quality_range_result,
                                "dataQualityYzxResult": record.data_quality_yzx_result,

                                # ========= 审计字段（如前端需要） =========
                                "createBy": record.create_by,
                                "createDept": record.create_dept,
                                "updateBy": record.update_by,
                                "updateTime": record.update_time.isoformat() if record.update_time else None,
                            }
                            items_to_process.append(item)

                        image_date_filter = filter_params.get("imageDate_")
                        if isinstance(image_date_filter, list) and len(image_date_filter) == 2:
                            try:
                                start_filter = datetime.fromisoformat(image_date_filter[0])
                                end_filter = datetime.fromisoformat(image_date_filter[1])
                                items_to_process = [
                                    x for x in items_to_process
                                    if x.get("imageStartDate") and start_filter <= datetime.fromisoformat(
                                        x["imageStartDate"]) <= end_filter
                                ]
                            except (ValueError, TypeError):
                                pass  # 格式不对则不过滤

                        # 2️⃣ 其他字段过滤（可依次拆开处理）
                        satellite_id_val = filter_params.get('satelliteId')
                        if satellite_id_val:
                            items_to_process = [x for x in items_to_process if
                                                str(x.get('satelliteId')) == str(satellite_id_val)]

                        product_type_val = filter_params.get('targetType')
                        if product_type_val:
                            items_to_process = [x for x in items_to_process if
                                                str(x.get('targetType')) == str(product_type_val)]

                        sensor_id_val = filter_params.get('sensorId')
                        if sensor_id_val:
                            items_to_process = [x for x in items_to_process if
                                                str(x.get('sensorId')) == str(sensor_id_val)]

                        all_items.extend(items_to_process)

        if 9 in data_types and params.get('id'):
            print("******************")
            rels = DWD_Task_Rel.query.filter_by(
                data_id=params['id'],
                data_type=params.get('currentDataType')
            ).all()
            if rels:
                print("+++++++++++++++++++++++++++")
                taskid_set = {rel.task_id for rel in rels if rel.task_id is not None}

                if taskid_set:
                    rel_records = DWD_Task_Rel.query.filter(
                        DWD_Task_Rel.task_id.in_(taskid_set),
                        DWD_Task_Rel.data_type == 9
                    )
                    # ✅ 新增：基于 DataDate 进行第一层过滤
                    if params.get('start') and params.get('end'):
                        rel_records = rel_records.filter(
                            DWD_Task_Rel.data_date.between(params['start'], params['end'])
                        )

                    rel_records = rel_records.all()

                    print(taskid_set)
                    dataid_set = {rel.data_id for rel in rel_records if rel.data_id is not None}
                    if dataid_set:
                        # 4️⃣ fdl_product_information 初步查询
                        sub_query = fdl_product_information.query.filter(
                            fdl_product_information.data_id.in_(dataid_set)
                        )
                        # ✅ 首次过滤：按照 image_start_date 范围过滤
                        if params.get('start') and params.get('end') and hasattr(fdl_product_information,
                                                                                 'imageStartDate'):
                            try:
                                # 兼容带时区的时间格式（+08:00）
                                def parse_time(t):
                                    from datetime import datetime
                                    if isinstance(t, str):
                                        t = t.replace("Z", "+00:00")
                                        return datetime.fromisoformat(t).replace(tzinfo=None)
                                    return t

                                start_time = parse_time(params['start'])
                                end_time = parse_time(params['end'])

                                print(f"时间过滤区间: {start_time} ~ {end_time}")

                                sub_query = sub_query.filter(
                                    fdl_product_information.image_start_date.between(start_time, end_time)
                                )
                            except Exception as e:
                                print(f"时间过滤解析失败: {e}")

                        # 执行查询
                        sub_results = sub_query.all()

                        items_to_process = []

                        for record in sub_results:
                            item = {
                                "id": record.id,
                                "dataId": record.data_id,

                                # ========= 基础信息 =========
                                "satelliteId": record.satellite_id,
                                "sensorId": record.sensor_id,
                                "productName": record.product_name,
                                "productType": record.product_type,
                                "productLevel": record.product_level,

                                # ========= 目标 / 任务 =========
                                "targetType": record.target_type,
                                "targetTypeCustom": record.targetType,
                                "targetName": record.target_name,
                                "targetId": record.target_id,
                                "areaTarget": record.area_target,
                                "taskCategory": record.task_category,
                                "metaTaskId": record.meta_task_id,
                                "taskId": record.task_id,

                                # ========= 时间 =========
                                "productDate": record.product_date.isoformat() if record.product_date else None,
                                "imageStartDate": record.image_start_date.isoformat() if record.image_start_date else None,
                                "archiveDate": record.archive_date.isoformat() if record.archive_date else None,
                                "overdueTime": record.overdue_time.isoformat() if record.overdue_time else None,
                                "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                                "batchJobTime": record.batch_job_time.isoformat() if record.batch_job_time else None,
                                "createTime": record.create_time.isoformat() if record.create_time else None,  # ✅ 新增

                                # ========= 影像信息 =========
                                "imageId": record.image_id,
                                "imageMode": record.image_mode,
                                "productId": record.product_id,
                                "dataSize": record.data_size,

                                # ========= 中心点 =========
                                "centerLatitude": record.center_latitude,
                                "centerLongitude": record.center_longitude,

                                # ========= 四角坐标 =========
                                "lowerLeftLongitude": record.lower_left_longitude,
                                "lowerLeftLatitude": record.lower_left_latitude,
                                "upperLeftLongitude": record.upper_left_longitude,
                                "upperLeftLatitude": record.upper_left_latitude,
                                "upperRightLongitude": record.upper_right_longitude,
                                "upperRightLatitude": record.upper_right_latitude,
                                "lowerRightLongitude": record.lower_right_longitude,
                                "lowerRightLatitude": record.lower_right_latitude,

                                # ========= 空间 =========
                                "coordinateSystem": record.coordinate_system,
                                "spatial": parse_geometry_field(record.spatial),

                                # ========= 路径 / 浏览 =========
                                "dataPath": record.data_path,
                                "thumb": record.thumb,
                                "thumbId": record.thumb_id,
                                "browse": record.browse,
                                "browseId": record.browse_id,
                                "fileName": record.file_name,
                                "fileId": record.file_id,

                                # ========= 状态 / 标志 =========
                                "favoritesFlag": record.favorites_flag,
                                "recycleFlag": record.recycle_flag,
                                "sensitiveFlag": record.sensitive_flag,
                                "dssFlag": record.dss_flag,
                                "idsFlag": record.ids_flag,
                                "existFlag": record.exist_flag,
                                "qualityFailedFlag": record.quality_failed_flag,
                                "interpreted": record.interpreted,
                                "dmsStoreFlag": record.dms_store_flag,
                                "crossSiteBackup": record.cross_site_backup,
                                "associationTag": record.associationTag,

                                # ========= 下载 =========
                                "downloadCount": record.download_count,
                                "downloadSize": record.download_size,

                                # ========= 区域 =========
                                "countryFlag": record.country_flag,
                                "provinceFlag": record.province_flag,
                                "cityFlag": record.city_flag,

                                # ========= 详情 =========
                                "dataDetail": record.data_detail,
                                "description": record.description,
                                "equipmentFacilityInfo": record.equipment_facility_info,

                                # ========= 业务 =========
                                "orderId": record.order_id,
                                "jobId": record.job_id,
                                "batchJobId": record.batch_job_id,
                                "pkId": record.pk_id,

                                # ========= 站点 / 其他 =========
                                "station": record.station,
                                "deadTime": record.dead_time,
                                "mgrsGrids": record.mgrs_grids,

                                # ========= 质量 =========
                                "dataQualityResult": record.data_quality_result,
                                "dataQualityGfxjcResult": record.data_quality_gfxjc_result,
                                "dataQualityRangeResult": record.data_quality_range_result,
                                "dataQualityYzxResult": record.data_quality_yzx_result,

                                # ========= 审计字段（如前端需要） =========
                                "createBy": record.create_by,
                                "createDept": record.create_dept,
                                "updateBy": record.update_by,
                                "updateTime": record.update_time.isoformat() if record.update_time else None,
                            }
                            items_to_process.append(item)

                        image_date_filter = filter_params.get("imageDate_")
                        if isinstance(image_date_filter, list) and len(image_date_filter) == 2:
                            try:
                                start_filter = datetime.fromisoformat(image_date_filter[0])
                                end_filter = datetime.fromisoformat(image_date_filter[1])
                                items_to_process = [
                                    x for x in items_to_process
                                    if x.get("imageStartDate") and start_filter <= datetime.fromisoformat(
                                        x["imageStartDate"]) <= end_filter
                                ]
                            except (ValueError, TypeError):
                                pass  # 格式不对则不过滤

                        # 2️⃣ 其他字段过滤（可依次拆开处理）
                        satellite_id_val = filter_params.get('satelliteId')
                        if satellite_id_val:
                            items_to_process = [x for x in items_to_process if
                                                str(x.get('satelliteId')) == str(satellite_id_val)]

                        product_type_val = filter_params.get('targetType')
                        if product_type_val:
                            items_to_process = [x for x in items_to_process if
                                                str(x.get('targetType')) == str(product_type_val)]

                        sensor_id_val = filter_params.get('sensorId')
                        if sensor_id_val:
                            items_to_process = [x for x in items_to_process if
                                                str(x.get('sensorId')) == str(sensor_id_val)]

                        all_items.extend(items_to_process)


        if 1 in data_types and params.get('id'):
            print("****************** dataType 1 ******************")
            # 1️⃣ 查询任务关联表，检查 id + currentDataType 是否存在
            rels = DWD_Task_Rel.query.filter_by(
                data_id=params['id'],
                data_type=params.get('currentDataType')
            ).all()

            if rels:
                print("+++++++++++++++++++++++++++ dataType 1 +++++++++++++++++++++++++++")
                # 2️⃣ 获取 TaskID 集合
                taskid_set = {rel.task_id for rel in rels if rel.task_id is not None}
                if taskid_set:
                    # 3️⃣ 查询关联任务表获取所有符合条件的 DataID
                    rel_records = DWD_Task_Rel.query.filter(
                        DWD_Task_Rel.task_id.in_(taskid_set),
                        DWD_Task_Rel.data_type == 1
                    )

                    # ✅ 新增：基于 DataDate 进行第一层过滤
                    if params.get('start') and params.get('end'):
                        rel_records = rel_records.filter(
                            DWD_Task_Rel.data_date.between(params['start'], params['end'])
                        )

                    rel_records = rel_records.all()
                    print(taskid_set)
                    print(123)
                    dataid_set = {rel.data_id for rel in rel_records if rel.data_id is not None}
                    print(dataid_set)
                    if dataid_set:
                        # 4️⃣ FDL_SUR_PRODUCTION 初步查询
                        sub_query = FDL_SUR_PRODUCTION.query.filter(
                            FDL_SUR_PRODUCTION.data_id.in_(dataid_set)
                        )

                        # ✅ 首次过滤：按照 image_start_date 范围过滤
                        if params.get('start') and params.get('end') and hasattr(FDL_SUR_PRODUCTION,
                                                                                 'image_start_date'):
                            try:
                                # 兼容带时区的时间格式（+08:00）
                                def parse_time(t):
                                    from datetime import datetime
                                    if isinstance(t, str):
                                        t = t.replace("Z", "+00:00")
                                        return datetime.fromisoformat(t).replace(tzinfo=None)
                                    return t

                                start_time = parse_time(params['start'])
                                end_time = parse_time(params['end'])

                                print(f"时间过滤区间: {start_time} ~ {end_time}")

                                sub_query = sub_query.filter(
                                    FDL_SUR_PRODUCTION.image_start_date.between(start_time, end_time)
                                )
                            except Exception as e:
                                print(f"时间过滤解析失败: {e}")

                        # 执行查询
                        sub_results = sub_query.all()
                        items_to_process = []

                        print(22222)
                        # 5️⃣ 组装返回字段
                        for record in sub_results:
                            all_items.append({
                                "id": record.id, "dataId": record.data_id,
                                "satelliteId": record.satellite_id, "sensorId": record.sensor_id,
                                "productLevel": record.product_level,
                                "graphName": record.graph_name,
                                "imageStartDate": record.image_start_date.isoformat() if record.image_start_date else None,
                                "imageEndDate": record.image_end_date.isoformat() if record.image_end_date else None,
                                "productionStation": record.production_station, "dataFormat": record.data_format,
                                "productDate": record.product_date.isoformat() if record.product_date else None,
                                "pixelSpacing": record.pixel_spacing, "imageMode": record.image_mode,
                                "centerLatitude": record.center_latitude,
                                "centerLongitude": record.center_longitude, "productId": record.product_id,
                                "dataSize": record.data_size,
                                "lowerLeftLongitude": record.lower_left_longitude,
                                "lowerLeftLatitude": record.lower_left_latitude,
                                "upperLeftLongitude": record.upper_left_longitude,
                                "upperLeftLatitude": record.upper_left_latitude,
                                "upperRightLongitude": record.upper_right_longitude,
                                "upperRightLatitude": record.upper_right_latitude,
                                "lowerRightLongitude": record.lower_right_longitude,
                                "lowerRightLatitude": record.lower_right_latitude,
                                "datum": record.datum, "heightDatum": record.height_datum,
                                "archiveDate": record.archive_date.isoformat() if record.archive_date else None,
                                "favoritesFlag": record.favorites_flag, "recycleFlag": record.recycle_flag,
                                "dataPath": record.data_path,
                                "thumb": record.thumb, "thumbId": record.thumb_id, "browse": record.browse,
                                "browseId": record.browse_id,
                                "deadTime": record.dead_time, "sensitiveFlag": record.sensitive_flag,
                                "dssFlag": record.dss_flag,
                                "idsFlag": record.ids_flag, "taskId": record.task_id,
                                "spatial": parse_geometry_field(record.spatial),
                                "downloadCount": record.download_count, "downloadSize": record.download_size,
                                "dataDetail": record.data_detail,
                                "overdueTime": record.overdue_time.isoformat() if record.overdue_time else None,
                                "createDept": record.create_dept, "createBy": record.create_by,
                                "createTime": record.create_time.isoformat() if record.create_time else None,
                                "updateBy": record.update_by,
                                "updateTime": record.update_time.isoformat() if record.update_time else None,
                                "orderId": record.order_id, "fileName": record.file_name, "jobId": record.job_id,
                                "cityFlag": record.city_flag,
                                "countryFlag": record.country_flag, "provinceFlag": record.province_flag,
                                "dmsStoreFlag": record.dms_store_flag,
                                "areaTarget": record.area_target, "targetName": record.target_name,
                                "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                                "fileId": record.file_id, "mgrsGrids": record.mgrs_grids,
                                "associationTag": record.associationTag,
                                "batchJobId": record.batch_job_id,
                                "batchJobTime": record.batch_job_time.isoformat() if record.batch_job_time else None,
                                "pkId": record.pk_id, "dataQualityResult": record.data_quality_result,
                                "dataQualityGfxjcResult": record.data_quality_gfxjc_result,
                                "dataQualityRangeResult": record.data_quality_range_result,
                                "dataQualityNullResult": record.data_quality_null_result,
                                "dataQualityYzxResult": record.data_quality_yzx_result
                            })
                            items_to_process.append(item)
                        print(items_to_process)
                        satellite_id_val = filter_params.get("satelliteId")  # 对应样本影像ID
                        sensor_id_val = filter_params.get("sensorId")  # 对应审核状态
                        product_name_val = filter_params.get("productName")  # 对应审核人
                        graph_name_val = filter_params.get("graphName")  # 对应伪装情况

                        # 筛选 sampleImageId (处理 int/str 混合类型)
                        if satellite_id_val is not None and satellite_id_val != '':
                            items_to_process = [
                                it for it in items_to_process
                                if it.get("satelliteId") is not None and str(it.get("satelliteId")) == str(
                                    satellite_id_val)
                            ]

                        # 筛选 auditStatus (模糊查询)
                        if sensor_id_val:
                            items_to_process = [
                                it for it in items_to_process
                                if it.get("sensorId") and sensor_id_val in str(it.get("sensorId"))
                            ]

                        # 筛选 auditor (精确匹配)
                        if product_name_val:
                            items_to_process = [
                                it for it in items_to_process
                                if it.get("productName") is not None and str(it.get("productName")) == str(product_name_val)
                            ]

                        # 筛选 coveringSituation (精确匹配)
                        if graph_name_val:
                            items_to_process = [
                                it for it in items_to_process
                                if it.get("graphName") is not None and str(it.get("graphName")) == str(
                                    graph_name_val)
                            ]

                        # 修改时间范围过滤（imageDate_）
                        if isinstance(filter_params.get("imageDate_"), list):
                            try:
                                start_time = datetime.fromisoformat(filter_params["imageDate_"][0])
                                end_time = datetime.fromisoformat(filter_params["imageDate_"][1])
                                items_to_process = [
                                    it for it in items_to_process
                                    if it.get("imageStartDate")
                                       and start_time <= datetime.fromisoformat(it["imageStartDate"]) <= end_time
                                ]
                            except (ValueError, TypeError):
                                pass

                        # 8️⃣ 加入最终返回列表
                        all_items.extend(items_to_process)

        if 2 in data_types and params.get('id'):
            # 1️⃣ 任务关联验证
            rels = DWD_Task_Rel.query.filter_by(
                data_id=params['id'],
                data_type=params.get('currentDataType')
            ).all()
            print(rels)
            if rels:
                # print(22222222)
                # print("taskid_set")
                taskid_set = {rel.task_id for rel in rels if rel.task_id is not None}
                if taskid_set:
                    # print(taskid_set)
                    # 2️⃣ 查询 taskId + dataType = 2 的所有 DataID
                    rel_records = DWD_Task_Rel.query.filter(
                        DWD_Task_Rel.task_id.in_(taskid_set),
                        DWD_Task_Rel.data_type == 2
                    )

                    # ✅ 新增：基于 DataDate 进行第一层过滤
                    if params.get('start') and params.get('end'):
                        rel_records = rel_records.filter(
                            DWD_Task_Rel.data_date.between(params['start'], params['end'])
                        )

                    rel_records = rel_records.all()
                    print(rel_records)
                    dataid_set = {rel.data_id for rel in rel_records if rel.data_id is not None}

                    if dataid_set:
                        sub_results = ODS_MSG_CF.query.filter(ODS_MSG_CF.orderId.in_(dataid_set)).all()
                        items_to_process = []

                        for record in sub_results:
                            item = {
                                "id": record.id, "dataId": record.orderId,
                                "messageId": record.message_id, "messageType": record.message_type,
                                "originator": record.originator,
                                "recipient": record.recipient, "messageCreateTime": record.message_create_time,
                                "orderId": record.orderId,
                                "orderName": record.orderName, "operatorName": record.operatorName,
                                "userName": record.userName,
                                "satelliteId": record.satelliteId, "cameraId": record.cameraId,
                                "orderLevel": record.orderLevel,
                                "orderPriority": record.orderPriority, "acquisitionType": record.acquisitionType,
                                "imageMode": record.imageMode,
                                "observationNo": record.observationNo, "gatherStartTime": record.gatherStartTime,
                                "gatherEndTime": record.gatherEndTime,
                                "maxAverageCloud": record.maxAverageCloud, "satPassType": record.satPassType,
                                "isQuickProcess": record.isQuickProcess,
                                "allowMerge": record.allowMerge, "targetCount": record.targetCount,
                                "maxRollAngle": float(record.maxRollAngle) if record.maxRollAngle is not None else None,
                                "maxPitchAngle": float(
                                    record.maxPitchAngle) if record.maxPitchAngle is not None else None,
                                "combineAngle": float(record.combineAngle) if record.combineAngle is not None else None,
                                "overlapRate": record.overlapRate, "targetId": record.targetId,
                                "targetName": record.targetName,
                                "areaLeftUpLon": record.areaLeftUpLon, "areaLeftUpLat": record.areaLeftUpLat,
                                "areaRightDownLon": record.areaRightDownLon,
                                "areaRightDownLat": record.areaRightDownLat,
                                "centerLon": record.centerLon, "centerLat": record.centerLat, "length": record.length,
                                "forwardPitchAngle": record.forwardPitchAngle,
                                "centerPitchAngle": record.centerPitchAngle,
                                "backPitchAngle": record.backPitchAngle, "alongTrackLength": record.alongTrackLength,
                                "centerModeArea": record.centerModeArea, "arrayAlgorithm": record.arrayAlgorithm,
                                "framePerSecond": record.framePerSecond, "arrayExpoTime": record.arrayExpoTime,
                                "azSidelobeSup": record.azSidelobeSup, "ambguitySup": record.ambguitySup,
                                "multiLook": record.multiLook,
                                "speckleSup": record.speckleSup,
                                "videoProductResolution": record.videoProductResolution,
                                "productLevel": record.productLevel, "earthModel": record.earthModel,
                                "mapProjection": record.mapProjection,
                                "resampleTechnique": record.resampleTechnique, "productType": record.productType,
                                "sceneCount": record.sceneCount,
                                "pgProductFormat": record.pgProductFormat, "taskType": record.taskType,
                                "isAuto": record.isAuto,
                                "productName": record.productName, "sectorName": record.sectorName,
                                "cloudCoverage": record.cloudCoverage,
                                "overlapDegree": record.overlapDegree, "overlapGProductAm": record.overlapGProductAm,
                                "status": record.status,
                                "reason": record.reason, "dataQualityResult": record.data_quality_result,
                                "insertTime": record.insertTime.isoformat() if record.insertTime else None,
                                "mgrsGrids": record.mgrsGrids, "associationTag": record.associationTag,
                                "dqmUpdateTask": record.dqm_update_task,
                                "dataQualityRangeResult": record.data_quality_range_result
                            }
                            items_to_process.append(item)

                        # ---------- 二次过滤 ----------
                        # imageDate_ 过滤（如有时间字段，假设 publishDate）
                        image_date_filter = filter_params.get("Date_")
                        if isinstance(image_date_filter, list) and len(image_date_filter) == 2:
                            try:
                                start_filter = datetime.fromisoformat(image_date_filter[0])
                                end_filter = datetime.fromisoformat(image_date_filter[1])
                                items_to_process = [
                                    x for x in items_to_process
                                    if x.get("gatherStartTime") and start_filter <= datetime.fromisoformat(
                                        x["gatherStartTime"]) <= end_filter
                                ]
                            except (ValueError, TypeError):
                                pass  # 格式不对则不过滤
                        all_items.extend(items_to_process)

        if 3 in data_types and params.get('id'):
            print("****************** dataType 3 *****************")
            # 1️⃣ 查询任务关联表，检查 id + currentDataType 是否存在
            rels = DWD_Task_Rel.query.filter_by(
                data_id=params['id'],
                data_type=params.get('currentDataType')
            ).all()

            if rels:
                print("+++++++++++++++++++++++++++ dataType 3 +++++++++++++++++++++++++++")
                # 2️⃣ 获取 TaskID 集合
                taskid_set = {rel.task_id for rel in rels if rel.task_id is not None}
                if taskid_set:
                    # 3️⃣ 查询关联任务表获取所有符合条件的 DataID
                    rel_records = DWD_Task_Rel.query.filter(
                        DWD_Task_Rel.task_id.in_(taskid_set),
                        DWD_Task_Rel.data_type == 3
                    ).all()
                    print(232323)
                    # print(rel_records)
                    # 可选：打印去重后的 data_id 集合（和后续 dataid_set 一致）
                    # print("rel_records 详细信息（索引: dataId）：")
                    # for idx, rel in enumerate(rel_records):
                    #     data_id = rel.data_id if rel.data_id is not None else "无"
                    #     print(f"  第{idx + 1}条: {data_id}")
                    # # 同时保留原始对象数量的打印（可选）
                    # print(f"rel_records 总条数：{len(rel_records)}")


                    print(taskid_set)
                    dataid_set = {rel.data_id for rel in rel_records if rel.data_id is not None}
                    print(111111)
                    print(dataid_set)
                    if dataid_set:
                        # 4️⃣ 查询ODS_MSG_ST_PLAN子表
                        sub_results = ODS_MSG_ST_PLAN.query.filter(
                            ODS_MSG_ST_PLAN.taskId.in_(dataid_set)
                        )
                        # ✅ 新增：基于 DataDate 进行第一层过滤
                        if params.get('start') and params.get('end'):
                            sub_results = sub_results.filter(
                                DWD_Task_Rel.data_date.between(params['start'], params['end'])
                            )
                        sub_results = sub_results.all()
                        items_to_process = []
                        # 5️⃣ 组装返回字段
                        for record in sub_results:
                            item = {
                                "id": record.id, "dataId": record.taskId,
                                "taskId": record.taskId, "messageId": record.messageId,
                                "messageType": record.messageType,
                                "originator": record.originator, "recipient": record.recipient,
                                "messageCreateTime": record.messageCreateTime,
                                "orderId": record.orderId, "stationStatus": record.stationStatus,
                                "operatorName": record.operatorName,
                                "isRanging": record.isRanging, "rangingStartTime": record.rangingStartTime,
                                "rangingEndTime": record.rangingEndTime,
                                "captureStartTime": record.captureStartTime, "captureEndTime": record.captureEndTime,
                                "startReceiveTime": record.startReceiveTime, "endReceiveTime": record.endReceiveTime,
                                "tmStartReceiveTime": record.tmStartReceiveTime,
                                "tmEndReceiveTime": record.tmEndReceiveTime,
                                "tcStartReceiveTime": record.tcStartReceiveTime,
                                "tcEndReceiveTime": record.tcEndReceiveTime,
                                "satelliteId": record.satelliteId, "stationId": record.stationId,
                                "channelNum": record.channelNum,
                                "orbitId": record.orbitId, "translateMode": record.translateMode,
                                "reason": record.reason,
                                "cancel": record.cancel,
                                "insertTime": record.insertTime.isoformat() if record.insertTime else None,
                                "associationTag": record.associationTag, "dqmUpdateTask": record.dqm_update_task,
                                "dataQualityRangeResult": record.data_quality_range_result,
                                "dataQualityNullResult": record.data_quality_null_result
                            }
                            items_to_process.append(item)


                        # 7️⃣ imageDate_ 时间过滤（示例，如果需要按 CaptureStartTime 过滤）
                        if isinstance(filter_params.get('Date_'), list) and len(filter_params['Date_']) == 2:
                            try:
                                start_filter = datetime.fromisoformat(filter_params['Date_'][0])
                                end_filter = datetime.fromisoformat(filter_params['Date_'][1])
                                filtered_items = []
                                for item in items_to_process:
                                    dt_str = item.get('captureStartTime')
                                    if dt_str:
                                        dt = datetime.fromisoformat(dt_str)
                                        if start_filter <= dt <= end_filter:
                                            filtered_items.append(item)
                                items_to_process = filtered_items
                            except (ValueError, TypeError):
                                pass

                        # 8️⃣ 加入最终返回列表
                        all_items.extend(items_to_process)

        if 4 in data_types and params.get('id'):
            # 1️⃣ 查询任务关联表，检查 id + currentDataType 是否存在
            rels = DWD_Task_Rel.query.filter_by(
                data_id=params['id'],
                data_type=params.get('currentDataType')
            ).all()
            print(rels)
            if rels:
                # 2️⃣ 获取 taskId 集合
                print("here is coding")
                taskid_set = {rel.task_id for rel in rels if rel.task_id is not None}
                if taskid_set:
                    # 3️⃣ 查询 taskId + dataType = 4 的所有 DataID
                    rel_records = DWD_Task_Rel.query.filter(
                        DWD_Task_Rel.task_id.in_(taskid_set),
                        DWD_Task_Rel.data_type == 4
                    )

                    # ✅ 基于 DataDate 第一层过滤
                    if params.get('start') and params.get('end'):
                        rel_records = rel_records.filter(
                            DWD_Task_Rel.data_date.between(params['start'], params['end'])
                        )

                    rel_records = rel_records.all()
                    print(rel_records)
                    dataid_set = {rel.data_id for rel in rel_records if rel.data_id is not None}
                    print(1111)
                    print(dataid_set)
                    if dataid_set:
                        # 4️⃣ 查询 ODS_MSG_SL_PLAN 子表
                        sub_results = ODS_MSG_SL_PLAN.query.filter(
                            ODS_MSG_SL_PLAN.plan_id.in_(dataid_set)
                        ).all()

                        items_to_process = []

                        for record in sub_results:
                            item = {
                                "id": record.id,
                                "planId": record.plan_id,
                                "messageId": record.message_id,
                                "messageType": record.message_type,
                                "originator": record.originator,
                                "recipient": record.recipient,
                                "messageCreateTime": record.message_create_time,
                                "taskId": record.task_id,
                                "satelliteId": record.satellite_id,
                                "cameraId": record.camera_id,
                                "planStartTime": record.plan_start_time,
                                "planEndTime": record.plan_end_time,
                                "earliestSatTaskUpdateTime": record.earliest_sat_task_update_time,
                                "latestSatTaskUpdateTime": record.latest_sat_task_update_time,
                                "isUrgentTask": record.is_urgent_task,
                                "urgentTaskDeleteStartTime": record.urgent_task_delete_start_time,
                                "urgentTaskDeleteEndTime": record.urgent_task_delete_end_time,
                                "planningMode": record.planning_mode,
                                "planCount": record.plan_count,
                                "tmtcStationId": record.tmtc_station_id,
                                "dataTransStationId": record.data_trans_station_id,
                                "taskDataBlock": record.task_data_block,
                                "workMode": record.work_mode,
                                "targetType": record.target_type,
                                "acquisitionProperty": record.acquisition_property,
                                "dataTransProperty": record.data_trans_property,
                                "orbitId": record.orbit_id,
                                "metaTaskId": record.meta_task_id,
                                "orderId": record.order_id,
                                "targetId": record.target_id,
                                "targetName": record.target_name,
                                "surfaceReflectance": record.surface_reflectance,
                                "imageStartTime": record.image_start_time,
                                "imageEndTime": record.image_end_time,
                                "imageMiddleTime": record.image_middle_time,
                                "storageFileId": record.storage_file_id,
                                "storageDeleteId": record.storage_delete_id,
                                "parameterId": record.parameter_id,
                                "storageReplayFileId": record.storage_replay_file_id,
                                "transmissionAntennaId": record.transmission_antenna_id,
                                "stationId": record.station_id,
                                "stationCoord": record.station_coord,
                                "dataTransType": record.data_trans_type,
                                "transStartTime": record.trans_start_time,
                                "transEndTime": record.trans_end_time,
                                "frameRate": record.frame_rate,
                                "arrayExpoTime": record.array_expo_time,
                                "isAutoSet": record.is_auto_set,
                                "algorithmSwitch": record.algorithm_switch,
                                "filterLevel": record.filter_level,
                                "gainP": record.gain_p,
                                "gainB1": record.gain_b1,
                                "gainB2": record.gain_b2,
                                "gainB3": record.gain_b3,
                                "gainB4": record.gain_b4,
                                "tdiP": record.tdi_p,
                                "tdiB1": record.tdi_b1,
                                "tdiB2": record.tdi_b2,
                                "tdiB3": record.tdi_b3,
                                "tdiB4": record.tdi_b4,
                                "ck11P": record.ck11_p,
                                "cb11P": record.cb11_p,
                                "ck11B1": record.ck11_b1,
                                "cb11B1": record.cb11_b1,
                                "ck11B2": record.ck11_b2,
                                "cb11B2": record.cb11_b2,
                                "ck11B3": record.ck11_b3,
                                "cb11B3": record.cb11_b3,
                                "ck11B4": record.ck11_b4,
                                "cb11B4": record.cb11_b4,
                                "integrationTime": record.integration_time,
                                "stripNum": record.strip_num,
                                "reason": record.reason,
                                "cancel": record.cancel,
                                # --- Corrected and Added Fields ---
                                "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                                "mgrsGrids": record.mgrs_grids,
                                "associationTag": record.associationTag,
                                "dqmUpdateTask": record.dqm_update_task,
                                "dataQualityNullResult": record.data_quality_null_result
                            }
                            items_to_process.append(item)

                        # ---------- 二次时间过滤 ----------
                        image_date_filter = filter_params.get("Date_")
                        if isinstance(image_date_filter, list) and len(image_date_filter) == 2:
                            try:
                                start_filter = datetime.fromisoformat(image_date_filter[0])
                                end_filter = datetime.fromisoformat(image_date_filter[1])
                                items_to_process = [
                                    x for x in items_to_process
                                    if x.get("imageStartTime") and start_filter <= datetime.fromisoformat(
                                        x["imageStartTime"]) <= end_filter
                                ]
                            except (ValueError, TypeError):
                                pass

                        # 5️⃣ 加入最终返回
                        all_items.extend(items_to_process)

        if 12 in data_types and params.get('id'):
            print("test")
            # 1️⃣ 查询任务关联表，检查 id + currentDataType 是否存在
            rels = DWD_Task_Rel.query.filter_by(
                data_id=params['id'],
                data_type=params.get('currentDataType')
            ).all()

            if rels:
                # 2️⃣ 获取 TaskID 集合
                taskid_set = {rel.task_id for rel in rels if rel.task_id is not None}
                if taskid_set:
                    # 3️⃣ 查询关联任务表获取所有符合条件的 DataID
                    rel_records = DWD_Task_Rel.query.filter(
                        DWD_Task_Rel.task_id.in_(taskid_set),
                        DWD_Task_Rel.data_type == 12
                    ).all()
                    print("taskid")
                    print(taskid_set)
                    dataid_set = {rel.data_id for rel in rel_records if rel.data_id is not None}
                    print("dataid")
                    print(dataid_set)
                    if dataid_set:
                        # 4️⃣ ods_rs_target_sample_image
                        sub_results = ods_rs_target_sample_image.query.filter(
                            ods_rs_target_sample_image.sample_image_id.in_(dataid_set)
                        )
                        # ✅ 新增：基于 DataDate 进行第一层过滤
                        if params.get('start') and params.get('end'):
                            sub_results = sub_results.filter(
                                DWD_Task_Rel.data_date.between(params['start'], params['end'])
                            )

                        sub_results = sub_results.all()
                        items_to_process = []
                        # 5️⃣ 组装返回字段
                        for record in sub_results:
                            item = {
                                # ===== 基本标识 =====
                                "id": record.id,
                                "sampleImageId": record.sample_image_id,
                                "srcImageId": record.src_image_id,
                                "sampleImageRelativeLocation": record.sample_image_relative_location,

                                # ===== 图像基础信息 =====
                                "imageChannel": record.image_channel,
                                "imageWidth": record.image_width,
                                "imageHeight": record.image_height,
                                "centerX": record.center_x,
                                "centerY": record.center_y,
                                "imageAngle": record.image_angle,
                                "imageGeoWkt": record.image_geo_wkt,

                                # ===== 几何 / 切片 =====
                                "points": record.points,
                                "slicePoints": record.slice_points,

                                # ===== 等级与属性 =====
                                "level": record.level,
                                "levelFirst": record.level_first,
                                "levelSecond": record.level_second,
                                "levelThird": record.level_third,
                                "levelFourth": record.level_fourth,
                                "levelFifth": record.level_fifth,
                                "levelAll": record.level_all,
                                "targetLevelId": record.target_level_id,

                                "suitableDirection": record.suitable_direction,
                                "typical": record.typical,
                                "state": record.state,
                                "background": record.background,

                                # ===== JSON 扩展 =====
                                "tiffSliceDirMap": record.tiff_slice_dir_map,
                                "sampleJson": record.sample_json,
                                "jsonReserved": record.json_reserved,

                                # ===== 预留字段 =====
                                "intReserved": record.int_reserved,
                                "charReserved": record.char_reserved,

                                # ===== 审核信息 =====
                                "auditStatus": record.audit_status,
                                "auditor": record.auditor,
                                "auditTime": record.audit_time.isoformat() if record.audit_time else None,
                                "auditFailReason": record.audit_fail_reason,

                                # ===== 创建 / 修改 =====
                                "createTime": record.create_time.isoformat() if record.create_time else None,
                                "createUserId": record.create_user_id,
                                "lastModifyTime": record.last_modifytime.isoformat() if record.last_modifytime else None,
                                "lastModifyUserId": record.last_modify_user_id,

                                # ===== 任务 / 状态 =====
                                "taskId": record.task_id,
                                "isDelete": record.is_delete,

                                # ===== 标签 =====
                                "imageLabel": record.image_label,
                                "factorLabel": record.factor_label,
                                "historicalSamples": record.historical_samples,

                                # ===== 角度信息 =====
                                "azimuthAngle": record.azimuth_angle,
                                "incidentAngle": record.incident_angle,

                                # ===== 物理尺寸 =====
                                "imagePhysicalHeight": record.image_physical_height,
                                "imagePhysicalWidth": record.image_physical_width,

                                # ===== 运动信息 =====
                                "movementSpeed": record.movement_speed,
                                "movementDirection": record.movement_direction,

                                # ===== 状态与环境 =====
                                "workingCondition": record.working_condition,
                                "imageState": record.image_state,
                                "opticalCamouflage": record.optical_camouflage,
                                "coveringSituation": record.covering_situation,
                                "infraredCamouflage": record.infrared_camouflage,
                                "sarCamouflage": record.sar_camouflage,
                                "hyperSpectralCamouflage": record.hyper_spectral_camouflage,
                                "atmosphericAttenuation": record.atmospheric_attenuation,
                                "smokeType": record.smoke_type,
                                "terrestrialEnvironment": record.terrestrial_environment,

                                # ===== 其他 =====
                                "objectName": record.object_name,
                                "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                                "mgrsGrids": record.mgrs_grids,
                                "associationTag": record.associationTag,

                                # ===== 批处理 =====
                                "batchJobId": record.batch_job_id,
                                "batchJobTime": record.batch_job_time.isoformat() if record.batch_job_time else None,
                                "pkId": record.pk_id,
                            }
                            items_to_process.append(item)


                        sample_id_val = filter_params.get("sampleImageId")
                        audit_status_val = filter_params.get("auditStatus")
                        auditor_val = filter_params.get("auditor")
                        covering_situation_val = filter_params.get("coveringSituation")
                        audit_date_filter = filter_params.get("auditDate_")
                        # 筛选 sampleImageId (处理 int/str 混合类型)
                        # `if sample_id_val:` 会将 0 视为 False，所以使用更精确的判断
                        if sample_id_val is not None and sample_id_val != '':
                            items_to_process = [
                                it for it in items_to_process
                                # 只有在 item 中有值时才比较，并统一转为字符串
                                if it.get("sampleImageId") is not None and str(it.get("sampleImageId")) == str(
                                    sample_id_val)
                            ]

                        # 筛选 auditStatus (模糊查询)
                        if audit_status_val:  # 空字符串 "" 会被视为 False，自动跳过
                            items_to_process = [
                                it for it in items_to_process
                                # 将 item 中的值也转为字符串，防止 .get() 返回非字符串类型
                                if it.get("auditStatus") and audit_status_val in str(it.get("auditStatus"))
                            ]

                        # 筛选 auditor (处理 int/str 混合类型)
                        if auditor_val:
                            items_to_process = [
                                it for it in items_to_process
                                if it.get("auditor") is not None and str(it.get("auditor")) == str(auditor_val)
                            ]

                        # 筛选 coveringSituation (处理 int/str 混合类型)
                        if covering_situation_val:
                            items_to_process = [
                                it for it in items_to_process
                                if it.get("coveringSituation") is not None and str(it.get("coveringSituation")) == str(
                                    covering_situation_val)
                            ]
                        # 修改时间范围过滤（auditDate）
                        if isinstance(filter_params.get("auditDate_"), list):
                            try:
                                start_time = datetime.fromisoformat(filter_params["auditDate_"][0])
                                end_time = datetime.fromisoformat(filter_params["auditDate_"][1])
                                items_to_process = [
                                    it for it in items_to_process
                                    if it.get("auditTime")
                                       and start_time <= datetime.fromisoformat(it["auditTime"]) <= end_time
                                ]
                            except (ValueError, TypeError):
                                pass

                        # 8️⃣ 加入最终返回列表
                        all_items.extend(items_to_process)

        if 10 in data_types and params.get('id'):
            # 1️⃣ 查询 DWD_Fixed_Target_Rel 表获取 TargetID_set
            rels = DWD_Fixed_Target_Rel.query.filter_by(
                DataID=params['id'],
                DataType=params.get('currentDataType')
            ).all()
            print(rels)
            print(123)
            if rels:
                TargetId_set = {rel.TargetID for rel in rels if rel.TargetID is not None}

                # 2️⃣ 查询子表 FDL_Fixed_Target，仅用 TargetID_set 过滤
                sub_results = fdl_fixed_target.query.filter(
                    fdl_fixed_target.id.in_(TargetId_set)
                )

                # ✅ 新增：基于 DataDate 进行第一层过滤
                if params.get('start') and params.get('end'):
                    sub_results = sub_results.filter(
                        DWD_Task_Rel.data_date.between(params['start'], params['end'])
                    )

                sub_results = sub_results.all()

                items_to_process = []

                # 3️⃣ 组装返回项（改为驼峰字段）
                for record in sub_results:
                    item = {
                        # ===== 基础标识 =====
                        "id": record.id,

                        # ===== 固定目标基础信息 =====
                        "fixedTargetCode": record.fixed_target_code,
                        "fixedTargetName": record.fixed_target_name,
                        "fixedTargetNameAr": record.fixed_target_name_ar,
                        "aliasNameList": record.alias_name_list,

                        "fixedTargetArea": record.fixed_target_area,
                        "fixedVersionId": record.fixed_version_id,
                        "fixedType": record.fixed_type,
                        "fixedFunction": record.fixed_function,
                        "fixedProperty": record.fixed_property,

                        # ===== 时间与状态 =====
                        "editDate": record.edit_date.isoformat() if record.edit_date else None,
                        "createTime": record.create_time.isoformat() if record.create_time else None,
                        "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                        "isAvailable": record.is_available,
                        "attention": record.attention,
                        "alertNum": record.alert_num,

                        # ===== 视觉 / 展示 =====
                        "color": record.color,
                        "thumbPath": record.thumb_path,

                        # ===== 备注与来源 =====
                        "remark": record.remark,
                        "source": record.source,

                        # ===== 地理与空间信息 =====
                        "targetAlt": record.target_alt,
                        "targetType": record.target_type,
                        "targetCountry": record.target_country,
                        "targetTopography": record.target_topography,
                        "geom": parse_geometry_field(record.geom),
                        "mgrsGrids": record.mgrs_grids,
                        "mgrsCoordinate": record.mgrs_coordinate,

                        # ===== 目标配置与等级 =====
                        "targetConfigId": record.target_config_id,
                        "targetLevel": record.target_level,
                        "targetKnowledge": record.target_knowledge,

                        # ===== 关联资源 =====
                        "imageId": record.image_id,
                        "fileId": record.file_id,

                        # ===== 关联 / 批次 =====
                        "associationTag": record.associationTag,
                    }
                    items_to_process.append(item)

                # ----------------------------
                # 第二层过滤（使用驼峰字段名）
                # ----------------------------
                if filter_params.get("fixedTargetCode"):
                    items_to_process = [
                        it for it in items_to_process
                        if it.get("fixedTargetCode") == filter_params["fixedTargetCode"]
                    ]

                if filter_params.get("fixedTargetName"):
                    name_kw = filter_params["fixedTargetName"]
                    items_to_process = [
                        it for it in items_to_process
                        if it.get("fixedTargetName") and name_kw in it["fixedTargetName"]
                    ]

                if filter_params.get("source"):
                    items_to_process = [
                        it for it in items_to_process
                        if it.get("source") == filter_params["source"]
                    ]

                if filter_params.get("fixedType"):
                    items_to_process = [
                        it for it in items_to_process
                        if it.get("targetType") == filter_params["fixedType"]
                    ]

                # 修改时间范围过滤（editDate）
                if isinstance(filter_params.get("editDate_"), list):
                    try:
                        start_time = datetime.fromisoformat(filter_params["editDate_"][0])
                        end_time = datetime.fromisoformat(filter_params["editDate_"][1])
                        items_to_process = [
                            it for it in items_to_process
                            if it.get("editDate")
                            and start_time <= datetime.fromisoformat(it["editDate"]) <= end_time
                        ]
                    except (ValueError, TypeError):
                        pass

                # 添加到最终返回列表
                all_items.extend(items_to_process)

        if 16 in data_types and params.get('id'):
            # 1️⃣ 查询 DWD_Fixed_Target_Rel 表获取 TargetID_set
            print(234)
            rels = DWD_Area_Target_Rel.query.filter_by(
                DataID=params['id'],
                DataType=params.get('currentDataType')
            ).all()
            print(rels)
            print(456)
            if rels:
                print(789)
                TargetId_set = {rel.TargetID for rel in rels if rel.TargetID is not None}

                # 2️⃣ 查询子表 FDL_Fixed_Target，仅用 TargetID_set 过滤
                sub_results = FDL_AREA_TARGET.query.filter(
                    FDL_AREA_TARGET.id.in_(TargetId_set)
                )

                # ✅ 新增：基于 DataDate 进行第一层过滤
                if params.get('start') and params.get('end'):
                    sub_results = sub_results.filter(
                        DWD_Task_Rel.data_date.between(params['start'], params['end'])
                    )

                sub_results = sub_results.all()

                items_to_process = []

                # 3️⃣ 组装返回项（改为驼峰字段）
                for record in sub_results:
                    item = {
                        # ===== 基础标识 =====
                        "id": record.id,

                        # ===== 区域基础信息 =====
                        "areaCode": record.area_code,
                        "areaName": record.area_name,
                        "areaType": record.area_type,
                        "areaVersionId": record.area_version_id,

                        # ===== 状态与等级 =====
                        "isAvailable": record.is_available,
                        "attention": record.attention,
                        "alertNum": record.alert_num,

                        # ===== 面积与属性 =====
                        "sectorArea": float(record.sector_area) if record.sector_area is not None else None,
                        "color": record.color,
                        "region": record.region,
                        "source": record.source,

                        # ===== 别名 =====
                        "areaAlias": record.area_alias,
                        "areaAliasList": record.area_alias_list,

                        # ===== 备注 =====
                        "remark": record.remark,

                        # ===== 时间 =====
                        "editDate": record.edit_date.isoformat() if record.edit_date else None,
                        "createTime": record.create_time.isoformat() if record.create_time else None,
                        "insertTime": record.insert_time.isoformat() if record.insert_time else None,

                        # ===== 空间信息 =====
                        "geom": parse_geometry_field(record.geom),
                        "mgrsGrids": record.mgrs_grids,

                        # ===== 关联资源 =====
                        "fileId": record.file_id,

                        # ===== 质量 / 关联 =====
                        "associationTag": record.associationTag,
                        "dqmUpdateTask": record.dqm_update_task,
                    }
                    items_to_process.append(item)

                # ----------------------------
                # 第二层过滤（使用驼峰字段名）
                # ----------------------------
                if filter_params.get("areaCode"):
                    items_to_process = [
                        it for it in items_to_process
                        if it.get("areaCode") == filter_params["areaCode"]
                    ]

                if filter_params.get("areaName"):
                    items_to_process = [
                        it for it in items_to_process
                        if it.get("areaName") == filter_params["areaName"]
                    ]

                if filter_params.get("areaType"):
                    name_kw = filter_params["areaType"]
                    items_to_process = [
                        it for it in items_to_process
                        if it.get("areaType") and name_kw in it["areaType"]
                    ]

                if filter_params.get("region"):
                    items_to_process = [
                        it for it in items_to_process
                        if it.get("region") == filter_params["region"]
                    ]

                # 修改时间范围过滤（editDate）
                if isinstance(filter_params.get("editDate_"), list):
                    try:
                        start_time = datetime.fromisoformat(filter_params["editDate_"][0])
                        end_time = datetime.fromisoformat(filter_params["editDate_"][1])
                        items_to_process = [
                            it for it in items_to_process
                            if it.get("editDate")
                            and start_time <= datetime.fromisoformat(it["editDate"]) <= end_time
                        ]
                    except (ValueError, TypeError):
                        pass

                # 添加到最终返回列表
                all_items.extend(items_to_process)


        # ---------------------------------------
        # 最终分页（无论是否匹配到，都正常返回）
        # ---------------------------------------
        control_params = params.get('control', {})
        page = control_params.get('pageNo', control_params.get('page', 1))
        page_size = control_params.get('pageSize', 5)

        total_count = len(all_items)
        start_index = (page - 1) * page_size
        paginated_items = all_items[start_index: start_index + page_size]

        return jsonify({
            "data": {
                "items": paginated_items,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        })

    except Exception as e:
        print(f"任务关联查询内部错误: {e}")
        print(traceback.format_exc())
        return jsonify({"code": 500, "message": "Internal Server Error"}), 500

@ar_bp.route('/multi-fixed-id-association', methods=['POST'])
def query_multi_fixed_id_association():
    """
    多任务ID关联查询（固定目标）：
    1. 判断目标ID是否在 DWD_Fixed_Target_Rel 表中存在；
    2. 若存在，获取对应 TargetID 集合；
    3. 到 FDL_Fixed_Target 子表中查出详细数据，仅用 TargetID_set 过滤；
    4. 二次过滤（日期、产品等级、卫星、传感器等）；
    5. 返回分页结果。
    """
    import traceback
    from datetime import datetime

    # ----------------------------
    # 参数校验
    # ----------------------------
    request_schema = TargetAssociationRequestSchema()
    try:
        params = request_schema.load(request.get_json())
    except ValidationError as err:
        return jsonify({"code": 400, "message": "参数校验失败", "errors": err.messages}), 400
    except Exception:
        return jsonify({"code": 400, "message": "请求体必须是JSON格式"}), 400

    try:
        if 'id' in params and params['id'] is not None:
            params['id'] = str(params['id'])

        data_types = params.get('dataType', [])
        filter_params = params.get('filter', {})
        all_items = []

        # ----------------------------
        # 仅当 dataType 中包含 10 且有 id 时执行逻辑
        # ----------------------------
        if 10 in data_types and params.get('id'):
            # 1. Query the relation table to get the set of target IDs
            rels = DWD_Fixed_Target_Rel.query.filter_by(
                DataID=params['id'],
                DataType=params.get('currentDataType')
            ).all()

            if rels:
                target_id_set = {rel.TargetID for rel in rels if rel.TargetID}

                if not target_id_set:
                    pass  # Skip if no target IDs are found
                else:
                    # 2. Query the fdl_fixed_target table using the set of IDs
                    sub_query = fdl_fixed_target.query.filter(
                        fdl_fixed_target.id.in_(target_id_set)
                    )

                    # ✅ Corrected primary time filter to use a valid field
                    if params.get('start') and params.get('end'):
                        sub_query = sub_query.filter(
                            fdl_fixed_target.create_time.between(params['start'], params['end'])
                        )

                    sub_results = sub_query.all()
                    items_to_process = []

                    # 3. Assemble the response items with ALL fields
                    for record in sub_results:
                        item = {
                            "id": record.id,
                            "fixedTargetCode": record.fixed_target_code,
                            "fixedTargetName": record.fixed_target_name,
                            "fixedTargetArea": record.fixed_target_area,
                            "fixedVersionId": record.fixed_version_id,
                            "editDate": record.edit_date.isoformat() if record.edit_date else None,
                            "isAvailable": record.is_available,
                            "color": record.color,
                            "remark": record.remark,
                            "attention": record.attention,
                            "source": record.source,
                            "targetAlt": record.target_alt,
                            "targetType": record.target_type,
                            "targetCountry": record.target_country,
                            "targetTopography": record.target_topography,
                            "geom": parse_geometry_field(record.geom),
                            "targetConfigId": record.target_config_id,
                            "createTime": record.create_time.isoformat() if record.create_time else None,
                            "alertNum": record.alert_num,
                            "fixedFunction": record.fixed_function,
                            "fixedProperty": record.fixed_property,
                            "fixedTargetNameAr": record.fixed_target_name_ar,
                            "targetLevel": record.target_level,
                            "targetKnowledge": record.target_knowledge,
                            "imageId": record.image_id,
                            "aliasNameList": record.alias_name_list,
                            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                            "fileId": record.file_id,
                            "mgrsGrids": record.mgrs_grids,
                            "associationTag": record.associationTag,
                            # --- Added missing fields ---
                            "fixedType": record.fixed_type,
                            "mgrsCoordinate": record.mgrs_coordinate,
                            "thumbPath": record.thumb_path
                        }
                        items_to_process.append(item)

                    # 4. Secondary filtering
                    if filter_params.get("fixedTargetCode"):
                        kw = filter_params["fixedTargetCode"].strip().lower()
                        items_to_process = [it for it in items_to_process if
                                            it.get("fixedTargetCode") and kw in it["fixedTargetCode"].lower()]

                    if filter_params.get("fixedTargetName"):
                        kw = filter_params["fixedTargetName"].strip().lower()
                        items_to_process = [it for it in items_to_process if
                                            it.get("fixedTargetName") and kw in it["fixedTargetName"].lower()]

                    if filter_params.get("source"):
                        kw = filter_params["source"].strip().lower()
                        items_to_process = [it for it in items_to_process if
                                            it.get("source") and kw in it["source"].lower()]

                    if filter_params.get("fixedType"):
                        kw = filter_params["fixedType"].strip().lower()
                        items_to_process = [it for it in items_to_process if
                                            it.get("targetType") and kw in it["targetType"].lower()]

                    if isinstance(filter_params.get("editDate_"), list) and len(filter_params["editDate_"]) == 2:
                        try:
                            start_time = datetime.fromisoformat(filter_params["editDate_"][0])
                            end_time = datetime.fromisoformat(filter_params["editDate_"][1])
                            items_to_process = [
                                it for it in items_to_process
                                if
                                it.get("editDate") and start_time <= datetime.fromisoformat(it["editDate"]) <= end_time
                            ]
                        except (ValueError, TypeError):
                            pass

                    all_items.extend(items_to_process)        # ----------------------------
        # 最终分页
        # ----------------------------
        control_params = params.get('control', {})
        page = control_params.get('pageNo', control_params.get('page', 1))
        page_size = control_params.get('pageSize', 5)

        total_count = len(all_items)
        start_index = (page - 1) * page_size
        paginated_items = all_items[start_index: start_index + page_size]

        return jsonify({
            "data": {
                "items": paginated_items,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        })

    except Exception as e:
        print(f"任务关联查询内部错误: {e}")
        print(traceback.format_exc())
        return jsonify({"code": 500, "message": "Internal Server Error"}), 500

@ar_bp.route('/multi-target-mobile-id-association', methods=['POST'])
def query_multi_target_mobile_id_association():
    """
    多任务ID关联查询（移动）：
    1. 判断目标ID是否在 DWD_Mobile_Target_Rel 表中存在；
    2. 若存在，获取对应 TargetID 集合；
    3. 到 fdl_target_knowledge 子表中查出详细数据，仅用 TargetID_set 过滤；
    4. 二次过滤（日期、产品等级、卫星、传感器等）；
    5. 返回分页结果。
    """
    import traceback
    from datetime import datetime

    # ----------------------------
    # 参数校验
    # ----------------------------
    request_schema = TargetAssociationRequestSchema()
    try:
        params = request_schema.load(request.get_json())
    except ValidationError as err:
        return jsonify({"code": 400, "message": "参数校验失败", "errors": err.messages}), 400
    except Exception:
        return jsonify({"code": 400, "message": "请求体必须是JSON格式"}), 400

    try:
        if 'id' in params and params['id'] is not None:
            params['id'] = str(params['id'])

        data_types = params.get('dataType', [])
        filter_params = params.get('filter', {})
        all_items = []

        # ----------------------------
        # 仅当 dataType 中包含 10 且有 id 时执行逻辑
        # ----------------------------
        if 11 in data_types and params.get('id'):
            # 1. Query the CORRECT relation table for fixed targets
            rels = DWD_Mobile_Target_Rel.query.filter_by(
                DataID=params['id'],
                DataType=params.get('currentDataType')
            ).all()

            if rels:
                target_id_set = {rel.TargetID for rel in rels if rel.TargetID}
                if not target_id_set:
                    pass
                else:
                    # 2. Query the CORRECT data table: fdl_target_knowledge
                    sub_query = fdl_target_knowledge.query.filter(
                        fdl_target_knowledge.id.in_(target_id_set)
                    )

                    # 3. Apply primary time filter on the correct field
                    if params.get('start') and params.get('end'):
                        sub_query = sub_query.filter(
                            fdl_target_knowledge.create_time.between(params['start'], params['end'])
                        )

                    sub_results = sub_query.all()
                    items_to_process = []

                    # 4. Assemble item with ALL fields from the model
                    for record in sub_results:
                        item = {
                            "id": record.id,
                            "targetModelName": record.target_model_name,
                            "details": record.details,
                            "imgUrl": record.img_url,
                            "attachmentPath": record.attachment_path,
                            "targetModelType": record.target_model_type,
                            "targetModelRank": record.target_model_rank,
                            "boardNo": record.board_no,
                            "createTime": record.create_time.isoformat() if record.create_time else None,
                            "updateTime": record.update_time.isoformat() if record.update_time else None,
                            "length": record.length,
                            "width": record.width,
                            "height": record.height,
                            "aliasNameList": record.alias_name_list,
                            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                            "rootPid": record.root_pid,
                            "rootEnName": record.root_en_name,
                            "secondLevelId": record.second_level_id,
                            "secondEnName": record.second_en_name,
                            "fileId": record.file_id,
                            "associationTag": record.associationTag,
                            "batchJobId": record.batch_job_id,
                            "pkId": record.pk_id,
                            "briefIntroduction": record.brief_introduction,
                            "batchJobTime": record.batch_job_time.isoformat() if record.batch_job_time else None
                        }
                        items_to_process.append(item)

                    # 5. Secondary filtering
                    if isinstance(filter_params.get("createDate_"), list) and len(filter_params["createDate_"]) == 2:
                        try:
                            start_filter = datetime.fromisoformat(filter_params["createDate_"][0])
                            end_filter = datetime.fromisoformat(filter_params["createDate_"][1])
                            items_to_process = [
                                x for x in items_to_process
                                if x.get("createTime") and start_filter <= datetime.fromisoformat(
                                    x["createTime"]) <= end_filter
                            ]
                        except (ValueError, TypeError):
                            pass

                    all_items.extend(items_to_process)

        # --- dataType 14: AIS船舶 (ODS_AIS_SHIP_INFO) ---
        if 14 in data_types and params.get('id'):
            # 1. Query the mobile target relation table
            rels = DWD_Mobile_Target_Rel.query.filter_by(
                DataID=params['id'],
                DataType=params.get('currentDataType')
            ).all()

            if rels:
                target_id_set = {rel.TargetID for rel in rels if rel.TargetID}
                if not target_id_set:
                    pass
                else:
                    # 2. Query the CORRECT data table: ODS_AIS_SHIP_INFO
                    sub_query = ODS_AIS_SHIP_INFO.query.filter(
                        ODS_AIS_SHIP_INFO.id.in_(target_id_set)
                    )

                    # 3. Apply primary time filter on the correct field
                    if params.get('start') and params.get('end'):
                        sub_query = sub_query.filter(
                            ODS_AIS_SHIP_INFO.insert_time.between(params['start'], params['end'])
                        )

                    sub_results = sub_query.all()
                    items_to_process = []

                    # 4. Assemble item with ALL fields from the model
                    for record in sub_results:
                        item = {
                            "id": record.id,
                            "shipId": record.shipId,
                            "posTime": record.posTime,
                            "lon": float(record.lon) if record.lon is not None else None,
                            "lat": float(record.lat) if record.lat is not None else None,
                            "sog": record.sog,
                            "cog": record.cog,
                            "heading": record.heading,
                            "rot": record.rot,
                            "aisNavStatus": record.aisNavStatus,
                            "mmsi": record.mmsi,
                            "shipnameEn": record.shipnameEn,
                            "imo": record.imo,
                            "callsign": record.callsign,
                            "shiptype": record.shiptype,
                            "length": record.length,
                            "breadth": record.breadth,
                            "eta": record.eta,
                            "destPort": record.destPort,
                            "draught": record.draught,
                            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                            "fileId": record.file_id,
                            "mgrsGrids": record.mgrs_grids,
                            "associationTag": record.associationTag
                        }
                        items_to_process.append(item)

                    # 5. Secondary filtering (example)
                    if isinstance(filter_params.get("insertTime_"), list) and len(filter_params["insertTime_"]) == 2:
                        try:
                            start_filter = datetime.fromisoformat(filter_params["insertTime_"][0])
                            end_filter = datetime.fromisoformat(filter_params["insertTime_"][1])
                            items_to_process = [
                                x for x in items_to_process
                                if x.get("insertTime") and start_filter <= datetime.fromisoformat(
                                    x["insertTime"]) <= end_filter
                            ]
                        except (ValueError, TypeError):
                            pass

                    all_items.extend(items_to_process)

        # --- dataType 17: MTI动目标 (ODS_MTI_INFO) ---
        if 17 in data_types and params.get('id'):
            # 1. Query the mobile target relation table
            rels = DWD_Mobile_Target_Rel.query.filter_by(
                DataID=params['id'],
                DataType=params.get('currentDataType')
            ).all()

            if rels:
                target_id_set = {rel.TargetID for rel in rels if rel.TargetID}
                if not target_id_set:
                    pass
                else:
                    # 2. Query the CORRECT data table: ODS_MTI_INFO
                    sub_query = ODS_MTI_INFO.query.filter(
                        ODS_MTI_INFO.id.in_(target_id_set)
                    )

                    # 3. Apply primary time filter on the correct field
                    if params.get('start') and params.get('end'):
                        sub_query = sub_query.filter(
                            ODS_MTI_INFO.insert_time.between(params['start'], params['end'])
                        )

                    sub_results = sub_query.all()
                    items_to_process = []

                    # 4. Assemble item with ALL fields from the model
                    for record in sub_results:
                        item = {
                            "id": record.id,
                            "targetType": record.targetType,
                            "movingStatus": record.moving_status,
                            "lon": record.lon,
                            "lat": record.lat,
                            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                            "fileId": record.file_id,
                            "associationTag": record.associationTag
                        }
                        items_to_process.append(item)

                    # 5. Secondary filtering (example)
                    if isinstance(filter_params.get("insertTime_"), list) and len(filter_params["insertTime_"]) == 2:
                        try:
                            start_filter = datetime.fromisoformat(filter_params["insertTime_"][0])
                            end_filter = datetime.fromisoformat(filter_params["insertTime_"][1])
                            items_to_process = [
                                x for x in items_to_process
                                if x.get("insertTime") and start_filter <= datetime.fromisoformat(
                                    x["insertTime"]) <= end_filter
                            ]
                        except (ValueError, TypeError):
                            pass

                    all_items.extend(items_to_process)

        # ----------------------------
        # 最终分页
        # ----------------------------
        control_params = params.get('control', {})
        page = control_params.get('pageNo', control_params.get('page', 1))
        page_size = control_params.get('pageSize', 5)

        total_count = len(all_items)
        start_index = (page - 1) * page_size
        paginated_items = all_items[start_index: start_index + page_size]

        return jsonify({
            "data": {
                "items": paginated_items,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        })

    except Exception as e:
        print(f"任务关联查询内部错误: {e}")
        print(traceback.format_exc())
        return jsonify({"code": 500, "message": "Internal Server Error"}), 500

@ar_bp.route('/multi-target-area-id-association', methods=['POST'])
def query_multi_target_area_id_association():
    """
    多任务ID关联查询（重点目标）：
    1. 判断目标ID是否在 dwd_area_target_rel 表中存在；
    2. 若存在，获取对应 TargetID 集合；
    3. 到 fdl_area_target 子表中查出详细数据，仅用 TargetID_set 过滤；
    4. 二次过滤（日期、名称等）；
    5. 返回分页结果。
    """
    request_schema = TargetAssociationRequestSchema()
    try:
        params = request_schema.load(request.get_json())
    except ValidationError as err:
        return jsonify({"code": 400, "message": "参数校验失败", "errors": err.messages}), 400
    except Exception:
        return jsonify({"code": 400, "message": "请求体必须是JSON格式"}), 400

    try:
        if 'id' in params and params['id'] is not None:
            params['id'] = str(params['id'])

        data_types = params.get('dataType', [])
        filter_params = params.get('filter', {})
        all_items = []

        # This function specifically handles dataType 16 (FDL_AREA_TARGET)
        if 16 in data_types and params.get('id'):
            # 1. Query the relation table to get the set of target IDs
            rels = DWD_Area_Target_Rel.query.filter_by(
                DataID=params['id'],
                DataType=params.get('currentDataType')
            ).all()

            if rels:
                target_id_set = {rel.TargetID for rel in rels if rel.TargetID}

                if not target_id_set:
                    pass # Skip if no target IDs are found
                else:
                    # 2. Query the FDL_AREA_TARGET table using the set of IDs
                    sub_query = FDL_AREA_TARGET.query.filter(
                        FDL_AREA_TARGET.id.in_(target_id_set)
                    )

                    # ✅ Corrected primary time filter
                    if params.get('start') and params.get('end'):
                        sub_query = sub_query.filter(
                            FDL_AREA_TARGET.create_time.between(params['start'], params['end'])
                        )

                    sub_results = sub_query.all()
                    items_to_process = []

                    # 3. Assemble the response items with all fields
                    for record in sub_results:
                        item = {
                            "id": record.id,
                            "areaCode": record.area_code,
                            "areaName": record.area_name,
                            "areaType": record.area_type,
                            "areaVersionId": record.area_version_id,
                            "editDate": record.edit_date.isoformat() if record.edit_date else None,
                            "isAvailable": record.is_available,
                            "sectorArea": float(record.sector_area) if record.sector_area is not None else None,
                            "remark": record.remark,
                            "attention": record.attention,
                            "source": record.source,
                            "color": record.color,
                            "region": record.region,
                            "createTime": record.create_time.isoformat() if record.create_time else None,
                            "geom": parse_geometry_field(record.geom),
                            "alertNum": record.alert_num,
                            "areaAlias": record.area_alias,
                            "areaAliasList": record.area_alias_list,
                            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                            # --- Added missing fields ---
                            "fileId": record.file_id,
                            "mgrsGrids": record.mgrs_grids,
                            "associationTag": record.associationTag,
                            "dqmUpdateTask": record.dqm_update_task
                        }
                        items_to_process.append(item)

                    # 4. Secondary filtering
                    if filter_params.get("areaCode"):
                        items_to_process = [it for it in items_to_process if it.get("areaCode") and filter_params["areaCode"].strip().lower() in it["areaCode"].lower()]
                    if filter_params.get("areaName"):
                        items_to_process = [it for it in items_to_process if it.get("areaName") and filter_params["areaName"].strip().lower() in it["areaName"].lower()]
                    if filter_params.get("areaType"):
                        items_to_process = [it for it in items_to_process if it.get("areaType") and filter_params["areaType"].strip().lower() in it["areaType"].lower()]
                    if filter_params.get("region"):
                         items_to_process = [it for it in items_to_process if it.get("region") and filter_params["region"].strip().lower() in it["region"].lower()]

                    if isinstance(filter_params.get("editDate_"), list) and len(filter_params["editDate_"]) == 2:
                        try:
                            start_time = datetime.fromisoformat(filter_params["editDate_"][0])
                            end_time = datetime.fromisoformat(filter_params["editDate_"][1])
                            items_to_process = [
                                it for it in items_to_process
                                if it.get("editDate") and start_time <= datetime.fromisoformat(it["editDate"]) <= end_time
                            ]
                        except (ValueError, TypeError):
                            pass

                    all_items.extend(items_to_process)

        # --- Final Pagination ---
        control_params = params.get('control', {})
        page = control_params.get('pageNo', control_params.get('page', 1))
        page_size = control_params.get('pageSize', 5)

        total_count = len(all_items)
        start_index = (page - 1) * page_size
        paginated_items = all_items[start_index : start_index + page_size]

        return jsonify({
            "data": {
                "items": paginated_items,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        })

    except Exception as e:
        print(f"区域目标关联查询内部错误: {e}")
        print(traceback.format_exc())
        return jsonify({"code": 500, "message": "Internal Server Error"}), 500

@ar_bp.route('/multi-events-id-association', methods=['POST'])
def query_multi_event_id_association():
    """
    多任务ID关联查询（事件目标）：
    1. 判断目标ID是否在 dwd_event_rel 表中存在；
    2. 若存在，获取对应 EventID 集合；
    3. 到 fdl_meta_event 或 FDL_WEB_CRAWLED 子表中查出详细数据；
    4. 进行多重过滤和分页后返回结果。
    """
    request_schema = EventAssociationRequestSchema()
    try:
        params = request_schema.load(request.get_json())
    except ValidationError as err:
        return jsonify({"code": 400, "message": "参数校验失败", "errors": err.messages}), 400
    except Exception:
        return jsonify({"code": 400, "message": "请求体必须是JSON格式"}), 400

    try:
        if 'id' in params and params['id'] is not None:
            params['id'] = str(params['id'])

        data_types = params.get('dataType', [])
        filter_params = params.get('filter', {})
        all_items = []

        # --- 处理 dataType 13 (fdl_meta_event) ---
        if 13 in data_types and params.get('id'):
            rels = dwd_event_rel.query.filter_by(
                DataID=params['id'],
                DataType=params.get('currentDataType')
            ).all()

            if rels:
                event_id_set = {rel.EventID for rel in rels if rel.EventID}
                if not event_id_set:
                    pass  # Skip if no event IDs found
                else:
                    sub_query = fdl_meta_event.query.filter(
                        fdl_meta_event.ID.in_(event_id_set)
                    )

                    # ✅ Corrected primary time filter
                    if params.get('start') and params.get('end'):
                        sub_query = sub_query.filter(
                            fdl_meta_event.StartTime.between(params['start'], params['end'])
                        )

                    sub_results = sub_query.all()
                    items_to_process = []
                    for record in sub_results:
                        item = {
                            "id": record.ID,
                            "eventName": record.EventName,
                            "abstract": record.Abstract,
                            "keyWords": record.KeyWords,
                            "areaTarget": record.area_target,
                            "targetName": record.target_name,
                            "targetType": record.targetType,
                            "description": record.description,
                            "startTime": record.StartTime.isoformat() if record.StartTime else None,
                            "endTime": record.EndTime.isoformat() if record.EndTime else None,
                            "dataSource": record.Datasource,
                            "relDataId": record.RelDataId,
                            "relDatabase": record.RelDatabase,
                            "eventType": record.EventType,
                            "relEventId": record.RelEventId,
                            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                            "fileId": record.file_id,
                            "mgrsGrids": record.mgrs_grids,
                            "associationTag": record.associationTag,
                            # --- Added missing fields ---
                            "dataId": record.data_id,
                            "eventTypeMain": record.EventTypeMain,
                            "eventTypeSub": record.EventTypeSub
                        }
                        items_to_process.append(item)

                    # Secondary filtering
                    if filter_params.get("eventName"):
                        items_to_process = [it for it in items_to_process if
                                            it.get("eventName") and filter_params["eventName"].strip().lower() in it[
                                                "eventName"].lower()]
                    if filter_params.get("keyWords"):
                        items_to_process = [it for it in items_to_process if
                                            it.get("keyWords") and filter_params["keyWords"].strip().lower() in it[
                                                "keyWords"].lower()]
                    if filter_params.get("targetName"):
                        items_to_process = [it for it in items_to_process if
                                            it.get("targetName") and filter_params["targetName"].strip().lower() in it[
                                                "targetName"].lower()]
                    if filter_params.get("description"):
                        items_to_process = [it for it in items_to_process if
                                            it.get("description") and filter_params["description"].strip().lower() in
                                            it["description"].lower()]

                    if isinstance(filter_params.get("Date_"), list) and len(filter_params["Date_"]) == 2:
                        try:
                            start_time = datetime.fromisoformat(filter_params["Date_"][0])
                            end_time = datetime.fromisoformat(filter_params["Date_"][1])
                            items_to_process = [it for it in items_to_process if
                                                it.get("startTime") and start_time <= datetime.fromisoformat(
                                                    it["startTime"]) <= end_time]
                        except (ValueError, TypeError):
                            pass

                    all_items.extend(items_to_process)

        # --- 处理 dataType 6 (FDL_WEB_CRAWLED) ---
        if 6 in data_types and params.get('id'):
            rels = dwd_event_rel.query.filter_by(
                DataID=params['id'],
                DataType=params.get('currentDataType')
            ).all()

            if rels:
                event_id_set = {rel.EventID for rel in rels if rel.EventID}
                if not event_id_set:
                    pass  # Skip if no event IDs found
                else:
                    sub_query = FDL_WEB_CRAWLED.query.filter(
                        FDL_WEB_CRAWLED.id.in_(event_id_set)
                    )

                    # ✅ Corrected primary time filter
                    if params.get('start') and params.get('end'):
                        sub_query = sub_query.filter(
                            FDL_WEB_CRAWLED.news_date.between(params['start'], params['end'])
                        )

                    sub_results = sub_query.all()
                    items_to_process = []
                    for record in sub_results:
                        item = {
                            "id": record.id,
                            "dataId": record.data_id,
                            "site": record.site,
                            "source": record.source,
                            "newsDate": record.news_date.isoformat() if record.news_date else None,
                            "newsFilePath": record.news_file_path,
                            "url": record.url,
                            "title": record.title,
                            "imageUrl": record.imageurl,
                            "abstract": record.abstract,
                            "keywords": record.keywords,
                            "description": record.description,
                            "areaTarget": record.area_target,
                            "targetName": record.target_name,
                            "targetType": record.targetType,
                            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                            # --- Corrected fields ---
                            "fileId": record.file_id,
                            "mgrsGrids": record.mgrs_grids,
                            "associationTag": record.associationTag
                        }
                        items_to_process.append(item)

                    # Secondary filtering
                    if filter_params.get("title"):
                        items_to_process = [it for it in items_to_process if
                                            it.get("title") and filter_params["title"].strip().lower() in it[
                                                "title"].lower()]
                    if filter_params.get("keyWords"):
                        items_to_process = [it for it in items_to_process if
                                            it.get("keywords") and filter_params["keyWords"].strip().lower() in it[
                                                "keywords"].lower()]
                    if filter_params.get("abstract"):
                        items_to_process = [it for it in items_to_process if
                                            it.get("abstract") and filter_params["abstract"].strip().lower() in it[
                                                "abstract"].lower()]
                    if filter_params.get("targetName"):
                        items_to_process = [it for it in items_to_process if
                                            it.get("targetName") and filter_params["targetName"].strip().lower() in it[
                                                "targetName"].lower()]

                    if isinstance(filter_params.get("newsDate_"), list) and len(filter_params["newsDate_"]) == 2:
                        try:
                            start_time = datetime.fromisoformat(filter_params["newsDate_"][0])
                            end_time = datetime.fromisoformat(filter_params["newsDate_"][1])
                            items_to_process = [it for it in items_to_process if
                                                it.get("newsDate") and start_time <= datetime.fromisoformat(
                                                    it["newsDate"]) <= end_time]
                        except (ValueError, TypeError):
                            pass

                    all_items.extend(items_to_process)

        # --- Final Pagination ---
        control_params = params.get('control', {})
        page = control_params.get('pageNo', control_params.get('page', 1))
        page_size = control_params.get('pageSize', 5)

        total_count = len(all_items)
        start_index = (page - 1) * page_size
        paginated_items = all_items[start_index: start_index + page_size]

        return jsonify({
            "data": {
                "items": paginated_items,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        })

    except Exception as e:
        print(f"事件关联查询内部错误: {e}")
        print(traceback.format_exc())
        return jsonify({"code": 500, "message": "Internal Server Error"}), 500
# @ar_bp.route('/multi-msg-id-association', methods=['POST'])
# def query_multi_msg_id_association():
#     """
#     多任务ID关联查询：
#     1. 首先判断id(taskid/orderid)是否在任务表中存在；
#     2. 若存在，获取对应 taskid/orderid 集合；
#     3. 再根据这些 taskid/orderid ，从 ods_msg_st_plan 找出所有 taskid/orderid；
#     4. 最后到对应子表中查出详细数据。
#     """
#
#     request_schema = TargetAssociationRequestSchema()
#     try:
#         # ✅ Step 1: 参数校验
#         params = request_schema.load(request.get_json())
#     except ValidationError as err:
#         return jsonify({
#             "code": 400,
#             "message": "参数校验失败",
#             "errors": err.messages
#         }), 400
#     except Exception:
#         return jsonify({
#             "code": 400,
#             "message": "请求体必须是JSON格式"
#         }), 400
#
#     try:
#         # ✅ Step 2: 统一将 id / targetId 转为字符串（便于后续统一处理）
#         if 'id' in params and params['id'] is not None:
#             params['id'] = str(params['id'])
#
#         # ✅ Step 3: 提取通用参数
#         data_types = params.get('dataType', [])
#         filter_params = params.get('filter', {})
#         all_items = []
#
#         # ---------------------------------------
#         # 情况1：dataType 中包含 2 -> 根据 taskId 查 CF 表
#         # ---------------------------------------
#         if 2 in data_types and params.get('id'):
#             task_id_input = params['id']
#             # 1️⃣ 查询 ODS_MSG_ST_PLAN 中是否存在对应 TaskID
#             rels = ODS_MSG_ST_PLAN.query.filter_by(taskId=task_id_input).all()
#
#             if rels:
#                 # 2️⃣ 获取关联 OrderID 集合
#                 orderid_set = {rel.orderId for rel in rels if rel.orderId is not None}
#                 if orderid_set:
#                     # 3️⃣ 查询 ODS_MSG_CF 中 orderId 匹配的数据
#                     cf_query = ODS_MSG_CF.query.filter(ODS_MSG_CF.orderId.in_(orderid_set))
#
#                     # 4️⃣ 时间区间过滤（按 start/end）
#                     if params.get('start') and params.get('end'):
#                         cf_query = cf_query.filter(
#                             ODS_MSG_CF.messageCreateTime.between(params['start'], params['end'])
#                         )
#
#                     sub_results = cf_query.all()
#
#                     # 5️⃣ 构建结果项
#                     items_to_process = []
#                     for record in sub_results:
#                         item = {
#                             "id": record.id,
#                             "messageId": record.messageId,
#                             "messageType": record.messageType,
#                             "originator": record.originator,
#                             "recipient": record.recipient,
#                             "messageCreateTime": record.messageCreateTime.isoformat() if record.messageCreateTime else None,
#                             "orderId": record.orderId,
#                             "orderName": record.orderName,
#                             "operatorName": record.operatorName,
#                             "userName": record.userName,
#                             "satelliteId": record.satelliteId,
#                             "cameraId": record.cameraId,
#                             "orderLevel": record.orderLevel,
#                             "orderPriority": record.orderPriority,
#                             "acquisitionType": record.acquisitionType,
#                             "imageMode": record.imageMode,
#                             "observationNo": record.observationNo,
#                             "gatherStartTime": record.gatherStartTime.isoformat() if record.gatherStartTime else None,
#                             "gatherEndTime": record.gatherEndTime.isoformat() if record.gatherEndTime else None,
#                             "maxAverageCloud": record.maxAverageCloud,
#                             "satPassType": record.satPassType,
#                             "isQuickProcess": record.isQuickProcess,
#                             "allowMerge": record.allowMerge,
#                             "maxRollAngle": float(record.maxRollAngle) if record.maxRollAngle is not None else None,
#                             "maxPitchAngle": float(record.maxPitchAngle) if record.maxPitchAngle is not None else None,
#                             "combineAngle": float(record.combineAngle) if record.combineAngle is not None else None,
#                             "insertTime": record.insertTime.isoformat() if record.insertTime else None
#                         }
#                         items_to_process.append(item)
#
#                     # ---------- 二次过滤（Date_） ----------
#                     image_date_filter = filter_params.get("Date_")
#                     if isinstance(image_date_filter, list) and len(image_date_filter) == 2:
#                         try:
#                             start_filter = datetime.fromisoformat(image_date_filter[0])
#                             end_filter = datetime.fromisoformat(image_date_filter[1])
#                             items_to_process = [
#                                 x for x in items_to_process
#                                 if x.get("messageCreateTime") and start_filter <= datetime.fromisoformat(
#                                     x["messageCreateTime"]) <= end_filter
#                             ]
#                         except (ValueError, TypeError):
#                             pass
#
#                     all_items.extend(items_to_process)
#
#         # ---------------------------------------
#         # 情况2：dataType 中包含 4 -> 根据 orderId 查 SL 表
#         # ---------------------------------------
#         if 4 in data_types and params.get('id'):
#             order_id_input = params['id']
#
#             # 1️⃣ 查询 ODS_MSG_ST_PLAN 是否存在该 OrderID
#             rels = ODS_MSG_ST_PLAN.query.filter_by(orderId=order_id_input).all()
#
#             if rels:
#                 # 2️⃣ 获取 TaskID 集合
#                 taskid_set = {rel.taskId for rel in rels if rel.taskId is not None}
#
#                 if taskid_set:
#                     # 3️⃣ 查询 ODS_MSG_SL_PLAN
#                     sl_query = ODS_MSG_SL_PLAN.query.filter(ODS_MSG_SL_PLAN.taskId.in_(taskid_set))
#
#                     # 4️⃣ 时间过滤
#                     if params.get('start') and params.get('end'):
#                         sl_query = sl_query.filter(
#                             ODS_MSG_SL_PLAN.messageCreateTime.between(params['start'], params['end'])
#                         )
#
#                     sl_results = sl_query.all()
#
#                     # 5️⃣ 构造结果
#                     items_to_process = []
#                     for record in sl_results:
#                         item = {
#                             "id": record.id,
#                             "planId": record.plan_id,
#                             "messageId": record.message_id,
#                             "messageType": record.message_type,
#                             "originator": record.originator,
#                             "recipient": record.recipient,
#                             "messageCreateTime": record.message_create_time,
#                             "taskId": record.task_id,
#                             "satelliteId": record.satellite_id,
#                             "planStartTime": record.plan_start_time,
#                             "planEndTime": record.plan_end_time,
#                             "earliestSatTaskUpdateTime": record.earliest_sat_task_update_time,
#                             "latestSatTaskUpdateTime": record.latest_sat_task_update_time,
#                             "isUrgentTask": record.is_urgent_task,
#                             "planningMode": record.planning_mode,
#                             "urgentTaskDeleteStartTime": record.urgent_task_delete_start_time,
#                             "urgentTaskDeleteEndTime": record.urgent_task_delete_end_time,
#                             "planCount": record.plan_count,
#                             "tmtcStationId": record.tmtc_station_id,
#                             "dataTransStationId": record.data_trans_station_id,
#                             "workMode": record.work_mode,
#                             "targetType": record.target_type,
#                             "acquisitionProperty": record.acquisition_property,
#                             "dataTransProperty": record.data_trans_property,
#                             "orbitId": record.orbit_id,
#                             "cameraId": record.camera_id,
#                             "metaTaskId": record.meta_task_id,
#                             "orderId": record.order_id,
#                             "targetId": record.target_id,
#                             "targetName": record.target_name,
#                             "surfaceReflectance": record.surface_reflectance,
#                             "imageStartTime": record.image_start_time,
#                             "imageEndTime": record.image_end_time,
#                             "imageMiddleTime": record.image_middle_time,
#                             "storageFileId": record.storage_file_id,
#                             "storageDeleteId": record.storage_delete_id,
#                             "parameterId": record.parameter_id,
#                             "storageReplayFileId": record.storage_replay_file_id,
#                             "transmissionAntennaId": record.transmission_antenna_id,
#                             "stationId": record.station_id,
#                             "stationCoord": record.station_coord,
#                             "dataTransType": record.data_trans_type,
#                             "transStartTime": record.trans_start_time,
#                             "transEndTime": record.trans_end_time,
#                             "frameRate": record.frame_rate,
#                             "arrayExpoTime": record.array_expo_time,
#                             "isAutoSet": record.is_auto_set,
#                             "algorithmSwitch": record.algorithm_switch,
#                             "filterLevel": record.filter_level,
#                             "gainP": record.gain_p,
#                             "gainB1": record.gain_b1,
#                             "gainB2": record.gain_b2,
#                             "gainB3": record.gain_b3,
#                             "gainB4": record.gain_b4,
#                             "tdiP": record.tdi_p,
#                             "tdiB1": record.tdi_b1,
#                             "tdiB2": record.tdi_b2,
#                             "tdiB3": record.tdi_b3,
#                             "tdiB4": record.tdi_b4,
#                             "ck11P": record.ck11_p,
#                             "cb11P": record.cb11_p,
#                             "ck11B1": record.ck11_b1,
#                             "cb11B1": record.cb11_b1,
#                             "ck11B2": record.ck11_b2,
#                             "cb11B2": record.cb11_b2,
#                             "ck11B3": record.ck11_b3,
#                             "cb11B3": record.cb11_b3,
#                             "ck11B4": record.ck11_b4,
#                             "cb11B4": record.cb11_b4,
#                             "integrationTime": record.integration_time,
#                             "stripNum": record.strip_num,
#                             "reason": record.reason,
#                             "cancel": record.cancel,
#                             "insertTime": record.insert_time.isoformat() if record.insert_time else None,
#                             "taskDataBlock": record.task_data_block,
#                             "mgrsGrids": record.mgrs_grids,
#                         }
#                         items_to_process.append(item)
#
#                     # ---------- 二次过滤（Date_） ----------
#                     date_filter = filter_params.get("Date_")
#                     if isinstance(date_filter, list) and len(date_filter) == 2:
#                         try:
#                             start_filter = datetime.fromisoformat(date_filter[0])
#                             end_filter = datetime.fromisoformat(date_filter[1])
#                             items_to_process = [
#                                 x for x in items_to_process
#                                 if x.get("messageCreateTime") and start_filter <= datetime.fromisoformat(
#                                     x["messageCreateTime"]) <= end_filter
#                             ]
#                         except (ValueError, TypeError):
#                             pass
#
#                     all_items.extend(items_to_process)
#
#         # ---------------------------------------
#         # ✅ Step 4: 分页逻辑（保持不变）
#         # ---------------------------------------
#         control_params = params.get('control', {})
#         page = control_params.get('pageNo', control_params.get('page', 1))
#         page_size = control_params.get('pageSize', 5)
#
#         total_count = len(all_items)
#         start_index = (page - 1) * page_size
#         paginated_items = all_items[start_index: start_index + page_size]
#
#         return jsonify({
#             "data": {
#                 "items": paginated_items,
#                 "pagination": {
#                     "total": total_count,
#                     "page": page,
#                     "pageSize": page_size
#                 }
#             },
#             "code": 200,
#             "message": "success"
#         })
#
#     except Exception as e:
#         print(f"任务关联查询内部错误: {e}")
#         print(traceback.format_exc())
#         return jsonify({"code": 500, "message": "Internal Server Error"}), 500
@ar_bp.route('/multi-msg-id-association', methods=['POST'])
def query_multi_msg_id_association():
    """
    多任务ID关联查询。
    - 对于 dataType 2 (观测需求), 根据 orderId 查询 ODS_MSG_CF 表。
    - 对于 dataType 4 (工作计划), 根据 orderId 查询 ODS_MSG_SL_PLAN 表 (以 ST 表存在为前提)。
    """
    request_schema = TargetAssociationRequestSchema()
    try:
        params = request_schema.load(request.get_json())
    except ValidationError as err:
        return jsonify({"code": 400, "message": "参数校验失败", "errors": err.messages}), 400
    except Exception:
        return jsonify({"code": 400, "message": "请求体必须是JSON格式"}), 400

    try:
        if 'id' in params and params['id'] is not None:
            params['id'] = str(params['id'])

        data_types = params.get('dataType', [])
        filter_params = params.get('filter', {})
        all_items = []

        # ---------------------------------------
        # 情况1：dataType 2 -> 观测需求/采集单 (ODS_MSG_CF)
        # ---------------------------------------
        if 2 in data_types and params.get('id'):
            id_list = [x.strip() for x in params['id'].split(",") if x.strip()]
            if not id_list:
                # If id_list is empty, skip to the next part
                pass
            else:
                cf_query = ODS_MSG_CF.query.filter(ODS_MSG_CF.orderId.in_(id_list))
                if params.get('start') and params.get('end'):
                    cf_query = cf_query.filter(
                        ODS_MSG_CF.gatherStartTime >= params['start'],
                        ODS_MSG_CF.gatherStartTime <= params['end']
                    )

                cf_records = cf_query.all()
                items_to_process = []
                for record in cf_records:
                    item = {
                        "id": record.id,
                        "messageId": record.message_id,
                        "messageType": record.message_type,
                        "originator": record.originator,
                        "recipient": record.recipient,
                        "messageCreateTime": record.message_create_time,
                        "orderId": record.orderId,
                        "orderName": record.orderName,
                        "operatorName": record.operatorName,
                        "userName": record.userName,
                        "satelliteId": record.satelliteId,
                        "cameraId": record.cameraId,
                        "orderLevel": record.orderLevel,
                        "orderPriority": record.orderPriority,
                        "acquisitionType": record.acquisitionType,
                        "imageMode": record.imageMode,
                        "observationNo": record.observationNo,
                        "gatherStartTime": record.gatherStartTime,
                        "gatherEndTime": record.gatherEndTime,
                        "maxAverageCloud": record.maxAverageCloud,
                        "satPassType": record.satPassType,
                        "isQuickProcess": record.isQuickProcess,
                        "allowMerge": record.allowMerge,
                        "targetCount": record.targetCount,
                        "maxRollAngle": float(record.maxRollAngle) if record.maxRollAngle is not None else None,
                        "maxPitchAngle": float(record.maxPitchAngle) if record.maxPitchAngle is not None else None,
                        "combineAngle": float(record.combineAngle) if record.combineAngle is not None else None,
                        "overlapRate": record.overlapRate,
                        "targetId": record.targetId,
                        "targetName": record.targetName,
                        "areaLeftUpLon": record.areaLeftUpLon,
                        "areaLeftUpLat": record.areaLeftUpLat,
                        "areaRightDownLon": record.areaRightDownLon,
                        "areaRightDownLat": record.areaRightDownLat,
                        "centerLon": record.centerLon,
                        "centerLat": record.centerLat,
                        "length": record.length,
                        "forwardPitchAngle": record.forwardPitchAngle,
                        "centerPitchAngle": record.centerPitchAngle,
                        "backPitchAngle": record.backPitchAngle,
                        "alongTrackLength": record.alongTrackLength,
                        "centerModeArea": record.centerModeArea,
                        "arrayAlgorithm": record.arrayAlgorithm,
                        "framePerSecond": record.framePerSecond,
                        "arrayExpoTime": record.arrayExpoTime,
                        "azSidelobeSup": record.azSidelobeSup,
                        "ambguitySup": record.ambguitySup,
                        "multiLook": record.multiLook,
                        "speckleSup": record.speckleSup,
                        "videoProductResolution": record.videoProductResolution,
                        "productLevel": record.productLevel,
                        "earthModel": record.earthModel,
                        "mapProjection": record.mapProjection,
                        "resampleTechnique": record.resampleTechnique,
                        "productType": record.productType,
                        "sceneCount": record.sceneCount,
                        "pgProductFormat": record.pgProductFormat,
                        "taskType": record.taskType,
                        "isAuto": record.isAuto,
                        "productName": record.productName,
                        "sectorName": record.sectorName,
                        "cloudCoverage": record.cloudCoverage,
                        "overlapDegree": record.overlapDegree,
                        "overlapGProductAm": record.overlapGProductAm,
                        "status": record.status,
                        "reason": record.reason,
                        "dataQualityResult": record.data_quality_result,
                        "insertTime": record.insertTime.isoformat() if record.insertTime else None,
                        "mgrsGrids": record.mgrsGrids,
                        "associationTag": record.associationTag,
                        "dqmUpdateTask": record.dqm_update_task,
                        "dataQualityRangeResult": record.data_quality_range_result
                    }
                    items_to_process.append(item)

                date_filter = filter_params.get("Date_")
                if isinstance(date_filter, list) and len(date_filter) == 2:
                    try:
                        start_filter = datetime.fromisoformat(date_filter[0])
                        end_filter = datetime.fromisoformat(date_filter[1])
                        items_to_process = [
                            x for x in items_to_process
                            if x.get("messageCreateTime")
                               and start_filter <= datetime.fromisoformat(x["messageCreateTime"]) <= end_filter
                        ]
                    except (ValueError, TypeError):
                        pass

                all_items.extend(items_to_process)

        # ---------------------------------------
        # 情况2：dataType 4 -> 工作计划 (ODS_MSG_SL_PLAN)
        # ---------------------------------------
        if 4 in data_types and params.get('id'):
            id_list = [x.strip() for x in params['id'].split(",") if x.strip()]
            valid_order_ids = []

            # First, find which of the provided order IDs actually exist in the ST_PLAN table
            if id_list:
                st_matches = ODS_MSG_ST_PLAN.query.filter(ODS_MSG_ST_PLAN.orderId.in_(id_list)).all()
                valid_order_ids = {record.orderId for record in st_matches}

            if valid_order_ids:
                sl_query = ODS_MSG_SL_PLAN.query.filter(ODS_MSG_SL_PLAN.order_id.in_(valid_order_ids))
                if params.get('start') and params.get('end'):
                    sl_query = sl_query.filter(
                        ODS_MSG_SL_PLAN.message_create_time >= params['start'],
                        ODS_MSG_SL_PLAN.message_create_time <= params['end']
                    )

                all_sl_results = sl_query.all()
                items_to_process = []
                for record in all_sl_results:
                    item = {
                        "id": record.id,
                        "planId": record.plan_id,
                        "messageId": record.message_id,
                        "messageType": record.message_type,
                        "originator": record.originator,
                        "recipient": record.recipient,
                        "messageCreateTime": record.message_create_time,
                        "taskId": record.task_id,
                        "satelliteId": record.satellite_id,
                        "planStartTime": record.plan_start_time,
                        "planEndTime": record.plan_end_time,
                        "earliestSatTaskUpdateTime": record.earliest_sat_task_update_time,
                        "latestSatTaskUpdateTime": record.latest_sat_task_update_time,
                        "isUrgentTask": record.is_urgent_task,
                        "planningMode": record.planning_mode,
                        "urgentTaskDeleteStartTime": record.urgent_task_delete_start_time,
                        "urgentTaskDeleteEndTime": record.urgent_task_delete_end_time,
                        "planCount": record.plan_count,
                        "tmtcStationId": record.tmtc_station_id,
                        "dataTransStationId": record.data_trans_station_id,
                        "workMode": record.work_mode,
                        "targetType": record.target_type,
                        "acquisitionProperty": record.acquisition_property,
                        "dataTransProperty": record.data_trans_property,
                        "orbitId": record.orbit_id,
                        "cameraId": record.camera_id,
                        "metaTaskId": record.meta_task_id,
                        "orderId": record.order_id,
                        "targetId": record.target_id,
                        "targetName": record.target_name,
                        "surfaceReflectance": record.surface_reflectance,
                        "imageStartTime": record.image_start_time,
                        "imageEndTime": record.image_end_time,
                        "imageMiddleTime": record.image_middle_time,
                        "storageFileId": record.storage_file_id,
                        "storageDeleteId": record.storage_delete_id,
                        "parameterId": record.parameter_id,
                        "storageReplayFileId": record.storage_replay_file_id,
                        "transmissionAntennaId": record.transmission_antenna_id,
                        "stationId": record.station_id,
                        "stationCoord": record.station_coord,
                        "dataTransType": record.data_trans_type,
                        "transStartTime": record.trans_start_time,
                        "transEndTime": record.trans_end_time,
                        "frameRate": record.frame_rate,
                        "arrayExpoTime": record.array_expo_time,
                        "isAutoSet": record.is_auto_set,
                        "algorithmSwitch": record.algorithm_switch,
                        "filterLevel": record.filter_level,
                        "gainP": record.gain_p,
                        "gainB1": record.gain_b1,
                        "gainB2": record.gain_b2,
                        "gainB3": record.gain_b3,
                        "gainB4": record.gain_b4,
                        "tdiP": record.tdi_p,
                        "tdiB1": record.tdi_b1,
                        "tdiB2": record.tdi_b2,
                        "tdiB3": record.tdi_b3,
                        "tdiB4": record.tdi_b4,
                        "ck11P": record.ck11_p,
                        "cb11P": record.cb11_p,
                        "ck11B1": record.ck11_b1,
                        "cb11B1": record.cb11_b1,
                        "ck11B2": record.ck11_b2,
                        "cb11B2": record.cb11_b2,
                        "ck11B3": record.ck11_b3,
                        "cb11B3": record.cb11_b3,
                        "ck11B4": record.ck11_b4,
                        "cb11B4": record.cb11_b4,
                        "integrationTime": record.integration_time,
                        "stripNum": record.strip_num,
                        "reason": record.reason,
                        "cancel": record.cancel,
                        "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                        "taskDataBlock": record.task_data_block,
                        "mgrsGrids": record.mgrs_grids,
                        "associationTag": record.associationTag,
                        "dqmUpdateTask": record.dqm_update_task,
                        "dataQualityNullResult": record.data_quality_null_result
                    }
                    items_to_process.append(item)

                date_filter = filter_params.get("Date_")
                if isinstance(date_filter, list) and len(date_filter) == 2:
                    try:
                        start_filter = datetime.fromisoformat(date_filter[0])
                        end_filter = datetime.fromisoformat(date_filter[1])
                        items_to_process = [
                            x for x in items_to_process
                            if x.get("messageCreateTime")
                               and start_filter <= datetime.fromisoformat(x["messageCreateTime"]) <= end_filter
                        ]
                    except (ValueError, TypeError):
                        pass

                all_items.extend(items_to_process)

        # ---------------------------------------
        # Final Pagination
        # ---------------------------------------
        control_params = params.get('control', {})
        page = control_params.get('pageNo', control_params.get('page', 1))
        page_size = control_params.get('pageSize', 5)

        total_count = len(all_items)
        start_index = (page - 1) * page_size
        paginated_items = all_items[start_index: start_index + page_size]

        return jsonify({
            "data": {
                "items": paginated_items,
                "pagination": {
                    "total": total_count,
                    "page": page,
                    "pageSize": page_size
                }
            },
            "code": 200,
            "message": "success"
        })

    except Exception as e:
        print(f"任务关联查询内部错误: {e}")
        print(traceback.format_exc())
        return jsonify({"code": 500, "message": "Internal Server Error"}), 500

def process_spatial_field(value):
    """
    解析 spatial 字段，返回 WKT 字符串
    - POLYGON/MULTIPOLYGON/LINESTRING/POINT 字符串直接返回
    - WKB 或 hex 字节解析成 WKT
    - 异常或空值返回 None
    """
    if not value:
        return None
    try:
        # 字符串 WKT 直接返回
        if isinstance(value, str) and value.strip().upper().startswith(
                ("POLYGON", "MULTIPOLYGON", "LINESTRING", "POINT")
        ):
            return value.strip()

        # 字符串 hex 转 bytes
        if isinstance(value, str):
            geom_bytes = bytes.fromhex(value)
        else:
            geom_bytes = value

        # 去掉前 4 个字节（PostGIS 前缀等）
        if len(geom_bytes) > 4:
            geom_bytes = geom_bytes[4:]

        geom_obj = wkb.loads(geom_bytes)
        return geom_obj.wkt
    except Exception as e:
        print(f"[process_spatial_field] Geometry 转 WKT 出错: {e}")
        return None


@ar_bp.route('/satellite-id-association', methods=['POST'])
def query_satellite_id_association():
    """根据卫星ID进行关联查询并进行时间过滤筛选"""
    request_schema = TargetAssociationRequestSchema()
    try:
        params = request_schema.load(request.get_json())
    except ValidationError as err:
        return jsonify({"code": 400, "message": "参数校验失败", "errors": err.messages}), 400
    except Exception:
        return jsonify({"code": 400, "message": "请求体必须是JSON格式"}), 400

    try:
        data_types = params.get('dataType', [1, 2, 3, 4, 7, 8, 9, 10, 11, 12, 16])
        filter_params = params.get('filter', {})

        if 'id' in params and params['id'] is not None:
            params['id'] = str(params['id'])

        all_items = []

        # 测绘产品 (DataType 1)
        # Note: This handles FDL_SUR_PRODUCTION. Per your request, dataType 9 is now grouped with 8.
        if 1 in data_types and params.get('id'):
            sat_rels = DWD_SATELLITE_REL.query.filter_by(satelliteId=params['id']).all()
            if sat_rels:
                prod_data_ids = {rel.dataId for rel in sat_rels if rel.dataId}
                if prod_data_ids:
                    prod_query = FDL_SUR_PRODUCTION.query.filter(FDL_SUR_PRODUCTION.data_id.in_(prod_data_ids))
                    if params.get('start') and params.get('end'):
                        prod_query = prod_query.filter(
                            FDL_SUR_PRODUCTION.product_date >= params['start'],
                            FDL_SUR_PRODUCTION.product_date <= params['end']
                        )
                    prod_records = prod_query.all()
                    items_to_process = []
                    for record in prod_records:
                        item = {
                            "id": record.id,
                            "dataId": record.data_id,
                            "satelliteId": record.satellite_id,
                            "sensorId": record.sensor_id,
                            "productLevel": record.product_level,
                            "graphName": record.graph_name,
                            "imageStartDate": record.image_start_date.isoformat() if record.image_start_date else None,
                            "imageEndDate": record.image_end_date.isoformat() if record.image_end_date else None,
                            "productionStation": record.production_station,
                            "dataFormat": record.data_format,
                            "productDate": record.product_date.isoformat() if record.product_date else None,
                            "pixelSpacing": record.pixel_spacing,
                            "imageMode": record.image_mode,
                            "centerLatitude": record.center_latitude,
                            "centerLongitude": record.center_longitude,
                            "productId": record.product_id,
                            "dataSize": record.data_size,
                            "lowerLeftLongitude": record.lower_left_longitude,
                            "lowerLeftLatitude": record.lower_left_latitude,
                            "upperLeftLongitude": record.upper_left_longitude,
                            "upperLeftLatitude": record.upper_left_latitude,
                            "upperRightLongitude": record.upper_right_longitude,
                            "upperRightLatitude": record.upper_right_latitude,
                            "lowerRightLongitude": record.lower_right_longitude,
                            "lowerRightLatitude": record.lower_right_latitude,
                            "datum": record.datum,
                            "heightDatum": record.height_datum,
                            "archiveDate": record.archive_date.isoformat() if record.archive_date else None,
                            "favoritesFlag": record.favorites_flag,
                            "recycleFlag": record.recycle_flag,
                            "dataPath": record.data_path,
                            "thumb": record.thumb,
                            "thumbId": record.thumb_id,
                            "browse": record.browse,
                            "browseId": record.browse_id,
                            "deadTime": record.dead_time,
                            "sensitiveFlag": record.sensitive_flag,
                            "dssFlag": record.dss_flag,
                            "idsFlag": record.ids_flag,
                            "taskId": record.task_id,
                            "spatial": process_spatial_field(record.spatial),
                            "downloadCount": record.download_count,
                            "downloadSize": record.download_size,
                            "dataDetail": record.data_detail,
                            "overdueTime": record.overdue_time.isoformat() if record.overdue_time else None,
                            "createDept": record.create_dept,
                            "createBy": record.create_by,
                            "createTime": record.create_time.isoformat() if record.create_time else None,
                            "updateBy": record.update_by,
                            "updateTime": record.update_time.isoformat() if record.update_time else None,
                            "orderId": record.order_id,
                            "fileName": record.file_name,
                            "jobId": record.job_id,
                            "cityFlag": record.city_flag,
                            "countryFlag": record.country_flag,
                            "provinceFlag": record.province_flag,
                            "dmsStoreFlag": record.dms_store_flag,
                            "areaTarget": record.area_target,
                            "targetName": record.target_name,
                            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                            "fileId": record.file_id,
                            "mgrsGrids": record.mgrs_grids,
                            "associationTag": record.associationTag,
                            "batchJobId": record.batch_job_id,
                            "batchJobTime": record.batch_job_time.isoformat() if record.batch_job_time else None,
                            "pkId": record.pk_id,
                            "dataQualityResult": record.data_quality_result,
                            "dataQualityGfxjcResult": record.data_quality_gfxjc_result,
                            "dataQualityRangeResult": record.data_quality_range_result,
                            "dataQualityNullResult": record.data_quality_null_result,
                            "dataQualityYzxResult": record.data_quality_yzx_result
                        }
                        items_to_process.append(item)
                    all_items.extend(items_to_process)

        # 观测需求/采集单 (DataType 2)
        if 2 in data_types and params.get('id'):

            # ===================【修改开始】===================
            # ‼️ 2. 将传入的id（无论是单个还是多个）按逗号分割成列表
            # .strip() 用于去除可能存在的空格
            search_ids = [s.strip() for s in params['id'].split(',') if s.strip()]

            # ‼️ 3. 为每个ID创建一个 FIND_IN_SET 查询条件
            #    这会检查 search_ids 中的任何一个ID是否存在于数据库的 satelliteId 字段中
            conditions = [func.find_in_set(s_id, DWD_SATELLITE_REL.satelliteId) > 0 for s_id in search_ids]

            # ‼️ 4. 将原来的 filter_by 精确查询替换为新的模糊查询
            #    使用 or_ 将所有条件连接起来，只要满足一个即可
            sat_rels = []
            if conditions:
                sat_rels = DWD_SATELLITE_REL.query.filter(or_(*conditions)).all()

            # ===================【修改结束】===================

            if sat_rels:
                cf_data_ids = {rel.dataId for rel in sat_rels if rel.dataId}
                if cf_data_ids:
                    cf_query = ODS_MSG_CF.query.filter(ODS_MSG_CF.orderId.in_(cf_data_ids))
                    if params.get('start') and params.get('end'):
                        cf_query = cf_query.filter(
                            ODS_MSG_CF.gatherStartTime >= params['start'],
                            ODS_MSG_CF.gatherStartTime <= params['end']
                        )
                    cf_records = cf_query.all()
                    items_to_process = []
                    # (下面的数据组装逻辑保持不变)
                    for record in cf_records:
                        item = {
                            "id": record.id,
                            "messageId": record.message_id,
                            "messageType": record.message_type,
                            "originator": record.originator,
                            "recipient": record.recipient,
                            "messageCreateTime": record.message_create_time,
                            "orderId": record.orderId,
                            "orderName": record.orderName,
                            "operatorName": record.operatorName,
                            "userName": record.userName,
                            "satelliteId": record.satelliteId,
                            "cameraId": record.cameraId,
                            "orderLevel": record.orderLevel,
                            "orderPriority": record.orderPriority,
                            "acquisitionType": record.acquisitionType,
                            "imageMode": record.imageMode,
                            "observationNo": record.observationNo,
                            "gatherStartTime": record.gatherStartTime,
                            "gatherEndTime": record.gatherEndTime,
                            "maxAverageCloud": record.maxAverageCloud,
                            "satPassType": record.satPassType,
                            "isQuickProcess": record.isQuickProcess,
                            "allowMerge": record.allowMerge,
                            "targetCount": record.targetCount,
                            "maxRollAngle": float(record.maxRollAngle) if record.maxRollAngle is not None else None,
                            "maxPitchAngle": float(record.maxPitchAngle) if record.maxPitchAngle is not None else None,
                            "combineAngle": float(record.combineAngle) if record.combineAngle is not None else None,
                            "overlapRate": record.overlapRate,
                            "targetId": record.targetId,
                            "targetName": record.targetName,
                            "areaLeftUpLon": record.areaLeftUpLon,
                            "areaLeftUpLat": record.areaLeftUpLat,
                            "areaRightDownLon": record.areaRightDownLon,
                            "areaRightDownLat": record.areaRightDownLat,
                            "centerLon": record.centerLon,
                            "centerLat": record.centerLat,
                            "length": record.length,
                            "forwardPitchAngle": record.forwardPitchAngle,
                            "centerPitchAngle": record.centerPitchAngle,
                            "backPitchAngle": record.backPitchAngle,
                            "alongTrackLength": record.alongTrackLength,
                            "centerModeArea": record.centerModeArea,
                            "arrayAlgorithm": record.arrayAlgorithm,
                            "framePerSecond": record.framePerSecond,
                            "arrayExpoTime": record.arrayExpoTime,
                            "azSidelobeSup": record.azSidelobeSup,
                            "ambguitySup": record.ambguitySup,
                            "multiLook": record.multiLook,
                            "speckleSup": record.speckleSup,
                            "videoProductResolution": record.videoProductResolution,
                            "productLevel": record.productLevel,
                            "earthModel": record.earthModel,
                            "mapProjection": record.mapProjection,
                            "resampleTechnique": record.resampleTechnique,
                            "productType": record.productType,
                            "sceneCount": record.sceneCount,
                            "pgProductFormat": record.pgProductFormat,
                            "taskType": record.taskType,
                            "isAuto": record.isAuto,
                            "productName": record.productName,
                            "sectorName": record.sectorName,
                            "cloudCoverage": record.cloudCoverage,
                            "overlapDegree": record.overlapDegree,
                            "overlapGProductAm": record.overlapGProductAm,
                            "status": record.status,
                            "reason": record.reason,
                            "dataQualityResult": record.data_quality_result,
                            "insertTime": record.insertTime.isoformat() if record.insertTime else None,
                            "mgrsGrids": record.mgrsGrids,
                            "associationTag": record.associationTag,
                            "dqmUpdateTask": record.dqm_update_task,
                            "dataQualityRangeResult": record.data_quality_range_result
                        }
                        items_to_process.append(item)
                    all_items.extend(items_to_process)

        # 测控计划 (DataType 3)
        if 3 in data_types and params.get('id'):
            # ... (code for dataType 3 is complete and correct, leaving as is) ...
            sat_rels = DWD_SATELLITE_REL.query.filter_by(satelliteId=params['id']).all()
            if sat_rels:
                st_data_ids = {rel.dataId for rel in sat_rels if rel.dataId}
                if st_data_ids:
                    st_query = ODS_MSG_ST_PLAN.query.filter(ODS_MSG_ST_PLAN.taskId.in_(st_data_ids))
                    if params.get('start') and params.get('end'):
                        st_query = st_query.filter(
                            ODS_MSG_ST_PLAN.captureStartTime >= params['start'],
                            ODS_MSG_ST_PLAN.captureEndTime <= params['end']
                        )
                    st_records = st_query.all()
                    items_to_process = []
                    for record in st_records:
                        item = {
                            "id": record.id,
                            "taskId": record.taskId,
                            "messageId": record.messageId,
                            "messageType": record.messageType,
                            "originator": record.originator,
                            "recipient": record.recipient,
                            "messageCreateTime": record.messageCreateTime,
                            "orderId": record.orderId,
                            "stationStatus": record.stationStatus,
                            "operatorName": record.operatorName,
                            "isRanging": record.isRanging,
                            "rangingStartTime": record.rangingStartTime,
                            "rangingEndTime": record.rangingEndTime,
                            "captureStartTime": record.captureStartTime,
                            "captureEndTime": record.captureEndTime,
                            "startReceiveTime": record.startReceiveTime,
                            "endReceiveTime": record.endReceiveTime,
                            "tmStartReceiveTime": record.tmStartReceiveTime,
                            "tmEndReceiveTime": record.tmEndReceiveTime,
                            "tcStartReceiveTime": record.tcStartReceiveTime,
                            "tcEndReceiveTime": record.tcEndReceiveTime,
                            "satelliteId": record.satelliteId,
                            "stationId": record.stationId,
                            "channelNum": record.channelNum,
                            "orbitId": record.orbitId,
                            "translateMode": record.translateMode,
                            "reason": record.reason,
                            "cancel": record.cancel,
                            "insertTime": record.insertTime.isoformat() if record.insertTime else None,
                            "associationTag": record.associationTag,
                            "dqmUpdateTask": record.dqm_update_task,
                            "dataQualityRangeResult": record.data_quality_range_result,
                            "dataQualityNullResult": record.data_quality_null_result
                        }
                        items_to_process.append(item)
                    all_items.extend(items_to_process)

        # 工作计划 (DataType 4)
        if 4 in data_types and params.get('id'):
            # ... (code for dataType 4 is complete and correct, leaving as is) ...
            sat_rels = DWD_SATELLITE_REL.query.filter_by(satelliteId=params['id']).all()
            if sat_rels:
                st_data_ids = {rel.dataId for rel in sat_rels if rel.dataId}
                if st_data_ids:
                    st_query = ODS_MSG_SL_PLAN.query.filter(ODS_MSG_SL_PLAN.plan_id.in_(st_data_ids))
                    if params.get('start') and params.get('end'):
                        st_query = st_query.filter(
                            ODS_MSG_SL_PLAN.image_start_time >= params['start'],
                            ODS_MSG_SL_PLAN.image_start_time <= params['end']
                        )
                    st_records = st_query.all()
                    items_to_process = []
                    for record in st_records:
                        item = {
                            "id": record.id,
                            "planId": record.plan_id,
                            "messageId": record.message_id,
                            "messageType": record.message_type,
                            "originator": record.originator,
                            "recipient": record.recipient,
                            "messageCreateTime": record.message_create_time,
                            "taskId": record.task_id,
                            "satelliteId": record.satellite_id,
                            "planStartTime": record.plan_start_time,
                            "planEndTime": record.plan_end_time,
                            "earliestSatTaskUpdateTime": record.earliest_sat_task_update_time,
                            "latestSatTaskUpdateTime": record.latest_sat_task_update_time,
                            "isUrgentTask": record.is_urgent_task,
                            "planningMode": record.planning_mode,
                            "urgentTaskDeleteStartTime": record.urgent_task_delete_start_time,
                            "urgentTaskDeleteEndTime": record.urgent_task_delete_end_time,
                            "planCount": record.plan_count,
                            "tmtcStationId": record.tmtc_station_id,
                            "dataTransStationId": record.data_trans_station_id,
                            "workMode": record.work_mode,
                            "targetType": record.target_type,
                            "acquisitionProperty": record.acquisition_property,
                            "dataTransProperty": record.data_trans_property,
                            "orbitId": record.orbit_id,
                            "cameraId": record.camera_id,
                            "metaTaskId": record.meta_task_id,
                            "orderId": record.order_id,
                            "targetId": record.target_id,
                            "targetName": record.target_name,
                            "surfaceReflectance": record.surface_reflectance,
                            "imageStartTime": record.image_start_time,
                            "imageEndTime": record.image_end_time,
                            "imageMiddleTime": record.image_middle_time,
                            "storageFileId": record.storage_file_id,
                            "storageDeleteId": record.storage_delete_id,
                            "parameterId": record.parameter_id,
                            "storageReplayFileId": record.storage_replay_file_id,
                            "transmissionAntennaId": record.transmission_antenna_id,
                            "stationId": record.station_id,
                            "stationCoord": record.station_coord,
                            "dataTransType": record.data_trans_type,
                            "transStartTime": record.trans_start_time,
                            "transEndTime": record.trans_end_time,
                            "frameRate": record.frame_rate,
                            "arrayExpoTime": record.array_expo_time,
                            "isAutoSet": record.is_auto_set,
                            "algorithmSwitch": record.algorithm_switch,
                            "filterLevel": record.filter_level,
                            "gainP": record.gain_p,
                            "gainB1": record.gain_b1,
                            "gainB2": record.gain_b2,
                            "gainB3": record.gain_b3,
                            "gainB4": record.gain_b4,
                            "tdiP": record.tdi_p,
                            "tdiB1": record.tdi_b1,
                            "tdiB2": record.tdi_b2,
                            "tdiB3": record.tdi_b3,
                            "tdiB4": record.tdi_b4,
                            "ck11P": record.ck11_p,
                            "cb11P": record.cb11_p,
                            "ck11B1": record.ck11_b1,
                            "cb11B1": record.cb11_b1,
                            "ck11B2": record.ck11_b2,
                            "cb11B2": record.cb11_b2,
                            "ck11B3": record.ck11_b3,
                            "cb11B3": record.cb11_b3,
                            "ck11B4": record.ck11_b4,
                            "cb11B4": record.cb11_b4,
                            "integrationTime": record.integration_time,
                            "stripNum": record.strip_num,
                            "reason": record.reason,
                            "cancel": record.cancel,
                            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                            "taskDataBlock": record.task_data_block,
                            "mgrsGrids": record.mgrs_grids,
                            "associationTag": record.associationTag,
                            "dqmUpdateTask": record.dqm_update_task,
                            "dataQualityNullResult": record.data_quality_null_result
                        }
                        items_to_process.append(item)
                    all_items.extend(items_to_process)

        # EO影像 (DataType 7)
        if 7 in data_types and params.get('id'):
            # ... (code for dataType 7 is complete and correct, leaving as is) ...
            sat_rels = DWD_SATELLITE_REL.query.filter_by(satelliteId=params['id']).all()
            if sat_rels:
                st_data_ids = {rel.dataId for rel in sat_rels if rel.dataId}
                if st_data_ids:
                    st_query = FDL_EO_Image.query.filter(FDL_EO_Image.data_id.in_(st_data_ids))
                    if params.get('start') and params.get('end'):
                        st_query = st_query.filter(
                            FDL_EO_Image.image_start_date >= params['start'],
                            FDL_EO_Image.image_start_date <= params['end']
                        )
                    st_records = st_query.all()
                    items_to_process = []
                    for record in st_records:
                        item = {
                            "id": record.id,
                            "dataId": record.data_id,
                            "satelliteId": record.satellite_id,
                            "sensorId": record.sensor_id,
                            "productLevel": record.product_level,
                            "productType": record.product_type,
                            "imageStartDate": record.image_start_date.isoformat() if record.image_start_date else None,
                            "imageEndDate": record.image_end_date.isoformat() if record.image_end_date else None,
                            "recStationId": record.rec_station_id,
                            "orbitId": record.orbit_id,
                            "obsPlanId": record.obs_plan_id,
                            "imageQuality": record.image_quality,
                            "imageMode": record.image_mode,
                            "rollAngle": float(record.roll_angle) if record.roll_angle is not None else None,
                            "pitchAngle": float(record.pitch_angle) if record.pitch_angle is not None else None,
                            "yawAngle": float(record.yaw_angle) if record.yaw_angle is not None else None,
                            "sceneId": record.scene_id,
                            "productDate": record.product_date.isoformat() if record.product_date else None,
                            "productId": record.product_id,
                            "dataSize": record.data_size,
                            "archiveDate": record.archive_date.isoformat() if record.archive_date else None,
                            "sunElevation": float(record.sun_elevation) if record.sun_elevation is not None else None,
                            "sunAzimuth": float(record.sun_azimuth) if record.sun_azimuth is not None else None,
                            "fileName": record.file_name,
                            "cloudPercent": float(record.cloud_percent) if record.cloud_percent is not None else None,
                            "favoritesFlag": record.favorites_flag,
                            "recycleFlag": record.recycle_flag,
                            "dataPath": record.data_path,
                            "thumb": record.thumb,
                            "thumbId": record.thumb_id,
                            "deadTime": record.dead_time,
                            "sensitiveFlag": record.sensitive_flag,
                            "dssFlag": record.dss_flag,
                            "idsFlag": record.ids_flag,
                            "taskId": record.task_id,
                            "downloadCount": record.download_count,
                            "downloadSize": record.download_size,
                            "browse": record.browse,
                            "browseId": record.browse_id,
                            "dataDetail": record.data_detail,
                            "createDept": record.create_dept,
                            "createBy": record.create_by,
                            "createTime": record.create_time.isoformat() if record.create_time else None,
                            "updateBy": record.update_by,
                            "updateTime": record.update_time.isoformat() if record.update_time else None,
                            "fusionMethod": record.fusion_method,
                            "earthModel": record.earth_model,
                            "pixelSpacing": record.pixel_spacing,
                            "qualityProcessingTime": record.quality_processing_time.isoformat() if record.quality_processing_time else None,
                            "stdDxy": record.std_dxy,
                            "ce90Dxy": record.ce90_dxy,
                            "avgDxy": record.avg_dxy,
                            "colorDiffFlag": record.color_diff_flag,
                            "colorDiffNums": record.color_diff_nums,
                            "colorQualityGrade": record.color_quality_grade,
                            "dataLoseFlag": record.data_lose_flag,
                            "dataLoseNums": record.data_lose_nums,
                            "dataQualityGrade": record.data_quality_grade,
                            "saturationOverflowFlag": record.saturation_overflow_flag,
                            "saturationOverflowNums": record.saturation_overflow_nums,
                            "saturationQualityGrade": record.saturation_quality_grade,
                            "avgMtfH": record.avg_mtf_h,
                            "avgMtfV": record.avg_mtf_v,
                            "avgSnr": record.avg_snr,
                            "qualityDetail": record.quality_detail,
                            "sarDetail": record.sar_detail,
                            "centerLatitude": record.center_latitude,
                            "centerLongitude": record.center_longitude,
                            "upperLeftLongitude": record.upper_left_longitude,
                            "upperLeftLatitude": record.upper_left_latitude,
                            "upperRightLongitude": record.upper_right_longitude,
                            "upperRightLatitude": record.upper_right_latitude,
                            "lowerRightLongitude": record.lower_right_longitude,
                            "lowerRightLatitude": record.lower_right_latitude,
                            "lowerLeftLongitude": record.lower_left_longitude,
                            "lowerLeftLatitude": record.lower_left_latitude,
                            "segmentId": record.segment_id,
                            "orderId": record.order_id,
                            "jobId": record.job_id,
                            "countryFlag": record.country_flag,
                            "provinceFlag": record.province_flag,
                            "cityFlag": record.city_flag,
                            "scenePath": record.scene_path,
                            "sceneRow": record.scene_row,
                            "l0DataId": record.l0_data_id,
                            "rawDataId": record.raw_data_id,
                            "dmsStoreFlag": record.dms_store_flag,
                            "existFlag": record.exist_flag,
                            "areaTarget": record.area_target,
                            "targetName": record.target_name,
                            "isProcessed": record.isProcessed,
                            "geTerrainType": record.geTerrainType,
                            "geLandCover": record.geLandCover,
                            "geNaturalGeoEntities": record.geNaturalGeoEntities,
                            "kaAreaCategory": record.kaAreaCategory,
                            "targetType": record.targetType,
                            "kafcFacilityCategory": record.kafcFacilityCategory,
                            "targetsState": record.targetsState,
                            "targetsPosition": record.targetsPosition,
                            "description": record.description,
                            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                            "fileId": record.file_id,
                            "mgrsGrids": record.mgrs_grids,
                            "outpuPath": record.outpuPath,
                            "interpreted": record.interpreted,
                            "associationTag": record.associationTag,
                            "batchJobId": record.batch_job_id,
                            "batchJobTime": record.batch_job_time.isoformat() if record.batch_job_time else None,
                            "parseSourceType": record.parse_source_type,
                            "dataQualityResult": record.data_quality_result,
                            "pkId": record.pk_id,
                            "dqmUpdateTask": record.dqm_update_task,
                            "dataQualityGfxjcResult": record.data_quality_gfxjc_result,
                            "dataQualityRangeResult": record.data_quality_range_result,
                            "dataQualityNullResult": record.data_quality_null_result,
                            "dataQualityYzxResult": record.data_quality_yzx_result,
                            "station": record.station,
                            "targetId": record.target_id,
                            "crossSiteBackup": record.cross_site_backup,
                            "qualityFailedFlag": record.quality_failed_flag,
                            "sceneCount": record.scene_count,
                            "scenePathBias": record.scene_path_bias,
                            "sceneRowBias": record.scene_row_bias,
                            "spatial": process_spatial_field(record.spatial)
                        }
                        items_to_process.append(item)
                    all_items.extend(items_to_process)

        # 情报产品/测绘产品 (DataType 8 or 9) - [USER REQUEST]
        if (8 in data_types or 9 in data_types) and params.get('id'):
            # This block now handles both dataType 8 and 9 by querying fdl_product_information,
            # per the user's specific request to keep this structure.
            # The field mapping is aligned with the fdl_product_information model.
            sat_rels = DWD_SATELLITE_REL.query.filter_by(satelliteId=params['id']).all()
            if sat_rels:
                st_data_ids = {rel.dataId for rel in sat_rels if rel.dataId}
                if st_data_ids:
                    st_query = fdl_product_information.query.filter(fdl_product_information.data_id.in_(st_data_ids))
                    if params.get('start') and params.get('end'):
                        st_query = st_query.filter(
                            fdl_product_information.create_time >= params['start'],
                            fdl_product_information.create_time <= params['end']
                        )
                    st_records = st_query.all()
                    items_to_process = []
                    for record in st_records:
                        item = {
                            "id": record.id,
                            "dataId": record.data_id,
                            "satelliteId": record.satellite_id,
                            "sensorId": record.sensor_id,
                            "productName": record.product_name,
                            "productType": record.product_type,
                            "targetType": record.target_type,
                            "taskCategory": record.task_category,
                            "metaTaskId": record.meta_task_id,
                            "productDate": record.product_date.isoformat() if record.product_date else None,
                            "centerLatitude": record.center_latitude,
                            "centerLongitude": record.center_longitude,
                            "productId": record.product_id,
                            "dataSize": record.data_size,
                            "lowerLeftLongitude": record.lower_left_longitude,
                            "lowerLeftLatitude": record.lower_left_latitude,
                            "upperLeftLongitude": record.upper_left_longitude,
                            "upperLeftLatitude": record.upper_left_latitude,
                            "upperRightLongitude": record.upper_right_longitude,
                            "upperRightLatitude": record.upper_right_latitude,
                            "lowerRightLongitude": record.lower_right_longitude,
                            "lowerRightLatitude": record.lower_right_latitude,
                            "coordinateSystem": record.coordinate_system,
                            "imageStartDate": record.image_start_date.isoformat() if record.image_start_date else None,
                            "archiveDate": record.archive_date.isoformat() if record.archive_date else None,
                            "favoritesFlag": record.favorites_flag,
                            "recycleFlag": record.recycle_flag,
                            "dataPath": record.data_path,
                            "thumb": record.thumb,
                            "thumbId": record.thumb_id,
                            "browse": record.browse,
                            "browseId": record.browse_id,
                            "deadTime": record.dead_time,
                            "sensitiveFlag": record.sensitive_flag,
                            "dssFlag": record.dss_flag,
                            "idsFlag": record.ids_flag,
                            "taskId": record.task_id,
                            "spatial": process_spatial_field(record.spatial),
                            "downloadCount": record.download_count,
                            "downloadSize": record.download_size,
                            "dataDetail": record.data_detail,
                            "overdueTime": record.overdue_time.isoformat() if record.overdue_time else None,
                            "createDept": record.create_dept,
                            "createBy": record.create_by,
                            "createTime": record.create_time.isoformat() if record.create_time else None,
                            "updateBy": record.update_by,
                            "updateTime": record.update_time.isoformat() if record.update_time else None,
                            "description": record.description,
                            "orderId": record.order_id,
                            "jobId": record.job_id,
                            "countryFlag": record.country_flag,
                            "provinceFlag": record.province_flag,
                            "cityFlag": record.city_flag,
                            "fileName": record.file_name,
                            "dmsStoreFlag": record.dms_store_flag,
                            "imageId": record.image_id,
                            "existFlag": record.exist_flag,
                            "qualityFailedFlag": record.quality_failed_flag,
                            "station": record.station,
                            "targetId": record.target_id,
                            "crossSiteBackup": record.cross_site_backup,
                            "imageMode": record.image_mode,
                            "productLevel": record.product_level,
                            "areaTarget": record.area_target,
                            "targetName": record.target_name,
                            "targetTypeSpecific": record.targetType,
                            "equipmentFacilityInfo": record.equipment_facility_info,
                            "interpreted": record.interpreted,
                            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                            "fileId": record.file_id,
                            "mgrsGrids": record.mgrs_grids,
                            "associationTag": record.associationTag,
                            "batchJobId": record.batch_job_id,
                            "batchJobTime": record.batch_job_time.isoformat() if record.batch_job_time else None,
                            "pkId": record.pk_id,
                            "dataQualityResult": record.data_quality_result,
                            "dataQualityGfxjcResult": record.data_quality_gfxjc_result,
                            "dataQualityRangeResult": record.data_quality_range_result,
                            "dataQualityYzxResult": record.data_quality_yzx_result
                        }
                        items_to_process.append(item)
                    all_items.extend(items_to_process)

        # 固定目标 (DataType 10)
        if 10 in data_types and params.get('id'):
            # ... (code for dataType 10 is complete and correct, leaving as is) ...
            sat_rels = DWD_SATELLITE_REL.query.filter_by(satelliteId=params['id']).all()
            if sat_rels:
                st_data_ids = {rel.dataId for rel in sat_rels if rel.dataId}
                if st_data_ids:
                    st_query = fdl_fixed_target.query.filter(fdl_fixed_target.id.in_(st_data_ids))
                    if params.get('start') and params.get('end'):
                        st_query = st_query.filter(
                            fdl_fixed_target.create_time >= params['start'],
                            fdl_fixed_target.create_time <= params['end']
                        )
                    st_records = st_query.all()
                    items_to_process = []
                    for record in st_records:
                        item = {
                            "id": record.id,
                            "fixedTargetCode": record.fixed_target_code,
                            "fixedTargetName": record.fixed_target_name,
                            "fixedTargetArea": record.fixed_target_area,
                            "fixedVersionId": record.fixed_version_id,
                            "editDate": record.edit_date.isoformat() if record.edit_date else None,
                            "isAvailable": record.is_available,
                            "color": record.color,
                            "remark": record.remark,
                            "attention": record.attention,
                            "source": record.source,
                            "targetAlt": record.target_alt,
                            "targetType": record.target_type,
                            "targetCountry": record.target_country,
                            "targetTopography": record.target_topography,
                            "geom": parse_geometry_field(record.geom),
                            "targetConfigId": record.target_config_id,
                            "createTime": record.create_time.isoformat() if record.create_time else None,
                            "alertNum": record.alert_num,
                            "fixedFunction": record.fixed_function,
                            "fixedProperty": record.fixed_property,
                            "fixedTargetNameAr": record.fixed_target_name_ar,
                            "targetLevel": record.target_level,
                            "targetKnowledge": record.target_knowledge,
                            "imageId": record.image_id,
                            "aliasNameList": record.alias_name_list,
                            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                            "fileId": record.file_id,
                            "mgrsGrids": record.mgrs_grids,
                            "associationTag": record.associationTag,
                            "fixedType": record.fixed_type,
                            "mgrsCoordinate": record.mgrs_coordinate,
                            "thumbPath": record.thumb_path
                        }
                        items_to_process.append(item)
                    all_items.extend(items_to_process)

        # 目标知识 (DataType 11)
        if 11 in data_types and params.get('id'):
            # ... (code for dataType 11 is complete and correct, leaving as is) ...
            sat_rels = DWD_SATELLITE_REL.query.filter_by(satelliteId=params['id']).all()
            if sat_rels:
                st_data_ids = {rel.dataId for rel in sat_rels if rel.dataId}
                if st_data_ids:
                    st_query = fdl_target_knowledge.query.filter(fdl_target_knowledge.id.in_(st_data_ids))
                    if params.get('start') and params.get('end'):
                        st_query = st_query.filter(
                            fdl_target_knowledge.create_time >= params['start'],
                            fdl_target_knowledge.create_time <= params['end']
                        )
                    st_records = st_query.all()
                    items_to_process = []
                    for record in st_records:
                        item = {
                            "id": record.id,
                            "targetModelName": record.target_model_name,
                            "details": record.details,
                            "imgUrl": record.img_url,
                            "attachmentPath": record.attachment_path,
                            "targetModelType": record.target_model_type,
                            "targetModelRank": record.target_model_rank,
                            "boardNo": record.board_no,
                            "createTime": record.create_time.isoformat() if record.create_time else None,
                            "updateTime": record.update_time.isoformat() if record.update_time else None,
                            "length": record.length,
                            "width": record.width,
                            "height": record.height,
                            "aliasNameList": record.alias_name_list,
                            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                            "rootPid": record.root_pid,
                            "rootEnName": record.root_en_name,
                            "secondLevelId": record.second_level_id,
                            "secondEnName": record.second_en_name,
                            "fileId": record.file_id,
                            "associationTag": record.associationTag,
                            "batchJobId": record.batch_job_id,
                            "pkId": record.pk_id,
                            "briefIntroduction": record.brief_introduction,
                            "batchJobTime": record.batch_job_time.isoformat() if record.batch_job_time else None
                        }
                        items_to_process.append(item)
                    all_items.extend(items_to_process)

        # 样本影像 (DataType 12)
        if 12 in data_types and params.get('id'):
            # ... (code for dataType 12 is complete and correct, leaving as is) ...
            sat_rels = DWD_SATELLITE_REL.query.filter_by(satelliteId=params['id']).all()
            if sat_rels:
                st_data_ids = {rel.dataId for rel in sat_rels if rel.dataId}
                if st_data_ids:
                    st_query = ods_rs_target_sample_image.query.filter(
                        ods_rs_target_sample_image.sample_image_id.in_(st_data_ids))
                    if params.get('start') and params.get('end'):
                        st_query = st_query.filter(
                            ods_rs_target_sample_image.create_time >= params['start'],
                            ods_rs_target_sample_image.create_time <= params['end']
                        )
                    st_records = st_query.all()
                    items_to_process = []
                    for record in st_records:
                        item = {
                            "id": record.id,
                            "sampleImageId": record.sample_image_id,
                            "srcImageId": record.src_image_id,
                            "sampleImageRelativeLocation": record.sample_image_relative_location,
                            "imageChannel": record.image_channel,
                            "imageWidth": record.image_width,
                            "imageHeight": record.image_height,
                            "centerX": record.center_x,
                            "centerY": record.center_y,
                            "imageAngle": record.image_angle,
                            "imageGeoWkt": record.image_geo_wkt,
                            "points": record.points,
                            "slicePoints": record.slice_points,
                            "level": record.level,
                            "suitableDirection": record.suitable_direction,
                            "typical": record.typical,
                            "state": record.state,
                            "background": record.background,
                            "tiffSliceDirMap": record.tiff_slice_dir_map,
                            "sampleJson": record.sample_json,
                            "jsonReserved": record.json_reserved,
                            "intReserved": record.int_reserved,
                            "charReserved": record.char_reserved,
                            "auditStatus": record.audit_status,
                            "auditor": record.auditor,
                            "auditTime": record.audit_time.isoformat() if record.audit_time else None,
                            "auditFailReason": record.audit_fail_reason,
                            "createTime": record.create_time.isoformat() if record.create_time else None,
                            "createUserId": record.create_user_id,
                            "lastModifyTime": record.last_modifytime.isoformat() if record.last_modifytime else None,
                            "lastModifyUserId": record.last_modify_user_id,
                            "targetLevelId": record.target_level_id,
                            "isDelete": record.is_delete,
                            "taskId": record.task_id,
                            "imageLabel": record.image_label,
                            "factorLabel": record.factor_label,
                            "historicalSamples": record.historical_samples,
                            "azimuthAngle": record.azimuth_angle,
                            "incidentAngle": record.incident_angle,
                            "levelFirst": record.level_first,
                            "levelSecond": record.level_second,
                            "levelThird": record.level_third,
                            "levelFourth": record.level_fourth,
                            "levelFifth": record.level_fifth,
                            "levelAll": record.level_all,
                            "imagePhysicalHeight": record.image_physical_height,
                            "imagePhysicalWidth": record.image_physical_width,
                            "movementSpeed": record.movement_speed,
                            "movementDirection": record.movement_direction,
                            "workingCondition": record.working_condition,
                            "imageState": record.image_state,
                            "opticalCamouflage": record.optical_camouflage,
                            "coveringSituation": record.covering_situation,
                            "infraredCamouflage": record.infrared_camouflage,
                            "sarCamouflage": record.sar_camouflage,
                            "hyperSpectralCamouflage": record.hyper_spectral_camouflage,
                            "atmosphericAttenuation": record.atmospheric_attenuation,
                            "smokeType": record.smoke_type,
                            "terrestrialEnvironment": record.terrestrial_environment,
                            "objectName": record.object_name,
                            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                            "mgrsGrids": record.mgrs_grids,
                            "associationTag": record.associationTag,
                            "batchJobId": record.batch_job_id,
                            "batchJobTime": record.batch_job_time.isoformat() if record.batch_job_time else None,
                            "pkId": record.pk_id
                        }
                        items_to_process.append(item)
                    all_items.extend(items_to_process)

        # 区域目标 (DataType 16)
        if 16 in data_types and params.get('id'):
            sat_rels = DWD_SATELLITE_REL.query.filter_by(satelliteId=params['id']).all()
            if sat_rels:
                st_data_ids = {rel.dataId for rel in sat_rels if rel.dataId}
                if st_data_ids:
                    st_query = FDL_AREA_TARGET.query.filter(FDL_AREA_TARGET.id.in_(st_data_ids))
                    if params.get('start') and params.get('end'):
                        st_query = st_query.filter(
                            FDL_AREA_TARGET.create_time >= params['start'],
                            FDL_AREA_TARGET.create_time <= params['end']
                        )
                    st_records = st_query.all()
                    items_to_process = []
                    for record in st_records:
                        item = {
                            "id": record.id,
                            "areaCode": record.area_code,
                            "areaName": record.area_name,
                            "areaType": record.area_type,
                            "areaVersionId": record.area_version_id,
                            "editDate": record.edit_date.isoformat() if record.edit_date else None,
                            "isAvailable": record.is_available,
                            "sectorArea": float(record.sector_area) if record.sector_area is not None else None,
                            "remark": record.remark,
                            "attention": record.attention,
                            "source": record.source,
                            "color": record.color,
                            "region": record.region,
                            "createTime": record.create_time.isoformat() if record.create_time else None,
                            "geom": parse_geometry_field(record.geom),
                            "alertNum": record.alert_num,
                            "areaAlias": record.area_alias,
                            "areaAliasList": record.area_alias_list,
                            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                            "fileId": record.file_id,
                            "mgrsGrids": record.mgrs_grids,
                            "associationTag": record.associationTag,
                            "dqmUpdateTask": record.dqm_update_task
                        }
                        items_to_process.append(item)
                    all_items.extend(items_to_process)

        # Final Pagination
        control_params = params.get('control', {})
        # 兼容 pageNo 和 page 两种参数名，优先使用 pageNo
        page = control_params.get('pageNo', control_params.get('page', 1))
        page_size = control_params.get('pageSize', 5)

        total_count = len(all_items)
        # 优化索引计算，避免 end_index 越界（语义更清晰）
        start_index = (page - 1) * page_size
        paginated_items = all_items[start_index: start_index + page_size]

        return jsonify({
            "data": {
                "items": paginated_items,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        })

    except Exception as e:
        print(f"卫星关联ID查询内部错误: {e}")
        print(traceback.format_exc())
        return jsonify({"code": 500, "message": "Internal Server Error"}), 500

@ar_bp.route('/resources-id-association', methods=['POST'])
def query_resources_id_association():
    """根据目标ID进行关联查询并进行时间过滤筛选"""
    request_schema = TargetAssociationRequestSchema()
    try:
        params = request_schema.load(request.get_json())

    except ValidationError as err:
        return jsonify({"code": 400, "message": "参数校验失败", "errors": err.messages}), 400
    except Exception:
        return jsonify({"code": 400, "message": "请求体必须是JSON格式"}), 400

    try:
        data_types = params.get('dataType', [1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13])
        filter_params = params.get('filter', {})

        # if 'id' in params and params['id']:
        #     params['targetId'] = params['id']
        # 统一将 id / targetId 转换为字符串
        if 'id' in params and params['id'] is not None:
            params['id'] = str(params['id'])
        current_data_type = params.get('currentDataType')
        all_items = []

        # 观测需求（采集单）数据（DataType 2）
        if 2 in data_types and params.get('id'):

            # 1️⃣ 根据 id 查询卫星关联表（DWD_RESOURCES_REL）
            sat_rels = DWD_RESOURCES_REL.query.filter_by(
                reStationId=params['id']
            ).all()

            if sat_rels:
                # 提取 DataID（或 task_id，根据你的实际字段）
                # 我这里按你说的，用 data_id
                cf_data_ids = {rel.dataId for rel in sat_rels if rel.dataId}

                if cf_data_ids:
                    # 2️⃣ 查询 ODS_MSG_CF
                    cf_query = ODS_MSG_CF.query.filter(
                        ODS_MSG_CF.orderId.in_(cf_data_ids)
                    )

                    # ---- 首层过滤：start/end ----
                    if params.get('start') and params.get('end'):
                        cf_query = cf_query.filter(
                            ODS_MSG_CF.gatherStartTime >= params['start'],
                            ODS_MSG_CF.gatherStartTime <= params['end']
                        )

                    cf_records = cf_query.all()

                    # 3️⃣ 组装 items
                    items_to_process = []
                    for record in cf_records:
                        item = {
                            "id": record.id,
                            "messageId": record.message_id,
                            "messageType": record.message_type,
                            "originator": record.originator,
                            "recipient": record.recipient,
                            "messageCreateTime": record.message_create_time,
                            "orderId": record.orderId,
                            "orderName": record.orderName,
                            "operatorName": record.operatorName,
                            "userName": record.userName,
                            "satelliteId": record.satelliteId,
                            "cameraId": record.cameraId,
                            "orderLevel": record.orderLevel,
                            "orderPriority": record.orderPriority,
                            "acquisitionType": record.acquisitionType,
                            "imageMode": record.imageMode,
                            "observationNo": record.observationNo,
                            "gatherStartTime": record.gatherStartTime,
                            "gatherEndTime": record.gatherEndTime,
                            "maxAverageCloud": record.maxAverageCloud,
                            "satPassType": record.satPassType,
                            "isQuickProcess": record.isQuickProcess,
                            "allowMerge": record.allowMerge,
                            "targetCount": record.targetCount,
                            "maxRollAngle": float(record.maxRollAngle) if record.maxRollAngle is not None else None,
                            "maxPitchAngle": float(record.maxPitchAngle) if record.maxPitchAngle is not None else None,
                            "combineAngle": float(record.combineAngle) if record.combineAngle is not None else None,
                            "overlapRate": record.overlapRate,
                            "targetId": record.targetId,
                            "targetName": record.targetName,
                            "areaLeftUpLon": record.areaLeftUpLon,
                            "areaLeftUpLat": record.areaLeftUpLat,
                            "areaRightDownLon": record.areaRightDownLon,
                            "areaRightDownLat": record.areaRightDownLat,
                            "centerLon": record.centerLon,
                            "centerLat": record.centerLat,
                            "length": record.length,
                            "forwardPitchAngle": record.forwardPitchAngle,
                            "centerPitchAngle": record.centerPitchAngle,
                            "backPitchAngle": record.backPitchAngle,
                            "alongTrackLength": record.alongTrackLength,
                            "centerModeArea": record.centerModeArea,
                            "arrayAlgorithm": record.arrayAlgorithm,
                            "framePerSecond": record.framePerSecond,
                            "arrayExpoTime": record.arrayExpoTime,
                            "azSidelobeSup": record.azSidelobeSup,
                            "ambguitySup": record.ambguitySup,
                            "multiLook": record.multiLook,
                            "speckleSup": record.speckleSup,
                            "videoProductResolution": record.videoProductResolution,
                            "productLevel": record.productLevel,
                            "earthModel": record.earthModel,
                            "mapProjection": record.mapProjection,
                            "resampleTechnique": record.resampleTechnique,
                            "productType": record.productType,
                            "sceneCount": record.sceneCount,
                            "pgProductFormat": record.pgProductFormat,
                            "taskType": record.taskType,
                            "isAuto": record.isAuto,
                            "productName": record.productName,
                            "sectorName": record.sectorName,
                            "cloudCoverage": record.cloudCoverage,
                            "overlapDegree": record.overlapDegree,
                            "overlapGProductAm": record.overlapGProductAm,
                            "status": record.status,
                            "reason": record.reason,
                            "dataQualityResult": record.data_quality_result,
                            "insertTime": record.insertTime.isoformat() if record.insertTime else None,
                            "mgrsGrids": record.mgrsGrids,
                            "associationTag": record.associationTag,
                            "dqmUpdateTask": record.dqm_update_task,
                            "dataQualityRangeResult": record.data_quality_range_result
                        }
                        items_to_process.append(item)

                    # ---- 二次过滤：Date_ ----
                    date_filter = filter_params.get("Date_")
                    if isinstance(date_filter, list) and len(date_filter) == 2:
                        try:
                            s = datetime.fromisoformat(date_filter[0])
                            e = datetime.fromisoformat(date_filter[1])
                            items_to_process = [
                                x for x in items_to_process
                                if
                                x.get("messageCreateTime") and s <= datetime.fromisoformat(x["messageCreateTime"]) <= e
                            ]
                        except:
                            pass

                    # 加入最终结果
                    all_items.extend(items_to_process)

        if 3 in data_types and params.get('id'):
            print("****************** dataType 3 *****************")

            # 1️⃣ 根据 id 查询卫星/任务关联表
            sat_rels = DWD_RESOURCES_REL.query.filter_by(
                reStationId=params['id']
            ).all()

            if sat_rels:  # ✅ 这里用 sat_rels
                st_data_ids = {rel.dataId for rel in sat_rels if rel.dataId}

                if st_data_ids:
                    # 2️⃣ 查询 ODS_MSG_ST_PLAN
                    st_query = ODS_MSG_ST_PLAN.query.filter(
                        ODS_MSG_ST_PLAN.taskId.in_(st_data_ids)
                    )

                    # ---- 首层过滤：start/end ----
                    if params.get('start') and params.get('end'):
                        st_query = st_query.filter(
                            ODS_MSG_ST_PLAN.captureStartTime >= params['start'],
                            ODS_MSG_ST_PLAN.captureEndTime <= params['end']
                        )

                    st_records = st_query.all()

                    # 3️⃣ 组装 items
                    items_to_process = []
                    for record in st_records:
                        item = {
                            "id": record.id,
                            "taskId": record.taskId,
                            "messageId": record.messageId,
                            "messageType": record.messageType,
                            "originator": record.originator,
                            "recipient": record.recipient,
                            "messageCreateTime": record.messageCreateTime,
                            "orderId": record.orderId,
                            "stationStatus": record.stationStatus,
                            "operatorName": record.operatorName,
                            "isRanging": record.isRanging,
                            "rangingStartTime": record.rangingStartTime,
                            "rangingEndTime": record.rangingEndTime,
                            "captureStartTime": record.captureStartTime,
                            "captureEndTime": record.captureEndTime,
                            "startReceiveTime": record.startReceiveTime,
                            "endReceiveTime": record.endReceiveTime,
                            "tmStartReceiveTime": record.tmStartReceiveTime,
                            "tmEndReceiveTime": record.tmEndReceiveTime,
                            "tcStartReceiveTime": record.tcStartReceiveTime,
                            "tcEndReceiveTime": record.tcEndReceiveTime,
                            "satelliteId": record.satelliteId,
                            "stationId": record.stationId,
                            "channelNum": record.channelNum,
                            "orbitId": record.orbitId,
                            "translateMode": record.translateMode,
                            "reason": record.reason,
                            "cancel": record.cancel,
                            "insertTime": record.insertTime.isoformat() if record.insertTime else None,
                            "associationTag": record.associationTag,
                            "dqmUpdateTask": record.dqm_update_task,
                            "dataQualityRangeResult": record.data_quality_range_result,
                            "dataQualityNullResult": record.data_quality_null_result

                        }
                        items_to_process.append(item)

                    # ---- 二次过滤：Date_ ----
                    date_filter = filter_params.get("Date_")
                    if isinstance(date_filter, list) and len(date_filter) == 2:
                        try:
                            s = datetime.fromisoformat(date_filter[0])
                            e = datetime.fromisoformat(date_filter[1])
                            items_to_process = [
                                x for x in items_to_process
                                if x.get("captureStartTime") and s <= datetime.fromisoformat(x["captureStartTime"]) <= e
                            ]
                        except (ValueError, TypeError):
                            pass

                    # 加入最终结果
                    all_items.extend(items_to_process)

        if 4 in data_types and params.get('id'):
            print("****************** dataType 3 *****************")

            # 1️⃣ 根据 id 查询卫星/任务关联表
            sat_rels = DWD_RESOURCES_REL.query.filter_by(
                reStationId=params['id']
            ).all()

            if sat_rels:  # ✅ 这里用 sat_rels
                st_data_ids = {rel.dataId for rel in sat_rels if rel.dataId}

                if st_data_ids:
                    # 2️⃣ 查询 ODS_MSG_SL_PLAN
                    st_query = ODS_MSG_SL_PLAN.query.filter(
                        ODS_MSG_SL_PLAN.plan_id.in_(st_data_ids)
                    )

                    # ---- 首层过滤：start/end ----
                    if params.get('start') and params.get('end'):
                        st_query = st_query.filter(
                            ODS_MSG_SL_PLAN.image_start_time >= params['start'],
                            ODS_MSG_SL_PLAN.image_start_time <= params['end']
                        )
                    st_records = st_query.all()

                    # 3️⃣ 组装 items
                    items_to_process = []
                    for record in st_records:
                        item = {
                            "id": record.id,
                            "planId": record.plan_id,
                            "messageId": record.message_id,
                            "messageType": record.message_type,
                            "originator": record.originator,
                            "recipient": record.recipient,
                            "messageCreateTime": record.message_create_time,
                            "taskId": record.task_id,
                            "satelliteId": record.satellite_id,
                            "planStartTime": record.plan_start_time,
                            "planEndTime": record.plan_end_time,
                            "earliestSatTaskUpdateTime": record.earliest_sat_task_update_time,
                            "latestSatTaskUpdateTime": record.latest_sat_task_update_time,
                            "isUrgentTask": record.is_urgent_task,
                            "planningMode": record.planning_mode,
                            "urgentTaskDeleteStartTime": record.urgent_task_delete_start_time,
                            "urgentTaskDeleteEndTime": record.urgent_task_delete_end_time,
                            "planCount": record.plan_count,
                            "tmtcStationId": record.tmtc_station_id,
                            "dataTransStationId": record.data_trans_station_id,
                            "workMode": record.work_mode,
                            "targetType": record.target_type,
                            "acquisitionProperty": record.acquisition_property,
                            "dataTransProperty": record.data_trans_property,
                            "orbitId": record.orbit_id,
                            "cameraId": record.camera_id,
                            "metaTaskId": record.meta_task_id,
                            "orderId": record.order_id,
                            "targetId": record.target_id,
                            "targetName": record.target_name,
                            "surfaceReflectance": record.surface_reflectance,
                            "imageStartTime": record.image_start_time,
                            "imageEndTime": record.image_end_time,
                            "imageMiddleTime": record.image_middle_time,
                            "storageFileId": record.storage_file_id,
                            "storageDeleteId": record.storage_delete_id,
                            "parameterId": record.parameter_id,
                            "storageReplayFileId": record.storage_replay_file_id,
                            "transmissionAntennaId": record.transmission_antenna_id,
                            "stationId": record.station_id,
                            "stationCoord": record.station_coord,
                            "dataTransType": record.data_trans_type,
                            "transStartTime": record.trans_start_time,
                            "transEndTime": record.trans_end_time,
                            "frameRate": record.frame_rate,
                            "arrayExpoTime": record.array_expo_time,
                            "isAutoSet": record.is_auto_set,
                            "algorithmSwitch": record.algorithm_switch,
                            "filterLevel": record.filter_level,
                            "gainP": record.gain_p,
                            "gainB1": record.gain_b1,
                            "gainB2": record.gain_b2,
                            "gainB3": record.gain_b3,
                            "gainB4": record.gain_b4,
                            "tdiP": record.tdi_p,
                            "tdiB1": record.tdi_b1,
                            "tdiB2": record.tdi_b2,
                            "tdiB3": record.tdi_b3,
                            "tdiB4": record.tdi_b4,
                            "ck11P": record.ck11_p,
                            "cb11P": record.cb11_p,
                            "ck11B1": record.ck11_b1,
                            "cb11B1": record.cb11_b1,
                            "ck11B2": record.ck11_b2,
                            "cb11B2": record.cb11_b2,
                            "ck11B3": record.ck11_b3,
                            "cb11B3": record.cb11_b3,
                            "ck11B4": record.ck11_b4,
                            "cb11B4": record.cb11_b4,
                            "integrationTime": record.integration_time,
                            "stripNum": record.strip_num,
                            "reason": record.reason,
                            "cancel": record.cancel,
                            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                            "taskDataBlock": record.task_data_block,
                            "mgrsGrids": record.mgrs_grids,
                            "associationTag": record.associationTag,
                            "dqmUpdateTask": record.dqm_update_task,
                            "dataQualityNullResult": record.data_quality_null_result
                        }
                        items_to_process.append(item)
                    # ---- 二次过滤：Date_ ----
                    date_filter = filter_params.get("Date_")
                    if isinstance(date_filter, list) and len(date_filter) == 2:
                        try:
                            s = datetime.fromisoformat(date_filter[0])
                            e = datetime.fromisoformat(date_filter[1])
                            items_to_process = [
                                x for x in items_to_process
                                if x.get("captureStartTime") and s <= datetime.fromisoformat(x["captureStartTime"]) <= e
                            ]
                        except (ValueError, TypeError):
                            pass

                    # 加入最终结果
                    all_items.extend(items_to_process)

        if 7 in data_types and params.get('id'):
            print("****************** dataType 3 *****************")

            # 1️⃣ 根据 id 查询卫星/任务关联表
            sat_rels = DWD_RESOURCES_REL.query.filter_by(
                reStationId=params['id']
            ).all()

            if sat_rels:  # ✅ 这里用 sat_rels
                st_data_ids = {rel.dataId for rel in sat_rels if rel.dataId}

                if st_data_ids:
                    # 2️⃣ 查询 FDL_EO_Image
                    st_query = FDL_EO_Image.query.filter(
                        FDL_EO_Image.data_id.in_(st_data_ids)
                    )

                    # ---- 首层过滤：start/end ----
                    if params.get('start') and params.get('end'):
                        st_query = st_query.filter(
                            FDL_EO_Image.image_start_date >= params['start'],
                            FDL_EO_Image.image_start_date <= params['end']
                        )
                    st_records = st_query.all()

                    # 3️⃣ 组装 items
                    items_to_process = []
                    for record in st_records:
                        item = {
                            "id": record.id,
                            "dataId": record.data_id,
                            "satelliteId": record.satellite_id,
                            "sensorId": record.sensor_id,
                            "productLevel": record.product_level,
                            "productType": record.product_type,
                            "imageStartDate": record.image_start_date.isoformat() if record.image_start_date else None,
                            "imageEndDate": record.image_end_date.isoformat() if record.image_end_date else None,
                            "recStationId": record.rec_station_id,
                            "orbitId": record.orbit_id,
                            "obsPlanId": record.obs_plan_id,
                            "imageQuality": record.image_quality,
                            "imageMode": record.image_mode,
                            "rollAngle": float(record.roll_angle) if record.roll_angle is not None else None,
                            "pitchAngle": float(record.pitch_angle) if record.pitch_angle is not None else None,
                            "yawAngle": float(record.yaw_angle) if record.yaw_angle is not None else None,
                            "sceneId": record.scene_id,
                            "productDate": record.product_date.isoformat() if record.product_date else None,
                            "productId": record.product_id,
                            "dataSize": record.data_size,
                            "archiveDate": record.archive_date.isoformat() if record.archive_date else None,
                            "sunElevation": float(record.sun_elevation) if record.sun_elevation is not None else None,
                            "sunAzimuth": float(record.sun_azimuth) if record.sun_azimuth is not None else None,
                            "fileName": record.file_name,
                            "cloudPercent": float(record.cloud_percent) if record.cloud_percent is not None else None,
                            "favoritesFlag": record.favorites_flag,
                            "recycleFlag": record.recycle_flag,
                            "dataPath": record.data_path,
                            "thumb": record.thumb,
                            "thumbId": record.thumb_id,
                            "deadTime": record.dead_time,
                            "sensitiveFlag": record.sensitive_flag,
                            "dssFlag": record.dss_flag,
                            "idsFlag": record.ids_flag,
                            "taskId": record.task_id,
                            "downloadCount": record.download_count,
                            "downloadSize": record.download_size,
                            "browse": record.browse,
                            "browseId": record.browse_id,
                            "dataDetail": record.data_detail,
                            "createDept": record.create_dept,
                            "createBy": record.create_by,
                            "createTime": record.create_time.isoformat() if record.create_time else None,
                            "updateBy": record.update_by,
                            "updateTime": record.update_time.isoformat() if record.update_time else None,
                            "fusionMethod": record.fusion_method,
                            "earthModel": record.earth_model,
                            "pixelSpacing": record.pixel_spacing,
                            "qualityProcessingTime": record.quality_processing_time.isoformat() if record.quality_processing_time else None,
                            "stdDxy": record.std_dxy,
                            "ce90Dxy": record.ce90_dxy,
                            "avgDxy": record.avg_dxy,
                            "colorDiffFlag": record.color_diff_flag,
                            "colorDiffNums": record.color_diff_nums,
                            "colorQualityGrade": record.color_quality_grade,
                            "dataLoseFlag": record.data_lose_flag,
                            "dataLoseNums": record.data_lose_nums,
                            "dataQualityGrade": record.data_quality_grade,
                            "saturationOverflowFlag": record.saturation_overflow_flag,
                            "saturationOverflowNums": record.saturation_overflow_nums,
                            "saturationQualityGrade": record.saturation_quality_grade,
                            "avgMtfH": record.avg_mtf_h,
                            "avgMtfV": record.avg_mtf_v,
                            "avgSnr": record.avg_snr,
                            "qualityDetail": record.quality_detail,
                            "sarDetail": record.sar_detail,
                            "centerLatitude": record.center_latitude,
                            "centerLongitude": record.center_longitude,
                            "upperLeftLongitude": record.upper_left_longitude,
                            "upperLeftLatitude": record.upper_left_latitude,
                            "upperRightLongitude": record.upper_right_longitude,
                            "upperRightLatitude": record.upper_right_latitude,
                            "lowerRightLongitude": record.lower_right_longitude,
                            "lowerRightLatitude": record.lower_right_latitude,
                            "lowerLeftLongitude": record.lower_left_longitude,
                            "lowerLeftLatitude": record.lower_left_latitude,
                            "segmentId": record.segment_id,
                            "orderId": record.order_id,
                            "jobId": record.job_id,
                            "countryFlag": record.country_flag,
                            "provinceFlag": record.province_flag,
                            "cityFlag": record.city_flag,
                            "scenePath": record.scene_path,
                            "sceneRow": record.scene_row,
                            "l0DataId": record.l0_data_id,
                            "rawDataId": record.raw_data_id,
                            "dmsStoreFlag": record.dms_store_flag,
                            "existFlag": record.exist_flag,
                            "areaTarget": record.area_target,
                            "targetName": record.target_name,
                            "isProcessed": record.isProcessed,
                            "geTerrainType": record.geTerrainType,
                            "geLandCover": record.geLandCover,
                            "geNaturalGeoEntities": record.geNaturalGeoEntities,
                            "kaAreaCategory": record.kaAreaCategory,
                            "targetType": record.targetType,
                            "kafcFacilityCategory": record.kafcFacilityCategory,
                            "targetsState": record.targetsState,
                            "targetsPosition": record.targetsPosition,
                            "description": record.description,
                            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                            "fileId": record.file_id,
                            "mgrsGrids": record.mgrs_grids,
                            "outpuPath": record.outpuPath,
                            "interpreted": record.interpreted,
                            "associationTag": record.associationTag,
                            "batchJobId": record.batch_job_id,
                            "batchJobTime": record.batch_job_time.isoformat() if record.batch_job_time else None,
                            "parseSourceType": record.parse_source_type,
                            "dataQualityResult": record.data_quality_result,
                            "pkId": record.pk_id,
                            "dqmUpdateTask": record.dqm_update_task,
                            "dataQualityGfxjcResult": record.data_quality_gfxjc_result,
                            "dataQualityRangeResult": record.data_quality_range_result,
                            "dataQualityNullResult": record.data_quality_null_result,
                            "dataQualityYzxResult": record.data_quality_yzx_result,
                            "station": record.station,
                            "targetId": record.target_id,
                            "crossSiteBackup": record.cross_site_backup,
                            "qualityFailedFlag": record.quality_failed_flag,
                            "sceneCount": record.scene_count,
                            "scenePathBias": record.scene_path_bias,
                            "sceneRowBias": record.scene_row_bias,
                            "spatial": process_spatial_field(record.spatial)
                        }

                        items_to_process.append(item)
                    # ---- 二次过滤：Date_ ----
                    date_filter = filter_params.get("Date_")
                    if isinstance(date_filter, list) and len(date_filter) == 2:
                        try:
                            s = datetime.fromisoformat(date_filter[0])
                            e = datetime.fromisoformat(date_filter[1])
                            items_to_process = [
                                x for x in items_to_process
                                if x.get("image_start_date") and s <= datetime.fromisoformat(x["image_start_date"]) <= e
                            ]
                        except (ValueError, TypeError):
                            pass

                    # 加入最终结果
                    all_items.extend(items_to_process)

        if 10 in data_types and params.get('id'):
            print("****************** dataType 3 *****************")

            # 1️⃣ 根据 id 查询卫星/任务关联表
            sat_rels = DWD_RESOURCES_REL.query.filter_by(
                reStationId=params['id']
            ).all()

            if sat_rels:  # ✅ 这里用 sat_rels
                st_data_ids = {rel.dataId for rel in sat_rels if rel.dataId}

                if st_data_ids:
                    # 2️⃣ 查询 fdl_fixed_target
                    st_query = fdl_fixed_target.query.filter(
                        fdl_fixed_target.id.in_(st_data_ids)
                    )

                    # ---- 首层过滤：start/end ----
                    if params.get('start') and params.get('end'):
                        st_query = st_query.filter(
                            fdl_fixed_target.create_time >= params['start'],
                            fdl_fixed_target.create_time <= params['end']
                        )
                    st_records = st_query.all()

                    # 3️⃣ 组装 items
                    items_to_process = []
                    for record in st_records:
                        item = {
                            "id": record.id,
                            "fixedTargetCode": record.fixed_target_code,
                            "fixedTargetName": record.fixed_target_name,
                            "fixedTargetArea": record.fixed_target_area,
                            "fixedVersionId": record.fixed_version_id,
                            "editDate": record.edit_date.isoformat() if record.edit_date else None,
                            "isAvailable": record.is_available,
                            "color": record.color,
                            "remark": record.remark,
                            "attention": record.attention,
                            "source": record.source,
                            "targetAlt": record.target_alt,
                            "targetType": record.target_type,
                            "targetCountry": record.target_country,
                            "targetTopography": record.target_topography,
                            "geom": parse_geometry_field(record.geom),
                            "targetConfigId": record.target_config_id,
                            "createTime": record.create_time.isoformat() if record.create_time else None,
                            "alertNum": record.alert_num,
                            "fixedFunction": record.fixed_function,
                            "fixedProperty": record.fixed_property,
                            "fixedTargetNameAr": record.fixed_target_name_ar,
                            "targetLevel": record.target_level,
                            "targetKnowledge": record.target_knowledge,
                            "imageId": record.image_id,
                            "aliasNameList": record.alias_name_list,
                            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                            "fileId": record.file_id,
                            "mgrsGrids": record.mgrs_grids,
                            "associationTag": record.associationTag,
                            "fixedType": record.fixed_type,
                            "mgrsCoordinate": record.mgrs_coordinate,
                            "thumbPath": record.thumb_path
                        }
                        items_to_process.append(item)
                    # ---- 二次过滤：Date_ ----
                    date_filter = filter_params.get("Date_")
                    if isinstance(date_filter, list) and len(date_filter) == 2:
                        try:
                            s = datetime.fromisoformat(date_filter[0])
                            e = datetime.fromisoformat(date_filter[1])
                            items_to_process = [
                                x for x in items_to_process
                                if x.get("captureStartTime") and s <= datetime.fromisoformat(x["captureStartTime"]) <= e
                            ]
                        except (ValueError, TypeError):
                            pass

                    # 加入最终结果
                    all_items.extend(items_to_process)


        if 12 in data_types and params.get('id'):
            print("****************** dataType 3 *****************")

            # 1️⃣ 根据 id 查询卫星/任务关联表
            sat_rels = DWD_RESOURCES_REL.query.filter_by(
                reStationId=params['id']
            ).all()

            if sat_rels:  # ✅ 这里用 sat_rels
                st_data_ids = {rel.dataId for rel in sat_rels if rel.dataId}

                if st_data_ids:
                    # 2️⃣ 查询 ods_rs_target_sample_image
                    st_query = ods_rs_target_sample_image.query.filter(
                        ods_rs_target_sample_image.sample_image_id.in_(st_data_ids)
                    )

                    # ---- 首层过滤：start/end ----
                    if params.get('start') and params.get('end'):
                        st_query = st_query.filter(
                            ods_rs_target_sample_image.create_time >= params['start'],
                            ods_rs_target_sample_image.create_time <= params['end']
                        )
                    st_records = st_query.all()

                    # 3️⃣ 组装 items
                    items_to_process = []
                    for record in st_records:
                        item = {
                             "id": record.id,
                            "sampleImageId": record.sample_image_id,
                            "srcImageId": record.src_image_id,
                            "sampleImageRelativeLocation": record.sample_image_relative_location,
                            "imageChannel": record.image_channel,
                            "imageWidth": record.image_width,
                            "imageHeight": record.image_height,
                            "centerX": record.center_x,
                            "centerY": record.center_y,
                            "imageAngle": record.image_angle,
                            "imageGeoWkt": record.image_geo_wkt,
                            "points": record.points,
                            "slicePoints": record.slice_points,
                            "level": record.level,
                            "suitableDirection": record.suitable_direction,
                            "typical": record.typical,
                            "state": record.state,
                            "background": record.background,
                            "tiffSliceDirMap": record.tiff_slice_dir_map,
                            "sampleJson": record.sample_json,
                            "jsonReserved": record.json_reserved,
                            "intReserved": record.int_reserved,
                            "charReserved": record.char_reserved,
                            "auditStatus": record.audit_status,
                            "auditor": record.auditor,
                            "auditTime": record.audit_time.isoformat() if record.audit_time else None,
                            "auditFailReason": record.audit_fail_reason,
                            "createTime": record.create_time.isoformat() if record.create_time else None,
                            "createUserId": record.create_user_id,
                            "lastModifyTime": record.last_modifytime.isoformat() if record.last_modifytime else None,
                            "lastModifyUserId": record.last_modify_user_id,
                            "targetLevelId": record.target_level_id,
                            "isDelete": record.is_delete,
                            "taskId": record.task_id,
                            "imageLabel": record.image_label,
                            "factorLabel": record.factor_label,
                            "historicalSamples": record.historical_samples,
                            "azimuthAngle": record.azimuth_angle,
                            "incidentAngle": record.incident_angle,
                            "levelFirst": record.level_first,
                            "levelSecond": record.level_second,
                            "levelThird": record.level_third,
                            "levelFourth": record.level_fourth,
                            "levelFifth": record.level_fifth,
                            "levelAll": record.level_all,
                            "imagePhysicalHeight": record.image_physical_height,
                            "imagePhysicalWidth": record.image_physical_width,
                            "movementSpeed": record.movement_speed,
                            "movementDirection": record.movement_direction,
                            "workingCondition": record.working_condition,
                            "imageState": record.image_state,
                            "opticalCamouflage": record.optical_camouflage,
                            "coveringSituation": record.covering_situation,
                            "infraredCamouflage": record.infrared_camouflage,
                            "sarCamouflage": record.sar_camouflage,
                            "hyperSpectralCamouflage": record.hyper_spectral_camouflage,
                            "atmosphericAttenuation": record.atmospheric_attenuation,
                            "smokeType": record.smoke_type,
                            "terrestrialEnvironment": record.terrestrial_environment,
                            "objectName": record.object_name,
                            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                            "mgrsGrids": record.mgrs_grids,
                            "associationTag": record.associationTag,
                            "batchJobId": record.batch_job_id,
                            "batchJobTime": record.batch_job_time.isoformat() if record.batch_job_time else None,
                            "pkId": record.pk_id
                        }
                        items_to_process.append(item)
                    # ---- 二次过滤：Date_ ----
                    date_filter = filter_params.get("Date_")
                    if isinstance(date_filter, list) and len(date_filter) == 2:
                        try:
                            s = datetime.fromisoformat(date_filter[0])
                            e = datetime.fromisoformat(date_filter[1])
                            items_to_process = [
                                x for x in items_to_process
                                if x.get("create_time") and s <= datetime.fromisoformat(x["create_time"]) <= e
                            ]
                        except (ValueError, TypeError):
                            pass

                    # 加入最终结果
                    all_items.extend(items_to_process)

        if (8 in data_types or 9 in data_types) and params.get('id'):
            print(2222222)
            print("****************** dataType 8,9 *****************")

            # 1️⃣ 根据 id 查询卫星/任务关联表
            sat_rels = DWD_RESOURCES_REL.query.filter_by(
                reStationId=params['id']
            ).all()

            if sat_rels:  # ✅ 这里用 sat_rels
                st_data_ids = {rel.dataId for rel in sat_rels if rel.dataId}

                if st_data_ids:
                    # 2️⃣ 查询 fdl_product_information
                    st_query = fdl_product_information.query.filter(
                        fdl_product_information.data_id.in_(st_data_ids)
                    )

                    # ---- 首层过滤：start/end ----
                    if params.get('start') and params.get('end'):
                        st_query = st_query.filter(
                            fdl_product_information.create_time >= params['start'],
                            fdl_product_information.create_time <= params['end']
                        )
                    st_records = st_query.all()

                    # 3️⃣ 组装 items
                    items_to_process = []
                    for record in st_records:
                        item = {
                            "id": record.id,
                            "dataId": record.data_id,
                            "satelliteId": record.satellite_id,
                            "sensorId": record.sensor_id,
                            "productName": record.product_name,
                            "productType": record.product_type,
                            "targetType": record.target_type,
                            "taskCategory": record.task_category,
                            "metaTaskId": record.meta_task_id,
                            "productDate": record.product_date.isoformat() if record.product_date else None,
                            "centerLatitude": record.center_latitude,
                            "centerLongitude": record.center_longitude,
                            "productId": record.product_id,
                            "dataSize": record.data_size,
                            "lowerLeftLongitude": record.lower_left_longitude,
                            "lowerLeftLatitude": record.lower_left_latitude,
                            "upperLeftLongitude": record.upper_left_longitude,
                            "upperLeftLatitude": record.upper_left_latitude,
                            "upperRightLongitude": record.upper_right_longitude,
                            "upperRightLatitude": record.upper_right_latitude,
                            "lowerRightLongitude": record.lower_right_longitude,
                            "lowerRightLatitude": record.lower_right_latitude,
                            "coordinateSystem": record.coordinate_system,
                            "imageStartDate": record.image_start_date.isoformat() if record.image_start_date else None,
                            "archiveDate": record.archive_date.isoformat() if record.archive_date else None,
                            "favoritesFlag": record.favorites_flag,
                            "recycleFlag": record.recycle_flag,
                            "dataPath": record.data_path,
                            "thumb": record.thumb,
                            "thumbId": record.thumb_id,
                            "browse": record.browse,
                            "browseId": record.browse_id,
                            "deadTime": record.dead_time,
                            "sensitiveFlag": record.sensitive_flag,
                            "dssFlag": record.dss_flag,
                            "idsFlag": record.ids_flag,
                            "taskId": record.task_id,
                            "spatial": process_spatial_field(record.spatial),
                            "downloadCount": record.download_count,
                            "downloadSize": record.download_size,
                            "dataDetail": record.data_detail,
                            "overdueTime": record.overdue_time.isoformat() if record.overdue_time else None,
                            "createDept": record.create_dept,
                            "createBy": record.create_by,
                            "createTime": record.create_time.isoformat() if record.create_time else None,
                            "updateBy": record.update_by,
                            "updateTime": record.update_time.isoformat() if record.update_time else None,
                            "description": record.description,
                            "orderId": record.order_id,
                            "jobId": record.job_id,
                            "countryFlag": record.country_flag,
                            "provinceFlag": record.province_flag,
                            "cityFlag": record.city_flag,
                            "fileName": record.file_name,
                            "dmsStoreFlag": record.dms_store_flag,
                            "imageId": record.image_id,
                            "existFlag": record.exist_flag,
                            "qualityFailedFlag": record.quality_failed_flag,
                            "station": record.station,
                            "targetId": record.target_id,
                            "crossSiteBackup": record.cross_site_backup,
                            "imageMode": record.image_mode,
                            "productLevel": record.product_level,
                            "areaTarget": record.area_target,
                            "targetName": record.target_name,
                            "targetTypeSpecific": record.targetType,  # Renamed to avoid conflict
                            "equipmentFacilityInfo": record.equipment_facility_info,
                            "interpreted": record.interpreted,
                            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                            "fileId": record.file_id,
                            "mgrsGrids": record.mgrs_grids,
                            "associationTag": record.associationTag,
                            "batchJobId": record.batch_job_id,
                            "batchJobTime": record.batch_job_time.isoformat() if record.batch_job_time else None,
                            "pkId": record.pk_id,
                            "dataQualityResult": record.data_quality_result,
                            "dataQualityGfxjcResult": record.data_quality_gfxjc_result,
                            "dataQualityRangeResult": record.data_quality_range_result,
                            "dataQualityYzxResult": record.data_quality_yzx_result
                        }
                        items_to_process.append(item)
                    # ---- 二次过滤：Date_ ----
                    date_filter = filter_params.get("Date_")
                    if isinstance(date_filter, list) and len(date_filter) == 2:
                        try:
                            s = datetime.fromisoformat(date_filter[0])
                            e = datetime.fromisoformat(date_filter[1])
                            items_to_process = [
                                x for x in items_to_process
                                if x.get("create_time") and s <= datetime.fromisoformat(x["create_time"]) <= e
                            ]
                        except (ValueError, TypeError):
                            pass

                    # 加入最终结果
                    all_items.extend(items_to_process)




        # 最终分页
        control_params = params.get('control', {})
        # 兼容 pageNo 和 page 两种参数名，优先使用 pageNo
        page = control_params.get('pageNo', control_params.get('page', 1))
        page_size = control_params.get('pageSize', 5)

        total_count = len(all_items)
        # 优化索引计算，避免 end_index 越界（语义更清晰）
        start_index = (page - 1) * page_size
        paginated_items = all_items[start_index: start_index + page_size]

        return jsonify({
            "data": {"items": paginated_items,
                     "pagination": {"total": total_count, "page": page, "pageSize": page_size}},
            "code": 200, "message": "success"
        })

    except Exception as e:
        print(f"目标关联ID查询内部错误: {e}")
        print(traceback.format_exc())
        return jsonify({"code": 500, "message": "Internal Server Error"}), 500





@ar_bp.route('/relation-instances', methods=['POST'])
def query_relation_instances():
    """关系实例查询接口"""
    request_schema = TargetAssociationRequestSchema()  # 可复用现有请求Schema
    try:
        params = request_schema.load(request.get_json())
    except ValidationError as err:
        return jsonify({"code": 400, "message": "参数校验失败", "errors": err.messages}), 400
    except Exception:
        return jsonify({"code": 400, "message": "请求体必须是JSON格式"}), 400

    try:
        # 获取请求参数 - 重要修改：targetId实际上是data_id，需要配合datatype过滤
        entity_id = None
        target_id = params.get('targetId')  # 这实际上是data_id，字符串类型
        target_name = params.get('targetName')

        if target_id:
            # 关键改进：通过data_id + datatype过滤找到正确的实体
            allowed_table_names = ['fdl_area_target', 'fdl_target_knowledge', 'fdl_fixed_target']

            entities = Entity.query.join(
                DataType, Entity.datatype == DataType.id
            ).filter(
                and_(
                    Entity.data_id == target_id,  # targetId实际上是data_id
                    DataType.table_name.in_(allowed_table_names)
                )
            ).all()

            if not entities:
                return ApiResponse.error(
                    message=f"未找到data_id为'{target_id}'且数据类型为移动目标相关表的目标实体",
                    code=404
                )

            # 如果找到多个实体，使用第一个（也可以根据业务需求调整）
            entity_id = entities[0].id

        elif target_name:
            # ✅ 使用 contains 实现模糊匹配（自动生成 LIKE '%xxx%'）
            # 同样要应用datatype过滤
            allowed_table_names = ['fdl_area_target', 'fdl_target_knowledge', 'fdl_fixed_target']

            entity_record = Entity.query.join(
                DataType, Entity.datatype == DataType.id
            ).filter(
                and_(
                    Entity.name.contains(target_name),
                    DataType.table_name.in_(allowed_table_names)
                )
            ).first()

            if entity_record:
                entity_id = entity_record.id
            else:
                return ApiResponse.error(
                    message=f"未找到名称为'{target_name}'且数据类型为移动目标相关表的目标实体",
                    code=404
                )

        page = params['control'].get('page', 1)
        page_size = params['control'].get('pageSize', 10)
        relation_names = params.get('relation', [])  # 获取关系名称列表

        # 检查必填参数
        if not entity_id:
            return ApiResponse.error(
                message="必填参数缺失: 需要提供'targetId'或'targetName'",
                code=400
            )

        # 边界检查
        if page < 1:
            page = 1
        if page_size < 1:
            page_size = 10

        # 获取关系实例项
        items, total = get_relation_instance_items(
            entity_id=entity_id,
            relation_names=relation_names,  # 传递关系名称列表
            page=page,
            page_size=page_size
        )

        # 构建响应
        return ApiResponse.success(data={
            "items": items,
            "pagination": {
                "total": total,
                "page": page,
                "pageSize": page_size
            }
        })

    except ValueError as e:
        return ApiResponse.error(message=str(e), code=400)
    except Exception as e:
        print(f"服务器内部错误: {e}")
        print(traceback.format_exc())
        return ApiResponse.error(message="Internal Server Error", code=500)


def get_relation_instance_items(
        entity_id: int,
        relation_names: list = None,
        page: int = 1,
        page_size: int = 10
) -> tuple[list, int]:
    """
    获取关系实例项（分页）

    返回:
        (items, total_count)
    """
    try:
        # 1. 构建核心查询 - 必须包含实体ID条件
        query = RelationInstance.query.filter(
            or_(
                RelationInstance.head_entity == entity_id,
                RelationInstance.tail_entity == entity_id
            )
        )

        # 2. 可选的关系名称过滤
        if relation_names:
            query = query.filter(
                or_(*[
                    RelationInstance.name.ilike(f'%{name}%')
                    for name in relation_names
                ])
            )



        # 获取总数
        total_count = query.count()
        # 应用分页
        offset = (page - 1) * page_size
        relations = query.offset(offset).limit(page_size).all()

        # 构建项列表
        items = []
        for rel in relations:
            # 获取关系类型信息
            relation_type = Relation_Type.query.get(rel.relationType) if rel.relationType else None

            # 获取关系中的两个实体
            entity1 = Entity.query.get(rel.head_entity)
            entity2 = Entity.query.get(rel.tail_entity)

            # 确定哪个是搜索实体，哪个是对方实体
            if rel.head_entity == entity_id:
                current_entity = entity1
                other_entity = entity2
                current_position = "head"
            else:
                current_entity = entity2
                other_entity = entity1
                current_position = "tail"

            # 获取当前实体的datatype和data_id（直接使用datatype）
            current_datatype = None
            current_data_id = None
            if current_entity:
                current_mapping = ConceptEntityMapping.query.filter_by(
                    concept_id=current_entity.concept_id
                ).first()
                if current_mapping:
                    current_datatype = int(current_mapping.datatype_id) if current_mapping.datatype_id.isdigit() else None
                    current_data_id = current_entity.properties.get('data_id') if current_entity.properties else current_entity.id

            # 获取对方实体的全部属性
            other_entity_properties = other_entity.properties if other_entity and other_entity.properties else {}

            # 构建项（简化结构，不再区分头尾）
            item = {
                "id": rel.id,
                "relationType": rel.relationType,
                "Req_targetname": current_entity.name if current_entity else "",
                "Req_relation": rel.name,
                "datatype": current_datatype,
                "dataId": current_data_id,
                "EntityProperties": other_entity_properties,
                "createTime": rel.create_time.isoformat() if rel.create_time else "",
                "updateTime": rel.update_time.isoformat() if rel.update_time else ""
            }

            items.append(item)

        return items, total_count

    except Exception as e:
        raise ValueError(f"获取关系实例项失败: {str(e)}")








# --- 1. 新增的辅助函数 ---oldhere
#
# def get_target_ids_by_name(name: str) -> set:
#     """
#     步骤1：根据名称模糊匹配，从三个目标源表中获取ID集合。
#     注意：请根据您的实际数据库模型和ORM进行修改。
#     """
#     found_ids = set()
#     like_pattern = f"%{name}%"
#
#     # 查询 fdl_fixed_target
#     fixed_targets = fdl_fixed_target.query.filter(
#         or_(
#             fdl_fixed_target.fixed_target_name.like(like_pattern),
#             fdl_fixed_target.alias_name_list.like(like_pattern)  # 假设 alias_name_list 是字符串
#         )
#     ).with_entities(fdl_fixed_target.id).all()
#     found_ids.update([item[0] for item in fixed_targets])
#
#     # 查询 fdl_target_knowledge
#     knowledge_targets = fdl_target_knowledge.query.filter(
#         or_(
#             fdl_target_knowledge.target_model_name.like(like_pattern),
#             fdl_target_knowledge.alias_name_list.like(like_pattern)
#         )
#     ).with_entities(fdl_target_knowledge.id).all()
#     found_ids.update([item[0] for item in knowledge_targets])
#
#     # 查询 fdl_area_target
#     area_targets = FDL_AREA_TARGET.query.filter(
#         or_(
#             FDL_AREA_TARGET.area_name.like(like_pattern),
#             FDL_AREA_TARGET.area_alias.like(like_pattern)
#         )
#     ).with_entities(FDL_AREA_TARGET.id).all()
#     found_ids.update([item[0] for item in area_targets])
#
#     return found_ids
#
#
# def filter_valid_target_ids(ids_to_check: set) -> list:
#     """
#     步骤2：根据ID集合去三个关联表中过滤，保留存在关联的ID。
#     注意：请根据您的实际数据库模型和ORM进行修改。
#     """
#     if not ids_to_check:
#         return []
#
#     valid_ids = set()
#
#     # 过滤 DWD_Fixed_Target_Rel
#     fixed_rel_ids = db.session.query(DWD_Fixed_Target_Rel.TargetID).filter(
#         DWD_Fixed_Target_Rel.TargetID.in_(ids_to_check)
#     ).distinct().all()
#     valid_ids.update([item[0] for item in fixed_rel_ids])
#
#     # 过滤 DWD_Area_Target_Rel
#     area_rel_ids = db.session.query(DWD_Area_Target_Rel.TargetID).filter(
#         DWD_Area_Target_Rel.TargetID.in_(ids_to_check)
#     ).distinct().all()
#     valid_ids.update([item[0] for item in area_rel_ids])
#
#     # 过滤 DWD_Mobile_Target_Rel
#     mobile_rel_ids = db.session.query(DWD_Mobile_Target_Rel.TargetID).filter(
#         DWD_Mobile_Target_Rel.TargetID.in_(ids_to_check)
#     ).distinct().all()
#     valid_ids.update([item[0] for item in mobile_rel_ids])
#
#     return list(valid_ids)


# --- 2. 修改后的主函数 ---

# @ar_bp.route('/target-associations', methods=['POST'])
# def query_target_associations():
#     """根据目标ID或名称进行关联查询并进行时间过滤筛选"""
#     # 假设您的Schema已更新，可以同时接受 targetId 和 targetName
#     request_schema = TargetAssociationRequestSchema()
#     try:
#         params = request_schema.load(request.get_json())
#     except ValidationError as err:
#         return jsonify({"code": 400, "message": "参数校验失败", "errors": err.messages}), 400
#     except Exception:
#         return jsonify({"code": 400, "message": "请求体必须是JSON格式"}), 400
#
#     try:
#         final_target_ids = []
#         target_name = params.get('targetName')
#         target_id = params.get('targetId')
#
#         # --- 新增的预处理逻辑 ---
#         if target_name:
#             # 1. 根据name模糊查询ID
#             initial_ids = get_target_ids_by_name(target_name)
#             if not initial_ids:
#                 return jsonify({"data": {"items": [], "pagination": {"total": 0, "page": 1,
#                                                                      "pageSize": params['control'].get('pageSize', 5)}},
#                                 "code": 200, "message": "未找到匹配的目标"}), 200
#
#             # 2. 过滤有效的ID
#             final_target_ids = filter_valid_target_ids(initial_ids)
#             if not final_target_ids:
#                 return jsonify({"data": {"items": [], "pagination": {"total": 0, "page": 1,
#                                                                      "pageSize": params['control'].get('pageSize', 5)}},
#                                 "code": 200, "message": "找到目标但无关联数据"}), 200
#         elif target_id:
#             # 兼容旧的ID查询方式
#             final_target_ids = [target_id]
#         else:
#             return jsonify({"code": 400, "message": "必须提供 targetId 或 targetName"}), 400
#         # --- 预处理逻辑结束 ---
#
#         # 获取数据类型，默认为多个数据类型
#         data_types = params.get('dataType', [1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13])
#
#         # 数据集合初始化
#         all_items = []
#
#         # --- 步骤3：循环ID列表，执行查询 ---
#         for current_id in final_target_ids:
#             # 创建一个临时的参数副本，用于每次查询
#             loop_params = params.copy()
#             loop_params['targetId'] = current_id
#
#             # 查询测绘产品数据（DataType 1）
#             if 1 in data_types:
#                 # 查询 DWD_Fixed_Target_Rel 表的测绘产品数据
#                 fixed_target_result = query_fdl_sur_production_internal(loop_params, target_type='normal',
#                                                                         _internal_call=True)
#                 if fixed_target_result['code'] == 200:
#                     for item in fixed_target_result['data']['items']:
#                         item['sourceType'] = 'fixed_target'
#                     all_items.extend(fixed_target_result['data']['items'])
#
#                 # 查询 DWD_Mobile_Target_Rel 表的测绘产品数据
#                 mobile_target_result = query_fdl_sur_production_internal(loop_params, target_type='mobile',
#                                                                          _internal_call=True)
#                 if mobile_target_result['code'] == 200:
#                     for item in mobile_target_result['data']['items']:
#                         item['sourceType'] = 'mobile_target'
#                     all_items.extend(mobile_target_result['data']['items'])
#
#                 # 查询 DWD_Area_Target_Rel 表的测绘产品数据
#                 area_target_result = query_fdl_sur_production_internal(loop_params, target_type='area',
#                                                                        _internal_call=True)
#                 if area_target_result['code'] == 200:
#                     for item in area_target_result['data']['items']:
#                         item['sourceType'] = 'area_target'
#                     all_items.extend(area_target_result['data']['items'])
#
#             # 查询观测需求数据（DataType 2）
#             if 2 in data_types:
#                 fixed_target_result = query_ods_msg_cf_internal(loop_params, target_type='normal', _internal_call=True)
#                 if fixed_target_result['code'] == 200:
#                     for item in fixed_target_result['data']['items']:
#                         item['sourceType'] = 'fixed_target'
#                     all_items.extend(fixed_target_result['data']['items'])
#                 mobile_target_result = query_ods_msg_cf_internal(loop_params, target_type='mobile', _internal_call=True)
#                 if mobile_target_result['code'] == 200:
#                     for item in mobile_target_result['data']['items']:
#                         item['sourceType'] = 'mobile_target'
#                     all_items.extend(mobile_target_result['data']['items'])
#                 area_target_result = query_ods_msg_cf_internal(loop_params, target_type='area', _internal_call=True)
#                 if area_target_result['code'] == 200:
#                     for item in area_target_result['data']['items']:
#                         item['sourceType'] = 'area_target'
#                     all_items.extend(area_target_result['data']['items'])
#
#             # 查询站计划数据（DataType 3）
#             if 3 in data_types:
#                 fixed_target_result = query_ods_msg_st_plan_internal(loop_params, target_type='normal', _internal_call=True)
#                 if fixed_target_result['code'] == 200:
#                     for item in fixed_target_result['data']['items']:
#                         item['sourceType'] = 'fixed_target'
#                     all_items.extend(fixed_target_result['data']['items'])
#                 mobile_target_result = query_ods_msg_st_plan_internal(loop_params, target_type='mobile', _internal_call=True)
#                 if mobile_target_result['code'] == 200:
#                     for item in mobile_target_result['data']['items']:
#                         item['sourceType'] = 'mobile_target'
#                     all_items.extend(mobile_target_result['data']['items'])
#                 area_target_result = query_ods_msg_st_plan_internal(loop_params, target_type='area', _internal_call=True)
#                 if area_target_result['code'] == 200:
#                     for item in area_target_result['data']['items']:
#                         item['sourceType'] = 'area_target'
#                     all_items.extend(area_target_result['data']['items'])
#
#             # 查询卫星计划数据（DataType 4）
#             if 4 in data_types:
#                 fixed_target_result = query_ods_msg_sl_plan_internal(loop_params, target_type='normal', _internal_call=True)
#                 if fixed_target_result['code'] == 200:
#                     for item in fixed_target_result['data']['items']:
#                         item['sourceType'] = 'fixed_target'
#                     all_items.extend(fixed_target_result['data']['items'])
#                 mobile_target_result = query_ods_msg_sl_plan_internal(loop_params, target_type='mobile', _internal_call=True)
#                 if mobile_target_result['code'] == 200:
#                     for item in mobile_target_result['data']['items']:
#                         item['sourceType'] = 'mobile_target'
#                     all_items.extend(mobile_target_result['data']['items'])
#                 area_target_result = query_ods_msg_sl_plan_internal(loop_params, target_type='area', _internal_call=True)
#                 if area_target_result['code'] == 200:
#                     for item in area_target_result['data']['items']:
#                         item['sourceType'] = 'area_target'
#                     all_items.extend(area_target_result['data']['items'])
#
#             # 查询信息文本数据（DataType 5）
#             if 5 in data_types:
#                 fixed_target_result = query_ods_text_info_internal(loop_params, target_type='normal', _internal_call=True)
#                 if fixed_target_result['code'] == 200:
#                     for item in fixed_target_result['data']['items']:
#                         item['sourceType'] = 'fixed_target'
#                     all_items.extend(fixed_target_result['data']['items'])
#                 mobile_target_result = query_ods_text_info_internal(loop_params, target_type='mobile', _internal_call=True)
#                 if mobile_target_result['code'] == 200:
#                     for item in mobile_target_result['data']['items']:
#                         item['sourceType'] = 'mobile_target'
#                     all_items.extend(mobile_target_result['data']['items'])
#                 area_target_result = query_ods_text_info_internal(loop_params, target_type='area', _internal_call=True)
#                 if area_target_result['code'] == 200:
#                     for item in area_target_result['data']['items']:
#                         item['sourceType'] = 'area_target'
#                     all_items.extend(area_target_result['data']['items'])
#
#             # 查询网络开源数据（DataType 6）
#             if 6 in data_types:
#                 fixed_target_result = query_fdl_web_crawled_internal(loop_params, target_type='normal', _internal_call=True)
#                 if fixed_target_result['code'] == 200:
#                     for item in fixed_target_result['data']['items']:
#                         item['sourceType'] = 'fixed_target'
#                     all_items.extend(fixed_target_result['data']['items'])
#                 mobile_target_result = query_fdl_web_crawled_internal(loop_params, target_type='mobile', _internal_call=True)
#                 if mobile_target_result['code'] == 200:
#                     for item in mobile_target_result['data']['items']:
#                         item['sourceType'] = 'mobile_target'
#                     all_items.extend(mobile_target_result['data']['items'])
#                 area_target_result = query_fdl_web_crawled_internal(loop_params, target_type='area', _internal_call=True)
#                 if area_target_result['code'] == 200:
#                     for item in area_target_result['data']['items']:
#                         item['sourceType'] = 'area_target'
#                     all_items.extend(area_target_result['data']['items'])
#
#             # 查询EO影像数据（DataType 7）
#             if 7 in data_types:
#                 fixed_target_result = query_eo_images_internal(loop_params, target_type='normal', _internal_call=True)
#                 if fixed_target_result['code'] == 200:
#                     for item in fixed_target_result['data']['items']:
#                         item['sourceType'] = 'fixed_target'
#                     all_items.extend(fixed_target_result['data']['items'])
#                 mobile_target_result = query_eo_images_internal(loop_params, target_type='mobile', _internal_call=True)
#                 if mobile_target_result['code'] == 200:
#                     for item in mobile_target_result['data']['items']:
#                         item['sourceType'] = 'mobile_target'
#                     all_items.extend(mobile_target_result['data']['items'])
#                 area_target_result = query_eo_images_internal(loop_params, target_type='area', _internal_call=True)
#                 if area_target_result['code'] == 200:
#                     for item in area_target_result['data']['items']:
#                         item['sourceType'] = 'area_target'
#                     all_items.extend(area_target_result['data']['items'])
#
#             # 查询产品信息数据（DataType 8和9）
#             if 8 in data_types or 9 in data_types:
#                 fixed_target_result = query_target_product_information_internal(loop_params, target_type='normal', _internal_call=True)
#                 if fixed_target_result['code'] == 200:
#                     for item in fixed_target_result['data']['items']:
#                         item['sourceType'] = 'fixed_target'
#                     all_items.extend(fixed_target_result['data']['items'])
#                 mobile_target_result = query_target_product_information_internal(loop_params, target_type='mobile', _internal_call=True)
#                 if mobile_target_result['code'] == 200:
#                     for item in mobile_target_result['data']['items']:
#                         item['sourceType'] = 'mobile_target'
#                     all_items.extend(mobile_target_result['data']['items'])
#                 area_target_result = query_target_product_information_internal(loop_params, target_type='area', _internal_call=True)
#                 if area_target_result['code'] == 200:
#                     for item in area_target_result['data']['items']:
#                         item['sourceType'] = 'area_target'
#                     all_items.extend(area_target_result['data']['items'])
#
#             # 查询目标固定数据（DataType 10）
#             if 10 in data_types:
#                 fixed_target_result = query_target_fixed_targets_internal(loop_params, target_type='normal', _internal_call=True)
#                 if fixed_target_result['code'] == 200:
#                     for item in fixed_target_result['data']['items']:
#                         item['sourceType'] = 'fixed_target'
#                     all_items.extend(fixed_target_result['data']['items'])
#                 mobile_target_result = query_target_fixed_targets_internal(loop_params, target_type='mobile', _internal_call=True)
#                 if mobile_target_result['code'] == 200:
#                     for item in mobile_target_result['data']['items']:
#                         item['sourceType'] = 'mobile_target'
#                     all_items.extend(mobile_target_result['data']['items'])
#                 area_target_result = query_target_fixed_targets_internal(loop_params, target_type='area', _internal_call=True)
#                 if area_target_result['code'] == 200:
#                     for item in area_target_result['data']['items']:
#                         item['sourceType'] = 'area_target'
#                     all_items.extend(area_target_result['data']['items'])
#
#             # 查询目标知识数据（DataType 11）
#             if 11 in data_types:
#                 fixed_target_result = query_target_knowledge_internal(loop_params, target_type='normal', _internal_call=True)
#                 if fixed_target_result['code'] == 200:
#                     for item in fixed_target_result['data']['items']:
#                         item['sourceType'] = 'fixed_target'
#                     all_items.extend(fixed_target_result['data']['items'])
#                 mobile_target_result = query_target_knowledge_internal(loop_params, target_type='mobile', _internal_call=True)
#                 if mobile_target_result['code'] == 200:
#                     for item in mobile_target_result['data']['items']:
#                         item['sourceType'] = 'mobile_target'
#                     all_items.extend(mobile_target_result['data']['items'])
#                 area_target_result = query_target_knowledge_internal(loop_params, target_type='area', _internal_call=True)
#                 if area_target_result['code'] == 200:
#                     for item in area_target_result['data']['items']:
#                         item['sourceType'] = 'area_target'
#                     all_items.extend(area_target_result['data']['items'])
#
#             # 查询目标样本数据（DataType 12）
#             if 12 in data_types:
#                 mobile_target_result = query_target_sample_images_internal(loop_params, target_type='mobile', _internal_call=True)
#                 if mobile_target_result['code'] == 200:
#                     for item in mobile_target_result['data']['items']:
#                         item['sourceType'] = 'mobile_target'
#                     all_items.extend(mobile_target_result['data']['items'])
#                 area_target_result = query_target_sample_images_internal(loop_params, target_type='area', _internal_call=True)
#                 if area_target_result['code'] == 200:
#                     for item in area_target_result['data']['items']:
#                         item['sourceType'] = 'area_target'
#                     all_items.extend(area_target_result['data']['items'])
#
#             # 查询事件关联数据（DataType 13）
#             if 13 in data_types:
#                 fixed_target_result = query_events_internal(loop_params, target_type='normal', _internal_call=True)
#                 if fixed_target_result['code'] == 200:
#                     for item in fixed_target_result['data']['items']:
#                         item['sourceType'] = 'fixed_target'
#                     all_items.extend(fixed_target_result['data']['items'])
#                 mobile_target_result = query_events_internal(loop_params, target_type='mobile', _internal_call=True)
#                 if mobile_target_result['code'] == 200:
#                     for item in mobile_target_result['data']['items']:
#                         item['sourceType'] = 'mobile_target'
#                     all_items.extend(mobile_target_result['data']['items'])
#                 area_target_result = query_events_internal(loop_params, target_type='area', _internal_call=True)
#                 if area_target_result['code'] == 200:
#                     for item in area_target_result['data']['items']:
#                         item['sourceType'] = 'area_target'
#                     all_items.extend(area_target_result['data']['items'])
#         # 最终分页
#         page_no = params['control'].get('pageNo')
#         page = page_no if page_no is not None else params['control'].get('page', 1)
#         page_size = params['control'].get('pageSize', 5)
#
#         total_count = len(all_items)
#         start_index = (page - 1) * page_size
#         end_index = start_index + page_size
#         paginated_items = all_items[start_index:end_index]
#
#         return jsonify({
#             "data": {"items": paginated_items,
#                      "pagination": {"total": total_count, "page": page, "pageSize": page_size}},
#             "code": 200, "message": "success"
#         })
#
#     except Exception as e:
#         print(f"目标关联查询内部错误: {e}")
#         print(traceback.format_exc())
#         return jsonify({"code": 500, "message": "Internal Server Error"}), 500


def get_plan_ids_from_meta_task(meta_task_id: str) -> list:
    """
    根据 meta_task_id 从 ODS_MSG_SL_PLAN 表中获取所有关联的 plan_id 集合。
    【注意】：这里假设我们提取的是 plan_id 字段作为新的ID集合。如果需要其他字段，请修改 all_plans.plan_id
    """
    if not meta_task_id:
        return []

    try:
        # 在 ODS_MSG_SL_PLAN 表中根据 meta_task_id 查询
        all_plans = ODS_MSG_SL_PLAN.query.filter(
            ODS_MSG_SL_PLAN.meta_task_id == meta_task_id
        ).all()

        # 提取 plan_id 字段，去重后返回列表
        if not all_plans:
            return []

        plan_ids = {plan.plan_id for plan in all_plans if plan.plan_id is not None}
        return list(plan_ids)

    except Exception as e:
        print(f"从 meta_task_id 查询 plan_id 失败: {e}")
        return []


import traceback
from flask import jsonify, request
from marshmallow import ValidationError
from datetime import datetime


# ==============================================================================
# Assume all necessary modules, models, and utils are imported correctly
# from myapp.models import (
#     ODS_MSG_SL_PLAN, DWD_Task_Rel, DWD_Fixed_Target_Rel, DWD_Area_Target_Rel,
#     FDL_EO_Image, fdl_product_information, FDL_SUR_PRODUCTION, ODS_MSG_CF,
#     ODS_MSG_ST_PLAN, ods_rs_target_sample_image, fdl_fixed_target, FDL_AREA_TARGET
# )
# from myapp.schemas import TargetAssociationRequestSchema
# from myapp.utils import parse_geometry_field, DATA_TYPE_MAP
# ==============================================================================
def get_plan_ids_from_meta_task(meta_task_id: str) -> list:
    """
    Helper function: Gets a list of plan_ids from a given meta_task_id.
    """
    if not meta_task_id:
        return []
    try:
        all_plans = ODS_MSG_SL_PLAN.query.filter(
            ODS_MSG_SL_PLAN.meta_task_id == meta_task_id
        ).all()
        if not all_plans:
            return []
        plan_ids = {plan.plan_id for plan in all_plans if plan.plan_id is not None}
        return list(plan_ids)
    except Exception as e:
        print(f"Error in get_plan_ids_from_meta_task: {e}")
        return []


@ar_bp.route('/multi-msg-sl-id-association', methods=['POST'])
def query_multi_msg_sl_id_association():
    """
    Multi-task ID association query (Refactored):
    1. Pre-query: Get plan_ids from the input meta_task_id.
    2. Loop: Execute the original association logic for each plan_id.
    3. Aggregate & Paginate: Combine all results for the final response.
    """
    TABLE_MAP = {
        1: FDL_SUR_PRODUCTION, 2: ODS_MSG_CF, 3: ODS_MSG_ST_PLAN, 4: ODS_MSG_SL_PLAN,
        7: FDL_EO_Image, 8: fdl_product_information, 9: fdl_product_information,
        10: fdl_fixed_target, 12: ods_rs_target_sample_image, 16: FDL_AREA_TARGET,
        20: FDL_EO_Image,
    }

    # 1. Parameter Validation
    request_schema = TargetAssociationRequestSchema()
    try:
        params = request_schema.load(request.get_json())
    except ValidationError as err:
        return jsonify({"code": 400, "message": "Parameter validation failed", "errors": err.messages}), 400
    except Exception:
        return jsonify({"code": 400, "message": "Request body must be JSON"}), 400

    try:
        # 2. Pre-processing Step: Get the list of IDs to process
        initial_meta_task_id = params.get('id')
        if not initial_meta_task_id:
            return jsonify({"code": 400, "message": "Parameter 'id' (meta_task_id) is required"}), 400

        ids_to_process = get_plan_ids_from_meta_task(str(initial_meta_task_id))
        print(f"Found plan_ids to process: {ids_to_process}")

        if not ids_to_process:
            control_params = params.get('control', {})
            page = control_params.get('pageNo', control_params.get('page', 1))
            page_size = control_params.get('pageSize', 5)
            return jsonify({
                "data": {"items": [], "pagination": {"total": 0, "page": page, "pageSize": page_size}},
                "code": 200, "message": "No associated plans found for the given meta_task_id"
            })

        # Prepare for aggregation
        data_types = params.get('dataType', [])
        all_items = []

        # 3. Core Logic: Loop through each ID and perform association queries
        for loop_id in ids_to_process:
            loop_params = params.copy()
            loop_params['id'] = str(loop_id)
            filter_params = loop_params.get('filter', {})

            # --- FDL_SUR_PRODUCTION (1) ---
            if 1 in data_types and loop_params.get('id'):
                rels = DWD_Task_Rel.query.filter_by(data_id=loop_params['id'],
                                                    data_type=loop_params.get('currentDataType')).all()
                if rels:
                    taskid_set = {rel.task_id for rel in rels if rel.task_id is not None}
                    if taskid_set:
                        rel_query = DWD_Task_Rel.query.filter(DWD_Task_Rel.task_id.in_(taskid_set),
                                                              DWD_Task_Rel.data_type == 1)
                        if loop_params.get('start') and loop_params.get('end'):
                            rel_query = rel_query.filter(
                                DWD_Task_Rel.data_date.between(loop_params['start'], loop_params['end']))
                        dataid_set = {rel.data_id for rel in rel_query.all() if rel.data_id is not None}
                        if dataid_set:
                            sub_results = FDL_SUR_PRODUCTION.query.filter(
                                FDL_SUR_PRODUCTION.data_id.in_(dataid_set)).all()
                            items_to_process = []
                            for record in sub_results:
                                item = {
                                    "id": record.id,
                                    "dataId": record.data_id,
                                    "satelliteId": record.satellite_id,
                                    "sensorId": record.sensor_id,
                                    "productLevel": record.product_level,
                                    "graphName": record.graph_name,
                                    "imageStartDate": record.image_start_date.isoformat() if record.image_start_date else None,
                                    "imageEndDate": record.image_end_date.isoformat() if record.image_end_date else None,
                                    "productionStation": record.production_station,
                                    "dataFormat": record.data_format,
                                    "productionDate": record.product_date.isoformat() if record.product_date else None,
                                    "pixelSpacing": record.pixel_spacing,
                                    "imageMode": record.image_mode,
                                    "centerLatitude": record.center_latitude,
                                    "centerLongitude": record.center_longitude,
                                    "productId": record.product_id,
                                    "dataSize": record.data_size,

                                    # 四角坐标
                                    "lowerLeftLongitude": record.lower_left_longitude,
                                    "lowerLeftLatitude": record.lower_left_latitude,
                                    "upperLeftLongitude": record.upper_left_longitude,
                                    "upperLeftLatitude": record.upper_left_latitude,
                                    "upperRightLongitude": record.upper_right_longitude,
                                    "upperRightLatitude": record.upper_right_latitude,
                                    "lowerRightLongitude": record.lower_right_longitude,
                                    "lowerRightLatitude": record.lower_right_latitude,

                                    "datum": record.datum,
                                    "heightDatum": record.height_datum,
                                    "archiveDate": record.archive_date.isoformat() if record.archive_date else None,
                                    "favoritesFlag": record.favorites_flag,
                                    "recycleFlag": record.recycle_flag,
                                    "dataPath": record.data_path,
                                    "thumb": record.thumb,
                                    "thumbId": record.thumb_id,
                                    "browse": record.browse,
                                    "browseId": record.browse_id,
                                    "deadTime": record.dead_time,
                                    "sensitiveFlag": record.sensitive_flag,
                                    "dssFlag": record.dss_flag,
                                    "idsFlag": record.ids_flag,
                                    "taskId": record.task_id,
                                    "spatial": parse_geometry_field(record.spatial),
                                    "downloadCount": record.download_count,
                                    "downloadSize": record.download_size,
                                    "dataDetail": record.data_detail,
                                    "overdueTime": record.overdue_time.isoformat() if record.overdue_time else None,
                                    "createDept": record.create_dept,
                                    "createBy": record.create_by,
                                    "createTime": record.create_time.isoformat() if record.create_time else None,
                                    "updateBy": record.update_by,
                                    "updateTime": record.update_time.isoformat() if record.update_time else None,
                                    "countryFlag": record.country_flag,
                                    "provinceFlag": record.province_flag,
                                    "cityFlag": record.city_flag,
                                    "areaTarget": record.area_target,
                                    "targetName": record.target_name,
                                    "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                                    "fileId": record.file_id,
                                    "mgrsGrids": record.mgrs_grids,
                                    "associationTag": record.associationTag,
                                    "batchJobId": record.batch_job_id,
                                    "batchJobTime": record.batch_job_time.isoformat() if record.batch_job_time else None,
                                    "pkId": record.pk_id,
                                    "dataQualityResult": record.data_quality_result,
                                    "dataQualityGfxjcResult": record.data_quality_gfxjc_result,
                                    "dataQualityRangeResult": record.data_quality_range_result,
                                    "dataQualityNullResult": record.data_quality_null_result,
                                    "dataQualityYzxResult": record.data_quality_yzx_result
                                }
                                items_to_process.append(item)

                            satellite_id_val = filter_params.get("satelliteId")
                            sensor_id_val = filter_params.get("sensorId")
                            product_name_val = filter_params.get("productName")
                            graph_name_val = filter_params.get("graphName")
                            if satellite_id_val is not None and satellite_id_val != '':
                                items_to_process = [it for it in items_to_process if
                                                    it.get("satelliteId") is not None and str(
                                                        it.get("satelliteId")) == str(satellite_id_val)]
                            if sensor_id_val:
                                items_to_process = [it for it in items_to_process if
                                                    it.get("sensorId") and sensor_id_val in str(it.get("sensorId"))]
                            if product_name_val:
                                items_to_process = [it for it in items_to_process if
                                                    it.get("productName") is not None and str(
                                                        it.get("productName")) == str(product_name_val)]
                            if graph_name_val:
                                items_to_process = [it for it in items_to_process if
                                                    it.get("graphName") is not None and str(it.get("graphName")) == str(
                                                        graph_name_val)]
                            if isinstance(filter_params.get("imageDate_"), list):
                                try:
                                    start_time = datetime.fromisoformat(filter_params["imageDate_"][0])
                                    end_time = datetime.fromisoformat(filter_params["imageDate_"][1])
                                    items_to_process = [it for it in items_to_process if it.get(
                                        "imageStartDate") and start_time <= datetime.fromisoformat(
                                        it["imageStartDate"]) <= end_time]
                                except (ValueError, TypeError):
                                    pass
                            all_items.extend(items_to_process)

            # --- ODS_MSG_CF (2) ---
            if 2 in data_types and loop_params.get('id'):
                rels = DWD_Task_Rel.query.filter_by(data_id=loop_params['id'],
                                                    data_type=loop_params.get('currentDataType')).all()
                if rels:
                    taskid_set = {rel.task_id for rel in rels if rel.task_id is not None}
                    if taskid_set:
                        rel_query = DWD_Task_Rel.query.filter(DWD_Task_Rel.task_id.in_(taskid_set),
                                                              DWD_Task_Rel.data_type == 2)
                        if loop_params.get('start') and loop_params.get('end'):
                            rel_query = rel_query.filter(
                                DWD_Task_Rel.data_date.between(loop_params['start'], loop_params['end']))
                        dataid_set = {rel.data_id for rel in rel_query.all() if rel.data_id is not None}
                        if dataid_set:
                            sub_results = ODS_MSG_CF.query.filter(ODS_MSG_CF.orderId.in_(dataid_set)).all()
                            items_to_process = []
                            for record in sub_results:
                                item = {
                                    "id": record.id,
                                    "orderId": record.orderId,
                                    "orderName": record.orderName,
                                    "operatorName": record.operatorName,
                                    "userName": record.userName,
                                    "satelliteId": record.satelliteId,
                                    "cameraId": record.cameraId,
                                    "orderLevel": record.orderLevel,
                                    "orderPriority": record.orderPriority,
                                    "acquisitionType": record.acquisitionType,
                                    "imageMode": record.imageMode,
                                    "observationNo": record.observationNo,
                                    "gatherStartTime": record.gatherStartTime,
                                    "gatherEndTime": record.gatherEndTime,
                                    "maxAverageCloud": record.maxAverageCloud,
                                    "satPassType": record.satPassType,
                                    "isQuickProcess": record.isQuickProcess,
                                    "allowMerge": record.allowMerge,
                                    "targetCount": record.targetCount,
                                    "maxRollAngle": float(
                                        record.maxRollAngle) if record.maxRollAngle is not None else None,
                                    "maxPitchAngle": float(
                                        record.maxPitchAngle) if record.maxPitchAngle is not None else None,
                                    "combineAngle": float(
                                        record.combineAngle) if record.combineAngle is not None else None,
                                    "overlapRate": record.overlapRate,
                                    "targetId": record.targetId,
                                    "targetName": record.targetName,
                                    "areaLeftUpLon": record.areaLeftUpLon,
                                    "areaLeftUpLat": record.areaLeftUpLat,
                                    "areaRightDownLon": record.areaRightDownLon,
                                    "areaRightDownLat": record.areaRightDownLat,
                                    "centerLon": record.centerLon,
                                    "centerLat": record.centerLat,
                                    "length": record.length,
                                    "forwardPitchAngle": record.forwardPitchAngle,
                                    "centerPitchAngle": record.centerPitchAngle,
                                    "backPitchAngle": record.backPitchAngle,
                                    "alongTrackLength": record.alongTrackLength,
                                    "centerModeArea": record.centerModeArea,
                                    "arrayAlgorithm": record.arrayAlgorithm,
                                    "framePerSecond": record.framePerSecond,
                                    "arrayExpoTime": record.arrayExpoTime,
                                    "azSidelobeSup": record.azSidelobeSup,
                                    "ambguitySup": record.ambguitySup,
                                    "multiLook": record.multiLook,
                                    "speckleSup": record.speckleSup,
                                    "videoProductResolution": record.videoProductResolution,
                                    "productLevel": record.productLevel,
                                    "earthModel": record.earthModel,
                                    "mapProjection": record.mapProjection,
                                    "resampleTechnique": record.resampleTechnique,
                                    "productType": record.productType,
                                    "sceneCount": record.sceneCount,
                                    "pgProductFormat": record.pgProductFormat,
                                    "taskType": record.taskType,
                                    "isAuto": record.isAuto,
                                    "productName": record.productName,
                                    "sectorName": record.sectorName,
                                    "cloudCoverage": record.cloudCoverage,
                                    "overlapDegree": record.overlapDegree,
                                    "overlapGProductAm": record.overlapGProductAm,
                                    "status": record.status,
                                    "reason": record.reason,
                                    "insertTime": record.insertTime.isoformat() if record.insertTime else None,
                                    "mgrsGrids": record.mgrsGrids
                                }
                                items_to_process.append(item)

                            date_filter_val = filter_params.get("Date_")
                            if isinstance(date_filter_val, list) and len(date_filter_val) == 2:
                                try:
                                    start_filter = datetime.fromisoformat(date_filter_val[0])
                                    end_filter = datetime.fromisoformat(date_filter_val[1])
                                    items_to_process = [x for x in items_to_process if x.get(
                                        "gatherStartTime") and start_filter <= datetime.fromisoformat(
                                        x["gatherStartTime"]) <= end_filter]
                                except (ValueError, TypeError):
                                    pass
                            all_items.extend(items_to_process)

            # --- ODS_MSG_ST_PLAN (3) ---
            if 3 in data_types and loop_params.get('id'):
                rels = DWD_Task_Rel.query.filter_by(data_id=loop_params['id'],
                                                    data_type=loop_params.get('currentDataType')).all()
                if rels:
                    taskid_set = {rel.task_id for rel in rels if rel.task_id is not None}
                    if taskid_set:
                        rel_query = DWD_Task_Rel.query.filter(DWD_Task_Rel.task_id.in_(taskid_set),
                                                              DWD_Task_Rel.data_type == 3)
                        if loop_params.get('start') and loop_params.get('end'):
                            rel_query = rel_query.filter(
                                DWD_Task_Rel.data_date.between(loop_params['start'], loop_params['end']))
                        dataid_set = {rel.data_id for rel in rel_query.all() if rel.data_id is not None}
                        if dataid_set:
                            sub_results = ODS_MSG_ST_PLAN.query.filter(ODS_MSG_ST_PLAN.taskId.in_(dataid_set)).all()
                            items_to_process = []
                            for record in sub_results:
                                item = {
                                    "id": record.id,
                                    "taskId": record.taskId,
                                    "messageId": record.messageId,
                                    "messageType": record.messageType,
                                    "originator": record.originator,
                                    "recipient": record.recipient,
                                    "messageCreateTime": record.messageCreateTime,
                                    "orderId": record.orderId,
                                    "stationStatus": record.stationStatus,
                                    "operatorName": record.operatorName,
                                    "isRanging": record.isRanging,
                                    "rangingStartTime": record.rangingStartTime,
                                    "rangingEndTime": record.rangingEndTime,
                                    "captureStartTime": record.captureStartTime,
                                    "captureEndTime": record.captureEndTime,
                                    "startReceiveTime": record.startReceiveTime,
                                    "endReceiveTime": record.endReceiveTime,
                                    "tmStartReceiveTime": record.tmStartReceiveTime,
                                    "tmEndReceiveTime": record.tmEndReceiveTime,
                                    "tcStartReceiveTime": record.tcStartReceiveTime,
                                    "tcEndReceiveTime": record.tcEndReceiveTime,
                                    "satelliteId": record.satelliteId,
                                    "stationId": record.stationId,
                                    "channelNum": record.channelNum,
                                    "orbitId": record.orbitId,
                                    "translateMode": record.translateMode,
                                    "reason": record.reason,
                                    "cancel": record.cancel,
                                    "insertTime": record.insertTime,  # TIMESTAMP 也直接返回，不做 isoformat,
                                    "associationTag": record.associationTag  # Added the new field
                                }
                                items_to_process.append(item)

                            date_filter_val = filter_params.get('Date_')
                            if isinstance(date_filter_val, list) and len(date_filter_val) == 2:
                                try:
                                    start_filter = datetime.fromisoformat(date_filter_val[0])
                                    end_filter = datetime.fromisoformat(date_filter_val[1])
                                    filtered_items = []
                                    for item in items_to_process:
                                        dt_str = item.get('captureStartTime')
                                        if dt_str:
                                            # Ensure dt_str is a string before fromisoformat
                                            dt = datetime.fromisoformat(str(dt_str))
                                            if start_filter <= dt <= end_filter:
                                                filtered_items.append(item)
                                    items_to_process = filtered_items
                                except (ValueError, TypeError):
                                    pass
                            all_items.extend(items_to_process)

            # --- ODS_MSG_SL_PLAN (4) ---
            if 4 in data_types and loop_params.get('id'):
                rels = DWD_Task_Rel.query.filter_by(data_id=loop_params['id'],
                                                    data_type=loop_params.get('currentDataType')).all()
                if rels:
                    taskid_set = {rel.task_id for rel in rels if rel.task_id is not None}
                    if taskid_set:
                        rel_query = DWD_Task_Rel.query.filter(DWD_Task_Rel.task_id.in_(taskid_set),
                                                              DWD_Task_Rel.data_type == 4)
                        if loop_params.get('start') and loop_params.get('end'):
                            rel_query = rel_query.filter(
                                DWD_Task_Rel.data_date.between(loop_params['start'], loop_params['end']))
                        dataid_set = {rel.data_id for rel in rel_query.all() if rel.data_id is not None}
                        if dataid_set:
                            sub_results = ODS_MSG_SL_PLAN.query.filter(ODS_MSG_SL_PLAN.plan_id.in_(dataid_set)).all()
                            items_to_process = []
                            for record in sub_results:
                                item = {
                                    "id": record.id,
                                    "planId": record.plan_id,
                                    "messageId": record.message_id,
                                    "messageType": record.message_type,
                                    "originator": record.originator,
                                    "recipient": record.recipient,
                                    "messageCreateTime": record.message_create_time,
                                    "taskId": record.task_id,
                                    "satelliteId": record.satellite_id,
                                    "cameraId": record.camera_id,
                                    "planStartTime": record.plan_start_time,
                                    "planEndTime": record.plan_end_time,
                                    "earliestSatTaskUpdateTime": record.earliest_sat_task_update_time,
                                    "latestSatTaskUpdateTime": record.latest_sat_task_update_time,
                                    "isUrgentTask": record.is_urgent_task,
                                    "urgentTaskDeleteStartTime": record.urgent_task_delete_start_time,
                                    "urgentTaskDeleteEndTime": record.urgent_task_delete_end_time,
                                    "planningMode": record.planning_mode,
                                    "planCount": record.plan_count,
                                    "tmtcStationId": record.tmtc_station_id,
                                    "dataTransStationId": record.data_trans_station_id,
                                    "taskDataBlock": record.task_data_block,
                                    "workMode": record.work_mode,
                                    "targetType": record.target_type,
                                    "acquisitionProperty": record.acquisition_property,
                                    "dataTransProperty": record.data_trans_property,
                                    "orbitId": record.orbit_id,
                                    "metaTaskId": record.meta_task_id,
                                    "orderId": record.order_id,
                                    "targetId": record.target_id,
                                    "targetName": record.target_name,
                                    "surfaceReflectance": record.surface_reflectance,
                                    "imageStartTime": record.image_start_time,
                                    "imageEndTime": record.image_end_time,
                                    "imageMiddleTime": record.image_middle_time,
                                    "storageFileId": record.storage_file_id,
                                    "storageDeleteId": record.storage_delete_id,
                                    "parameterId": record.parameter_id,
                                    "storageReplayFileId": record.storage_replay_file_id,
                                    "transmissionAntennaId": record.transmission_antenna_id,
                                    "stationId": record.station_id,
                                    "stationCoord": record.station_coord,
                                    "dataTransType": record.data_trans_type,
                                    "transStartTime": record.trans_start_time,
                                    "transEndTime": record.trans_end_time,
                                    "frameRate": record.frame_rate,
                                    "arrayExpoTime": record.array_expo_time,
                                    "isAutoSet": record.is_auto_set,
                                    "algorithmSwitch": record.algorithm_switch,
                                    "filterLevel": record.filter_level,
                                    "gainP": record.gain_p,
                                    "gainB1": record.gain_b1,
                                    "gainB2": record.gain_b2,
                                    "gainB3": record.gain_b3,
                                    "gainB4": record.gain_b4,
                                    "tdiP": record.tdi_p,
                                    "tdiB1": record.tdi_b1,
                                    "tdiB2": record.tdi_b2,
                                    "tdiB3": record.tdi_b3,
                                    "tdiB4": record.tdi_b4,
                                    "ck11P": record.ck11_p,
                                    "cb11P": record.cb11_p,
                                    "ck11B1": record.ck11_b1,
                                    "cb11B1": record.cb11_b1,
                                    "ck11B2": record.ck11_b2,
                                    "cb11B2": record.cb11_b2,
                                    "ck11B3": record.ck11_b3,
                                    "cb11B3": record.cb11_b3,
                                    "ck11B4": record.ck11_b4,
                                    "cb11B4": record.cb11_b4,
                                    "integrationTime": record.integration_time,
                                    "stripNum": record.strip_num,
                                    "reason": record.reason,
                                    "cancel": record.cancel,
                                    "insertTime": record.insert_time,
                                    "mgrsGrids": record.mgrs_grids,
                                }
                                items_to_process.append(item)

                            date_filter_val = filter_params.get("Date_")
                            if isinstance(date_filter_val, list) and len(date_filter_val) == 2:
                                try:
                                    start_filter = datetime.fromisoformat(date_filter_val[0])
                                    end_filter = datetime.fromisoformat(date_filter_val[1])
                                    items_to_process = [x for x in items_to_process if x.get(
                                        "imageStartTime") and start_filter <= datetime.fromisoformat(
                                        str(x["imageStartTime"])) <= end_filter]
                                except (ValueError, TypeError):
                                    pass
                            all_items.extend(items_to_process)

            # --- FDL_EO_Image (7, 20) ---
            if any(dt in data_types for dt in [7, 20]) and loop_params.get('id'):
                rels = DWD_Task_Rel.query.filter_by(data_id=loop_params['id'],
                                                    data_type=loop_params.get('currentDataType')).all()
                if rels:
                    taskid_set = {rel.task_id for rel in rels if rel.task_id is not None}
                    if taskid_set:
                        target_data_types = [dt for dt in data_types if dt in [7, 20]]
                        rel_query = DWD_Task_Rel.query.filter(DWD_Task_Rel.task_id.in_(taskid_set),
                                                              DWD_Task_Rel.data_type.in_(target_data_types))
                        if loop_params.get('start') and loop_params.get('end'):
                            rel_query = rel_query.filter(
                                DWD_Task_Rel.data_date.between(loop_params['start'], loop_params['end']))

                        rel_records = rel_query.all()
                        dataid_set = {rel.data_id for rel in rel_records if rel.data_id is not None}

                        if dataid_set:
                            sub_results = FDL_EO_Image.query.filter(FDL_EO_Image.data_id.in_(dataid_set)).all()
                            items_to_process = []
                            for image in sub_results:
                                # Logic for assembling the 'item' dictionary
                                item = {
                                    "id": image.id,
                                    "dataId": image.data_id,

                                    "taskId": image.task_id,
                                    "fileName": image.file_name,
                                    "dataPath": image.data_path,
                                    "dataSize": image.data_size,

                                    "satelliteId": image.satellite_id,
                                    "sensorId": image.sensor_id,

                                    "productLevel": image.product_level,
                                    "productType": image.product_type,
                                    "productId": image.product_id,
                                    "productDate": image.product_date.isoformat() if image.product_date else None,
                                    "imageStartDate": image.image_start_date.isoformat() if image.image_start_date else None,
                                    "imageEndDate": image.image_end_date.isoformat() if image.image_end_date else None,
                                    "imageQuality": image.image_quality,
                                    "imageMode": image.image_mode,

                                    "recStationId": image.rec_station_id,
                                    "orbitId": image.orbit_id,
                                    "obsPlanId": image.obs_plan_id,
                                    "rollAngle": image.roll_angle,
                                    "pitchAngle": image.pitch_angle,
                                    "yawAngle": image.yaw_angle,
                                    "sceneId": image.scene_id,
                                    "sunElevation": image.sun_elevation,
                                    "sunAzimuth": image.sun_azimuth,

                                    "archiveDate": image.archive_date.isoformat() if image.archive_date else None,
                                    "cloudPercent": image.cloud_percent,
                                    "favoritesFlag": image.favorites_flag,
                                    "recycleFlag": image.recycle_flag,
                                    "sensitiveFlag": image.sensitive_flag,
                                    "dssFlag": image.dss_flag,
                                    "idsFlag": image.ids_flag,

                                    "thumb": image.thumb,
                                    "thumbId": image.thumb_id,
                                    "browse": image.browse,
                                    "browseId": image.browse_id,

                                    "deadTime": image.dead_time,

                                    "createDept": image.create_dept,
                                    "createBy": image.create_by,
                                    "createTime": image.create_time.isoformat() if image.create_time else None,
                                    "updateBy": image.update_by,
                                    "updateTime": image.update_time.isoformat() if image.update_time else None,
                                    "insertTime": image.insert_time.isoformat() if image.insert_time else None,

                                    # 空间字段自定义解析
                                    "spatial": parse_geometry_field(image.spatial),

                                    "downloadCount": image.download_count,
                                    "downloadSize": image.download_size,

                                    "dataDetail": image.data_detail,
                                    "fusionMethod": image.fusion_method,
                                    "earthModel": image.earth_model,
                                    "pixelSpacing": image.pixel_spacing,
                                    "qualityProcessingTime": image.quality_processing_time.isoformat() if image.quality_processing_time else None,

                                    "stdDxy": image.std_dxy,
                                    "ce90Dxy": image.ce90_dxy,
                                    "avgDxy": image.avg_dxy,

                                    "colorDiffFlag": image.color_diff_flag,
                                    "colorDiffNums": image.color_diff_nums,
                                    "colorQualityGrade": image.color_quality_grade,

                                    "dataLoseFlag": image.data_lose_flag,
                                    "dataLoseNums": image.data_lose_nums,
                                    "dataQualityGrade": image.data_quality_grade,

                                    "saturationOverflowFlag": image.saturation_overflow_flag,
                                    "saturationOverflowNums": image.saturation_overflow_nums,
                                    "saturationQualityGrade": image.saturation_quality_grade,

                                    "avgMtfH": image.avg_mtf_h,
                                    "avgMtfV": image.avg_mtf_v,
                                    "avgSnr": image.avg_snr,

                                    "qualityDetail": image.quality_detail,
                                    "sarDetail": image.sar_detail,

                                    "centerLatitude": image.center_latitude,
                                    "centerLongitude": image.center_longitude,
                                    "upperLeftLatitude": image.upper_left_latitude,
                                    "upperLeftLongitude": image.upper_left_longitude,
                                    "upperRightLatitude": image.upper_right_latitude,
                                    "upperRightLongitude": image.upper_right_longitude,
                                    "lowerLeftLatitude": image.lower_left_latitude,
                                    "lowerLeftLongitude": image.lower_left_longitude,
                                    "lowerRightLatitude": image.lower_right_latitude,
                                    "lowerRightLongitude": image.lower_right_longitude,

                                    "segmentId": image.segment_id,
                                    "orderId": image.order_id,
                                    "jobId": image.job_id,
                                    "countryFlag": image.country_flag,
                                    "provinceFlag": image.province_flag,
                                    "cityFlag": image.city_flag,
                                    "scenePath": image.scene_path,
                                    "sceneRow": image.scene_row,
                                    "l0DataId": image.l0_data_id,
                                    "rawDataId": image.raw_data_id,
                                    "dmsStoreFlag": image.dms_store_flag,
                                    "existFlag": image.exist_flag,

                                    "areaTarget": image.area_target,
                                    "targetName": image.target_name,
                                    "isProcessed": image.isProcessed,
                                    "geTerrainType": image.geTerrainType,
                                    "geLandCover": image.geLandCover,
                                    "geNaturalGeoEntities": image.geNaturalGeoEntities,
                                    "kaAreaCategory": image.kaAreaCategory,
                                    "targetType": image.targetType,
                                    "kafcFacilityCategory": image.kafcFacilityCategory,
                                    "targetsState": image.targetsState,
                                    "targetsPosition": image.targetsPosition,
                                    "description": image.description,

                                    "fileId": image.file_id,
                                    "mgrsGrids": image.mgrs_grids,
                                    "outpuPath": image.outpuPath,
                                    "interpreted": image.interpreted,
                                }
                                items_to_process.append(item)

                            # In-memory filtering logic
                            start_filter = end_filter = None
                            if isinstance(filter_params.get('imageDate_'), list) and len(
                                    filter_params['imageDate_']) == 2:
                                try:
                                    start_filter = datetime.fromisoformat(filter_params['imageDate_'][0])
                                    end_filter = datetime.fromisoformat(filter_params['imageDate_'][1])
                                except (ValueError, TypeError):
                                    pass

                            product_level_val = filter_params.get('productLevel')
                            satellite_id_val = filter_params.get('satelliteId')
                            product_type_val = filter_params.get('productType')
                            sensor_id_val = filter_params.get('sensorId')

                            filtered_final = []
                            for item in items_to_process:
                                if start_filter and end_filter:
                                    create_time_str = item.get('imageStartDate')
                                    if not create_time_str: continue
                                    try:
                                        create_dt = datetime.fromisoformat(create_time_str)
                                        if not (start_filter <= create_dt <= end_filter): continue
                                    except (ValueError, TypeError):
                                        continue
                                if product_level_val is not None and str(item.get('productLevel')) != str(
                                    product_level_val): continue
                                if satellite_id_val is not None and str(item.get('satelliteId')) != str(
                                    satellite_id_val): continue
                                if product_type_val is not None and str(item.get('productType')) != str(
                                    product_type_val): continue
                                if sensor_id_val is not None and str(item.get('sensorId')) != str(
                                    sensor_id_val): continue
                                filtered_final.append(item)
                            all_items.extend(filtered_final)

            # --- fdl_product_information (8, 9) ---
            if any(dt in data_types for dt in [8, 9]) and loop_params.get('id'):
                rels = DWD_Task_Rel.query.filter_by(data_id=loop_params['id'],
                                                    data_type=loop_params.get('currentDataType')).all()
                if rels:
                    taskid_set = {rel.task_id for rel in rels if rel.task_id is not None}
                    if taskid_set:
                        target_data_types = [dt for dt in data_types if dt in [8, 9]]
                        rel_query = DWD_Task_Rel.query.filter(DWD_Task_Rel.task_id.in_(taskid_set),
                                                              DWD_Task_Rel.data_type.in_(target_data_types))
                        if loop_params.get('start') and loop_params.get('end'):
                            rel_query = rel_query.filter(
                                DWD_Task_Rel.data_date.between(loop_params['start'], loop_params['end']))
                        dataid_set = {rel.data_id for rel in rel_query.all() if rel.data_id is not None}
                        if dataid_set:
                            sub_results = fdl_product_information.query.filter(
                                fdl_product_information.data_id.in_(dataid_set)).all()
                            items_to_process = []
                            for record in sub_results:
                                # Logic for assembling the 'item' dictionary
                                item = {
                                    "id": record.id,
                                    "dataId": record.data_id,
                                    "satelliteId": record.satellite_id,
                                    "sensorId": record.sensor_id,
                                    "productName": record.product_name,
                                    "productType": record.product_type,
                                    "targetType": record.target_type,
                                    "taskCategory": record.task_category,
                                    "metaTaskId": record.meta_task_id,
                                    "productionDate": record.product_date.isoformat() if record.product_date else None,
                                    "centerLatitude": record.center_latitude,
                                    "centerLongitude": record.center_longitude,
                                    "productId": record.product_id,
                                    "dataSize": record.data_size,

                                    # 四角坐标
                                    "lowerLeftLongitude": record.lower_left_longitude,
                                    "lowerLeftLatitude": record.lower_left_latitude,
                                    "upperLeftLongitude": record.upper_left_longitude,
                                    "upperLeftLatitude": record.upper_left_latitude,
                                    "upperRightLongitude": record.upper_right_longitude,
                                    "upperRightLatitude": record.upper_right_latitude,
                                    "lowerRightLongitude": record.lower_right_longitude,
                                    "lowerRightLatitude": record.lower_right_latitude,

                                    "coordinateSystem": record.coordinate_system,
                                    "imageStartDate": record.image_start_date.isoformat() if record.image_start_date else None,
                                    "archiveDate": record.archive_date.isoformat() if record.archive_date else None,

                                    "favoritesFlag": record.favorites_flag,
                                    "recycleFlag": record.recycle_flag,
                                    "dataPath": record.data_path,
                                    "thumb": record.thumb,
                                    "thumbId": record.thumb_id,
                                    "browse": record.browse,
                                    "browseId": record.browse_id,
                                    "deadTime": record.dead_time,

                                    "sensitiveFlag": record.sensitive_flag,
                                    "dssFlag": record.dss_flag,
                                    "idsFlag": record.ids_flag,
                                    "taskId": record.task_id,
                                    "spatial": parse_geometry_field(record.spatial),
                                    "downloadCount": record.download_count,
                                    "downloadSize": record.download_size,
                                    "dataDetail": record.data_detail,
                                    "overdueTime": record.overdue_time.isoformat() if record.overdue_time else None,

                                    "createDept": record.create_dept,
                                    "createBy": record.create_by,
                                    "createTime": record.create_time.isoformat() if record.create_time else None,
                                    "updateBy": record.update_by,
                                    "updateTime": record.update_time.isoformat() if record.update_time else None,

                                    "description": record.description,
                                    "orderId": record.order_id,
                                    "jobId": record.job_id,

                                    "countryFlag": record.country_flag,
                                    "provinceFlag": record.province_flag,
                                    "cityFlag": record.city_flag,

                                    "fileName": record.file_name,
                                    "dmsStoreFlag": record.dms_store_flag,
                                    "imageId": record.image_id,

                                    "existFlag": record.exist_flag,
                                    "qualityFailedFlag": record.quality_failed_flag,
                                    "station": record.station,
                                    "targetId": record.target_id,
                                    "crossSiteBackup": record.cross_site_backup,

                                    "imageMode": record.image_mode,
                                    "productLevel": record.product_level,
                                    "areaTarget": record.area_target,
                                    "targetName": record.target_name,
                                    "targetTypeCustom": record.targetType,
                                    "equipmentFacilityInfo": record.equipment_facility_info,
                                    "interpreted": record.interpreted,
                                    "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                                    "fileId": record.file_id,
                                    "mgrsGrids": record.mgrs_grids,
                                    "associationTag": record.associationTag,
                                    "batchJobId": record.batch_job_id,
                                    "batchJobTime": record.batch_job_time.isoformat() if record.batch_job_time else None,
                                    "pkId": record.pk_id,

                                    "dataQualityResult": record.data_quality_result,
                                    "dataQualityGfxjcResult": record.data_quality_gfxjc_result,
                                    "dataQualityRangeResult": record.data_quality_range_result,
                                    "dataQualityYzxResult": record.data_quality_yzx_result,
                                }
                                items_to_process.append(item)

                            # In-memory filtering logic
                            image_date_filter = filter_params.get("imageDate_")
                            if isinstance(image_date_filter, list) and len(image_date_filter) == 2:
                                try:
                                    start_filter = datetime.fromisoformat(image_date_filter[0])
                                    end_filter = datetime.fromisoformat(image_date_filter[1])
                                    items_to_process = [x for x in items_to_process if x.get(
                                        "imageStartDate") and start_filter <= datetime.fromisoformat(
                                        x["imageStartDate"]) <= end_filter]
                                except (ValueError, TypeError):
                                    pass

                            if filter_params.get('satelliteId'):
                                items_to_process = [x for x in items_to_process if
                                                    str(x.get('satelliteId')) == str(filter_params.get('satelliteId'))]
                            if filter_params.get('targetType'):
                                items_to_process = [x for x in items_to_process if
                                                    str(x.get('targetType')) == str(filter_params.get('targetType'))]
                            if filter_params.get('sensorId'):
                                items_to_process = [x for x in items_to_process if
                                                    str(x.get('sensorId')) == str(filter_params.get('sensorId'))]

                            all_items.extend(items_to_process)

            # --- fdl_fixed_target (10) ---
            if 10 in data_types and loop_params.get('id'):
                rels = DWD_Fixed_Target_Rel.query.filter_by(DataID=loop_params['id'],
                                                            DataType=loop_params.get('currentDataType')).all()
                if rels:
                    TargetId_set = {rel.TargetID for rel in rels if rel.TargetID is not None}
                    if TargetId_set:
                        sub_query = fdl_fixed_target.query.filter(fdl_fixed_target.id.in_(TargetId_set))
                        # Note: DWD_Fixed_Target_Rel may not have a date column, so date filtering might need adjustment
                        # if loop_params.get('start') and loop_params.get('end'): ...
                        sub_results = sub_query.all()
                        items_to_process = []
                        for record in sub_results:
                            item = {
                                "id": record.id,
                                "fixedTargetCode": record.fixed_target_code,
                                "fixedTargetName": record.fixed_target_name,
                                "fixedTargetArea": record.fixed_target_area,
                                "fixedVersionId": record.fixed_version_id,
                                "editDate": record.edit_date.isoformat() if record.edit_date else None,
                                "isAvailable": record.is_available,
                                "color": record.color,
                                "remark": record.remark,
                                "attention": record.attention,
                                "source": record.source,
                                "targetAlt": record.target_alt,
                                "targetType": record.target_type,
                                "targetCountry": record.target_country,
                                "targetTopography": record.target_topography,
                                "geom": parse_geometry_field(record.geom),
                                "targetConfigId": record.target_config_id,
                                "createTime": record.create_time.isoformat() if record.create_time else None,
                                "alertNum": record.alert_num,
                                "fixedFunction": record.fixed_function,
                                "fixedProperty": record.fixed_property,
                                "fixedTargetNameAr": record.fixed_target_name_ar,
                                "targetLevel": record.target_level,
                                "targetKnowledge": record.target_knowledge,
                                "imageId": record.image_id,
                                "aliasNameList": record.alias_name_list,
                                "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                                "fileId": record.file_id,  # Added file_id field
                                "mgrsGrids": record.mgrs_grids,  # Added mgrs_grids field
                                "associationTag": record.associationTag  # Added associationTag field
                            }
                            items_to_process.append(item)

                        # In-memory filtering
                        if filter_params.get("fixedTargetCode"):
                            items_to_process = [it for it in items_to_process if
                                                it.get("fixedTargetCode") == filter_params["fixedTargetCode"]]
                        if filter_params.get("fixedTargetName"):
                            items_to_process = [it for it in items_to_process if
                                                filter_params["fixedTargetName"] in it.get("fixedTargetName", "")]
                        # ... other filters
                        if isinstance(filter_params.get("editDate_"), list):
                            try:
                                start_time = datetime.fromisoformat(filter_params["editDate_"][0])
                                end_time = datetime.fromisoformat(filter_params["editDate_"][1])
                                items_to_process = [it for it in items_to_process if
                                                    it.get("editDate") and start_time <= datetime.fromisoformat(
                                                        it["editDate"]) <= end_time]
                            except (ValueError, TypeError):
                                pass
                        all_items.extend(items_to_process)

            # --- ods_rs_target_sample_image (12) ---
            if 12 in data_types and loop_params.get('id'):
                rels = DWD_Task_Rel.query.filter_by(data_id=loop_params['id'],
                                                    data_type=loop_params.get('currentDataType')).all()
                if rels:
                    taskid_set = {rel.task_id for rel in rels if rel.task_id is not None}
                    if taskid_set:
                        rel_query = DWD_Task_Rel.query.filter(DWD_Task_Rel.task_id.in_(taskid_set),
                                                              DWD_Task_Rel.data_type == 12)
                        if loop_params.get('start') and loop_params.get('end'):
                            rel_query = rel_query.filter(
                                DWD_Task_Rel.data_date.between(loop_params['start'], loop_params['end']))
                        dataid_set = {rel.data_id for rel in rel_query.all() if rel.data_id is not None}
                        if dataid_set:
                            sub_results = ods_rs_target_sample_image.query.filter(
                                ods_rs_target_sample_image.sample_image_id.in_(dataid_set)).all()
                            items_to_process = []
                            for record in sub_results:
                                # Assemble item dictionary
                                item = {
                                    "id": record.id,
                                    "sampleImageId": record.sample_image_id,
                                    "srcImageId": record.src_image_id,
                                    "sampleImageRelativeLocation": record.sample_image_relative_location,
                                    "imageChannel": record.image_channel,
                                    "imageWidth": record.image_width,
                                    "imageHeight": record.image_height,
                                    "centerX": record.center_x,
                                    "centerY": record.center_y,
                                    "imageAngle": record.image_angle,
                                    "imageGeoWkt": record.image_geo_wkt,
                                    "points": record.points,
                                    "slicePoints": record.slice_points,
                                    "level": record.level,
                                    "suitableDirection": record.suitable_direction,
                                    "typical": record.typical,
                                    "state": record.state,
                                    "background": record.background,
                                    "tiffSliceDirMap": record.tiff_slice_dir_map,
                                    "sampleJson": record.sample_json,
                                    "jsonReserved": record.json_reserved,
                                    "intReserved": record.int_reserved,
                                    "charReserved": record.char_reserved,
                                    "auditStatus": record.audit_status,
                                    "auditor": record.auditor,
                                    "auditTime": record.audit_time.isoformat() if record.audit_time else None,
                                    "auditFailReason": record.audit_fail_reason,
                                    "createTime": record.create_time.isoformat() if record.create_time else None,
                                    "createUserId": record.create_user_id,
                                    "lastModifyTime": record.last_modifytime.isoformat() if record.last_modifytime else None,
                                    "lastModifyUserId": record.last_modify_user_id,
                                    "targetLevelId": record.target_level_id,
                                    "isDelete": record.is_delete,
                                    "taskId": record.task_id,
                                    "imageLabel": record.image_label,
                                    "factorLabel": record.factor_label,
                                    "historicalSamples": record.historical_samples,
                                    "azimuthAngle": record.azimuth_angle,
                                    "incidentAngle": record.incident_angle,
                                    "levelFirst": record.level_first,
                                    "levelSecond": record.level_second,
                                    "levelThird": record.level_third,
                                    "levelFourth": record.level_fourth,
                                    "levelFifth": record.level_fifth,
                                    "levelAll": record.level_all,
                                    "imagePhysicalHeight": record.image_physical_height,
                                    "imagePhysicalWidth": record.image_physical_width,
                                    "movementSpeed": record.movement_speed,
                                    "movementDirection": record.movement_direction,
                                    "workingCondition": record.working_condition,
                                    "imageState": record.image_state,
                                    "opticalCamouflage": record.optical_camouflage,
                                    "coveringSituation": record.covering_situation,
                                    "infraredCamouflage": record.infrared_camouflage,
                                    "sarCamouflage": record.sar_camouflage,
                                    "hyperSpectralCamouflage": record.hyper_spectral_camouflage,
                                    "atmosphericAttenuation": record.atmospheric_attenuation,
                                    "smokeType": record.smoke_type,
                                    "terrestrialEnvironment": record.terrestrial_environment,
                                    "objectName": record.object_name,
                                    "insertTime": record.insert_time.isoformat() if record.insert_time else None,
                                    "mgrsGrids": record.mgrs_grids,
                                    "associationTag": record.associationTag,
                                    "batchJobId": record.batch_job_id,
                                    "batchJobTime": record.batch_job_time.isoformat() if record.batch_job_time else None,
                                    "pkId": record.pk_id
                                }
                                items_to_process.append(item)

                            # In-memory filtering
                            if filter_params.get("sampleImageId") is not None:
                                items_to_process = [it for it in items_to_process if
                                                    str(it.get("sampleImageId")) == str(
                                                        filter_params.get("sampleImageId"))]
                            # ... other filters
                            if isinstance(filter_params.get("auditDate_"), list):
                                try:
                                    start_time = datetime.fromisoformat(filter_params["auditDate_"][0])
                                    end_time = datetime.fromisoformat(filter_params["auditDate_"][1])
                                    items_to_process = [it for it in items_to_process if
                                                        it.get("auditTime") and start_time <= datetime.fromisoformat(
                                                            it["auditTime"]) <= end_time]
                                except (ValueError, TypeError):
                                    pass
                            all_items.extend(items_to_process)

            # --- FDL_AREA_TARGET (16) ---
            if 16 in data_types and loop_params.get('id'):
                rels = DWD_Area_Target_Rel.query.filter_by(DataID=loop_params['id'],
                                                           DataType=loop_params.get('currentDataType')).all()
                if rels:
                    TargetId_set = {rel.TargetID for rel in rels if rel.TargetID is not None}
                    if TargetId_set:
                        sub_results = FDL_AREA_TARGET.query.filter(FDL_AREA_TARGET.id.in_(TargetId_set)).all()
                        items_to_process = []
                        for record in sub_results:
                            item = {
                                "id": record.id,
                                "areaCode": record.area_code,
                                "areaName": record.area_name,
                                "areaType": record.area_type,
                                "areaVersionId": record.area_version_id,
                                "editDate": record.edit_date.isoformat() if record.edit_date else None,
                                "isAvailable": record.is_available,
                                "sectorArea": float(record.sector_area) if record.sector_area is not None else None,
                                "remark": record.remark,
                                "attention": record.attention,
                                "source": record.source,
                                "color": record.color,
                                "region": record.region,
                                "createTime": record.create_time.isoformat() if record.create_time else None,
                                "geom": parse_geometry_field(record.geom),
                                "alertNum": record.alert_num,
                                "areaAlias": record.area_alias,
                                "areaAliasList": record.area_alias_list,
                                "insertTime": record.insert_time.isoformat() if record.insert_time else None
                            }
                            items_to_process.append(item)

                        # In-memory filtering
                        # ...
                        all_items.extend(items_to_process)

        # 4. Final Aggregation and Pagination
        control_params = params.get('control', {})
        page = control_params.get('pageNo', control_params.get('page', 1))
        page_size = control_params.get('pageSize', 5)

        total_count = len(all_items)
        start_index = (page - 1) * page_size
        paginated_items = all_items[start_index: start_index + page_size]

        return jsonify({
            "data": {
                "items": paginated_items,
                "pagination": {"total": total_count, "page": page, "pageSize": page_size}
            },
            "code": 200,
            "message": "success"
        })

    except Exception as e:
        print(f"An internal error occurred: {e}")
        print(traceback.format_exc())
        return jsonify({"code": 500, "message": "Internal Server Error"}), 500


@ar_bp.route('/mgrs-grid-statistics', methods=['POST'])
def query_mgrs_grid_statistics():
    """
    根据MGRS网格编码查询统计数据。
    - [已更新] typeName 在每次请求时从数据库动态加载。
    - 返回结果包括 count, dataType, 和 typeName。
    - 仅当记录数大于0时，才返回该项。
    """
    try:
        # ----------------------------
        # 1. 参数校验
        # ----------------------------
        params = request.get_json()
        if not params:
            return jsonify({"code": 400, "message": "请求体必须是JSON格式"}), 400
        mgrs_code = params.get('mgrs')
        if not mgrs_code:
            return jsonify({"code": 400, "message": "参数 'mgrs' 是必需的"}), 400

        # --- [核心修改 1] 将数据库查询逻辑移入函数内部 ---
        # 每次调用接口时，都重新查询 dwd_datatype 表来构建映射
        all_datatypes = DwdDatatype.query.all()
        TYPE_NAME_MAP = {record.id: record.name for record in all_datatypes}

        # ----------------------------
        # 2. 模型配置
        # ----------------------------
        MODEL_CONFIG = [
            {'dataType': 1, 'model': dwd_mgrs_grids_count_sur_production},
            {'dataType': 2, 'model': dwd_mgrs_grids_count_msg_cf},
            {'dataType': 4, 'model': dwd_mgrs_grids_count_msg_sl_plan},
            {'dataType': 6, 'model': dwd_mgrs_grids_count_web_crawled},
            {'dataType': 7, 'model': dwd_mgrs_grids_count_eo_image},
            {'dataType': 8, 'model': dwd_mgrs_grids_count_product_information},
            {'dataType': 10, 'model': dwd_mgrs_grids_count_fixed_target},
            {'dataType': 12, 'model': dwd_mgrs_grids_count_rs_target_sample_image},
            {'dataType': 13, 'model': dwd_mgrs_grids_count_meta_event},
            {'dataType': 14, 'model': dwd_mgrs_grids_count_ais_ship},
            {'dataType': 16, 'model': dwd_mgrs_grids_count_area_target},
        ]

        # ----------------------------
        # 3. 循环查询并收集结果
        # ----------------------------
        all_items = []
        for config in MODEL_CONFIG:
            Model = config['model']
            data_type_id = config['dataType']

            count = db.session.query(Model.id).filter(Model.mgrsGrids == mgrs_code).count()

            if count > 0:
                # --- [核心修改 2] 从本次请求生成的 TYPE_NAME_MAP 中动态获取 typeName ---
                type_name = TYPE_NAME_MAP.get(data_type_id, "Unknown Type")

                all_items.append({
                    "dataType": data_type_id,
                    "typeName": type_name,
                    "count": count
                })

        # 4. 返回所有结果
        return jsonify({
            "data": {"items": all_items},
            "code": 200,
            "message": "success"
        })

    except Exception as e:
        print(f"查询空间网格统计数据时发生内部错误: {e}")
        print(traceback.format_exc())
        return jsonify({"code": 500, "message": "Internal Server Error"}), 500

@ar_bp.route('/mgrs', methods=['POST'])
def query_mgrs():
    """
    [最终版] 根据 MGRS 网格码和 dataType 列表，进行直接的空间关联查询。
    查询逻辑: mgrs + dataType -> dwd_* 表 -> dataId 列表 -> 子表 -> 详细数据
    返回的字段结构根据每个 dataType 的预定义模板进行精确映射。
    """

    def map_sur_production_record(record):
        """dataType: 1 (FDL_SUR_PRODUCTION) 的精确字段映射"""
        return {
            "id": record.id,
            "dataId": record.data_id,
            "satelliteId": record.satellite_id,
            "sensorId": record.sensor_id,
            "graphName": record.graph_name,
            "imageStartDate": record.image_start_date.isoformat() if record.image_start_date else None,
            "imageEndDate": record.image_end_date.isoformat() if record.image_end_date else None,
            "productionStation": record.production_station,
            "dataFormat": record.data_format,
            "productDate": record.product_date.isoformat() if record.product_date else None,
            "imageMode": record.image_mode,
            "centerLatitude": record.center_latitude,
            "centerLongitude": record.center_longitude,
            "productId": record.product_id,
            "dataSize": record.data_size,
            "lowerLeftLongitude": record.lower_left_longitude,
            "lowerLeftLatitude": record.lower_left_latitude,
            "upperLeftLongitude": record.upper_left_longitude,
            "upperLeftLatitude": record.upper_left_latitude,
            "upperRightLongitude": record.upper_right_longitude,
            "upperRightLatitude": record.upper_right_latitude,
            "lowerRightLongitude": record.lower_right_longitude,
            "lowerRightLatitude": record.lower_right_latitude,
            "datum": record.datum,
            "heightDatum": record.height_datum,
            "archiveDate": record.archive_date.isoformat() if record.archive_date else None,
            "favoritesFlag": record.favorites_flag,
            "recycleFlag": record.recycle_flag,
            "dataPath": record.data_path,
            "thumb": record.thumb,
            "thumbId": record.thumb_id,
            "browse": record.browse,
            "browseId": record.browse_id,
            "deadTime": record.dead_time,
            "sensitiveFlag": record.sensitive_flag,
            "dssFlag": record.dss_flag,
            "idsFlag": record.ids_flag,
            "taskId": record.task_id,
            "spatial": parse_geometry_field(record.spatial),
            "downloadCount": record.download_count,
            "downloadSize": record.download_size,
            "dataDetail": record.data_detail,
            "overdueTime": record.overdue_time.isoformat() if record.overdue_time else None,
            "createDept": record.create_dept,
            "createBy": record.create_by,
            "createTime": record.create_time.isoformat() if record.create_time else None,
            "updateBy": record.update_by,
            "updateTime": record.update_time.isoformat() if record.update_time else None,
            "countryFlag": record.country_flag,
            "provinceFlag": record.province_flag,
            "cityFlag": record.city_flag,
            "areaTarget": record.area_target,
            "targetName": record.target_name,
            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
            "productLevel": record.product_level,
            "pixelSpacing": record.pixel_spacing,
            "orderId": record.order_id,
            "fileName": record.file_name,
            "jobId": record.job_id,
            "dmsStoreFlag": record.dms_store_flag,
            "fileId": record.file_id,
            "mgrsGrids": record.mgrs_grids,
            "associationTag": record.associationTag,
            "batchJobId": record.batch_job_id,
            "batchJobTime": record.batch_job_time.isoformat() if record.batch_job_time else None,
            "pkId": record.pk_id,
            "dataQualityResult": record.data_quality_result,
            "dataQualityGfxjcResult": record.data_quality_gfxjc_result,
            "dataQualityRangeResult": record.data_quality_range_result,
            "dataQualityNullResult": record.data_quality_null_result,
            "dataQualityYzxResult": record.data_quality_yzx_result
        }

    def map_msg_cf_record(record):
        return {
            "id": record.id,
            "orderId": record.orderId,
            "orderName": record.orderName,
            "operatorName": record.operatorName,
            "userName": record.userName,
            "satelliteId": record.satelliteId,
            "cameraId": record.cameraId,
            "orderLevel": record.orderLevel,
            "orderPriority": record.orderPriority,
            "acquisitionType": record.acquisitionType,
            "imageMode": record.imageMode,
            "observationNo": record.observationNo,
            "gatherStartTime": record.gatherStartTime.isoformat() if record.gatherStartTime else None,
            "gatherEndTime": record.gatherEndTime.isoformat() if record.gatherEndTime else None,
            "maxAverageCloud": record.maxAverageCloud,
            "satPassType": record.satPassType,
            "isQuickProcess": record.isQuickProcess,
            "allowMerge": record.allowMerge,
            "targetCount": record.targetCount,
            "maxRollAngle": float(record.maxRollAngle) if record.maxRollAngle else None,
            "maxPitchAngle": float(record.maxPitchAngle) if record.maxPitchAngle else None,
            "combineAngle": float(record.combineAngle) if record.combineAngle else None,
            "overlapRate": record.overlapRate,
            "targetId": record.targetId,
            "targetName": record.targetName,
            "areaLeftUpLon": record.areaLeftUpLon,
            "areaLeftUpLat": record.areaLeftUpLat,
            "areaRightDownLon": record.areaRightDownLon,
            "areaRightDownLat": record.areaRightDownLat,
            "centerLon": record.centerLon,
            "centerLat": record.centerLat,
            "length": record.length,
            "forwardPitchAngle": record.forwardPitchAngle,
            "centerPitchAngle": record.centerPitchAngle,
            "backPitchAngle": record.backPitchAngle,
            "alongTrackLength": record.alongTrackLength,
            "centerModeArea": record.centerModeArea,
            "arrayAlgorithm": record.arrayAlgorithm,
            "framePerSecond": record.framePerSecond,
            "arrayExpoTime": record.arrayExpoTime,
            "azSidelobeSup": record.azSidelobeSup,
            "ambguitySup": record.ambguitySup,
            "multiLook": record.multiLook,
            "speckleSup": record.speckleSup,
            "videoProductResolution": record.videoProductResolution,
            "productLevel": record.productLevel,
            "earthModel": record.earthModel,
            "mapProjection": record.mapProjection,
            "resampleTechnique": record.resampleTechnique,
            "productType": record.productType,
            "sceneCount": record.sceneCount,
            "pgProductFormat": record.pgProductFormat,
            "taskType": record.taskType,
            "isAuto": record.isAuto,
            "productName": record.productName,
            "sectorName": record.sectorName,
            "cloudCoverage": record.cloudCoverage,
            "overlapDegree": record.overlapDegree,
            "overlapGProductAm": record.overlapGProductAm,
            "status": record.status,
            "reason": record.reason,
            "insertTime": record.insertTime.isoformat() if record.insertTime else None,
            "mgrsGrids": record.mgrsGrids
        }

    def map_sl_plan_record(record):
        return {
            "id": record.id,
            "planId": record.plan_id,
            "messageId": record.message_id,
            "messageType": record.message_type,
            "originator": record.originator,
            "recipient": record.recipient,
            "messageCreateTime": record.message_create_time.isoformat() if record.message_create_time else None,
            "taskId": record.task_id,
            "satelliteId": record.satellite_id,
            "cameraId": record.camera_id,
            "planStartTime": record.plan_start_time.isoformat() if record.plan_start_time else None,
            "planEndTime": record.plan_end_time.isoformat() if record.plan_end_time else None,
            "earliestSatTaskUpdateTime": record.earliest_sat_task_update_time.isoformat() if record.earliest_sat_task_update_time else None,
            "latestSatTaskUpdateTime": record.latest_sat_task_update_time.isoformat() if record.latest_sat_task_update_time else None,
            "isUrgentTask": record.is_urgent_task,
            "urgentTaskDeleteStartTime": record.urgent_task_delete_start_time.isoformat() if record.urgent_task_delete_start_time else None,
            "urgentTaskDeleteEndTime": record.urgent_task_delete_end_time.isoformat() if record.urgent_task_delete_end_time else None,
            "planningMode": record.planning_mode,
            "planCount": record.plan_count,
            "tmtcStationId": record.tmtc_station_id,
            "dataTransStationId": record.data_trans_station_id,
            "taskDataBlock": record.task_data_block,
            "workMode": record.work_mode,
            "targetType": record.target_type,
            "acquisitionProperty": record.acquisition_property,
            "dataTransProperty": record.data_trans_property,
            "orbitId": record.orbit_id,
            "metaTaskId": record.meta_task_id,
            "orderId": record.order_id,
            "targetId": record.target_id,
            "targetName": record.target_name,
            "surfaceReflectance": record.surface_reflectance,
            "imageStartTime": record.image_start_time.isoformat() if record.image_start_time else None,
            "imageEndTime": record.image_end_time.isoformat() if record.image_end_time else None,
            "imageMiddleTime": record.image_middle_time.isoformat() if record.image_middle_time else None,
            "storageFileId": record.storage_file_id,
            "storageDeleteId": record.storage_delete_id,
            "parameterId": record.parameter_id,
            "storageReplayFileId": record.storage_replay_file_id,
            "transmissionAntennaId": record.transmission_antenna_id,
            "stationId": record.station_id,
            "stationCoord": record.station_coord,
            "dataTransType": record.data_trans_type,
            "transStartTime": record.trans_start_time.isoformat() if record.trans_start_time else None,
            "transEndTime": record.trans_end_time.isoformat() if record.trans_end_time else None,
            "frameRate": record.frame_rate,
            "arrayExpoTime": record.array_expo_time,
            "isAutoSet": record.is_auto_set,
            "algorithmSwitch": record.algorithm_switch,
            "filterLevel": record.filter_level,
            "gainP": record.gain_p,
            "gainB1": record.gain_b1,
            "gainB2": record.gain_b2,
            "gainB3": record.gain_b3,
            "gainB4": record.gain_b4,
            "tdiP": record.tdi_p,
            "tdiB1": record.tdi_b1,
            "tdiB2": record.tdi_b2,
            "tdiB3": record.tdi_b3,
            "tdiB4": record.tdi_b4,
            "ck11P": record.ck11_p,
            "cb11P": record.cb11_p,
            "ck11B1": record.ck11_b1,
            "cb11B1": record.cb11_b1,
            "ck11B2": record.ck11_b2,
            "cb11B2": record.cb11_b2,
            "ck11B3": record.ck11_b3,
            "cb11B3": record.cb11_b3,
            "ck11B4": record.ck11_b4,
            "cb11B4": record.cb11_b4,
            "integrationTime": record.integration_time,
            "stripNum": record.strip_num,
            "reason": record.reason,
            "cancel": record.cancel,
            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
            "mgrsGrids": record.mgrs_grids
        }

    def map_web_crawled_record(record):
        """
        [新增] 专门用于 dataType: 6 (FDL_WEB_CRAWLED) 的精确字段映射函数。
        """
        return {
            "id": record.id,
            "dataId": record.data_id,
            "site": record.site,
            "source": record.source,
            "newsDate": record.news_date.isoformat() if record.news_date else None,
            "newsFilePath": record.news_file_path,
            "url": record.url,
            "title": record.title,
            "imageUrl": record.imageurl,  # 数据库是 imageurl，JSON 建议用 camelCase
            "abstract": record.abstract,
            "keywords": record.keywords,
            "description": record.description,
            "areaTarget": record.area_target,
            "targetName": record.target_name,
            "targetType": record.targetType,  # 数据库字段名已经是 camelCase
            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
            "fileId": record.file_id,
            "mgrsGrids": record.mgrs_grids,
            "associationTag": record.associationTag
        }

    def map_eo_image_record(record):
        """
        [新增] 专门用于 dataType: 7 (FDL_EO_Image) 的精确字段映射函数。
        """
        # 确保 parse_geometry_field 在此函数的作用域内可用
        # (因为它是在 query_mgrs 函数的顶层定义的)
        return {
            "id": record.id,
            "dataId": record.data_id,
            "taskId": record.task_id,
            "fileName": record.file_name,
            "dataPath": record.data_path,
            "dataSize": record.data_size,
            "satelliteId": record.satellite_id,
            "sensorId": record.sensor_id,
            "productLevel": record.product_level,
            "productType": record.product_type,
            "productId": record.product_id,
            "productDate": record.product_date.isoformat() if record.product_date else None,
            "imageStartDate": record.image_start_date.isoformat() if record.image_start_date else None,
            "imageEndDate": record.image_end_date.isoformat() if record.image_end_date else None,
            "imageQuality": record.image_quality,
            "imageMode": record.image_mode,
            "recStationId": record.rec_station_id,
            "orbitId": record.orbit_id,
            "obsPlanId": record.obs_plan_id,
            "rollAngle": record.roll_angle,
            "pitchAngle": record.pitch_angle,
            "yawAngle": record.yaw_angle,
            "sceneId": record.scene_id,
            "sunElevation": record.sun_elevation,
            "sunAzimuth": record.sun_azimuth,
            "archiveDate": record.archive_date.isoformat() if record.archive_date else None,
            "cloudPercent": record.cloud_percent,
            "favoritesFlag": record.favorites_flag,
            "recycleFlag": record.recycle_flag,
            "sensitiveFlag": record.sensitive_flag,
            "dssFlag": record.dss_flag,
            "idsFlag": record.ids_flag,
            "thumb": record.thumb,
            "thumbId": record.thumb_id,
            "browse": record.browse,
            "browseId": record.browse_id,
            "deadTime": record.dead_time,
            "createDept": record.create_dept,
            "createBy": record.create_by,
            "createTime": record.create_time.isoformat() if record.create_time else None,
            "updateBy": record.update_by,
            "updateTime": record.update_time.isoformat() if record.update_time else None,
            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
            "spatial": parse_geometry_field(record.spatial),
            "downloadCount": record.download_count,
            "downloadSize": record.download_size,
            "dataDetail": record.data_detail,
            "fusionMethod": record.fusion_method,
            "earthModel": record.earth_model,
            "pixelSpacing": record.pixel_spacing,
            "qualityProcessingTime": record.quality_processing_time.isoformat() if record.quality_processing_time else None,
            "stdDxy": record.std_dxy,
            "ce90Dxy": record.ce90_dxy,
            "avgDxy": record.avg_dxy,
            "colorDiffFlag": record.color_diff_flag,
            "colorDiffNums": record.color_diff_nums,
            "colorQualityGrade": record.color_quality_grade,
            "dataLoseFlag": record.data_lose_flag,
            "dataLoseNums": record.data_lose_nums,
            "dataQualityGrade": record.data_quality_grade,
            "saturationOverflowFlag": record.saturation_overflow_flag,
            "saturationOverflowNums": record.saturation_overflow_nums,
            "saturationQualityGrade": record.saturation_quality_grade,
            "avgMtfH": record.avg_mtf_h,
            "avgMtfV": record.avg_mtf_v,
            "avgSnr": record.avg_snr,
            "qualityDetail": record.quality_detail,
            "sarDetail": record.sar_detail,
            "centerLatitude": record.center_latitude,
            "centerLongitude": record.center_longitude,
            "upperLeftLatitude": record.upper_left_latitude,
            "upperLeftLongitude": record.upper_left_longitude,
            "upperRightLatitude": record.upper_right_latitude,
            "upperRightLongitude": record.upper_right_longitude,
            "lowerLeftLatitude": record.lower_left_latitude,
            "lowerLeftLongitude": record.lower_left_longitude,
            "lowerRightLatitude": record.lower_right_latitude,
            "lowerRightLongitude": record.lower_right_longitude,
            "segmentId": record.segment_id,
            "orderId": record.order_id,
            "jobId": record.job_id,
            "countryFlag": record.country_flag,
            "provinceFlag": record.province_flag,
            "cityFlag": record.city_flag,
            "scenePath": record.scene_path,
            "sceneRow": record.scene_row,
            "l0DataId": record.l0_data_id,
            "rawDataId": record.raw_data_id,
            "dmsStoreFlag": record.dms_store_flag,
            "existFlag": record.exist_flag,
            "areaTarget": record.area_target,
            "targetName": record.target_name,
            "isProcessed": record.isProcessed,
            "geTerrainType": record.geTerrainType,
            "geLandCover": record.geLandCover,
            "geNaturalGeoEntities": record.geNaturalGeoEntities,
            "kaAreaCategory": record.kaAreaCategory,
            "targetType": record.targetType,
            "kafcFacilityCategory": record.kafcFacilityCategory,
            "targetsState": record.targetsState,
            "targetsPosition": record.targetsPosition,
            "description": record.description,
            "fileId": record.file_id,
            "mgrsGrids": record.mgrs_grids,
            "outpuPath": record.outpuPath,
            "interpreted": record.interpreted,
            # --- 新增字段 ---
            "associationTag": record.associationTag,
            "batchJobId": record.batch_job_id,
            "batchJobTime": record.batch_job_time.isoformat() if record.batch_job_time else None,
            "parseSourceType": record.parse_source_type,
            "dataQualityResult": record.data_quality_result,
            "pkId": record.pk_id,
            "dqmUpdateTask": record.dqm_update_task,
            "dataQualityGfxjcResult": record.data_quality_gfxjc_result,
            "dataQualityRangeResult": record.data_quality_range_result,
            "dataQualityNullResult": record.data_quality_null_result,
            "dataQualityYzxResult": record.data_quality_yzx_result,
            "station": record.station,
            "targetId": record.target_id,
            "crossSiteBackup": record.cross_site_backup,
            "qualityFailedFlag": record.quality_failed_flag,
            "sceneCount": record.scene_count,
            "scenePathBias": record.scene_path_bias,
            "sceneRowBias": record.scene_row_bias,
        }

    def map_product_info_record(record):
        """
        [已更新] 专门用于 dataType: 8 (fdl_product_information) 的精确字段映射函数。
        - 新增字段: exist_flag, quality_failed_flag, station, target_id, cross_site_backup,
                   product_level, batch_job_id, batch_job_time, pk_id, data_quality_result,
                   data_quality_gfxjc_result, data_quality_range_result, data_quality_yzx_result
        """
        return {
            "id": record.id,
            "dataId": record.data_id,
            "satelliteId": record.satellite_id,
            "sensorId": record.sensor_id,
            "productName": record.product_name,
            "productType": record.product_type,
            "targetType": record.target_type,
            "taskCategory": record.task_category,
            "metaTaskId": record.meta_task_id,  # model中是meta_task_id
            "productDate": record.product_date.isoformat() if record.product_date else None,
            "centerLatitude": record.center_latitude,
            "centerLongitude": record.center_longitude,
            "productId": record.product_id,
            "dataSize": record.data_size,
            "lowerLeftLongitude": record.lower_left_longitude,
            "lowerLeftLatitude": record.lower_left_latitude,
            "upperLeftLongitude": record.upper_left_longitude,
            "upperLeftLatitude": record.upper_left_latitude,
            "upperRightLongitude": record.upper_right_longitude,
            "upperRightLatitude": record.upper_right_latitude,
            "lowerRightLongitude": record.lower_right_longitude,
            "lowerRightLatitude": record.lower_right_latitude,
            "coordinateSystem": record.coordinate_system,
            "imageStartDate": record.image_start_date.isoformat() if record.image_start_date else None,
            "archiveDate": record.archive_date.isoformat() if record.archive_date else None,
            "favoritesFlag": record.favorites_flag,
            "recycleFlag": record.recycle_flag,
            "dataPath": record.data_path,
            "thumb": record.thumb,
            "thumbId": record.thumb_id,
            "browse": record.browse,
            "browseId": record.browse_id,
            "deadTime": record.dead_time,
            "sensitiveFlag": record.sensitive_flag,
            "dssFlag": record.dss_flag,
            "idsFlag": record.ids_flag,
            "taskId": record.task_id,
            "spatial": parse_geometry_field(record.spatial),
            "downloadCount": record.download_count,
            "downloadSize": record.download_size,
            "dataDetail": record.data_detail,
            "overdueTime": record.overdue_time.isoformat() if record.overdue_time else None,
            "createDept": record.create_dept,
            "createBy": record.create_by,
            "createTime": record.create_time.isoformat() if record.create_time else None,
            "updateBy": record.update_by,
            "updateTime": record.update_time.isoformat() if record.update_time else None,
            "description": record.description,
            "orderId": record.order_id,
            "jobId": record.job_id,
            "countryFlag": record.country_flag,
            "provinceFlag": record.province_flag,
            "cityFlag": record.city_flag,
            "fileName": record.file_name,
            "dmsStoreFlag": record.dms_store_flag,
            "imageId": record.image_id,
            "areaTarget": record.area_target,
            "targetName": record.target_name,
            "targetTypeCustom": record.targetType,  # model中是targetType
            "equipmentFacilityInfo": record.equipment_facility_info,
            "interpreted": record.interpreted,
            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
            "fileId": record.file_id,
            "mgrsGrids": record.mgrs_grids,
            "associationTag": record.associationTag,
            "imageMode": record.image_mode,
            # --- 新增字段 ---
            "existFlag": record.exist_flag,
            "qualityFailedFlag": record.quality_failed_flag,
            "station": record.station,
            "targetId": record.target_id,
            "crossSiteBackup": record.cross_site_backup,
            "productLevel": record.product_level,
            "batchJobId": record.batch_job_id,
            "batchJobTime": record.batch_job_time.isoformat() if record.batch_job_time else None,
            "pkId": record.pk_id,
            "dataQualityResult": record.data_quality_result,
            "dataQualityGfxjcResult": record.data_quality_gfxjc_result,
            "dataQualityRangeResult": record.data_quality_range_result,
            "dataQualityYzxResult": record.data_quality_yzx_result
        }

    def map_fixed_target_record(record):
        """
        [已更新] 专门用于 dataType: 10 (fdl_fixed_target) 的精确字段映射函数。
        - 新增字段: fixed_type, mgrs_coordinate, thumb_path
        """
        return {
            "id": record.id,
            "fixedTargetCode": record.fixed_target_code,
            "fixedTargetName": record.fixed_target_name,
            "fixedTargetArea": record.fixed_target_area,
            "fixedVersionId": record.fixed_version_id,
            "editDate": record.edit_date.isoformat() if record.edit_date else None,
            "isAvailable": record.is_available,
            "color": record.color,
            "remark": record.remark,
            "attention": record.attention,
            "source": record.source,
            "targetAlt": record.target_alt,
            "targetType": record.target_type,
            "targetCountry": record.target_country,
            "targetTopography": record.target_topography,
            "geom": parse_geometry_field(record.geom),
            "targetConfigId": record.target_config_id,
            "createTime": record.create_time.isoformat() if record.create_time else None,
            "alertNum": record.alert_num,
            "fixedFunction": record.fixed_function,
            "fixedProperty": record.fixed_property,
            "fixedTargetNameAr": record.fixed_target_name_ar,
            "targetLevel": record.target_level,
            "targetKnowledge": record.target_knowledge,
            "imageId": record.image_id,
            "aliasNameList": record.alias_name_list,
            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
            "fileId": record.file_id,
            "mgrsGrids": record.mgrs_grids,
            "associationTag": record.associationTag,
            # --- 新增字段 ---
            "fixedType": record.fixed_type,
            "mgrsCoordinate": record.mgrs_coordinate,
            "thumbPath": record.thumb_path
        }

    def map_sample_image_record(record):
        """
        [已更新] 专门用于 dataType: 12 (ods_rs_target_sample_image) 的精确字段映射函数。
        - 新增字段: id, batch_job_id, batch_job_time, pk_id
        """
        return {
            # --- 新增字段 ---
            "id": record.id,
            "batchJobId": record.batch_job_id,
            "batchJobTime": record.batch_job_time.isoformat() if record.batch_job_time else None,
            "pkId": record.pk_id,
            # --- 原有字段 ---
            "sampleImageId": record.sample_image_id,
            "srcImageId": record.src_image_id,
            "sampleImageRelativeLocation": record.sample_image_relative_location,
            "imageChannel": record.image_channel,
            "imageWidth": record.image_width,
            "imageHeight": record.image_height,
            "centerX": record.center_x,
            "centerY": record.center_y,
            "imageAngle": record.image_angle,
            "imageGeoWkt": record.image_geo_wkt,
            "points": record.points,
            "slicePoints": record.slice_points,
            "level": record.level,
            "suitableDirection": record.suitable_direction,
            "typical": record.typical,
            "state": record.state,
            "background": record.background,
            "tiffSliceDirMap": record.tiff_slice_dir_map,
            "sampleJson": record.sample_json,
            "jsonReserved": record.json_reserved,
            "intReserved": record.int_reserved,
            "charReserved": record.char_reserved,
            "auditStatus": record.audit_status,
            "auditor": record.auditor,
            "auditTime": record.audit_time.isoformat() if record.audit_time else None,
            "auditFailReason": record.audit_fail_reason,
            "createTime": record.create_time.isoformat() if record.create_time else None,
            "createUserId": record.create_user_id,
            "lastModifyTime": record.last_modifytime.isoformat() if record.last_modifytime else None,
            "lastModifyUserId": record.last_modify_user_id,
            "targetLevelId": record.target_level_id,
            "isDelete": record.is_delete,
            "taskId": record.task_id,
            "imageLabel": record.image_label,
            "factorLabel": record.factor_label,
            "historicalSamples": record.historical_samples,
            "azimuthAngle": record.azimuth_angle,
            "incidentAngle": record.incident_angle,
            "levelFirst": record.level_first,
            "levelSecond": record.level_second,
            "levelThird": record.level_third,
            "levelFourth": record.level_fourth,
            "levelFifth": record.level_fifth,
            "levelAll": record.level_all,
            "imagePhysicalHeight": record.image_physical_height,
            "imagePhysicalWidth": record.image_physical_width,
            "movementSpeed": record.movement_speed,
            "movementDirection": record.movement_direction,
            "workingCondition": record.working_condition,
            "imageState": record.image_state,
            "opticalCamouflage": record.optical_camouflage,
            "coveringSituation": record.covering_situation,
            "infraredCamouflage": record.infrared_camouflage,
            "sarCamouflage": record.sar_camouflage,
            "hyperSpectralCamouflage": record.hyper_spectral_camouflage,
            "atmosphericAttenuation": record.atmospheric_attenuation,
            "smokeType": record.smoke_type,
            "terrestrialEnvironment": record.terrestrial_environment,
            "objectName": record.object_name,
            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
            "mgrsGrids": record.mgrs_grids,
            "associationTag": record.associationTag
        }

    def map_area_target_record(record):
        """
        [已更新] 专门用于 dataType: 16 (FDL_AREA_TARGET) 的精确字段映射函数。
        - 新增字段: file_id, mgrs_grids, associationTag, dqm_update_task
        """
        return {
            "id": record.id,
            "areaCode": record.area_code,
            "areaName": record.area_name,
            "areaType": record.area_type,
            "areaVersionId": record.area_version_id,
            "editDate": record.edit_date.isoformat() if record.edit_date else None,
            "isAvailable": record.is_available,
            "sectorArea": float(record.sector_area) if record.sector_area is not None else None,
            "remark": record.remark,
            "attention": record.attention,
            "source": record.source,
            "color": record.color,
            "region": record.region,
            "createTime": record.create_time.isoformat() if record.create_time else None,
            "geom": parse_geometry_field(record.geom),
            "alertNum": record.alert_num,
            "areaAlias": record.area_alias,
            "areaAliasList": record.area_alias_list,
            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
            # --- 新增字段 ---
            "fileId": record.file_id,
            "mgrsGrids": record.mgrs_grids,
            "associationTag": record.associationTag,
            "dqmUpdateTask": record.dqm_update_task
        }

    def map_meta_event_record(record):
        """
        [已更新] 专门用于 dataType: 13 (fdl_meta_event) 的精确字段映射函数。
        - 新增字段: data_id, eventTypeMain, eventTypeSub
        """
        return {
            "id": record.ID,
            "eventName": record.EventName,
            "abstract": record.Abstract,
            "keyWords": record.KeyWords,
            "areaTarget": record.area_target,
            "targetName": record.target_name,
            "targetType": record.targetType,
            "description": record.description,
            "startTime": record.StartTime.isoformat() if record.StartTime else None,
            "endTime": record.EndTime.isoformat() if record.EndTime else None,
            "dataSource": record.Datasource,
            "relDataId": record.RelDataId,
            "relDatabase": record.RelDatabase,
            "eventType": record.EventType,
            "relEventId": record.RelEventId,
            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
            "fileId": record.file_id,
            "mgrsGrids": record.mgrs_grids,
            "associationTag": record.associationTag,
            # --- 新增字段 ---
            "dataId": record.data_id,
            "eventTypeMain": record.EventTypeMain,
            "eventTypeSub": record.EventTypeSub
        }

    def map_ais_ship_record(record):
        """
        [已核对] 专门用于 dataType: 14 (ODS_AIS_SHIP_INFO) 的精确字段映射函数。
        (此函数已完整，无需修改)
        """
        return {
            "id": record.id,
            "shipId": record.shipId,
            "posTime": record.posTime,
            "lon": float(record.lon) if record.lon is not None else None,
            "lat": float(record.lat) if record.lat is not None else None,
            "sog": record.sog,
            "cog": record.cog,
            "heading": record.heading,
            "rot": record.rot,
            "aisNavStatus": record.aisNavStatus,
            "mmsi": record.mmsi,
            "shipnameEn": record.shipnameEn,
            "imo": record.imo,
            "callsign": record.callsign,
            "shiptype": record.shiptype,
            "length": record.length,
            "breadth": record.breadth,
            "eta": record.eta,
            "destPort": record.destPort,
            "draught": record.draught,
            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
            "fileId": record.file_id,
            "mgrsGrids": record.mgrs_grids,
            "associationTag": record.associationTag
        }

    try:
        # 1. 参数解析
        params = request.get_json()
        if not params:
            return jsonify({"code": 400, "message": "请求体必须是JSON格式"}), 400

        mgrs_code = params.get('mgrs')
        data_types = params.get('dataType', [])
        control_params = params.get('control', {})
        page = control_params.get('pageNo', 1)
        page_size = control_params.get('pageSize', 10)

        if not mgrs_code:
            return jsonify({"code": 400, "message": "参数 'mgrs' 是必需的"}), 400
        if not isinstance(data_types, list):
            return jsonify({"code": 400, "message": "参数 'dataType' 必须是一个列表"}), 400

        # 2. 统一的配置中心
        DATA_CONFIG = {
            1: {
                'dwd_model': dwd_mgrs_grids_count_sur_production,
                'sub_model': FDL_SUR_PRODUCTION,
                'sub_model_join_key': 'id',  # 子表用 id 关联
                'mapper': map_sur_production_record,
                'typeName': 'Surveying and Mapping Product Data'
            },
            2: {'dwd_model': dwd_mgrs_grids_count_msg_cf,
                'sub_model': ODS_MSG_CF,
                'sub_model_join_key': 'id',  # 子表用 id 关联
                'mapper': map_msg_cf_record,
                'typeName': 'Observation Requirement Data'},
            4: {
                'dwd_model': dwd_mgrs_grids_count_msg_sl_plan,
                'sub_model': ODS_MSG_SL_PLAN,
                'sub_model_join_key': 'id',  # 子表用 plan_id 关联
                'mapper': map_sl_plan_record,
                'typeName': 'Tracking and Reception Plan'
            },
            6: {
                'dwd_model': dwd_mgrs_grids_count_web_crawled,
                'sub_model': FDL_WEB_CRAWLED,
                'sub_model_join_key': 'id',
                'mapper': map_web_crawled_record,
                'typeName': 'Web Open Source Data'
            },
            7: {
                'dwd_model': dwd_mgrs_grids_count_eo_image,
                'sub_model': FDL_EO_Image,
                'sub_model_join_key': 'id',  # FDL_EO_Image 是用 data_id 关联
                'mapper': map_eo_image_record,
                'typeName': 'Optical Image Data'
            },
            8: {
                'dwd_model': dwd_mgrs_grids_count_product_information,
                'sub_model': fdl_product_information,
                'sub_model_join_key': 'id',  # fdl_product_information 是用 data_id 关联
                'mapper': map_product_info_record,
                'typeName': 'Intelligence Product'
            },
            10: {
                'dwd_model': dwd_mgrs_grids_count_fixed_target,
                'sub_model': fdl_fixed_target,
                'sub_model_join_key': 'id',  # fdl_fixed_target 是用 id 关联
                'mapper': map_fixed_target_record,
                'typeName': 'Stationary Target Knowledge'
            },

            12: {
                'dwd_model': dwd_mgrs_grids_count_rs_target_sample_image,
                'sub_model': ods_rs_target_sample_image,
                'sub_model_join_key': 'id',  # ods_rs_target_sample_image 是用 sample_image_id 关联
                'mapper': map_sample_image_record,
                'typeName': 'Target Sample Data'
            },
            13: {
                'dwd_model': dwd_mgrs_grids_count_meta_event,
                'sub_model': fdl_meta_event,
                'sub_model_join_key': 'ID',
                'mapper': map_meta_event_record,
                'typeName': 'Event'
            },
            14: {
                'dwd_model': dwd_mgrs_grids_count_ais_ship,
                'sub_model': ODS_AIS_SHIP_INFO,
                'sub_model_join_key': 'shipId',
                'mapper': map_ais_ship_record,
                'typeName': 'AIS Data'
            },
            16: {
                'dwd_model': dwd_mgrs_grids_count_area_target,
                'sub_model': FDL_AREA_TARGET,
                'sub_model_join_key': 'id',  # FDL_AREA_TARGET 是用 id 关联
                'mapper': map_area_target_record,
                'typeName': 'Area Target Knowledge'
            }
        }

        # 3. 执行统一的查询逻辑
        all_items = []
        types_to_query = data_types if data_types else DATA_CONFIG.keys()

        for dt in types_to_query:
            if dt not in DATA_CONFIG:
                print(f"警告：dataType {dt} 未配置，已跳过。")
                continue

            config = DATA_CONFIG[dt]
            DwdModel = config['dwd_model']
            SubModel = config['sub_model']
            mapper_func = config['mapper']
            sub_model_key_name = config['sub_model_join_key']

            # 步骤 1: 从 dwd 表获取 dataId 列表
            data_id_tuples = db.session.query(DwdModel.dataId).filter(DwdModel.mgrsGrids == mgrs_code).all()
            if not data_id_tuples:
                continue
            data_ids = [item[0] for item in data_id_tuples]

            # 步骤 2: 使用 dataId 列表查询子表
            sub_model_key_column = getattr(SubModel, sub_model_key_name)
            sub_results = SubModel.query.filter(sub_model_key_column.in_(data_ids)).all()

            # 步骤 3: 映射结果并聚合
            for record in sub_results:
                item = mapper_func(record)
                item['dataType'] = dt
                item['typeName'] = config['typeName']
                all_items.append(item)

        # 4. 分页并返回结果
        total_count = len(all_items)
        start_index = (page - 1) * page_size
        paginated_items = all_items[start_index: start_index + page_size]
        return jsonify({
            "data": {"items": paginated_items,
                     "pagination": {"total": total_count, "page": page, "pageSize": page_size}},
            "code": 200, "message": "success"
        })

    except Exception as e:
        print(f"MGRS查询时发生内部错误: {e}")
        print(traceback.format_exc())
        return jsonify({"code": 500, "message": "Internal Server Error"}), 500

@ar_bp.route('/external', methods=['POST'])
def query_external():
    """
    外部API转发接口
    将请求参数原封不动地转发到目标API
    """
    try:
        # 获取请求参数
        params = request.get_json()
        if not params:
            return jsonify({"code": 400, "message": "请求体必须是JSON格式"}), 400

        target_url = os.environ.get('MGRS_URL')
        if not target_url:
            return jsonify({"code": 503, "message": "未配置 MGRS 服务地址"}), 503

        # 设置请求头
        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }

        # 转发请求到目标API
        response = requests.post(
            target_url,
            json=params,
            headers=headers,
            timeout=10  # 设置30秒超时
        )

        # 检查响应状态
        if response.status_code != 200:
            return jsonify({
                "code": response.status_code,
                "message": f"目标API返回错误: {response.text}"
            }), response.status_code

        # 尝试解析目标API的响应
        try:
            response_data = response.json()
        except ValueError:
            # 如果目标API返回的不是JSON格式
            return jsonify({
                "code": 500,
                "message": "目标API返回的数据格式不正确"
            }), 500

        # 返回目标API的响应数据
        return jsonify(response_data)

    except requests.exceptions.Timeout:
        return jsonify({
            "code": 504,
            "message": "目标API请求超时"
        }), 504

    except requests.exceptions.ConnectionError:
        return jsonify({
            "code": 503,
            "message": "无法连接到目标API，请检查网络连接"
        }), 503

    except requests.exceptions.RequestException as e:
        return jsonify({
            "code": 500,
            "message": f"请求目标API时发生错误: {str(e)}"
        }), 500

    except Exception as e:
        print(f"API转发接口发生内部错误: {e}")
        print(traceback.format_exc())
        return jsonify({
            "code": 500,
            "message": "Internal Server Error"
        }), 500


from datetime import datetime
import pytz
from flask import request, jsonify
import traceback


# 请确保导入你的模型和数据库实例
# from your_models import DwdDatatype, dwd_mgrs_grids_count_sur_production, ...
# from your_db import db

@ar_bp.route('/mgrs-grid-statistics-datatype', methods=['POST'])
def query_mgrs_grid_statistics_datatype():
    """
    根据MGRS网格编码查询统计数据。
    - [已更新] 带时间参数(start/end)：从各 dwd_mgrs_grids_count_* 表查询
    - [已更新] 不带时间参数：直接从 dwd_mgrs_count 总表查询
    - typeName 从 dwd_datatype 表动态加载
    - 返回结果包括 count, dataType, typeName
    - 仅返回 count > 0 的项
    - 入参兼容 control 字段（无实际分页逻辑）
    """
    try:
        # ----------------------------
        # 1. 参数校验
        # ----------------------------
        params = request.get_json()
        if not params:
            return jsonify({"code": 400, "message": "请求体必须是JSON格式"}), 400

        # 核心必传参数
        mgrs_code = params.get('mgrs')
        if not mgrs_code:
            return jsonify({"code": 400, "message": "参数 'mgrs' 是必需的"}), 400

        # 兼容 control 字段（无实际分页逻辑）
        control_params = params.get('control', {})

        # 解析时间参数（可选）
        start_time = params.get('start')
        end_time = params.get('end')
        time_filter = False
        start_dt = None
        end_dt = None

        # 验证时间参数格式（必须同时传 start/end 或都不传）
        if start_time or end_time:
            if not (start_time and end_time):
                return jsonify({"code": 400, "message": "start和end参数必须同时提供"}), 400

            try:
                from dateutil import parser
                # 解析带时区的时间并统一移除时区（适配数据库字段）
                start_dt = parser.isoparse(start_time).replace(tzinfo=None)
                end_dt = parser.isoparse(end_time).replace(tzinfo=None)
                time_filter = True
            except Exception as e:
                return jsonify({"code": 400, "message": f"时间格式错误: {str(e)}"}), 400

        # --- 动态加载 typeName 映射关系 ---
        all_datatypes = DwdDatatype.query.all()
        TYPE_NAME_MAP = {record.id: record.name for record in all_datatypes}

        # ----------------------------
        # 2. 分支查询逻辑
        # ----------------------------
        all_items = []

        if time_filter:
            # --- 分支A：带时间参数 → 从各 dwd_mgrs_grids_count_* 表查询 ---
            MODEL_CONFIG = [
                {'dataType': 1, 'model': dwd_mgrs_grids_count_sur_production},
                {'dataType': 2, 'model': dwd_mgrs_grids_count_msg_cf},
                {'dataType': 4, 'model': dwd_mgrs_grids_count_msg_sl_plan},
                {'dataType': 6, 'model': dwd_mgrs_grids_count_web_crawled},
                {'dataType': 7, 'model': dwd_mgrs_grids_count_eo_image},
                {'dataType': 20, 'model': dwd_mgrs_grids_count_eo_image},
                {'dataType': 8, 'model': dwd_mgrs_grids_count_product_information},
                {'dataType': 9, 'model': dwd_mgrs_grids_count_product_information},
                {'dataType': 10, 'model': dwd_mgrs_grids_count_fixed_target},
                {'dataType': 12, 'model': dwd_mgrs_grids_count_rs_target_sample_image},
                {'dataType': 13, 'model': dwd_mgrs_grids_count_meta_event},
                {'dataType': 14, 'model': dwd_mgrs_grids_count_ais_ship},
                {'dataType': 16, 'model': dwd_mgrs_grids_count_area_target},
                {'dataType': 18, 'model': dwd_mgrs_grids_count_geopdf_parse},
            ]

            for config in MODEL_CONFIG:
                data_type_id = config['dataType']
                Model = config['model']

                # 构建查询条件：MGRS + 时间范围
                query = db.session.query(Model.id).filter(Model.mgrsGrids == mgrs_code)
                query = query.filter(
                    Model.dataTime >= start_dt,
                    Model.dataTime <= end_dt
                )

                # 统计数量
                count = query.count()

                # 仅返回 count > 0 的项
                if count > 0:
                    type_name = TYPE_NAME_MAP.get(data_type_id, "Unknown Type")
                    all_items.append({
                        "dataType": data_type_id,
                        "typeName": type_name,
                        "count": count
                    })

        else:
            # --- 分支B：不带时间参数 → 直接从 dwd_mgrs_count 总表查询 ---
            # 按 dataType 分组求和
            query = db.session.query(
                DwdMgrsCount.dataType,
                db.func.sum(DwdMgrsCount.count).label('total_count')
            ).filter(DwdMgrsCount.mgrsGrids == mgrs_code) \
             .group_by(DwdMgrsCount.dataType)

            results = query.all()

            # 处理查询结果
            for data_type_id, count in results:
                if count > 0:
                    type_name = TYPE_NAME_MAP.get(data_type_id, "Unknown Type")
                    all_items.append({
                        "dataType": data_type_id,
                        "typeName": type_name,
                        "count": count
                    })

        # 3. 返回结果（兼容control字段格式，无实际分页）
        return jsonify({
            "data": {
                "items": all_items,
                "pagination": {  # 保留分页结构，方便前端统一处理
                    "total": len(all_items),
                    "page": control_params.get('pageNo', 1),
                    "pageSize": control_params.get('pageSize', len(all_items))
                }
            },
            "code": 200,
            "message": "success"
        })

    except Exception as e:
        print(f"查询空间网格统计数据时发生内部错误: {e}")
        print(traceback.format_exc())
        return jsonify({"code": 500, "message": "Internal Server Error"}), 500

@ar_bp.route('/mgrs-datatype', methods=['POST'])
def query_mgrs_datatype():
    """
    [最终版] 根据 MGRS 网格码和 dataType 列表，进行直接的空间关联查询。
    查询逻辑: mgrs + dataType -> dwd_* 表 -> dataId 列表 -> 子表 -> 详细数据
    返回的字段结构根据每个 dataType 的预定义模板进行精确映射。
    """

    def map_sur_production_record(record):
        """dataType: 1 (FDL_SUR_PRODUCTION) 的精确字段映射"""
        return {
            "id": record.id,
            "dataId": record.data_id,
            "satelliteId": record.satellite_id,
            "sensorId": record.sensor_id,
            "graphName": record.graph_name,
            "imageStartDate": record.image_start_date.isoformat() if record.image_start_date else None,
            "imageEndDate": record.image_end_date.isoformat() if record.image_end_date else None,
            "productionStation": record.production_station,
            "dataFormat": record.data_format,
            "productDate": record.product_date.isoformat() if record.product_date else None,
            "imageMode": record.image_mode,
            "centerLatitude": record.center_latitude,
            "centerLongitude": record.center_longitude,
            "productId": record.product_id,
            "dataSize": record.data_size,
            "lowerLeftLongitude": record.lower_left_longitude,
            "lowerLeftLatitude": record.lower_left_latitude,
            "upperLeftLongitude": record.upper_left_longitude,
            "upperLeftLatitude": record.upper_left_latitude,
            "upperRightLongitude": record.upper_right_longitude,
            "upperRightLatitude": record.upper_right_latitude,
            "lowerRightLongitude": record.lower_right_longitude,
            "lowerRightLatitude": record.lower_right_latitude,
            "datum": record.datum,
            "heightDatum": record.height_datum,
            "archiveDate": record.archive_date.isoformat() if record.archive_date else None,
            "favoritesFlag": record.favorites_flag,
            "recycleFlag": record.recycle_flag,
            "dataPath": record.data_path,
            "thumb": record.thumb,
            "thumbId": record.thumb_id,
            "browse": record.browse,
            "browseId": record.browse_id,
            "deadTime": record.dead_time,
            "sensitiveFlag": record.sensitive_flag,
            "dssFlag": record.dss_flag,
            "idsFlag": record.ids_flag,
            "taskId": record.task_id,
            "spatial": parse_geometry_field(record.spatial),
            "downloadCount": record.download_count,
            "downloadSize": record.download_size,
            "dataDetail": record.data_detail,
            "overdueTime": record.overdue_time.isoformat() if record.overdue_time else None,
            "createDept": record.create_dept,
            "createBy": record.create_by,
            "createTime": record.create_time.isoformat() if record.create_time else None,
            "updateBy": record.update_by,
            "updateTime": record.update_time.isoformat() if record.update_time else None,
            "countryFlag": record.country_flag,
            "provinceFlag": record.province_flag,
            "cityFlag": record.city_flag,
            "areaTarget": record.area_target,
            "targetName": record.target_name,
            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
            "productLevel": record.product_level,
            "pixelSpacing": record.pixel_spacing,
            "orderId": record.order_id,
            "fileName": record.file_name,
            "jobId": record.job_id,
            "dmsStoreFlag": record.dms_store_flag,
            "fileId": record.file_id,
            "mgrsGrids": record.mgrs_grids,
            "associationTag": record.associationTag,
            "batchJobId": record.batch_job_id,
            "batchJobTime": record.batch_job_time.isoformat() if record.batch_job_time else None,
            "pkId": record.pk_id,
            "dataQualityResult": record.data_quality_result,
            "dataQualityGfxjcResult": record.data_quality_gfxjc_result,
            "dataQualityRangeResult": record.data_quality_range_result,
            "dataQualityNullResult": record.data_quality_null_result,
            "dataQualityYzxResult": record.data_quality_yzx_result
        }

    def map_msg_cf_record(record):
        return {
            "id": record.id,
            "orderId": record.orderId,
            "orderName": record.orderName,
            "operatorName": record.operatorName,
            "userName": record.userName,
            "satelliteId": record.satelliteId,
            "cameraId": record.cameraId,
            "orderLevel": record.orderLevel,
            "orderPriority": record.orderPriority,
            "acquisitionType": record.acquisitionType,
            "imageMode": record.imageMode,
            "observationNo": record.observationNo,
            "gatherStartTime": record.gatherStartTime if isinstance(record.gatherStartTime, str) else (
                record.gatherStartTime.isoformat() if record.gatherStartTime else None),
            "gatherEndTime": record.gatherEndTime if isinstance(record.gatherEndTime, str) else (
                record.gatherEndTime.isoformat() if record.gatherEndTime else None),

            "maxAverageCloud": record.maxAverageCloud,
            "satPassType": record.satPassType,
            "isQuickProcess": record.isQuickProcess,
            "allowMerge": record.allowMerge,
            "targetCount": record.targetCount,
            "maxRollAngle": float(record.maxRollAngle) if record.maxRollAngle else None,
            "maxPitchAngle": float(record.maxPitchAngle) if record.maxPitchAngle else None,
            "combineAngle": float(record.combineAngle) if record.combineAngle else None,
            "overlapRate": record.overlapRate,
            "targetId": record.targetId,
            "targetName": record.targetName,
            "areaLeftUpLon": record.areaLeftUpLon,
            "areaLeftUpLat": record.areaLeftUpLat,
            "areaRightDownLon": record.areaRightDownLon,
            "areaRightDownLat": record.areaRightDownLat,
            "centerLon": record.centerLon,
            "centerLat": record.centerLat,
            "length": record.length,
            "forwardPitchAngle": record.forwardPitchAngle,
            "centerPitchAngle": record.centerPitchAngle,
            "backPitchAngle": record.backPitchAngle,
            "alongTrackLength": record.alongTrackLength,
            "centerModeArea": record.centerModeArea,
            "arrayAlgorithm": record.arrayAlgorithm,
            "framePerSecond": record.framePerSecond,
            "arrayExpoTime": record.arrayExpoTime,
            "azSidelobeSup": record.azSidelobeSup,
            "ambguitySup": record.ambguitySup,
            "multiLook": record.multiLook,
            "speckleSup": record.speckleSup,
            "videoProductResolution": record.videoProductResolution,
            "productLevel": record.productLevel,
            "earthModel": record.earthModel,
            "mapProjection": record.mapProjection,
            "resampleTechnique": record.resampleTechnique,
            "productType": record.productType,
            "sceneCount": record.sceneCount,
            "pgProductFormat": record.pgProductFormat,
            "taskType": record.taskType,
            "isAuto": record.isAuto,
            "productName": record.productName,
            "sectorName": record.sectorName,
            "cloudCoverage": record.cloudCoverage,
            "overlapDegree": record.overlapDegree,
            "overlapGProductAm": record.overlapGProductAm,
            "status": record.status,
            "reason": record.reason,
            "insertTime": record.insertTime.isoformat() if record.insertTime else None,
            "mgrsGrids": record.mgrsGrids
        }

    def map_sl_plan_record(record):
        return {
            "id": record.id,
            "planId": record.plan_id,
            "messageId": record.message_id,
            "messageType": record.message_type,
            "originator": record.originator,
            "recipient": record.recipient,
            # 修复：message_create_time
            "messageCreateTime": record.message_create_time if isinstance(record.message_create_time, str) else (
                record.message_create_time.isoformat() if record.message_create_time else None),
            "taskId": record.task_id,
            "satelliteId": record.satellite_id,
            "cameraId": record.camera_id,
            # 已修复：planStartTime
            "planStartTime": record.plan_start_time if isinstance(record.plan_start_time, str) else (
                record.plan_start_time.isoformat() if record.plan_start_time else None),
            # 已修复：planEndTime
            "planEndTime": record.plan_end_time if isinstance(record.plan_end_time, str) else (
                record.plan_end_time.isoformat() if record.plan_end_time else None),
            # 修复：earliestSatTaskUpdateTime（本次报错字段）
            "earliestSatTaskUpdateTime": record.earliest_sat_task_update_time if isinstance(
                record.earliest_sat_task_update_time, str) else (
                record.earliest_sat_task_update_time.isoformat() if record.earliest_sat_task_update_time else None),
            # 修复：latestSatTaskUpdateTime
            "latestSatTaskUpdateTime": record.latest_sat_task_update_time if isinstance(
                record.latest_sat_task_update_time, str) else (
                record.latest_sat_task_update_time.isoformat() if record.latest_sat_task_update_time else None),
            "isUrgentTask": record.is_urgent_task,
            # 修复：urgentTaskDeleteStartTime
            "urgentTaskDeleteStartTime": record.urgent_task_delete_start_time if isinstance(
                record.urgent_task_delete_start_time, str) else (
                record.urgent_task_delete_start_time.isoformat() if record.urgent_task_delete_start_time else None),
            # 修复：urgentTaskDeleteEndTime
            "urgentTaskDeleteEndTime": record.urgent_task_delete_end_time if isinstance(
                record.urgent_task_delete_end_time, str) else (
                record.urgent_task_delete_end_time.isoformat() if record.urgent_task_delete_end_time else None),
            "planningMode": record.planning_mode,
            "planCount": record.plan_count,
            "tmtcStationId": record.tmtc_station_id,
            "dataTransStationId": record.data_trans_station_id,
            "taskDataBlock": record.task_data_block,
            "workMode": record.work_mode,
            "targetType": record.target_type,
            "acquisitionProperty": record.acquisition_property,
            "dataTransProperty": record.data_trans_property,
            "orbitId": record.orbit_id,
            "metaTaskId": record.meta_task_id,
            "orderId": record.order_id,
            "targetId": record.target_id,
            "targetName": record.target_name,
            "surfaceReflectance": record.surface_reflectance,
            # 修复：imageStartTime
            "imageStartTime": record.image_start_time if isinstance(record.image_start_time, str) else (
                record.image_start_time.isoformat() if record.image_start_time else None),
            # 修复：imageEndTime
            "imageEndTime": record.image_end_time if isinstance(record.image_end_time, str) else (
                record.image_end_time.isoformat() if record.image_end_time else None),
            # 修复：imageMiddleTime
            "imageMiddleTime": record.image_middle_time if isinstance(record.image_middle_time, str) else (
                record.image_middle_time.isoformat() if record.image_middle_time else None),
            "storageFileId": record.storage_file_id,
            "storageDeleteId": record.storage_delete_id,
            "parameterId": record.parameter_id,
            "storageReplayFileId": record.storage_replay_file_id,
            "transmissionAntennaId": record.transmission_antenna_id,
            "stationId": record.station_id,
            "stationCoord": record.station_coord,
            "dataTransType": record.data_trans_type,
            # 修复：transStartTime
            "transStartTime": record.trans_start_time if isinstance(record.trans_start_time, str) else (
                record.trans_start_time.isoformat() if record.trans_start_time else None),
            # 修复：transEndTime
            "transEndTime": record.trans_end_time if isinstance(record.trans_end_time, str) else (
                record.trans_end_time.isoformat() if record.trans_end_time else None),
            "frameRate": record.frame_rate,
            "arrayExpoTime": record.array_expo_time,
            "isAutoSet": record.is_auto_set,
            "algorithmSwitch": record.algorithm_switch,
            "filterLevel": record.filter_level,
            "gainP": record.gain_p,
            "gainB1": record.gain_b1,
            "gainB2": record.gain_b2,
            "gainB3": record.gain_b3,
            "gainB4": record.gain_b4,
            "tdiP": record.tdi_p,
            "tdiB1": record.tdi_b1,
            "tdiB2": record.tdi_b2,
            "tdiB3": record.tdi_b3,
            "tdiB4": record.tdi_b4,
            "ck11P": record.ck11_p,
            "cb11P": record.cb11_p,
            "ck11B1": record.ck11_b1,
            "cb11B1": record.cb11_b1,
            "ck11B2": record.ck11_b2,
            "cb11B2": record.cb11_b2,
            "ck11B3": record.ck11_b3,
            "cb11B3": record.cb11_b3,
            "ck11B4": record.ck11_b4,
            "cb11B4": record.cb11_b4,
            "integrationTime": record.integration_time,
            "stripNum": record.strip_num,
            "reason": record.reason,
            "cancel": record.cancel,
            # 修复：insertTime
            "insertTime": record.insert_time if isinstance(record.insert_time, str) else (
                record.insert_time.isoformat() if record.insert_time else None),
            "mgrsGrids": record.mgrs_grids
        }

    def map_web_crawled_record(record):
        """
        [新增] 专门用于 dataType: 6 (FDL_WEB_CRAWLED) 的精确字段映射函数。
        """
        return {
            "id": record.id,
            "dataId": record.data_id,
            "site": record.site,
            "source": record.source,
            "newsDate": record.news_date.isoformat() if record.news_date else None,
            "newsFilePath": record.news_file_path,
            "url": record.url,
            "title": record.title,
            "imageUrl": record.imageurl,  # 数据库是 imageurl，JSON 建议用 camelCase
            "abstract": record.abstract,
            "keywords": record.keywords,
            "description": record.description,
            "areaTarget": record.area_target,
            "targetName": record.target_name,
            "targetType": record.targetType,  # 数据库字段名已经是 camelCase
            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
            "fileId": record.file_id,
            "mgrsGrids": record.mgrs_grids,
            "associationTag": record.associationTag
        }

    def map_eo_image_record(record):
        """
        [新增] 专门用于 dataType: 7 (FDL_EO_Image) 的精确字段映射函数。
        """
        # 确保 parse_geometry_field 在此函数的作用域内可用
        # (因为它是在 query_mgrs 函数的顶层定义的)
        return {
            "id": record.id,
            "dataId": record.data_id,
            "taskId": record.task_id,
            "fileName": record.file_name,
            "dataPath": record.data_path,
            "dataSize": record.data_size,
            "satelliteId": record.satellite_id,
            "sensorId": record.sensor_id,
            "productLevel": record.product_level,
            "productType": record.product_type,
            "productId": record.product_id,
            "productDate": record.product_date.isoformat() if record.product_date else None,
            "imageStartDate": record.image_start_date.isoformat() if record.image_start_date else None,
            "imageEndDate": record.image_end_date.isoformat() if record.image_end_date else None,
            "imageQuality": record.image_quality,
            "imageMode": record.image_mode,
            "recStationId": record.rec_station_id,
            "orbitId": record.orbit_id,
            "obsPlanId": record.obs_plan_id,
            "rollAngle": record.roll_angle,
            "pitchAngle": record.pitch_angle,
            "yawAngle": record.yaw_angle,
            "sceneId": record.scene_id,
            "sunElevation": record.sun_elevation,
            "sunAzimuth": record.sun_azimuth,
            "archiveDate": record.archive_date.isoformat() if record.archive_date else None,
            "cloudPercent": record.cloud_percent,
            "favoritesFlag": record.favorites_flag,
            "recycleFlag": record.recycle_flag,
            "sensitiveFlag": record.sensitive_flag,
            "dssFlag": record.dss_flag,
            "idsFlag": record.ids_flag,
            "thumb": record.thumb,
            "thumbId": record.thumb_id,
            "browse": record.browse,
            "browseId": record.browse_id,
            "deadTime": record.dead_time,
            "createDept": record.create_dept,
            "createBy": record.create_by,
            "createTime": record.create_time.isoformat() if record.create_time else None,
            "updateBy": record.update_by,
            "updateTime": record.update_time.isoformat() if record.update_time else None,
            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
            "spatial": parse_geometry_field(record.spatial),
            "downloadCount": record.download_count,
            "downloadSize": record.download_size,
            "dataDetail": record.data_detail,
            "fusionMethod": record.fusion_method,
            "earthModel": record.earth_model,
            "pixelSpacing": record.pixel_spacing,
            "qualityProcessingTime": record.quality_processing_time.isoformat() if record.quality_processing_time else None,
            "stdDxy": record.std_dxy,
            "ce90Dxy": record.ce90_dxy,
            "avgDxy": record.avg_dxy,
            "colorDiffFlag": record.color_diff_flag,
            "colorDiffNums": record.color_diff_nums,
            "colorQualityGrade": record.color_quality_grade,
            "dataLoseFlag": record.data_lose_flag,
            "dataLoseNums": record.data_lose_nums,
            "dataQualityGrade": record.data_quality_grade,
            "saturationOverflowFlag": record.saturation_overflow_flag,
            "saturationOverflowNums": record.saturation_overflow_nums,
            "saturationQualityGrade": record.saturation_quality_grade,
            "avgMtfH": record.avg_mtf_h,
            "avgMtfV": record.avg_mtf_v,
            "avgSnr": record.avg_snr,
            "qualityDetail": record.quality_detail,
            "sarDetail": record.sar_detail,
            "centerLatitude": record.center_latitude,
            "centerLongitude": record.center_longitude,
            "upperLeftLatitude": record.upper_left_latitude,
            "upperLeftLongitude": record.upper_left_longitude,
            "upperRightLatitude": record.upper_right_latitude,
            "upperRightLongitude": record.upper_right_longitude,
            "lowerLeftLatitude": record.lower_left_latitude,
            "lowerLeftLongitude": record.lower_left_longitude,
            "lowerRightLatitude": record.lower_right_latitude,
            "lowerRightLongitude": record.lower_right_longitude,
            "segmentId": record.segment_id,
            "orderId": record.order_id,
            "jobId": record.job_id,
            "countryFlag": record.country_flag,
            "provinceFlag": record.province_flag,
            "cityFlag": record.city_flag,
            "scenePath": record.scene_path,
            "sceneRow": record.scene_row,
            "l0DataId": record.l0_data_id,
            "rawDataId": record.raw_data_id,
            "dmsStoreFlag": record.dms_store_flag,
            "existFlag": record.exist_flag,
            "areaTarget": record.area_target,
            "targetName": record.target_name,
            "isProcessed": record.isProcessed,
            "geTerrainType": record.geTerrainType,
            "geLandCover": record.geLandCover,
            "geNaturalGeoEntities": record.geNaturalGeoEntities,
            "kaAreaCategory": record.kaAreaCategory,
            "targetType": record.targetType,
            "kafcFacilityCategory": record.kafcFacilityCategory,
            "targetsState": record.targetsState,
            "targetsPosition": record.targetsPosition,
            "description": record.description,
            "fileId": record.file_id,
            "mgrsGrids": record.mgrs_grids,
            "outpuPath": record.outpuPath,
            "interpreted": record.interpreted,
            # --- 新增字段 ---
            "associationTag": record.associationTag,
            "batchJobId": record.batch_job_id,
            "batchJobTime": record.batch_job_time.isoformat() if record.batch_job_time else None,
            "parseSourceType": record.parse_source_type,
            "dataQualityResult": record.data_quality_result,
            "pkId": record.pk_id,
            "dqmUpdateTask": record.dqm_update_task,
            "dataQualityGfxjcResult": record.data_quality_gfxjc_result,
            "dataQualityRangeResult": record.data_quality_range_result,
            "dataQualityNullResult": record.data_quality_null_result,
            "dataQualityYzxResult": record.data_quality_yzx_result,
            "station": record.station,
            "targetId": record.target_id,
            "crossSiteBackup": record.cross_site_backup,
            "qualityFailedFlag": record.quality_failed_flag,
            "sceneCount": record.scene_count,
            "scenePathBias": record.scene_path_bias,
            "sceneRowBias": record.scene_row_bias,
        }

    def map_product_info_record(record):
        """
        [已更新] 专门用于 dataType: 8 (fdl_product_information) 的精确字段映射函数。
        - 新增字段: exist_flag, quality_failed_flag, station, target_id, cross_site_backup,
                   product_level, batch_job_id, batch_job_time, pk_id, data_quality_result,
                   data_quality_gfxjc_result, data_quality_range_result, data_quality_yzx_result
        """
        return {
            "id": record.id,
            "dataId": record.data_id,
            "satelliteId": record.satellite_id,
            "sensorId": record.sensor_id,
            "productName": record.product_name,
            "productType": record.product_type,
            "targetType": record.target_type,
            "taskCategory": record.task_category,
            "metaTaskId": record.meta_task_id,  # model中是meta_task_id
            "productDate": record.product_date.isoformat() if record.product_date else None,
            "centerLatitude": record.center_latitude,
            "centerLongitude": record.center_longitude,
            "productId": record.product_id,
            "dataSize": record.data_size,
            "lowerLeftLongitude": record.lower_left_longitude,
            "lowerLeftLatitude": record.lower_left_latitude,
            "upperLeftLongitude": record.upper_left_longitude,
            "upperLeftLatitude": record.upper_left_latitude,
            "upperRightLongitude": record.upper_right_longitude,
            "upperRightLatitude": record.upper_right_latitude,
            "lowerRightLongitude": record.lower_right_longitude,
            "lowerRightLatitude": record.lower_right_latitude,
            "coordinateSystem": record.coordinate_system,
            "imageStartDate": record.image_start_date.isoformat() if record.image_start_date else None,
            "archiveDate": record.archive_date.isoformat() if record.archive_date else None,
            "favoritesFlag": record.favorites_flag,
            "recycleFlag": record.recycle_flag,
            "dataPath": record.data_path,
            "thumb": record.thumb,
            "thumbId": record.thumb_id,
            "browse": record.browse,
            "browseId": record.browse_id,
            "deadTime": record.dead_time,
            "sensitiveFlag": record.sensitive_flag,
            "dssFlag": record.dss_flag,
            "idsFlag": record.ids_flag,
            "taskId": record.task_id,
            "spatial": parse_geometry_field(record.spatial),
            "downloadCount": record.download_count,
            "downloadSize": record.download_size,
            "dataDetail": record.data_detail,
            "overdueTime": record.overdue_time.isoformat() if record.overdue_time else None,
            "createDept": record.create_dept,
            "createBy": record.create_by,
            "createTime": record.create_time.isoformat() if record.create_time else None,
            "updateBy": record.update_by,
            "updateTime": record.update_time.isoformat() if record.update_time else None,
            "description": record.description,
            "orderId": record.order_id,
            "jobId": record.job_id,
            "countryFlag": record.country_flag,
            "provinceFlag": record.province_flag,
            "cityFlag": record.city_flag,
            "fileName": record.file_name,
            "dmsStoreFlag": record.dms_store_flag,
            "imageId": record.image_id,
            "areaTarget": record.area_target,
            "targetName": record.target_name,
            "targetTypeCustom": record.targetType,  # model中是targetType
            "equipmentFacilityInfo": record.equipment_facility_info,
            "interpreted": record.interpreted,
            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
            "fileId": record.file_id,
            "mgrsGrids": record.mgrs_grids,
            "associationTag": record.associationTag,
            "imageMode": record.image_mode,
            # --- 新增字段 ---
            "existFlag": record.exist_flag,
            "qualityFailedFlag": record.quality_failed_flag,
            "station": record.station,
            "targetId": record.target_id,
            "crossSiteBackup": record.cross_site_backup,
            "productLevel": record.product_level,
            "batchJobId": record.batch_job_id,
            "batchJobTime": record.batch_job_time.isoformat() if record.batch_job_time else None,
            "pkId": record.pk_id,
            "dataQualityResult": record.data_quality_result,
            "dataQualityGfxjcResult": record.data_quality_gfxjc_result,
            "dataQualityRangeResult": record.data_quality_range_result,
            "dataQualityYzxResult": record.data_quality_yzx_result
        }

    def map_fixed_target_record(record):
        """
        [已更新] 专门用于 dataType: 10 (fdl_fixed_target) 的精确字段映射函数。
        - 新增字段: fixed_type, mgrs_coordinate, thumb_path
        """
        return {
            "id": record.id,
            "fixedTargetCode": record.fixed_target_code,
            "fixedTargetName": record.fixed_target_name,
            "fixedTargetArea": record.fixed_target_area,
            "fixedVersionId": record.fixed_version_id,
            "editDate": record.edit_date.isoformat() if record.edit_date else None,
            "isAvailable": record.is_available,
            "color": record.color,
            "remark": record.remark,
            "attention": record.attention,
            "source": record.source,
            "targetAlt": record.target_alt,
            "targetType": record.target_type,
            "targetCountry": record.target_country,
            "targetTopography": record.target_topography,
            "geom": parse_geometry_field(record.geom),
            "targetConfigId": record.target_config_id,
            "createTime": record.create_time.isoformat() if record.create_time else None,
            "alertNum": record.alert_num,
            "fixedFunction": record.fixed_function,
            "fixedProperty": record.fixed_property,
            "fixedTargetNameAr": record.fixed_target_name_ar,
            "targetLevel": record.target_level,
            "targetKnowledge": record.target_knowledge,
            "imageId": record.image_id,
            "aliasNameList": record.alias_name_list,
            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
            "fileId": record.file_id,
            "mgrsGrids": record.mgrs_grids,
            "associationTag": record.associationTag,
            # --- 新增字段 ---
            "fixedType": record.fixed_type,
            "mgrsCoordinate": record.mgrs_coordinate,
            "thumbPath": record.thumb_path
        }

    def map_sample_image_record(record):
        """
        [已更新] 专门用于 dataType: 12 (ods_rs_target_sample_image) 的精确字段映射函数。
        - 新增字段: id, batch_job_id, batch_job_time, pk_id
        """
        return {
            # --- 新增字段 ---
            "id": record.id,
            "batchJobId": record.batch_job_id,
            "batchJobTime": record.batch_job_time.isoformat() if record.batch_job_time else None,
            "pkId": record.pk_id,
            # --- 原有字段 ---
            "sampleImageId": record.sample_image_id,
            "srcImageId": record.src_image_id,
            "sampleImageRelativeLocation": record.sample_image_relative_location,
            "imageChannel": record.image_channel,
            "imageWidth": record.image_width,
            "imageHeight": record.image_height,
            "centerX": record.center_x,
            "centerY": record.center_y,
            "imageAngle": record.image_angle,
            "imageGeoWkt": record.image_geo_wkt,
            "points": record.points,
            "slicePoints": record.slice_points,
            "level": record.level,
            "suitableDirection": record.suitable_direction,
            "typical": record.typical,
            "state": record.state,
            "background": record.background,
            "tiffSliceDirMap": record.tiff_slice_dir_map,
            "sampleJson": record.sample_json,
            "jsonReserved": record.json_reserved,
            "intReserved": record.int_reserved,
            "charReserved": record.char_reserved,
            "auditStatus": record.audit_status,
            "auditor": record.auditor,
            "auditTime": record.audit_time.isoformat() if record.audit_time else None,
            "auditFailReason": record.audit_fail_reason,
            "createTime": record.create_time.isoformat() if record.create_time else None,
            "createUserId": record.create_user_id,
            "lastModifyTime": record.last_modifytime.isoformat() if record.last_modifytime else None,
            "lastModifyUserId": record.last_modify_user_id,
            "targetLevelId": record.target_level_id,
            "isDelete": record.is_delete,
            "taskId": record.task_id,
            "imageLabel": record.image_label,
            "factorLabel": record.factor_label,
            "historicalSamples": record.historical_samples,
            "azimuthAngle": record.azimuth_angle,
            "incidentAngle": record.incident_angle,
            "levelFirst": record.level_first,
            "levelSecond": record.level_second,
            "levelThird": record.level_third,
            "levelFourth": record.level_fourth,
            "levelFifth": record.level_fifth,
            "levelAll": record.level_all,
            "imagePhysicalHeight": record.image_physical_height,
            "imagePhysicalWidth": record.image_physical_width,
            "movementSpeed": record.movement_speed,
            "movementDirection": record.movement_direction,
            "workingCondition": record.working_condition,
            "imageState": record.image_state,
            "opticalCamouflage": record.optical_camouflage,
            "coveringSituation": record.covering_situation,
            "infraredCamouflage": record.infrared_camouflage,
            "sarCamouflage": record.sar_camouflage,
            "hyperSpectralCamouflage": record.hyper_spectral_camouflage,
            "atmosphericAttenuation": record.atmospheric_attenuation,
            "smokeType": record.smoke_type,
            "terrestrialEnvironment": record.terrestrial_environment,
            "objectName": record.object_name,
            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
            "mgrsGrids": record.mgrs_grids,
            "associationTag": record.associationTag
        }

    def map_area_target_record(record):
        """
        [已更新] 专门用于 dataType: 16 (FDL_AREA_TARGET) 的精确字段映射函数。
        - 新增字段: file_id, mgrs_grids, associationTag, dqm_update_task
        """
        return {
            "id": record.id,
            "areaCode": record.area_code,
            "areaName": record.area_name,
            "areaType": record.area_type,
            "areaVersionId": record.area_version_id,
            "editDate": record.edit_date.isoformat() if record.edit_date else None,
            "isAvailable": record.is_available,
            "sectorArea": float(record.sector_area) if record.sector_area is not None else None,
            "remark": record.remark,
            "attention": record.attention,
            "source": record.source,
            "color": record.color,
            "region": record.region,
            "createTime": record.create_time.isoformat() if record.create_time else None,
            "geom": parse_geometry_field(record.geom),
            "alertNum": record.alert_num,
            "areaAlias": record.area_alias,
            "areaAliasList": record.area_alias_list,
            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
            # --- 新增字段 ---
            "fileId": record.file_id,
            "mgrsGrids": record.mgrs_grids,
            "associationTag": record.associationTag,
            "dqmUpdateTask": record.dqm_update_task
        }

    def map_meta_event_record(record):
        """
        [已更新] 专门用于 dataType: 13 (fdl_meta_event) 的精确字段映射函数。
        - 新增字段: data_id, eventTypeMain, eventTypeSub
        """
        return {
            "id": record.ID,
            "eventName": record.EventName,
            "abstract": record.Abstract,
            "keyWords": record.KeyWords,
            "areaTarget": record.area_target,
            "targetName": record.target_name,
            "targetType": record.targetType,
            "description": record.description,
            "startTime": record.StartTime.isoformat() if record.StartTime else None,
            "endTime": record.EndTime.isoformat() if record.EndTime else None,
            "dataSource": record.Datasource,
            "relDataId": record.RelDataId,
            "relDatabase": record.RelDatabase,
            "eventType": record.EventType,
            "relEventId": record.RelEventId,
            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
            "fileId": record.file_id,
            "mgrsGrids": record.mgrs_grids,
            "associationTag": record.associationTag,
            # --- 新增字段 ---
            "dataId": record.data_id,
            "eventTypeMain": record.EventTypeMain,
            "eventTypeSub": record.EventTypeSub
        }

    def map_ais_ship_record(record):
        """
        [已核对] 专门用于 dataType: 14 (ODS_AIS_SHIP_INFO) 的精确字段映射函数。
        (此函数已完整，无需修改)
        """
        return {
            "id": record.id,
            "shipId": record.shipId,
            "posTime": record.posTime,
            "lon": float(record.lon) if record.lon is not None else None,
            "lat": float(record.lat) if record.lat is not None else None,
            "sog": record.sog,
            "cog": record.cog,
            "heading": record.heading,
            "rot": record.rot,
            "aisNavStatus": record.aisNavStatus,
            "mmsi": record.mmsi,
            "shipnameEn": record.shipnameEn,
            "imo": record.imo,
            "callsign": record.callsign,
            "shiptype": record.shiptype,
            "length": record.length,
            "breadth": record.breadth,
            "eta": record.eta,
            "destPort": record.destPort,
            "draught": record.draught,
            "insertTime": record.insert_time.isoformat() if record.insert_time else None,
            "fileId": record.file_id,
            "mgrsGrids": record.mgrs_grids,
            "associationTag": record.associationTag
        }

    def map_geopdf_parse_record(record):
        """
        [新增] 专门用于 dataType: 18 (ods_geopdf_parse) 的精确字段映射函数。
        - 适配 GeoPDF 解析数据的所有字段，包含经纬度浮点型处理、时间字段格式化
        """
        return {
            "id": record.id,
            "dataId": record.dataId,
            "fileName": record.fileName,
            "creator": record.creator,
            "createTime": record.createTime,  # 模型中是String类型，无需isoformat
            # 经纬度字段：Float类型转数值，空值处理
            "leftTopLon": float(record.leftTopLon) if record.leftTopLon is not None else None,
            "leftTopLat": float(record.leftTopLat) if record.leftTopLat is not None else None,
            "rightTopLon": float(record.rightTopLon) if record.rightTopLon is not None else None,
            "rightTopLat": float(record.rightTopLat) if record.rightTopLat is not None else None,
            "rightDownLon": float(record.rightDownLon) if record.rightDownLon is not None else None,
            "rightDownLat": float(record.rightDownLat) if record.rightDownLat is not None else None,
            "leftDownLon": float(record.leftDownLon) if record.leftDownLon is not None else None,
            "leftDownLat": float(record.leftDownLat) if record.leftDownLat is not None else None,
            "centerLon": float(record.centerLon) if record.centerLon is not None else None,
            "centerLat": float(record.centerLat) if record.centerLat is not None else None,
            "dataFormat": record.dataFormat,
            "filePath": record.filePath,
            "mgrsGrids": record.mgrsGrids,
            "areaTarget": record.areaTarget,
            "targetName": record.targetName,
            "insertTime": record.insertTime.isoformat() if record.insertTime else None,
        }

    try:

        # 1. 参数解析
        params = request.get_json()
        if not params:
            return jsonify({"code": 400, "message": "请求体必须是JSON格式"}), 400

        mgrs_code = params.get('mgrs')
        data_types = params.get('dataType', [])
        control_params = params.get('control', {})
        page = control_params.get('pageNo', 1)
        page_size = control_params.get('pageSize', 10)
        start_time = params.get('start')
        end_time = params.get('end')

        start_dt = None
        end_dt = None
        if start_time and end_time:
            from dateutil import parser
            start_dt = parser.isoparse(start_time).replace(tzinfo=None)
            end_dt = parser.isoparse(end_time).replace(tzinfo=None)



        if not mgrs_code:
            return jsonify({"code": 400, "message": "参数 'mgrs' 是必需的"}), 400
        if not isinstance(data_types, list):
            return jsonify({"code": 400, "message": "参数 'dataType' 必须是一个列表"}), 400

        # 名称配置
        all_datatypes = DwdDatatype.query.all()
        TYPE_NAME_MAP = {record.id: record.name for record in all_datatypes}

        # 2. 统一的配置中心
        DATA_CONFIG = {
            1: {
                'dwd_model': dwd_mgrs_grids_count_sur_production,
                'sub_model': FDL_SUR_PRODUCTION,
                'sub_model_join_key': 'id',  # 子表用 id 关联
                'mapper': map_sur_production_record
                # 'typeName': 'Surveying and Mapping Product Data'
            },
            2: {'dwd_model': dwd_mgrs_grids_count_msg_cf,
                'sub_model': ODS_MSG_CF,
                'sub_model_join_key': 'id',  # 子表用 id 关联
                'mapper': map_msg_cf_record
                # 'typeName': 'Observation Requirement Data'
                },
            4: {
                'dwd_model': dwd_mgrs_grids_count_msg_sl_plan,
                'sub_model': ODS_MSG_SL_PLAN,
                'sub_model_join_key': 'id',  # 子表用 plan_id 关联
                'mapper': map_sl_plan_record
                # 'typeName': 'Tracking and Reception Plan'
            },
            6: {
                'dwd_model': dwd_mgrs_grids_count_web_crawled,
                'sub_model': FDL_WEB_CRAWLED,
                'sub_model_join_key': 'id',
                'mapper': map_web_crawled_record
                # 'typeName': 'Web Open Source Data'
            },
            7: {
                'dwd_model': dwd_mgrs_grids_count_eo_image,
                'sub_model': FDL_EO_Image,
                'sub_model_join_key': 'id',  # FDL_EO_Image 是用 data_id 关联
                'mapper': map_eo_image_record
                # 'typeName': 'Optical Image Data'
            },
            20: {
                'dwd_model': dwd_mgrs_grids_count_eo_image,
                'sub_model': FDL_EO_Image,
                'sub_model_join_key': 'id',  # FDL_EO_Image 是用 data_id 关联
                'mapper': map_eo_image_record
                # 'typeName': 'SAR Image Data'
            },
            8: {
                'dwd_model': dwd_mgrs_grids_count_product_information,
                'sub_model': fdl_product_information,
                'sub_model_join_key': 'id',  # fdl_product_information 是用 data_id 关联
                'mapper': map_product_info_record
                # 'typeName': 'BIP'
            },
            9: {
                'dwd_model': dwd_mgrs_grids_count_product_information,
                'sub_model': fdl_product_information,
                'sub_model_join_key': 'id',  # fdl_product_information 是用 data_id 关联
                'mapper': map_product_info_record
                # 'typeName': 'CIP'
            },
            10: {
                'dwd_model': dwd_mgrs_grids_count_fixed_target,
                'sub_model': fdl_fixed_target,
                'sub_model_join_key': 'id',  # fdl_fixed_target 是用 id 关联
                'mapper': map_fixed_target_record,
                # 'typeName': 'Stationary Target Knowledge'
            },

            12: {
                'dwd_model': dwd_mgrs_grids_count_rs_target_sample_image,
                'sub_model': ods_rs_target_sample_image,
                'sub_model_join_key': 'id',  # ods_rs_target_sample_image 是用 sample_image_id 关联
                'mapper': map_sample_image_record
                # 'typeName': 'Target Sample Data'
            },
            13: {
                'dwd_model': dwd_mgrs_grids_count_meta_event,
                'sub_model': fdl_meta_event,
                'sub_model_join_key': 'ID',
                'mapper': map_meta_event_record
                # 'typeName': 'Event'
            },
            14: {
                'dwd_model': dwd_mgrs_grids_count_ais_ship,
                'sub_model': ODS_AIS_SHIP_INFO,
                'sub_model_join_key': 'shipId',
                'mapper': map_ais_ship_record
                # 'typeName': 'AIS Data'
            },
            16: {
                'dwd_model': dwd_mgrs_grids_count_area_target,
                'sub_model': FDL_AREA_TARGET,
                'sub_model_join_key': 'id',  # FDL_AREA_TARGET 是用 id 关联
                'mapper': map_area_target_record
                # 'typeName': 'Area Target Knowledge'
            },
            18: {
                'dwd_model': dwd_mgrs_grids_count_geopdf_parse,
                'sub_model': ods_geopdf_parse,
                'sub_model_join_key': 'dataId',
                'mapper': map_geopdf_parse_record
                # 'typeName': 'GeoPDF Parse Data'
            }
        }

        # 3. 执行统一的查询逻辑
        all_items = []
        types_to_query = data_types if data_types else DATA_CONFIG.keys()

        for dt in types_to_query:
            if dt not in DATA_CONFIG:
                print(f"警告：dataType {dt} 未配置，已跳过。")
                continue

            config = DATA_CONFIG[dt]
            DwdModel = config['dwd_model']
            SubModel = config['sub_model']
            mapper_func = config['mapper']
            sub_model_key_name = config['sub_model_join_key']

            # 步骤 1: 从 dwd 表获取 dataId 列表
            # data_id_tuples = db.session.query(DwdModel.dataId).filter(DwdModel.mgrsGrids == mgrs_code).all()
            query = db.session.query(DwdModel.dataId).filter(DwdModel.mgrsGrids == mgrs_code)

            # 时间条件（dwd 表的 dataTime / dataTime）
            if start_dt is not None and end_dt is not None:
                query = query.filter(
                    DwdModel.dataTime >= start_dt,
                    DwdModel.dataTime <= end_dt
                )

            data_id_tuples = query.all()

            if not data_id_tuples:
                continue
            data_ids = [item[0] for item in data_id_tuples]

            # 步骤 2: 使用 dataId 列表查询子表
            sub_model_key_column = getattr(SubModel, sub_model_key_name)
            sub_results = SubModel.query.filter(sub_model_key_column.in_(data_ids)).all()

            # 步骤 3: 映射结果并聚合
            for record in sub_results:
                item = mapper_func(record)
                item['dataType'] = dt
                # item['typeName'] = config['typeName']
                item['typeName'] = TYPE_NAME_MAP.get(dt, "Unknown Type")
                all_items.append(item)

        # 4. 分页并返回结果
        total_count = len(all_items)
        start_index = (page - 1) * page_size
        paginated_items = all_items[start_index: start_index + page_size]
        return jsonify({
            "data": {"items": paginated_items,
                     "pagination": {"total": total_count, "page": page, "pageSize": page_size}},
            "code": 200, "message": "success"
        })

    except Exception as e:
        print(f"MGRS查询时发生内部错误: {e}")
        print(traceback.format_exc())
        return jsonify({"code": 500, "message": "Internal Server Error"}), 500

from sqlalchemy import text
@ar_bp.route('/mgrs-grid-statistics-all', methods=['POST'])
def query_mgrs_grid_statistics_all():
    params = request.get_json() or {}
    max_points = params.get("maxPoints", 10000)

    sql = """
        SELECT
            mgrs_grids AS mgrs,
            lon,
            lat,
            COUNT(*) AS count
        FROM dwd_mgrs_count
        GROUP BY mgrs_grids, lon, lat
        ORDER BY count DESC
        LIMIT :limit
    """

    result = db.session.execute(text(sql), {"limit": max_points}).fetchall()

    items = [
        {
            "mgrs": row.mgrs,
            "lon": row.lon,
            "lat": row.lat,
            "count": row.count
        }
        for row in result
    ]

    return jsonify({
        "code": 200,
        "total": len(items),
        "data": {
            "items": items
        }
    })

from marshmallow import Schema, fields, ValidationError   # 补这一行

@ar_bp.route('/area/getIdByName', methods=['POST'])
def get_area_id_by_name():
    """根据区域名称模糊查询区域 id（POST | 不分页 | 空结果返回 []）"""
    class _Schema(Schema):
        areaName = fields.Str(required=True, validate=lambda x: bool(x.strip()))

    try:
        params = _Schema().load(request.get_json())
    except ValidationError as err:
        return jsonify({"code": 400, "message": "参数校验失败", "errors": err.messages}), 400
    except Exception:
        return jsonify({"code": 400, "message": "请求体必须是 JSON 格式"}), 400

    # 1. 处理查询参数：去除首尾空格 → 去除所有空格 → 转小写（和fixed接口逻辑对齐，保留原有变量名）
    area_name = params['areaName'].strip()  # 保留原有参数相关变量语义，不修改核心变量名
    processed_keyword = area_name.replace(' ', '').lower()

    # 2. 构建MySQL对应的函数查询：使用 db.func 调用内置函数，字段对应 area_alias_list
    alias_processed = db.func.LOWER(db.func.REPLACE(FDL_AREA_TARGET.area_alias_list, ' ', ''))
    like_pattern = db.func.CONCAT('%', processed_keyword, '%')

    # 3. 执行查询（替换原有filter条件，保留模型、实体字段、变量名不变）
    rows = (FDL_AREA_TARGET.query
            .filter(alias_processed.like(like_pattern))  # 核心修改：替换原有简单like查询
            .with_entities(FDL_AREA_TARGET.area_name, FDL_AREA_TARGET.id)
            .all())

    # 4. 格式化返回结果（保留原有变量名和返回结构不变）
    data = [{"name": r.area_name, "id": r.id} for r in rows]
    return jsonify({"code": 200, "message": "success", "data": data})

@ar_bp.route('/fixed/getIdByName', methods=['POST'])
def get_fixed_id_by_name():
    """根据固定目标名称模糊查询目标 id（POST | 不分页 | 空结果返回 []）"""
    class _Schema(Schema):
        fixedTargetName = fields.Str(required=True, validate=lambda x: bool(x.strip()))

    try:
        params = _Schema().load(request.get_json())
    except ValidationError as err:
        return jsonify({"code": 400, "message": "参数校验失败", "errors": err.messages}), 400
    except Exception:
        return jsonify({"code": 400, "message": "请求体必须是 JSON 格式"}), 400

    # 1. 处理查询参数：去除首尾空格 → 去除所有空格 → 转小写（和SQL逻辑对齐）
    target_name = params['fixedTargetName'].strip()
    processed_keyword = target_name.replace(' ', '').lower()

    # 2. 构建MySQL对应的函数查询：使用 db.func 调用内置函数（核心修复）
    alias_processed = db.func.LOWER(db.func.REPLACE(fdl_fixed_target.alias_name_list, ' ', ''))
    like_pattern = db.func.CONCAT('%', processed_keyword, '%')

    # 3. 执行查询（替换原有filter条件）
    rows = (fdl_fixed_target.query
            .filter(alias_processed.like(like_pattern))
            .with_entities(fdl_fixed_target.fixed_target_name, fdl_fixed_target.id)
            .all())

    # 4. 格式化返回结果
    data = [{"name": r.fixed_target_name, "id": r.id} for r in rows]
    return jsonify({"code": 200, "message": "success", "data": data})



def get_target_ids_by_name(name: str) -> set:
    """
    步骤1：根据名称（忽略大小写、忽略空格），从三个目标源表的alias_name_list模糊匹配，获取ID集合
    匹配规则：基于alias_name_list，去除空格、统一小写后进行模糊查询
    """
    found_ids = set()

    # 预处理入参name：去除首尾空格 → 去除所有空格 → 转为小写（和SQL逻辑对齐）
    target_name = name.strip()
    processed_name = target_name.replace(' ', '').lower()

    # 构建模糊匹配模式：使用 db.func.CONCAT 拼接（和示例写法一致）
    like_pattern = db.func.CONCAT('%', processed_name, '%')

    # ---------------------- 处理 fdl_fixed_target ----------------------
    # 对应SQL：LOWER(REPLACE(alias_name_list, ' ', '')) LIKE CONCAT('%', 处理后的name, '%')
    # 步骤1：处理字段（去空格 + 转小写）
    fixed_alias_processed = db.func.LOWER(db.func.REPLACE(fdl_fixed_target.alias_name_list, ' ', ''))
    # 步骤2：执行查询
    fixed_targets = fdl_fixed_target.query.filter(
        fixed_alias_processed.like(like_pattern)
    ).with_entities(fdl_fixed_target.id).all()
    found_ids.update([item[0] for item in fixed_targets])

    # ---------------------- 处理 fdl_target_knowledge ----------------------
    knowledge_alias_processed = db.func.LOWER(db.func.REPLACE(fdl_target_knowledge.alias_name_list, ' ', ''))
    knowledge_targets = fdl_target_knowledge.query.filter(
        knowledge_alias_processed.like(like_pattern)
    ).with_entities(fdl_target_knowledge.id).all()
    found_ids.update([item[0] for item in knowledge_targets])

    # ---------------------- 处理 fdl_area_target ----------------------
    # 注意：该表的别名字段是 area_alias，保持和原代码一致，按相同规则匹配
    area_alias_processed = db.func.LOWER(db.func.REPLACE(FDL_AREA_TARGET.area_alias, ' ', ''))
    area_targets = FDL_AREA_TARGET.query.filter(
        area_alias_processed.like(like_pattern)
    ).with_entities(FDL_AREA_TARGET.id).all()
    found_ids.update([item[0] for item in area_targets])

    return found_ids


def filter_valid_target_ids(ids_to_check: set) -> list:
    """
    步骤2：根据ID集合去三个关联表中过滤，保留存在关联的ID。
    注意：请根据您的实际数据库模型和ORM进行修改。
    """
    if not ids_to_check:
        return []

    valid_ids = set()

    # 过滤 DWD_Fixed_Target_Rel（沿用示例中的查询风格，显式使用 db.session.query 或模型查询）
    fixed_rel_ids = db.session.query(DWD_Fixed_Target_Rel.TargetID).filter(
        DWD_Fixed_Target_Rel.TargetID.in_(ids_to_check)
    ).distinct().all()
    valid_ids.update([item[0] for item in fixed_rel_ids])

    # 过滤 DWD_Area_Target_Rel
    area_rel_ids = db.session.query(DWD_Area_Target_Rel.TargetID).filter(
        DWD_Area_Target_Rel.TargetID.in_(ids_to_check)
    ).distinct().all()
    valid_ids.update([item[0] for item in area_rel_ids])

    # 过滤 DWD_Mobile_Target_Rel
    mobile_rel_ids = db.session.query(DWD_Mobile_Target_Rel.TargetID).filter(
        DWD_Mobile_Target_Rel.TargetID.in_(ids_to_check)
    ).distinct().all()
    valid_ids.update([item[0] for item in mobile_rel_ids])

    return list(valid_ids)

@ar_bp.route('/target-associations', methods=['POST'])
def query_target_associations():
    """根据目标ID或名称进行关联查询并进行时间过滤筛选"""
    # 假设您的Schema已更新，可以同时接受 targetId 和 targetName
    request_schema = TargetAssociationRequestSchema()
    try:
        params = request_schema.load(request.get_json())
    except ValidationError as err:
        return jsonify({"code": 400, "message": "参数校验失败", "errors": err.messages}), 400
    except Exception:
        return jsonify({"code": 400, "message": "请求体必须是JSON格式"}), 400

    try:
        final_target_ids = []
        target_name = params.get('targetName')
        target_id = params.get('targetId')

        # --- 新增的预处理逻辑 ---
        if target_name:
            # 1. 根据name（按新规则）模糊查询ID
            initial_ids = get_target_ids_by_name(target_name)
            if not initial_ids:
                return jsonify({"data": {"items": [], "pagination": {"total": 0, "page": 1,
                                                                     "pageSize": params['control'].get('pageSize', 5)}},
                                "code": 200, "message": "未找到匹配的目标"}), 200

            # 2. 过滤有效的ID
            final_target_ids = filter_valid_target_ids(initial_ids)
            if not final_target_ids:
                return jsonify({"data": {"items": [], "pagination": {"total": 0, "page": 1,
                                                                     "pageSize": params['control'].get('pageSize', 5)}},
                                "code": 200, "message": "找到目标但无关联数据"}), 200
        elif target_id:
            # 兼容旧的ID查询方式
            final_target_ids = [target_id]
        else:
            return jsonify({"code": 400, "message": "必须提供 targetId 或 targetName"}), 400
        # --- 预处理逻辑结束 ---

        # 获取数据类型，默认为多个数据类型
        data_types = params.get('dataType', [1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13])

        # 数据集合初始化
        all_items = []

        # --- 步骤3：循环ID列表，执行查询 ---
        for current_id in final_target_ids:
            # 创建一个临时的参数副本，用于每次查询
            loop_params = params.copy()
            loop_params['targetId'] = current_id

            # 查询测绘产品数据（DataType 1）
            if 1 in data_types:
                # 查询 DWD_Fixed_Target_Rel 表的测绘产品数据
                fixed_target_result = query_fdl_sur_production_internal(loop_params, target_type='normal',
                                                                        _internal_call=True)
                if fixed_target_result['code'] == 200:
                    for item in fixed_target_result['data']['items']:
                        item['sourceType'] = 'fixed_target'
                    all_items.extend(fixed_target_result['data']['items'])

                # 查询 DWD_Mobile_Target_Rel 表的测绘产品数据
                mobile_target_result = query_fdl_sur_production_internal(loop_params, target_type='mobile',
                                                                         _internal_call=True)
                if mobile_target_result['code'] == 200:
                    for item in mobile_target_result['data']['items']:
                        item['sourceType'] = 'mobile_target'
                    all_items.extend(mobile_target_result['data']['items'])

                # 查询 DWD_Area_Target_Rel 表的测绘产品数据
                area_target_result = query_fdl_sur_production_internal(loop_params, target_type='area',
                                                                       _internal_call=True)
                if area_target_result['code'] == 200:
                    for item in area_target_result['data']['items']:
                        item['sourceType'] = 'area_target'
                    all_items.extend(area_target_result['data']['items'])

            # 查询观测需求数据（DataType 2）
            if 2 in data_types:
                fixed_target_result = query_ods_msg_cf_internal(loop_params, target_type='normal', _internal_call=True)
                if fixed_target_result['code'] == 200:
                    for item in fixed_target_result['data']['items']:
                        item['sourceType'] = 'fixed_target'
                    all_items.extend(fixed_target_result['data']['items'])
                mobile_target_result = query_ods_msg_cf_internal(loop_params, target_type='mobile', _internal_call=True)
                if mobile_target_result['code'] == 200:
                    for item in mobile_target_result['data']['items']:
                        item['sourceType'] = 'mobile_target'
                    all_items.extend(mobile_target_result['data']['items'])
                area_target_result = query_ods_msg_cf_internal(loop_params, target_type='area', _internal_call=True)
                if area_target_result['code'] == 200:
                    for item in area_target_result['data']['items']:
                        item['sourceType'] = 'area_target'
                    all_items.extend(area_target_result['data']['items'])

            # 查询站计划数据（DataType 3）
            if 3 in data_types:
                fixed_target_result = query_ods_msg_st_plan_internal(loop_params, target_type='normal',
                                                                     _internal_call=True)
                if fixed_target_result['code'] == 200:
                    for item in fixed_target_result['data']['items']:
                        item['sourceType'] = 'fixed_target'
                    all_items.extend(fixed_target_result['data']['items'])
                mobile_target_result = query_ods_msg_st_plan_internal(loop_params, target_type='mobile',
                                                                      _internal_call=True)
                if mobile_target_result['code'] == 200:
                    for item in mobile_target_result['data']['items']:
                        item['sourceType'] = 'mobile_target'
                    all_items.extend(mobile_target_result['data']['items'])
                area_target_result = query_ods_msg_st_plan_internal(loop_params, target_type='area',
                                                                    _internal_call=True)
                if area_target_result['code'] == 200:
                    for item in area_target_result['data']['items']:
                        item['sourceType'] = 'area_target'
                    all_items.extend(area_target_result['data']['items'])

            # 查询卫星计划数据（DataType 4）
            if 4 in data_types:
                fixed_target_result = query_ods_msg_sl_plan_internal(loop_params, target_type='normal',
                                                                     _internal_call=True)
                if fixed_target_result['code'] == 200:
                    for item in fixed_target_result['data']['items']:
                        item['sourceType'] = 'fixed_target'
                    all_items.extend(fixed_target_result['data']['items'])
                mobile_target_result = query_ods_msg_sl_plan_internal(loop_params, target_type='mobile',
                                                                      _internal_call=True)
                if mobile_target_result['code'] == 200:
                    for item in mobile_target_result['data']['items']:
                        item['sourceType'] = 'mobile_target'
                    all_items.extend(mobile_target_result['data']['items'])
                area_target_result = query_ods_msg_sl_plan_internal(loop_params, target_type='area',
                                                                    _internal_call=True)
                if area_target_result['code'] == 200:
                    for item in area_target_result['data']['items']:
                        item['sourceType'] = 'area_target'
                    all_items.extend(area_target_result['data']['items'])

            # 查询信息文本数据（DataType 5）
            if 5 in data_types:
                fixed_target_result = query_ods_text_info_internal(loop_params, target_type='normal',
                                                                   _internal_call=True)
                if fixed_target_result['code'] == 200:
                    for item in fixed_target_result['data']['items']:
                        item['sourceType'] = 'fixed_target'
                    all_items.extend(fixed_target_result['data']['items'])
                mobile_target_result = query_ods_text_info_internal(loop_params, target_type='mobile',
                                                                    _internal_call=True)
                if mobile_target_result['code'] == 200:
                    for item in mobile_target_result['data']['items']:
                        item['sourceType'] = 'mobile_target'
                    all_items.extend(mobile_target_result['data']['items'])
                area_target_result = query_ods_text_info_internal(loop_params, target_type='area', _internal_call=True)
                if area_target_result['code'] == 200:
                    for item in area_target_result['data']['items']:
                        item['sourceType'] = 'area_target'
                    all_items.extend(area_target_result['data']['items'])

            # 查询网络开源数据（DataType 6）
            if 6 in data_types:
                fixed_target_result = query_fdl_web_crawled_internal(loop_params, target_type='normal',
                                                                     _internal_call=True)
                if fixed_target_result['code'] == 200:
                    for item in fixed_target_result['data']['items']:
                        item['sourceType'] = 'fixed_target'
                    all_items.extend(fixed_target_result['data']['items'])
                mobile_target_result = query_fdl_web_crawled_internal(loop_params, target_type='mobile',
                                                                      _internal_call=True)
                if mobile_target_result['code'] == 200:
                    for item in mobile_target_result['data']['items']:
                        item['sourceType'] = 'mobile_target'
                    all_items.extend(mobile_target_result['data']['items'])
                area_target_result = query_fdl_web_crawled_internal(loop_params, target_type='area',
                                                                    _internal_call=True)
                if area_target_result['code'] == 200:
                    for item in area_target_result['data']['items']:
                        item['sourceType'] = 'area_target'
                    all_items.extend(area_target_result['data']['items'])

            # 查询EO影像数据（DataType 7）
            if 7 in data_types:
                fixed_target_result = query_eo_images_internal(loop_params, target_type='normal', _internal_call=True)
                if fixed_target_result['code'] == 200:
                    for item in fixed_target_result['data']['items']:
                        item['sourceType'] = 'fixed_target'
                    all_items.extend(fixed_target_result['data']['items'])
                mobile_target_result = query_eo_images_internal(loop_params, target_type='mobile', _internal_call=True)
                if mobile_target_result['code'] == 200:
                    for item in mobile_target_result['data']['items']:
                        item['sourceType'] = 'mobile_target'
                    all_items.extend(mobile_target_result['data']['items'])
                area_target_result = query_eo_images_internal(loop_params, target_type='area', _internal_call=True)
                if area_target_result['code'] == 200:
                    for item in area_target_result['data']['items']:
                        item['sourceType'] = 'area_target'
                    all_items.extend(area_target_result['data']['items'])

            # 查询产品信息数据（DataType 8和9）
            if 8 in data_types or 9 in data_types:
                fixed_target_result = query_target_product_information_internal(loop_params, target_type='normal',
                                                                                _internal_call=True)
                if fixed_target_result['code'] == 200:
                    for item in fixed_target_result['data']['items']:
                        item['sourceType'] = 'fixed_target'
                    all_items.extend(fixed_target_result['data']['items'])
                mobile_target_result = query_target_product_information_internal(loop_params, target_type='mobile',
                                                                                 _internal_call=True)
                if mobile_target_result['code'] == 200:
                    for item in mobile_target_result['data']['items']:
                        item['sourceType'] = 'mobile_target'
                    all_items.extend(mobile_target_result['data']['items'])
                area_target_result = query_target_product_information_internal(loop_params, target_type='area',
                                                                               _internal_call=True)
                if area_target_result['code'] == 200:
                    for item in area_target_result['data']['items']:
                        item['sourceType'] = 'area_target'
                    all_items.extend(area_target_result['data']['items'])

            # 查询目标固定数据（DataType 10）
            if 10 in data_types:
                fixed_target_result = query_target_fixed_targets_internal(loop_params, target_type='normal',
                                                                          _internal_call=True)
                if fixed_target_result['code'] == 200:
                    for item in fixed_target_result['data']['items']:
                        item['sourceType'] = 'fixed_target'
                    all_items.extend(fixed_target_result['data']['items'])
                mobile_target_result = query_target_fixed_targets_internal(loop_params, target_type='mobile',
                                                                           _internal_call=True)
                if mobile_target_result['code'] == 200:
                    for item in mobile_target_result['data']['items']:
                        item['sourceType'] = 'mobile_target'
                    all_items.extend(mobile_target_result['data']['items'])
                area_target_result = query_target_fixed_targets_internal(loop_params, target_type='area',
                                                                         _internal_call=True)
                if area_target_result['code'] == 200:
                    for item in area_target_result['data']['items']:
                        item['sourceType'] = 'area_target'
                    all_items.extend(area_target_result['data']['items'])

            # 查询目标知识数据（DataType 11）
            if 11 in data_types:
                fixed_target_result = query_target_knowledge_internal(loop_params, target_type='normal',
                                                                      _internal_call=True)
                if fixed_target_result['code'] == 200:
                    for item in fixed_target_result['data']['items']:
                        item['sourceType'] = 'fixed_target'
                    all_items.extend(fixed_target_result['data']['items'])
                mobile_target_result = query_target_knowledge_internal(loop_params, target_type='mobile',
                                                                       _internal_call=True)
                if mobile_target_result['code'] == 200:
                    for item in mobile_target_result['data']['items']:
                        item['sourceType'] = 'mobile_target'
                    all_items.extend(mobile_target_result['data']['items'])
                area_target_result = query_target_knowledge_internal(loop_params, target_type='area',
                                                                     _internal_call=True)
                if area_target_result['code'] == 200:
                    for item in area_target_result['data']['items']:
                        item['sourceType'] = 'area_target'
                    all_items.extend(area_target_result['data']['items'])

            # 查询目标样本数据（DataType 12）
            if 12 in data_types:
                mobile_target_result = query_target_sample_images_internal(loop_params, target_type='mobile',
                                                                           _internal_call=True)
                if mobile_target_result['code'] == 200:
                    for item in mobile_target_result['data']['items']:
                        item['sourceType'] = 'mobile_target'
                    all_items.extend(mobile_target_result['data']['items'])
                area_target_result = query_target_sample_images_internal(loop_params, target_type='area',
                                                                         _internal_call=True)
                if area_target_result['code'] == 200:
                    for item in area_target_result['data']['items']:
                        item['sourceType'] = 'area_target'
                    all_items.extend(area_target_result['data']['items'])

            # 查询事件关联数据（DataType 13）
            if 13 in data_types:
                fixed_target_result = query_events_internal(loop_params, target_type='normal', _internal_call=True)
                if fixed_target_result['code'] == 200:
                    for item in fixed_target_result['data']['items']:
                        item['sourceType'] = 'fixed_target'
                    all_items.extend(fixed_target_result['data']['items'])
                mobile_target_result = query_events_internal(loop_params, target_type='mobile', _internal_call=True)
                if mobile_target_result['code'] == 200:
                    for item in mobile_target_result['data']['items']:
                        item['sourceType'] = 'mobile_target'
                    all_items.extend(mobile_target_result['data']['items'])
                area_target_result = query_events_internal(loop_params, target_type='area', _internal_call=True)
                if area_target_result['code'] == 200:
                    for item in area_target_result['data']['items']:
                        item['sourceType'] = 'area_target'
                    all_items.extend(area_target_result['data']['items'])
        # 最终分页
        page_no = params['control'].get('pageNo')
        page = page_no if page_no is not None else params['control'].get('page', 1)
        page_size = params['control'].get('pageSize', 5)

        total_count = len(all_items)
        start_index = (page - 1) * page_size
        end_index = start_index + page_size
        paginated_items = all_items[start_index:end_index]

        return jsonify({
            "data": {"items": paginated_items,
                     "pagination": {"total": total_count, "page": page, "pageSize": page_size}},
            "code": 200, "message": "success"
        })

    except Exception as e:
        print(f"目标关联查询内部错误: {e}")
        print(traceback.format_exc())
        return jsonify({"code": 500, "message": "Internal Server Error"}), 500
