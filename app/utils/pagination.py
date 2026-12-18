from flask import url_for, request
from app.utils.response import ApiResponse


def paginate(pagination, schema):
    """将分页对象转换为标准的分页响应格式
    
    Args:
        pagination: Flask-SQLAlchemy的分页对象
        schema: Marshmallow模式，用于序列化数据
        
    Returns:
        tuple: 包含标准响应格式的元组(response, status_code)
    """
    # 获取当前路由的URL，不包括查询参数
    base_url = request.path
    
    # 序列化数据
    data = schema.dump(pagination.items)
    
    # 构建分页信息
    meta = {
        'page': pagination.page,
        'pages': pagination.pages,
        'total': pagination.total,
        'per_page': pagination.per_page,
        'has_next': pagination.has_next,
        'has_prev': pagination.has_prev
    }
    
    # 添加上一页和下一页的链接
    links = {}
    if pagination.has_prev:
        links['prev'] = f"{base_url}?page={pagination.prev_num}&per_page={pagination.per_page}"
    if pagination.has_next:
        links['next'] = f"{base_url}?page={pagination.next_num}&per_page={pagination.per_page}"
    links['first'] = f"{base_url}?page=1&per_page={pagination.per_page}"
    links['last'] = f"{base_url}?page={pagination.pages}&per_page={pagination.per_page}"
    
    # 构建分页数据
    pagination_data = {
        'data': data,
        'meta': meta,
        'links': links
    }

    # 返回标准格式的响应
    return ApiResponse.success(data=pagination_data)


def paginate_total(pagination, schema):
    """将分页对象转换为指定的新格式
    该格式为：
    {
        "code": 200,
        "message": "OK",
        "data": {
            "items": [...],
            "total": 12
        }
    }

    Args:
        pagination: Flask-SQLAlchemy的分页对象
        schema: Marshmallow模式，用于序列化数据

    Returns:
        tuple: 包含标准响应格式的元组(response, status_code)，由 ApiResponse.success 生成
    """
    # 使用 schema 序列化当前页的数据
    serialized_items = schema.dump(pagination.items)

    # 构建 "data" 字段的内容，包含 items 列表和 total 总数
    data_payload = {
        'items': serialized_items,
        'total': pagination.total
    }

    # 使用 ApiResponse.success 包装数据，它会自动添加 "code" 和 "message"
    return ApiResponse.success(data=data_payload)


def paginate_tree_structure(tree_data, page=1, per_page=10):
    """
    对树形结构数据的第一级节点进行分页处理

    Args:
        tree_data: 树形结构数据（列表）
        page: 页码，从1开始
        per_page: 每页数量

    Returns:
        dict: 分页后的树形结构数据
    """
    # 计算总记录数（第一级节点数量）
    total = len(tree_data)

    # 计算起始和结束索引
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page

    # 提取当前页的数据
    paginated_items = tree_data[start_idx:end_idx]

    # 构建分页响应
    response = {
        "code": 200,
        "message": "OK",
        "data": {
            "items": paginated_items,
            "total": total
        }
    }

    return response