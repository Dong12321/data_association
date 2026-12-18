from typing import Callable
from functools import wraps
from . import kg_bp
from flask import request, current_app, render_template
from app.utils.response import ApiResponse
from app.extensions import db
from sqlalchemy import text
from ..schemas import Relation_TypeSchema, Relation_TypeCreateSchema, Relation_TypeUpdateSchema
from ..services.relation_services import RelationService
from app.knowledge_graph.models import (
    Ontology, Attribute, Concept, Relation_Type,
    ConceptAttribute
)
from flask_jwt_extended import jwt_required
from app.utils.pagination import paginate_total

relation_type_schema = Relation_TypeSchema()
relation_types_schema = Relation_TypeSchema(many=True)
relation_type_create_schema = Relation_TypeCreateSchema()
relation_type_update_schema = Relation_TypeUpdateSchema()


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


@kg_bp.route('/relations', methods=['GET'])
def get_relations():
    """
    获取关系列表，支持按关键字搜索
    接口名称：GET:/kg/relations
    接口说明：获取关系列表，支持按本体ID和关键字搜索
    开发人员：胡磊
    ---
    get:
      summary: 获取关系列表
      description: 获取关系列表，支持按关键字搜索和分页
      parameters:
        - name: keyword
          in: query
          description: 搜索关键词
          required: false
          schema:
            type: string
            example: "包含"
        - name: page
          in: query
          description: 页码，从1开始
          required: false
          schema:
            type: integer
            default: 1
            example: 1
        - name: pageSize
          in: query
          description: 每页数量
          required: false
          schema:
            type: integer
            default: 10
            example: 10
      responses:
        200:
          description: 成功返回关系列表
          content:
            application/json:
              schema:
                type: object
                properties:
                  code:
                    type: integer
                    example: 200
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
                              example: "rel_xxxx"
                              description: 关系ID
                            name:
                              type: string
                              example: "contains"
                              description: 名称
                            description:
                              type: string
                              example: "整体与部分的关系"
                              description: 描述信息
                            create_time:
                              type: string
                              example: "2023-05-10 083045"
                              description: 创建时间
                            update_time:
                              type: string
                              example: "2023-05-15 142218"
                              description: 更新时间
                      total:
                        type: integer
                        example: 25
                        description: 总记录数
                  message:
                    type: string
                    example: "ok"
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

        # 获取搜索关键词
        keyword = request.args.get('keyword', None)

        # 调用服务层搜索关系类型
        query = RelationService.search_relations(keyword=keyword)

        # 执行分页查询
        pagination_object = query.paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )

        # 构建返回数据，确保 ID 格式为不带前缀的整型（从 rel_xx 提取纯数字）
        items = []
        for relation in pagination_object.items:
            relation_dict = relation.to_dict()
            # 保持ID为整型，不要使用 rel_ 前缀
            # 如果模型返回的id已经是整型，直接使用
            # 如果时间已经是目标格式，直接使用

            # 确保时间格式为指定的格式（YYYYMMDD HH:MM:SS）
            if relation_dict['create_time']:
                # 处理时间字符串格式：YYYYMMDD HH:MM:SS
                create_time = relation_dict['create_time']
                if 'T' in create_time or '-' in create_time:
                    # 处理 ISO 格式的时间，先标准化为 datetime 对象
                    try:
                        from datetime import datetime
                        # 处理 ISO 格式时间字符串
                        if 'T' in create_time:
                            dt_obj = datetime.fromisoformat(create_time.replace('+00:00', ''))
                        else:
                            dt_obj = datetime.strptime(create_time, '%Y-%m-%d %H:%M:%S')
                        # 格式化为 YYYYMMDD HH:MM:SS
                        relation_dict['create_time'] = dt_obj.strftime('%Y%m%d %H:%M:%S')
                    except:
                        # 如果解析失败，使用简单的字符串处理
                        create_time = create_time.replace('-', '').replace('T', ' ').replace('+00:00', '')
                        if len(create_time) >= 19:  # YYYY-MM-DD HH:MM:SS 格式
                            date_part = create_time[:8]  # YYYYMMDD
                            time_part = create_time[9:17]  # HH:MM:SS
                            relation_dict['create_time'] = f"{date_part} {time_part}"
                        else:
                            relation_dict['create_time'] = create_time

            if relation_dict['update_time']:
                # 处理更新时间格式：YYYYMMDD HH:MM:SS
                update_time = relation_dict['update_time']
                if 'T' in update_time or '-' in update_time:
                    # 处理 ISO 格式的时间，先标准化为 datetime 对象
                    try:
                        from datetime import datetime
                        # 处理 ISO 格式时间字符串
                        if 'T' in update_time:
                            dt_obj = datetime.fromisoformat(update_time.replace('+00:00', ''))
                        else:
                            dt_obj = datetime.strptime(update_time, '%Y-%m-%d %H:%M:%S')
                        # 格式化为 YYYYMMDD HH:MM:SS
                        relation_dict['update_time'] = dt_obj.strftime('%Y%m%d %H:%M:%S')
                    except:
                        # 如果解析失败，使用简单的字符串处理
                        update_time = update_time.replace('-', '').replace('T', ' ').replace('+00:00', '')
                        if len(update_time) >= 19:  # YYYY-MM-DD HH:MM:SS 格式
                            date_part = update_time[:8]  # YYYYMMDD
                            time_part = update_time[9:17]  # HH:MM:SS
                            relation_dict['update_time'] = f"{date_part} {time_part}"
                        else:
                            relation_dict['update_time'] = update_time
            items.append(relation_dict)

        # 构建符合规格的返回数据
        return_data = {
            "items": items,
            "total": pagination_object.total
        }

        return ApiResponse.success(
            data=return_data,
            message="ok"
        )
    except ValueError as ve:
        # 业务验证错误
        current_app.logger.warning(f"参数验证错误: {str(ve)}")
        return ApiResponse.error(message=str(ve), code=400)
    except Exception as e:
        current_app.logger.error(f"获取关系列表失败: {str(e)}")
        return ApiResponse.error(message="获取关系列表失败", code=500)


@kg_bp.route('/relations/<string:relation_id>', methods=['GET'])
def get_relation(relation_id):
    """
    获取关系详情（包含关联概念详情）
    接口名称：GET:/kg/relations/<string:relation_id>
    接口说明：获取关系详情（包含关联概念详情）
    开发人员：胡磊
    ---
    get:
      summary: 获取关系详情
      description: 获取关系详情（包含关联概念详情）
      parameters:
        - name: relation_id
          in: path
          required: true
          schema:
            type: string
            example: "rel_1"
          description: 关系ID，必填
      responses:
        200:
          description: 成功返回关系详情
          content:
            application/json:
              schema:
                type: object
                properties:
                  code:
                    type: integer
                    example: 200
                  data:
                    type: object
                    properties:
                      id:
                        type: string
                        example: "rel_xxxx"
                        description: 关系ID
                      name:
                        type: string
                        example: "contains"
                        description: 名称
                      description:
                        type: string
                        example: "整体与部分的关系"
                        description: 描述信息
                      create_time:
                        type: string
                        example: "2023-05-10 083045"
                        description: 创建时间
                      update_time:
                        type: string
                        example: "2023-05-15 142218"
                        description: 更新时间
                  message:
                    type: string
                    example: "ok"
        400:
          description: 参数错误
        404:
          description: 关系不存在
        500:
          description: 服务器内部错误
    """
    try:
        # 参数验证
        if not str(relation_id).strip():
            return ApiResponse.error(message="关系ID不能为空", code=400)

        # 调用服务层获取关系详情
        relation_dict = RelationService.get_relation_by_id(relation_id)
        if not relation_dict:
            return ApiResponse.error(message=f"关系ID {relation_id} 不存在", code=404)

        # 处理返回数据格式，保持ID为整型，仅处理时间格式
        # ID 保持为整型，不需要转换为 rel_ 前缀格式

        # 确保时间格式为指定的格式（YYYYMMDD HH:MM:SS）
        if relation_dict['create_time']:
            # 处理时间字符串格式：YYYYMMDD HH:MM:SS
            create_time = relation_dict['create_time']
            if 'T' in create_time or '-' in create_time:
                # 处理 ISO 格式的时间，先标准化为 datetime 对象
                try:
                    from datetime import datetime
                    # 处理 ISO 格式时间字符串
                    if 'T' in create_time:
                        dt_obj = datetime.fromisoformat(create_time.replace('+00:00', ''))
                    else:
                        dt_obj = datetime.strptime(create_time, '%Y-%m-%d %H:%M:%S')
                    # 格式化为 YYYYMMDD HH:MM:SS
                    relation_dict['create_time'] = dt_obj.strftime('%Y%m%d %H:%M:%S')
                except:
                    # 如果解析失败，使用简单的字符串处理
                    create_time = create_time.replace('-', '').replace('T', ' ').replace('+00:00', '')
                    if len(create_time) >= 19:  # YYYY-MM-DD HH:MM:SS 格式
                        date_part = create_time[:8]  # YYYYMMDD
                        time_part = create_time[9:17]  # HH:MM:SS
                        relation_dict['create_time'] = f"{date_part} {time_part}"
                    else:
                        relation_dict['create_time'] = create_time

        if relation_dict['update_time']:
            # 处理更新时间格式：YYYYMMDD HH:MM:SS
            update_time = relation_dict['update_time']
            if 'T' in update_time or '-' in update_time:
                # 处理 ISO 格式的时间，先标准化为 datetime 对象
                try:
                    from datetime import datetime
                    # 处理 ISO 格式时间字符串
                    if 'T' in update_time:
                        dt_obj = datetime.fromisoformat(update_time.replace('+00:00', ''))
                    else:
                        dt_obj = datetime.strptime(update_time, '%Y-%m-%d %H:%M:%S')
                    # 格式化为 YYYYMMDD HH:MM:SS
                    relation_dict['update_time'] = dt_obj.strftime('%Y%m%d %H:%M:%S')
                except:
                    # 如果解析失败，使用简单的字符串处理
                    update_time = update_time.replace('-', '').replace('T', ' ').replace('+00:00', '')
                    if len(update_time) >= 19:  # YYYY-MM-DD HH:MM:SS 格式
                        date_part = update_time[:8]  # YYYYMMDD
                        time_part = update_time[9:17]  # HH:MM:SS
                        relation_dict['update_time'] = f"{date_part} {time_part}"
                    else:
                        relation_dict['update_time'] = update_time

        # 返回符合规格的数据格式
        return ApiResponse.success(
            data=relation_dict,
            message="ok"
        )

    except ValueError as ve:
        # 业务验证错误
        current_app.logger.warning(f"参数验证错误: {str(ve)}")
        return ApiResponse.error(message=str(ve), code=400)
    except Exception as e:
        current_app.logger.error(f"获取关系详情失败: {str(e)}")
        return ApiResponse.error(message="获取关系详情失败", code=500)


@kg_bp.route('/relations/options', methods=['GET'])
def get_relation_options():
    """获取本体下拉框选项"""
    try:

        # 只查询必要的字段
        relations = db.session.query(
            Relation_Type.id,
            Relation_Type.name
        ).all()

        # 转换为前端需要的格式
        options = [{
            "id": str(o.id),
            "name": o.name
        } for o in relations]

        return ApiResponse.success(data={"options": options})

    except Exception as e:
        current_app.logger.error(f"获取本体选项失败: {str(e)}")
        return ApiResponse.error(message="Failed to load options", code=500)


@kg_bp.route('/relations', methods=['POST'])
def create_relation():
    """
    创建新关系（包括关联概念）
    接口名称：POST:/kg/relations
    接口说明：创建新关系（包括关联概念）
    开发人员：胡磊
    ---
    post:
      summary: 创建关系
      description: 创建新关系（包括关联概念）
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              properties:
                name:
                  type: string
                  description: 字符串，名称，必填
                  example: "produce"
                description:
                  type: string
                  description: 字符串，描述信息，非必填
                  example: "生产者与产品的关系"
              required:
                - name
      responses:
        201:
          description: 关系创建成功
          content:
            application/json:
              schema:
                type: object
                properties:
                  code:
                    type: integer
                    example: 201
                  data:
                    type: object
                    properties:
                      id:
                        type: integer
                        example: 4
                        description: 关系ID（整型）
                      name:
                        type: string
                        example: "produce"
                        description: 名称
                      description:
                        type: string
                        example: "生产者与产品的关系"
                        description: 描述信息
                      create_time:
                        type: string
                        example: "2025-06-12 133333"
                        description: 创建时间
                      update_time:
                        type: string
                        example: "2025-06-12 133333"
                        description: 更新时间
                      attributes:
                        type: array
                        items:
                          type: integer
                        example: [4, 5]
                        description: 关联的属性ID列表
                  message:
                    type: string
                    example: "关系创建成功"
        400:
          description: 请求数据无效
        500:
          description: 服务器内部错误
    """
    json_data = request.get_json()
    if not json_data:
        return ApiResponse.error(message="请求数据不能为空", code=400)

    try:
        # 校验必要字段
        name = json_data.get('name', '').strip()
        description = json_data.get('description', '').strip()

        # 基本验证
        if not name:
            return ApiResponse.error(message="关系名称不能为空", code=400)

        # 调用服务层创建关系
        new_relation = RelationService.create_relation({
            'name': name,
            'description': description
        })

        # 格式化返回数据，确保时间格式正确
        result_data = new_relation.copy()

        # 处理时间格式（YYYYMMDD HH:MM:SS）
        if result_data.get('create_time'):
            create_time = result_data['create_time']
            if 'T' in create_time or '-' in create_time:
                try:
                    from datetime import datetime
                    if 'T' in create_time:
                        dt_obj = datetime.fromisoformat(create_time.replace('+00:00', ''))
                    else:
                        dt_obj = datetime.strptime(create_time, '%Y-%m-%d %H:%M:%S')
                    result_data['create_time'] = dt_obj.strftime('%Y%m%d %H:%M:%S')
                except:
                    create_time = create_time.replace('-', '').replace('T', ' ').replace('+00:00', '')
                    if len(create_time) >= 19:
                        date_part = create_time[:8]
                        time_part = create_time[9:17]
                        result_data['create_time'] = f"{date_part} {time_part}"

        if result_data.get('update_time'):
            update_time = result_data['update_time']
            if 'T' in update_time or '-' in update_time:
                try:
                    from datetime import datetime
                    if 'T' in update_time:
                        dt_obj = datetime.fromisoformat(update_time.replace('+00:00', ''))
                    else:
                        dt_obj = datetime.strptime(update_time, '%Y-%m-%d %H:%M:%S')
                    result_data['update_time'] = dt_obj.strftime('%Y%m%d %H:%M:%S')
                except:
                    update_time = update_time.replace('-', '').replace('T', ' ').replace('+00:00', '')
                    if len(update_time) >= 19:
                        date_part = update_time[:8]
                        time_part = update_time[9:17]
                        result_data['update_time'] = f"{date_part} {time_part}"

        # 添加空的 attributes 数组（根据回参格式要求）
        result_data['attributes'] = []

        # 返回创建成功结果
        return ApiResponse.success(
            data=result_data,
            message="关系创建成功",
            code=200
        )

    except ValueError as ve:
        # 业务验证错误
        current_app.logger.warning(f"业务验证错误: {str(ve)}")
        return ApiResponse.error(message=str(ve), code=400)
    except Exception as e:
        current_app.logger.error(f"创建关系失败: {str(e)}")
        return ApiResponse.error(message="创建关系失败", code=500)


@kg_bp.route('/relations/<string:relation_id>', methods=['PUT'])
def update_relation(relation_id):
    """
    更新关系信息（主要更新描述）
    接口名称：PUT:/kg/relations/<string:relation_id>
    接口说明：更新关系信息（主要更新描述）
    开发人员：胡磊
    ---
    put:
      summary: 更新关系信息
      description: 更新关系信息（主要更新描述）
      parameters:
        - name: relation_id
          in: path
          required: true
          schema:
            type: string
            example: "rel_1"
          description: 关系ID，必填
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              properties:
                description:
                  type: string
                  description: 字符串，描述信息，非必填
                  example: "更新后的描述"
      responses:
        200:
          description: 关系更新成功
          content:
            application/json:
              schema:
                type: object
                properties:
                  code:
                    type: integer
                    example: 200
                  data:
                    type: object
                    properties:
                      id:
                        type: string
                        example: "rel_yyyy"
                        description: 关系ID（字符串格式，带rel_前缀）
                      update_time:
                        type: string
                        example: "2023-06-05 113022"
                        description: 更新时间
                  message:
                    type: string
                    example: "关系更新成功"
        400:
          description: 请求数据无效
        404:
          description: 关系不存在
        500:
          description: 服务器内部错误
    """
    json_data = request.get_json()
    if not json_data:
        return ApiResponse.error(message="请求数据不能为空", code=400)

    try:
        # 参数验证
        if not str(relation_id).strip():
            return ApiResponse.error(message="关系ID不能为空", code=400)

        # 提取描述信息
        description = json_data.get('description', '').strip()

        # 调用服务层更新关系
        updated_relation = RelationService.update_relation(relation_id, {
            'description': description
        })

        # 格式化返回数据，根据要求只返回 id 和 update_time
        result_data = {
            'id': f"rel_{updated_relation['id']}",  # 返回数据格式要求的是字符串格式
            'update_time': updated_relation['update_time']
        }

        # 处理更新时间格式（YYYYMMDD HH:MM:SS）
        if result_data['update_time']:
            update_time = result_data['update_time']
            if 'T' in update_time or '-' in update_time:
                try:
                    from datetime import datetime
                    if 'T' in update_time:
                        dt_obj = datetime.fromisoformat(update_time.replace('+00:00', ''))
                    else:
                        dt_obj = datetime.strptime(update_time, '%Y-%m-%d %H:%M:%S')
                    result_data['update_time'] = dt_obj.strftime('%Y%m%d %H:%M:%S')
                except:
                    update_time = update_time.replace('-', '').replace('T', ' ').replace('+00:00', '')
                    if len(update_time) >= 19:
                        date_part = update_time[:8]
                        time_part = update_time[9:17]
                        result_data['update_time'] = f"{date_part} {time_part}"

        # 返回更新成功结果
        return ApiResponse.success(
            data=result_data,
            message="关系更新成功"
        )

    except ValueError as ve:
        # 业务验证错误
        current_app.logger.warning(f"业务验证错误: {str(ve)}")
        return ApiResponse.error(message=str(ve), code=400)
    except Exception as e:
        current_app.logger.error(f"更新关系失败: {str(e)}")
        return ApiResponse.error(message="更新关系失败", code=500)


@kg_bp.route('/relations/<string:relation_id>', methods=['DELETE'])
def delete_relation(relation_id):
    """
    删除关系及其关联数据
    接口名称：DELETE:/kg/relations/<string:relation_id>
    接口说明：删除关系及其关联数据
    开发人员：胡磊
    ---
    delete:
      summary: 删除关系及其关联数据
      description: 删除关系及其关联数据
      parameters:
        - name: relation_id
          in: path
          required: true
          schema:
            type: string
            example: "rel_yyyy"
          description: 关系ID，必填
      responses:
        200:
          description: 关系删除成功
          content:
            application/json:
              schema:
                type: object
                properties:
                  code:
                    type: integer
                    example: 200
                  data:
                    type: null
                    example: null
                    description: 删除结果为空
                  message:
                    type: string
                    example: "关系删除成功"
        400:
          description: 参数错误
        404:
          description: 关系不存在
        500:
          description: 服务器内部错误
    """
    try:
        # 参数验证
        if not str(relation_id).strip():
            return ApiResponse.error(message="关系ID不能为空", code=400)

        # 调用服务层删除关系
        RelationService.delete_relation(relation_id)

        # 返回删除成功结果，data为null
        return ApiResponse.success(
            data=None,
            message="关系删除成功"
        )

    except ValueError as ve:
        # 业务验证错误（如关系不存在等）
        current_app.logger.warning(f"业务验证错误: {str(ve)}")
        return ApiResponse.error(message=str(ve), code=400)
    except Exception as e:
        current_app.logger.error(f"删除关系失败: {str(e)}")
        return ApiResponse.error(message="删除关系失败", code=500)