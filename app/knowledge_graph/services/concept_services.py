from datetime import datetime
import uuid
from ..models  import (
    Ontology, Attribute, Concept, Relation_Type,
    ConceptAttribute
)
from app.extensions import db
from sqlalchemy import or_, and_
from sqlalchemy.exc import SQLAlchemyError
import re

class ConceptService:
    """概念服务类，处理概念相关业务逻辑"""

    @staticmethod
    def search_concepts(ontology_id=None, format_type=None, keyword=None):
        """搜索概念并构建嵌套树结构（单次查询+内存构建）"""
        try:
            query = Concept.query

            # 按本体过滤
            if ontology_id:
                query = query.filter_by(ontology_id=ontology_id)

            # 按关键词搜索 - 使用统一name字段，不再处理中英文双字段
            if keyword:
                keyword = keyword.strip()
                if not keyword:
                    return []
                escaped_keyword = re.escape(keyword)
                text_columns = [Concept.name, Concept.description]  # 使用统一name字段
                search_conditions = [col.ilike(f'%{escaped_keyword}%') for col in text_columns]
                query = query.filter(or_(*search_conditions))



            if format_type == 'flat':
                all_concepts = query
                return all_concepts
            else:
                all_concepts = query.all()
                return ConceptService._build_concept_tree(all_concepts)

        except Exception as e:
            raise ValueError(f"搜索概念失败: {str(e)}")

    @staticmethod
    def _build_concept_tree(concepts):
        """将概念列表转换为嵌套树结构（内存中构建，无需递归）"""
        if not concepts:
            return []

        # 创建ID到概念对象的映射（加速查找）
        concept_map = {concept.id: concept.to_dict(include_attributes=True) for concept in concepts}
        root_concepts = []
        # 为每个概念添加children字段
        for concept_id in concept_map:
            concept_map[concept_id]["children"] = []

        # 遍历构建父子关系
        for concept_id, concept_dict in concept_map.items():
            parent_id = concept_dict.get("parent_id")
            if parent_id is not None and parent_id != 0:
                # 有父节点，添加到父节点的children中
                parent_dict = concept_map.get(parent_id)
                if parent_dict:  # 父节点存在
                    parent_dict["children"].append(concept_dict)
                else:  # 父节点不存在（孤立节点）
                    root_concepts.append(concept_dict)
            else:
                root_concepts.append(concept_dict)
        return root_concepts

    @staticmethod
    def create_concept(data):
        """创建概念（添加唯一性检查和输入清理）"""
        try:
            # 校验必要字段 - 使用统一name字段，不再处理中英文双字段
            required_fields = ['ontology_id', 'name']  # 调整为新字段结构，移除unit字段
            for field in required_fields:
                if field not in data:
                    raise ValueError(f"缺少必要字段: {field}")

            # 清理输入数据的前后空格
            ontology_id = data['ontology_id']
            name = data['name'].strip()

            if not name:
                raise ValueError("概念名称不能为空")

            # 检查本体是否存在
            ontology = Ontology.query.get(ontology_id)
            if not ontology:
                raise ValueError("关联的本体不存在")

            # 检查是否已存在同名概念（同一本体内）
            existing_concept = Concept.query.filter(
                and_(
                    Concept.ontology_id == ontology_id,
                    Concept.name == name
                )
            ).first()

            if existing_concept:
                raise ValueError(
                    f"无法创建概念：概念名称 '{name}' 在本体 {ontology_id} 中已存在（概念ID：{existing_concept.id}）"
                )

            # 检查父概念是否存在（如果提供）
            parent_id = data.get('parent_id')
            if parent_id:
                parent = Concept.query.get(parent_id)
                if not parent:
                    raise ValueError("父概念不存在")
                if parent.ontology_id != ontology_id:
                    raise ValueError("父概念不属于当前本体")


            # 创建概念对象 - 移除了data_type字段
            concept = Concept(
                ontology_id=ontology_id,
                name=name,
                parent_id=parent_id,
                description=data.get('description', '')
            )

            db.session.add(concept)
            db.session.flush()  # 生成概念ID，但不提交事务

            # 处理属性关联
            attribute_ids = data.get('attributes', [])
            if attribute_ids:
                # 验证所有属性ID是否存在（属性为独立公共资源，不再验证本体归属）
                valid_attribute_ids = set()
                for attr_id in attribute_ids:
                    attribute = Attribute.query.get(attr_id)
                    if not attribute:
                        raise ValueError(f"属性ID '{attr_id}' 不存在")
                    # 不再验证属性所属本体，因为属性现在是公共资源
                    valid_attribute_ids.add(attr_id)

                # 创建关联记录
                for attr_id in valid_attribute_ids:
                    concept_attr = ConceptAttribute(
                        concept_id=concept.id,
                        attribute_id=attr_id
                    )
                    db.session.add(concept_attr)

            db.session.commit()
            # 返回符合API规范的整数ID格式（不带前缀）
            return {
                'id': concept.id,
                'ontology_id': concept.ontology_id,
                'name': concept.name,
                'parent_id': concept.parent_id,
                'description': concept.description,
                'create_time': concept.create_time.strftime('%Y-%m-%d %H:%M:%S'),
                'update_time': concept.update_time.strftime('%Y-%m-%d %H:%M:%S')
            }

        except ValueError as ve:
            raise ve
        except SQLAlchemyError as e:
            db.session.rollback()
            raise ValueError(f"创建概念失败: {str(e)}")
        except Exception as e:
            db.session.rollback()
            raise ValueError(f"系统异常: {str(e)}")

    @staticmethod
    def update_concept(concept_id, data):
        """更新概念（含属性关联的增删同步）"""
        try:
            # 处理 concept_id 字符串格式，提取数字ID
            if isinstance(concept_id, str) and concept_id.startswith('concept_'):
                try:
                    concept_id = int(concept_id.replace('concept_', ''))
                except ValueError:
                    raise ValueError("概念ID格式错误")
            elif isinstance(concept_id, str):
                try:
                    concept_id = int(concept_id)
                except ValueError:
                    raise ValueError("概念ID必须是有效的整数")

            concept = Concept.query.get(concept_id)
            if not concept:
                raise ValueError("概念不存在")

            # 禁止修改的核心字段
            forbidden_fields = ['id', 'ontology_id']
            # 允许更新的基础字段
            allowed_fields = ['name', 'parent_id', 'description']

            # 1. 处理父概念更新
            if 'parent_id' in data:
                new_parent_id = data['parent_id']
                if new_parent_id:
                    # 处理 concept_id 字符串格式，提取数字ID
                    if isinstance(new_parent_id, str) and new_parent_id.startswith('concept_'):
                        try:
                            new_parent_id = int(new_parent_id.replace('concept_', ''))
                        except ValueError:
                            raise ValueError("父概念ID格式错误")

                    parent = Concept.query.get(new_parent_id)
                    if not parent:
                        raise ValueError("给定父概念不存在")
                    if parent.ontology_id != concept.ontology_id:
                        raise ValueError("给定概念不属于当前本体")
                concept.parent_id = new_parent_id

            name = data.get('name', concept.name).strip()
            ontology_id = concept.ontology_id
            # 检查是否已存在相同概念（名称相同视为重复）
            existing_concept = Concept.query.filter(
                and_(
                    Concept.ontology_id == ontology_id,
                    Concept.id != concept.id,
                    Concept.name == name
                )
            ).first()

            if existing_concept:
                raise ValueError(
                    f"无法更新概念：概念 '{name}' 在本体 {ontology_id} 中已存在（概念ID：{existing_concept.id}）"
                )

            # 2. 处理基础字段更新（清理空格）
            for key in allowed_fields:
                if key in data:
                    if key == 'description':
                        setattr(concept, key, data[key])
                    else:
                        setattr(concept, key, data[key].strip() if isinstance(data[key], str) else data[key])

            # 3. 处理属性关联的更新（核心逻辑 - 差异更新与子概念递归同步）
            # 只有当客户端明确传递了attributes参数时才处理属性更新
            if 'attributes' in data:
                new_attribute_ids = data['attributes']  # 新的属性ID列表
                ontology_id = concept.ontology_id  # 概念所属本体（用于校验属性归属）

                # 3.1 验证所有新属性的有效性（属性为独立公共资源，不再验证本体归属）
                invalid_attrs = []
                for attr_id in new_attribute_ids:
                    attribute = Attribute.query.get(attr_id)
                    if not attribute:
                        invalid_attrs.append(attr_id)

                if invalid_attrs:
                    raise ValueError(f"属性ID不存在: {invalid_attrs}")

                # 3.2 获取当前概念的所有下级概念（递归获取所有层级的子概念）
                all_children_ids = ConceptService.get_all_children_concepts(concept.id, ontology_id)

                # 3.3 细粒度的差异更新（替换原有的全量重置逻辑）
                target_concept_ids = [concept.id] + all_children_ids

                for target_concept_id in target_concept_ids:
                    # 计算该概念相对于新属性列表的差异
                    attr_diff = ConceptService.get_concept_attribute_diff(target_concept_id, new_attribute_ids)

                    # 应用差异更新（只增删有变化的属性，保持不变的属性不动）
                    ConceptService.apply_attribute_diff(target_concept_id, attr_diff)




            db.session.commit()

            # 返回包含最新属性的数据，使用整数ID格式（符合API规范）
            result = {
                'id': concept.id,
                'ontology_id': concept.ontology_id,
                'name': concept.name,
                'parent_id': concept.parent_id,
                'description': concept.description,
                'create_time': concept.create_time.strftime('%Y-%m-%d %H:%M:%S'),
                'update_time': concept.update_time.strftime('%Y-%m-%d %H:%M:%S')
            }
            # 包含关联属性ID列表
            if concept.concept_attributes:
                result['attributes'] = [attr.attribute_id for attr in concept.concept_attributes]
            else:
                result['attributes'] = []
            return result

        except ValueError as ve:
            db.session.rollback()  # 异常时回滚所有操作
            raise ve
        except SQLAlchemyError as e:
            db.session.rollback()
            raise ValueError(f"更新概念失败: {str(e)}")
        except Exception as e:
            db.session.rollback()
            raise ValueError(f"系统异常: {str(e)}")

    @staticmethod
    def get_all_children_concepts(concept_id, ontology_id=None):
        """递归获取所有下级概念ID列表（包含所有层级的子概念）"""
        all_children_ids = []

        def find_children_recursively(parent_id):
            """内部递归函数，查找指定父概念的所有子概念"""
            direct_children = Concept.query.filter_by(parent_id=parent_id)
            if ontology_id:
                direct_children = direct_children.filter_by(ontology_id=ontology_id)

            children = direct_children.all()
            for child in children:
                if child.id not in all_children_ids:  # 避免循环引用
                    all_children_ids.append(child.id)
                    find_children_recursively(child.id)  # 递归查找子概念的子概念

        find_children_recursively(concept_id)
        return all_children_ids

    @staticmethod
    def get_concept_attribute_diff(concept_id, new_attribute_ids):
        """获取属性的差异分析（新增、删除、保持不变）"""
        # 获取当前概念的现有属性
        existing_attrs = db.session.query(ConceptAttribute.attribute_id).filter_by(concept_id=concept_id).all()
        existing_attr_ids = {attr.attribute_id for attr in existing_attrs}

        new_attr_ids = set(new_attribute_ids)

        # 计算差异
        to_add = new_attr_ids - existing_attr_ids  # 需要新增的
        to_remove = existing_attr_ids - new_attr_ids  # 需要删除的
        to_keep = existing_attr_ids & new_attr_ids  # 保持不变的

        return {
            'to_add': to_add,
            'to_remove': to_remove,
            'to_keep': to_keep,
            'existing': existing_attr_ids,
            'new': new_attr_ids
        }

    @staticmethod
    def apply_attribute_diff(target_concept_id, attr_diff):
        """应用属性差异到指定概念（细粒度更新）"""
        if not attr_diff['to_add'] and not attr_diff['to_remove']:
            return  # 没有变化，直接返回

        try:
            # 删除需要移除的属性（如果有）
            if attr_diff['to_remove']:
                ConceptAttribute.query.filter(
                    ConceptAttribute.concept_id == target_concept_id,
                    ConceptAttribute.attribute_id.in_(attr_diff['to_remove'])
                ).delete(synchronize_session=False)

            # 添加需要新增的属性（如果有）
            if attr_diff['to_add']:
                for attr_id in attr_diff['to_add']:
                    concept_attr = ConceptAttribute(
                        concept_id=target_concept_id,
                        attribute_id=attr_id
                    )
                    db.session.add(concept_attr)

        except Exception as e:
            raise ValueError(f"应用属性差异失败 (概念ID: {target_concept_id}): {str(e)}")

    @staticmethod
    def delete_concept(concept_id):
        try:
            # 处理 concept_id 字符串格式，提取数字ID
            if isinstance(concept_id, str) and concept_id.startswith('concept_'):
                concept_id_int = int(concept_id.replace('concept_', ''))
            elif isinstance(concept_id, str):
                concept_id_int = int(concept_id)
            else:
                concept_id_int = concept_id

            concept = Concept.query.get(concept_id_int)
            if not concept:
                raise ValueError("概念不存在")

            # 级联删除会自动处理ConceptAttribute和Relation中的引用
            db.session.delete(concept)
            db.session.commit()
            return None  # 返回null以符合API规范

        except SQLAlchemyError as e:
            db.session.rollback()
            raise ValueError(f"删除概念失败: {str(e)}")
        except Exception as e:
            db.session.rollback()
            raise ValueError(f"系统异常: {str(e)}")
