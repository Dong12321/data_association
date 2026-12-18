# Flask 中大型Web后端模板项目

这是一个基于Flask的中大型Web后端模板项目，提供了完整的项目结构和基础功能实现，适合作为企业级应用的起点。

## 项目特点

- 模块化设计，便于扩展和维护
- 完整的用户认证系统
- RESTful API设计
- MySQL数据库集成
- Docker容器化部署
- 完整的错误处理和日志系统
- 单元测试框架

## 项目结构

```
.
├── app/                    # 应用主目录
│   ├── __init__.py         # 应用初始化
│   ├── api/                # API蓝图
│   ├── auth/               # 认证模块
│   ├── models/             # 数据模型
│   ├── services/           # 业务服务层
│   ├── utils/              # 工具函数
│   └── extensions.py       # 扩展实例化
├── config/                 # 配置文件
├── migrations/            # 数据库迁移文件
├── tests/                 # 单元测试
├── docker/                # Docker相关文件
├── .env                   # 环境变量
├── .gitignore             # Git忽略文件
├── docker-compose.yml     # Docker Compose配置
├── Dockerfile             # Docker构建文件
├── requirements.txt       # 项目依赖
└── wsgi.py                # WSGI入口
```

## 安装与运行

### 使用Docker Compose（推荐）

```bash
# 构建并启动服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

### 本地开发环境

```bash
# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 设置环境变量
export FLASK_APP=wsgi.py
export FLASK_ENV=development

# 运行开发服务器
flask run
```

## 许可证

MIT# data-association
