"""
FusionClient - 融合平台客户端
基于 Flask 和 Nacos 构建的微服务客户端，支持配置管理和服务发现
"""

# 导入Flask库，用于构建web应用
from flask import Flask, jsonify
import logging
import os
import time
import subprocess
import json

# 导入NacosClient，用于与Nacos服务器交互，实现配置管理和服务发现功能
try:
    from nacos import NacosClient
except ImportError:
    print("请安装 nacos-sdk-python: pip install nacos-sdk-python")
    exit(1)

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 初始化Flask应用实例
app = Flask(__name__)

# Nacos 配置 - 从环境变量或默认值获取
SERVER_ADDRESSES = os.getenv("NACOS_SERVER", "localhost:22223")
NAMESPACE = os.getenv("NACOS_NAMESPACE", "public")
USERNAME = os.getenv("NACOS_USERNAME", "nacos")
PASSWORD = os.getenv("NACOS_PASSWORD", "nacos")

# 服务配置
SERVICE_NAME = os.getenv("SERVICE_NAME", "fusion-client-service")
SERVICE_IP = os.getenv("SERVICE_IP", "localhost")
SERVICE_PORT = int(os.getenv("SERVICE_PORT", "5000"))  # 用于 Nacos 服务注册的主机端口
APP_PORT = int(os.getenv("APP_PORT", os.getenv("SERVICE_PORT", "5000")))  # 应用实际监听的任务端口

def get_gpu_info():
    """获取 GPU 信息"""
    try:
        # 使用 nvidia-smi 获取 GPU 信息
        result = subprocess.run([
            'nvidia-smi', 
            '--query-gpu=name,driver_version,memory.total',
            '--format=csv,noheader,nounits'
        ], capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0:
            gpu_lines = result.stdout.strip().split('\n')
            gpu_info = []
            for line in gpu_lines:
                if line.strip():
                    parts = [part.strip() for part in line.split(',')]
                    if len(parts) >= 3:
                        gpu_info.append({
                            'name': parts[0],
                            'driver_version': parts[1],
                            'memory_total': parts[2]
                        })
            return gpu_info
        else:
            logger.warning("nvidia-smi 执行失败，可能没有安装 NVIDIA 驱动或无 GPU")
            return []
    except subprocess.TimeoutExpired:
        logger.error("nvidia-smi 执行超时")
        return []
    except FileNotFoundError:
        logger.warning("未找到 nvidia-smi 命令，可能未安装 NVIDIA 驱动")
        return []
    except Exception as e:
        logger.error(f"获取 GPU 信息失败: {e}")
        return []

def get_gpu_group():
    """根据 GPU 类型生成服务分组"""
    gpu_info = get_gpu_info()
    
    if not gpu_info:
        return "CPU_GROUP"
    
    # 获取第一个 GPU 的名称作为分组依据
    gpu_name = gpu_info[0]['name'].upper()
    
    # 根据 GPU 型号设置分组
    if 'RTX 4090' in gpu_name or 'RTX4090' in gpu_name:
        return "RTX4090_GROUP"
    elif 'RTX 4080' in gpu_name or 'RTX4080' in gpu_name:
        return "RTX4080_GROUP"
    elif 'RTX 3090' in gpu_name or 'RTX3090' in gpu_name:
        return "RTX3090_GROUP"
    elif 'RTX 3080' in gpu_name or 'RTX3080' in gpu_name:
        return "RTX3080_GROUP"
    elif 'RTX' in gpu_name:
        return "RTX_GROUP"
    elif 'GTX' in gpu_name:
        return "GTX_GROUP"
    elif 'A100' in gpu_name:
        return "A100_GROUP"
    elif 'V100' in gpu_name:
        return "V100_GROUP"
    elif 'T4' in gpu_name:
        return "T4_GROUP"
    elif 'TESLA' in gpu_name:
        return "TESLA_GROUP"
    elif 'QUADRO' in gpu_name:
        return "QUADRO_GROUP"
    else:
        return "L40"

# 获取 GPU 分组
GPU_GROUP = get_gpu_group()
SERVICE_GROUP = os.getenv("SERVICE_GROUP", GPU_GROUP)

# 初始化 Nacos 客户端
try:
    client = NacosClient(
        server_addresses=SERVER_ADDRESSES, 
        namespace=NAMESPACE, 
        username=USERNAME, 
        password=PASSWORD
    )
    logger.info(f"成功连接到 Nacos 服务器: {SERVER_ADDRESSES}")
except Exception as e:
    logger.error(f"连接 Nacos 服务器失败: {e}")
    client = None


@app.route('/')
def hello_world():
    """主页路由，展示来自Nacos的配置信息"""
    config_data = app.config.get("fusion_config", "未找到配置")
    gpu_info = get_gpu_info()
    
    return jsonify({
        "message": "FusionClient 运行中",
        "service": SERVICE_NAME,
        "service_group": SERVICE_GROUP,
        "gpu_info": gpu_info,
        "config_from_nacos": config_data,
        "registered_port": SERVICE_PORT,  # Nacos 注册端口
        "listening_port": APP_PORT,       # 应用监听端口
        "timestamp": time.time()
    })


@app.route('/health')
def health_check():
    """健康检查端点"""
    return jsonify({
        "status": "healthy",
        "service": SERVICE_NAME,
        "nacos_connected": client is not None
    })


@app.route('/config')
def get_config():
    """获取当前配置信息"""
    return jsonify({
        "config": app.config.get("fusion_config", {}),
        "server": SERVER_ADDRESSES,
        "namespace": NAMESPACE,
        "service_group": SERVICE_GROUP,
        "registered_port": SERVICE_PORT,
        "listening_port": APP_PORT
    })


@app.route('/gpu')
def get_gpu_status():
    """获取 GPU 状态信息"""
    gpu_info = get_gpu_info()
    return jsonify({
        "gpu_count": len(gpu_info),
        "gpu_group": SERVICE_GROUP,
        "gpu_details": gpu_info
    })


def config_callback(config_info):
    """配置变更回调函数"""
    logger.info(f"配置已更新: {config_info}")
    app.config.update(fusion_config=config_info['content'])


def init():
    """初始化函数 - 注册服务和配置监听"""
    if not client:
        logger.error("Nacos 客户端未初始化，跳过服务注册")
        return

    try:
        # 服务注册：向 Nacos 注册主机端口，供其他服务发现和访问
        client.add_naming_instance(
            service_name=SERVICE_NAME, 
            ip=SERVICE_IP, 
            port=SERVICE_PORT,  # 使用主机端口注册到 Nacos
            group_name=SERVICE_GROUP  # 使用 GPU 类型作为分组
        )
        logger.info(f"服务已注册到 Nacos: {SERVICE_NAME} @ {SERVICE_IP}:{SERVICE_PORT}")
        logger.info(f"服务分组: {SERVICE_GROUP}")
        logger.info(f"应用实际监听端口: {APP_PORT}")

        # 配置管理
        data_id = 'fusion-platform-config'
        group = 'DEFAULT_GROUP'

        # 从Nacos获取初始配置
        try:
            initial_config = client.get_config(data_id=data_id, group=group)
            app.config.update(fusion_config=initial_config)
            logger.info("已获取初始配置")
        except Exception as e:
            logger.warning(f"获取初始配置失败: {e}")
            app.config.update(fusion_config="默认配置")

        # 添加配置监听器
        client.add_config_watcher(
            data_id=data_id, 
            group=group,
            cb=config_callback
        )
        logger.info("配置监听器已添加")

    except Exception as e:
        logger.error(f"初始化失败: {e}")


if __name__ == '__main__':
    logger.info("启动 FusionClient...")
    logger.info(f"检测到的 GPU 分组: {SERVICE_GROUP}")
    logger.info(f"Nacos 注册端口: {SERVICE_PORT}")
    logger.info(f"应用监听端口: {APP_PORT}")
    
    # 显示 GPU 信息
    gpu_info = get_gpu_info()
    if gpu_info:
        logger.info(f"检测到 {len(gpu_info)} 个 GPU:")
        for i, gpu in enumerate(gpu_info):
            logger.info(f"  GPU {i}: {gpu['name']} ({gpu['memory_total']}MB)")
    else:
        logger.info("未检测到 GPU 或 nvidia-smi 不可用")
    
    init()
    app.run(host='0.0.0.0', port=APP_PORT, debug=True)  # 使用任务端口启动应用
