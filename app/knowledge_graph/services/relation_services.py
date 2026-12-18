from datetime import datetime
from ..models import Relation_Type
from app.extensions import db
from sqlalchemy import or_
from sqlalchemy.exc import SQLAlchemyError
import re

class RelationService:
    """关系类型服务类，处理关系类型相关业务逻辑"""

    @staticmethod
    def search_relations(keyword=None):
        """
        搜索关系类型（支持关键词搜索）
        """
        try:
            # 初始化查询
            query = Relation_Type.query

            # 按关键词搜索
            if keyword:
                # 清理关键词前后空格
                keyword = keyword.strip()
                if keyword:  # 非空关键词才过滤
                    escaped_keyword = re.escape(keyword)

                    # 构建搜索条件（仅搜索name字段）
                    search_conditions = or_(
                        Relation_Type.name.ilike(f'%{escaped_keyword}%')
                    )
                    query = query.filter(search_conditions)

            return query

        except SQLAlchemyError as e:
            raise ValueError(f"数据库查询错误: {str(e)}")
        except Exception as e:
            raise ValueError(f"搜索关系类型失败: {str(e)}")

    @staticmethod
    def get_relation_by_id(relation_id):
        """
        根据ID获取单个关系类型
        """
        try:
            # 参数验证
            if not str(relation_id).strip():
                raise ValueError("关系ID不能为空")

            # 处理 rel_ 前缀，提取纯数字ID
            relation_id_str = str(relation_id).strip()
            if relation_id_str.startswith('rel_'):
                relation_id_str = relation_id_str[4:]  # 移除 'rel_' 前缀

            # 尝试转换为整数验证格式
            try:
                relation_id_int = int(relation_id_str)
            except (ValueError, TypeError):
                raise ValueError("关系ID必须是有效的整数")

            # 直接查询数据库
            relation = Relation_Type.query.get(relation_id_int)
            if not relation:
                return None

            return relation.to_dict()

        except ValueError as ve:
            raise ve
        except SQLAlchemyError as e:
            raise ValueError(f"数据库查询错误: {str(e)}")
        except Exception as e:
            raise ValueError(f"获取关系类型失败: {str(e)}")

    @staticmethod
    def get_relation_options():
        """
        获取关系类型下拉框选项
        """
        try:
            # 只查询必要的字段
            relations = db.session.query(
                Relation_Type.id,
                Relation_Type.name
            ).all()

            # 转换为前端需要的格式
            options = [{
                "id": str(r.id),
                "name": r.name
            } for r in relations]

            return {"options": options}

        except SQLAlchemyError as e:
            raise ValueError(f"数据库查询错误: {str(e)}")
        except Exception as e:
            raise ValueError(f"获取关系类型选项失败: {str(e)}")

    @staticmethod
    def create_relation(data):
        """
        创建新关系类型
        """
        try:
            # 校验必要字段
            required_fields = ['name']
            for field in required_fields:
                if field not in data:
                    raise ValueError(f"创建关系类型需要提供'{field}'字段")

            # 清理输入
            name = data['name'].strip()
            description = data.get('description', '').strip()

            # 基本验证
            if not name:
                raise ValueError("关系类型名称不能为空")

            # 检查名称唯一性
            existing_relation = Relation_Type.query.filter(
                Relation_Type.name == name
            ).first()

            if existing_relation:
                raise ValueError(f"关系类型名称 '{name}' 已存在")

            # 创建关系类型对象
            relation = Relation_Type(
                name=name,
                description=description
            )

            # 保存到数据库
            db.session.add(relation)
            db.session.commit()

            return relation.to_dict()

        except ValueError as ve:
            # 业务逻辑异常直接抛出
            raise ve
        except SQLAlchemyError as e:
            db.session.rollback()
            raise ValueError(f"创建关系类型失败: {str(e)}")
        except Exception as e:
            db.session.rollback()
            raise ValueError(f"系统异常: {str(e)}")

    @staticmethod
    def update_relation(relation_id, data):
        """
        更新关系类型信息（仅支持更新描述）
        """
        try:
            # 参数验证
            if not str(relation_id).strip():
                raise ValueError("关系类型ID不能为空")

            try:
                relation_id_int = int(str(relation_id).strip())
            except (ValueError, TypeError):
                raise ValueError("关系类型ID必须是有效的整数")

            # 获取现有关系类型
            relation = Relation_Type.query.get(relation_id_int)
            if not relation:
                raise ValueError(f"关系类型ID '{relation_id}' 不存在")

            # 提取可更新字段
            updated_fields = {}
            if 'name' in data:
                updated_fields['name'] = data['name'].strip()
            if 'description' in data:
                updated_fields['description'] = data['description'].strip()

            # 验证名称唯一性（排除自身）
            if 'name' in updated_fields:
                new_name = updated_fields['name']
                if not new_name:
                    raise ValueError("关系类型名称不能为空")

                existing_relation = Relation_Type.query.filter(
                    Relation_Type.name == new_name,
                    Relation_Type.id != relation_id_int
                ).first()

                if existing_relation:
                    raise ValueError(f"关系类型名称 '{new_name}' 已被使用")

            # 应用更新
            for key, value in updated_fields.items():
                setattr(relation, key, value)

            db.session.commit()
            return relation.to_dict()

        except ValueError as ve:
            raise ve
        except SQLAlchemyError as e:
            db.session.rollback()
            raise ValueError(f"更新关系类型失败: {str(e)}")

    @staticmethod
    def delete_relation(relation_id):
        """
        删除关系类型
        """
        try:
            # 参数验证
            if not str(relation_id).strip():
                raise ValueError("关系类型ID不能为空")

            try:
                relation_id_int = int(str(relation_id).strip())
            except (ValueError, TypeError):
                raise ValueError("关系类型ID必须是有效的整数")

            # 获取关系类型
            relation = Relation_Type.query.get(relation_id_int)
            if not relation:
                raise ValueError(f"关系类型ID '{relation_id}' 不存在")

            # 删除关系类型
            db.session.delete(relation)
            db.session.commit()

            # 返回删除成功消息
            return {
                "message": f"关系类型 '{relation.name}' 已成功删除"
            }

        except ValueError as ve:
            raise ve
        except SQLAlchemyError as e:
            db.session.rollback()
            raise ValueError(f"删除关系类型失败: {str(e)}")
        except Exception as e:
            db.session.rollback()
            raise ValueError(f"系统异常: {str(e)}")