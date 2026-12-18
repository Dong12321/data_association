from datetime import datetime
import uuid
from ..models  import (
    Ontology, Attribute, Concept, Relation_Type,
    ConceptAttribute, Entity
)
from app.extensions import db
from sqlalchemy import or_, and_
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import func
from flask import current_app  # 添加这个导入
import re


class OntologyService:
    """本体服务类，处理本体相关业务逻辑"""
    @staticmethod
    def search_ontologies(keyword=None):
        """搜索本体（支持全局搜索）- 返回查询对象以支持分页"""
        try:
            # 初始化查询
            query = Ontology.query

            # 应用全局搜索
            if keyword:
                # 转义特殊字符，防止SQL注入
                escaped_keyword = re.escape(keyword)

                # 获取所有文本类型字段（只包括当前模型存在的字段）
                text_columns = []
                for column in Ontology.__table__.columns:
                    if column.primary_key:
                        continue
                    if isinstance(column.type, (db.String, db.Text)):
                        # 只处理存在的字段
                        if hasattr(Ontology, column.name):
                            text_columns.append(column)

                # 构建搜索条件
                search_conditions = [
                    column.ilike(f'%{escaped_keyword}%')
                    for column in text_columns
                ]

                # 应用搜索条件
                if search_conditions:
                    query = query.filter(or_(*search_conditions))

            # 返回查询对象而不是执行查询，以便调用方可以进行分页处理
            return query.order_by(Ontology.id.desc())

        except SQLAlchemyError as e:
            raise ValueError(f"数据库查询错误: {str(e)}")
        except Exception as e:
            raise ValueError(f"搜索本体失败: {str(e)}")

    @staticmethod
    def _build_mapping_rules(ontology_id):
        """
        构建映射规则字典（从本体中提取概念、关系、属性）
        返回格式：
        {
            "concepts": [概念列表],
            "relations": [关系列表]
        }
        """
        try:
            # 验证本体是否存在
            ontology = Ontology.query.get(ontology_id)
            if not ontology:
                raise ValueError(f"本体ID '{ontology_id}' 不存在")

            # 获取所有可用属性并转换为精简格式 - 属性现在作为独立实体存在
            attributes = Attribute.query.all()
            attributes_map = {attr.id: {
                "name": attr.name,
                "unit": attr.unit,
                "description": attr.description
            } for attr in attributes}

            # 获取所有概念并构建精简格式（包含属性的精简信息）
            concepts = Concept.query.filter_by(ontology_id=ontology_id).all()
            concepts_data = []
            for concept in concepts:
                # 获取概念关联的属性（精简格式）
                concept_attributes = []
                for ca in concept.concept_attributes:
                    if ca.attribute_id in attributes_map:
                        concept_attributes.append(attributes_map[ca.attribute_id])

                concepts_data.append({
                    "name": concept.name,
                    "description": concept.description,
                    "attributes": concept_attributes
                })

            # 获取所有关系并构建精简格式（包含属性的精简信息）
            relations = Relation.query.all()
            relations_data = []
            for relation in relations:
                relations_data.append({
                    "name": relation.name,
                    "description": relation.description
                })

            return {
                "concepts": concepts_data,
                "relations": relations_data
            }

        except SQLAlchemyError as e:
            raise ValueError(f"构建映射规则失败: {str(e)}")
        except Exception as e:
            raise ValueError(f"提取本体信息失败: {str(e)}")

    @staticmethod
    def _build_ontology_tree(ontologies):
        """
        将本体列表转换为层次结构树
        参数:
            ontologies: 本体模型实例或字典列表
        返回:
            本体树结构的字典列表
        """
        if not ontologies:
            return []

        # 创建ID到本体字典的映射
        ontology_map = {}
        root_nodes = []

        # 第一遍遍历：初始化映射和根节点
        for ontology in ontologies:
            # 直接使用字典形式（无需重复转换）
            ontology_dict = ontology
            ontology_dict['children'] = []  # 初始化children属性

            # 使用字典键访问ID和父ID
            ontology_id = ontology_dict['id']
            ontology_map[ontology_id] = ontology_dict

            # 预筛选根节点
            parent_id = ontology_dict.get('parent_id')
            if not parent_id or parent_id == 0:
                root_nodes.append(ontology_dict)

        # 第二遍遍历：建立父子关系
        for ontology_id, ontology_dict in ontology_map.items():
            parent_id = ontology_dict.get('parent_id')

            # 跳过根节点
            if parent_id and parent_id != 0:
                # 检查父节点是否存在
                parent_node = ontology_map.get(parent_id)
                if parent_node:
                    parent_node['children'].append(ontology_dict)
                else:
                    # 处理孤岛节点（添加到根节点）
                    root_nodes.append(ontology_dict)

        return root_nodes

    @staticmethod
    def _build_concepts(ontology_id):
        """ [概念列表]"""
        try:
            # 验证本体是否存在
            ontology = Ontology.query.get(ontology_id)
            if not ontology:
                raise ValueError(f"本体ID '{ontology_id}' 不存在")

            # 1. 查询每个概念的实体计数（单个SQL查询）
            concept_counts = db.session.query(
                Entity.concept_id,
                func.count(Entity.id).label('entity_count')
            ).group_by(Entity.concept_id).subquery()

            # 2. 获取所有概念及其实体计数
            concepts = db.session.query(
                Concept,
                func.coalesce(concept_counts.c.entity_count, 0).label('count')
            ).outerjoin(
                concept_counts, Concept.id == concept_counts.c.concept_id
            ).filter(
                Concept.ontology_id == ontology_id
            ).all()

            # 3. 构建概念数据 - 使用统一的name字段，不再处理中英文名称拼接
            concepts_data = []
            for concept, count in concepts:
                # 转换为整数并检查是否大于0
                entity_count = int(count)
                if entity_count > 0:  # 添加条件：仅当 count 大于 0 时才添加
                    concepts_data.append({
                        "concept_id": concept.id,
                        "name": concept.name,  # 使用统一的name字段
                        "count": entity_count
                    })

            return {
                "concepts": concepts_data
            }

        except SQLAlchemyError as e:
            raise ValueError(f"构建映射规则失败: {str(e)}")
        except Exception as e:
            raise ValueError(f"提取本体信息失败: {str(e)}")

    @staticmethod
    def get_ontology_tree():
        """获取本体的层次结构树（支持多级嵌套）"""
        try:
            all_ontology = Ontology.query.all()
            ontology_dicts = []

            for ontology in all_ontology:
                # 构建本体基础信息
                ontology_dict = ontology.to_dict()

                # 添加概念信息
                try:
                    concepts_data = OntologyService._build_concepts(ontology.id)
                    ontology_dict["concepts"] = concepts_data.get("concepts", [])
                except Exception:
                    ontology_dict["concepts"] = []

                ontology_dicts.append(ontology_dict)

            # 直接使用这些字典构建树结构
            tree = OntologyService._build_ontology_tree(ontology_dicts)

            return tree
        except SQLAlchemyError as e:
            raise ValueError(f"构建本体树失败（数据库错误）: {str(e)}")
        except Exception as e:
            raise ValueError(f"获取本体树失败: {str(e)}")

    @staticmethod
    def get_ontology_by_id(ontology_id):
        """
        根据ID获取单个本体详情（仅基础信息，不含映射规则）
        """
        try:
            # 验证输入参数
            if not ontology_id or not str(ontology_id).strip():
                raise ValueError("本体ID不能为空")

            try:
                ontology_id = int(ontology_id)  # 确保是整数
            except (ValueError, TypeError):
                raise ValueError("本体ID必须是有效的整数")

            # 直接查询数据库
            ontology = Ontology.query.get(ontology_id)

            # 检查是否存在
            if not ontology:
                return None

            # 获取基础信息 - 仅返回基础字段
            result = ontology.to_dict()

            return result

        except ValueError as ve:
            raise ve  # 参数验证错误直接抛出
        except SQLAlchemyError as e:
            raise ValueError(f"数据库查询错误: {str(e)}")
        except Exception as e:
            raise ValueError(f"获取本体模型失败: {str(e)}")

    @staticmethod
    def create_ontology(data):
        """创建本体模型（使用统一name字段，支持唯一性验证）"""
        try:
            # 校验必要字段
            if 'name' not in data or not data['name'] or not data['name'].strip():
                raise ValueError("本体名称不能为空")

            name = data['name'].strip()
            description = data.get('description', '').strip()

            # 检查是否已存在同名本体（名称相同即视为存在）
            existing_ontology = Ontology.query.filter(
                Ontology.name == name
            ).first()

            if existing_ontology:
                raise ValueError(f"本体名称 '{name}' 已被使用（本体ID：{existing_ontology.id}）")

            # 创建本体对象
            ontology = Ontology(
                name=name,
                description=description
            )

            db.session.add(ontology)
            db.session.commit()

            # 只返回创建成功需要的基础信息
            return {
                "id": ontology.id,
                "name": ontology.name,
                "description": ontology.description,
                "create_time": ontology.create_time.strftime('%Y-%m-%d %H:%M:%S'),
                "update_time": ontology.update_time.strftime('%Y-%m-%d %H:%M:%S')
            }

        except ValueError as ve:
            db.session.rollback()
            raise ve
        except SQLAlchemyError as e:
            db.session.rollback()
            raise ValueError(f"创建本体失败: {str(e)}")
        except Exception as e:
            db.session.rollback()
            raise ValueError(f"系统异常: {str(e)}")


    def update_ontology(ontology_id, data):
        """更新本体元数据（使用统一name字段支持name/description更新）"""
        try:
            # 参数验证
            if not str(ontology_id).strip():
                raise ValueError("本体ID不能为空")

            try:
                ontology_id_int = int(str(ontology_id).strip())
            except (ValueError, TypeError):
                raise ValueError("本体ID必须是有效的整数")

            # 查询本体确保存在
            ontology = Ontology.query.get(ontology_id_int)
            if not ontology:
                raise ValueError(f"本体ID {ontology_id} 不存在")

            # 移除父ID相关逻辑（父ID字段已删除）

            # 处理可选字段更新
            updated_fields = []

            # 更新名称（如果提供）
            if 'name' in data and data['name'] is not None:
                new_name = data['name'].strip()

                # 校验新名称是否有效
                if not new_name:
                    raise ValueError("本体名称不能为空")

                # 检查名称是否已存在（除当前记录外）
                existing = Ontology.query.filter(
                    and_(
                        Ontology.name == new_name,
                        Ontology.id != ontology_id_int
                    )
                ).first()

                if existing:
                    raise ValueError(f"本体名称 '{new_name}' 已被其他本体使用")

                # 更新名称
                old_name = ontology.name
                ontology.name = new_name
                updated_fields.append(f"name: '{old_name}' -> '{new_name}'")

            # 更新描述（如果提供）
            if 'description' in data and data['description'] is not None:
                new_description = data['description'].strip()
                old_description = ontology.description or ""
                ontology.description = new_description
                if old_description != new_description:
                    updated_fields.append(f"description: '{old_description}' -> '{new_description}'")

            # 如果没有要更新的字段
            if not updated_fields:
                raise ValueError("没有提供要更新的字段")

            db.session.commit()

            # 返回精简的更新结果
            return {
                "id": ontology.id,
                "name": ontology.name,
                "description": ontology.description,
                "create_time": ontology.create_time.strftime('%Y-%m-%d %H:%M:%S'),
                "update_time": ontology.update_time.strftime('%Y-%m-%d %H:%M:%S')
            }

        except ValueError as ve:
            # 业务逻辑异常直接抛出
            raise ve
        except SQLAlchemyError as e:
            db.session.rollback()
            raise ValueError(f"更新本体失败: {str(e)}")


    @staticmethod
    def delete_ontology(ontology_id):
        """删除本体及关联数据（仅删除本体及概念，保留公共属性和关系）"""
        try:
            # 参数验证
            if not str(ontology_id).strip():
                raise ValueError("本体ID不能为空")

            try:
                ontology_id_int = int(str(ontology_id).strip())
            except (ValueError, TypeError):
                raise ValueError("本体ID必须是有效的整数")

            # 查询本体确保存在
            ontology = Ontology.query.get(ontology_id_int)
            if not ontology:
                raise ValueError(f"本体ID {ontology_id} 不存在")

            # 验证删除安全性：统计将被删除的关联数据
            concept_count = Concept.query.filter_by(ontology_id=ontology_id_int).count()
            if concept_count == 0:
                current_app.logger.info(f"本体 {ontology_id} 下无概念，执行安全删除")
            else:
                current_app.logger.info(f"本体 {ontology_id} 下有 {concept_count} 个概念将被删除")

            # 执行删除操作
            # 注意：由于cascade='all, delete-orphan'配置，以下操作会自动处理：
            # 1. ads_concept_attribute表中与该本体概念关联的记录
            # 2. ads_concept表中归属该本体的所有概念
            # 3. 最后删除ads_ontology中的本体记录
            db.session.delete(ontology)
            db.session.commit()

            return None  # 成功删除，返回None（前端期望data为null）

        except ValueError as ve:
            db.session.rollback()
            raise ve
        except SQLAlchemyError as e:
            db.session.rollback()
            raise ValueError(f"删除本体失败: {str(e)}")
        except Exception as e:
            db.session.rollback()
            raise ValueError(f"系统异常: {str(e)}")


