from typing import Callable
from functools import wraps
from . import kg_bp
from flask import request, current_app, render_template
from app.utils.response import ApiResponse
from app.extensions import db
from sqlalchemy import text
from ..schemas import FusionTaskSchema, FusionTaskCreateSchema, FusionTaskUpdateSchema
from ..services.fusion_task_services import FusionTaskService
from ..models import Ontology, Attribute, Concept, Relation_Type, Entity, RelationInstance,FusionTask,ExtractionTask, MappingConfig
from flask_jwt_extended import jwt_required
from app.utils.pagination import paginate_total

# 创建 Schema 实例
fusion_task_schema = FusionTaskSchema()
fusion_tasks_schema = FusionTaskSchema(many=True)
fusion_task_create_schema = FusionTaskCreateSchema()
fusion_task_update_schema = FusionTaskUpdateSchema()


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


@kg_bp.route('/fusion_tasks', methods=['GET'])
# @jwt_required()
def get_fusion_tasks():
    """
    获取融合任务列表
    ---
    get:
      summary: 获取融合任务列表
      description: 获取所有融合任务，支持分页和多条件过滤
      parameters:
        - name: graph_id
          in: query
          description: 关联的知识图谱ID
          required: false
          schema:
            type: string
        - name: extractiontask_id
          in: query
          description: 关联的抽取任务ID
          required: false
          schema:
            type: string
        - name: status
          in: query
          description: 任务状态
          required: false
          schema:
            type: string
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
          description: 成功返回融合任务列表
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
        extractiontask_id = request.args.get('extractiontask_id', None)
        status = request.args.get('status', None)
        keyword = request.args.get('keyword', None)

        # 调用服务层获取查询对象
        query = FusionTaskService.search_fusion_tasks(
            extractiontask_id=extractiontask_id,
            status=status,
            keyword=keyword
        )
        query = query.order_by(FusionTask.id.desc())
        # 执行分页查询
        pagination_object = query.paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )


        response_data = paginate_total(pagination_object, fusion_tasks_schema)
        items = pagination_object.items
        items_data = fusion_tasks_schema.dump(items)

        # # 补充ontology_id字段
        # for item in items_data:
        #     graph_id = item.get('graph_id')
        #     if graph_id:
        #         graph = KnowledgeGraph.query.get(graph_id)
        #         item['ontology_id'] = graph.ontology_id if graph else None
        #     else:
        #         item['ontology_id'] = None

        # 补充ontology_id字段
        for item in items_data:
            extractiontask_id = item.get('extractiontask_id')
            if extractiontask_id:
                # 通过extractiontask_id查询ExtractionTask模型
                extraction_task = ExtractionTask.query.get(extractiontask_id)
                if extraction_task:
                    # 通过ExtractionTask的config_id查询ExtractionConfig模型
                    extraction_config = extraction_task.config
                    if extraction_config:
                        # 通过ExtractionConfig的mapping_id查询MappingConfig模型获取ontology_id
                        mapping_config = extraction_config.mapping_config
                        if mapping_config:
                            item['ontology_id'] = mapping_config.ontology_id
                        else:
                            item['ontology_id'] = None  # 处理mapping_config不存在的情况
                    else:
                        item['ontology_id'] = None  # 处理extraction_config不存在的情况
                else:
                    item['ontology_id'] = None  # 处理extraction_task不存在的情况
            else:
                item['ontology_id'] = None  # 处理extractiontask_id为空的情况

        # 构建完整响应数据
        response_data = {
            'code': 200,
            'data': {
                'items': items_data,
                'total': pagination_object.total
            },
            'message': 'ok'
        }

        return response_data
    except Exception as e:
        current_app.logger.error(f"获取融合任务列表失败: {str(e)}")
        return ApiResponse.error(message="Failed to get the Fusion_Task list", code=500)


@kg_bp.route('/fusion_tasks/<string:task_id>', methods=['GET'])
# @jwt_required()
def get_fusion_task(task_id):
    """
    获取融合任务详情
    ---
    get:
      summary: 获取融合任务详情
      description: 根据ID获取融合任务详情
      parameters:
        - name: task_id
          in: path
          required: true
          schema:
            type: string
      responses:
        200:
          description: 成功返回融合任务详情
        404:
          description: 融合任务不存在
        500:
          description: 服务器内部错误
    """
    try:
        fusion_task = FusionTaskService.get_fusion_task_by_id(task_id)
        if not fusion_task:
            return ApiResponse.error(message=f"Fusion_Task ID '{task_id}' does not exist", code=404)
        # 序列化对象
        serialized_fusion_task = fusion_task_schema.dump(fusion_task)

        return ApiResponse.success(data=serialized_fusion_task)
    except Exception as e:
        current_app.logger.error(f"获取融合任务详情失败: {str(e)}")
        return ApiResponse.error(message=f"Failed to get Fusion_Task: {str(e)}", code=500)


@kg_bp.route('/fusion_tasks', methods=['POST'])
# @jwt_required()
@handle_service_errors
def create_fusion_task():
    """
    创建新融合任务
    ---
    post:
      summary: 创建融合任务
      description: 创建新的融合任务
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/FusionTaskCreate'
      responses:
        200:
          description: 融合任务创建成功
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
        data = fusion_task_create_schema.load(json_data)

        # 调用服务层创建融合任务
        fusion_task = FusionTaskService.create_fusion_task(data)

        # 序列化返回结果
        serialized_fusion_task = fusion_task_schema.dump(fusion_task)

        return ApiResponse.success(
            data=serialized_fusion_task,
            message="Fusion_Task created successfully",
            code=200
        )
    except Exception as e:
        current_app.logger.error(f"创建融合任务失败: {str(e)}")
        return ApiResponse.error(message=f"Failed to create Fusion_Task: {str(e)}", code=500)


@kg_bp.route('/fusion_tasks/<string:task_id>', methods=['PUT'])
# @jwt_required()
@handle_service_errors
def update_fusion_task(task_id):
    """
    更新融合任务信息
    ---
    put:
      summary: 更新融合任务
      description: 更新融合任务信息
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
              $ref: '#/components/schemas/FusionTaskUpdate'
      responses:
        200:
          description: 融合任务更新成功
        400:
          description: 请求数据无效
        404:
          description: 融合任务不存在
        500:
          description: 服务器内部错误
    """
    json_data = request.get_json()
    if not json_data:
        return ApiResponse.error(message="No data provided", code=400)

    try:
        # 验证并加载数据
        data = fusion_task_update_schema.load(json_data)

        # 调用服务层更新融合任务
        updated_fusion_task = FusionTaskService.update_fusion_task(task_id, data)

        # 序列化返回结果
        serialized_fusion_task = fusion_task_schema.dump(updated_fusion_task)

        return ApiResponse.success(
            data=serialized_fusion_task,
            message="Fusion_Task updated successfully"
        )

    except Exception as e:
        current_app.logger.error(f"更新融合任务失败: {str(e)}")
        return ApiResponse.error(message="Failed to update Fusion_Task", code=500)


@kg_bp.route('/fusion_tasks/<string:task_id>', methods=['DELETE'])
# @jwt_required()
@handle_service_errors
def delete_fusion_task(task_id):
    """
    删除融合任务
    ---
    delete:
      summary: 删除融合任务
      description: 删除融合任务及其关联数据
      parameters:
        - name: task_id
          in: path
          required: true
          schema:
            type: string
      responses:
        200:
          description: 融合任务删除成功
        404:
          description: 融合任务不存在
        500:
          description: 服务器内部错误
    """
    try:
        # 调用服务层删除融合任务
        result = FusionTaskService.delete_fusion_task(task_id)

        # 返回删除结果
        return ApiResponse.success(message="Fusion_Task deleted successfully")

    except Exception as e:
        current_app.logger.error(f"删除融合任务失败: {str(e)}")
        return ApiResponse.error(message="Failed to delete Fusion_Task", code=500)