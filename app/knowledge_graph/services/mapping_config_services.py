from datetime import datetime
import uuid
from ..models  import (
    Ontology, Attribute, Concept, Relation_Type,
    ConceptAttribute,
    Dataset, MappingConfig, ExtractionTask
)
from app.extensions import db
from sqlalchemy import or_, and_
from sqlalchemy.exc import SQLAlchemyError
import re
import pytz
TZ_SHANGHAI = pytz.timezone('Asia/Shanghai')

class MappingConfigService:
    """映射配置服务类，处理映射配置相关业务逻辑"""

    @staticmethod
    def search_configs(keyword=None):
        """
        根据本体ID和关键词搜索映射配置
        """
        try:

            # 初始化查询
            query = MappingConfig.query

            # 应用关键词搜索
            if keyword:
                # 转义特殊字符，防止SQL注入
                escaped_keyword = re.escape(keyword)

                # 构建搜索条件
                search_conditions = or_(
                    MappingConfig.name.ilike(f'%{escaped_keyword}%'),
                    MappingConfig.description.ilike(f'%{escaped_keyword}%')
                )
                query = query.filter(search_conditions)


            return query

        except SQLAlchemyError as e:
            raise ValueError(f"数据库查询错误: {str(e)}")
        except Exception as e:
            raise ValueError(f"搜索映射配置失败: {str(e)}")

    @staticmethod
    def get_config_by_id(config_id):
        """
        根据ID获取单个映射配置
        """
        try:
            # 直接查询数据库
            config = MappingConfig.query.get(config_id)

            # 检查是否存在
            if not config:
                return None

            return config.to_dict()

        except SQLAlchemyError as e:
            raise ValueError(f"数据库查询错误: {str(e)}")
        except Exception as e:
            raise ValueError(f"获取映射配置失败: {str(e)}")

    @staticmethod
    def create_config(data):
        """
        创建新映射配置（自动生成ID并检查唯一性）
        """
        try:
            # 校验必要字段
            required_fields = ['ontology_id']
            for field in required_fields:
                if field not in data:
                    raise ValueError(f"创建映射配置需要提供'{field}'字段")
            current_time = datetime.now(TZ_SHANGHAI).strftime("%Y%m%d%H%M%S")
            config_name_base = f"映射配置{current_time}"
            # 清理输入
            ontology_id = data['ontology_id']
            mapping_rules = data['mapping_rules']
            name = data.get('name', config_name_base).strip()  # 使用中英文合并后的统一name字段
            description = data.get('description', '').strip()

            # 验证本体存在
            ontology = Ontology.query.get(ontology_id)
            if not ontology:
                raise ValueError(f"匹配的本体ID '{ontology_id}' 不存在")


            # 创建映射配置对象
            config = MappingConfig(
                ontology_id=ontology_id,
                name=name,  # 统一使用name字段
                mapping_rules=mapping_rules,
                description=description
            )

            # 保存到数据库
            db.session.add(config)
            db.session.commit()

            return config.to_dict()

        except ValueError as ve:
            # 业务逻辑异常直接抛出
            raise ve
        except SQLAlchemyError as e:
            db.session.rollback()
            raise ValueError(f"创建映射配置失败: {str(e)}")
        except Exception as e:
            db.session.rollback()
            raise ValueError(f"系统异常: {str(e)}")

    @staticmethod
    def update_config(config_id, data):
        """
        更新映射配置信息（不允许修改本体ID）
        """
        try:
            # 获取现有配置
            config = MappingConfig.query.get(config_id)
            if not config:
                raise ValueError(f"映射配置ID '{config_id}' 不存在")

            # 提取可更新字段
            updated_fields = {}
            if 'name' in data:
                updated_fields['name'] = data['name'].strip()
            if 'mapping_rules' in data:
                updated_fields['mapping_rules'] = data['mapping_rules']
            if 'description' in data:
                updated_fields['description'] = data['description'].strip()

            # 应用更新
            for key, value in updated_fields.items():
                setattr(config, key, value)

            db.session.commit()
            return config.to_dict()

        except ValueError as ve:
            raise ve
        except SQLAlchemyError as e:
            db.session.rollback()
            raise ValueError(f"更新映射配置失败: {str(e)}")

    @staticmethod
    def delete_config(config_id):
        """
        删除映射配置及所有关联数据
        """
        try:
            # 获取映射配置
            config = MappingConfig.query.get(config_id)
            if not config:
                raise ValueError(f"映射配置ID '{config_id}' 不存在")

            # 记录映射配置名称用于返回消息
            config_name = config.name

            # 删除映射配置（级联删除关联数据）
            db.session.delete(config)
            db.session.commit()

            return {
                "message": f"映射配置 '{config_name}' 及其关联数据已成功删除"
            }

        except ValueError as ve:
            raise ve
        except SQLAlchemyError as e:
            db.session.rollback()
            raise ValueError(f"删除映射配置失败: {str(e)}")