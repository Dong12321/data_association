from typing import Callable
from functools import wraps
from . import kg_bp
from flask import request, current_app
from app.utils.response import ApiResponse
from app.extensions import db
from sqlalchemy import text
from ..schemas.data_type_schemas import (
    DataTypeSchema, DataTypeCreateSchema, DataTypeUpdateSchema,
    DataTypeSearchSchema, TableColumnSchema
)
from ..services.data_type_services import DataTypeService
from ..models.data_type import DataType
from ..models.ontology import Ontology
from app.utils.pagination import paginate_total
from flask_jwt_extended import jwt_required

# 创建 Schema 实例
data_type_schema = DataTypeSchema()
data_types_schema = DataTypeSchema(many=True)
data_type_create_schema = DataTypeCreateSchema()
data_type_update_schema = DataTypeUpdateSchema()
data_type_search_schema = DataTypeSearchSchema()
table_column_schema = TableColumnSchema()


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


@kg_bp.route('/data_types', methods=['GET'])
def get_data_types():
    """分页查询数据类型，支持关键字搜索"""
    try:
        # 获取查询参数
        keyword = request.args.get('keyword', None)
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('pageSize', 10, type=int)

        # 边界检查
        if page < 1:
            page = 1
        if per_page < 1:
            per_page = 10
        if per_page > 100:  # 最大限制
            per_page = 100

        # 调用服务层获取查询对象
        query = DataTypeService.search_data_types(
            keyword=keyword,
            page=page,
            per_page=per_page
        )

        # 执行分页查询
        pagination_object = query.paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )

        # 获取分页项和序列化数据
        items = pagination_object.items
        items_data = []

        for item in items:
            item_data = item.to_dict()
            items_data.append(item_data)

        # 构建完整响应数据
        response_data = {
            'items': items_data,
            'total': pagination_object.total
        }

        return ApiResponse.success(data=response_data)

    except Exception as e:
        current_app.logger.error(f"获取数据类型列表失败: {str(e)}")
        return ApiResponse.error(message="获取数据类型列表失败", code=500)


@kg_bp.route('/data_types/<string:datatype_id>', methods=['GET'])
def get_data_type(datatype_id):
    """根据ID获取数据类型详情"""
    try:
        result = DataTypeService.get_data_type_by_id(datatype_id)
        if not result:
            return ApiResponse.error(message=f"数据类型ID '{datatype_id}' 不存在", code=404)

        data = result.to_dict()
        return ApiResponse.success(data=data)
    except Exception as e:
        current_app.logger.error(f"获取数据类型详情失败: {str(e)}")
        return ApiResponse.error(message="获取数据类型详情失败", code=500)


@kg_bp.route('/data_types', methods=['POST'])
@handle_service_errors
def create_data_type():
    """
    创建新的数据类型记录
    """
    json_data = request.get_json()
    if not json_data:
        return ApiResponse.error(message="未提供数据", code=400)

    try:
        # 验证并加载数据
        data = data_type_create_schema.load(json_data)

        # 调用服务层创建数据类型
        data_type = DataTypeService.create_data_type(data)

        # 序列化返回结果
        serialized_data_type = data_type_schema.dump(data_type)

        # 创建响应数据，与接口文档保持一致 - 使用真实的整型ID
        response_data = {
            'id': data_type.id,  # 使用数据库中的真实整型ID
            'name': data_type.name,
            'create_time': data_type.create_time.strftime('%Y-%m-%d %H:%M:%S')
        }

        return ApiResponse.success(
            data=response_data,
            message="数据类型创建成功",
            code=200
        )
    except Exception as e:
        current_app.logger.error(f"创建数据类型失败: {str(e)}")
        return ApiResponse.error(message="创建数据类型失败", code=500)


@kg_bp.route('/data_types/<string:datatype_id>', methods=['PUT'])
@handle_service_errors
def update_data_type(datatype_id):
    """
    更新数据类型的指定字段
    """
    json_data = request.get_json()
    if not json_data:
        return ApiResponse.error(message="未提供数据", code=400)

    try:
        # 验证并加载数据
        data = data_type_update_schema.load(json_data)

        # 调用服务层更新数据类型
        updated_data_type = DataTypeService.update_data_type(datatype_id, data)

        # 序列化返回结果
        response_data = updated_data_type.to_dict()

        return ApiResponse.success(
            data=response_data,
            message="数据类型更新成功"
        )
    except Exception as e:
        current_app.logger.error(f"更新数据类型失败: {str(e)}")
        return ApiResponse.error(message="更新数据类型失败", code=500)


@kg_bp.route('/data_types/table_columns', methods=['GET'])
def get_table_columns():
    """根据表名查询数据表的列名信息"""
    try:
        # 获取查询参数
        table_name = request.args.get('table_name', '').strip()

        if not table_name:
            return ApiResponse.error(message="表名是必填参数", code=400)

        # 调用服务层获取列信息
        columns = DataTypeService.get_table_columns(table_name)

        # 构建响应数据
        response_data = {
            'options': columns
        }

        return ApiResponse.success(data=response_data)

    except ValueError as ve:
        # 业务验证错误
        return ApiResponse.error(message=str(ve), code=400)
    except Exception as e:
        current_app.logger.error(f"获取表列信息失败: {str(e)}")
        return ApiResponse.error(message="获取表列信息失败", code=500)


@kg_bp.route('/data_types/options', methods=['GET'])
def get_data_type_options():
    """获取数据类型下拉框选项（无分页，包含ontology名称）"""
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

        # 构建查询，关联ontology表获取名称
        query = db.session.query(
            DataType.id,
            DataType.name,
            DataType.name_cn,
            DataType.table_name,
            DataType.ontology_id,
            Ontology.name.label('ontology_name')
        ).outerjoin(
            Ontology, DataType.ontology_id == Ontology.id
        )

        # 如果指定了ontology_id，则进行过滤
        if ontology_id_int:
            query = query.filter(DataType.ontology_id == ontology_id_int)

        data_types = query.all()

        # 转换为前端需要的格式
        options = []
        for dt in data_types:
            option = {
                "id": dt.id,
                "name": dt.name,
                "name_cn": dt.name_cn or dt.name,  # 优先使用中文名，如果没有则使用英文名
                "table_name": dt.table_name,
                "ontology_id": dt.ontology_id,
                "ontology_name": dt.ontology_name or "未分类"  # 如果没有关联ontology，显示"未分类"
            }
            options.append(option)

        return ApiResponse.success(data={"options": options}, message="ok")

    except Exception as e:
        current_app.logger.error(f"获取数据类型选项失败: {str(e)}")
        return ApiResponse.error(message="获取数据类型选项失败", code=500)


@kg_bp.route('/data_types/<string:datatype_id>', methods=['DELETE'])
@handle_service_errors
def delete_data_type(datatype_id):
    """
    删除指定ID的数据类型记录
    """
    try:
        # 调用服务层删除数据类型
        result = DataTypeService.delete_data_type(datatype_id)

        # 返回删除结果
        return ApiResponse.success(
            data=None,
            message="数据类型删除成功"
        )
    except Exception as e:
        current_app.logger.error(f"删除数据类型失败: {str(e)}")
        return ApiResponse.error(message="删除数据类型失败", code=500)