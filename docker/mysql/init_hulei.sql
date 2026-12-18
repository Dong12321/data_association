-- 创建t_ontology表
CREATE TABLE t_knowledge_graph_ontology (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name_zh VARCHAR(255) NOT NULL,
    name_en VARCHAR(255) NOT NULL,
    storage_location VARCHAR(255),
    storage_type VARCHAR(255),
    description TEXT,
    parent_id INT,
    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 创建t_attribute表
CREATE TABLE t_knowledge_graph_attribute (
    id INT AUTO_INCREMENT PRIMARY KEY,
    ontology_id INT NOT NULL,
    name_zh VARCHAR(255) NOT NULL,
    name_en VARCHAR(255) NOT NULL,
    unit VARCHAR(255) NOT NULL,
    description TEXT,
    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (ontology_id) REFERENCES t_knowledge_graph_ontology(id)
);

-- 创建t_concept表
CREATE TABLE t_knowledge_graph_concept (
    id INT AUTO_INCREMENT PRIMARY KEY,
    ontology_id INT NOT NULL,
    name_zh VARCHAR(255) NOT NULL,
    name_en VARCHAR(255) NOT NULL,
    data_type VARCHAR(255),
    parent_id INT,
    description TEXT,
    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (ontology_id) REFERENCES t_knowledge_graph_ontology(id)
);

-- 创建t_relation表
CREATE TABLE t_knowledge_graph_relation (
    id INT AUTO_INCREMENT PRIMARY KEY,
    ontology_id INT NOT NULL,
    name_zh VARCHAR(255) NOT NULL,
    name_en VARCHAR(255) NOT NULL,
    head_concept INT,
    tail_concept INT,
    description TEXT,
    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (ontology_id) REFERENCES t_knowledge_graph_ontology(id),
    FOREIGN KEY (head_concept) REFERENCES t_knowledge_graph_concept(id),
    FOREIGN KEY (tail_concept) REFERENCES t_knowledge_graph_concept(id)
);

-- 创建t_concept_attribute表（联合主键）
CREATE TABLE t_knowledge_graph_concept_attribute (
    concept_id INT,
    attribute_id INT,
    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (concept_id, attribute_id),
    FOREIGN KEY (concept_id) REFERENCES t_knowledge_graph_concept(id),
    FOREIGN KEY (attribute_id) REFERENCES t_knowledge_graph_attribute(id)
);

-- 创建t_relation_attribute表（联合主键）
CREATE TABLE t_knowledge_graph_relation_attribute (
    relation_id INT,
    attribute_id INT,
    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (relation_id, attribute_id),
    FOREIGN KEY (relation_id) REFERENCES t_knowledge_graph_relation(id),
    FOREIGN KEY (attribute_id) REFERENCES t_knowledge_graph_attribute(id)
);

-- 创建t_knowledge_graph表
CREATE TABLE t_knowledge_graph_knowledge_graph (
    id INT AUTO_INCREMENT PRIMARY KEY,
    ontology_id INT,
    name VARCHAR(255),
    storage_params JSON,
    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 创建t_entity表
CREATE TABLE t_knowledge_graph_entity (
    id INT AUTO_INCREMENT PRIMARY KEY,
    graph_id INT,
    concept_id INT,
    name VARCHAR(255),
    content VARCHAR(255),
    properties JSON,
    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (graph_id) REFERENCES t_knowledge_graph_knowledge_graph(id),
    FOREIGN KEY (concept_id) REFERENCES t_knowledge_graph_concept(id)
);

-- 创建t_relation_instance表
CREATE TABLE t_knowledge_graph_relation_instance (
    id INT AUTO_INCREMENT PRIMARY KEY,
    graph_id INT,
    relation_id INT,
    head_entity INT,
    tail_entity INT,
    name VARCHAR(255),
    content VARCHAR(255),
    attributes JSON,
    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (graph_id) REFERENCES t_knowledge_graph_knowledge_graph(id),
    FOREIGN KEY (relation_id) REFERENCES t_knowledge_graph_relation(id),
    FOREIGN KEY (head_entity) REFERENCES t_knowledge_graph_entity(id),
    FOREIGN KEY (tail_entity) REFERENCES t_knowledge_graph_entity(id)
);

-- 创建t_fusion_task表
CREATE TABLE t_knowledge_graph_fusion_task (
    id INT AUTO_INCREMENT PRIMARY KEY,
    graph_id INT,
    extractiontask_id INT,
    status VARCHAR(255),
    name VARCHAR(255),
    description TEXT,
    auto_fusion BOOLEAN DEFAULT FALSE,
    start_time DATETIME,
    end_time DATETIME,
    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 创建t_data_project表
CREATE TABLE t_knowledge_graph_data_project (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name_zh VARCHAR(255),
    name_en VARCHAR(255),
    status BOOLEAN DEFAULT FALSE,
    description TEXT,
    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 创建t_dataset表
CREATE TABLE t_knowledge_graph_dataset (
    id INT AUTO_INCREMENT PRIMARY KEY,
    project_id INT,
    name_zh VARCHAR(255),
    name_en VARCHAR(255),
    source VARCHAR(255),
    type VARCHAR(255),
    sync_policy VARCHAR(255),
    description TEXT,
    data JSON,
    data_id INT,
    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES t_knowledge_graph_data_project(id)
);

-- 创建t_mapping_config表
CREATE TABLE t_knowledge_graph_mapping_config (
    id INT AUTO_INCREMENT PRIMARY KEY,
    ontology_id INT,
    name_zh VARCHAR(255),
    name_en VARCHAR(255),
    mapping_rules JSON,
    description TEXT,
    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 创建t_extraction_config表
CREATE TABLE t_knowledge_graph_extraction_config (
    id INT AUTO_INCREMENT PRIMARY KEY,
    mapping_id INT,
    name_config VARCHAR(255),
    description TEXT,
    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 创建t_extraction_task表git fetch origin
CREATE TABLE t_knowledge_graph_extraction_task (
    id INT AUTO_INCREMENT PRIMARY KEY,
    config_id INT,
    project_id INT,
    dataset_id INT,
    name_task VARCHAR(255),
    name_config VARCHAR(255),
    status VARCHAR(255),
    start_time DATETIME,
    end_time DATETIME,
    extracted_triples JSON,
    description TEXT,
    create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (config_id) REFERENCES t_knowledge_graph_extraction_config(id)
);