
import json
import os
import threading
import time
import subprocess
from datetime import datetime
import tiktoken
from docx import Document
import PyPDF2

import docx
import pytz
from PyPDF2 import PdfReader
from flask import request, current_app
from openai import OpenAI

from app.models.text_models import db, TextTask, TextTaskResult, TextEventEntry, TextFile
from app.schemas.text_tasks_schema import text_tasks_schema
from app.text_extractor import text_bp
from app.utils.pagination import paginate, paginate_total
from app.utils.response import ApiResponse


# 获取文本任务列表（√)
@text_bp.route('/text_tasks', methods=['GET'])
def get_text_tasks():
    # 1. 获取请求参数
    correlation_name_like = request.args.get('correlation_name_like', '')  # 搜索关键词(可选)
    page = request.args.get('page', 1, type=int)
    page_size = min(
        request.args.get('pageSize', current_app.config.get('DEFAULT_PAGE_SIZE', 20), type=int),
        current_app.config.get('MAX_PAGE_SIZE', 1000)
    )

    # 2. 构建查询
    if correlation_name_like:  # 如果有搜索关键词
        # 执行模糊搜索
        pagination = TextTask.query.filter(
            TextTask.task_name.like(f'%{correlation_name_like}%')
        ).order_by(TextTask.id.desc()).paginate(page=page, per_page=page_size, error_out=False)
    else:  # 否则查询全部
        pagination = TextTask.query.order_by(TextTask.id.desc()).paginate(page=page, per_page=page_size, error_out=False)

    # 3. 返回分页结果
    return paginate_total(pagination, text_tasks_schema)


# 创建提取任务-接收JSON数据，创建TextTask记录并保存到数据库(√)
@text_bp.route('/text_tasks', methods=['POST'])
def create_text_task():
    try:
        # 获取上传的文件
        uploaded_files = request.files.getlist('file')

        # 检查是否上传了至少一个文件
        if not uploaded_files or all(file.filename == '' for file in uploaded_files):
            return ApiResponse.error("必须上传至少一个文件", code=400)

        # 从 form-data 中获取 JSON 字符串
        json_str = request.form.get('json_data')
        if not json_str:
            return ApiResponse.error("缺少 JSON 数据", code=400)

        # 解析 JSON
        json_data = json.loads(json_str)

        # 创建任务
        task_data = {
            "task_name": json_data.get("task_name", ""),
            "task_name_en": json_data.get("task_name_en", ""),
            "text_format": json_data.get("text_format", ""),
            "summary_style": json_data.get("summary_style", ""),
            "keyword_library": json.dumps(json_data.get("keyword_library", [])),
            "filter_conditions": json.dumps(json_data.get("filter_conditions", [])),
            "description": json_data.get("description", ""),
            "status": "pending"  # 状态字段
        }
        task = TextTask(**task_data)
        db.session.add(task)
        db.session.commit()  # 提交任务，获取 task_id

        # 保存文件
        basedir = os.path.abspath(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        upload_dir = os.path.join(basedir, "uploads")
        os.makedirs(upload_dir, exist_ok=True)

        all_extracted_text = ""  # 存储所有文件提取的文本
        total_tokens = 0

        for uploaded_file in uploaded_files:
            if uploaded_file.filename == '':
                continue

            # 安全处理文件名
            original_filename = uploaded_file.filename
            print("原始文件名", uploaded_file.filename)

            # 直接使用原始文件名保存
            filename, file_extension = os.path.splitext(original_filename)
            unique_filename = f"{filename}-{task.id}-{int(time.time())}{file_extension}"
            filepath = os.path.join(upload_dir, unique_filename)
            uploaded_file.save(filepath)
            print(f"文件保存路径: {filepath}, 大小: {os.path.getsize(filepath)}字节")  # 调试日志

            file = TextFile(
                task_id=task.id,
                file_name=original_filename,  # 存储原始文件名
                file_path=unique_filename,  # 文件路径也直接使用原始文件名
                file_size=os.path.getsize(filepath),
                file_type=uploaded_file.content_type,
            )
            db.session.add(file)

            # 提取文件中的文本
            extracted_text = extract_text_from_file(filepath, os.path.splitext(original_filename)[1])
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

        db.session.commit()
        print("all_extracted_text", all_extracted_text)  # 调试日志

        # 启动线程执行耗时操作（在返回响应前启动）
        def async_process_task(app, task_id, all_extracted_text, summary_style, keyword_library, filter_conditions):
            with app.app_context():
                try:
                    # 1. 查询任务
                    task = TextTask.query.get(task_id)
                    if not task:
                        return

                    # 2. 更新状态为 "processing"
                    task.status = "processing"
                    db.session.commit()
                    print("keyword_library",keyword_library)
                    print("filter_conditions",filter_conditions)
                    # 3. 调用DeepSeek API
                    summary, content, description = call_deepseek_api(
                        all_extracted_text,
                        summary_style,
                        keyword_library,
                        filter_conditions
                    )

                    # 4. 保存结果
                    task_result = TextTaskResult(
                        task_id=task.id,
                        text_summary=summary,
                        text_content=content
                    )
                    db.session.add(task_result)

                    # 5. 更新任务的description字段
                    task.description = description
                    task.status = "completed"  # 更新为完成状态
                    db.session.commit()
                except Exception as e:
                    task.status = "failed"  # 更新为失败状态
                    db.session.commit()
                    current_app.logger.error(f"异步处理任务失败: {str(e)}")

        # 在返回响应前启动线程
        thread = threading.Thread(
            target=async_process_task,
            args=(
                current_app._get_current_object(),
                task.id,
                all_extracted_text,
                json_data.get("summary_style", ""),
                json_data.get("keyword_library", []),
                json_data.get("filter_conditions", [])
            )
        )
        thread.start()  # 启动线程，不等待它完成

        # 返回成功响应
        return ApiResponse.success({"id": task.id})

    except Exception as e:
        current_app.logger.error(f"创建文本任务失败: {str(e)}")
        return ApiResponse.error(f"服务器内部错误: {str(e)}", code=500)

def get_deepseek_client():
    return OpenAI(
        api_key=os.environ["DEEPSEEK_API_KEY"],
        base_url="https://api.deepseek.com"
    )
def call_deepseek_api(text, summary_style, keyword_library, filter_conditions):
    """
    调用大模型接口生成摘要
    """
    client = get_deepseek_client()

    # 构造系统提示词
    system_prompt = f"""
        你是一个专业的文本摘要助手。请严格按照以下格式输出JSON，确保包含所有三个字段：

        要求：
        - 摘要风格: {summary_style}
        - 关键词库: {keyword_library}
        - 过滤条件: {filter_conditions}

        输入文本：
        {text}

        输出JSON必须包含以下字段（缺一不可）：
        1. "summary": 文本的简短摘要（基于摘要风格{summary_style}，关键词库{keyword_library}和过滤条件{filter_conditions}提取关键信息）。
        2. "content": 文本的内容。
        3. "description": 对本次任务的极简描述（1-2句话）。

        示例输出（仅作格式参考）:
        {{
            "summary": "这是摘要...",
            "content": "这是详细内容...",
            "description": "该任务是..."
        }}
        """

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": text}
    ]

    response = client.chat.completions.create(
        model="deepseek-chat",       # 指定使用的模型
        messages=messages,        # 传递给模型的对话历史
        response_format={'type': 'json_object'}  # 强制JSON输出
    )
    raw_response = response.choices[0].message.content
    print("Raw API Response:", raw_response)

    result = json.loads(response.choices[0].message.content)
    return result.get("summary", ""), result.get("content", ""), result.get("description", "")


# 查看提取结果（√）
@text_bp.route('/text_tasks/results/<int:task_id>', methods=['GET'])
def get_text_task_results(task_id):
    try:
        # 查询结果
        results = TextTaskResult.query.filter_by(task_id=task_id).all()
        # 如果没有结果
        if not results:
            return ApiResponse.error()
        # 返回成功响应
        return ApiResponse.success(
            data=[{"task_id": r.task_id, "summary": r.text_summary, "content": r.text_content} for r in results]
        )
    except Exception as e:
        return ApiResponse.error()


# 元事件入库(√)
@text_bp.route('/text_tasks/events/<int:task_id>', methods=['POST', 'OPTIONS'])
def create_text_event(task_id):
    data = request.json

    text_task = TextTask.query.get_or_404(task_id)

    # 检查是否已存在相同的事件
    existing_event = TextEventEntry.query.filter_by(task_id=task_id).first()
    if existing_event:
        return ApiResponse.error()

    # 从data中移除task_id（避免重复传递）
    data.pop('task_id', None)

    # 手动解析时间字段（带时区 → 转换为本地时间）
    event_start_time_str = data['event_start_time']
    event_end_time_str = data['event_end_time']

    # 解析带时区的时间字符串（去掉末尾的Z）
    event_start_time = datetime.strptime(event_start_time_str[:-1], "%Y-%m-%dT%H:%M:%S.%f")
    event_end_time = datetime.strptime(event_end_time_str[:-1], "%Y-%m-%dT%H:%M:%S.%f")

    # 转换为UTC时间（再转为本地时间）
    utc_start = event_start_time.replace(tzinfo=pytz.UTC)
    local_start = utc_start.astimezone(pytz.timezone('Asia/Shanghai'))

    utc_end = event_end_time.replace(tzinfo=pytz.UTC)
    local_end = utc_end.astimezone(pytz.timezone('Asia/Shanghai'))

    event_data = {
        "task_id": task_id,
        "event_start_time": local_start,
        "event_end_time": local_end,
        "event_topic": data["event_topic"],
        "event_entity": data["event_entity"],
        "description": data["description"]
    }

    event = TextEventEntry(**event_data)
    db.session.add(event)
    db.session.commit()

    return ApiResponse.success({"id": event.id})





# 获取单个任务的详细信息（√）
@text_bp.route('/text_tasks/<int:task_id>', methods=['GET'])
def get_text_task_detail(task_id):
    # 查询任务
    task = TextTask.query.get(task_id)
    if not task:
        return ApiResponse.error()

    try:
        # 解析keyword_library
        keyword_library = []
        if task.keyword_library:
            keyword_library = json.loads(task.keyword_library)  # 直接反序列化为列表

        # 解析filter_conditions
        filter_conditions = []
        if task.filter_conditions:
            filter_conditions = json.loads(task.filter_conditions)  # 直接反序列化为列表

        # 构造返回详情
        detail = {
            "id": task.id,
            "task_name": task.task_name,
            "task_name_en": task.task_name_en,
            "text_format": task.text_format,
            "summary_style": task.summary_style,
            "keyword_library": keyword_library,  # 已转为列表
            "filter_conditions": filter_conditions,  # 已转为列表
            "description": task.description,
            "status": task.status,
        }
        return ApiResponse.success(data=detail)
    except Exception as e:
        current_app.logger.error(f"获取任务详情失败: {str(e)}")  # 打印错误日志
        return ApiResponse.error()


# 物理删除（没有使用逻辑删除，表里没isdelete字段）（√）
@text_bp.route('/text_tasks/<int:task_id>', methods=['DELETE'])
def delete_text_task(task_id):
    task = TextTask.query.get(task_id)
    if task:
        # 先查询所有关联的文件路径
        file_records = TextFile.query.filter_by(task_id=task_id).all()
        basedir = os.path.abspath(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        upload_dir = os.path.join(basedir, "uploads")

        # 遍历并删除本地文件
        for file_record in file_records:
            file_path = file_record.file_path
            full_path = os.path.join(upload_dir, file_path)
            if os.path.exists(full_path):
                os.remove(full_path)  # 删除本地文件

        # 删除数据库记录
        db.session.delete(task)
        db.session.commit()

        return ApiResponse.success({"deleted_task_id": task_id})
    else:
        return ApiResponse.error()


def extract_text_from_file(file_path, file_extension):
    """
    根据文件扩展名提取纯文本内容
    - PDF: 使用 PyPDF2
    - DOCX: 使用 python-docx
    - DOC: 使用 LibreOffice 命令行工具 soffice 转换为 TXT 后读取
    """
    try:
        if file_extension.lower() == '.pdf':
            # 使用 PyPDF2 提取 PDF 文本
            text = ""
            with open(file_path, 'rb') as file:
                pdf_reader = PdfReader(file)
                for page in pdf_reader.pages:
                    page_text = page.extract_text()
                    if page_text:  # 避免添加空字符串
                        text += page_text + "\n"
            return text.strip()

        elif file_extension.lower() == '.docx':
            # 使用 python-docx 提取 DOCX 文本
            doc = docx.Document(file_path)
            text = "\n".join([paragraph.text for paragraph in doc.paragraphs if paragraph.text.strip()])
            return text.strip()

        elif file_extension.lower() == '.doc':
            # 使用 LibreOffice 命令行工具 soffice 将 .doc 转换为 .txt 并读取文本
            return _convert_doc_with_libreoffice(file_path)

        else:
            current_app.logger.warning(f"不支持的文件类型: {file_extension}")
            return ""

    except Exception as e:
        current_app.logger.error(f"文件提取失败: {str(e)}, 文件路径: {file_path}")
        return ""

def _convert_doc_with_libreoffice(doc_path):
    """
    使用 LibreOffice 命令行工具 soffice 将 .doc 转换为 .txt 并读取文本
    """
    try:
        output_dir = os.path.dirname(doc_path)
        output_file = os.path.splitext(os.path.basename(doc_path))[0] + ".txt"
        output_path = os.path.join(output_dir, output_file)

        # 调用 LibreOffice 进行转换
        subprocess.run([
            "soffice",
            "--headless",  # 无界面模式
            "--convert-to", "txt:Text",  # 转换为纯文本
            doc_path,
            "--outdir", output_dir
        ], check=True)

        # 尝试 UTF-8 读取，如果失败再尝试 GBK
        text = ""
        try:
            with open(output_path, 'r', encoding='utf-8') as f:
                text = f.read()
        except UnicodeDecodeError:
            with open(output_path, 'r', encoding='gbk') as f:
                text = f.read()

        # 删除临时文件
        try:
            os.remove(output_path)
        except:
            pass

        return text.strip()

    except subprocess.CalledProcessError as e:
        current_app.logger.error(f"LibreOffice 转换失败: {str(e)}")
        return ""
    except Exception as e:
        current_app.logger.error(f"LibreOffice 处理 .doc 文件异常: {str(e)}")
        return ""


def count_tokens(text):
    encoding = tiktoken.get_encoding("cl100k_base")
    return len(encoding.encode(text))

