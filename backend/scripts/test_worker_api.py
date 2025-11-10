"""
Worker API 测试脚本
验证所有 Worker 相关的 API 接口
"""
import requests
import json
import time

BASE_URL = "http://localhost:8000"


def test_register_worker():
    """测试注册 Worker"""
    print("\n=== 测试注册 Worker ===")

    payload = {
        "node_name": "test-gpu-node-01",
        "host_ip": "127.0.0.1",
        "port": 8000,
        "gpu_info": [
            {
                "gpu_id": 0,
                "gpu_name": "NVIDIA A100-SXM4-80GB",
                "gpu_uuid": "GPU-test-0000",
                "total_memory": 81920,
                "used_memory": 1024,
                "free_memory": 80896,
                "utilization": 5.0,
                "temperature": 35.0,
                "power_usage": 80.0,
                "status": "available"
            },
            {
                "gpu_id": 1,
                "gpu_name": "NVIDIA A100-SXM4-80GB",
                "gpu_uuid": "GPU-test-0001",
                "total_memory": 81920,
                "used_memory": 512,
                "free_memory": 81408,
                "utilization": 2.0,
                "temperature": 33.0,
                "power_usage": 75.0,
                "status": "available"
            }
        ],
        "system_info": {
            "cpu_count": 64,
            "cpu_usage": 25.0,
            "total_memory": 524288,
            "used_memory": 100000,
            "free_memory": 424288,
            "disk_total": 1000,
            "disk_used": 200,
            "disk_free": 800
        },
        "version": "1.0.0",
        "location": "测试数据中心",
        "tags": ["test", "training", "fusion"],
        "max_concurrent_tasks": 2
    }

    response = requests.post(
        f"{BASE_URL}/api/dashboard/workers/register",
        json=payload
    )

    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")

    if response.status_code == 201:
        data = response.json()
        if data['success']:
            return data['data']['id']

    return None


def test_get_workers():
    """测试获取 Worker 列表"""
    print("\n=== 测试获取 Worker 列表 ===")

    response = requests.get(f"{BASE_URL}/api/dashboard/workers")

    print(f"Status: {response.status_code}")
    data = response.json()
    print(f"Success: {data['success']}")
    print(f"Worker 数量: {len(data['data'])}")

    if data['data']:
        print("\nWorker 列表:")
        for worker in data['data']:
            print(f"  - {worker['node_name']} ({worker['host_ip']}:{worker['port']}) - {worker['status']}")


def test_get_worker(worker_id):
    """测试获取 Worker 详情"""
    print(f"\n=== 测试获取 Worker {worker_id} 详情 ===")

    response = requests.get(f"{BASE_URL}/api/dashboard/workers/{worker_id}")

    print(f"Status: {response.status_code}")
    data = response.json()
    print(f"Success: {data['success']}")

    if data['success']:
        worker = data['data']
        print(f"\nWorker 信息:")
        print(f"  节点名称: {worker['node_name']}")
        print(f"  主机地址: {worker['host_ip']}:{worker['port']}")
        print(f"  状态: {worker['status']}")
        print(f"  GPU 数量: {worker['gpu_count']}")
        print(f"  当前任务: {worker['current_tasks']}/{worker['max_concurrent_tasks']}")
        print(f"  位置: {worker.get('location', '-')}")
        print(f"  标签: {', '.join(worker.get('tags', []))}")


def test_heartbeat(worker_id):
    """测试发送心跳"""
    print(f"\n=== 测试 Worker {worker_id} 心跳 ===")

    payload = {
        "status": "online",
        "current_tasks": 1,
        "gpu_info": [
            {
                "gpu_id": 0,
                "gpu_name": "NVIDIA A100-SXM4-80GB",
                "gpu_uuid": "GPU-test-0000",
                "total_memory": 81920,
                "used_memory": 10240,  # 增加了使用量
                "free_memory": 71680,
                "utilization": 45.0,  # 增加了利用率
                "temperature": 55.0,
                "power_usage": 250.0,
                "status": "in_use"  # 状态改为使用中
            },
            {
                "gpu_id": 1,
                "gpu_name": "NVIDIA A100-SXM4-80GB",
                "gpu_uuid": "GPU-test-0001",
                "total_memory": 81920,
                "used_memory": 512,
                "free_memory": 81408,
                "utilization": 2.0,
                "temperature": 33.0,
                "power_usage": 75.0,
                "status": "available"
            }
        ],
        "system_resources": {
            "cpu_count": 64,
            "cpu_usage": 35.0,
            "total_memory": 524288,
            "used_memory": 150000,
            "free_memory": 374288,
            "disk_total": 1000,
            "disk_used": 220,
            "disk_free": 780
        }
    }

    response = requests.post(
        f"{BASE_URL}/api/dashboard/workers/{worker_id}/heartbeat",
        json=payload
    )

    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")


def test_get_stats():
    """测试获取统计信息"""
    print("\n=== 测试获取统计信息 ===")

    response = requests.get(f"{BASE_URL}/api/dashboard/workers/stats")

    print(f"Status: {response.status_code}")
    data = response.json()

    if data['success']:
        stats = data['data']
        print(f"\n统计信息:")
        print(f"  总节点数: {stats['total']}")
        print(f"  在线节点: {stats['online']}")
        print(f"  繁忙节点: {stats['busy']}")
        print(f"  离线节点: {stats['offline']}")
        print(f"  总 GPU 数: {stats['total_gpus']}")
        print(f"  可用 GPU: {stats['available_gpus']}")


def test_assign_task(worker_id):
    """测试分配任务"""
    print(f"\n=== 测试分配任务到 Worker {worker_id} ===")

    payload = {
        "task_id": 999,
        "task_type": "fusion",
        "gpu_indexes": [0, 1],
        "resource_requirements": {
            "gpus": 2,
            "memory": "60GB"
        }
    }

    response = requests.post(
        f"{BASE_URL}/api/dashboard/workers/{worker_id}/assign-task",
        json=payload
    )

    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")


def test_complete_task(worker_id):
    """测试完成任务"""
    print(f"\n=== 测试完成任务 Worker {worker_id} ===")

    payload = {
        "task_id": 999,
        "task_type": "fusion"
    }

    response = requests.post(
        f"{BASE_URL}/api/dashboard/workers/{worker_id}/complete-task",
        json=payload
    )

    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")


def test_update_status(worker_id):
    """测试更新状态"""
    print(f"\n=== 测试更新 Worker {worker_id} 状态 ===")

    payload = {
        "status": "maintenance"
    }

    response = requests.patch(
        f"{BASE_URL}/api/dashboard/workers/{worker_id}/status",
        json=payload
    )

    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")


def test_delete_worker(worker_id):
    """测试删除 Worker"""
    print(f"\n=== 测试删除 Worker {worker_id} ===")

    response = requests.delete(f"{BASE_URL}/api/dashboard/workers/{worker_id}")

    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")


def main():
    """运行所有测试"""
    print("=" * 50)
    print("  Worker API 测试")
    print("=" * 50)

    try:
        # 1. 注册 Worker
        worker_id = test_register_worker()
        if not worker_id:
            print("\n❌ Worker 注册失败")
            return

        print(f"\n✓ Worker 已注册, ID: {worker_id}")
        time.sleep(1)

        # 2. 获取 Worker 列表
        test_get_workers()
        time.sleep(1)

        # 3. 获取 Worker 详情
        test_get_worker(worker_id)
        time.sleep(1)

        # 4. 发送心跳
        test_heartbeat(worker_id)
        time.sleep(1)

        # 5. 获取统计信息
        test_get_stats()
        time.sleep(1)

        # 6. 分配任务
        test_assign_task(worker_id)
        time.sleep(1)

        # 7. 获取更新后的详情
        test_get_worker(worker_id)
        time.sleep(1)

        # 8. 完成任务
        test_complete_task(worker_id)
        time.sleep(1)

        # 9. 更新状态
        test_update_status(worker_id)
        time.sleep(1)

        # 10. 恢复在线状态
        payload = {"status": "online"}
        requests.patch(f"{BASE_URL}/api/dashboard/workers/{worker_id}/status", json=payload)
        time.sleep(1)

        # 11. 删除 Worker
        test_delete_worker(worker_id)

        print("\n" + "=" * 50)
        print("  ✓ 所有测试完成!")
        print("=" * 50)

    except requests.exceptions.ConnectionError:
        print("\n❌ 无法连接到服务器")
        print("请确保后端服务正在运行: python app.py")
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")


if __name__ == "__main__":
    main()
