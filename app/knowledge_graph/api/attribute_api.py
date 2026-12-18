from typing import Callable
from functools import wraps
from . import kg_bp
from flask import request, current_app, render_template
from app.utils.response import ApiResponse
from app.extensions import db
from sqlalchemy import text
from ..schemas import  AttributeSchema, AttributeCreateSchema, AttributeUpdateSchema, Relation_TypeSchema, ConceptSchema
from ..services.attribute_services import AttributeService
from app.knowledge_graph.models import (
    Ontology, Attribute, Concept, Relation_Type,
    ConceptAttribute
)
from flask_jwt_extended import jwt_required
from app.utils.pagination import paginate_total

# 创建属性相关的 Schema 实例
attribute_schema = AttributeSchema()
attributes_schema = AttributeSchema(many=True)
attribute_create_schema = AttributeCreateSchema()
attribute_update_schema = AttributeUpdateSchema()

concept_schema = ConceptSchema()
relation_type_schema = Relation_TypeSchema()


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


@kg_bp.route('/attributes', methods=['GET'])
# @jwt_required()
def get_attributes():
    """获取属性列表（属性为独立实体，使用统一name字段）
    ---
    get:
      summary: 获取属性列表
      description: 分页查询属性列表，支持按关键词搜索。注意：属性当前作为独立实体存在，不再与特定本体模型绑定。
      parameters:
        - name: keyword
          in: query
          description: 搜索关键词（基于name、unit、description字段搜索）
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
          description: 成功返回属性列表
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
                      items:
                        type: array
                        items:
                          type: object
                          properties:
                            id:
                              type: string
                              example: "attr_xxxxx"
                              description: 属性ID
                            name:
                              type: string
                              example: "weight"
                              description: 属性名称（统一字段）
                            unit:
                              type: string
                              example: "kg"
                              description: 计量单位
                            description:
                              type: string
                              example: "物体的质量属性"
                              description: 描述信息
                            create_time:
                              type: string
                              format: date-time
                              example: "2023-05-10 08:30:45"
                            update_time:
                              type: string
                              format: date-time
                              example: "2023-05-15 14:22:18"
                      total:
                        type: integer
                        example: 25
        404:
          description: 属性不存在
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

        # 查询属性（当前为独立实体，不再按本体过滤）
        query = AttributeService.search_attributes(
            keyword=keyword
        )
        query = query.order_by(Attribute.id.desc())

        # 执行分页查询
        pagination_object = query.paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )

        # 使用 paginate_total 处理分页响应
        return paginate_total(pagination_object, attributes_schema)
    except ValueError as ve:
        current_app.logger.warning(f"业务验证错误: {str(ve)}")
        return ApiResponse.error(message=str(ve), code=400)
    except Exception as e:
        current_app.logger.error(f"获取属性列表失败: {str(e)}")
        return ApiResponse.error(message="获取属性列表失败", code=500)




@kg_bp.route('/attributes/options', methods=['GET'])
def get_attribute_options():
    """获取属性下拉框选项（公共属性，无需ontology_id参数）
    ---
    get:
      summary: 获取属性下拉框选项
      description: 获取所有公共属性作为下拉框选项，属性为独立实体，不提供ontology_id参数
      responses:
        200:
          description: 成功返回属性选项列表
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
                              example: "attr_xxxxx"
                              description: 属性ID
                            name:
                              type: string
                              example: "weight/kg"
                              description: 显示名称（名称/单位）
        500:
          description: 服务器内部错误
    """
    try:
        # 查询所有公共属性（属性为独立实体，无需本体关联）
        attributes = db.session.query(
            Attribute.id,
            Attribute.name,
            Attribute.unit
        ).all()

        # 转换为前端需要的格式: 名称/单位
        options = [{
            "id": o.id,
            "name": f"{o.name}/{o.unit}"
        } for o in attributes]

        return ApiResponse.success(
            data={"options": options},
            message="ok"
        )

    except Exception as e:
        current_app.logger.error(f"获取属性选项失败: {str(e)}")
        return ApiResponse.error(message="获取属性选项失败", code=500)


@kg_bp.route('/attributes', methods=['POST'])
# @jwt_required()
@handle_service_errors
def create_attribute():
    """创建新属性（属性为独立实体，无本体关联，使用统一name字段）
    ---
    post:
      summary: 创建属性
      description: 创建新的属性定义，属性为独立实体，不需要ontology_id，使用统一name字段
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              properties:
                name:
                  type: string
                  description: 属性名称（必填）
                  example: "length"
                unit:
                  type: string
                  description: 属性单位（必填）
                  example: "m"
                description:
                  type: string
                  description: 属性描述（可选）
                  example: "物体的尺寸属性"
              required:
                - name
                - unit
      responses:
        201:
          description: 属性创建成功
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
                    example: 属性创建成功
                  data:
                    type: object
                    properties:
                      id:
                        type: integer
                        example: 12345
                        description: 新创建的属性ID
                      name:
                        type: string
                        example: "length"
                        description: 属性名称
                      unit:
                        type: string
                        example: "m"
                        description: 属性单位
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
          description: 参数错误
        500:
          description: 服务器内部错误
    """
    json_data = request.get_json()
    if not json_data:
        return ApiResponse.error(message="请求数据不能为空", code=400)

    try:
        # 参数验证
        if 'name' not in json_data or 'unit' not in json_data:
            return ApiResponse.error(message="缺少必填参数：name 和 unit", code=400)

        # 验证并加载数据
        validated_data = attribute_create_schema.load(json_data)

        # 调用服务层创建属性
        new_attribute = AttributeService.create_attribute(validated_data)

        # 返回创建成功的信息（仅包含需要的字段）
        clean_response = {
            "id": str(new_attribute["id"]),
            "name": new_attribute["name"],
            "unit": new_attribute["unit"],
            "create_time": new_attribute["create_time"]
        }

        return ApiResponse.success(
            data=clean_response,
            message="属性创建成功",
            code=200  # 使用201 Created状态码
        )

    except ValueError as ve:
        # 业务验证错误
        current_app.logger.warning(f"参数验证错误: {str(ve)}")
        return ApiResponse.error(message=str(ve), code=400)
    except Exception as e:
        current_app.logger.error(f"创建属性失败: {str(e)}")
        return ApiResponse.error(message="创建属性失败", code=500)


@kg_bp.route('/attributes/<string:attribute_id>', methods=['PUT'])
# @jwt_required()
@handle_service_errors
def update_attribute(attribute_id):
    """
    更新属性信息
    ---
    put:
      summary: 更新属性
      description: 更新属性信息（不能修改本体ID、名称和单位）
      parameters:
        - name: attribute_id
          in: path
          required: true
          schema:
            type: string
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/AttributeUpdate'
      responses:
        200:
          description: 属性更新成功
        400:
          description: 请求数据无效
        404:
          description: 属性不存在
        500:
          description: 服务器内部错误
    """
    json_data = request.get_json()
    if not json_data:
        return ApiResponse.error(message="No data provided", code=400)

    try:
        # 验证并加载数据
        data = attribute_update_schema.load(json_data)

        # 调用服务层更新属性
        updated_attribute = AttributeService.update_attribute(attribute_id, data)

        # 返回更新结果（中文响应）
        return ApiResponse.success(
            data=updated_attribute,
            message="属性更新成功"
        )
    except ValueError as ve:
        # 业务验证错误
        current_app.logger.warning(f"参数验证错误: {str(ve)}")
        return ApiResponse.error(message=str(ve), code=400)
    except Exception as e:
        current_app.logger.error(f"更新属性失败: {str(e)}")
        return ApiResponse.error(message="更新属性失败", code=500)


@kg_bp.route('/attributes/<string:attribute_id>', methods=['DELETE'])
# @jwt_required()
@handle_service_errors
def delete_attribute(attribute_id):
    """删除属性（独立实体，级联自动处理关联关系）
    ---
    delete:
      summary: 删除属性
      description: 删除属性，属性为独立实体，级联会自动删除ConceptAttribute中的关联信息
      parameters:
        - name: attribute_id
          in: path
          required: true
          schema:
            type: string
          description: 属性唯一ID（整型）
      responses:
        200:
          description: 属性删除成功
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
                    example: 属性删除成功
                  data:
                    type: null
                    description: 删除结果为空
        404:
          description: 属性不存在
        500:
          description: 服务器内部错误
    """
    try:
        # 参数验证
        if not str(attribute_id).strip():
            return ApiResponse.error(message="属性ID不能为空", code=400)

        try:
            attribute_id_int = int(str(attribute_id).strip())
        except (ValueError, TypeError):
            return ApiResponse.error(message="属性ID必须是有效的整数", code=400)

        # 调用服务层删除属性（级联删除会自动处理ConceptAttribute关联）
        AttributeService.delete_attribute(attribute_id_int)

        # 返回删除成功的标准化响应
        return ApiResponse.success(
            data=None,
            message="属性删除成功"
        )

    except ValueError as ve:
        # 业务验证错误
        current_app.logger.warning(f"参数验证错误: {str(ve)}")
        return ApiResponse.error(message=str(ve), code=400)
    except Exception as e:
        current_app.logger.error(f"删除属性失败: {str(e)}")
        return ApiResponse.error(message="删除属性失败", code=500)