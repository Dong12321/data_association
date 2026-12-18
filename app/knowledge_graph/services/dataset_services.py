from datetime import datetime


from ..models  import (
    Ontology, Attribute, Concept, Relation_Type,
    ConceptAttribute,
    Dataset, ExtractionTask
)
from app.extensions import db
from sqlalchemy import or_, and_
from sqlalchemy.exc import SQLAlchemyError
import re


class DataSetService:
    """数据集服务类，处理数据集相关业务逻辑"""

    @staticmethod
    def search_datasets(project_id, keyword=None):
        """
        根据项目ID和关键词搜索数据集
        """
        try:
            # 验证项目是否存在
            # project = DataProject.query.get(project_id)
            # if not project:
            #     raise ValueError(f"项目ID '{project_id}' 不存在")

            # # 初始化查询
            # query = Dataset.query.filter_by(project_id=project_id)
            query = Dataset.query



            return query

        except SQLAlchemyError as e:
            raise ValueError(f"数据库查询错误: {str(e)}")
        except Exception as e:
            raise ValueError(f"搜索数据集失败: {str(e)}")

    @staticmethod
    def get_dataset_by_id(dataset_id):
        """
        根据ID获取单个数据集
        """
        try:
            # 直接查询数据库
            dataset = Dataset.query.get(dataset_id)

            # 检查是否存在
            if not dataset:
                return None

            return dataset.to_dict()

        except SQLAlchemyError as e:
            raise ValueError(f"数据库查询错误: {str(e)}")
        except Exception as e:
            raise ValueError(f"获取数据集失败: {str(e)}")

