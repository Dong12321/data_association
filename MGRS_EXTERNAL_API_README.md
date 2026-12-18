# 外部MGRS API包装器使用说明

## 概述

本包装器实现了对内网MGRS接口 (`http://127.0.0.1:9206/api/mgrs`) 的二次封装，提供了统一的外部访问接口。

## 接口地址

- **本地MGRS查询**（使用本地数据库）：`POST /api/v1/associated-retrieval/mgrs`
- **外部MGRS查询**（转发到内网API）：`POST /api/v1/associated-retrieval/mgrs/external`

## 使用方法

### 请求方式
```http
POST /api/v1/associated-retrieval/mgrs/external
Content-Type: application/json
```

### 请求参数

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| mgrs | string | 是 | MGRS网格码 |
| dataType | array | 否 | 数据类型列表，默认为所有类型 |
| control | object | 否 | 控制参数 |
| control.pageNo | number | 否 | 页码，默认1 |
| control.pageSize | number | 否 | 每页大小，默认10 |

### 请求示例
```json
{
    "mgrs": "48PUP",
    "dataType": [1, 2, 7],
    "control": {
        "pageNo": 1,
        "pageSize": 10
    }
}
```

### 响应格式
```json
{
    "code": 200,
    "message": "success",
    "data": {
        // 外部API返回的数据
    }
}
```

## 错误处理

包装器会捕获各种异常并返回相应的错误信息：

| HTTP状态码 | 说明 |
|------------|------|
| 200 | 请求成功 |
| 400 | 请求参数错误 |
| 503 | 无法连接到外部API |
| 504 | 外部API请求超时 |
| 500 | 服务器内部错误 |

## 配置说明

外部MGRS API的URL通过环境变量配置：

```env
MGRS_URL=http://127.0.0.1:9206/api/mgrs
```

如果未设置该环境变量，将使用默认地址。

## 测试脚本

提供了测试脚本 `test_mgrs_external.py` 用于验证接口功能：

```bash
# 运行测试脚本
python test_mgrs_external.py
```

注意：请根据您的实际服务地址修改脚本中的 `BASE_URL` 变量。

## 注意事项

1. **网络连通性**：确保服务器能够访问 `127.0.0.1:9206`
2. **请求超时**：默认超时时间为30秒，可根据需要调整
3. **认证**：如果外部API需要认证，请取消代码中的认证头注释并配置
4. **错误日志**：所有错误都会记录在应用日志中，便于排查问题

## 与本地MGRS查询的区别

| 特性 | 本地查询 | 外部包装器 |
|------|----------|------------|
| 数据源 | 本地数据库 | 内网MGRS服务 |
| 响应速度 | 较快 | 取决于网络 |
| 数据实时性 | 依赖数据同步 | 实时 |
| 可用性 | 本地可控 | 依赖外部服务 |

根据实际需求选择合适的查询方式。