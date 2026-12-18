#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试外部MGRS API包装器
"""

import requests
import json

# API基础URL
BASE_URL = "http://localhost:5000"  # 请根据您的实际服务地址修改

# 测试外部MGRS API包装器
def test_external_mgrs_api():
    """测试外部MGRS API包装器"""
    print("正在测试外部MGRS API包装器...")

    # 测试数据
    test_data = {
        "mgrs": "48PUP",  # 示例MGRS网格码
        "dataType": [1, 2, 7],  # 示例数据类型
        "control": {
            "pageNo": 1,
            "pageSize": 10
        }
    }

    try:
        # 发送POST请求到外部API包装器端点
        response = requests.post(
            f"{BASE_URL}/api/v1/associated-retrieval/mgrs/external",
            json=test_data,
            headers={"Content-Type": "application/json"}
        )

        print(f"状态码: {response.status_code}")
        print(f"响应头: {dict(response.headers)}")

        if response.status_code == 200:
            try:
                result = response.json()
                print("成功获取响应数据:")
                print(json.dumps(result, indent=2, ensure_ascii=False))
            except ValueError:
                print(f"响应内容（非JSON）: {response.text}")
        else:
            print(f"请求失败: {response.text}")

    except requests.exceptions.ConnectionError:
        print("错误: 无法连接到服务器，请确保服务正在运行")
    except requests.exceptions.Timeout:
        print("错误: 请求超时")
    except Exception as e:
        print(f"发生错误: {str(e)}")

# 测试本地MGRS API（用于对比）
def test_local_mgrs_api():
    """测试本地MGRS API"""
    print("\n正在测试本地MGRS API（用于对比）...")

    # 测试数据
    test_data = {
        "mgrs": "48PUP",  # 示例MGRS网格码
        "dataType": [1, 2, 7],  # 示例数据类型
        "control": {
            "pageNo": 1,
            "pageSize": 10
        }
    }

    try:
        # 发送POST请求到本地MGRS端点
        response = requests.post(
            f"{BASE_URL}/api/v1/associated-retrieval/mgrs",
            json=test_data,
            headers={"Content-Type": "application/json"}
        )

        print(f"状态码: {response.status_code}")

        if response.status_code == 200:
            try:
                result = response.json()
                print("成功获取响应数据:")
                print(json.dumps(result, indent=2, ensure_ascii=False))
            except ValueError:
                print(f"响应内容（非JSON）: {response.text}")
        else:
            print(f"请求失败: {response.text}")

    except requests.exceptions.ConnectionError:
        print("错误: 无法连接到服务器，请确保服务正在运行")
    except requests.exceptions.Timeout:
        print("错误: 请求超时")
    except Exception as e:
        print(f"发生错误: {str(e)}")

if __name__ == "__main__":
    print("=" * 50)
    print("MGRS API 测试脚本")
    print("=" * 50)

    # 测试外部API包装器
    test_external_mgrs_api()

    # 测试本地API（可选）
    # test_local_mgrs_api()

    print("\n测试完成!")
    print("=" * 50)