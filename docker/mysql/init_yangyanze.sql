-- 文本任务表
CREATE TABLE t_text_task (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '任务主键',
    task_name VARCHAR(255) NOT NULL COMMENT '任务名称',
    task_name_en VARCHAR(255) COMMENT '英文名称',
    create_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '任务创建时间',
    update_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '任务更新时间',
    text_format VARCHAR(100) COMMENT '文本格式',
    summary_style VARCHAR(100) COMMENT '摘要风格',
    keyword_library TEXT COMMENT '关键词库',
    filter_conditions TEXT COMMENT '筛选条件',
    description TEXT COMMENT '描述',
    status VARCHAR(20) NOT NULL DEFAULT 'pending' COMMENT '任务状态'
) DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='文本任务表';

-- 文本提取结果表
CREATE TABLE t_text_task_result (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '主键',
    task_id INT NOT NULL COMMENT '关联的任务ID',
    text_summary TEXT COMMENT '文本摘要',
    text_content LONGTEXT COMMENT '文本内容',
    create_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    FOREIGN KEY (task_id) REFERENCES t_text_task(id) ON DELETE CASCADE  
) DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='文本提取结果表';

-- 文本事件表
CREATE TABLE t_text_event_entry (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '主键',
    task_id INT NOT NULL COMMENT '关联的任务ID',
    event_start_time DATETIME COMMENT '事件开始时间',
    event_end_time DATETIME COMMENT '事件结束时间',
    event_topic VARCHAR(255) COMMENT '事件主题',
    event_entity VARCHAR(255) COMMENT '事件主体',
    description TEXT COMMENT '事件描述',
    create_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    FOREIGN KEY (task_id) REFERENCES t_text_task(id) ON DELETE CASCADE  
) DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='文本元事件入库表';

-- 存储文件
CREATE TABLE t_text_file (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '文件主键',
    task_id INT NOT NULL COMMENT '所属任务ID',
    file_name VARCHAR(255) NOT NULL COMMENT '文件名',
    file_path VARCHAR(255) NOT NULL COMMENT '文件存储地址',
    file_size BIGINT COMMENT '文件大小(字节)',
    file_type VARCHAR(100) COMMENT '文件类型',
    create_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    FOREIGN KEY (task_id) REFERENCES t_text_task(id) ON DELETE CASCADE  
) DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='文件表';

-- 图像任务表
CREATE TABLE t_image_task (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '任务ID',
    task_name VARCHAR(255) NOT NULL COMMENT '任务名称',
    task_name_en VARCHAR(255) COMMENT '英文名称',
    create_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '任务创建时间',
    update_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '任务更新时间',
    description TEXT COMMENT '描述',
    extract_type VARCHAR(255) COMMENT '提取类型',
    text_format VARCHAR(255) COMMENT '文本格式',
    status VARCHAR(20) NOT NULL DEFAULT 'pending' COMMENT '任务状态'
) DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='图像任务表';

-- 基础地理属性提取结果表
CREATE TABLE t_image_task_result_geo (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '提取结果ID',
    task_id INT NOT NULL COMMENT '关联任务ID',
    result_json JSON NOT NULL COMMENT '提取结果(JSON格式)',
    create_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    FOREIGN KEY (task_id) REFERENCES t_image_task(id) ON DELETE CASCADE
) DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='基础地理属性提取结果表';

-- 场景信息提取结果表
CREATE TABLE t_image_task_result_scene (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '提取结果ID',
    task_id INT NOT NULL COMMENT '关联任务ID',
    result_json JSON NOT NULL COMMENT '提取结果(JSON格式)',
    create_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    FOREIGN KEY (task_id) REFERENCES t_image_task(id) ON DELETE CASCADE
) DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='场景信息提取结果表';

-- 目标属性提取结果表
CREATE TABLE t_image_task_result_target (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '提取结果ID',
    task_id INT NOT NULL COMMENT '关联任务ID',
    result_json JSON NOT NULL COMMENT '提取结果(JSON格式)',
    create_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    FOREIGN KEY (task_id) REFERENCES t_image_task(id) ON DELETE CASCADE
) DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='目标属性提取结果表';

-- 存储文件
CREATE TABLE t_image_file (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '文件主键',
    task_id INT NOT NULL COMMENT '所属任务ID',
    file_name VARCHAR(255) NOT NULL COMMENT '文件名',
    file_path VARCHAR(255) NOT NULL COMMENT '文件存储地址',
    file_size BIGINT COMMENT '文件大小(字节)',
    file_type VARCHAR(100) COMMENT '文件类型',
    create_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    FOREIGN KEY (task_id) REFERENCES t_image_task(id) ON DELETE CASCADE  
) DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='文件表';