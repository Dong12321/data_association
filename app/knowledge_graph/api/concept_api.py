from typing import Callable
from functools import wraps
from . import kg_bp
from flask import request, current_app, render_template
from app.utils.response import ApiResponse
from app.extensions import db
from sqlalchemy import text
from sqlalchemy.orm import selectinload
from ..schemas import  ConceptSchema, ConceptCreateSchema, ConceptUpdateSchema
from ..services.concept_services import ConceptService
from app.knowledge_graph.models import (
    Ontology, Attribute, Concept, Relation_Type,
    ConceptAttribute
)
from flask_jwt_extended import jwt_required
from app.utils.pagination import paginate_total, paginate_tree_structure

concept_schema = ConceptSchema()
concepts_schema = ConceptSchema(many=True)
concept_create_schema = ConceptCreateSchema()
concept_update_schema = ConceptUpdateSchema()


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


@kg_bp.route('/concepts', methods=['GET'])
# @jwt_required()
def get_concepts():
    """
    获取概念列表
    ---
    get:
      summary: 获取概念列表
      description: 根据本体ID或关键词搜索概念，支持分页、树形结构或平铺结构
      parameters:
        - name: ontology_id
          in: query
          description: 本体ID
          required: false
          schema:
            type: string
        - name: keyword
          in: query
          description: 搜索关键词
          required: false
          schema:
            type: string
        - name: format_type
          in: query
          description: 返回格式类型（'tree'树形结构或'flat'平铺结构）
          required: false
          schema:
            type: string
            default: tree
            enum: [tree, flat]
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
          description: 成功返回概念列表（树形或平铺结构）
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

        # 获取其他查询参数
        ontology_id = request.args.get('ontology_id', None)
        keyword = request.args.get('keyword', None)
        format_type = request.args.get('format_type', 'tree')

        # 调用服务层获取查询对象
        query = ConceptService.search_concepts(
            ontology_id=ontology_id,
            keyword=keyword,
            format_type=format_type  # 注意：服务层需兼容返回查询对象
        )

        # 执行分页查询（仅对平铺结构有效）
        if format_type == 'flat':
            pagination_object = query.paginate(
                page=page,
                per_page=per_page,
                error_out=False
            )
            return paginate_total(pagination_object, concepts_schema)
        else:
            # 树形结构：使用paginate_tree_structure函数进行分页处理
            # 注意：query已经是树形结构数据，不需要再通过Schema序列化
            return paginate_tree_structure(query, page, per_page)

    except Exception as e:
        current_app.logger.error(f"获取概念列表失败: {str(e)}")
        return ApiResponse.error(message="Failed to get the concept list", code=500)


@kg_bp.route('/concepts/<string:concept_id>', methods=['GET'])
# @jwt_required()
def get_concept(concept_id):
    """
    获取概念详情
    ---
    get:
      summary: 获取概念详情
      description: 根据概念ID获取概念详细信息，包括关联属性
      parameters:
        - name: concept_id
          in: path
          required: true
          schema:
            type: string
      responses:
        200:
          description: 成功返回概念详情
        404:
          description: 概念不存在
        500:
          description: 服务器内部错误
    """
    try:
        # 处理 concept_id 字符串格式，提取数字ID
        if isinstance(concept_id, str) and concept_id.startswith('concept_'):
            concept_id_int = int(concept_id.replace('concept_', ''))
        elif isinstance(concept_id, str):
            concept_id_int = int(concept_id)
        else:
            concept_id_int = concept_id

        # 使用selectinload预加载属性以及关联的属性详细信息
        concept = Concept.query.options(
            selectinload(Concept.concept_attributes).selectinload(ConceptAttribute.attribute)
        ).get(concept_id_int)
        if not concept:
            return ApiResponse.error(message=f"概念ID '{concept_id}' 不存在", code=404)

        # 使用模型的 to_dict 方法获取格式化的数据，包含属性详细信息
        return ApiResponse.success(data=concept.to_dict(include_attributes=True), message="ok")
    except Exception as e:
        current_app.logger.error(f"获取概念详情失败: {str(e)}")
        return ApiResponse.error(message="获取概念详情失败", code=500)



@kg_bp.route('/concepts/options', methods=['GET'])
def get_concept_options():
    """获取概念下拉框选项（支持按照本体ID过滤，只返回有父概念的概念）"""
    try:
        ontology_id = request.args.get('ontology_id', None)

        # 处理 ontology_id 字符串格式，提取数字ID
        ontology_id_int = None
        if ontology_id:
            if isinstance(ontology_id, str) and ontology_id.startswith('ontology_'):
                try:
                    ontology_id_int = int(ontology_id.replace('ontology_', ''))
                except ValueError:
                    return ApiResponse.error(message="本体ID格式错误", code=400)
            elif isinstance(ontology_id, str):
                try:
                    ontology_id_int = int(ontology_id)
                except ValueError:
                    return ApiResponse.error(message="本体ID必须是有效的整数", code=400)
            else:
                ontology_id_int = ontology_id

        # 构建基础查询，只查询parent_id不为0的概念
        base_query = db.session.query(
            Concept.id,
            Concept.name,
            Concept.parent_id
        ).filter(
            Concept.parent_id != 0,  # 只选择parent_id不为0的概念
            Concept.parent_id.isnot(None)  # 同时确保不为None
        )

        # 如果指定了本体ID，添加本体过滤条件
        if ontology_id_int:
            base_query = base_query.filter(
                Concept.ontology_id == ontology_id_int
            )

        concepts = base_query.all()

        # 获取所有父概念ID和对应的名称
        parent_ids = [c.parent_id for c in concepts if c.parent_id]
        parent_concepts = {}
        if parent_ids:
            parents = db.session.query(
                Concept.id,
                Concept.name
            ).filter(
                Concept.id.in_(parent_ids)
            ).all()
            parent_concepts = {p.id: p.name for p in parents}

        # 转换为前端需要的格式，使用父概念名称作为前缀
        options = []
        for concept in concepts:
            parent_name = parent_concepts.get(concept.parent_id, "Unknown")
            display_name = f"{parent_name} - {concept.name}"
            options.append({
                "id": concept.id,
                "name": display_name,
                "raw_name": concept.name,  # 保留原始名称供前端使用
                "parent_id": concept.parent_id,
                "parent_name": parent_name
            })

        return ApiResponse.success(data={"options": options}, message="ok")

    except Exception as e:
        current_app.logger.error(f"获取概念选项失败: {str(e)}")
        return ApiResponse.error(message="获取概念选项失败", code=500)


@kg_bp.route('/concepts', methods=['POST'])
# @jwt_required()
@handle_service_errors
def create_concept():
    """
    创建新概念
    ---
    post:
      summary: 创建概念
      description: 创建新概念，包括关联属性
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ConceptCreate'
      responses:
        200:
          description: 概念创建成功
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
        data = concept_create_schema.load(json_data)

        # 调用服务层创建概念
        concept = ConceptService.create_concept(data)

        # 返回创建结果 - 使用中文消息和正确的状态码
        return ApiResponse.success(
            data=concept,
            message="概念创建成功",
            code=200  # 使用 201 Created 状态码
        )
    except Exception as e:
        current_app.logger.error(f"创建概念失败: {str(e)}")
        return ApiResponse.error(message=f"创建概念失败: {str(e)}", code=500)


@kg_bp.route('/concepts/<string:concept_id>', methods=['PUT'])
# @jwt_required()
@handle_service_errors
def update_concept(concept_id):
    """
    更新概念信息
    ---
    put:
      summary: 更新概念
      description: 更新概念信息，包括属性和父概念
      parameters:
        - name: concept_id
          in: path
          required: true
          schema:
            type: string
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ConceptUpdate'
      responses:
        200:
          description: 概念更新成功
        400:
          description: 请求数据无效
        404:
          description: 概念不存在
        500:
          description: 服务器内部错误
    """
    json_data = request.get_json()
    if not json_data:
        return ApiResponse.error(message="No data provided", code=400)

    try:
        # 验证并加载数据
        data = concept_update_schema.load(json_data)

        # 调用服务层更新概念
        updated_concept = ConceptService.update_concept(concept_id, data)

        # 返回更新结果
        return ApiResponse.success(
            data=updated_concept,
            message="概念更新成功"
        )

    except Exception as e:
        current_app.logger.error(f"更新概念失败: {str(e)}")
        return ApiResponse.error(message=f"更新概念失败: {str(e)}", code=500)


@kg_bp.route('/concepts/<string:concept_id>', methods=['DELETE'])
# @jwt_required()
@handle_service_errors
def delete_concept(concept_id):
    """
    删除概念
    ---
    delete:
      summary: 删除概念
      description: 删除概念及其关联数据
      parameters:
        - name: concept_id
          in: path
          required: true
          schema:
            type: string
      responses:
        200:
          description: 概念删除成功
        404:
          description: 概念不存在
        500:
          description: 服务器内部错误
    """
    try:
        # 调用服务层删除概念
        ConceptService.delete_concept(concept_id)

        # 返回删除结果 - 符合要求格式返回null data
        return ApiResponse.success(data=None, message="概念删除成功")
    except Exception as e:
        current_app.logger.error(f"删除概念失败: {str(e)}")
        return ApiResponse.error(message="删除概念失败", code=500)