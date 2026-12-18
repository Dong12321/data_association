from datetime import datetime
import uuid
from ..models  import (
    Ontology, Attribute, Concept, Relation_Type,
    Entity, RelationInstance, FusionTask
)
from app.extensions import db
from sqlalchemy import or_, and_
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from sqlalchemy import func
import re
from sqlalchemy.orm import joinedload
from collections import defaultdict
from typing import Dict, Tuple, List


class EntityService:
    """实体服务类，处理实体相关业务逻辑"""

    @staticmethod
    def search_entities(concepts_id=None, keyword=None,
                        start_time=None, end_time=None):
        """
        根据图谱ID、概念ID列表、关键词和时间范围搜索实体
        """
        try:
            # 初始化查询
            query = Entity.query


            # 应用概念ID过滤（支持列表）
            if concepts_id:
                # 转换concepts_id为整数列表
                if not isinstance(concepts_id, list):
                    try:
                        concepts_id = [int(concepts_id)]
                    except:
                        raise ValueError("概念ID格式错误")
                else:
                    concepts_id = [int(cid) for cid in concepts_id]

                # 验证所有概念ID是否存在
                existing_count = Concept.query.filter(Concept.id.in_(concepts_id)).count()
                if existing_count != len(concepts_id):
                    raise ValueError("部分概念ID不存在")

                # 使用IN查询
                query = query.filter(Entity.concept_id.in_(concepts_id))

            # 应用时间范围过滤
            time_conditions = []
            if start_time:
                try:
                    # 格式化为datetime对象
                    start_time_obj = datetime.strptime(start_time, "%Y-%m-%d %H:%M:%S")
                    time_conditions.append(Entity.update_time >= start_time_obj)
                except ValueError:
                    raise ValueError("开始时间格式错误，应为'YYYY-MM-DD HHMMSS'")

            if end_time:
                try:
                    end_time_obj = datetime.strptime(end_time, "%Y-%m-%d %H:%M:%S")
                    time_conditions.append(Entity.update_time <= end_time_obj)
                except ValueError:
                    raise ValueError("结束时间格式错误，应为'YYYY-MM-DD HHMMSS'")

            # 添加时间条件
            if time_conditions:
                query = query.filter(and_(*time_conditions))

            if keyword:
                # 转义特殊字符，防止SQL注入
                escaped_keyword = re.escape(keyword)

                # 获取所有文本类型字段
                text_columns = []
                for column in Entity.__table__.columns:
                    if column.primary_key:
                        continue
                    if isinstance(column.type, (db.String, db.Text)):
                        text_columns.append(column)

                # 构建搜索条件
                search_conditions = [
                    column.ilike(f'%{escaped_keyword}%')
                    for column in text_columns
                ]

                # 应用搜索条件
                if search_conditions:
                    query = query.filter(or_(*search_conditions))

            return query.order_by(Entity.update_time.desc())

        except SQLAlchemyError as e:
            raise ValueError(f"数据库查询错误: {str(e)}")
        except Exception as e:
            raise ValueError(f"搜索实体失败: {str(e)}")

    @staticmethod
    def get_entity_by_id(entity_id):
        """
        根据ID获取单个实体详情（包含虚拟节点信息）
        """
        try:
            # 1. 获取实体基本信息
            entity = Entity.query.get(entity_id)
            if not entity:
                return None

            # 2. 转换为字典格式
            result = entity.to_dict()

            # 3. 获取所有相关本体ID
            ontology_ids = EntityService.get_related_ontology_ids(entity_id)

            # 4. 构建虚拟节点结构
            virtual_nodes = []
            for ontology_id in ontology_ids:
                # 获取本体信息
                ontology = Ontology.query.get(ontology_id)
                if not ontology:
                    continue

                # 获取该本体下的虚拟节点项
                items, total = EntityService.get_virtual_node_items(
                    entity_id=entity_id,
                    ontology_id=ontology_id
                )

                # 构建虚拟节点项
                virtual_node = {
                    "ontology_id": ontology_id,
                    "name": ontology.name,
                    "items": items,
                    "total": total
                }
                if total != 0:
                    virtual_nodes.append(virtual_node)

            # 5. 添加虚拟节点到结果
            result["virtualNodes"] = virtual_nodes

            return result

        except SQLAlchemyError as e:
            raise ValueError(f"数据库查询错误: {str(e)}")
        except Exception as e:
            raise ValueError(f"获取实体详情失败: {str(e)}")

    @staticmethod
    def get_related_ontology_ids(entity_id: int) -> List[int]:
        """
        获取与实体相关的所有本体ID
        """
        # 查询所有相关关系实例
        relations = RelationInstance.query.filter(
            or_(
                RelationInstance.head_entity == entity_id,
                RelationInstance.tail_entity == entity_id
            )
        ).all()

        # 收集所有相关本体ID
        ontology_ids = set()

        for rel in relations:
            # 确定另一个实体（非当前实体）
            other_entity_id = rel.tail_entity if rel.head_entity == entity_id else rel.head_entity

            # 获取另一个实体的本体ID
            other_entity = Entity.query.get(other_entity_id)
            if other_entity and other_entity.concept:
                ontology_ids.add(other_entity.concept.ontology_id)

        return list(ontology_ids)

    @staticmethod
    def get_virtual_node_items(
            entity_id: int,
            ontology_id: int,
            page: int = 1,
            page_size: int = 5,
            relation_name_filter: str = None
    ) -> Tuple[List[Dict], int]:
        """
        获取指定本体下的虚拟节点项（分页）

        返回:
            (items, total_count)
        """
        try:
            # 1. 获取目标本体中的所有概念
            target_concepts = Concept.query.filter(
                Concept.ontology_id == ontology_id
            ).all()

            if not target_concepts:
                return [], 0

            target_concept_ids = [c.id for c in target_concepts]

            # 2. 构建核心查询
            query = RelationInstance.query.filter(
                or_(
                    RelationInstance.head_entity == entity_id,
                    RelationInstance.tail_entity == entity_id
                )
            ).join(
                Entity,
                or_(
                    RelationInstance.head_entity == Entity.id,
                    RelationInstance.tail_entity == Entity.id
                )
            ).filter(
                Entity.id != entity_id,
                Entity.concept_id.in_(target_concept_ids)
            )
            
            # 添加关系名称筛选条件
            if relation_name_filter:
                query = query.join(
                    Relation_Type,
                    RelationInstance.relationType == Relation_Type.id
                ).filter(
                    Relation_Type.name.contains(relation_name_filter)
                )

            # 3. 获取总数
            total_count = query.count()

            # 4. 应用分页
            offset = (page - 1) * page_size
            relations = query.offset(offset).limit(page_size).all()

            # 5. 构建项列表
            items = []
            for rel in relations:
                # 获取关系类型信息
                relation_type = Relation_Type.query.get(rel.relationType) if rel.relationType else None

                # 确定头尾实体
                head_entity = Entity.query.get(rel.head_entity)
                tail_entity = Entity.query.get(rel.tail_entity)

                # 构建项
                item = {
                    "relationType": rel.relationType,
                    "relation_name": relation_type.name if relation_type else "",
                    "name": rel.name,
                    "content": "",  # 数据库字段已删除，用空字符串保持前端兼容
                    "head_entity": rel.head_entity,
                    "head_entity_name": head_entity.name if head_entity else "",
                    "tail_entity": rel.tail_entity,
                    "tail_entity_name": tail_entity.name if tail_entity else ""
                }
                items.append(item)

            return items, total_count

        except SQLAlchemyError as e:
            raise ValueError(f"数据库查询错误: {str(e)}")
        except Exception as e:
            raise ValueError(f"获取虚拟节点项失败: {str(e)}")



    @staticmethod
    def create_entity(data):
        """
        创建新实体（自动生成ID并检查图谱/概念存在性）
        """
        try:
            # 校验必要字段
            required_fields = ['graph_id', 'concept_id', 'name']
            for field in required_fields:
                if field not in data:
                    raise ValueError(f"创建实体需要提供'{field}'字段")

            # 清理输入
            concept_id = data['concept_id']
            name = data.get('name', '').strip()
            content = data.get('content', '').strip()
            properties = data.get('properties', [])


            # 验证概念存在
            concept = Concept.query.get(concept_id)
            if not concept:
                raise ValueError(f"概念ID '{concept_id}' 不存在")

            # 验证名称唯一性（同一图谱和概念下）
            existing_entity = Entity.query.filter(
                and_(
                    Entity.concept_id == concept_id,
                    Entity.name == name
                )
            ).first()

            if existing_entity:
                raise ValueError(
                    f"实体名称 '{name}' 在此图谱和概念组合下已存在"
                )


            # 创建实体对象
            entity = Entity(
                concept_id=concept_id,
                name=name,
                content=content,
                properties=properties
            )

            # 保存到数据库
            db.session.add(entity)
            db.session.commit()

            return entity

        except ValueError as ve:
            raise ve
        except IntegrityError as ie:
            db.session.rollback()
            # 处理唯一性约束错误
            if "duplicate key" in str(ie).lower():
                raise ValueError("实体名称冲突")
            raise ValueError(f"创建实体失败: {str(ie)}")
        except SQLAlchemyError as e:
            db.session.rollback()
            raise ValueError(f"创建实体失败: {str(e)}")
        except Exception as e:
            db.session.rollback()
            raise ValueError(f"系统异常: {str(e)}")

    @staticmethod
    def update_entity(entity_id, data):
        """
        更新实体信息
        - 名称更新：不允许修改为已存在的其他实体名称
        - 属性更新：将提供的属性与现有属性合并
        """
        try:
            # 获取现有实体
            entity = Entity.query.get(entity_id)
            if not entity:
                raise ValueError(f"实体ID '{entity_id}' 不存在")

            # 提取可更新字段
            updated_fields = {}
            if 'name' in data:
                new_name = data['name'].strip()
                updated_fields['name'] = new_name

                # 检查新名称是否已被其他实体使用
                if new_name != entity.name:  # 名称有变化
                    existing_entity = Entity.query.filter(
                        and_(
                            Entity.graph_id == entity.graph_id,
                            Entity.concept_id == entity.concept_id,
                            Entity.name == new_name
                        )
                    ).first()

                    if existing_entity:
                        raise ValueError(
                            f"实体名称 '{new_name}' 在此图谱和概念组合下已被使用"
                        )

            if 'content' in data:
                updated_fields['content'] = data['content'].strip()

            if 'properties' in data:
                # 获取用户提交的新属性列表
                new_properties = data['properties']

                # 创建以name为键的新属性映射（忽略无name的属性）
                new_prop_map = {}
                for prop in new_properties:
                    prop_name = prop.get('name')
                    if prop_name:
                        new_prop_map[prop_name] = prop

                # 初始化合并后的属性列表（深拷贝原有属性）
                merged_properties = []

                # 处理原有属性：合并而非替换
                if entity.properties:
                    for existing_prop in entity.properties:
                        prop_name = existing_prop.get('name')
                        prop_copy = existing_prop.copy()  # 深拷贝避免修改原属性

                        # 如果新属性中有同名属性，合并字段
                        if prop_name and prop_name in new_prop_map:
                            # 遍历新属性中的每个字段
                            for key, value in new_prop_map[prop_name].items():
                                # 只更新非"name"的字段
                                if key != 'name':
                                    prop_copy[key] = value

                            # 从map中移除以避免重复添加
                            del new_prop_map[prop_name]

                        # 添加到合并列表
                        merged_properties.append(prop_copy)

                # 添加新属性中没有同名的属性
                for new_prop in new_properties:
                    prop_name = new_prop.get('name')

                    # 只添加未被处理的属性
                    if prop_name and prop_name in new_prop_map:
                        merged_properties.append(new_prop.copy())

                # 将合并后的属性列表放入更新字段
                updated_fields['properties'] = merged_properties

            # 应用更新
            for key, value in updated_fields.items():
                setattr(entity, key, value)



            db.session.commit()
            return entity

        except ValueError as ve:
            raise ve
        except IntegrityError as ie:
            db.session.rollback()
            if "duplicate key" in str(ie).lower():
                raise ValueError("实体名称冲突")
            raise ValueError(f"更新实体失败: {str(ie)}")
        except SQLAlchemyError as e:
            db.session.rollback()
            raise ValueError(f"更新实体失败: {str(e)}")

    @staticmethod
    def delete_entity(entity_id):
        """
        删除实体及所有关联关系
        """
        try:
            # 获取实体
            entity = Entity.query.get(entity_id)
            if not entity:
                raise ValueError(f"实体ID '{entity_id}' 不存在")

            # 记录实体名称用于返回消息
            entity_name = entity.name


            db.session.delete(entity)
            db.session.commit()

            return {
                "message": f"实体 '{entity_name}' 已成功删除"
            }

        except ValueError as ve:
            raise ve
        except SQLAlchemyError as e:
            db.session.rollback()
            raise ValueError(f"删除实体失败: {str(e)}")