from typing import Callable
from functools import wraps
from . import kg_bp
from flask import request, current_app, render_template
from app.utils.response import ApiResponse
from app.extensions import db
from sqlalchemy import text
from ..schemas import EntitySchema, EntityCreateSchema, EntityUpdateSchema
from ..services.entity_services import EntityService
from ..models import Ontology, Attribute, Concept, Relation_Type, Entity, RelationInstance,FusionTask
from flask_jwt_extended import jwt_required
from app.utils.pagination import paginate_total
from ..utils.concept_hierarchy import get_concept_chain_map, build_concept_chain

# 创建 Schema 实例
entity_schema = EntitySchema()
entities_schema = EntitySchema(many=True)
entity_create_schema = EntityCreateSchema()
entity_update_schema = EntityUpdateSchema()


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


@kg_bp.route('/entities', methods=['POST'])
# @jwt_required()
def get_entities():
    """获取实体列表"""
    try:
        data = request.get_json()
        if not data:
            return ApiResponse.error("No data provided", code=400)
        # 获取分页参数
        page = data.get('page', 1)
        per_page = data.get('pageSize', 10)

        # 边界检查
        if page < 1:
            page = 1
        if per_page < 1:
            per_page = 10

        # 获取查询参数
        concepts_id = data.get('concepts_id', [])
        keyword = data.get('keyword', None)
        start_time = data.get('start_time', None)
        end_time = data.get('end_time', None)

        # 调用服务层获取查询对象
        query = EntityService.search_entities(
            concepts_id=concepts_id,
            keyword=keyword,
            start_time=start_time,
            end_time=end_time
        )
        query = query.order_by(Entity.id.desc())

        # 执行分页查询
        pagination_object = query.paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )

        # 获取分页项和序列化数据
        items = pagination_object.items
        items_data = entities_schema.dump(items)

        # 收集所有需要查询的概念ID
        concept_ids = set()
        for entity in items:
            if entity.concept_id:
                concept_ids.add(entity.concept_id)

        # 批量获取概念链映射
        concept_chains = get_concept_chain_map(concept_ids) if concept_ids else {}

        # 添加概念链字段
        for i, entity in enumerate(items):
            entity_data = items_data[i]

            if entity.concept_id in concept_chains:
                # 获取预计算的概念链并转换为字符串
                zh_chain_str = concept_chains[entity.concept_id][0]
                en_chain_str = concept_chains[entity.concept_id][1]
                entity_data['concept_chain_zh'] = zh_chain_str
                entity_data['concept_chain_en'] = en_chain_str
            elif entity.concept_id:
                # 实时计算单个概念链
                zh_chain, en_chain = build_concept_chain(entity.concept_id)
                # 将列表转换为箭头分隔的字符串
                zh_chain_str = " ← ".join(zh_chain)
                en_chain_str = " ← ".join(en_chain)
                entity_data['concept_chain_zh'] = zh_chain_str
                entity_data['concept_chain_en'] = en_chain_str
            else:
                # 无概念ID的情况
                entity_data['concept_chain_zh'] = ""
                entity_data['concept_chain_en'] = ""

        # 构建完整响应数据
        response_data = {
            'items': items_data,
            'total': pagination_object.total
        }

        return ApiResponse.success(data=response_data)

    except Exception as e:
        current_app.logger.error(f"获取实体列表失败: {str(e)}")
        return ApiResponse.error(message="Failed to get the Entity list", code=500)



@kg_bp.route('/entities/virtual_nodes', methods=['GET'])
def get_virtual_nodes():
    try:
        # 获取请求参数
        entity_id = request.args.get('entity_id')
        ontology_id = request.args.get('ontology_id')
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('pageSize', 5, type=int)
        relation_name = request.args.get('relation_name', None)  # 新增的关系名称筛选参数

        # 检查必填参数
        if not entity_id or not ontology_id:
            return ApiResponse.error(
                message="必填参数缺失: 需要提供'entity_id'和'ontology_id'",
                code=400
            )

        # 边界检查
        if page < 1: page = 1
        if page_size < 1: page_size = 5

        # 获取虚拟节点项
        items, total = EntityService.get_virtual_node_items(
            entity_id=int(entity_id),
            ontology_id=int(ontology_id),
            page=page,
            page_size=page_size,
            relation_name_filter=relation_name  # 传递筛选参数
        )

        # 构建响应
        return ApiResponse.success(data={
            "items": items,
            "total": total
        })

    except ValueError as e:
        return ApiResponse.error(message=str(e), code=400)
    except Exception as e:
        return ApiResponse.error(message=str(e), code=500)


@kg_bp.route('/entities/<string:entity_id>', methods=['GET'])
# @jwt_required()
def get_entity(entity_id):
    """获取实体详情 """
    try:
        result = EntityService.get_entity_by_id(entity_id)
        if not result:
            return ApiResponse.error(message=f"Entity ID '{entity_id}' does not exist", code=404)
        return ApiResponse.success(data=result)
    except Exception as e:
        current_app.logger.error(f"获取实体详情失败: {str(e)}")
        return ApiResponse.error(message=f"Failed to get Entity details: {str(e)}", code=500)



@kg_bp.route('/entities/create', methods=['POST'])
# @jwt_required()
@handle_service_errors
def create_entity():
    """
    创建新实体
    ---
    post:
      summary: 创建实体
      description: 创建新的实体
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/EntityCreate'
      responses:
        200:
          description: 实体创建成功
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
        data = entity_create_schema.load(json_data)

        # 调用服务层创建实体
        entity = EntityService.create_entity(data)

        # 序列化返回结果
        serialized_entity = entity_schema.dump(entity)

        return ApiResponse.success(
            data=serialized_entity,
            message="Entity created successfully",
            code=200
        )
    except Exception as e:
        current_app.logger.error(f"创建实体失败: {str(e)}")
        return ApiResponse.error(message=f"Failed to create Entity: {str(e)}", code=500)


@kg_bp.route('/entities/<string:entity_id>', methods=['PUT'])
# @jwt_required()
@handle_service_errors
def update_entity(entity_id):
    """
    更新实体信息
    ---
    put:
      summary: 更新实体
      description: 更新实体信息
      parameters:
        - name: entity_id
          in: path
          required: true
          schema:
            type: string
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/EntityUpdate'
      responses:
        200:
          description: 实体更新成功
        400:
          description: 请求数据无效
        404:
          description: 实体不存在
        500:
          description: 服务器内部错误
    """
    json_data = request.get_json()
    if not json_data:
        return ApiResponse.error(message="No data provided", code=400)

    try:
        # 验证并加载数据
        data = entity_update_schema.load(json_data)

        # 调用服务层更新实体
        updated_entity = EntityService.update_entity(entity_id, data)

        # 序列化返回结果
        serialized_entity = entity_schema.dump(updated_entity)

        return ApiResponse.success(
            data=serialized_entity,
            message="Entity updated successfully"
        )
    except Exception as e:
        current_app.logger.error(f"更新实体失败: {str(e)}")
        return ApiResponse.error(message="Failed to update Entity", code=500)


@kg_bp.route('/entities/<string:entity_id>', methods=['DELETE'])
# @jwt_required()
@handle_service_errors
def delete_entity(entity_id):
    """
    删除实体
    ---
    delete:
      summary: 删除实体
      description: 删除实体及其关联关系
      parameters:
        - name: entity_id
          in: path
          required: true
          schema:
            type: string
      responses:
        200:
          description: 实体删除成功
        404:
          description: 实体不存在
        500:
          description: 服务器内部错误
    """
    try:
        # 调用服务层删除实体
        result = EntityService.delete_entity(entity_id)

        # 返回删除结果
        return ApiResponse.success(message=result.get("message", "Knowledge_Graph deleted successfully"))
    except Exception as e:
        current_app.logger.error(f"删除实体失败: {str(e)}")
        return ApiResponse.error(message="Failed to delete Knowledge_Graph", code=500)
