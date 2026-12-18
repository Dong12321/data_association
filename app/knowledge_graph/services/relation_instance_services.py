from datetime import datetime
import uuid
from ..models  import (
    Ontology, Attribute, Concept, Relation_Type,
    Entity, RelationInstance, FusionTask
)
from app.extensions import db
from sqlalchemy import or_, and_
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
import re


class RelationInstanceService:
    """关系实例服务类，处理关系实例相关业务逻辑"""

    @staticmethod
    def search_relation_instances(graph_id=None, relation_id=None, head_entity=None,
                                  tail_entity=None, keyword=None):
        """
        根据多种条件搜索关系实例
        """
        try:
            # 初始化查询
            query = RelationInstance.query

            # 应用关系类型ID过滤
            if relation_id:
                # 验证关系类型是否存在
                relation = Relation.query.get(relation_id)
                if not relation:
                    raise ValueError(f"关系类型ID '{relation_id}' 不存在")
                query = query.filter_by(relation_id=relation_id)

            # 应用头实体过滤
            if head_entity:
                # 验证头实体是否存在
                entity = Entity.query.get(head_entity)
                if not entity:
                    raise ValueError(f"头实体ID '{head_entity}' 不存在")
                query = query.filter_by(head_entity=head_entity)

            # 应用尾实体过滤
            if tail_entity:
                # 验证尾实体是否存在
                entity = Entity.query.get(tail_entity)
                if not entity:
                    raise ValueError(f"尾实体ID '{tail_entity}' 不存在")
                query = query.filter_by(tail_entity=tail_entity)

            # 应用关键词搜索
            if keyword:
                # 转义特殊字符，防止SQL注入
                escaped_keyword = re.escape(keyword)

                # 构建搜索条件（在属性中搜索）
                search_conditions = or_(
                    RelationInstance.attributes["name"].astext.ilike(f'%{escaped_keyword}%'),
                    RelationInstance.attributes["content"].astext.ilike(f'%{escaped_keyword}%')
                )
                query = query.filter(search_conditions)

            return query.order_by(RelationInstance.update_time.desc())

        except SQLAlchemyError as e:
            raise ValueError(f"数据库查询错误: {str(e)}")
        except Exception as e:
            raise ValueError(f"搜索关系实例失败: {str(e)}")

    @staticmethod
    def get_relation_instance_by_id(relation_instance_id):
        """
        根据ID获取单个关系实例
        """
        try:
            # 直接查询数据库
            relation_instance = RelationInstance.query.get(relation_instance_id)

            # 检查是否存在
            if not relation_instance:
                return None

            return relation_instance

        except SQLAlchemyError as e:
            raise ValueError(f"数据库查询错误: {str(e)}")
        except Exception as e:
            raise ValueError(f"获取关系实例失败: {str(e)}")

    @staticmethod
    def create_relation_instance(data):
        """
        创建新关系实例（自动生成ID并检查关联实体存在性）
        """
        try:
            # 校验必要字段 - 匹配模型字段名
            required_fields = ['relationType', 'head_entity', 'tail_entity']
            for field in required_fields:
                if field not in data:
                    raise ValueError(f"创建关系实例需要提供'{field}'字段")

            # 清理输入 - 使用模型字段名
            relationType = data['relationType']
            head_entity = data['head_entity']
            tail_entity = data['tail_entity']
            name = data.get('name', '').strip()
            content = data.get('content', '').strip()

            # 验证关系类型存在 - 使用模型中的字段名
            relation = Relation_Type.query.get(relationType)  # 假设模型名为 RelationType
            if not relation:
                raise ValueError(f"关系类型ID '{relationType}' 不存在")

            # 验证头实体存在
            head_entity_obj = Entity.query.get(head_entity)
            if not head_entity_obj:
                raise ValueError(f"头实体ID '{head_entity}' 不存在")

            # 验证尾实体存在
            tail_entity_obj = Entity.query.get(tail_entity)
            if not tail_entity_obj:
                raise ValueError(f"尾实体ID '{tail_entity}' 不存在")


            # 检查唯一性：相同关系类型、头实体和尾实体的关系实例
            existing_instance = RelationInstance.query.filter(
                and_(
                    RelationInstance.relationType == relationType,
                    RelationInstance.head_entity == head_entity,
                    RelationInstance.tail_entity == tail_entity
                )
            ).first()

            if existing_instance:
                # 尝试获取实例名称用于错误信息
                rel_name = existing_instance.name or f"关系实例({existing_instance.id})"
                raise ValueError(
                    f"关系实例 '{rel_name}' 已存在（相同关系类型和头尾实体）"
                )

            # 创建关系实例对象 - 与模型字段保持一致
            relation_instance = RelationInstance(
                relationType=relationType,  # 使用模型字段名
                head_entity=head_entity,
                tail_entity=tail_entity,
                name=name,
                content=content
            )

            # 保存到数据库
            db.session.add(relation_instance)
            db.session.commit()


            return relation_instance

        except ValueError as ve:
            # 业务逻辑异常直接抛出
            db.session.rollback()

            raise ve
        except IntegrityError as ie:
            db.session.rollback()
            # 处理唯一性约束错误
            error_msg = "数据库唯一性约束违反: "
            if "duplicate key" in str(ie).lower():
                if "relationType" in str(ie):
                    error_msg += "相同关系类型的重复实例"
                elif "head_entity" in str(ie) or "tail_entity" in str(ie):
                    error_msg += "相同头尾实体的关系已存在"
                else:
                    error_msg += "未知的唯一性约束违反"
            raise ValueError(error_msg)
        except SQLAlchemyError as e:
            db.session.rollback()
            error_msg = f"数据库操作失败: {str(e)}"
            raise ValueError(error_msg)
        except Exception as e:
            db.session.rollback()
            error_msg = f"系统异常: {str(e)}"
            raise ValueError(error_msg)

    @staticmethod
    def update_relation_instance(relation_instance_id, data):
        """
        更新关系实例信息（仅允许更新名称和内容）
        """
        try:
            # 获取现有关系实例
            relation_instance = RelationInstance.query.get(relation_instance_id)
            if not relation_instance:
                raise ValueError(f"关系实例ID '{relation_instance_id}' 不存在")

            # 提取可更新字段
            updated_fields = {}
            if 'name' in data:
                updated_fields['name'] = data['name'].strip()
            if 'content' in data:
                updated_fields['content'] = data['content'].strip()

            # 检查是否需要更新关系类型（但通常关系类型不应更改）
            if 'relationType' in data:
                # 重要：关系类型通常不应更改，这里仅用于特殊场景
                new_relation_id = data['relationType']

                # 验证新关系类型是否存在
                new_relation = RelationType.query.get(new_relation_id)
                if not new_relation:
                    raise ValueError(f"新关系类型ID '{new_relation_id}' 不存在")

                updated_fields['relationType'] = new_relation_id

            # 应用更新
            for key, value in updated_fields.items():
                setattr(relation_instance, key, value)

            # 检查关系方向的唯一性（如果关系类型或实体有变更）
            if updated_fields:
                # 获取当前值
                current_relationType = relation_instance.relationType
                current_head = relation_instance.head_entity
                current_tail = relation_instance.tail_entity

                # 检查唯一性：相同关系类型、头实体和尾实体的关系实例
                # 排除自身（使用同一个实例）
                existing_instance = RelationInstance.query.filter(
                    and_(
                        RelationInstance.relationType == current_relationType,
                        RelationInstance.head_entity == current_head,
                        RelationInstance.tail_entity == current_tail,
                        RelationInstance.id != relation_instance_id  # 排除自身
                    )
                ).first()

                if existing_instance:
                    # 尝试获取实例名称用于错误信息
                    rel_name = existing_instance.name or f"关系实例({existing_instance.id})"
                    raise ValueError(
                        f"关系实例 '{rel_name}' 已存在（相同关系类型和头尾实体）"
                    )

            db.session.commit()

            # 记录更新日志
            logger.info(f"更新关系实例成功: ID={relation_instance_id}, "
                        f"更新字段={list(updated_fields.keys())}")

            return relation_instance

        except ValueError as ve:
            db.session.rollback()
            logger.warning(f"参数验证失败: {str(ve)}")
            raise ve
        except IntegrityError as ie:
            db.session.rollback()
            # 处理唯一性约束错误
            error_msg = "数据库唯一性约束违反: 相同关系类型和头尾实体的关系实例已存在"
            logger.exception(error_msg)
            raise ValueError(error_msg)
        except SQLAlchemyError as e:
            db.session.rollback()
            error_msg = f"更新关系实例失败: {str(e)}"
            logger.exception(error_msg)
            raise ValueError(error_msg)
        except Exception as e:
            db.session.rollback()
            error_msg = f"系统异常: {str(e)}"
            logger.exception(error_msg)
            raise ValueError(error_msg)
    @staticmethod
    def delete_relation_instance(relation_instance_id):
        """
        删除关系实例
        """
        try:
            # 获取关系实例
            relation_instance = RelationInstance.query.get(relation_instance_id)
            if not relation_instance:
                raise ValueError(f"关系实例ID '{relation_instance_id}' 不存在")

            # 获取关系实例名称（优先使用独立字段）
            rel_name = relation_instance.name or "关系实例"
            if not rel_name and relation_instance.attributes:
                # 如果独立字段为空，尝试从属性中获取
                for attr in relation_instance.attributes:
                    if attr.get('name') == 'name':
                        rel_name = attr.get('value', '关系实例')
                        break

            # 删除关系实例
            db.session.delete(relation_instance)
            db.session.commit()

            return {
                "message": f"关系实例 '{rel_name}' 已成功删除"
            }

        except ValueError as ve:
            raise ve
        except SQLAlchemyError as e:
            db.session.rollback()
            raise ValueError(f"删除关系实例失败: {str(e)}")

