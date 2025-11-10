"""
任务执行器
负责执行模型训练任务 (Fusion/Merge/FPO/Evaluation)
"""
import logging
import subprocess
import json
import os
import signal
from typing import Optional, Dict, Any, Callable
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
import threading
import time

logger = logging.getLogger(__name__)

# 导入 Merging-EVAL 执行器
try:
    from .merging_eval_executor import MergingEVALTaskHandler
except ImportError:
    logger.warning("MergingEVALTaskHandler not available, Merging-EVAL tasks will not work")


class TaskType(str, Enum):
    """任务类型"""
    FUSION = "fusion"
    MERGE = "merge"
    FPO = "fpo"
    EVALUATION = "evaluation"
    MERGING_EVAL = "merging_eval"  # Merging-EVAL 融合任务


class TaskStatus(str, Enum):
    """任务状态"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class TaskResult:
    """任务执行结果"""
    task_id: int
    status: TaskStatus
    output: Optional[str] = None
    error: Optional[str] = None
    metrics: Optional[Dict[str, Any]] = None
    duration: Optional[float] = None  # 执行时间 (秒)


class TaskExecutor:
    """
    任务执行器

    负责执行各类模型训练任务:
    1. Fusion - 模型融合
    2. Merge - 模型合并 (使用 mergekit)
    3. FPO - InfiFPO 优化
    4. Evaluation - 模型评估
    """

    def __init__(
        self,
        workspace_dir: str,
        on_task_start: Optional[Callable[[int], None]] = None,
        on_task_complete: Optional[Callable[[TaskResult], None]] = None,
        on_task_failed: Optional[Callable[[TaskResult], None]] = None
    ):
        """
        初始化任务执行器

        Args:
            workspace_dir: 工作目录
            on_task_start: 任务开始回调
            on_task_complete: 任务完成回调
            on_task_failed: 任务失败回调
        """
        self.workspace_dir = Path(workspace_dir)
        self.workspace_dir.mkdir(parents=True, exist_ok=True)

        self.on_task_start = on_task_start
        self.on_task_complete = on_task_complete
        self.on_task_failed = on_task_failed

        # 运行中的任务
        self.running_tasks: Dict[int, subprocess.Popen] = {}
        self.task_threads: Dict[int, threading.Thread] = {}

        logger.info(f"TaskExecutor initialized (workspace: {self.workspace_dir})")

    def execute_task(self, task_data: Dict[str, Any]) -> bool:
        """
        执行任务 (异步)

        在后台线程中执行任务,立即返回

        Args:
            task_data: 任务数据,包含:
                - task_id: 任务ID
                - task_type: 任务类型
                - parameters: 任务参数

        Returns:
            bool: 是否成功启动任务
        """
        task_id = task_data.get('task_id')
        task_type = task_data.get('task_type')

        if not task_id or not task_type:
            logger.error("Invalid task data: missing task_id or task_type")
            return False

        if task_id in self.running_tasks:
            logger.warning(f"Task {task_id} is already running")
            return False

        # 在后台线程中执行任务
        thread = threading.Thread(
            target=self._execute_task_sync,
            args=(task_data,),
            daemon=True
        )
        thread.start()

        self.task_threads[task_id] = thread

        logger.info(f"Task {task_id} ({task_type}) started in background thread")
        return True

    def _execute_task_sync(self, task_data: Dict[str, Any]):
        """
        同步执行任务 (在后台线程中调用)

        Args:
            task_data: 任务数据
        """
        task_id = task_data['task_id']
        task_type = task_data['task_type']

        start_time = time.time()

        try:
            # 调用任务开始回调
            if self.on_task_start:
                self.on_task_start(task_id)

            # 根据任务类型执行
            if task_type == TaskType.FUSION:
                result = self._execute_fusion_task(task_data)
            elif task_type == TaskType.MERGE:
                result = self._execute_merge_task(task_data)
            elif task_type == TaskType.FPO:
                result = self._execute_fpo_task(task_data)
            elif task_type == TaskType.EVALUATION:
                result = self._execute_evaluation_task(task_data)
            elif task_type == TaskType.MERGING_EVAL:
                result = self._execute_merging_eval_task(task_data)
            else:
                raise ValueError(f"Unknown task type: {task_type}")

            # 计算执行时间
            result.duration = time.time() - start_time

            # 调用完成或失败回调
            if result.status == TaskStatus.COMPLETED:
                logger.info(
                    f"Task {task_id} completed successfully "
                    f"(duration: {result.duration:.1f}s)"
                )
                if self.on_task_complete:
                    self.on_task_complete(result)
            else:
                logger.error(f"Task {task_id} failed: {result.error}")
                if self.on_task_failed:
                    self.on_task_failed(result)

        except Exception as e:
            logger.error(f"Task {task_id} execution error: {e}", exc_info=True)

            result = TaskResult(
                task_id=task_id,
                status=TaskStatus.FAILED,
                error=str(e),
                duration=time.time() - start_time
            )

            if self.on_task_failed:
                self.on_task_failed(result)

        finally:
            # 清理
            self.running_tasks.pop(task_id, None)
            self.task_threads.pop(task_id, None)

    def _execute_fusion_task(self, task_data: Dict[str, Any]) -> TaskResult:
        """
        执行 Fusion 任务

        使用 fusion_client 执行模型融合

        Args:
            task_data: 任务数据

        Returns:
            TaskResult
        """
        task_id = task_data['task_id']
        parameters = task_data.get('parameters', {})

        logger.info(f"Executing Fusion task {task_id}...")

        try:
            # 准备工作目录
            task_dir = self.workspace_dir / f"fusion_{task_id}"
            task_dir.mkdir(exist_ok=True)

            # 构建命令
            # 假设 fusion_client 在 PATH 中
            cmd = [
                "python", "-m", "fusion_client",
                "--task-id", str(task_id),
                "--output-dir", str(task_dir),
            ]

            # 添加参数
            if 'model_paths' in parameters:
                cmd.extend(["--models"] + parameters['model_paths'])
            if 'method' in parameters:
                cmd.extend(["--method", parameters['method']])
            if 'weights' in parameters:
                cmd.extend(["--weights", json.dumps(parameters['weights'])])

            # 执行命令
            logger.debug(f"Running command: {' '.join(cmd)}")

            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                cwd=str(task_dir)
            )

            self.running_tasks[task_id] = process

            # 等待完成
            stdout, stderr = process.communicate()

            if process.returncode == 0:
                # 成功
                return TaskResult(
                    task_id=task_id,
                    status=TaskStatus.COMPLETED,
                    output=stdout,
                    metrics=self._parse_fusion_metrics(stdout)
                )
            else:
                # 失败
                return TaskResult(
                    task_id=task_id,
                    status=TaskStatus.FAILED,
                    error=stderr or "Fusion task failed"
                )

        except Exception as e:
            return TaskResult(
                task_id=task_id,
                status=TaskStatus.FAILED,
                error=str(e)
            )

    def _execute_merge_task(self, task_data: Dict[str, Any]) -> TaskResult:
        """
        执行 Merge 任务

        使用 mergekit 执行模型合并

        Args:
            task_data: 任务数据

        Returns:
            TaskResult
        """
        task_id = task_data['task_id']
        parameters = task_data.get('parameters', {})

        logger.info(f"Executing Merge task {task_id}...")

        try:
            # 准备工作目录
            task_dir = self.workspace_dir / f"merge_{task_id}"
            task_dir.mkdir(exist_ok=True)

            # 创建 merge 配置文件
            config_file = task_dir / "merge_config.yml"
            merge_config = parameters.get('merge_config', {})

            with open(config_file, 'w') as f:
                # 写入 YAML 配置
                import yaml
                yaml.dump(merge_config, f)

            # 构建命令
            output_path = task_dir / "merged_model"
            cmd = [
                "mergekit-yaml",
                str(config_file),
                str(output_path)
            ]

            # 执行命令
            logger.debug(f"Running command: {' '.join(cmd)}")

            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                cwd=str(task_dir)
            )

            self.running_tasks[task_id] = process

            # 等待完成
            stdout, stderr = process.communicate()

            if process.returncode == 0:
                return TaskResult(
                    task_id=task_id,
                    status=TaskStatus.COMPLETED,
                    output=stdout,
                    metrics={'output_path': str(output_path)}
                )
            else:
                return TaskResult(
                    task_id=task_id,
                    status=TaskStatus.FAILED,
                    error=stderr or "Merge task failed"
                )

        except Exception as e:
            return TaskResult(
                task_id=task_id,
                status=TaskStatus.FAILED,
                error=str(e)
            )

    def _execute_fpo_task(self, task_data: Dict[str, Any]) -> TaskResult:
        """
        执行 FPO 任务

        使用 InfiFPO 执行模型优化

        Args:
            task_data: 任务数据

        Returns:
            TaskResult
        """
        task_id = task_data['task_id']
        parameters = task_data.get('parameters', {})

        logger.info(f"Executing FPO task {task_id}...")

        try:
            # 准备工作目录
            task_dir = self.workspace_dir / f"fpo_{task_id}"
            task_dir.mkdir(exist_ok=True)

            # 构建命令
            cmd = [
                "python", "-m", "infifpo",
                "--task-id", str(task_id),
                "--output-dir", str(task_dir),
            ]

            # 添加参数
            if 'model_path' in parameters:
                cmd.extend(["--model", parameters['model_path']])
            if 'dataset' in parameters:
                cmd.extend(["--dataset", parameters['dataset']])
            if 'epochs' in parameters:
                cmd.extend(["--epochs", str(parameters['epochs'])])

            # 执行命令
            logger.debug(f"Running command: {' '.join(cmd)}")

            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                cwd=str(task_dir)
            )

            self.running_tasks[task_id] = process

            # 等待完成
            stdout, stderr = process.communicate()

            if process.returncode == 0:
                return TaskResult(
                    task_id=task_id,
                    status=TaskStatus.COMPLETED,
                    output=stdout,
                    metrics=self._parse_fpo_metrics(stdout)
                )
            else:
                return TaskResult(
                    task_id=task_id,
                    status=TaskStatus.FAILED,
                    error=stderr or "FPO task failed"
                )

        except Exception as e:
            return TaskResult(
                task_id=task_id,
                status=TaskStatus.FAILED,
                error=str(e)
            )

    def _execute_evaluation_task(self, task_data: Dict[str, Any]) -> TaskResult:
        """
        执行 Evaluation 任务

        使用评估脚本执行模型评估

        Args:
            task_data: 任务数据

        Returns:
            TaskResult
        """
        task_id = task_data['task_id']
        parameters = task_data.get('parameters', {})

        logger.info(f"Executing Evaluation task {task_id}...")

        try:
            # 准备工作目录
            task_dir = self.workspace_dir / f"eval_{task_id}"
            task_dir.mkdir(exist_ok=True)

            # 构建命令
            cmd = [
                "python", "-m", "evaluation",
                "--task-id", str(task_id),
                "--output-dir", str(task_dir),
            ]

            # 添加参数
            if 'model_path' in parameters:
                cmd.extend(["--model", parameters['model_path']])
            if 'benchmark' in parameters:
                cmd.extend(["--benchmark", parameters['benchmark']])

            # 执行命令
            logger.debug(f"Running command: {' '.join(cmd)}")

            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                cwd=str(task_dir)
            )

            self.running_tasks[task_id] = process

            # 等待完成
            stdout, stderr = process.communicate()

            if process.returncode == 0:
                return TaskResult(
                    task_id=task_id,
                    status=TaskStatus.COMPLETED,
                    output=stdout,
                    metrics=self._parse_evaluation_metrics(stdout)
                )
            else:
                return TaskResult(
                    task_id=task_id,
                    status=TaskStatus.FAILED,
                    error=stderr or "Evaluation task failed"
                )

        except Exception as e:
            return TaskResult(
                task_id=task_id,
                status=TaskStatus.FAILED,
                error=str(e)
            )

    def _execute_merging_eval_task(self, task_data: Dict[str, Any]) -> TaskResult:
        """
        执行 Merging-EVAL 任务

        Args:
            task_data: 任务数据

        Returns:
            TaskResult
        """
        task_id = task_data['task_id']
        parameters = task_data.get('parameters', {})

        logger.info(f"Executing Merging-EVAL task {task_id}...")

        try:
            # 使用 Merging-EVAL 任务处理器
            handler = MergingEVALTaskHandler(str(self.workspace_dir))
            result = handler.execute_task(task_data)

            # 设置正确的任务ID
            result.task_id = task_id

            return result

        except Exception as e:
            logger.error(f"Merging-EVAL task {task_id} execution error: {e}", exc_info=True)
            return TaskResult(
                task_id=task_id,
                status=TaskStatus.FAILED,
                error=str(e)
            )

    def cancel_task(self, task_id: int) -> bool:
        """
        取消正在运行的任务

        Args:
            task_id: 任务ID

        Returns:
            bool: 是否成功取消
        """
        process = self.running_tasks.get(task_id)

        if not process:
            logger.warning(f"Task {task_id} not found in running tasks")
            return False

        try:
            # 发送 SIGTERM
            process.send_signal(signal.SIGTERM)

            # 等待 5 秒
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                # 强制终止
                process.kill()
                process.wait()

            logger.info(f"Task {task_id} cancelled")
            return True

        except Exception as e:
            logger.error(f"Failed to cancel task {task_id}: {e}")
            return False

    def _parse_fusion_metrics(self, output: str) -> Dict[str, Any]:
        """解析 Fusion 任务的指标"""
        metrics = {}
        # 简单实现 - 实际应根据 fusion_client 的输出格式解析
        try:
            for line in output.split('\n'):
                if 'final_loss' in line.lower():
                    metrics['final_loss'] = float(line.split(':')[-1].strip())
                elif 'accuracy' in line.lower():
                    metrics['accuracy'] = float(line.split(':')[-1].strip())
        except Exception as e:
            logger.warning(f"Failed to parse fusion metrics: {e}")

        return metrics

    def _parse_fpo_metrics(self, output: str) -> Dict[str, Any]:
        """解析 FPO 任务的指标"""
        metrics = {}
        # 简单实现
        try:
            for line in output.split('\n'):
                if 'perplexity' in line.lower():
                    metrics['perplexity'] = float(line.split(':')[-1].strip())
        except Exception as e:
            logger.warning(f"Failed to parse FPO metrics: {e}")

        return metrics

    def _parse_evaluation_metrics(self, output: str) -> Dict[str, Any]:
        """解析 Evaluation 任务的指标"""
        metrics = {}
        # 简单实现
        try:
            for line in output.split('\n'):
                if 'score' in line.lower():
                    metrics['score'] = float(line.split(':')[-1].strip())
        except Exception as e:
            logger.warning(f"Failed to parse evaluation metrics: {e}")

        return metrics

    def get_running_tasks(self) -> list:
        """
        获取正在运行的任务列表

        Returns:
            任务ID列表
        """
        return list(self.running_tasks.keys())

    def shutdown(self):
        """
        关闭执行器

        取消所有正在运行的任务
        """
        logger.info("Shutting down TaskExecutor...")

        # 取消所有任务
        for task_id in list(self.running_tasks.keys()):
            self.cancel_task(task_id)

        # 等待所有线程结束
        for thread in self.task_threads.values():
            thread.join(timeout=5)

        logger.info("TaskExecutor shutdown complete")
