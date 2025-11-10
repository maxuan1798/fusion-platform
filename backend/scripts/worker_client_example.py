"""
Worker客户端示例
展示如何注册Worker节点并上报心跳
参考GPUStack的Worker实现
"""
import requests
import time
import socket
import psutil
import logging
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class WorkerClient:
    """Worker客户端"""

    def __init__(self, server_url, node_name=None):
        self.server_url = server_url.rstrip('/')
        self.node_name = node_name or socket.gethostname()
        self.worker_id = None
        self.token = None

    def detect_gpus(self):
        """
        检测GPU信息
        这里提供一个模拟示例,实际应该使用pynvml等库
        """
        try:
            import pynvml
            pynvml.nvmlInit()
            device_count = pynvml.nvmlDeviceGetCount()

            gpus = []
            for i in range(device_count):
                handle = pynvml.nvmlDeviceGetHandleByIndex(i)
                name = pynvml.nvmlDeviceGetName(handle)
                memory_info = pynvml.nvmlDeviceGetMemoryInfo(handle)
                utilization = pynvml.nvmlDeviceGetUtilizationRates(handle)
                temperature = pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU)
                power = pynvml.nvmlDeviceGetPowerUsage(handle) / 1000.0  # mW to W

                gpus.append({
                    "gpu_id": i,
                    "gpu_name": name.decode('utf-8') if isinstance(name, bytes) else name,
                    "gpu_uuid": pynvml.nvmlDeviceGetUUID(handle).decode('utf-8'),
                    "total_memory": memory_info.total // (1024 * 1024),  # MB
                    "used_memory": memory_info.used // (1024 * 1024),  # MB
                    "free_memory": memory_info.free // (1024 * 1024),  # MB
                    "utilization": utilization.gpu,
                    "temperature": temperature,
                    "power_usage": power,
                    "status": "available" if utilization.gpu < 80 else "in_use"
                })

            pynvml.nvmlShutdown()
            return gpus

        except ImportError:
            logger.warning("pynvml not installed, using mock GPU data")
            # 返回模拟数据
            return [
                {
                    "gpu_id": 0,
                    "gpu_name": "NVIDIA A100-SXM4-80GB",
                    "gpu_uuid": "GPU-00000000-0000-0000-0000-000000000000",
                    "total_memory": 81920,  # 80GB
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
                    "gpu_uuid": "GPU-11111111-1111-1111-1111-111111111111",
                    "total_memory": 81920,
                    "used_memory": 512,
                    "free_memory": 81408,
                    "utilization": 2.0,
                    "temperature": 33.0,
                    "power_usage": 75.0,
                    "status": "available"
                }
            ]
        except Exception as e:
            logger.error(f"Error detecting GPUs: {e}")
            return []

    def collect_system_info(self):
        """收集系统信息"""
        cpu_count = psutil.cpu_count()
        cpu_usage = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')

        return {
            "cpu_count": cpu_count,
            "cpu_usage": cpu_usage,
            "total_memory": memory.total // (1024 * 1024),  # MB
            "used_memory": memory.used // (1024 * 1024),  # MB
            "free_memory": memory.available // (1024 * 1024),  # MB
            "disk_total": disk.total // (1024 * 1024 * 1024),  # GB
            "disk_used": disk.used // (1024 * 1024 * 1024),  # GB
            "disk_free": disk.free // (1024 * 1024 * 1024),  # GB
            "network_sent": 0,
            "network_recv": 0
        }

    def register(self, host_ip="127.0.0.1", port=8000, location=None, tags=None):
        """注册Worker节点"""
        logger.info(f"Registering worker {self.node_name}...")

        gpu_info = self.detect_gpus()
        system_info = self.collect_system_info()

        payload = {
            "node_name": self.node_name,
            "host_ip": host_ip,
            "port": port,
            "gpu_info": gpu_info,
            "system_info": system_info,
            "version": "1.0.0",
            "location": location,
            "tags": tags or ["training", "fusion"],
            "max_concurrent_tasks": 2
        }

        try:
            response = requests.post(
                f"{self.server_url}/api/workers/register",
                json=payload,
                timeout=30
            )

            if response.status_code == 201:
                data = response.json()
                if data['success']:
                    self.worker_id = data['data']['id']
                    self.token = data['data'].get('token')
                    logger.info(f"Worker registered successfully with ID: {self.worker_id}")
                    return True
                else:
                    logger.error(f"Registration failed: {data['message']}")
                    return False
            else:
                logger.error(f"Registration failed with status {response.status_code}")
                return False

        except Exception as e:
            logger.error(f"Error during registration: {e}")
            return False

    def send_heartbeat(self):
        """发送心跳"""
        if not self.worker_id:
            logger.error("Worker not registered, cannot send heartbeat")
            return False

        gpu_info = self.detect_gpus()
        system_resources = self.collect_system_info()

        # 计算当前任务数 (这里模拟,实际应该追踪真实任务)
        busy_gpus = len([g for g in gpu_info if g['status'] == 'in_use'])
        current_tasks = min(busy_gpus, 2)  # 假设最多2个并发任务

        # 根据任务数确定状态
        if current_tasks >= 2:
            status = "busy"
        elif current_tasks > 0:
            status = "online"
        else:
            status = "online"

        payload = {
            "status": status,
            "current_tasks": current_tasks,
            "gpu_info": gpu_info,
            "system_resources": system_resources
        }

        try:
            response = requests.post(
                f"{self.server_url}/api/workers/{self.worker_id}/heartbeat",
                json=payload,
                timeout=10
            )

            if response.status_code == 200:
                logger.debug(f"Heartbeat sent successfully at {datetime.now()}")
                return True
            else:
                logger.warning(f"Heartbeat failed with status {response.status_code}")
                return False

        except Exception as e:
            logger.error(f"Error sending heartbeat: {e}")
            return False

    def start(self, host_ip="127.0.0.1", port=8000, location=None, tags=None):
        """启动Worker客户端"""
        # 注册
        if not self.register(host_ip, port, location, tags):
            logger.error("Failed to register worker, exiting...")
            return

        logger.info("Worker started, sending heartbeats every 30 seconds...")

        # 心跳循环
        try:
            while True:
                time.sleep(30)  # 每30秒发送一次心跳
                self.send_heartbeat()

        except KeyboardInterrupt:
            logger.info("Worker stopped by user")
        except Exception as e:
            logger.error(f"Worker crashed: {e}")
            raise


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description="Fusion Platform Worker Client")
    parser.add_argument("--server-url", default="http://localhost:8000",
                        help="Server URL (default: http://localhost:8000)")
    parser.add_argument("--node-name", default=None,
                        help="Worker node name (default: hostname)")
    parser.add_argument("--host-ip", default="127.0.0.1",
                        help="Worker host IP (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000,
                        help="Worker port (default: 8000)")
    parser.add_argument("--location", default=None,
                        help="Worker location")
    parser.add_argument("--tags", default="training,fusion",
                        help="Worker tags (comma-separated)")

    args = parser.parse_args()

    tags = [t.strip() for t in args.tags.split(',')] if args.tags else []

    # 创建并启动Worker客户端
    worker = WorkerClient(args.server_url, args.node_name)
    worker.start(
        host_ip=args.host_ip,
        port=args.port,
        location=args.location,
        tags=tags
    )


if __name__ == "__main__":
    main()
