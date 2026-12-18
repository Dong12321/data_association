#!/usr/bin/env python3
"""
测试任务关联查询功能
测试 dataTypes 7,2,3,4,1,9,12 等使用task_id直接关联的数据类型
"""

import json
import requests
import sys
from datetime import datetime

def test_task_association():
    """测试任务关联查询"""

    # 测试配置
    base_url = "http://localhost:5000"  # 请替换为实际的服务器地址
    endpoint = f"{base_url}/task-multi-target"

    # 测试数据 - 类似您提供的示例
    test_payload = {
        "taskId": "101546159629142030",
        "start": "2022-01-01T00:00:00+08:00",
        "end": "2025-12-31T23:59:59+08:00",
        "currentDataType": 7,
        "dataTypes": [
            7  # EO影像数据
        ],
        "filter": {
            "Date_": [
                "2022-09-09 00:00:00",
                "2026-10-17 00:00:00"
            ]
        },
        "control": {
            "pageSize": 5,
            "pageNo": 1
        }
    }

    print("测试任务关联查询接口...")
    print(f"Endpoint: {endpoint}")
    print(f"Payload: {json.dumps(test_payload, indent=2, ensure_ascii=False)}")

    try:
        # 发送请求
        response = requests.post(
            endpoint,
            json=test_payload,
            headers={"Content-Type": "application/json"}
        )

        print(f"\nHTTP状态码: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            print("✅ 请求成功!")
            print(f"响应结果: {json.dumps(result, indent=2, ensure_ascii=False)}")

            # 验证返回的数据结构
            if "data" in result and "items" in result["data"]:
                items = result["data"]["items"]
                print(f"\n📊 查询结果统计:")
                print(f"  - 总记录数: {result['data']['pagination']['total']}")
                print(f"  - 当前页记录数: {len(items)}")
                print(f"  - 当前页码: {result['data']['pagination']['page']}")
                print(f"  - 每页大小: {result['data']['pagination']['pageSize']}")

                # 检查数据类型
                if items:
                    for i, item in enumerate(items[:3]):  # 只显示前3条
                        print(f"\n📄 记录 {i+1}:")
                        print(f"  - dataType: {item.get('dataType')}")
                        print(f"  - dataTypeName: {item.get('dataTypeName')}")
                        print(f"  - taskId: {item.get('taskId')}")
                        print(f"  - dataId: {item.get('dataId')}")

                        # 检查特定数据类型的字段
                        if item.get('dataType') == 7:  # 影像数据
                            print(f"  - satelliteId: {item.get('satelliteId')}")
                            print(f"  - imageStartDate: {item.get('imageStartDate')}")
                            print(f"  - fileName: {item.get('fileName')}")
                else:
                    print("⚠️  没有找到数据")

            else:
                print("❌ 返回的数据结构不正确")

        else:
            print(f"❌ 请求失败，状态码: {response.status_code}")
            print(f"响应内容: {response.text}")

    except requests.exceptions.ConnectionError:
        print("❌ 无法连接到服务器，请确保服务正在运行")
        print("请启动 Flask 应用后再运行此测试脚本")
    except Exception as e:
        print(f"❌ 发生错误: {e}")
        import traceback
        traceback.print_exc()

def test_multiple_data_types():
    """测试多个数据类型"""

    base_url = "http://localhost:5000"
    endpoint = f"{base_url}/task-multi-target"

    # 测试多个数据类型
    test_payload = {
        "taskId": "101546159629142030",
        "start": "2022-01-01T00:00:00+08:00",
        "end": "2025-12-31T23:59:59+08:00",
        "currentDataType": 1,  # 使用测绘产品作为当前类型
        "dataTypes": [
            1,    # 测绘产品数据
            7,    # EO影像数据
            9,    # 综合情报产品
            12    # 目标样本数据
        ],
        "control": {
            "pageSize": 10,
            "pageNo": 1
        }
    }

    print("\n" + "="*50)
    print("测试多个数据类型查询...")
    print(f"Payload: {json.dumps(test_payload, indent=2, ensure_ascii=False)}")

    try:
        response = requests.post(
            endpoint,
            json=test_payload,
            headers={"Content-Type": "application/json"}
        )

        if response.status_code == 200:
            result = response.json()
            print("✅ 多数据类型查询成功!")
            items = result["data"]["items"]

            # 按数据类型分组统计
            type_counts = {}
            for item in items:
                dt = item.get('dataTypeName')
                type_counts[dt] = type_counts.get(dt, 0) + 1

            print(f"\n📊 按数据类型统计:")
            for data_type, count in type_counts.items():
                print(f"  - {data_type}: {count} 条")

        else:
            print(f"❌ 多数据类型查询失败: {response.status_code}")
            print(f"响应内容: {response.text}")

    except Exception as e:
        print(f"❌ 多数据类型测试发生错误: {e}")

if __name__ == "__main__":
    print("🔧 开始测试任务关联查询功能...")
    print(f"测试时间: {datetime.now()}")
    print("="*60)

    # 测试单个数据类型 (7 - EO影像)
    test_task_association()

    # 测试多个数据类型
    test_multiple_data_types()

    print("\n✅ 测试完成")
    print("="*60)