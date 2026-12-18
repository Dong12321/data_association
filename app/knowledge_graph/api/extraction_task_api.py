from typing import Callable
from functools import wraps
from . import kg_bp
from flask import request, current_app, render_template
from app.utils.response import ApiResponse
from app.extensions import db
from sqlalchemy import text
from ..schemas import ExtractionTaskSchema, ExtractionTaskCreateSchema, ExtractionTaskUpdateSchema
from ..services.extraction_task_services import ExtractionTaskService
from ..models import Dataset, MappingConfig, ExtractionTask
from flask_jwt_extended import jwt_required
from app.utils.pagination import paginate_total

extraction_task_schema = ExtractionTaskSchema()
extraction_tasks_schema = ExtractionTaskSchema(many=True)
extraction_task_create_schema = ExtractionTaskCreateSchema()
extraction_task_update_schema = ExtractionTaskUpdateSchema()


def handle_service_errors(func):
    """处理服务层异常的装饰器"""

    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError as ve:
            # 业务验证错误（400）
            current_app.logger.warning(f"业务验证错误: {str(ve)}")
            return ApiResponse.error(message=str(ve), code=400)
        except Exception as e:
            # 系统级错误（500）
            current_app.logger.error(f"服务操作失败: {str(e)}", exc_info=True)
            return ApiResponse.error(message="Internal Server Error", code=500)

    return wrapper



@kg_bp.route('/extraction_tasks', methods=['GET'])
# @jwt_required()
def get_extraction_tasks():
    """
    获取抽取任务列表
    ---
    get:
      summary: 获取抽取任务列表
      description: 根据配置ID获取抽取任务列表，支持分页
      parameters:
        - name: config_id
          in: query
          description: 关联的抽取配置ID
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
          description: 成功返回抽取任务列表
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
        config_id = request.args.get('config_id', None)

        # 调用服务层获取查询对象
        query = ExtractionTaskService.search_tasks(config_id)
        query = query.order_by(ExtractionTask.id.desc())
        # 执行分页查询
        pagination_object = query.paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )

        # 使用 paginate_total 处理分页响应
        return paginate_total(pagination_object, extraction_tasks_schema)
    except ValueError as ve:
        # 处理参数格式错误（如非数字page）
        current_app.logger.error(f"参数错误: {str(ve)}")
        return ApiResponse.error(message=str(ve), code=400)
    except Exception as e:
        current_app.logger.error(f"获取抽取任务列表失败: {str(e)}")
        return ApiResponse.error(message=f"Failed to get the Extraction_Task list: {str(e)}", code=500)


@kg_bp.route('/extraction_tasks/<string:task_id>', methods=['GET'])
# @jwt_required()
def get_extraction_task(task_id):
    """
    获取抽取任务详情
    ---
    get:
      summary: 获取抽取任务详情
      description: 根据ID获取抽取任务详情
      parameters:
        - name: task_id
          in: path
          required: true
          schema:
            type: string
      responses:
        200:
          description: 成功返回抽取任务详情
        404:
          description: 抽取任务不存在
        500:
          description: 服务器内部错误
    """
    try:
        task = ExtractionTaskService.get_task_by_id(task_id)
        if not task:
            return ApiResponse.error(message=f"Extraction_Task ID '{task_id}' does not exist", code=404)
        return ApiResponse.success(data=task)
    except Exception as e:
        current_app.logger.error(f"获取抽取任务详情失败: {str(e)}")
        return ApiResponse.error(message=f"Failed to get Extraction_Task details: {str(e)}", code=500)

@kg_bp.route('/extraction_tasks/options', methods=['GET'])
def get_extraction_task_options():
    """获取抽取任务下拉框选项"""
    try:

        config_id = request.args.get('config_id', None)
        # config = ExtractionConfig.query.get(config_id)
        # if not config:
        #     return ApiResponse.error(message=f"抽取配置ID {config_id} 不存在", code=404)


        # # 只查询必要的字段
        # tasks = db.session.query(
        #     ExtractionTask.id,
        #     ExtractionTask.name_task,
        #     ExtractionTask.name_config
        # ).filter(
        #     ExtractionTask.config_id == config_id
        # ).all()

        tasks = db.session.query(
            ExtractionTask.id,
            ExtractionTask.name_task
        )
        
        # 转换为前端需要的格式
        options = [{
            "id": str(o.id),
            "name": f"{o.name_task}"
        } for o in tasks]

        return ApiResponse.success(data={"options": options})

    except Exception as e:
        current_app.logger.error(f"获取抽取任务失败: {str(e)}")
        return ApiResponse.error(message="Failed to load options", code=500)

@kg_bp.route('/extraction_tasks', methods=['POST'])
# @jwt_required()
@handle_service_errors
def create_extraction_task():
    """
    创建新抽取任务
    ---
    post:
      summary: 创建抽取任务
      description: 创建新的抽取任务
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ExtractionTaskCreate'
      responses:
        200:
          description: 抽取任务创建成功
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
        data = extraction_task_create_schema.load(json_data)

        # 调用服务层创建抽取任务
        task = ExtractionTaskService.create_task(data)

        # 返回创建结果
        return ApiResponse.success(
            data=task,
            message="Extraction_Task created successfully",
            code=200
        )
    except Exception as e:
        current_app.logger.error(f"创建抽取任务失败: {str(e)}")
        return ApiResponse.error(message=f"Failed to create Extraction_Task: {str(e)}", code=500)


@kg_bp.route('/extraction_tasks/<string:task_id>', methods=['PUT'])
# @jwt_required()
@handle_service_errors
def update_extraction_task(task_id):
    """
    更新抽取任务信息
    ---
    put:
      summary: 更新抽取任务
      description: 更新抽取任务信息
      parameters:
        - name: task_id
          in: path
          required: true
          schema:
            type: string
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ExtractionTaskUpdate'
      responses:
        200:
          description: 抽取任务更新成功
        400:
          description: 请求数据无效
        404:
          description: 抽取任务不存在
        500:
          description: 服务器内部错误
    """
    json_data = request.get_json()
    if not json_data:
        return ApiResponse.error(message="No data provided", code=400)

    try:
        # 验证并加载数据
        data = extraction_task_update_schema.load(json_data)

        # 调用服务层更新抽取任务
        updated_task = ExtractionTaskService.update_task(task_id, data)

        # 返回更新结果
        return ApiResponse.success(
            data=updated_task,
            message="Extraction_Task updated successfully"
        )

    except Exception as e:
        current_app.logger.error(f"更新抽取任务失败: {str(e)}")
        return ApiResponse.error(message="Failed to update Extraction_Task", code=500)


@kg_bp.route('/extraction_tasks/<string:task_id>', methods=['DELETE'])
# @jwt_required()
@handle_service_errors
def delete_extraction_task(task_id):
    """
    删除抽取任务
    ---
    delete:
      summary: 删除抽取任务
      description: 删除抽取任务及其关联数据
      parameters:
        - name: task_id
          in: path
          required: true
          schema:
            type: string
      responses:
        200:
          description: 抽取任务删除成功
        404:
          description: 抽取任务不存在
        500:
          description: 服务器内部错误
    """
    try:
        # 调用服务层删除抽取任务
        result = ExtractionTaskService.delete_task(task_id)

        # 返回删除结果
        return ApiResponse.success(message="Extraction_Task deleted successfully")

    except Exception as e:
        current_app.logger.error(f"删除抽取任务失败: {str(e)}")
        return ApiResponse.error(message="Failed to delete Extraction_Task", code=500)