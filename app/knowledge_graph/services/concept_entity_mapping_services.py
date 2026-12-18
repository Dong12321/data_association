from app.extensions import db
from sqlalchemy import or_, and_, text
from sqlalchemy.orm import selectinload
from ..models import (
    ConceptEntityMapping, DataType, Concept, Attribute
)

class ConceptEntityMappingService:
    """概念实体映射服务类"""

    @staticmethod
    def search_mappings(concept_id=None, datatype_id=None, keyword=None):
        """
        查询概念实体映射列表，支持多条件过滤，返回SQLAlchemy Query对象

        注意：该函数返回Query对象，调用方需要自行决定使用.all()获取所有数据或.paginate()分页

        Args:
            concept_id: 概念ID
            datatype_id: 数据类型ID
            keyword: 搜索关键词，会在属性名和列名中搜索

        Returns:
            SQLAlchemy Query 对象
        """
        query = db.session.query(ConceptEntityMapping).options(
            selectinload(ConceptEntityMapping.concept),
            selectinload(ConceptEntityMapping.attribute)
            # 注意：由于datatype_id是varchar而dwd_datatype.id是int，无法使用传统外键关系
        )

        # 应用过滤条件
        if concept_id:
            query = query.filter(ConceptEntityMapping.concept_id == concept_id)

        if datatype_id:
            query = query.filter(ConceptEntityMapping.datatype_id == str(datatype_id))

        if keyword:
            # 在属性名和列名中搜索 - 确保正确加载关联数据
            query = query.join(Attribute, ConceptEntityMapping.attribute_id == Attribute.id)
            query = query.filter(
                or_(
                    Attribute.name.contains(keyword),
                    ConceptEntityMapping.column_name.contains(keyword)
                )
            )

        return query.order_by(ConceptEntityMapping.id.desc())

    @staticmethod
    def get_mapping_by_id(mapping_id):
        """
        根据ID获取映射详情

        Args:
            mapping_id: 映射ID

        Returns:
            ConceptEntityMapping 对象或 None
        """
        return db.session.query(ConceptEntityMapping).options(
            selectinload(ConceptEntityMapping.concept),
            selectinload(ConceptEntityMapping.attribute)
        ).get(mapping_id)

    @staticmethod
    def create_mapping(data):
        """
        创建概念实体映射

        Args:
            data: 创建数据，字典格式，包含：
                concept_id: 概念ID
                attribute_id: 属性ID
                datatype_id: 数据类型ID（支持整数或字符串）
                column_name: 映射列名
                defaultvalue: 默认值（可选）

        Returns:
            创建的 ConceptEntityMapping 对象

        Raises:
            ValueError: 当关联实体不存在时
        """
        concept_id = data.get('concept_id')
        attribute_id = data.get('attribute_id')
        datatype_id = data.get('datatype_id')

        # 验证关联实体存在性
        concept = Concept.query.get(concept_id)
        if not concept:
            raise ValueError(f"概念ID '{concept_id}' 不存在")

        attribute = Attribute.query.get(attribute_id)
        if not attribute:
            raise ValueError(f"属性ID '{attribute_id}' 不存在")

        # 处理datatype_id：支持整数或字符串输入，统一转换为字符串存储
        if isinstance(datatype_id, int):
            datatype_id_str = str(datatype_id)
        elif isinstance(datatype_id, str):
            datatype_id_str = datatype_id
        else:
            raise ValueError(f"数据类型ID '{datatype_id}' 格式无效，必须是整数或字符串")

        # 验证DataType存在性（需要转换为int查询）
        try:
            datatype_id_int = int(datatype_id_str) if datatype_id_str.isdigit() else None
            if datatype_id_int is None:
                raise ValueError(f"数据类型ID '{datatype_id_str}' 格式无效")

            data_type = DataType.query.get(datatype_id_int)
            if not data_type:
                raise ValueError(f"数据类型ID '{datatype_id_str}' 不存在")
        except (ValueError, TypeError):
            raise ValueError(f"数据类型ID '{datatype_id_str}' 格式无效")

        # 使用字符串格式的datatype_id创建映射
        mapping_data = data.copy()
        mapping_data['datatype_id'] = datatype_id_str

        mapping = ConceptEntityMapping(**mapping_data)
        db.session.add(mapping)
        db.session.commit()

        return mapping

    @staticmethod
    def update_mapping(mapping_id, data):
        """
        更新概念实体映射

        Args:
            mapping_id: 映射ID
            data: 更新数据，字典格式

        Returns:
            更新的 ConceptEntityMapping 对象

        Raises:
            ValueError: 当映射不存在或关联实体不存在时
        """
        mapping = ConceptEntityMapping.query.get(mapping_id)
        if not mapping:
            raise ValueError(f"映射ID '{mapping_id}' 不存在")

        # 如果提供了关联ID，验证实体存在性
        if 'concept_id' in data:
            concept = Concept.query.get(data['concept_id'])
            if not concept:
                raise ValueError(f"概念ID '{data['concept_id']}' 不存在")

        if 'attribute_id' in data:
            attribute = Attribute.query.get(data['attribute_id'])
            if not attribute:
                raise ValueError(f"属性ID '{data['attribute_id']}' 不存在")

        if 'datatype_id' in data:
            # 处理datatype_id：支持整数或字符串输入，统一转换为字符串存储
            datatype_id = data['datatype_id']
            if isinstance(datatype_id, int):
                datatype_id_str = str(datatype_id)
            elif isinstance(datatype_id, str):
                datatype_id_str = datatype_id
            else:
                raise ValueError(f"数据类型ID '{datatype_id}' 格式无效，必须是整数或字符串")

            # 验证DataType存在性（需要转换为int查询）
            try:
                datatype_id_int = int(datatype_id_str) if datatype_id_str.isdigit() else None
                if datatype_id_int is None:
                    raise ValueError(f"数据类型ID '{datatype_id_str}' 格式无效")

                data_type = DataType.query.get(datatype_id_int)
                if not data_type:
                    raise ValueError(f"数据类型ID '{datatype_id_str}' 不存在")
            except (ValueError, TypeError):
                raise ValueError(f"数据类型ID '{datatype_id_str}' 格式无效")

            # 更新为字符串格式
            data['datatype_id'] = datatype_id_str

        # 只允许更新指定的字段
        allowed_fields = ['column_name', 'defaultvalue']
        for key, value in data.items():
            if key in allowed_fields:
                setattr(mapping, key, value)

        db.session.commit()
        return mapping

    @staticmethod
    def delete_mapping(mapping_id):
        """
        删除概念实体映射

        Args:
            mapping_id: 映射ID

        Returns:
            dict: 包含删除结果的字典

        Raises:
            ValueError: 当映射不存在时
        """
        mapping = ConceptEntityMapping.query.get(mapping_id)
        if not mapping:
            raise ValueError(f"映射ID '{mapping_id}' 不存在")

        db.session.delete(mapping)
        db.session.commit()

        return {
            "message": f"概念实体映射删除成功",
            "id": mapping_id
        }

    @staticmethod
    def batch_delete_mappings(mapping_ids):
        """
        批量删除概念实体映射

        Args:
            mapping_ids: 映射ID列表

        Returns:
            dict: 包含删除结果的字典，包括成功数量、失败数量和错误信息

        Raises:
            ValueError: 当输入参数无效时
        """
        if not mapping_ids:
            raise ValueError("映射ID列表不能为空")

        if not isinstance(mapping_ids, list):
            raise ValueError("映射ID必须是列表格式")

        success_count = 0
        failed_count = 0
        errors = []

        # 批量查询存在的映射
        existing_mappings = db.session.query(ConceptEntityMapping).filter(
            ConceptEntityMapping.id.in_(mapping_ids)
        ).all()

        # 转换为字典便于快速查找
        existing_dict = {mapping.id: mapping for mapping in existing_mappings}

        # 记录不存在的映射ID
        not_found_ids = set(mapping_ids) - set(existing_dict.keys())
        for mapping_id in not_found_ids:
            errors.append(f"映射ID '{mapping_id}' 不存在")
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
                        errors.append(f"删除映射ID '{mapping.id}' 失败: {str(individual_error)}")
                        failed_count += 1

        return {
            "success_count": success_count,
            "failed_count": failed_count,
            "errors": errors
        }

    @staticmethod
    def get_mappings_by_concept(concept_id):
        """
        根据概念ID获取所有映射

        Args:
            concept_id: 概念ID

        Returns:
            Query对象列表
        """
        return db.session.query(ConceptEntityMapping).filter(
            ConceptEntityMapping.concept_id == concept_id
        ).options(
            selectinload(ConceptEntityMapping.attribute)
            # 注意：由于datatype_id是varchar而dwd_datatype.id是int，无法使用传统外键关系
        ).all()

    @staticmethod
    def get_mappings_by_datatype(datatype_id):
        """
        根据数据类型ID获取所有映射

        Args:
            datatype_id: 数据类型ID

        Returns:
            Query对象列表
        """
        return db.session.query(ConceptEntityMapping).filter(
            ConceptEntityMapping.datatype_id == datatype_id
        ).options(
            selectinload(ConceptEntityMapping.concept),
            selectinload(ConceptEntityMapping.attribute)
        ).all()

    @staticmethod
    def check_duplicate_mapping(concept_id, attribute_id, datatype_id, exclude_id=None):
        """
        检查是否存在重复映射

        Args:
            concept_id: 概念ID
            attribute_id: 属性ID
            datatype_id: 数据类型ID
            exclude_id: 排除的映射ID（更新时用于排除自身）

        Returns:
            bool: 是否存在重复
        """
        query = db.session.query(ConceptEntityMapping).filter(
            and_(
                ConceptEntityMapping.concept_id == concept_id,
                ConceptEntityMapping.attribute_id == attribute_id,
                ConceptEntityMapping.datatype_id == datatype_id
            )
        )

        if exclude_id:
            query = query.filter(ConceptEntityMapping.id != exclude_id)

        return query.first() is not None

    @staticmethod
    def auto_match_fields(concept_id, datatype_id):
        """
        自动关联同名字段和属性，根据字段名和属性名进行智能匹配并创建映射

        Args:
            concept_id: 概念ID
            datatype_id: 数据类型ID

        Returns:
            dict: 包含成功匹配数量的字典

        Raises:
            ValueError: 当概念或数据类型不存在时
        """
        from flask import current_app
        from ..models.ontology import ConceptAttribute  # 导入中间表模型

        # 验证关联实体存在性
        concept = Concept.query.get(concept_id)
        if not concept:
            raise ValueError(f"概念ID '{concept_id}' 不存在")

        # 由于datatype_id是varchar类型，需要转换为int来查询DataType
        try:
            datatype_id_int = int(datatype_id) if str(datatype_id).isdigit() else None
            if datatype_id_int is None:
                raise ValueError(f"数据类型ID '{datatype_id}' 格式无效")

            data_type = DataType.query.get(datatype_id_int)
            if not data_type:
                raise ValueError(f"数据类型ID '{datatype_id}' 不存在")
        except (ValueError, TypeError):
            raise ValueError(f"数据类型ID '{datatype_id}' 格式无效")

        table_name = data_type.table_name
        if not table_name:
            raise ValueError(f"数据类型 '{datatype_id}' 没有关联的表名")

        # 通过ConceptAttribute中间表获取该概念下的所有属性
        concept_attributes = db.session.query(Attribute).join(
            ConceptAttribute,
            Attribute.id == ConceptAttribute.attribute_id
        ).filter(
            ConceptAttribute.concept_id == concept_id
        ).all()

        if not concept_attributes:
            return {"successful_matches": 0}

        # 获取该数据类型对应表的所有列
        try:
            sql = text(f"""
                SELECT COLUMN_NAME
                FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_NAME = '{table_name}'
                AND TABLE_SCHEMA = DATABASE()
                ORDER BY ORDINAL_POSITION
            """)
            result = db.session.execute(sql)
            table_columns = [row[0] for row in result.fetchall()]
        except Exception as e:
            raise ValueError(f"获取表 '{table_name}' 的列信息失败: {str(e)}")

        if not table_columns:
            return {"successful_matches": 0}

        # 获取已绑定的属性ID和列名，避免重复绑定
        existing_mappings = db.session.query(
            ConceptEntityMapping.attribute_id,
            ConceptEntityMapping.column_name
        ).filter(
            ConceptEntityMapping.concept_id == concept_id,
            ConceptEntityMapping.datatype_id == str(datatype_id)
        ).all()

        # 转换为集合便于快速查找
        bound_attributes = {mapping.attribute_id for mapping in existing_mappings}
        bound_columns = {mapping.column_name for mapping in existing_mappings}

        successful_count = 0
        created_mappings = []

        # 遍历概念属性，寻找同名的表字段
        for attribute in concept_attributes:
            # 跳过已绑定的属性
            if attribute.id in bound_attributes:
                continue

            # 寻找同名的列（不区分大小写）
            matching_column = None
            for column in table_columns:
                if column.lower() == attribute.name.lower() and column not in bound_columns:
                    matching_column = column
                    break

            if matching_column:
                # 创建新的映射关系
                try:
                    mapping = ConceptEntityMapping(
                        concept_id=concept_id,
                        attribute_id=attribute.id,
                        datatype_id=str(datatype_id),
                        column_name=matching_column
                    )
                    db.session.add(mapping)
                    created_mappings.append(mapping)
                    successful_count += 1
                except Exception as e:
                    # 如果单个映射创建失败，记录日志但继续处理其他映射
                    current_app.logger.warning(f"创建映射失败 (属性ID: {attribute.id}, 列名: {matching_column}): {str(e)}")
                    continue

        # 批量提交所有创建的映射
        if created_mappings:
            try:
                db.session.commit()
            except Exception as e:
                db.session.rollback()
                raise ValueError(f"批量创建映射失败: {str(e)}")

        return {"successful_matches": successful_count}

    @staticmethod
    def get_defaultvalue_options(datatype_id, column_name, limit=50):
        """
        获取特定条目defaultvalue的下拉可选值，根据数据类型ID和列名查询数据库中的实际值

        Args:
            datatype_id: 数据类型ID
            column_name: 列名
            limit: 返回结果数量限制

        Returns:
            dict: 包含选项列表和是否可空的字典

        Raises:
            ValueError: 当数据类型不存在或列信息获取失败时
        """
        from flask import current_app

        # 由于datatype_id是varchar类型，需要转换为int来查询DataType
        try:
            datatype_id_int = int(datatype_id) if str(datatype_id).isdigit() else None
            if datatype_id_int is None:
                raise ValueError(f"数据类型ID '{datatype_id}' 格式无效")

            data_type = DataType.query.get(datatype_id_int)
            if not data_type:
                raise ValueError(f"数据类型ID '{datatype_id}' 不存在")
        except (ValueError, TypeError):
            raise ValueError(f"数据类型ID '{datatype_id}' 格式无效")

        table_name = data_type.table_name
        if not table_name:
            raise ValueError(f"数据类型 '{datatype_id}' 没有关联的表名")

        # 检查列是否存在并获取是否可空的信息
        try:
            column_info_sql = text(f"""
                SELECT IS_NULLABLE
                FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_NAME = '{table_name}'
                AND COLUMN_NAME = '{column_name}'
                AND TABLE_SCHEMA = DATABASE()
            """)
            column_result = db.session.execute(column_info_sql)
            column_info = column_result.fetchone()

            if not column_info:
                raise ValueError(f"列 '{column_name}' 在表 '{table_name}' 中不存在")

            is_nullable = column_info[0] == 'YES'
        except Exception as e:
            raise ValueError(f"获取列信息失败: {str(e)}")

        # 查询该列的实际值（去重并限制数量）
        try:
            # 使用参数化查询防止SQL注入
            values_sql = text(f"""
                SELECT DISTINCT `{column_name}`
                FROM `{table_name}`
                WHERE `{column_name}` IS NOT NULL
                AND `{column_name}` != ''
                ORDER BY `{column_name}`
                LIMIT :limit
            """)

            result = db.session.execute(values_sql, {'limit': limit})
            values = [str(row[0]) for row in result.fetchall()]
        except Exception as e:
            raise ValueError(f"查询列值失败: {str(e)}")

        # 如果允许为空，添加空值选项
        if is_nullable:
            values.append("")

        return {
            "options": values,
            "nullable": is_nullable
        }