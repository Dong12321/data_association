from flask import jsonify
from app.utils.response import ApiResponse


def handle_400_error(e):
    """处理400错误"""
    return ApiResponse.error(
        message=str(e) or '请求无效',
        code=400,
        data={'error': 'Bad Request'}
    )


def handle_404_error(e):
    """处理404错误"""
    return ApiResponse.error(
        message=str(e) or '资源不存在',
        code=404,
        data={'error': 'Not Found'}
    )


def handle_500_error(e):
    """处理500错误"""
    return ApiResponse.error(
        message=str(e) or '服务器内部错误',
        code=500,
        data={'error': 'Internal Server Error'}
    )