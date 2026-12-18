from flask import Blueprint

# 创建API蓝图
kg_bp = Blueprint('kg', __name__)

# 导入路由
from app.knowledge_graph.api import (
    attribute_api,
    concept_api,
    data_type_api,
    dataset_api,
    entity_api,
    mapping_config_api,
    extraction_task_api,
    fusion_task_api,
    ontology_api,
    relation_api,
    relation_instance_api,
    concept_entity_mapping_api,
    concept_relations_mapping_api
)