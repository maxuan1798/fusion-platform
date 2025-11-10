"""
API 测试脚本
用于快速测试所有 API 端点
"""
import requests
import json
from typing import Dict, Any

BASE_URL = "http://localhost:8000"


def print_response(response: requests.Response):
    """打印响应信息"""
    print(f"Status Code: {response.status_code}")
    try:
        print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    except:
        print(f"Response: {response.text}")
    print("-" * 80)


def test_health_check():
    """测试健康检查"""
    print("\n1. 测试健康检查")
    response = requests.get(f"{BASE_URL}/health")
    print_response(response)


def test_get_models():
    """测试获取模型列表"""
    print("\n2. 测试获取模型列表")
    response = requests.get(f"{BASE_URL}/api/models")
    print_response(response)


def test_get_models_by_architecture():
    """测试按架构筛选模型"""
    print("\n3. 测试按架构筛选模型 (Qwen)")
    response = requests.get(f"{BASE_URL}/api/models?architecture=Qwen")
    print_response(response)


def test_get_models_by_status():
    """测试按状态筛选模型"""
    print("\n4. 测试按状态筛选模型 (ready)")
    response = requests.get(f"{BASE_URL}/api/models?status=ready")
    print_response(response)


def test_search_models():
    """测试搜索模型"""
    print("\n5. 测试搜索模型 (关键词: math)")
    response = requests.get(f"{BASE_URL}/api/models?keyword=math")
    print_response(response)


def test_get_model_detail():
    """测试获取模型详情"""
    print("\n6. 测试获取模型详情 (ID: 1)")
    response = requests.get(f"{BASE_URL}/api/models/1")
    print_response(response)


def test_import_huggingface():
    """测试从 Hugging Face 导入"""
    print("\n7. 测试从 Hugging Face 导入模型")
    data = {
        "repoUrl": "https://huggingface.co/Qwen/Qwen-7B",
        "version": "main",
        "alias": "Qwen-7B-Test",
    }
    response = requests.post(f"{BASE_URL}/api/models/import/huggingface", json=data)
    print_response(response)


def test_import_local():
    """测试从本地导入"""
    print("\n8. 测试从本地导入模型")
    data = {
        "filePath": "/models/test-model",
        "modelName": "Test-Local-Model",
        "architecture": "Qwen",
        "parameters": "7B",
    }
    response = requests.post(f"{BASE_URL}/api/models/import/local", json=data)
    print_response(response)


def test_update_model():
    """测试更新模型"""
    print("\n9. 测试更新模型 (ID: 1)")
    data = {"description": "这是一个更新后的描述", "tags": ["test", "updated"]}
    response = requests.put(f"{BASE_URL}/api/models/1", json=data)
    print_response(response)


def test_update_model_status():
    """测试更新模型状态"""
    print("\n10. 测试更新模型状态 (ID: 4, status: ready)")
    data = {"status": "ready"}
    response = requests.patch(f"{BASE_URL}/api/models/4/status", json=data)
    print_response(response)


def test_get_statistics():
    """测试获取统计信息"""
    print("\n11. 测试获取统计信息")
    response = requests.get(f"{BASE_URL}/api/models/statistics")
    print_response(response)


def test_delete_model():
    """测试删除模型"""
    print("\n12. 测试删除模型 (注意: 这会真的删除数据!)")
    # 注释掉以防误删除
    # model_id = 999  # 使用不存在的 ID 测试
    # response = requests.delete(f"{BASE_URL}/api/models/{model_id}")
    # print_response(response)
    print("跳过删除测试（避免误删除数据）")
    print("-" * 80)


def main():
    """主函数"""
    print("=" * 80)
    print("Fusion Platform API 测试")
    print("=" * 80)

    try:
        # 基础测试
        test_health_check()
        test_get_models()
        test_get_models_by_architecture()
        test_get_models_by_status()
        test_search_models()
        test_get_model_detail()

        # 导入测试
        test_import_huggingface()
        test_import_local()

        # 更新测试
        test_update_model()
        test_update_model_status()

        # 统计测试
        test_get_statistics()

        # 删除测试（已注释）
        test_delete_model()

        print("\n" + "=" * 80)
        print("所有测试完成!")
        print("=" * 80)

    except requests.exceptions.ConnectionError:
        print("\n错误: 无法连接到服务器!")
        print(f"请确保后端服务已启动: python app.py")
        print(f"服务地址: {BASE_URL}")
    except Exception as e:
        print(f"\n错误: {e}")


if __name__ == "__main__":
    main()
