from app.extensions import db
from sqlalchemy import or_, text
from ..models.data_type import DataType


class DataTypeService:
    """数据类型服务类"""

    @staticmethod
    def search_data_types(keyword=None, page=1, per_page=10):
        """
        查询数据类型列表，支持关键字搜索

        Args:
            keyword: 搜索关键词，会在名称、描述、表名中搜索
            page: 页码
            per_page: 每页数量

        Returns:
            SQLAlchemy Query 对象
        """
        query = DataType.query

        if keyword:
            # 在多个字段中搜索
            query = query.filter(
                or_(
                    DataType.name.ilike(f'%{keyword}%'),
                    DataType.description.ilike(f'%{keyword}%'),
                    DataType.table_name.ilike(f'%{keyword}%')
                )
            )

        return query.order_by(DataType.id.desc())

    @staticmethod
    def get_data_type_by_id(data_type_id):
        """
        根据ID获取数据类型详情

        Args:
            data_type_id: 数据类型ID，支持两种格式：
                - 数字格式: 直接的数据库ID (如: 1)
                - 字符串格式: datatype_[table_name]_[id] (如: datatype_users_1)

        Returns:
            DataType 对象或 None
        """
        try:
            # 首先尝试作为数字ID直接查询
            if data_type_id.isdigit():
                return DataType.query.get(int(data_type_id))

            # 如果不是数字，尝试解析字符串格式: datatype_[table_name]_[id]
            if not data_type_id.startswith('datatype_'):
                return None

            parts = data_type_id.split('_')
            if len(parts) < 3:
                return None

            # 提取真实的ID
            real_id = int(parts[-1])
            return DataType.query.get(real_id)

        except (ValueError, IndexError):
            return None

    @staticmethod
    def create_data_type(data):
        """
        创建数据类型

        Args:
            data: 创建数据，字典格式

        Returns:
            创建的 DataType 对象
        """
        # 转义特殊字符，防止SQL注入
        name = data.get('name', '').strip()
        table_name = data.get('table_name', '').strip()

        # 检查表名是否已存在
        if DataType.query.filter_by(table_name=table_name).first():
            raise ValueError(f"表名 '{table_name}' 已存在")

        data_type = DataType(**data)
        db.session.add(data_type)
        db.session.commit()

        return data_type

    @staticmethod
    def update_data_type(data_type_id, data):
        """
        更新数据类型

        Args:
            data_type_id: 数据类型ID
            data: 更新数据，字典格式

        Returns:
            更新的 DataType 对象
        """
        data_type = DataTypeService.get_data_type_by_id(data_type_id)
        if not data_type:
            raise ValueError(f"数据类型ID '{data_type_id}' 不存在")

        # 如果更新表名，需要检查是否已存在
        new_table_name = data.get('table_name')
        if new_table_name and new_table_name != data_type.table_name:
            if DataType.query.filter_by(table_name=new_table_name).first():
                raise ValueError(f"表名 '{new_table_name}' 已存在")

        # 更新字段
        for key, value in data.items():
            setattr(data_type, key, value)

        db.session.commit()

        return data_type

    @staticmethod
    def delete_data_type(data_type_id):
        """
        删除数据类型

        Args:
            data_type_id: 数据类型ID

        Returns:
            dict: 包含删除结果的字典
        """
        data_type = DataTypeService.get_data_type_by_id(data_type_id)
        if not data_type:
            raise ValueError(f"数据类型ID '{data_type_id}' 不存在")

        name = data_type.name
        db.session.delete(data_type)
        db.session.commit()

        return {
            "message": f"数据类型 '{name}' 删除成功"
        }

    @staticmethod
    def get_table_columns(table_name):
        """
        获取指定表的列名信息和数据类型

        Args:
            table_name: 表名

        Returns:
            list: 列信息列表，格式为 [{'name': 'column_name', 'data_type': 'data_type'}]
        """
        # 对表名进行安全检查，防止SQL注入
        if not table_name or not table_name.replace('_', '').replace('-', '').isalnum():
            raise ValueError("无效的表名")

        try:
            # 使用原生SQL查询表结构，包含列名和数据类型
            sql = text(f"""
                            SELECT COLUMN_NAME, DATA_TYPE
                            FROM INFORMATION_SCHEMA.COLUMNS
                            WHERE TABLE_NAME = '{table_name}'
                            AND TABLE_SCHEMA = DATABASE()
                            ORDER BY ORDINAL_POSITION
                        """)
            result = db.session.execute(sql)
            columns = [{'name': row[0], 'data_type': row[1]} for row in result.fetchall()]

            return columns

        except Exception as e:
            # 如果查询失败，可能是表不存在或其他问题
            raise ValueError(f"获取表 '{table_name}' 的列信息失败: {str(e)}")