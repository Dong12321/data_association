from typing import Callable
from functools import wraps
from . import kg_bp
from flask import request, current_app
from app.utils.response import ApiResponse
from ..schemas.data_type_schemas import (
    ConceptEntityMappingSchema,
    ConceptEntityMappingCreateSchema,
    ConceptEntityMappingUpdateSchema,
    ConceptEntityMappingQuerySchema
)
from ..services.concept_entity_mapping_services import ConceptEntityMappingService
from ..models.data_type import ConceptEntityMapping
from app.utils.pagination import paginate_total

# 初始化Schema实例
mapping_schema = ConceptEntityMappingSchema()
mappings_schema = ConceptEntityMappingSchema(many=True)
mapping_create_schema = ConceptEntityMappingCreateSchema()
mapping_update_schema = ConceptEntityMappingUpdateSchema()
mapping_query_schema = ConceptEntityMappingQuerySchema()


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


@kg_bp.route('/concept-attribute-relations', methods=['GET'])
def get_concept_attribute_relations():
    """
    查询概念属性字段映射列表
    ---
    get:
      summary: 查询概念属性字段映射列表
      description: 获取所有概念属性字段映射数据，支持按概念ID、数据类型ID过滤
      parameters:
        - name: concept_id
          in: query
          description: 概念ID
          required: false
          schema:
            type: integer
        - name: datatype_id
          in: query
          description: 数据类型ID
          required: false
          schema:
            type: string
      responses:
        200:
          description: 成功返回映射列表
        500:
          description: 服务器内部错误
    """
    try:
        # 获取查询参数
        concept_id = request.args.get('concept_id', type=int)
        datatype_id = request.args.get('datatype_id')

        # 调用Service层获取查询结果
        query = ConceptEntityMappingService.search_mappings(
            concept_id=concept_id,
            datatype_id=datatype_id,
            keyword=None
        )

        # 获取所有数据（不使用分页）
        mappings = query.all()

        # 序列化结果
        items = []
        for mapping in mappings:
            item = mapping.to_dict()
            # 添加关联字段
            item['attribute_name'] = mapping.attribute.name if mapping.attribute else None
            item['concept_name'] = mapping.concept.name if mapping.concept else None

            # 手动获取数据类型名称（由于外键类型不匹配，无法使用传统关系）
            if mapping.datatype_id:
                from ..models.data_type import DataType
                data_type = DataType.query.get(int(mapping.datatype_id)) if mapping.datatype_id.isdigit() else None
                item['datatype_name'] = data_type.name if data_type else None
            else:
                item['datatype_name'] = None

            items.append(item)

        result = {
            'items': items,
        }

        return ApiResponse.success(data=result, message="ok")

    except Exception as e:
        current_app.logger.error(f"查询概念属性映射失败: {str(e)}")
        return ApiResponse.error(message=f"查询概念属性映射失败: {str(e)}", code=500)


@kg_bp.route('/concept-attribute-relations/<int:mapping_id>', methods=['GET'])
def get_concept_attribute_relation(mapping_id):
    """
    获取单个概念属性映射详情
    ---
    get:
      summary: 获取映射详情
      description: 根据ID获取概念属性映射详细信息
      parameters:
        - name: mapping_id
          in: path
          required: true
          schema:
            type: integer
      responses:
        200:
          description: 成功返回映射详情
        404:
          description: 映射不存在
        500:
          description: 服务器内部错误
    """
    try:
        # 调用Service层获取映射详情
        mapping = ConceptEntityMappingService.get_mapping_by_id(mapping_id)

        if not mapping:
            return ApiResponse.error(message=f"映射ID '{mapping_id}' 不存在", code=404)

        # 构建响应数据
        result = mapping.to_dict()
        result['attribute_name'] = mapping.attribute.name if mapping.attribute else None
        result['concept_name'] = mapping.concept.name if mapping.concept else None

        # 手动获取数据类型名称（由于外键类型不匹配，无法使用传统关系）
        if mapping.datatype_id:
            from ..models.data_type import DataType
            data_type = DataType.query.get(int(mapping.datatype_id)) if mapping.datatype_id.isdigit() else None
            result['datatype_name'] = data_type.name if data_type else None
        else:
            result['datatype_name'] = None

        return ApiResponse.success(data=result, message="ok")

    except Exception as e:
        current_app.logger.error(f"获取映射详情失败: {str(e)}")
        return ApiResponse.error(message=f"获取映射详情失败: {str(e)}", code=500)


@kg_bp.route('/concept-attribute-relations', methods=['POST'])
def create_concept_attribute_relation():
    """
    创建概念属性映射
    ---
    post:
      summary: 创建映射
      description: 创建新的概念属性字段映射
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ConceptEntityMappingCreate'
      responses:
        200:
          description: 映射创建成功
        400:
          description: 请求数据无效
        500:
          description: 服务器内部错误
    """
    json_data = request.get_json()
    if not json_data:
        return ApiResponse.error(message="No data provided", code=400)

    try:
        # 验证数据
        data = mapping_create_schema.load(json_data)

        # 调用Service层创建映射
        mapping = ConceptEntityMappingService.create_mapping(data)

        # 构建响应数据，与接口文档保持一致
        result = {
            'id': mapping.id,
            'concept_id': mapping.concept_id,
            'attribute_id': mapping.attribute_id,
            'datatype_id': mapping.datatype_id,  # 保持为字符串，与数据库存储一致
            'column_name': mapping.column_name,
            'defaultvalue': mapping.defaultvalue,
            'create_time': mapping.create_time.strftime('%Y-%m-%d %H:%M:%S'),
            'update_time': mapping.update_time.strftime('%Y-%m-%d %H:%M:%S')
        }

        return ApiResponse.success(data=result, message="ok", code=200)

    except ValueError as ve:
        return ApiResponse.error(message=str(ve), code=400)
    except Exception as e:
        current_app.logger.error(f"创建映射失败: {str(e)}")
        return ApiResponse.error(message=f"创建映射失败: {str(e)}", code=500)


@kg_bp.route('/concept-attribute-relations/<int:mapping_id>', methods=['PUT'])
def update_concept_attribute_relation(mapping_id):
    """
    更新概念属性映射
    ---
    put:
      summary: 更新映射
      description: 更新概念属性字段映射信息
      parameters:
        - name: mapping_id
          in: path
          required: true
          schema:
            type: integer
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ConceptEntityMappingUpdate'
      responses:
        200:
          description: 映射更新成功
        400:
          description: 请求数据无效
        404:
          description: 映射不存在
        500:
          description: 服务器内部错误
    """
    json_data = request.get_json()
    if not json_data:
        return ApiResponse.error(message="No data provided", code=400)

    try:
        # 验证数据
        data = mapping_update_schema.load(json_data)

        # 调用Service层更新映射
        mapping = ConceptEntityMappingService.update_mapping(mapping_id, data)

        # 构建响应数据
        result = mapping.to_dict()
        result['attribute_name'] = mapping.attribute.name if mapping.attribute else None
        result['concept_name'] = mapping.concept.name if mapping.concept else None

        # 手动获取数据类型名称（由于外键类型不匹配，无法使用传统关系）
        if mapping.datatype_id:
            from ..models.data_type import DataType
            data_type = DataType.query.get(int(mapping.datatype_id)) if mapping.datatype_id.isdigit() else None
            result['datatype_name'] = data_type.name if data_type else None
        else:
            result['datatype_name'] = None

        return ApiResponse.success(data=result, message="映射更新成功")

    except ValueError as ve:
        return ApiResponse.error(message=str(ve), code=400)
    except Exception as e:
        current_app.logger.error(f"更新映射失败: {str(e)}")
        return ApiResponse.error(message=f"更新映射失败: {str(e)}", code=500)


@kg_bp.route('/concept-attribute-relations/<int:mapping_id>', methods=['DELETE'])
def delete_concept_attribute_relation(mapping_id):
    """
    删除概念属性映射
    ---
    delete:
      summary: 删除映射
      description: 删除概念属性字段映射
      parameters:
        - name: mapping_id
          in: path
          required: true
          schema:
            type: integer
      responses:
        200:
          description: 映射删除成功
        404:
          description: 映射不存在
        500:
          description: 服务器内部错误
    """
    try:
        # 调用Service层删除映射
        result = ConceptEntityMappingService.delete_mapping(mapping_id)

        return ApiResponse.success(data=None, message=result["message"])

    except ValueError as ve:
        return ApiResponse.error(message=str(ve), code=404)
    except Exception as e:
        current_app.logger.error(f"删除映射失败: {str(e)}")
        return ApiResponse.error(message=f"删除映射失败: {str(e)}", code=500)


@kg_bp.route('/concept-attribute-relations/auto-match', methods=['POST'])
@handle_service_errors
def auto_match_concept_attribute_relations():
    """
    自动关联同名字段和属性，根据字段名和属性名进行智能匹配并创建映射
    ---
    post:
      summary: 自动匹配概念属性映射
      description: 系统会自动查找概念、属性和数据类型中同名的字段，排除已绑定的属性和字段，批量创建映射关系
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              properties:
                concept_id:
                  type: integer
                  description: 概念ID，必填
                datatype_id:
                  type: integer
                  description: 数据类型ID，必填
              required:
                - concept_id
                - datatype_id
      responses:
        200:
          description: 自动匹配完成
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
        concept_id = json_data.get('concept_id')
        datatype_id = json_data.get('datatype_id')

        if not concept_id or not datatype_id:
            return ApiResponse.error(message="concept_id 和 datatype_id 都是必填参数", code=400)

        # 调用Service层进行自动匹配
        result = ConceptEntityMappingService.auto_match_fields(concept_id, datatype_id)

        return ApiResponse.success(
            data=result,
            message=f"自动匹配完成，成功创建{result['successful_matches']}个映射关系",
            code=200
        )

    except ValueError as ve:
        return ApiResponse.error(message=str(ve), code=400)
    except Exception as e:
        current_app.logger.error(f"自动匹配失败: {str(e)}")
        return ApiResponse.error(message=f"自动匹配失败: {str(e)}", code=500)


@kg_bp.route('/concept-attribute-relations/batch-delete', methods=['POST'])
@handle_service_errors
def batch_delete_concept_attribute_relations():
    """
    批量删除概念属性字段映射
    ---
    post:
      summary: 批量删除映射
      description: 批量删除概念属性字段映射，支持部分成功删除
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
                  description: 要删除的映射ID列表，必填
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
                return ApiResponse.error(message=f"映射ID '{mapping_id}' 必须是正整数", code=400)

        # 调用Service层进行批量删除
        result = ConceptEntityMappingService.batch_delete_mappings(mapping_ids)

        # 构建响应消息
        if result['failed_count'] == 0:
            message = f"批量删除成功，成功删除{result['success_count']}个映射"
        else:
            message = f"批量删除完成，成功删除{result['success_count']}个映射，失败{result['failed_count']}个"

        return ApiResponse.success(
            data=result,
            message=message,
            code=200
        )

    except ValueError as ve:
        return ApiResponse.error(message=str(ve), code=400)
    except Exception as e:
        current_app.logger.error(f"批量删除映射失败: {str(e)}")
        return ApiResponse.error(message=f"批量删除映射失败: {str(e)}", code=500)


@kg_bp.route('/concept-attribute-relations/defaultvalue-options', methods=['GET'])
def get_defaultvalue_options():
    """
    获取特定条目defaultvalue的下拉可选值，根据数据类型ID和列名查询数据库中的实际值
    ---
    get:
      summary: 获取默认值选项
      description: 用于为映射关系提供defaultvalue的可选值，支持空值选择
      parameters:
        - name: datatype_id
          in: query
          description: 数据类型ID，必填
          required: true
          schema:
            type: integer
        - name: column_name
          in: query
          description: 列名，必填
          required: true
          schema:
            type: string
        - name: limit
          in: query
          description: 返回结果数量限制，默认50
          required: false
          schema:
            type: integer
            default: 50
      responses:
        200:
          description: 成功返回选项列表
        400:
          description: 请求参数无效
        500:
          description: 服务器内部错误
    """
    try:
        # 获取查询参数
        datatype_id = request.args.get('datatype_id', type=int)
        column_name = request.args.get('column_name', '').strip()
        limit = request.args.get('limit', 50, type=int)

        # 参数验证
        if not datatype_id:
            return ApiResponse.error(message="datatype_id 是必填参数", code=400)

        if not column_name:
            return ApiResponse.error(message="column_name 是必填参数", code=400)

        if limit < 1 or limit > 200:
            limit = 50  # 限制在合理范围内

        # 调用Service层获取默认值选项
        result = ConceptEntityMappingService.get_defaultvalue_options(datatype_id, column_name, limit)

        return ApiResponse.success(data=result, message="ok")

    except ValueError as ve:
        return ApiResponse.error(message=str(ve), code=400)
    except Exception as e:
        current_app.logger.error(f"获取默认值选项失败: {str(e)}")
        return ApiResponse.error(message=f"获取默认值选项失败: {str(e)}", code=500)