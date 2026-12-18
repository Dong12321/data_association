from typing import Callable
from functools import wraps
from . import kg_bp
from flask import request, current_app, render_template
from app.utils.response import ApiResponse
from app.extensions import db
from sqlalchemy import text
from ..schemas import MappingConfigSchema,  MappingConfigCreateSchema, MappingConfigUpdateSchema
from ..services.mapping_config_services import MappingConfigService
from ..models import Dataset, MappingConfig, ExtractionTask
from flask_jwt_extended import jwt_required
from app.utils.pagination import paginate_total

mapping_config_schema = MappingConfigSchema()
mapping_configs_schema = MappingConfigSchema(many=True)
mapping_config_create_schema = MappingConfigCreateSchema()
mapping_config_update_schema = MappingConfigUpdateSchema()


def handle_service_errors(func):
    """处理服务层异常的装饰器"""

    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError as ve:
            current_app.logger.warning(f"业务验证错误: {str(ve)}")
            return ApiResponse.error(message=str(ve), code=400)
        except Exception as e:
            current_app.logger.error(f"服务操作失败: {str(e)}", exc_info=True)
            return ApiResponse.error(message="Internal Server Error", code=500)

    return wrapper


@kg_bp.route('/mapping_configs', methods=['GET'])
# @jwt_required()
def get_mapping_configs():
    """
    获取映射配置列表
    ---
    get:
      summary: 获取映射配置列表，支持分页和关键词搜索
      parameters:
        - name: keyword
          in: query
          description: 搜索关键词
          required: false
          schema:
            type: string
        - name: page
          in: query
          description: 页码，从1开始
          required: false
          schema:
            type: integer
            default: 1
        - name: pageSize
          in: query
          description: 每页数量
          required: false
          schema:
            type: integer
            default: 10
      responses:
        200:
          description: 成功返回映射配置列表
        400:
          description: 分页参数无效
        500:
          description: 服务器内部错误
    """
    try:
        # 获取分页参数
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('pageSize', 10, type=int)

        # 边界检查
        if page < 1:
            page = 1
        if per_page < 1:
            per_page = 10

        # 获取查询参数
        keyword = request.args.get('keyword', None)

        # 调用服务层获取查询对象
        query = MappingConfigService.search_configs(keyword)
        query = query.order_by(MappingConfig.id.desc())
        # 执行分页查询
        pagination_object = query.paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )

        # 使用 paginate_total 处理分页响应
        return paginate_total(pagination_object, mapping_configs_schema)
    except ValueError as ve:
        # 处理参数格式错误（如非数字page）
        current_app.logger.error(f"参数错误: {str(ve)}")
        return ApiResponse.error(message=str(ve), code=400)
    except Exception as e:
        current_app.logger.error(f"获取映射配置列表失败: {str(e)}")
        return ApiResponse.error(message=f"Failed to get the Mapping_Config  list: {str(e)}", code=500)


@kg_bp.route('/mapping_configs/<string:config_id>', methods=['GET'])
# @jwt_required()
def get_mapping_config(config_id):
    """
    获取映射配置详情
    ---
    get:
      summary: 获取映射配置详情
      description: 根据ID获取映射配置详情
      parameters:
        - name: config_id
          in: path
          required: true
          schema:
            type: string
      responses:
        200:
          description: 成功返回映射配置详情
        404:
          description: 映射配置不存在
        500:
          description: 服务器内部错误
    """
    try:
        config = MappingConfigService.get_config_by_id(config_id)
        if not config:
            return ApiResponse.error(message=f"Mapping_Config ID '{config_id}' does not exist", code=404)
        return ApiResponse.success(data=config)
    except Exception as e:
        current_app.logger.error(f"获取映射配置详情失败: {str(e)}")
        return ApiResponse.error(message=f"Failed to get Mapping_Config details: {str(e)}", code=500)


@kg_bp.route('/mapping_configs/options', methods=['GET'])
def get_mapping_config_options():
    """获取映射配置下拉框选项"""
    try:
        # 只查询必要的字段 - 假设MappingConfig有统一的name字段
        mapping_configs = db.session.query(
            MappingConfig.id,
            MappingConfig.name
        ).all()

        # 转换为前端需要的格式
        options = [{
            "id": str(o.id),
            "name": f"{o.name}"
        } for o in mapping_configs]

        return ApiResponse.success(data={"options": options})

    except Exception as e:
        current_app.logger.error(f"获取抽取配置失败: {str(e)}")
        return ApiResponse.error(message="Failed to load options", code=500)

@kg_bp.route('/mapping_configs', methods=['POST'])
# @jwt_required()
@handle_service_errors
def create_mapping_config():
    """
    创建新映射配置
    ---
    post:
      summary: 创建映射配置
      description: 创建新的映射配置
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/MappingConfigCreate'
      responses:
        200:
          description: 映射配置创建成功
        400:
          description: 请求数据无效
        500:
          description: 服务器内部错误
    """
    json_data = request.get_json()
    if not json_data:
        return ApiResponse.error(message="No data provided", code=400)

    try:
        # 验证并加载数据
        data = mapping_config_create_schema.load(json_data)

        # 调用服务层创建映射配置
        config = MappingConfigService.create_config(data)

        # 返回创建结果
        return ApiResponse.success(
            data=config,
            message="Mapping_Config created successfully",
            code=200
        )
    except Exception as e:
        current_app.logger.error(f"创建映射配置失败: {str(e)}")
        return ApiResponse.error(message=f"Failed to create Mapping_Config: {str(e)}", code=500)


@kg_bp.route('/mapping_configs/<string:config_id>', methods=['PUT'])
# @jwt_required()
@handle_service_errors
def update_mapping_config(config_id):
    """
    更新映射配置信息
    ---
    put:
      summary: 更新映射配置
      description: 更新映射配置信息
      parameters:
        - name: config_id
          in: path
          required: true
          schema:
            type: string
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/MappingConfigUpdate'
      responses:
        200:
          description: 映射配置更新成功
        400:
          description: 请求数据无效
        404:
          description: 映射配置不存在
        500:
          description: 服务器内部错误
    """
    json_data = request.get_json()
    if not json_data:
        return ApiResponse.error(message="No data provided", code=400)

    try:
        # 验证并加载数据
        data = mapping_config_update_schema.load(json_data)

        # 调用服务层更新映射配置
        updated_config = MappingConfigService.update_config(config_id, data)

        # 返回更新结果
        return ApiResponse.success(
            data=updated_config,
            message="Mapping_Config updated successfully"
        )

    except Exception as e:
        current_app.logger.error(f"更新映射配置失败: {str(e)}")
        return ApiResponse.error(message="Failed to update Mapping_Config", code=500)


@kg_bp.route('/mapping_configs/<string:config_id>', methods=['DELETE'])
# @jwt_required()
@handle_service_errors
def delete_mapping_config(config_id):
    """
    删除映射配置
    ---
    delete:
      summary: 删除映射配置
      description: 删除映射配置及其关联数据
      parameters:
        - name: config_id
          in: path
          required: true
          schema:
            type: string
      responses:
        200:
          description: 映射配置删除成功
        404:
          description: 映射配置不存在
        500:
          description: 服务器内部错误
    """
    try:
        # 调用服务层删除映射配置
        result = MappingConfigService.delete_config(config_id)

        # 返回删除结果
        return ApiResponse.success(message="Mapping_Config deleted successfully")

    except Exception as e:
        current_app.logger.error(f"删除映射配置失败: {str(e)}")
        return ApiResponse.error(message="Failed to delete Mapping_Config", code=500)