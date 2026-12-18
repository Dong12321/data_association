from typing import Callable
from functools import wraps
from . import kg_bp
from flask import request, current_app, render_template
from app.utils.response import ApiResponse
from app.extensions import db
from sqlalchemy import text
from ..schemas import RelationInstanceSchema, RelationInstanceCreateSchema, RelationInstanceUpdateSchema
from ..services.relation_instance_services import RelationInstanceService
from ..models import Ontology, Attribute, Concept, Relation_Type, Entity, RelationInstance,FusionTask
from flask_jwt_extended import jwt_required
from app.utils.pagination import paginate_total

# 创建 Schema 实例
relation_instance_schema = RelationInstanceSchema()
relation_instances_schema = RelationInstanceSchema(many=True)
relation_instance_create_schema = RelationInstanceCreateSchema()
relation_instance_update_schema = RelationInstanceUpdateSchema()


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
            return ApiResponse.error(message="处理请求时发生错误", code=500)

    return wrapper


@kg_bp.route('/relation_instances', methods=['GET'])
# @jwt_required()
def get_relation_instances():
    """
    获取关系实例列表
    ---
    get:
      summary: 获取关系实例列表
      description: 获取所有关系实例，支持分页和多种过滤条件
      parameters:
        - name: graph_id
          in: query
          description: 关联的知识图谱ID
          required: false
          schema:
            type: string
        - name: relation_id
          in: query
          description: 关联的关系类型ID
          required: false
          schema:
            type: string
        - name: head_entity
          in: query
          description: 头实体ID
          required: false
          schema:
            type: string
        - name: tail_entity
          in: query
          description: 尾实体ID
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
          description: 成功返回关系实例列表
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
        relation_id = request.args.get('relation_id', None)
        head_entity = request.args.get('head_entity', None)
        tail_entity = request.args.get('tail_entity', None)
        keyword = request.args.get('keyword', None)

        # 调用服务层获取查询对象
        query = RelationInstanceService.search_relation_instances(
            relation_id=relation_id,
            head_entity=head_entity,
            tail_entity=tail_entity,
            keyword=keyword
        )
        query = query.order_by(RelationInstance.id.desc())
        # 执行分页查询
        pagination_object = query.paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )

        # 使用 paginate_total 处理分页响应
        return paginate_total(pagination_object, relation_instances_schema)
    except Exception as e:
        current_app.logger.error(f"获取关系实例列表失败: {str(e)}")
        return ApiResponse.error(message="获取关系实例列表失败", code=500)


@kg_bp.route('/relation_instances/<string:relation_instance_id>', methods=['GET'])
# @jwt_required()
def get_relation_instance(relation_instance_id):
    """
    获取关系实例详情
    ---
    get:
      summary: 获取关系实例详情
      description: 根据ID获取关系实例详情
      parameters:
        - name: relation_instance_id
          in: path
          required: true
          schema:
            type: string
      responses:
        200:
          description: 成功返回关系实例详情
        404:
          description: 关系实例不存在
        500:
          description: 服务器内部错误
    """
    try:
        relation_instance = RelationInstanceService.get_relation_instance_by_id(relation_instance_id)
        if not relation_instance:
            return ApiResponse.error(message=f"关系实例ID '{relation_instance_id}' 不存在", code=404)

        # 序列化对象
        serialized_relation_instance = relation_instance_schema.dump(relation_instance)
        return ApiResponse.success(data=serialized_relation_instance)
    except Exception as e:
        current_app.logger.error(f"获取关系实例详情失败: {str(e)}")
        return ApiResponse.error(message=f"获取关系实例详情失败: {str(e)}", code=500)


@kg_bp.route('/relation_instances', methods=['POST'])
# @jwt_required()
@handle_service_errors
def create_relation_instance():
    """
    创建新关系实例
    ---
    post:
      summary: 创建关系实例
      description: 创建新的关系实例
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/RelationInstanceCreate'
      responses:
        200:
          description: 关系实例创建成功
        400:
          description: 请求数据无效
        500:
          description: 服务器内部错误
    """
    json_data = request.get_json()
    if not json_data:
        return ApiResponse.error(message="未提供创建数据", code=400)

    try:
        # 验证并加载数据
        data = relation_instance_create_schema.load(json_data)

        # 调用服务层创建关系实例
        relation_instance = RelationInstanceService.create_relation_instance(data)

        # 序列化返回结果
        serialized_relation_instance = relation_instance_schema.dump(relation_instance)

        return ApiResponse.success(
            data=serialized_relation_instance,
            message="关系实例创建成功",
            code=200
        )
    except Exception as e:
        current_app.logger.error(f"创建关系实例失败: {str(e)}")
        return ApiResponse.error(message=f"创建关系实例失败: {str(e)}", code=500)


@kg_bp.route('/relation_instances/<string:relation_instance_id>', methods=['PUT'])
# @jwt_required()
@handle_service_errors
def update_relation_instance(relation_instance_id):
    """
    更新关系实例信息
    ---
    put:
      summary: 更新关系实例
      description: 更新关系实例信息
      parameters:
        - name: relation_instance_id
          in: path
          required: true
          schema:
            type: string
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/RelationInstanceUpdate'
      responses:
        200:
          description: 关系实例更新成功
        400:
          description: 请求数据无效
        404:
          description: 关系实例不存在
        500:
          description: 服务器内部错误
    """
    json_data = request.get_json()
    if not json_data:
        return ApiResponse.error(message="未提供更新数据", code=400)

    try:
        # 验证并加载数据
        data = relation_instance_update_schema.load(json_data)

        # 调用服务层更新关系实例
        updated_relation_instance = RelationInstanceService.update_relation_instance(relation_instance_id, data)

        # 序列化返回结果
        serialized_relation_instance = relation_instance_schema.dump(updated_relation_instance)

        return ApiResponse.success(
            data=serialized_relation_instance,
            message="关系实例更新成功"
        )
    except ValueError as ve:
        # 关系实例不存在的特定处理
        if "关系实例不存在" in str(ve):
            return ApiResponse.error(message=str(ve), code=404)
        raise
    except Exception as e:
        current_app.logger.error(f"更新关系实例失败: {str(e)}")
        return ApiResponse.error(message="更新关系实例失败", code=500)


@kg_bp.route('/relation_instances/<string:relation_instance_id>', methods=['DELETE'])
# @jwt_required()
@handle_service_errors
def delete_relation_instance(relation_instance_id):
    """
    删除关系实例
    ---
    delete:
      summary: 删除关系实例
      description: 删除关系实例
      parameters:
        - name: relation_instance_id
          in: path
          required: true
          schema:
            type: string
      responses:
        200:
          description: 关系实例删除成功
        404:
          description: 关系实例不存在
        500:
          description: 服务器内部错误
    """
    try:
        # 调用服务层删除关系实例
        result = RelationInstanceService.delete_relation_instance(relation_instance_id)

        # 返回删除结果
        return ApiResponse.success(message=result.get("message", "关系实例删除成功"))
    except ValueError as ve:
        # 关系实例不存在的特定处理
        if "关系实例不存在" in str(ve):
            return ApiResponse.error(message=str(ve), code=404)
        raise
    except Exception as e:
        current_app.logger.error(f"删除关系实例失败: {str(e)}")
        return ApiResponse.error(message="删除关系实例失败", code=500)