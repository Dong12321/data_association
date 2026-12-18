from datetime import datetime
from threading import Thread
from flask import current_app
import uuid
from ..models import (
    Ontology, Attribute, Concept, Relation_Type,
    Entity, RelationInstance, FusionTask,
    Dataset, ExtractionTask, MappingConfig
)
from app.extensions import db
from sqlalchemy import or_, and_
from sqlalchemy.exc import SQLAlchemyError
import re
import pytz
TZ_SHANGHAI = pytz.timezone('Asia/Shanghai')

class FusionTaskService:
    """融合任务服务类，处理实体融合相关业务逻辑"""

    @staticmethod
    def search_fusion_tasks(graph_id=None, extractiontask_id=None, status=None, keyword=None):
        """
        根据多种条件搜索融合任务
        """
        try:
            # 初始化查询
            query = FusionTask.query

            # 应用抽取任务ID过滤
            if extractiontask_id:
                # 验证抽取任务是否存在
                extraction_task = ExtractionTask.query.get(extractiontask_id)
                if not extraction_task:
                    raise ValueError(f"抽取任务ID '{extractiontask_id}' 不存在")
                query = query.filter_by(extractiontask_id=extractiontask_id)

            # 应用状态过滤
            if status:
                valid_statuses = ["pending", "running", "completed", "failed"]
                if status not in valid_statuses:
                    raise ValueError(f"无效的任务状态值 '{status}'，可选值: {', '.join(valid_statuses)}")
                query = query.filter_by(status=status)

            # 应用关键词搜索
            if keyword:
                # 转义特殊字符，防止SQL注入
                escaped_keyword = re.escape(keyword)

                # 构建搜索条件
                search_conditions = or_(
                    FusionTask.name.ilike(f'%{escaped_keyword}%'),
                    FusionTask.description.ilike(f'%{escaped_keyword}%')
                )
                query = query.filter(search_conditions)
            return query.order_by(FusionTask.update_time.desc())

        except SQLAlchemyError as e:
            raise ValueError(f"数据库查询错误: {str(e)}")
        except Exception as e:
            raise ValueError(f"搜索融合任务失败: {str(e)}")

    @staticmethod
    def get_fusion_task_by_id(task_id):
        """
        根据ID获取单个融合任务
        """
        try:
            # 直接查询数据库
            fusion_task = FusionTask.query.get(task_id)

            # 检查是否存在
            if not fusion_task:
                return None

            return fusion_task

        except SQLAlchemyError as e:
            raise ValueError(f"数据库查询错误: {str(e)}")
        except Exception as e:
            raise ValueError(f"获取融合任务失败: {str(e)}")

    @staticmethod
    def create_fusion_task(data):
        """
        创建新融合任务
        """
        try:
            # 校验必要字段
            required_fields = ['name']
            for field in required_fields:
                if field not in data:
                    raise ValueError(f"创建融合任务需要提供'{field}'字段")

            # 清理输入
            ontology_id = data.get('ontology_id', '')
            extractiontask_id = data.get('extractiontask_id', '')
            name = data['name'].strip()
            description = data.get('description', '').strip()
            auto_fusion = data.get('auto_fusion', False)
            status = data.get('status', 'pending')  # 默认状态为pending
            source_type = data.get('source_type', 'task')  # 默认为任务类型
            source_data = data.get('source_data', '')  # 原始数据/来源信息

            # 基本验证
            if not name:
                raise ValueError("任务名称不能为空")

            # 源数据类型验证
            if source_type not in ['task', 'file', 'api']:
                raise ValueError("source_type必须是'task'、'file'或'api'之一")

            # 检查融合任务名称是否在系统中已存在（全局唯一）
            existing_task = FusionTask.query.filter(
                FusionTask.name == name
            ).first()

            if existing_task:
                raise ValueError(
                    f"融合任务名称 '{name}' 已存在，请使用唯一的任务名称"
                )

            # 确定本体ID来源
            if extractiontask_id:
                # 通过抽取任务获取本体ID
                extraction_task = ExtractionTask.query.get(extractiontask_id)
                if not extraction_task:
                    raise ValueError(f"抽取任务ID '{extractiontask_id}' 不存在")

                # 直接通过抽取任务获取配置ID
                extraction_config_id = extraction_task.config_id

                if not extraction_config_id:
                    raise ValueError(f"抽取任务 '{extractiontask_id}' 未关联任何抽取配置")

                # 获取抽取配置
                extraction_config = MappingConfig.query.get(extraction_config_id)
                if not extraction_config:
                    raise ValueError(f"抽取任务 '{extractiontask_id}' 关联的配置不存在")

                # 获取映射配置
                mapping_config = MappingConfig.query.get(extraction_config.mapping_id)
                if not mapping_config:
                    raise ValueError(f"抽取配置 '{extraction_config.id}' 关联的映射配置不存在")

                # 获取本体ID
                ontology_id = mapping_config.ontology_id

            # 确保获得了本体ID
            if not ontology_id:
                if extractiontask_id:
                    raise ValueError(f"无法从抽取任务 '{extractiontask_id}' 确定本体ID")
                else:
                    raise ValueError(f"必须提供ontology_id以确定融合规则")

            # 验证本体存在
            ontology = Ontology.query.get(ontology_id)
            if not ontology:
                raise ValueError(f"本体ID '{ontology_id}' 不存在")

            # 创建融合任务对象
            fusion_task = FusionTask(
                ontology_id=ontology_id,
                extractiontask_id=extractiontask_id if extractiontask_id else None,
                name=name,
                description=description,
                status=status,
                auto_fusion=auto_fusion,
                source_type=source_type,
                source_data=source_data
            )

            # 保存到数据库
            db.session.add(fusion_task)
            db.session.commit()


            return fusion_task

        except ValueError as ve:
            db.session.rollback()
            raise ve
        except SQLAlchemyError as e:
            db.session.rollback()
            error_msg = f"数据库操作失败: {str(e)}"
            raise ValueError(error_msg)
        except Exception as e:
            db.session.rollback()
            error_msg = f"系统异常: {str(e)}"
            raise ValueError(error_msg)

    @staticmethod
    def update_fusion_task(task_id, data):
        """
        更新融合任务信息（仅支持更新auto_fusion从false转为true）
        """
        try:
            # 获取现有融合任务
            fusion_task = FusionTask.query.get(task_id)
            if not fusion_task:
                raise ValueError(f"融合任务ID '{task_id}' 不存在")

            # 保存原始auto_fusion和状态值
            original_auto_fusion = fusion_task.auto_fusion
            original_status = fusion_task.status

            # 提取可更新字段（仅允许更新部分字段）
            updated_fields = {}
            name_updated = False
            description_updated = False
            auto_fusion_updated = False

            # 1. 名称更新（可选）
            if 'name' in data:
                new_name = data['name'].strip()
                if not new_name:
                    raise ValueError("任务名称不能为空")

                # 检查名称唯一性（排除自身）
                existing_task = FusionTask.query.filter(
                    and_(
                        FusionTask.name == new_name,
                        FusionTask.id != task_id
                    )
                ).first()

                if existing_task:
                    raise ValueError(
                        f"融合任务名称 '{new_name}' 已被使用，请更换唯一名称"
                    )

                updated_fields['name'] = new_name
                name_updated = True

            # 2. 描述更新（可选）
            if 'description' in data:
                updated_fields['description'] = data['description'].strip()
                description_updated = True

            # 3. 自动融合状态更新（主要逻辑）
            auto_fusion_triggered = False
            if 'auto_fusion' in data:
                new_auto_fusion = bool(data['auto_fusion'])

                # 仅允许从false转为true
                if new_auto_fusion and not original_auto_fusion:
                    # 仅支持从pending状态启动
                    if original_status != "pending":
                        raise ValueError(
                            f"只有'pending'状态的任务可以启用自动融合，当前状态为'{original_status}'"
                        )

                    updated_fields['auto_fusion'] = True
                    updated_fields['status'] = "running"  # 自动更新状态
                    auto_fusion_updated = True
                    auto_fusion_triggered = True

                # 试图将auto_fusion设为false
                elif not new_auto_fusion:
                    raise ValueError("不允许将auto_fusion设置为false")

                # 已经是true时再次设为true（无变化）
                elif new_auto_fusion and original_auto_fusion:
                    # 不添加更新，忽略操作
                    pass

            # 禁止直接更新状态
            if 'status' in data:
                if data['status'] != original_status:
                    raise ValueError("不允许直接更新任务状态")

            # 禁止更新时间字段
            for field in ['start_time', 'end_time']:
                if field in data:
                    if field == 'start_time' and fusion_task.start_time is None:
                        # 允许首次设置开始时间（由系统设置）
                        pass
                    else:
                        raise ValueError(f"不允许手动更新{field}字段")

            # 如果没有实际更改
            if not any([name_updated, description_updated, auto_fusion_updated]):
                return fusion_task

            # 应用更新
            for key, value in updated_fields.items():
                setattr(fusion_task, key, value)

            # 更新时间戳（自动）
            fusion_task.update_time = datetime.now(TZ_SHANGHAI)

            # 提交数据库更改
            db.session.commit()

            # 如果触发了自动融合
            if auto_fusion_triggered:
                # 创建异步线程执行融合任务
                thread = Thread(
                    target=run_knowledge_fusion,
                    args=(current_app._get_current_object(), fusion_task.id)
                )
                thread.daemon = True  # 设置为守护线程
                thread.start()

            return fusion_task

        except ValueError as ve:
            raise ve
        except SQLAlchemyError as e:
            db.session.rollback()
            raise ValueError(f"更新融合任务失败: {str(e)}")

    @staticmethod
    def delete_fusion_task(task_id):
        """
        删除融合任务
        """
        try:
            # 获取融合任务
            fusion_task = FusionTask.query.get(task_id)
            if not fusion_task:
                raise ValueError(f"融合任务ID '{task_id}' 不存在")

            # 记录任务名称用于返回消息
            task_name = fusion_task.name

            # 检查任务状态
            if fusion_task.status == "running":
                raise ValueError(f"无法删除任务 '{task_name}'，因为当前状态为运行中(running)")

            # 删除融合任务
            db.session.delete(fusion_task)
            db.session.commit()

            return {
                "message": f"融合任务 '{task_name}' 已成功删除"
            }

        except ValueError as ve:
            raise ve
        except SQLAlchemyError as e:
            db.session.rollback()
            raise ValueError(f"删除融合任务失败: {str(e)}")


def run_knowledge_fusion(app, task_id):
    """
    在后台线程中执行知识融合任务

    :param app: Flask应用实例
    :param task_id: 融合任务ID
    """
    with app.app_context():
        try:
            # 重新加载任务确保获取最新状态
            task = FusionTask.query.get(task_id)
            if not task or task.status != "running" or not task.auto_fusion:
                app.logger.warning(f"任务 {task_id} 未处于可运行状态")
                return

            try:
                app.logger.info(f"开始执行知识融合任务: {task_id}")

                # 记录实际开始时间
                task.start_time = datetime.now(TZ_SHANGHAI)
                db.session.commit()

                # 获取图谱ID
                graph_id = task.graph_id

                # 执行知识融合（核心逻辑）
                from app.knowledge_graph.utils.knowledge_graph_fusion import (
                    perform_knowledge_fusion
                )

                # 调用融合函数
                fusion_results = perform_knowledge_fusion(
                    fusion_task_id=task_id,
                    graph_id=graph_id
                )

                app.logger.info(f"知识融合任务完成: {task_id}")

                # 更新任务状态和结果
                task.status = "completed"
                task.end_time = datetime.now(TZ_SHANGHAI)
                # 可存储融合结果（如需）
                # task.fusion_results = fusion_results

            except Exception as fusion_error:
                app.logger.error(f"知识融合过程中出错: {str(fusion_error)}")
                task.status = "failed"
                task.end_time = datetime.now(TZ_SHANGHAI)
                # 存储错误信息
                # task.error_message = str(fusion_error)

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