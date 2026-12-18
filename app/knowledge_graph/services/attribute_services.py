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

class AttributeService:
    """属性服务类，处理属性相关业务逻辑"""

    @staticmethod
    def search_attributes(ontology_id=None, keyword=None):
        """搜索属性（支持按关键词搜索，属性为独立实体）"""
        try:
            query = Attribute.query

            # 注意：属性当前为独立实体，不再与特定本体绑定
            # 按关键词搜索属性名称、单位和描述 - 使用统一的name字段
            if keyword:
                escaped_keyword = re.escape(keyword)
                text_columns = [Attribute.name, Attribute.unit, Attribute.description]  # 使用统一name字段
                search_conditions = [col.ilike(f'%{escaped_keyword}%') for col in text_columns]
                query = query.filter(or_(*search_conditions))

            return query

        except Exception as e:
            raise ValueError(f"搜索属性失败: {str(e)}")

    @staticmethod
    def create_attribute(data):
        """创建新属性（属性为独立实体，使用统一name字段）"""
        try:
            # 参数验证和清理
            name = data.get('name', '').strip()
            unit = data.get('unit', '').strip()
            description = data.get('description', '').strip()

            # 必填字段验证
            if not name:
                raise ValueError("属性名称不能为空")
            if not unit:
                raise ValueError("属性单位不能为空")

            # 检查是否已存在相同属性（名称+单位组合视为重复）
            existing_attribute = Attribute.query.filter(
                and_(
                    Attribute.name == name,
                    Attribute.unit == unit
                )
            ).first()

            if existing_attribute:
                raise ValueError(
                    f"无法创建属性：属性 '{name}/{unit}' 已存在（属性ID：{existing_attribute.id}）"
                )

            # 创建属性对象（独立实体，无本体关联）
            attribute = Attribute(
                name=name,
                unit=unit,
                description=description
            )

            db.session.add(attribute)
            db.session.commit()

            # 返回创建成功的精简信息
            return {
                "id": attribute.id,
                "name": attribute.name,
                "unit": attribute.unit,
                "create_time": attribute.create_time.strftime('%Y-%m-%d %H:%M:%S'),
                "update_time": attribute.update_time.strftime('%Y-%m-%d %H:%M:%S')
            }

        except ValueError as ve:
            raise ve
        except SQLAlchemyError as e:
            db.session.rollback()
            raise ValueError(f"创建属性失败: {str(e)}")
        except Exception as e:
            db.session.rollback()
            raise ValueError(f"系统异常: {str(e)}")

    @staticmethod
    def update_attribute(attribute_id, data):
        """更新属性（属性为独立实体，使用统一name字段）"""
        try:
            # 参数验证
            if not str(attribute_id).strip():
                raise ValueError("属性ID不能为空")

            try:
                attribute_id_int = int(str(attribute_id).strip())
            except (ValueError, TypeError):
                raise ValueError("属性ID必须是有效的整数")

            # 查询属性确保存在
            attribute = Attribute.query.get(attribute_id_int)
            if not attribute:
                raise ValueError(f"属性ID {attribute_id} 不存在")

            # 处理可选字段更新
            updated_fields = []

            # 更新名称（如果提供）
            if 'name' in data and data['name'] is not None:
                new_name = data['name'].strip()

                # 校验新名称是否有效
                if not new_name:
                    raise ValueError("属性名称不能为空")

                # 更新名称
                old_name = attribute.name
                attribute.name = new_name
                updated_fields.append(f"name: '{old_name}' -> '{new_name}'")

            # 更新单位（如果提供）
            if 'unit' in data and data['unit'] is not None:
                new_unit = data['unit'].strip()
                if not new_unit:
                    raise ValueError("属性单位不能为空")

                # 检查名称+单位组合的唯一性
                existing = Attribute.query.filter(
                    and_(
                        Attribute.name == attribute.name,
                        Attribute.unit == new_unit,
                        Attribute.id != attribute_id_int
                    )
                ).first()

                if existing:
                    raise ValueError(f"属性 '{attribute.name}/{new_unit}' 已被其他属性使用")

                # 更新单位
                old_unit = attribute.unit
                attribute.unit = new_unit
                updated_fields.append(f"unit: '{old_unit}' -> '{new_unit}'")

            # 更新描述（如果提供）
            if 'description' in data and data['description'] is not None:
                new_description = data['description'].strip()
                old_description = attribute.description or ""
                attribute.description = new_description
                if old_description != new_description:
                    updated_fields.append(f"description: '{old_description}' -> '{new_description}'")

            # 如果没有要更新的字段
            if not updated_fields:
                raise ValueError("没有提供要更新的字段")

            db.session.commit()

            # 返回更新的属性信息
            return {
                "id": attribute.id,
                "name": attribute.name,
                "unit": attribute.unit,
                "description": attribute.description,
                "create_time": attribute.create_time.strftime('%Y-%m-%d %H:%M:%S'),
                "update_time": attribute.update_time.strftime('%Y-%m-%d %H:%M:%S')
            }

        except ValueError as ve:
            raise ve
        except SQLAlchemyError as e:
            db.session.rollback()
            raise ValueError(f"更新属性失败: {str(e)}")
        except Exception as e:
            db.session.rollback()
            raise ValueError(f"系统异常: {str(e)}")

    @staticmethod
    def delete_attribute(attribute_id):
        """删除属性（独立实体，级联自动处理关联关系）"""
        try:
            # 参数验证
            if not str(attribute_id).strip():
                raise ValueError("属性ID不能为空")

            try:
                attribute_id_int = int(str(attribute_id).strip())
            except (ValueError, TypeError):
                raise ValueError("属性ID必须是有效的整数")

            # 查询属性确保存在
            attribute = Attribute.query.get(attribute_id_int)
            if not attribute:
                raise ValueError(f"属性ID {attribute_id} 不存在")

            # 删除属性（级联删除会自动处理ConceptAttribute关联）
            db.session.delete(attribute)
            db.session.commit()

            # 成功删除，无特定返回值（前端期望data为null）
            return None

        except ValueError as ve:
            db.session.rollback()
            raise ve
        except Exception as e:
            db.session.rollback()
            raise ValueError(f"删除属性失败: {str(e)}")

