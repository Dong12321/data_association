from typing import Callable
from functools import wraps
from . import kg_bp
from flask import request, current_app, render_template
from app.utils.response import ApiResponse
from app.extensions import db
from sqlalchemy import text
from ..schemas import  OntologySchema, OntologyCreateSchema, OntologyUpdateSchema
from ..services.ontology_services import OntologyService
from app.knowledge_graph.models import (
    Ontology, Attribute, Concept, Relation_Type,
    ConceptAttribute
)
from flask_jwt_extended import jwt_required
from app.utils.pagination import paginate_total, paginate_tree_structure

# 创建模式实例
ontology_schema = OntologySchema()
ontologies_schema = OntologySchema(many=True)
ontology_create_schema = OntologyCreateSchema()
ontology_update_schema = OntologyUpdateSchema()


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
            current_app.logger.error(f"服务操作失败: {str(e)}")
            return ApiResponse.error(message="Internal Server Error", code=500)

    return wrapper


@kg_bp.route('/ontologies', methods=['GET'])
# @jwt_required()
def get_ontologies():
    """获取本体列表
    ---
    get:
      summary: 获取本体列表
      description: 获取所有本体或根据关键词搜索本体，支持分页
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
          description: 成功返回本体列表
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

        keyword = request.args.get('keyword', None)

        # 修改 search_ontologies 方法使其返回查询对象
        query = OntologyService.search_ontologies(keyword=keyword)

        # 执行分页查询
        pagination_object = query.paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )

        # 使用 paginate_total 处理分页响应
        return paginate_total(pagination_object, ontologies_schema)
    except Exception as e:
        current_app.logger.error(f"获取本体列表失败: {str(e)}")
        return ApiResponse.error(message="Failed to get the ontology list", code=500)


@kg_bp.route('/ontologies/<string:ontology_id>', methods=['GET'])
# @jwt_required()
def get_ontology(ontology_id):
    """获取单个本体详情（仅基础信息）
    ---
    get:
      summary: 获取本体详情
      description: 根据本体ID获取本体基础信息，不包含映射规则等复杂数据
      parameters:
        - name: ontology_id
          in: path
          required: true
          schema:
            type: string
          description: 本体唯一ID（路径参数）
      responses:
        200:
          description: 成功返回本体详情
          content:
            application/json:
              schema:
                type: object
                properties:
                  code:
                    type: integer
                    example: 200
                  message:
                    type: string
                    example: ok
                  data:
                    type: object
                    properties:
                      id:
                        type: integer
                        format: int64
                        example: 15
                      name:
                        type: string
                        example: "AI"
                      description:
                        type: string
                        example: "人工智能领域本体模型"
                      create_time:
                        type: string
                        format: date-time
                        example: "2023-05-10 08:30:45"
                      update_time:
                        type: string
                        format: date-time
                        example: "2023-05-15 14:22:18"
        400:
          description: 参数错误
        404:
          description: 本体不存在
        500:
          description: 服务器内部错误
    """
    try:
        # 参数验证 - 检查是否为空
        if not str(ontology_id).strip():
            return ApiResponse.error(message="本体ID不能为空", code=400)

        # 尝试转换为整数验证格式
        try:
            ontology_id_int = int(str(ontology_id).strip())
        except (ValueError, TypeError):
            return ApiResponse.error(message="本体ID必须是有效的整数", code=400)

        # 查询本体详情（仅基础信息）
        ontology = OntologyService.get_ontology_by_id(ontology_id_int)
        if not ontology:
            return ApiResponse.error(message=f"本体ID {ontology_id} 不存在", code=404)

        # 确保返回格式与您要求的一致，只包含基础字段，时间格式标准化
        clean_data = {
            "id": ontology["id"],
            "name": ontology["name"],
            "description": ontology["description"],
            "create_time": ontology["create_time"],
            "update_time": ontology["update_time"]
        }

        return ApiResponse.success(
            data=clean_data,
            message="ok"
        )

    except ValueError as ve:
        # 业务验证错误
        current_app.logger.warning(f"参数验证错误: {str(ve)}")
        return ApiResponse.error(message=str(ve), code=400)
    except Exception as e:
        current_app.logger.error(f"获取本体详情失败: {str(e)}")
        return ApiResponse.error(message="获取本体详情失败", code=500)


@kg_bp.route('/ontologies/options', methods=['GET'])
def get_ontology_options():
    """获取本体下拉框选项（用于前端选择器，直接使用统一名称字段）
    ---
    get:
      summary: 获取本体下拉框选项
      description: 获取本体下拉框选项用于前端选择器，直接使用统一的name字段，不再进行中英文名称拼接
      responses:
        200:
          description: 成功返回选项列表
          content:
            application/json:
              schema:
                type: object
                properties:
                  code:
                    type: integer
                    example: 200
                  message:
                    type: string
                    example: ok
                  data:
                    type: object
                    properties:
                      options:
                        type: array
                        items:
                          type: object
                          properties:
                            id:
                              type: string
                              example: "ontology_xxxxx"
                              description: 本体唯一ID
                            name:
                              type: string
                              example: "AI"
                              description: 本体统一名称（已合并中英文名称）
        500:
          description: 服务器内部错误
    """
    try:
        # 只查询必要的字段 - 直接使用统一的name字段，无需拼接
        ontologies = db.session.query(
            Ontology.id,
            Ontology.name
        ).all()

        # 转换为前端需要的格式 - 直接使用统一的name字段
        options = [{
            "id": o.id,
            "name": o.name
        } for o in ontologies]

        return ApiResponse.success(data={"options": options})

    except Exception as e:
        current_app.logger.error(f"获取本体选项失败: {str(e)}")
        return ApiResponse.error(message="Failed to load options", code=500)


@kg_bp.route('/ontologies/tree', methods=['GET'])
def get_ontology_tree():
    """获取本体层次化结果（使用统一name字段，支持多级嵌套）
    ---
    get:
      summary: 获取本体层次化树形结构
      description: 获取本体树的层次结构，后端自动过滤空概念，不再处理中英文名称拼接，直接使用统一name字段
      responses:
        200:
          description: 成功返回本体层次化树形结构
          content:
            application/json:
              schema:
                type: object
                properties:
                  code:
                    type: integer
                    example: 200
                  message:
                    type: string
                    example: ok
                  data:
                    type: array
                    items:
                      type: object
                      properties:
                        id:
                          type: string
                          example: "xxxx"
                        name:
                          type: string
                          example: "Product"
                        concepts:
                          type: array
                          items:
                            type: object
                            properties:
                              count:
                                type: integer
                                example: 10
                              concept_id:
                                type: integer
                                example: 1
                              name:
                                type: string
                                example: "Electronic"
                        children:
                          type: array
                          items:
                            type: object
                            description: 子本体模型，支持与父级相同结构
        400:
          description: 参数错误
        500:
          description: 服务器内部错误
    """
    try:
        # 获取层次化本体树结构，后端已自动过滤空概念
        tree = OntologyService.get_ontology_tree()
        return ApiResponse.success(
            data=tree,
            message="ok"
        )
    except ValueError as ve:
        current_app.logger.error(f"获取本体树失败: {str(ve)}")
        return ApiResponse.error(message="Failed to get ontology tree", code=400)
    except Exception as e:
        current_app.logger.error(f"获取本体树失败: {str(e)}")
        return ApiResponse.error(message="Failed to get ontology tree", code=500)


@kg_bp.route('/ontologies', methods=['POST'])
# @jwt_required()
@handle_service_errors
def create_ontology():
    """创建新的知识图谱本体模型（使用统一name字段）
    ---
    post:
      summary: 创建本体
      description: 创建新的知识图谱本体模型，使用统一的name字段，不再处理中英文名称拼接
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              properties:
                name:
                  type: string
                  description: 本体名称（必填）
                  example: "Medical"
                description:
                  type: string
                  description: 本体描述（可选）
                  example: "医疗健康领域本体"
              required:
                - name
      responses:
        201:
          description: 本体创建成功
          content:
            application/json:
              schema:
                type: object
                properties:
                  code:
                    type: integer
                    example: 201
                  message:
                    type: string
                    example: 本体创建成功
                  data:
                    type: object
                    properties:
                      id:
                        type: integer
                        example: 123
                        description: 新创建的本体ID
                      name:
                        type: string
                        example: "Medical"
                        description: 本体名称
                      description:
                        type: string
                        example: "医疗健康领域本体"
                        description: 本体描述
                      create_time:
                        type: string
                        format: date-time
                        example: "2023-06-01 09:15:33"
                        description: 创建时间
                      update_time:
                        type: string
                        format: date-time
                        example: "2023-06-01 09:15:33"
                        description: 更新时间
        400:
          description: 请求数据无效
        500:
          description: 服务器内部错误
    """
    json_data = request.get_json()
    if not json_data:
        return ApiResponse.error(message="请求数据不能为空", code=400)

    try:
        # 验证并加载数据
        validated_data = ontology_create_schema.load(json_data)

        # 调用服务层创建本体
        new_ontology = OntologyService.create_ontology(validated_data)

        # 返回创建成功的信息（仅包含需要的字段）
        clean_response = {
            "id": new_ontology["id"],
            "name": new_ontology["name"],
            "create_time": new_ontology["create_time"]
        }

        return ApiResponse.success(
            data=clean_response,
            message="本体创建成功",
            code=200  # 使用201 Created状态码
        )

    except ValueError as ve:
        # 业务验证错误
        current_app.logger.warning(f"业务验证错误: {str(ve)}")
        return ApiResponse.error(message=str(ve), code=400)
    except Exception as e:
        current_app.logger.error(f"创建本体失败: {str(e)}")
        return ApiResponse.error(message=f"创建本体失败", code=500)



@kg_bp.route('/ontologies/<string:ontology_id>', methods=['PUT'])
# @jwt_required()
@handle_service_errors
def update_ontology(ontology_id):
    """更新本体元数据（使用统一name字段支持name/description更新）
    ---
    put:
      summary: 更新本体
      description: 更新本体元数据，支持name和description字段更新，使用统一name字段，不再处理中英文名称拼接
      parameters:
        - name: ontology_id
          in: path
          required: true
          schema:
            type: string
          description: 本体唯一ID
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              properties:
                name:
                  type: string
                  description: 本体名称（可选，提供时更新）
                  example: "test"
                description:
                  type: string
                  description: 本体描述信息（可选）
                  example: "更新后的描述信息"
      responses:
        200:
          description: 本体更新成功
          content:
            application/json:
              schema:
                type: object
                properties:
                  code:
                    type: integer
                    example: 200
                  message:
                    type: string
                    example: 本体更新成功
                  data:
                    type: object
                    properties:
                      id:
                        type: integer
                        example: 1
                        description: 本体ID
                      name:
                        type: string
                        example: "test"
                        description: 本体名称
                      description:
                        type: string
                        example: "更新后的描述信息"
                        description: 本体描述
                      create_time:
                        type: string
                        format: date-time
                        example: "2025-06-11 10:00:43"
                        description: 创建时间
                      update_time:
                        type: string
                        format: date-time
                        example: "2025-06-12 12:41:34"
                        description: 更新时间
        400:
          description: 参数错误
        500:
          description: 服务器内部错误
    """
    json_data = request.get_json()
    if not json_data:
        return ApiResponse.error(message="请求数据不能为空", code=400)

    try:
        # 参数验证 - 检查ID是否有效
        if not str(ontology_id).strip():
            return ApiResponse.error(message="本体ID不能为空", code=400)

        try:
            ontology_id_int = int(str(ontology_id).strip())
        except (ValueError, TypeError):
            return ApiResponse.error(message="本体ID必须是有效的整数", code=400)

        # 验证并加载数据
        validated_data = ontology_update_schema.load(json_data)

        # 调用服务层更新本体
        updated_ontology = OntologyService.update_ontology(ontology_id_int, validated_data)

        # 返回精简的更新结果（仅包含需要的字段）
        clean_response = {
            "id": updated_ontology["id"],
            "name": updated_ontology["name"],
            "description": updated_ontology["description"],
            "create_time": updated_ontology["create_time"],
            "update_time": updated_ontology["update_time"]
        }

        return ApiResponse.success(
            data=clean_response,
            message="本体更新成功"
        )

    except ValueError as ve:
        # 业务验证错误
        current_app.logger.warning(f"业务验证错误: {str(ve)}")
        return ApiResponse.error(message=str(ve), code=400)
    except Exception as e:
        current_app.logger.error(f"更新本体失败: {str(e)}")
        return ApiResponse.error(message="更新本体失败", code=500)


@kg_bp.route('/ontologies/<string:ontology_id>', methods=['DELETE'])
# @jwt_required()
@handle_service_errors
def delete_ontology(ontology_id):
    """删除本体及其关联概念（保留公共属性和关系）
    ---
    delete:
      summary: 删除本体
      description: 删除本体及其所有关联概念数据，保留属性和关系等公共资源
      parameters:
        - name: ontology_id
          in: path
          required: true
          schema:
            type: string
          description: 本体唯一ID（整数）
      responses:
        200:
          description: 本体删除成功
          content:
            application/json:
              schema:
                type: object
                properties:
                  code:
                    type: integer
                    example: 200
                  message:
                    type: string
                    example: 本体删除成功
                  data:
                    type: null
                    description: 删除结果为空
        400:
          description: 参数错误
        404:
          description: 本体不存在
        500:
          description: 服务器内部错误
    """
    try:
        # 参数验证
        if not str(ontology_id).strip():
            return ApiResponse.error(message="本体ID不能为空", code=400)

        try:
            ontology_id_int = int(str(ontology_id).strip())
        except (ValueError, TypeError):
            return ApiResponse.error(message="本体ID必须是有效的整数", code=400)

        # 调用服务层删除本体
        OntologyService.delete_ontology(ontology_id_int)

        # 返回删除成功的标准化响应
        return ApiResponse.success(
            data=None,
            message="本体删除成功"
        )

    except ValueError as ve:
        # 业务验证错误
        current_app.logger.warning(f"参数验证错误: {str(ve)}")
        return ApiResponse.error(message=str(ve), code=400)
    except Exception as e:
        current_app.logger.error(f"删除本体失败: {str(e)}")
        return ApiResponse.error(message="删除本体失败", code=500)

