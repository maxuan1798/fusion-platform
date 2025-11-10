#!/usr/bin/env python3
"""
测试任务分发端到端流程
"""
import requests
import json
import time
import sys
from typing import Dict, Any


class TaskDistributionTester:
    """任务分发测试器"""

    def __init__(self, base_url: str = "http://localhost:8001"):
        self.base_url = base_url

    def test_worker_registration(self) -> bool:
        """测试Worker注册"""
        print("\n=== 测试Worker注册 ===")
        try:
            # 检查Worker列表
            response = requests.get(f"{self.base_url}/api/workers")
            if response.status_code == 200:
                data = response.json()
                workers = data.get('data', [])
                print(f"当前在线Worker数量: {len(workers)}")
                for worker in workers:
                    print(f"  - {worker['node_name']} (ID: {worker['id']}, 状态: {worker['status']})")
                return len(workers) > 0
            else:
                print(f"获取Worker列表失败: {response.status_code}")
                return False
        except Exception as e:
            print(f"测试Worker注册失败: {e}")
            return False

    def test_create_fusion_task(self) -> Dict[str, Any]:
        """测试创建融合任务"""
        print("\n=== 测试创建融合任务 ===")
        try:
            task_data = {
                "task_name": "测试融合任务",
                "pivot_model_id": 1,
                "pivot_model_name": "Qwen-7B-Chat",
                "source_models": [
                    {
                        "model_name": "Mistral-7B-Instruct",
                        "domain": "general",
                        "weight": 0.5
                    },
                    {
                        "model_name": "Llama-7B-Chat",
                        "domain": "code",
                        "weight": 0.5
                    }
                ],
                "fusion_strategy": "unified",
                "dataset_id": "infifusion-mix",
                "dataset_name": "InfiFusion-Mix",
                "parameters": {
                    "learning_rate": 1e-5,
                    "epochs": 3,
                    "batch_size": 4,
                    "max_length": 2048
                }
            }

            response = requests.post(f"{self.base_url}/api/fusion/tasks", json=task_data)
            if response.status_code == 200:
                data = response.json()
                task_info = data.get('data', {})
                print(f"任务创建成功: ID={task_info.get('id')}, 名称={task_info.get('task_name')}")
                return task_info
            else:
                print(f"任务创建失败: {response.status_code}")
                print(f"响应: {response.text}")
                return {}
        except Exception as e:
            print(f"测试创建融合任务失败: {e}")
            return {}

    def test_start_fusion_task(self, task_id: int) -> bool:
        """测试启动融合任务"""
        print(f"\n=== 测试启动融合任务 (ID: {task_id}) ===")
        try:
            response = requests.post(f"{self.base_url}/api/fusion/tasks/{task_id}/start")
            if response.status_code == 200:
                data = response.json()
                print(f"任务启动成功: {data.get('message')}")
                print(f"任务状态: {data.get('data', {}).get('status')}")
                return True
            else:
                print(f"任务启动失败: {response.status_code}")
                print(f"响应: {response.text}")
                return False
        except Exception as e:
            print(f"测试启动融合任务失败: {e}")
            return False

    def test_task_status(self, task_id: int) -> bool:
        """测试任务状态查询"""
        print(f"\n=== 测试任务状态查询 (ID: {task_id}) ===")
        try:
            response = requests.get(f"{self.base_url}/api/fusion/tasks/{task_id}")
            if response.status_code == 200:
                data = response.json()
                task_info = data.get('data', {})
                print(f"任务状态: {task_info.get('status')}")
                print(f"任务进度: {task_info.get('progress', 0)}%")
                print(f"创建时间: {task_info.get('created_at')}")
                return True
            else:
                print(f"查询任务状态失败: {response.status_code}")
                return False
        except Exception as e:
            print(f"测试任务状态查询失败: {e}")
            return False

    def test_worker_api(self, worker_host: str = "localhost", worker_port: int = 8002) -> bool:
        """测试Worker API"""
        print(f"\n=== 测试Worker API ({worker_host}:{worker_port}) ===")
        try:
            # 健康检查
            response = requests.get(f"http://{worker_host}:{worker_port}/api/health", timeout=5)
            if response.status_code == 200:
                data = response.json()
                print(f"Worker健康检查: {data.get('message')}")
                print(f"Worker信息: {data.get('data')}")
                return True
            else:
                print(f"Worker健康检查失败: {response.status_code}")
                return False
        except Exception as e:
            print(f"测试Worker API失败: {e}")
            return False

    def run_all_tests(self):
        """运行所有测试"""
        print("开始任务分发端到端测试...")

        # 1. 测试Worker注册
        if not self.test_worker_registration():
            print("❌ Worker注册测试失败 - 请确保有Worker在线")
            return

        # 2. 测试Worker API
        if not self.test_worker_api():
            print("❌ Worker API测试失败 - 请确保Worker API服务器正在运行")
            return

        # 3. 测试创建融合任务
        task_info = self.test_create_fusion_task()
        if not task_info:
            print("❌ 创建融合任务测试失败")
            return

        task_id = task_info.get('id')
        if not task_id:
            print("❌ 无法获取任务ID")
            return

        # 4. 测试启动融合任务
        if not self.test_start_fusion_task(task_id):
            print("❌ 启动融合任务测试失败")
            return

        # 5. 测试任务状态查询
        if not self.test_task_status(task_id):
            print("❌ 任务状态查询测试失败")
            return

        print("\n✅ 所有测试通过！任务分发端到端流程正常")

        # 等待一段时间后再次检查任务状态
        print("\n等待10秒后再次检查任务状态...")
        time.sleep(10)
        self.test_task_status(task_id)


if __name__ == "__main__":
    # 检查命令行参数
    base_url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8001"

    tester = TaskDistributionTester(base_url)
    tester.run_all_tests()