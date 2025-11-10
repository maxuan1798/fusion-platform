#!/usr/bin/env python3
"""
Worker 客户端 CLI 工具

提供命令行接口来管理 Worker 客户端
"""
import argparse
import logging
import sys
import os
from pathlib import Path

from .config import WorkerConfig
from .worker import Worker
from .collector import StatusCollector, format_bytes, format_percent


def setup_logging(verbose: bool = False):
    """
    配置日志

    Args:
        verbose: 是否显示详细日志
    """
    level = logging.DEBUG if verbose else logging.INFO

    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('worker.log')
        ]
    )


def cmd_start(args):
    """启动 Worker"""
    # 构建配置
    config = WorkerConfig(
        server_url=args.server,
        node_name=args.name,
        host_ip=args.host,
        port=args.port,
        max_concurrent_tasks=args.max_tasks,
        heartbeat_interval=args.heartbeat_interval,
        location=args.location,
        tags=args.tags.split(',') if args.tags else []
    )

    # 创建 Worker
    worker = Worker(config)

    # 启动
    try:
        worker.start()
    except KeyboardInterrupt:
        print("\nReceived keyboard interrupt, shutting down...")
        worker.shutdown()
    except Exception as e:
        logging.error(f"Fatal error: {e}", exc_info=True)
        worker.shutdown()
        sys.exit(1)


def cmd_status(args):
    """显示系统状态"""
    print("Collecting system status...\n")

    # 创建状态收集器
    collector = StatusCollector()
    status = collector.collect()

    # 显示系统信息
    print("=== System Information ===")
    sys_info = status.system_info
    print(f"Hostname:     {sys_info.hostname}")
    print(f"Platform:     {sys_info.platform}")
    print(f"OS Version:   {sys_info.os_version}")
    print(f"CPU Cores:    {sys_info.cpu_count}")
    print(f"CPU Usage:    {format_percent(sys_info.cpu_percent)}")
    print(f"Memory:       {format_bytes(sys_info.used_memory)} / {format_bytes(sys_info.total_memory)} ({format_percent(sys_info.memory_percent)})")
    print(f"Disk:         {format_bytes(sys_info.used_disk)} / {format_bytes(sys_info.total_disk)} ({format_percent(sys_info.disk_percent)})")

    # 显示 GPU 信息
    print(f"\n=== GPU Information ({status.gpu_count} GPUs) ===")
    if status.gpus:
        for gpu in status.gpus:
            print(f"\nGPU {gpu.index}: {gpu.name}")
            print(f"  Memory:       {format_bytes(gpu.used_memory)} / {format_bytes(gpu.total_memory)} ({format_percent(gpu.memory_utilization)})")
            print(f"  Utilization:  {format_percent(gpu.gpu_utilization)}")
            if gpu.temperature:
                print(f"  Temperature:  {gpu.temperature:.1f}°C")
            if gpu.power_usage:
                print(f"  Power:        {gpu.power_usage:.1f}W")
            print(f"  Available:    {'Yes' if gpu.is_available else 'No'}")
    else:
        print("No GPUs detected (using mock data if running in test mode)")

    print()


def cmd_test(args):
    """测试与 Server 的连接"""
    from .manager import test_server_connection

    print(f"Testing connection to {args.server}...\n")

    success = test_server_connection(args.server)

    if success:
        print(f"✓ Successfully connected to {args.server}")
        sys.exit(0)
    else:
        print(f"✗ Failed to connect to {args.server}")
        print("\nPlease check:")
        print("  1. Server is running")
        print("  2. Server URL is correct")
        print("  3. Network connectivity")
        sys.exit(1)


def cmd_config(args):
    """显示配置信息"""
    print("=== Worker Configuration ===\n")

    # 从环境变量加载配置
    config = WorkerConfig.from_env()

    print(f"Server URL:           {config.server_url}")
    print(f"Node Name:            {config.node_name}")
    print(f"Host IP:              {config.host_ip}")
    print(f"Port:                 {config.port}")
    print(f"Max Concurrent Tasks: {config.max_concurrent_tasks}")
    print(f"Heartbeat Interval:   {config.heartbeat_interval}s")
    print(f"Task Poll Interval:   {config.task_poll_interval}s")
    print(f"Health Check:         {config.health_check_interval}s")
    print(f"Location:             {config.location or 'Not set'}")
    print(f"Tags:                 {', '.join(config.tags) if config.tags else 'None'}")
    print(f"\nData Directory:       {config.data_dir}")
    print(f"Log Directory:        {config.log_dir}")
    print(f"Cache Directory:      {config.cache_dir}")

    print("\n=== Environment Variables ===\n")
    env_vars = [
        'WORKER_SERVER_URL',
        'WORKER_NODE_NAME',
        'WORKER_HOST_IP',
        'WORKER_PORT',
        'WORKER_MAX_CONCURRENT_TASKS',
        'WORKER_HEARTBEAT_INTERVAL',
        'WORKER_LOCATION',
        'WORKER_TAGS',
        'WORKER_DATA_DIR'
    ]

    for var in env_vars:
        value = os.getenv(var)
        status = f"'{value}'" if value else "not set"
        print(f"{var:30s} = {status}")

    print()


def main():
    """主程序入口"""
    parser = argparse.ArgumentParser(
        description='Fusion Platform Worker Client',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Start worker with default settings
  python -m worker_client.cli start

  # Start worker with custom settings
  python -m worker_client.cli start --server http://192.168.1.100:8000 --name gpu-node-1

  # Show system status
  python -m worker_client.cli status

  # Test server connection
  python -m worker_client.cli test --server http://localhost:8000

  # Show configuration
  python -m worker_client.cli config

Environment Variables:
  WORKER_SERVER_URL          Server URL (default: http://localhost:8000)
  WORKER_NODE_NAME           Node name (default: auto-generated)
  WORKER_HOST_IP             Host IP (default: 127.0.0.1)
  WORKER_PORT                Port (default: 8001)
  WORKER_MAX_CONCURRENT_TASKS  Max concurrent tasks (default: 2)
  WORKER_HEARTBEAT_INTERVAL  Heartbeat interval in seconds (default: 30)
  WORKER_LOCATION            Worker location (optional)
  WORKER_TAGS                Comma-separated tags (default: training,fusion)
  WORKER_DATA_DIR            Data directory (default: ./worker_data)
        """
    )

    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )

    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # start 命令
    start_parser = subparsers.add_parser('start', help='Start worker')
    start_parser.add_argument(
        '--server',
        default='http://localhost:8000',
        help='Server URL (default: http://localhost:8000)'
    )
    start_parser.add_argument(
        '--name',
        help='Worker node name (default: auto-generated)'
    )
    start_parser.add_argument(
        '--host',
        default='127.0.0.1',
        help='Host IP (default: 127.0.0.1)'
    )
    start_parser.add_argument(
        '--port',
        type=int,
        default=8001,
        help='Port (default: 8001)'
    )
    start_parser.add_argument(
        '--max-tasks',
        type=int,
        default=2,
        help='Max concurrent tasks (default: 2)'
    )
    start_parser.add_argument(
        '--heartbeat-interval',
        type=int,
        default=30,
        help='Heartbeat interval in seconds (default: 30)'
    )
    start_parser.add_argument(
        '--location',
        help='Worker location (optional)'
    )
    start_parser.add_argument(
        '--tags',
        help='Comma-separated tags (default: training,fusion)'
    )
    start_parser.set_defaults(func=cmd_start)

    # status 命令
    status_parser = subparsers.add_parser('status', help='Show system status')
    status_parser.set_defaults(func=cmd_status)

    # test 命令
    test_parser = subparsers.add_parser('test', help='Test server connection')
    test_parser.add_argument(
        '--server',
        default='http://localhost:8000',
        help='Server URL (default: http://localhost:8000)'
    )
    test_parser.set_defaults(func=cmd_test)

    # config 命令
    config_parser = subparsers.add_parser('config', help='Show configuration')
    config_parser.set_defaults(func=cmd_config)

    # 解析参数
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    # 配置日志
    setup_logging(args.verbose)

    # 执行命令
    args.func(args)


if __name__ == '__main__':
    main()
