"""
Worker API Server
提供REST API接口供后端直接分发任务
"""
import logging
from flask import Flask, request, jsonify
from typing import Dict, Any

logger = logging.getLogger(__name__)


class WorkerAPI:
    """Worker API服务器"""

    def __init__(self, worker):
        """
        初始化Worker API

        Args:
            worker: Worker实例
        """
        self.worker = worker
        self.app = Flask(__name__)
        self._setup_routes()

    def _setup_routes(self):
        """设置API路由"""

        @self.app.route('/api/health', methods=['GET'])
        def health_check():
            """健康检查"""
            return jsonify({
                'success': True,
                'message': 'Worker is healthy',
                'data': {
                    'node_name': self.worker.config.node_name,
                    'worker_id': self.worker.manager.worker_id,
                    'running': self.worker.running
                }
            })

        @self.app.route('/api/status', methods=['GET'])
        def get_status():
            """获取Worker状态"""
            try:
                status = self.worker.get_status()
                return jsonify({
                    'success': True,
                    'data': status
                })
            except Exception as e:
                logger.error(f"Error getting worker status: {e}")
                return jsonify({
                    'success': False,
                    'message': str(e)
                }), 500

        @self.app.route('/api/tasks', methods=['POST'])
        def receive_task():
            """
            接收任务

            Request Body:
                - task_id: 任务ID
                - task_type: 任务类型 (fusion, merge, fpo, evaluation, merging_eval)
                - parameters: 任务参数
            """
            try:
                data = request.get_json()

                # 验证必要字段
                required_fields = ['task_id', 'task_type']
                for field in required_fields:
                    if field not in data:
                        return jsonify({
                            'success': False,
                            'message': f'{field} is required'
                        }), 400

                task_id = data['task_id']
                task_type = data['task_type']

                logger.info(f"Received task {task_id} (type: {task_type})")

                # 检查Worker是否有空闲资源
                running_tasks = len(self.worker.executor.get_running_tasks())
                if running_tasks >= self.worker.config.max_concurrent_tasks:
                    return jsonify({
                        'success': False,
                        'message': f'Worker at capacity ({running_tasks}/{self.worker.config.max_concurrent_tasks})'
                    }), 503

                # 执行任务
                success = self.worker.executor.execute_task(data)

                if success:
                    logger.info(f"Task {task_id} started successfully")
                    return jsonify({
                        'success': True,
                        'message': 'Task accepted and started'
                    })
                else:
                    logger.error(f"Failed to start task {task_id}")
                    return jsonify({
                        'success': False,
                        'message': 'Failed to start task'
                    }), 500

            except Exception as e:
                logger.error(f"Error receiving task: {e}")
                return jsonify({
                    'success': False,
                    'message': str(e)
                }), 500

        @self.app.route('/api/tasks/<int:task_id>/cancel', methods=['POST'])
        def cancel_task(task_id: int):
            """取消任务"""
            try:
                success = self.worker.executor.cancel_task(task_id)

                if success:
                    return jsonify({
                        'success': True,
                        'message': f'Task {task_id} cancelled'
                    })
                else:
                    return jsonify({
                        'success': False,
                        'message': f'Task {task_id} not found or not running'
                    }), 404

            except Exception as e:
                logger.error(f"Error cancelling task {task_id}: {e}")
                return jsonify({
                    'success': False,
                    'message': str(e)
                }), 500

        @self.app.route('/api/tasks/<int:task_id>', methods=['GET'])
        def get_task_status(task_id: int):
            """获取任务状态"""
            try:
                # 检查任务是否在运行
                running_tasks = self.worker.executor.get_running_tasks()

                if task_id in running_tasks:
                    return jsonify({
                        'success': True,
                        'data': {
                            'task_id': task_id,
                            'status': 'running'
                        }
                    })
                else:
                    return jsonify({
                        'success': False,
                        'message': f'Task {task_id} not found'
                    }), 404

            except Exception as e:
                logger.error(f"Error getting task status {task_id}: {e}")
                return jsonify({
                    'success': False,
                    'message': str(e)
                }), 500

        @self.app.route('/api/tasks', methods=['GET'])
        def list_tasks():
            """获取运行中的任务列表"""
            try:
                running_tasks = self.worker.executor.get_running_tasks()

                return jsonify({
                    'success': True,
                    'data': {
                        'running_tasks': running_tasks,
                        'total': len(running_tasks)
                    }
                })

            except Exception as e:
                logger.error(f"Error listing tasks: {e}")
                return jsonify({
                    'success': False,
                    'message': str(e)
                }), 500

    def run(self, host='0.0.0.0', port=8002):
        """
        启动API服务器

        Args:
            host: 监听地址
            port: 监听端口
        """
        logger.info(f"Starting Worker API server on {host}:{port}")
        self.app.run(host=host, port=port, debug=False)