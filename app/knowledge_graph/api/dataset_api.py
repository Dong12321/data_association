from typing import Callable
from functools import wraps

from openai import project

from . import kg_bp
from flask import request, current_app, render_template
from app.utils.response import ApiResponse
from app.extensions import db
from sqlalchemy import text
from ..schemas import DatasetSchema, DatasetCreateSchema, DatasetUpdateSchema
from ..services.dataset_services import DataSetService
from ..models import Dataset, ExtractionTask
from flask_jwt_extended import jwt_required
from app.utils.pagination import paginate_total

dataset_schema = DatasetSchema()
datasets_schema = DatasetSchema(many=True)
dataset_create_schema = DatasetCreateSchema()
dataset_update_schema = DatasetUpdateSchema()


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


@kg_bp.route('/datasets', methods=['GET'])
# @jwt_required()
def get_datasets():
    """
    获取数据集列表
    ---
    get:
      summary: 获取数据集列表
      description: 根据项目ID获取数据集列表，支持分页和关键词搜索
      parameters:
        - name: project_id
          in: query
          required: true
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
          description: 成功返回数据集列表
        400:
          description: 缺少项目ID或分页参数无效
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



        # # 校验必填参数
        # if not project_id:
        #     return ApiResponse.error(message="必须提供项目ID", code=400)

        # 调用服务层获取查询对象
        query = Dataset.query

        # 执行分页查询
        pagination_object = query.paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )
        query = query.order_by(Dataset.id.desc())
        # 使用 paginate_total 处理分页响应
        return paginate_total(pagination_object, datasets_schema)
    except ValueError as ve:
        # 处理参数格式错误（如非数字page）
        current_app.logger.error(f"参数错误: {str(ve)}")
        return ApiResponse.error(message=str(ve), code=400)
    except Exception as e:
        current_app.logger.error(f"获取数据集列表失败: {str(e)}")
        return ApiResponse.error(message=f"Failed to get the dataset list: {str(e)}", code=500)


@kg_bp.route('/datasets/<string:dataset_id>', methods=['GET'])
# @jwt_required()
def get_dataset(dataset_id):
    """
    获取数据集详情
    ---
    get:
      summary: 获取数据集详情
      description: 根据ID获取数据集详情
      parameters:
        - name: dataset_id
          in: path
          required: true
          schema:
            type: string
      responses:
        200:
          description: 成功返回数据集详情
        404:
          description: 数据集不存在
        500:
          description: 服务器内部错误
    """
    try:
        dataset = DataSetService.get_dataset_by_id(dataset_id)
        if not dataset:
            return ApiResponse.error(message=f"Dataset ID '{dataset_id}' does not exist", code=404)
        return ApiResponse.success(data=dataset)
    except Exception as e:
        current_app.logger.error(f"获取数据集详情失败: {str(e)}")
        return ApiResponse.error(message=f"Failed to get dataset details: {str(e)}", code=500)

@kg_bp.route('/datasets/options', methods=['GET'])
def get_dataset_options():
    """获取数据集下拉框选项"""
    try:
        # 只查询必要的字段
        mapping_configs = db.session.query(
            Dataset.id
        ).all()

        # 转换为前端需要的格式
        options = [{
            "id": str(o.id)
        } for o in mapping_configs]

        return ApiResponse.success(data={"options": options})

    except Exception as e:
        current_app.logger.error(f"获取数据集失败: {str(e)}")
        return ApiResponse.error(message="Failed to load options", code=500)

