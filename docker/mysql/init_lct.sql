

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;


-- DROP TABLE IF EXISTS `t_basic_data_data_types`;
CREATE TABLE `t_basic_data_data_types`  (
  `id` int(11) NOT NULL AUTO_INCREMENT COMMENT '数据类型唯一标识符',
  `name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '数据类型名称',
  `description` text CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL COMMENT '数据类型描述（可选）',
  `create_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE INDEX `name`(`name`) USING BTREE
) ENGINE = InnoDB AUTO_INCREMENT = 15 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '存储各种定义的数据类型' ROW_FORMAT = DYNAMIC;


INSERT INTO `t_basic_data_data_types` VALUES (1, 'ZCMB', NULL, '2025-06-06 17:29:40', '2025-06-06 17:29:40');
INSERT INTO `t_basic_data_data_types` VALUES (2, 'ZC需求', NULL, '2025-06-06 17:29:40', '2025-06-06 17:29:40');
INSERT INTO `t_basic_data_data_types` VALUES (3, 'ZC任务', NULL, '2025-06-06 17:29:40', '2025-06-06 17:29:40');
INSERT INTO `t_basic_data_data_types` VALUES (4, '影像产品数据', NULL, '2025-06-06 17:29:40', '2025-06-06 17:29:40');
INSERT INTO `t_basic_data_data_types` VALUES (5, '测绘产品数据', NULL, '2025-06-06 17:29:40', '2025-06-06 17:29:40');
INSERT INTO `t_basic_data_data_types` VALUES (6, 'QB产品', NULL, '2025-06-06 17:29:40', '2025-06-06 17:29:40');
INSERT INTO `t_basic_data_data_types` VALUES (7, '开源QB', NULL, '2025-06-06 17:29:40', '2025-06-06 17:29:40');
INSERT INTO `t_basic_data_data_types` VALUES (8, '跟踪接收计划', NULL, '2025-06-06 17:29:40', '2025-06-06 17:29:40');
INSERT INTO `t_basic_data_data_types` VALUES (9, 'MB样本', NULL, '2025-06-06 17:29:40', '2025-06-06 17:29:40');
INSERT INTO `t_basic_data_data_types` VALUES (10, 'QB产品数据', NULL, '2025-06-06 17:29:40', '2025-06-06 17:29:40');
INSERT INTO `t_basic_data_data_types` VALUES (11, '图像数据', NULL, '2025-06-06 17:29:40', '2025-06-06 17:29:40');
INSERT INTO `t_basic_data_data_types` VALUES (12, '电子数据', NULL, '2025-06-06 17:29:40', '2025-06-06 17:29:40');
INSERT INTO `t_basic_data_data_types` VALUES (13, 'MB样本数据', NULL, '2025-06-06 17:29:40', '2025-06-06 17:29:40');
INSERT INTO `t_basic_data_data_types` VALUES (14, 'ZC计划数据', NULL, '2025-06-06 17:29:40', '2025-06-06 17:29:40');

SET FOREIGN_KEY_CHECKS = 1;







-- DROP TABLE IF EXISTS `t_basic_data_event_correlation`;
CREATE TABLE `t_basic_data_event_correlation`  (
  `id` int(11) NOT NULL AUTO_INCREMENT COMMENT '事件关联记录唯一标识符',
  `correlation_name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '关联名称',
  `time_value` timestamp NULL DEFAULT NULL COMMENT '关联的时间点 (存储为UTC)',
  `region_value` text CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL COMMENT '事件关联的区域描述信息 (例如 区域名称, WKT地理描述等)',
  `longitude` decimal(10, 7) NULL DEFAULT NULL COMMENT '经度 (例如 +116.1234567 表示东经)',
  `latitude` decimal(9, 7) NULL DEFAULT NULL COMMENT '纬度 (例如 +39.1234567 表示北纬)',
  `event_keywords` text CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL COMMENT '事件关键词 (可逗号分隔或JSON数组)',
  `mb_name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '关联的MB名称 (可能与关联要素类型选择MB相关)',
  `status` enum('已完成','进行中','未开始') CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '未开始' COMMENT '记录状态',
  `create_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `description` text CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL COMMENT '关联描述（可选）',
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE INDEX `uk_event_correlation_name`(`correlation_name`) USING BTREE COMMENT '关联名称应唯一，方便查找'
) ENGINE = InnoDB AUTO_INCREMENT = 12 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '存储事件关联的定义信息' ROW_FORMAT = DYNAMIC;

SET FOREIGN_KEY_CHECKS = 1;






-- DROP TABLE IF EXISTS `t_basic_data_event_correlation_data_type_map`;
CREATE TABLE `t_basic_data_event_correlation_data_type_map`  (
  `map_id` int(11) NOT NULL AUTO_INCREMENT COMMENT '映射记录唯一标识符',
  `event_correlation_id` int(11) NOT NULL COMMENT '外键, 关联到 t_basic_data_event_correlation 表的 id',
  `data_type_id` int(11) NOT NULL COMMENT '外键, 关联到 t_basic_data_data_types 表的 id',
  `create_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '映射创建时间',
  `update_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '映射更新时间',
  PRIMARY KEY (`map_id`) USING BTREE,
  UNIQUE INDEX `uk_event_corr_datatype_pair`(`event_correlation_id`, `data_type_id`) USING BTREE COMMENT '确保同一事件关联与同一数据类型的组合是唯一的',
  INDEX `data_type_id`(`data_type_id`) USING BTREE,
  CONSTRAINT `t_basic_data_event_correlation_data_type_map_ibfk_1` FOREIGN KEY (`event_correlation_id`) REFERENCES `t_basic_data_event_correlation` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `t_basic_data_event_correlation_data_type_map_ibfk_2` FOREIGN KEY (`data_type_id`) REFERENCES `t_basic_data_data_types` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE = InnoDB AUTO_INCREMENT = 19 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '事件关联与数据类型的多对多映射表' ROW_FORMAT = DYNAMIC;

SET FOREIGN_KEY_CHECKS = 1;






-- DROP TABLE IF EXISTS `t_basic_data_mb_correlation`;
CREATE TABLE `t_basic_data_mb_correlation`  (
  `id` int(11) NOT NULL AUTO_INCREMENT COMMENT 'MB关联记录唯一标识符',
  `correlation_name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '关联名称 (对应UI中的关联名称)',
  `time_value` timestamp NULL DEFAULT NULL COMMENT '关联的时间点 (存储为UTC)',
  `mb_name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT 'MB的名称 (由前端提供)',
  `mb_category` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT 'MB的类型/类别 (例如: \"移动MB\", \"固定MB\", 目前为这两个)',
  `longitude` decimal(10, 7) NULL DEFAULT NULL COMMENT '经度 (例如 +116.1234567 表示东经, -74.1234567 表示西经)',
  `latitude` decimal(9, 7) NULL DEFAULT NULL COMMENT '纬度 (例如 +39.1234567 表示北纬, -23.1234567 表示南纬)',
  `status` enum('已完成','进行中','未开始') CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '未开始' COMMENT '记录状态 (已完成/进行中/未开始)',
  `create_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `description` text CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL COMMENT '关联描述（可选）',
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE INDEX `uk_mb_correlation_name`(`correlation_name`) USING BTREE COMMENT '关联名称应唯一，方便查找'
) ENGINE = InnoDB AUTO_INCREMENT = 8 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '存储MB关联的定义信息 (包含MB名称和类别)' ROW_FORMAT = DYNAMIC;

SET FOREIGN_KEY_CHECKS = 1;





-- DROP TABLE IF EXISTS `t_basic_data_mb_correlation_data_type_map`;
CREATE TABLE `t_basic_data_mb_correlation_data_type_map`  (
  `map_id` int(11) NOT NULL AUTO_INCREMENT COMMENT '映射记录唯一标识符',
  `mb_correlation_id` int(11) NOT NULL COMMENT '外键, 关联到 t_basic_data_mb_correlation 表的 id',
  `data_type_id` int(11) NOT NULL COMMENT '外键, 关联到 t_basic_data_data_types 表的 id',
  `create_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '映射创建时间',
  `update_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '映射更新时间',
  PRIMARY KEY (`map_id`) USING BTREE,
  UNIQUE INDEX `uk_mb_corr_datatype_pair`(`mb_correlation_id`, `data_type_id`) USING BTREE COMMENT '确保同一MB关联与同一数据类型的组合是唯一的',
  INDEX `data_type_id`(`data_type_id`) USING BTREE,
  CONSTRAINT `t_basic_data_mb_correlation_data_type_map_ibfk_1` FOREIGN KEY (`mb_correlation_id`) REFERENCES `t_basic_data_mb_correlation` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `t_basic_data_mb_correlation_data_type_map_ibfk_2` FOREIGN KEY (`data_type_id`) REFERENCES `t_basic_data_data_types` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE = InnoDB AUTO_INCREMENT = 22 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'MB关联与数据类型的多对多映射表' ROW_FORMAT = DYNAMIC;

SET FOREIGN_KEY_CHECKS = 1;






-- DROP TABLE IF EXISTS `t_basic_data_receive_resource_correlation`;
CREATE TABLE `t_basic_data_receive_resource_correlation`  (
  `id` int(11) NOT NULL AUTO_INCREMENT COMMENT '接收资源关联记录唯一标识符',
  `correlation_name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '关联名称',
  `time_value` timestamp NULL DEFAULT NULL COMMENT '关联的时间点 (存储为UTC)',
  `ground_station_id` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '卫星地面站编号',
  `ground_station_name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '卫星地面站名称',
  `antenna_type` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '天线类型',
  `feed_source_info` text CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL COMMENT '馈源信息',
  `lnb_info` text CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL COMMENT '高频头信息 (LNB: Low-Noise Block downconverter)',
  `receiver_type` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '接收机类型',
  `longitude` decimal(10, 7) NULL DEFAULT NULL COMMENT '经度 (例如 +116.1234567 表示东经)',
  `latitude` decimal(9, 7) NULL DEFAULT NULL COMMENT '纬度 (例如 +39.1234567 表示北纬)',
  `status` enum('已完成','进行中','未开始') CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '未开始' COMMENT '记录状态',
  `create_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `description` text CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL COMMENT '关联描述（可选）',
  `satellite_code` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '关联的卫星代号',
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE INDEX `uk_rcv_resource_corr_name`(`correlation_name`) USING BTREE COMMENT '关联名称应唯一，方便查找'
) ENGINE = InnoDB AUTO_INCREMENT = 8 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '存储接收资源关联的定义信息' ROW_FORMAT = DYNAMIC;

SET FOREIGN_KEY_CHECKS = 1;





-- DROP TABLE IF EXISTS `t_basic_data_receive_resource_correlation_data_type_map`;
CREATE TABLE `t_basic_data_receive_resource_correlation_data_type_map`  (
  `map_id` int(11) NOT NULL AUTO_INCREMENT COMMENT '映射记录唯一标识符',
  `receive_resource_correlation_id` int(11) NOT NULL COMMENT '外键, 关联到 t_basic_data_receive_resource_correlation 表的 id',
  `data_type_id` int(11) NOT NULL COMMENT '外键, 关联到 t_basic_data_data_types 表的 id',
  `create_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '映射创建时间',
  `update_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '映射更新时间',
  PRIMARY KEY (`map_id`) USING BTREE,
  UNIQUE INDEX `uk_rcv_res_corr_dt_pair`(`receive_resource_correlation_id`, `data_type_id`) USING BTREE COMMENT '确保同一接收资源关联与同一数据类型的组合是唯一的',
  INDEX `data_type_id`(`data_type_id`) USING BTREE,
  CONSTRAINT `t_basic_data_receive_resource_correlation_data_type_map_ibfk_1` FOREIGN KEY (`receive_resource_correlation_id`) REFERENCES `t_basic_data_receive_resource_correlation` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `t_basic_data_receive_resource_correlation_data_type_map_ibfk_2` FOREIGN KEY (`data_type_id`) REFERENCES `t_basic_data_data_types` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE = InnoDB AUTO_INCREMENT = 24 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '接收资源关联与数据类型的多对多映射表' ROW_FORMAT = DYNAMIC;

SET FOREIGN_KEY_CHECKS = 1;






-- DROP TABLE IF EXISTS `t_basic_data_satellite_correlation`;
CREATE TABLE `t_basic_data_satellite_correlation`  (
  `id` int(11) NOT NULL AUTO_INCREMENT COMMENT '卫星关联记录唯一标识符',
  `correlation_name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '关联名称',
  `time_value` timestamp NULL DEFAULT NULL COMMENT '关联的时间点 (存储为UTC)',
  `satellite_id_val` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '卫星的唯一编号 (可作为通用属性)',
  `satellite_name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '卫星的名称 (可作为通用属性)',
  `payload_type` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '卫星的载荷类型 (可作为通用属性)',
  `resolution` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '卫星的分辨率 (例如 \"0.5m\", \"10m Pan, 30m MS\")',
  `longitude` decimal(10, 7) NULL DEFAULT NULL COMMENT '经度 (例如 +116.1234567 表示东经)',
  `latitude` decimal(9, 7) NULL DEFAULT NULL COMMENT '纬度 (例如 +39.1234567 表示北纬)',
  `status` enum('已完成','进行中','未开始') CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '未开始' COMMENT '记录状态',
  `create_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `description` text CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL COMMENT '关联描述（可选）',
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE INDEX `uk_satellite_correlation_name`(`correlation_name`) USING BTREE COMMENT '关联名称应唯一，方便查找'
) ENGINE = InnoDB AUTO_INCREMENT = 8 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '存储卫星关联的定义信息' ROW_FORMAT = DYNAMIC;

SET FOREIGN_KEY_CHECKS = 1;




-- DROP TABLE IF EXISTS `t_basic_data_satellite_correlation_data_type_map`;
CREATE TABLE `t_basic_data_satellite_correlation_data_type_map`  (
  `map_id` int(11) NOT NULL AUTO_INCREMENT COMMENT '映射记录唯一标识符',
  `satellite_correlation_id` int(11) NOT NULL COMMENT '外键, 关联到 t_basic_data_satellite_correlation 表的 id',
  `data_type_id` int(11) NOT NULL COMMENT '外键, 关联到 t_basic_data_data_types 表的 id',
  `create_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '映射创建时间',
  `update_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '映射更新时间',
  PRIMARY KEY (`map_id`) USING BTREE,
  UNIQUE INDEX `uk_satellite_corr_datatype_pair`(`satellite_correlation_id`, `data_type_id`) USING BTREE COMMENT '确保同一卫星关联与同一数据类型的组合是唯一的',
  INDEX `data_type_id`(`data_type_id`) USING BTREE,
  CONSTRAINT `t_basic_data_satellite_correlation_data_type_map_ibfk_1` FOREIGN KEY (`satellite_correlation_id`) REFERENCES `t_basic_data_satellite_correlation` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `t_basic_data_satellite_correlation_data_type_map_ibfk_2` FOREIGN KEY (`data_type_id`) REFERENCES `t_basic_data_data_types` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE = InnoDB AUTO_INCREMENT = 24 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '卫星关联与数据类型的多对多映射表' ROW_FORMAT = DYNAMIC;

SET FOREIGN_KEY_CHECKS = 1;






-- DROP TABLE IF EXISTS `t_basic_data_space_time_correlation`;
CREATE TABLE `t_basic_data_space_time_correlation`  (
  `id` int(11) NOT NULL AUTO_INCREMENT COMMENT '时空关联记录唯一标识符',
  `correlation_name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '关联名称',
  `time_value` timestamp NULL DEFAULT NULL COMMENT '关联的时间点 (存储为UTC)',
  `region_value` text CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL COMMENT '区域要素的具体值 (例如: \"北京市海淀区\", \"POLYGON(...)\")',
  `status` enum('已完成','进行中','未开始') CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '未开始' COMMENT '记录状态',
  `create_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `description` text CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL COMMENT '关联描述（可选）',
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE INDEX `uk_correlation_name`(`correlation_name`) USING BTREE COMMENT '关联名称应唯一，方便查找'
) ENGINE = InnoDB AUTO_INCREMENT = 21 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '存储时空关联的定义信息' ROW_FORMAT = DYNAMIC;

SET FOREIGN_KEY_CHECKS = 1;







-- DROP TABLE IF EXISTS `t_basic_data_space_time_correlation_data_type_map`;
CREATE TABLE `t_basic_data_space_time_correlation_data_type_map`  (
  `map_id` int(11) NOT NULL AUTO_INCREMENT COMMENT '映射记录唯一标识符',
  `correlation_id` int(11) NOT NULL COMMENT '外键, 关联到 t_basic_data_association_temp_space_time_correlation 表的 id',
  `data_type_id` int(11) NOT NULL COMMENT '外键, 关联到 data_types 表的 id',
  `create_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`map_id`) USING BTREE,
  UNIQUE INDEX `uk_correlation_datatype_pair`(`correlation_id`, `data_type_id`) USING BTREE COMMENT '确保同一关联与同一数据类型的组合是唯一的',
  INDEX `data_type_id`(`data_type_id`) USING BTREE,
  CONSTRAINT `t_basic_data_space_time_correlation_data_type_map_ibfk_1` FOREIGN KEY (`correlation_id`) REFERENCES `t_basic_data_space_time_correlation` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `t_basic_data_space_time_correlation_data_type_map_ibfk_2` FOREIGN KEY (`data_type_id`) REFERENCES `t_basic_data_data_types` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE = InnoDB AUTO_INCREMENT = 64 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '时空关联与数据类型的多对多映射表' ROW_FORMAT = DYNAMIC;

SET FOREIGN_KEY_CHECKS = 1;







-- DROP TABLE IF EXISTS `t_basic_data_task_correlation`;
CREATE TABLE `t_basic_data_task_correlation`  (
  `id` int(11) NOT NULL AUTO_INCREMENT COMMENT '任务关联记录唯一标识符',
  `correlation_name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '关联名称',
  `time_value` timestamp NULL DEFAULT NULL COMMENT '关联的时间点 (存储为UTC)',
  `region_value` text CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL COMMENT '区域要素的具体值 (例如: \"北京市海淀区\", \"POLYGON(...)\")',
  `task_id_val` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '此条关联记录对应的任务号',
  `task_type` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '任务类型',
  `satellite_code` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL DEFAULT NULL COMMENT '卫星代号',
  `longitude` decimal(10, 7) NULL DEFAULT NULL COMMENT '经度 (例如 WGS84)',
  `latitude` decimal(10, 7) NULL DEFAULT NULL COMMENT '纬度 (例如 WGS84)',
  `status` enum('已完成','进行中','未开始') CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT '未开始' COMMENT '记录状态',
  `create_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `description` text CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NULL COMMENT '关联描述（可选）',
  PRIMARY KEY (`id`) USING BTREE,
  UNIQUE INDEX `uk_task_correlation_name`(`correlation_name`) USING BTREE COMMENT '关联名称应唯一，方便查找'
) ENGINE = InnoDB AUTO_INCREMENT = 9 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '存储任务关联的定义信息' ROW_FORMAT = DYNAMIC;

SET FOREIGN_KEY_CHECKS = 1;







-- DROP TABLE IF EXISTS `t_basic_data_task_correlation_data_type_map`;
CREATE TABLE `t_basic_data_task_correlation_data_type_map`  (
  `map_id` int(11) NOT NULL AUTO_INCREMENT COMMENT '映射记录唯一标识符',
  `task_correlation_id` int(11) NOT NULL COMMENT '外键, 关联到 t_basic_data_association_task_correlation 表的 id',
  `data_type_id` int(11) NOT NULL COMMENT '外键, 关联到 data_types 表的 id',
  `create_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '映射创建时间',
  `update_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '映射更新时间',
  PRIMARY KEY (`map_id`) USING BTREE,
  UNIQUE INDEX `uk_task_corr_datatype_pair`(`task_correlation_id`, `data_type_id`) USING BTREE,
  INDEX `data_type_id`(`data_type_id`) USING BTREE,
  CONSTRAINT `t_basic_data_task_correlation_data_type_map_ibfk_1` FOREIGN KEY (`task_correlation_id`) REFERENCES `t_basic_data_task_correlation` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `t_basic_data_task_correlation_data_type_map_ibfk_2` FOREIGN KEY (`data_type_id`) REFERENCES `t_basic_data_data_types` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE = InnoDB AUTO_INCREMENT = 15 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '任务关联与数据类型的多对多映射表' ROW_FORMAT = DYNAMIC;

SET FOREIGN_KEY_CHECKS = 1;
