# 任务关联查询功能说明

## 概述

本系统实现了多种数据类型通过任务关联进行查询的功能。数据类型分为两大类：

1. **目标关联数据** - 使用 DWD_Fixed_Target_Rel、DWD_Mobile_Target_Rel、DWD_Area_Target_Rel 等关联表
2. **任务关联数据** - 直接使用原始表的 task_id 字段进行关联

## 数据类型分类

### 使用任务关联的数据类型 (7,2,3,4,1,9,12)

这些数据类型直接使用原始表的 `task_id` 字段进行关联查询，逻辑类似于 dataType 10。

#### 数据类型 7 - EO影像数据 (FDL_EO_Image)
- 关联字段: `task_id`
- 时间字段: `image_start_date`, `image_end_date`
- 主要字段:
  - satelliteId, sensorId
  - imageStartDate, imageEndDate
  - productLevel, productType
  - recStationId, orbitId, obsPlanId
  - fileName, cloudPercent

#### 数据类型 1 - 测绘产品数据 (FDL_SUR_PRODUCTION)
- 关联字段: `task_id`
- 时间字段: `image_start_date`, `image_end_date`
- 主要字段:
  - satelliteId, sensorId
  - productName, graphName
  - imageStartDate, imageEndDate
  - productionDate, resolution
  - centerLatitude, centerLongitude

#### 数据类型 2 - 观测需求数据 (ODS_MSG_CF)
- 关联逻辑: 通过需求表直接查询
- 时间字段: `collectionStartTime`, `collectionEndTime`
- 主要字段:
  - collectionName, collectionType
  - collectionStartTime, collectionEndTime
  - satelliteType, sensorType
  - resolution, cloudLimit

#### 数据类型 3 - 站计划数据 (ODS_MSG_ST_PLAN)
- 关联字段: `TaskID`
- 时间字段: `MessageCreateTime`
- 主要字段:
  - MessageType, Originator, Recipient
  - TaskID, SatelliteID, StationID
  - MessageCreateTime

#### 数据类型 4 - 卫星计划数据 (ODS_MSG_SL_PLAN)
- 关联字段: `TaskID`
- 时间字段: `PlanStartTime`, `PlanEndTime`
- 主要字段:
  - SatelliteID, PlanStartTime, PlanEndTime
  - ImageStartTime, ImageEndTime
  - WorkMode, TargetID, TargetName_plan

#### 数据类型 9 - 综合情报产品 (fdl_product_information)
- 关联字段: `task_id`
- 时间字段: `production_date`
- 主要字段:
  - productName, productionDate
  - satelliteId, targetTypes
  - browseUrl

#### 数据类型 12 - 目标样本数据 (ods_rs_target_sample_image)
- 关联字段: `task_id`
- 时间字段: `create_time`
- 主要字段:
  - sampleId, imageUrl
  - imageSize (width, height)
  - targetBox (type, centerX, centerY, angle)
  - sampleTime, targetState

### 使用目标关联的数据类型 (10, 11, 16)

这些数据类型使用关联表进行查询：- dataType 10: DWD_Fixed_Target_Rel - dataType 11: DWD_Mobile_Target_Rel - dataType 16: DWD_Area_Target_Rel

## API 使用说明

### 请求格式
```json
{
    "taskId": "101546159629142030",
    "start": "2022-01-01T00:00:00+08:00",
    "end": "2025-12-31T23:59:59+08:00",
    "currentDataType": 7,
    "dataTypes": [
        1, 2, 3, 4, 7, 9, 12
    ],
    "control": {
        "pageSize": 5,
        "pageNo": 1
    }
}
```

### 响应格式
```json
{
    "code": 200,
    "message": "success",
    "data": {
        "items": [
            {
                "Id": 12345,
                "dataId": 12345,
                "dataType": 7,
                "dataTypeName": "影像产品数据",
                "taskId": "101546159629142030",
                "satelliteId": "GF1",
                "imageStartDate": "2023-01-01T08:00:00+08:00",
                "fileName": "image_001.tif"
            }
        ],
        "pagination": {
            "total": 10,
            "page": 1,
            "pageSize": 5
        }
    }
}
```

## 关键逻辑说明

1. **任务关联查询**: 对于 dataTypes [7,2,3,4,1,9,12]，系统会直接查询原始数据表，使用说明:对于 dataTypes [7,2,3,4,1,9,12]，系统直接查询原始数据表，使用 task_id 字段进行关联

2. **时间过滤**: 不同类型的数据使用不同的时间字段进行过滤，确保正确的时间匹配

3. **字段映射**: 每个数据类型都有专门的字段映射，将数据库字段转换为前端需要的格式

4. **分页处理**: 支持分页查询，保持高性能的查询效率

## 代码实现

主要实现文件:
- `app/associated_retrieval/routes.py` - 任务关联查询逻辑
- `app/associated_retrieval/schemas.py` - 请求/响应数据结构
- `app/associated_retrieval/models.py` - 数据库模型定义

核心函数:
- `query_type_task_multi_target_association()` - 主入口函数
- `query_task_association_data()` - 任务关联数据处理
- `query_single_task_association_data()` - 单个数据类型处理

这个实现确保了所有数据类型的查询都遵循统一的模式，类似于 dataType 10 的目标关联逻辑。