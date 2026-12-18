from datetime import datetime
from threading import Thread
from flask import current_app
import uuid
from ..models  import (
    Ontology, Attribute, Concept, Relation_Type,
    ConceptAttribute,
    Dataset, MappingConfig, ExtractionTask
)
from app.extensions import db
from sqlalchemy import or_, and_
from sqlalchemy.exc import SQLAlchemyError
import re
from ..utils.knowledge_extraction import knowledge_extraction
import pytz
TZ_SHANGHAI = pytz.timezone('Asia/Shanghai')

class ExtractionTaskService:
    """抽取任务服务类，处理抽取任务相关业务逻辑"""

    @staticmethod
    def search_tasks(config_id=None):
        """
        根据配置ID搜索抽取任务
        """
        try:
            # 初始化查询
            query = ExtractionTask.query

            # 如果提供了配置ID，则添加过滤条件
            if config_id:
                # 验证配置是否存在
                config = MappingConfig.query.get(config_id)
                if not config:
                    raise ValueError(f"配置ID '{config_id}' 不存在")

                query = query.filter_by(config_id=config_id)


            return query

        except SQLAlchemyError as e:
            raise ValueError(f"数据库查询错误: {str(e)}")
        except Exception as e:
            raise ValueError(f"搜索抽取任务失败: {str(e)}")

    @staticmethod
    def get_task_by_id(task_id):
        """
        根据ID获取单个抽取任务
        """
        try:
            # 直接查询数据库
            task = ExtractionTask.query.get(task_id)

            # 检查是否存在
            if not task:
                return None

            return task.to_dict()

        except SQLAlchemyError as e:
            raise ValueError(f"数据库查询错误: {str(e)}")
        except Exception as e:
            raise ValueError(f"获取抽取任务失败: {str(e)}")

    @staticmethod
    def create_task(data):
        """
        创建新抽取任务（自动生成ID并检查唯一性）
        """
        try:
            # 校验必要字段
            required_fields = ['config_id', 'project_id', 'dataset_id', 'name_task']
            for field in required_fields:
                if field not in data:
                    raise ValueError(f"创建抽取任务需要提供'{field}'字段")

            # 清理输入
            config_id = data['config_id']
            project_id = data['project_id']
            dataset_id = data['dataset_id']
            name_task = data['name_task'].strip()
            status = data.get('status', 'pending').strip()
            extracted_triples = data.get('extracted_triples', {})
            description = data.get('description', '').strip()

            # 基本验证
            if not config_id or not project_id or not dataset_id or not name_task:
                raise ValueError("必要字段不能为空")

            # 验证状态有效性
            if status not in ["pending", "running", "completed", "failed"]:
                raise ValueError("无效的任务状态值")


            # 验证数据集存在
            dataset = Dataset.query.get(dataset_id)
            if not dataset:
                raise ValueError(f"数据集ID '{dataset_id}' 不存在")

            # 检查名称唯一性（同项目下）
            existing_task = ExtractionTask.query.filter(
                and_(
                    ExtractionTask.project_id == project_id,
                    ExtractionTask.name_task == name_task
                )
            ).first()

            if existing_task:
                raise ValueError(
                    f"无法创建抽取任务：名称 '{name_task}' 在此项目下已被使用")



            # 创建抽取任务对象
            task = ExtractionTask(
                config_id=config_id,
                project_id=project_id,
                dataset_id=dataset_id,
                name_task=name_task,
                status=status,
                extracted_triples=extracted_triples,
                description = description
            )

            # 保存到数据库
            db.session.add(task)
            db.session.commit()

            return task.to_dict()

        except ValueError as ve:
            # 业务逻辑异常直接抛出
            raise ve
        except SQLAlchemyError as e:
            db.session.rollback()
            raise ValueError(f"创建抽取任务失败: {str(e)}")
        except Exception as e:
            db.session.rollback()
            raise ValueError(f"系统异常: {str(e)}")

    @staticmethod
    def update_task(task_id, data):
        """
        更新抽取任务信息
        """
        try:
            # 获取现有任务
            task = ExtractionTask.query.get(task_id)
            if not task:
                raise ValueError(f"抽取任务ID '{task_id}' 不存在")

            # 保存原始状态
            original_status = task.status

            # 提取可更新字段
            updated_fields = {}
            if 'name_task' in data:
                name_task = data['name_task'].strip()
                if not name_task:
                    raise ValueError("任务名称不能为空")
                updated_fields['name_task'] = name_task

            if 'description' in data:
                updated_fields['description'] = data['description'].strip()

            # 处理状态字段 - 添加状态更新到字段字典
            if 'status' in data:
                status = data['status'].strip()
                if status not in ["pending", "running"]:
                    raise ValueError("无效的任务状态值")
                updated_fields['status'] = status  # 这行确保状态被更新


            # 检测状态变化：从pending到running
            # 移动到提取所有字段之后
            status_changed = ('status' in updated_fields and
                              updated_fields['status'] == "running" and
                              original_status == "pending")

            # 如果没有更新字段，直接返回
            if not updated_fields:
                return task.to_dict()

            # 验证名称唯一性（在同项目下）
            if 'name_task' in updated_fields:
                new_name = updated_fields['name_task']

                # 检查是否有同名的任务存在（排除自身）
                existing_task = ExtractionTask.query.filter(
                    and_(
                        ExtractionTask.project_id == task.project_id,
                        ExtractionTask.id != task_id,
                        ExtractionTask.name_task == new_name
                    )
                ).first()

                if existing_task:
                    raise ValueError(
                        f"无法更新抽取任务：任务名称 '{new_name}' 在此项目下已被使用")

            # 应用更新
            for key, value in updated_fields.items():
                setattr(task, key, value)



            db.session.commit()

            # 如果状态从pending变为running，启动异步知识抽取任务
            # 放在数据库提交之后
            if status_changed:
                # 创建异步线程执行抽取任务
                thread = Thread(
                    target=run_knowledge_extraction,
                    args=(current_app._get_current_object(), task.id)
                )
                thread.daemon = True  # 设置为守护线程
                thread.start()

            return task.to_dict()

        except ValueError as ve:
            raise ve
        except SQLAlchemyError as e:
            db.session.rollback()
            raise ValueError(f"更新抽取任务失败: {str(e)}")
        except Exception as e:
            db.session.rollback()
            raise ValueError(f"更新抽取任务失败: {str(e)}")


    @staticmethod
    def delete_task(task_id):
        """
        删除抽取任务
        """
        try:
            # 获取抽取任务
            task = ExtractionTask.query.get(task_id)
            if not task:
                raise ValueError(f"抽取任务ID '{task_id}' 不存在")

            # 记录任务名称用于返回消息
            task_name = task.name_task

            # 删除抽取任务
            db.session.delete(task)
            db.session.commit()

            return {
                "message": f"抽取任务 '{task_name}' 已成功删除"
            }

        except ValueError as ve:
            raise ve
        except SQLAlchemyError as e:
            db.session.rollback()
            raise ValueError(f"删除抽取任务失败: {str(e)}")


def run_knowledge_extraction(app, task_id):
    """
    在后台线程中执行知识抽取任务

    :param app: Flask应用实例
    :param task_id: 任务ID
    """
    with app.app_context():
        try:
            # 重新加载任务确保获取最新状态
            task = ExtractionTask.query.get(task_id)
            if not task or task.status != "running":
                app.logger.warning(f"任务 {task_id} 状态异常，无法执行知识抽取")
                return

            try:
                # 记录实际开始时间
                task.start_time = datetime.now(TZ_SHANGHAI)
                db.session.commit()

                app.logger.info(f"开始执行知识抽取任务: {task_id}")

                # 执行知识抽取（耗时操作）
                extracted_triples = knowledge_extraction(
                    config_id=task.config_id,
                    dataset_id=task.dataset_id,
                    progress_callback=lambda progress: update_task_progress(task_id, progress)
                )

                app.logger.info(f"知识抽取任务完成: {task_id}")

                # 更新任务状态和结果
                task.status = "completed"
                task.end_time = datetime.now(TZ_SHANGHAI)
                task.extracted_triples = extracted_triples

            except Exception as extraction_error:
                app.logger.error(f"知识抽取过程中出错: {str(extraction_error)}")
                task.status = "failed"
                task.end_time = datetime.now(TZ_SHANGHAI)
                # 存储错误信息
                # 可以考虑添加 error_message 字段
                # task.error_message = str(extraction_error)

        except Exception as db_error:
            app.logger.error(f"更新任务状态时出错: {str(db_error)}")

        finally:
            try:
                # 更新任务状态
                task.update_time = datetime.now(TZ_SHANGHAI)
                db.session.commit()
                app.logger.info(f"任务 {task_id} 状态已更新为 {task.status}")
            except Exception as commit_error:
                app.logger.critical(f"无法提交任务更改: {str(commit_error)}")


def update_task_progress(task_id, progress):
    """
    更新任务进度（可在知识抽取函数中调用）

    :param task_id: 任务ID
    :param progress: 进度值 (0-100)
    """
    with current_app.app_context():
        try:
            task = ExtractionTask.query.get(task_id)
            if task:
                # 在这里更新任务进度或记录日志
                # 如果需要进度跟踪，可以添加一个progress字段到模型
                # task.progress = progress
                # db.session.commit()
                current_app.logger.info(f"任务 {task_id} 进度: {progress}%")
        except Exception as e:
            current_app.logger.error(f"更新任务进度失败: {str(e)}")
