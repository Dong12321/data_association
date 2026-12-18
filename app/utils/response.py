from flask import jsonify, Response
from typing import Any, Dict, Optional, Union, List, Tuple


class ApiResponse:
    """API响应格式化工具
    
    用于统一所有API接口的返回格式，包含code、message和data三个字段
    
    示例:
        return ApiResponse.success(data={'user': user_data})
        return ApiResponse.error(message='用户不存在', code=404)
    """
    
    @staticmethod
    def response(code: int, message: str, data: Any = None) -> tuple[Response, int]:
        """生成标准响应格式
        
        Args:
            code: 状态码
            message: 响应消息
            data: 响应数据
            
        Returns:
            包含标准格式的响应和HTTP状态码
        """
        response_data = {
            'code': code,
            'message': message,
            'data': data
        }
        
        # 确定HTTP状态码
        http_status_code = 200
        if 400 <= code < 500:
            http_status_code = 400
        elif 500 <= code < 600:
            http_status_code = 500
            
        return jsonify(response_data), http_status_code
    
    @staticmethod
    def success(data: Any = None, message: str = 'ok', code: int = 200) -> tuple[Response, int]:
        """成功响应
        
        Args:
            data: 响应数据
            message: 响应消息，默认为'ok'
            code: 状态码，默认为200
            
        Returns:
            包含标准格式的成功响应
        """
        return ApiResponse.response(code, message, data)
    
    @staticmethod
    def error(message: str = '操作失败', code: int = 400, data: Any = None) -> tuple[Response, int]:
        """错误响应
        
        Args:
            message: 错误消息
            code: 错误状态码，默认为400
            data: 额外的错误数据
            
        Returns:
            包含标准格式的错误响应
        """
        return ApiResponse.response(code, message, data)
    
    @staticmethod
    def paginate(pagination_data: Dict) -> tuple[Response, int]:
        """分页数据响应
        
        将现有的分页格式转换为标准响应格式
        
        Args:
            pagination_data: 包含data、meta和links的分页数据
            
        Returns:
            标准格式的分页响应
        """
        return ApiResponse.success(data=pagination_data)