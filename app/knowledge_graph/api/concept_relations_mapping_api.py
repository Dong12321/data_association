from typing import Callable
from functools import wraps
from . import kg_bp
from flask import request, current_app
from app.utils.response import ApiResponse
from ..schemas.data_type_schemas import (
    ConceptRelationsMappingSchema,
    ConceptRelationsMappingCreateSchema,
    ConceptRelationsMappingUpdateSchema,
    ConceptRelationsMappingQuerySchema
)
from ..services.concept_relations_mapping_services import ConceptRelationsMappingService
from ..models.data_type import ConceptRelationsMapping, ConceptEntityMapping
from ..models import Relation_Type
from app.utils.pagination import paginate_total

# 创建 Schema 实例
relation_mapping_schema = ConceptRelationsMappingSchema()
relation_mappings_schema = ConceptRelationsMappingSchema(many=True)
relation_mapping_create_schema = ConceptRelationsMappingCreateSchema()
relation_mapping_update_schema = ConceptRelationsMappingUpdateSchema()
relation_mapping_query_schema = ConceptRelationsMappingQuerySchema()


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


@kg_bp.route('/relation-mappings', methods=['GET'])
def get_relation_mappings():
    """
    查询概念关系映射列表，支持多条件搜索
    ---
    get:
      summary: 查询概念关系映射列表
      description: 支持按头部映射、尾部映射、关系类型搜索（返回所有数据）
      parameters:
        - name: head_mapping_id
          in: query
          description: 头部概念属性映射ID
          required: false
          schema:
            type: integer
        - name: tail_mapping_id
          in: query
          description: 尾部概念属性映射ID
          required: false
          schema:
            type: integer
        - name: relationtype_id
          in: query
          description: 关系类型ID
          required: false
          schema:
            type: integer
      responses:
        200:
          description: 成功返回映射列表
        500:
          description: 服务器内部错误
    """
    try:
        # 获取查询参数
        head_mapping_id = request.args.get('head_mapping_id', type=int)
        tail_mapping_id = request.args.get('tail_mapping_id', type=int)
        relationtype_id = request.args.get('relationtype_id', type=int)

        # 调用Service层获取查询结果
        query = ConceptRelationsMappingService.search_relation_mappings(
            head_mapping_id=head_mapping_id,
            tail_mapping_id=tail_mapping_id,
            relationtype_id=relationtype_id
        )

        # 获取所有数据（不使用分页）
        relation_mappings = query.all()

        # 构建响应数据
        items = []
        for mapping in relation_mappings:
            # 根据映射ID查找对应的概念属性映射信息
            head_mapping = ConceptEntityMapping.query.get(mapping.head_concept_attribute_mapping_id)

            tail_mapping = ConceptEntityMapping.query.get(mapping.tail_concept_attribute_mapping_id)

            # 获取关系类型名称
            relation_type = Relation_Type.query.get(mapping.relationtype_id)

            item_dict = {
                'id': mapping.id,
                'head_concept_attribute_mapping_id': head_mapping.id if head_mapping else None,
                'head_concept_name': head_mapping.concept.name if head_mapping and head_mapping.concept else None,
                'head_attribute_name': head_mapping.attribute.name if head_mapping and head_mapping.attribute else None,
                'head_column_name': head_mapping.column_name if head_mapping else None,
                'tail_concept_attribute_mapping_id': tail_mapping.id if tail_mapping else None,
                'tail_concept_name': tail_mapping.concept.name if tail_mapping and tail_mapping.concept else None,
                'tail_attribute_name': tail_mapping.attribute.name if tail_mapping and tail_mapping.attribute else None,
                'tail_column_name': tail_mapping.column_name if tail_mapping else None,
                'relationtype_id': mapping.relationtype_id,
                'relationtype_name': relation_type.name if relation_type else None,
                'create_time': mapping.created_at.strftime('%Y-%m-%d %H:%M:%S') if mapping.created_at else None,
                'update_time': mapping.updated_at.strftime('%Y-%m-%d %H:%M:%S') if mapping.updated_at else None
            }
            items.append(item_dict)

        result = {
            'items': items
        }

        return ApiResponse.success(data=result, message="ok")

    except Exception as e:
        current_app.logger.error(f"查询概念关系映射失败: {str(e)}")
        return ApiResponse.error(message=f"查询概念关系映射失败: {str(e)}", code=500)


@kg_bp.route('/relation-mappings', methods=['POST'])
@handle_service_errors
def create_relation_mapping():
    """
    创建新的概念关系映射
    ---
    post:
      summary: 创建概念关系映射
      description: 创建新的概念-属性映射关系
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ConceptRelationsMappingCreate'
      responses:
        200:
          description: 关系映射创建成功
        400:
          description: 请求数据无效
        500:
          description: 服务器内部错误
    """
    json_data = request.get_json()
    if not json_data:
        return ApiResponse.error(message="未提供数据", code=400)

    try:
        # 验证数据
        data = relation_mapping_create_schema.load(json_data)

        # 调用Service层创建映射
        mapping = ConceptRelationsMappingService.create_relation_mapping(data)

        # 构建响应数据 - 需要通过查询获取映射ID
        # 注意：数据库存储的是概念ID，需要找到对应的概念属性映射ID返回给接口
        head_mapping = ConceptEntityMapping.query.filter_by(
            concept_id=mapping.head_concept_attribute_mapping_id
        ).first()

        tail_mapping = ConceptEntityMapping.query.filter_by(
            concept_id=mapping.tail_concept_attribute_mapping_id
        ).first()

        result = {
            'id': mapping.id,
            'head_concept_attribute_mapping_id': head_mapping.id if head_mapping else None,
            'tail_concept_attribute_mapping_id': tail_mapping.id if tail_mapping else None,
            'relationtype_id': mapping.relationtype_id,
            'create_time': mapping.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'update_time': mapping.updated_at.strftime('%Y-%m-%d %H:%M:%S')
        }

        return ApiResponse.success(data=result, message="关系映射创建成功", code=200)

    except ValueError as ve:
        return ApiResponse.error(message=str(ve), code=400)
    except Exception as e:
        current_app.logger.error(f"创建关系映射失败: {str(e)}")
        return ApiResponse.error(message=f"创建关系映射失败: {str(e)}", code=500)


@kg_bp.route('/relation-mappings/<int:mapping_id>', methods=['DELETE'])
@handle_service_errors
def delete_relation_mapping(mapping_id):
    """
    删除概念关系映射
    ---
    delete:
      summary: 删除概念关系映射
      description: 删除指定的概念-属性映射关系
      parameters:
        - name: mapping_id
          in: path
          required: true
          schema:
            type: integer
      responses:
        200:
          description: 关系映射删除成功
        404:
          description: 关系映射不存在
        500:
          description: 服务器内部错误
    """
    try:
        # 调用Service层删除映射
        result = ConceptRelationsMappingService.delete_relation_mapping(mapping_id)

        return ApiResponse.success(data=None, message=result["message"])

    except ValueError as ve:
        return ApiResponse.error(message=str(ve), code=404)
    except Exception as e:
        current_app.logger.error(f"删除关系映射失败: {str(e)}")
        return ApiResponse.error(message=f"删除关系映射失败: {str(e)}", code=500)


@kg_bp.route('/relation-mappings/batch-delete', methods=['POST'])
@handle_service_errors
def batch_delete_relation_mappings():
    """
    批量删除概念关系映射
    ---
    post:
      summary: 批量删除关系映射
      description: 批量删除概念-属性映射关系，支持部分成功删除
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              properties:
                ids:
                  type: array
                  items:
                    type: integer
                  description: 要删除的关系映射ID列表，必填
              required:
                - ids
      responses:
        200:
          description: 批量删除成功
        400:
          description: 请求数据无效
        500:
          description: 服务器内部错误
    """
    json_data = request.get_json()
    if not json_data:
        return ApiResponse.error(message="未提供数据", code=400)

    try:
        # 验证必要参数
        mapping_ids = json_data.get('ids')

        if not mapping_ids:
            return ApiResponse.error(message="ids 是必填参数", code=400)

        if not isinstance(mapping_ids, list):
            return ApiResponse.error(message="ids 必须是数组格式", code=400)

        if len(mapping_ids) == 0:
            return ApiResponse.error(message="ids 数组不能为空", code=400)

        # 验证所有ID都是整数
        for mapping_id in mapping_ids:
            if not isinstance(mapping_id, int) or mapping_id <= 0:
                return ApiResponse.error(message=f"关系映射ID '{mapping_id}' 必须是正整数", code=400)

        # 调用Service层进行批量删除
        result = ConceptRelationsMappingService.batch_delete_relation_mappings(mapping_ids)

        # 构建响应消息
        if result['failed_count'] == 0:
            message = f"批量删除成功，成功删除{result['success_count']}个关系映射"
        else:
            message = f"批量删除完成，成功删除{result['success_count']}个关系映射，失败{result['failed_count']}个"

        return ApiResponse.success(
            data=result,
            message=message,
            code=200
        )

    except ValueError as ve:
        return ApiResponse.error(message=str(ve), code=400)
    except Exception as e:
        current_app.logger.error(f"批量删除关系映射失败: {str(e)}")
        return ApiResponse.error(message=f"批量删除关系映射失败: {str(e)}", code=500)