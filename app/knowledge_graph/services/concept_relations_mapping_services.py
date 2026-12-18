from app.extensions import db
from sqlalchemy import or_, and_
from sqlalchemy.orm import selectinload
from ..models import (
    ConceptRelationsMapping, ConceptEntityMapping, DataType, Concept, Attribute, Relation_Type
)

class ConceptRelationsMappingService:
    """概念关系映射服务类"""

    @staticmethod
    def search_relation_mappings(head_mapping_id=None, tail_mapping_id=None, relationtype_id=None):
        """
        查询概念关系映射列表，支持多条件过滤，返回SQLAlchemy Query对象

        注意：该函数返回Query对象，调用方需要自行决定使用.all()获取所有数据或.paginate()分页

        Args:
            head_mapping_id: 头部概念属性映射ID
            tail_mapping_id: 尾部概念属性映射ID
            relationtype_id: 关系类型ID

        Returns:
            SQLAlchemy Query 对象
        """
        # 先从ads_concept_relations_mapping获取基础数据
        query = db.session.query(ConceptRelationsMapping).order_by(ConceptRelationsMapping.id.desc())

        # 应用过滤条件 - 数据库存储的是概念ID，需要转换
        if head_mapping_id:
            # 先找到映射ID对应的概念ID
            head_mapping = ConceptEntityMapping.query.get(head_mapping_id)
            if head_mapping:
                query = query.filter(ConceptRelationsMapping.head_concept_attribute_mapping_id == head_mapping.concept_id)

        if tail_mapping_id:
            # 先找到映射ID对应的概念ID
            tail_mapping = ConceptEntityMapping.query.get(tail_mapping_id)
            if tail_mapping:
                query = query.filter(ConceptRelationsMapping.tail_concept_attribute_mapping_id == tail_mapping.concept_id)

        if relationtype_id:
            query = query.filter(ConceptRelationsMapping.relationtype_id == relationtype_id)

        return query

    @staticmethod
    def get_relation_mapping_by_id(mapping_id):
        """
        根据ID获取关系映射详情

        Args:
            mapping_id: 关系映射ID

        Returns:
            关系映射对象或 None
        """
        return ConceptRelationsMapping.query.get(mapping_id)

    @staticmethod
    def create_relation_mapping(data):
        """
        创建概念关系映射

        Args:
            data: 创建数据，字典格式，包含：
                head_concept_attribute_mapping_id: 头部概念属性映射ID
                tail_concept_attribute_mapping_id: 尾部概念属性映射ID
                relationtype_id: 关系类型ID

        Returns:
            创建的 ConceptRelationsMapping 对象

        Raises:
            ValueError: 当关联实体不存在时
        """
        head_mapping_id = data.get('head_concept_attribute_mapping_id')
        tail_mapping_id = data.get('tail_concept_attribute_mapping_id')
        relationtype_id = data.get('relationtype_id')

        # 验证关联实体存在性
        head_mapping = ConceptEntityMapping.query.get(head_mapping_id)
        if not head_mapping:
            raise ValueError(f"头部概念属性映射ID '{head_mapping_id}' 不存在")

        tail_mapping = ConceptEntityMapping.query.get(tail_mapping_id)
        if not tail_mapping:
            raise ValueError(f"尾部概念属性映射ID '{tail_mapping_id}' 不存在")

        relation_type = Relation_Type.query.get(relationtype_id)
        if not relation_type:
            raise ValueError(f"关系类型ID '{relationtype_id}' 不存在")

        # 检查是否已存在相同的映射关系（基于实际的模型字段）
        existing = ConceptRelationsMapping.query.filter_by(
            head_concept_attribute_mapping_id=head_mapping_id,
            tail_concept_attribute_mapping_id=tail_mapping_id,
            relationtype_id=relationtype_id
        ).first()

        if existing:
            raise ValueError(f"相同的概念关系映射已存在")

        # 根据实际模型字段创建映射关系
        # 注意：数据库存储的是概念ID，但接口接收的是概念属性映射ID
        mapping_data = {
            'head_concept_attribute_mapping_id': head_mapping.concept_id,  # 存储概念ID
            'tail_concept_attribute_mapping_id': tail_mapping.concept_id,  # 存储概念ID
            'relationtype_id': relationtype_id
        }

        mapping = ConceptRelationsMapping(**mapping_data)
        db.session.add(mapping)
        db.session.commit()

        return mapping

    @staticmethod
    def delete_relation_mapping(mapping_id):
        """
        删除概念关系映射

        Args:
            mapping_id: 关系映射ID

        Returns:
            dict: 包含删除结果的字典

        Raises:
            ValueError: 当映射不存在时
        """
        mapping = ConceptRelationsMapping.query.get(mapping_id)
        if not mapping:
            raise ValueError(f"关系映射ID '{mapping_id}' 不存在")

        db.session.delete(mapping)
        db.session.commit()

        return {
            "message": f"关系映射删除成功",
            "id": mapping_id
        }

    @staticmethod
    def batch_delete_relation_mappings(mapping_ids):
        """
        批量删除概念关系映射

        Args:
            mapping_ids: 关系映射ID列表

        Returns:
            dict: 包含删除结果的字典，包括成功数量、失败数量和错误信息

        Raises:
            ValueError: 当输入参数无效时
        """
        if not mapping_ids:
            raise ValueError("关系映射ID列表不能为空")

        if not isinstance(mapping_ids, list):
            raise ValueError("关系映射ID必须是列表格式")

        success_count = 0
        failed_count = 0
        errors = []

        # 批量查询存在的映射
        existing_mappings = db.session.query(ConceptRelationsMapping).filter(
            ConceptRelationsMapping.id.in_(mapping_ids)
        ).all()

        # 转换为字典便于快速查找
        existing_dict = {mapping.id: mapping for mapping in existing_mappings}

        # 记录不存在的映射ID
        not_found_ids = set(mapping_ids) - set(existing_dict.keys())
        for mapping_id in not_found_ids:
            errors.append(f"关系映射ID '{mapping_id}' 不存在")
            failed_count += 1

        # 批量删除存在的映射
        if existing_mappings:
            try:
                for mapping in existing_mappings:
                    db.session.delete(mapping)
                db.session.commit()
                success_count = len(existing_mappings)
            except Exception as e:
                db.session.rollback()
                # 如果批量删除失败，尝试逐个删除
                for mapping in existing_mappings:
                    try:
                        db.session.delete(mapping)
                        db.session.commit()
                        success_count += 1
                    except Exception as individual_error:
                        db.session.rollback()
                        errors.append(f"删除关系映射ID '{mapping.id}' 失败: {str(individual_error)}")
                        failed_count += 1

        return {
            "success_count": success_count,
            "failed_count": failed_count,
            "errors": errors
        }

    @staticmethod
    def get_mappings_by_head_mapping(head_mapping_id):
        """
        根据头部概念属性映射ID获取所有关系映射

        Args:
            head_mapping_id: 头部概念属性映射ID

        Returns:
            Query对象列表
        """
        return ConceptRelationsMapping.query.filter_by(head_concept_attribute_mapping_id=head_mapping_id).all()

    @staticmethod
    def get_mappings_by_tail_mapping(tail_mapping_id):
        """
        根据尾部概念属性映射ID获取所有关系映射

        Args:
            tail_mapping_id: 尾部概念属性映射ID

        Returns:
            Query对象列表
        """
        return ConceptRelationsMapping.query.filter_by(tail_concept_attribute_mapping_id=tail_mapping_id).all()

    @staticmethod
    def get_mappings_by_relation_type(relationtype_id):
        """
        根据关系类型ID获取所有关系映射

        Args:
            relationtype_id: 关系类型ID

        Returns:
            Query对象列表
        """
        return ConceptRelationsMapping.query.filter_by(relationtype_id=relationtype_id).all()