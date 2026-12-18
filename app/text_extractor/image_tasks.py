import json
import os
import threading
import time

from flask import Blueprint, request, current_app
from openai import OpenAI

from app import create_app
from app.models.text_models import db, ImageTask, ImageTaskResultGeo, ImageTaskResultScene, \
    ImageTaskResultTarget, ImageFile
from app.schemas.image_tasks_schema import image_tasks_schema
from app.text_extractor import text_bp
from app.utils.response import ApiResponse
from app.utils.pagination import paginate, paginate_total

import tiktoken


# 获取图像任务列表（√)
@text_bp.route('/image_tasks', methods=['GET'])
def get_image_tasks():
    # 1.获取请求参数
    correlation_name_like = request.args.get('correlation_name_like', '')  # 搜索关键词(可选)
    page = request.args.get('page', 1, type=int)
    page_size = min(
        request.args.get('pageSize', current_app.config.get('DEFAULT_PAGE_SIZE', 20), type=int),
        current_app.config.get('MAX_PAGE_SIZE', 1000)
    )

    # 2. 构建查询
    if correlation_name_like:  # 如果有搜索关键词
        # 执行模糊搜索(仅匹配task_name)
        pagination = ImageTask.query.filter(
            ImageTask.task_name.like(f'%{correlation_name_like}%')
        ).order_by(ImageTask.id.desc()).paginate(page=page, per_page=page_size, error_out=False)
    else:  # 否则查询全部
        pagination = ImageTask.query.order_by(ImageTask.id.desc()).paginate(page=page, per_page=page_size,
                                                                            error_out=False)

    # 3. 返回分页结果
    return paginate_total(pagination, image_tasks_schema)


# 创建图像任务
@text_bp.route('/image_tasks', methods=['POST'])
def create_image_task():
    try:
        # 1. 获取上传文件列表
        uploaded_files = request.files.getlist('file')
        if not uploaded_files:
            return ApiResponse.error("未检测到文件上传", code=400)

        # 2. 获取 JSON 数据
        json_str = request.form.get('json_data')
        if not json_str:
            return ApiResponse.error("缺少 JSON 数据", code=400)

        json_data = json.loads(json_str)

        # 3. 构造任务数据（字段与 t_image_task 对应）
        task_data = {
            "task_name": json_data.get("task_name", ""),
            "task_name_en": json_data.get("task_name_en", ""),
            "description": json_data.get("description", ""),
            "extract_type": json_data.get("extract_type", ""),
            "text_format": json_data.get("text_format", ""),
            "status": "pending"  # 新增状态字段
        }

        # 4. 创建 ImageTask 实例并入库
        task = ImageTask(**task_data)
        db.session.add(task)
        db.session.commit()  # 提交后才能拿到 task.id

        basedir = os.path.abspath(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        upload_dir = os.path.join(basedir, "uploads")
        os.makedirs(upload_dir, exist_ok=True)

        all_extracted_text = ""  # 存储所有文件提取的文本
        total_tokens = 0

        for uploaded_file in uploaded_files:
            if uploaded_file.filename == '':
                continue

            original_filename = uploaded_file.filename
            filename, file_extension = os.path.splitext(original_filename)
            unique_filename = f"{filename}-{task.id}-{int(time.time())}{file_extension}"
            filepath = os.path.join(upload_dir, unique_filename)
            uploaded_file.save(filepath)
            print(f"文件保存路径: {filepath}, 大小: {os.path.getsize(filepath)}字节")  # 调试日志

            # 6. 将文件信息存入 t_image_file 表
            image_file = ImageFile(
                task_id=task.id,
                file_name=original_filename,
                file_path=unique_filename,
                file_size=os.path.getsize(filepath),
                file_type=uploaded_file.content_type
            )
            db.session.add(image_file)

            print(f"文件扩展名（原始值）: {file_extension}")  # 调试
            # 提取文件中的文本
            if file_extension.lower() in ['.txt', '.json']:
                print(f"文件扩展名: {file_extension}")  # 调试
                extracted_text = extract_text_from_file(filepath, file_extension.lower())
                print(f"从 {filepath} 提取的文本长度: {len(extracted_text)}字符")  # 调试日志
                if not extracted_text:
                    current_app.logger.warning(f"文件内容提取失败: {filepath}")
                else:
                    # 计算提取文本的token数
                    text_tokens = count_tokens(extracted_text)
                    total_tokens += text_tokens
                    print(f"从 {filepath} 提取的文本token数: {text_tokens}, 总token数: {total_tokens}")  # 调试日志

                    # 检查是否超过token限制
                    if total_tokens > 100000:
                        if os.path.exists(filepath):
                            os.remove(filepath)
                            print(f"已删除超限文件: {filepath}")
                        task.status = "failed"  # 更新为失败状态
                        db.session.commit()
                        return ApiResponse.error(f"文本token数超过限制，当前总token数: {total_tokens}", data={"id": task.id, "is_token_exceeded": True}, code=400)
                    all_extracted_text += extracted_text + "\n"
            else:
                current_app.logger.warning(f"不支持的文件类型: {file_extension}")
                continue

        db.session.commit()
        print("all_extracted_text", all_extracted_text)  # 调试日志

        # 启动线程执行耗时操作（在返回响应前启动）
        def async_process_task(app, task_id, all_extracted_text, extract_type, json_data):
            with app.app_context():
                try:
                    # 1. 查询任务
                    task = ImageTask.query.get(task_id)
                    if not task:
                        return

                    # 2. 更新状态为 "processing"
                    task.status = "processing"
                    db.session.commit()

                    # 3. 根据extract_type调用不同的提取函数
                    if extract_type == "图像基础地理属性信息":
                        result_json = call_geo_extraction_api(all_extracted_text, json_data)
                    elif extract_type == "场景信息":
                        result_json = call_scene_extraction_api(all_extracted_text, json_data)
                    elif extract_type == "目标属性信息":
                        result_json = call_target_extraction_api(all_extracted_text, json_data)
                    else:
                        raise ValueError(f"不支持的extract_type: {extract_type}")

                    # 将结果存入对应的表
                    if extract_type == "图像基础地理属性信息":
                        task_result = ImageTaskResultGeo(
                            task_id=task.id,
                            result_json=result_json
                        )
                    elif extract_type == "场景信息":
                        task_result = ImageTaskResultScene(
                            task_id=task.id,
                            result_json=result_json
                        )
                    elif extract_type == "目标属性信息":
                        task_result = ImageTaskResultTarget(
                            task_id=task.id,
                            result_json=result_json
                        )

                    db.session.add(task_result)
                    description = result_json.get("description")
                    if description is not None:
                        task.description = description  # 将 description 赋值给 ImageTask 的 description 字段

                    # 4. 更新状态为 "completed"
                    task.status = "completed"
                    db.session.commit()
                except Exception as e:
                    task.status = "failed"  # 更新为失败状态
                    db.session.commit()
                    current_app.logger.error(f"异步处理图像任务失败: {str(e)}")

        # 在返回响应前启动线程
        thread = threading.Thread(
            target=async_process_task,
            args=(
                current_app._get_current_object(),
                task.id,
                all_extracted_text,
                task.extract_type,  # 使用已存储的extract_type
                json_data
            )
        )
        thread.start()  # 启动线程，不等待它完成

        # 返回成功响应
        return ApiResponse.success({"id": task.id})

    except Exception as e:
        current_app.logger.error(f"创建图像任务失败: {str(e)}")
        db.session.rollback()  # 发生错误时回滚事务
        return ApiResponse.error(f"服务器内部错误: {str(e)}", code=500)


def extract_text_from_file(file_path, file_extension):
    """
    根据文件扩展名提取纯文本内容
    """
    try:
        if file_extension.lower() == '.txt':
            # 提取TXT文本
            with open(file_path, 'r', encoding='utf-8') as file:
                text = file.read()
            return text.strip()

        elif file_extension.lower() == '.json':
            # 提取JSON文本
            with open(file_path, 'r', encoding='utf-8') as file:
                json_data = json.load(file)
                # 将JSON转换为字符串形式
                text = json.dumps(json_data, ensure_ascii=False)
            return text.strip()

        else:
            current_app.logger.warning(f"不支持的文件类型: {file_extension}")
            return ""

    except Exception as e:
        current_app.logger.error(f"文件提取失败: {str(e)}, 文件路径: {file_path}")
        return ""


def call_geo_extraction_api(text, json_data):
    """
    调用大模型API提取基础地理属性信息
    """
    client = get_deepseek_client()

    # 构造系统提示词
    system_prompt = f"""
    你是一个专业的地理信息提取助手。请从提供的文本中提取以下信息，对任务进行描述，并以JSON格式返回:
    - 卫星名称（字符串）
    - 载荷类型（字符串）（格式如 "November 15, 2023"）
    - 图像观测日期（字符串）
    - 观测范围（字符串）
    - 图像分辨率（字符串）
    - 国家名称（字符串）
    - 城市名称（字符串）
    - 区域名称（字符串）
    - 描述(对本次任务的极简中文描述)

    输入文本:
    {text}

    输出JSON必须包含上述所有字段，格式如下:
    {{
        "satellite_name": "卫星名称",
        "payload_type": "载荷类型",
        "observation_date": "观测日期",
        "observation_range": "观测范围",
        "image_resolution": "图像分辨率",
        "country_name": "国家名称",
        "city_name": "城市名称",
        "region_name": "区域名称"
        "description": 对本次提取任务的极简中文描述（1-2句话）。
    }}
    """

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": text}
    ]

    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=messages,
        response_format={'type': 'json_object'}
    )

    raw_response = response.choices[0].message.content
    print("Raw Geo API Response:", raw_response)  # 调试日志

    result = json.loads(raw_response)
    return result


def call_scene_extraction_api(text, json_data):
    """
    调用大模型API提取场景信息
    """
    client = get_deepseek_client()

    # 构造系统提示词 - 修改为匹配您需要的JSON格式
    system_prompt = f"""
    你是一个专业的场景信息提取助手。请从提供的文本中提取以下信息，并以特定的JSON格式返回:

    需要提取的信息包括:
    - 地理环境信息(地形类型、土地覆盖类型、自然地理实体)
    - 关键区域信息(区域类别、设施条件)

    具体JSON格式要求如下:
    {{
        "Geographical Environment": {{
            "Terrain Type": "地形类型",
            "Land Cover": ["土地覆盖类型列表"],
            "Natural Geographic Entities": ["自然地理实体列表"]
        }},
        "Key Areas": [
            {{
                "Area Category": "区域类别",
                "Facility Conditions": [
                    {{
                        "Facility Category": "设施类别",
                        "Features": ["设施特征列表"]
                    }}
                ]
            }}
        ],
        "description":对本任务的极简中文描述。
    }}


    输入文本:
    {text}

    请严格按照上述JSON结构返回提取的信息。
    """

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": text}
    ]

    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=messages,
        response_format={'type': 'json_object'}
    )

    raw_response = response.choices[0].message.content
    print("Raw Scene API Response:", raw_response)  # 调试日志

    result = json.loads(raw_response)
    return result


def call_target_extraction_api(text, json_data):
    """
    调用大模型API提取目标属性信息
    """
    client = get_deepseek_client()

    # 构造系统提示词
    system_prompt = f"""
    你是一个专业的目标属性提取助手。请从提供的文本中提取以下信息，并以JSON格式返回:
    - 目标类型
    - 目标状态
    - 描述（对本次任务的极简中文描述）

    输入文本:
    {text}

    输出JSON必须包含上述所有字段，格式如下:
    {{
        "target_type": ["目标类型1", "目标类型2"],
        "target_status": ["目标状态1", "目标状态2"],
        "description": 对本次提取任务的极简中文描述（1-2句话）
    }}
    """

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": text}
    ]

    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=messages,
        response_format={'type': 'json_object'}
    )

    raw_response = response.choices[0].message.content
    print("Raw Target API Response:", raw_response)  # 调试日志

    result = json.loads(raw_response)
    return result


def get_deepseek_client():
    return OpenAI(
        api_key=os.environ["DEEPSEEK_API_KEY"],
        base_url="https://api.deepseek.com"
    )


# 查看单个图像任务详情(√)
@text_bp.route('/image_tasks/<int:task_id>', methods=['GET'])
def get_image_task_detail(task_id):
    task = ImageTask.query.get(task_id)
    if task:
        simplified_data = {
            "id": task.id,
            "task_name": task.task_name,
            "task_name_en": task.task_name_en,
            "text_format": task.text_format,
            "extract_type": task.extract_type,
            "description": task.description,
            "status": task.status,
        }
        return ApiResponse.success(simplified_data)
    return ApiResponse.error()


# 定义 extract_type 到对应模型类的映射
RESULT_MODEL_MAPPING = {
    '图像基础地理属性信息': ImageTaskResultGeo,
    '场景信息': ImageTaskResultScene,
    '目标属性信息': ImageTaskResultTarget,
}


# 获取图像提取结果
@text_bp.route('/image_tasks/results/<int:task_id>', methods=['GET'])
def get_image_task_results(task_id):
    # 查询任务，获取 extract_type
    task = ImageTask.query.get_or_404(task_id)
    extract_type = task.extract_type

    # 检查 extract_type 是否在映射表中
    if extract_type not in RESULT_MODEL_MAPPING:
        return ApiResponse.error()

    # 获取对应的模型类
    ResultModel = RESULT_MODEL_MAPPING[extract_type]

    # 查询结果
    result = ResultModel.query.filter_by(task_id=task_id).first()

    # 返回完整结果，包括 extract_type
    return ApiResponse.success({
        "extract_type": extract_type,
        "result_json": result.result_json
    })


# 删除图像任务（√）
@text_bp.route('/image_tasks/<int:task_id>', methods=['DELETE'])
def delete_image_task(task_id):
    # 查询任务是否存在
    task = ImageTask.query.get(task_id)
    if not task:
        return ApiResponse.error()  # 任务不存在，返回错误

    # 查询所有关联的文件记录
    file_records = ImageFile.query.filter_by(task_id=task_id).all()
    basedir = os.path.abspath(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
    upload_dir = os.path.join(basedir, "uploads")

    # 遍历文件记录，删除本地文件
    for file_record in file_records:
        file_path = file_record.file_path
        full_path = os.path.join(upload_dir, file_path)
        if os.path.exists(full_path):
            os.remove(full_path)

    db.session.delete(task)
    db.session.commit()

    return ApiResponse.success({"deleted_task_id": task_id})


def count_tokens(text):
    encoding = tiktoken.get_encoding("cl100k_base")
    return len(encoding.encode(text))




