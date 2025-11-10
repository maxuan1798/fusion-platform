"""
Merging-EVAL 任务执行器
负责执行 Merging-EVAL 项目的模型融合任务
使用 merging-eval[full] 包进行模型融合
"""
import logging
import subprocess
import os
import time
from typing import Dict, Any, Optional
from pathlib import Path

from .executor import TaskResult, TaskStatus

# 导入 Merging-EVAL 包
try:
    from merging_eval import merge_models
    from merging_eval.config import MergeConfig
    MERGING_EVAL_AVAILABLE = True
except ImportError:
    MERGING_EVAL_AVAILABLE = False
    logger = logging.getLogger(__name__)
    logger.warning("merging-eval package not available, falling back to subprocess")

# 导入 Merging-EVAL 实体
try:
    from backend.domain.merging_eval_entities import MergingEVALParameters
except ImportError:
    # 备用导入路径
    try:
        from domain.merging_eval_entities import MergingEVALParameters
    except ImportError:
        # 如果都无法导入，使用本地定义
        from dataclasses import dataclass, field
        from typing import Optional, List, Dict, Any
        from enum import Enum

        class MergingEVALMethod(str, Enum):
            TASK_ARITHMETIC = "task_arithmetic"
            TIES_MERGING = "ties_merging"
            DARE_TIES = "dare_ties"
            SLERP = "slerp"
            LINEAR = "linear"

        @dataclass
        class MergingEVALParameters:
            merge_method: MergingEVALMethod = MergingEVALMethod.TASK_ARITHMETIC
            scaling_coefficient: float = 0.2
            use_gpu: bool = True
            gpu_device: Optional[int] = None
            base_model_path: str = ""
            models_to_merge: List[str] = field(default_factory=list)
            output_dir: str = ""
            protocol_buffers_python_implementation: str = "python"

logger = logging.getLogger(__name__)


class MergingEVALTaskHandler:
    """Merging-EVAL 任务处理器"""

    def __init__(self, workspace_dir: str):
        """
        初始化处理器

        Args:
            workspace_dir: 工作目录
        """
        self.workspace_dir = Path(workspace_dir)
        self.workspace_dir.mkdir(parents=True, exist_ok=True)

    def execute_task(self, task_data: Dict[str, Any]) -> TaskResult:
        """
        执行 Merging-EVAL 任务

        Args:
            task_data: 任务数据

        Returns:
            TaskResult: 任务执行结果
        """
        task_id = task_data.get('task_id')
        parameters = task_data.get('parameters', {})
        merging_eval_parameters = task_data.get('merging_eval_parameters', {})

        logger.info(f"Executing Merging-EVAL task {task_id}...")

        try:
            # 准备工作目录
            task_dir = self.workspace_dir / f"merging_eval_{task_id}"
            task_dir.mkdir(exist_ok=True)

            # 解析参数 - 优先使用 Merging-EVAL 参数，如果没有则使用传统参数
            if merging_eval_parameters:
                merge_params = self._parse_merging_eval_parameters(merging_eval_parameters)
            else:
                merge_params = self._parse_parameters(parameters)

            # 设置GPU环境
            self._setup_gpu_environment(merge_params)

            # 使用 merging-eval 包直接执行
            if MERGING_EVAL_AVAILABLE:
                result = self._execute_with_package(merge_params, task_id, task_dir)
            else:
                # 回退到子进程方式
                result = self._execute_with_subprocess(merge_params, task_id, task_dir)

            return result

        except Exception as e:
            logger.error(f"Merging-EVAL task {task_id} execution error: {e}", exc_info=True)
            return TaskResult(
                task_id=task_id,
                status=TaskStatus.FAILED,
                error=str(e)
            )

    def _parse_parameters(self, parameters: Dict[str, Any]) -> MergingEVALParameters:
        """解析传统 MergeKit 任务参数"""
        return MergingEVALParameters(
            merge_method=parameters.get('merge_method', 'task_arithmetic'),
            scaling_coefficient=parameters.get('scaling_coefficient', 0.2),
            use_gpu=parameters.get('use_gpu', True),
            gpu_device=parameters.get('gpu_device'),
            base_model_path=parameters.get('base_model_path', ''),
            models_to_merge=parameters.get('models_to_merge', []),
            output_dir=parameters.get('output_dir', '')
        )

    def _parse_merging_eval_parameters(self, parameters: Dict[str, Any]) -> MergingEVALParameters:
        """解析 Merging-EVAL 任务参数"""
        return MergingEVALParameters(
            merge_method=parameters.get('merge_method', 'task_arithmetic'),
            scaling_coefficient=parameters.get('scaling_coefficient', 0.2),
            use_gpu=parameters.get('use_gpu', True),
            gpu_device=parameters.get('gpu_device'),
            base_model_path=parameters.get('base_model_path', ''),
            models_to_merge=parameters.get('models_to_merge', []),
            output_dir=parameters.get('output_dir', ''),
            protocol_buffers_python_implementation=parameters.get('protocol_buffers_python_implementation', 'python')
        )

    def _setup_gpu_environment(self, params: MergingEVALParameters):
        """设置GPU环境"""
        # 设置协议缓冲区实现
        os.environ['PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION'] = \
            params.protocol_buffers_python_implementation

        # 设置GPU设备
        if params.use_gpu and params.gpu_device is not None:
            os.environ['CUDA_VISIBLE_DEVICES'] = str(params.gpu_device)
            logger.info(f"Using GPU device: {params.gpu_device}")

    def _build_merging_eval_command(self, params: MergingEVALParameters) -> str:
        """构建 Merging-EVAL 执行命令"""

        # 基础命令
        cmd_parts = [
            'export', 'PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION=python', '&&',
            'python3', 'src/merge/main_merging.py',
            '--merge_method', params.merge_method.value,
            '--output_dir', params.output_dir,
            '--base_model', params.base_model_path,
            '--models_to_merge', ','.join(params.models_to_merge),
            '--scaling_coefficient', str(params.scaling_coefficient),
        ]

        # 添加GPU选项
        if params.use_gpu:
            cmd_parts.append('--use_gpu')

        return ' '.join(cmd_parts)

    def _execute_with_package(self, params: MergingEVALParameters, task_id: int, task_dir: Path) -> TaskResult:
        """使用 merging-eval 包直接执行任务"""
        try:
            start_time = time.time()

            # 创建合并配置
            config = MergeConfig(
                base_model=params.base_model_path,
                models_to_merge=params.models_to_merge,
                merge_method=params.merge_method.value,
                output_dir=params.output_dir,
                scaling_coefficient=params.scaling_coefficient,
                use_gpu=params.use_gpu
            )

            # 执行模型融合
            logger.info(f"Starting merging-eval with config: {config}")
            result = merge_models(config)

            execution_time = time.time() - start_time

            # 构建成功结果
            return TaskResult(
                task_id=task_id,
                status=TaskStatus.COMPLETED,
                output=f"Merging completed successfully in {execution_time:.2f}s",
                metrics={
                    'execution_time': execution_time,
                    'output_dir': params.output_dir,
                    'gpu_device': params.gpu_device,
                    'merged_model_path': result.output_path if hasattr(result, 'output_path') else params.output_dir
                }
            )

        except Exception as e:
            logger.error(f"Package execution failed: {e}", exc_info=True)
            return TaskResult(
                task_id=task_id,
                status=TaskStatus.FAILED,
                error=f"Package execution failed: {str(e)}"
            )

    def _execute_with_subprocess(self, params: MergingEVALParameters, task_id: int, task_dir: Path) -> TaskResult:
        """使用子进程执行任务（回退方案）"""
        try:
            # 构建并执行命令
            cmd = self._build_merging_eval_command(params)
            logger.debug(f"Running command: {cmd}")

            start_time = time.time()
            result = self._execute_command(cmd, task_dir)
            execution_time = time.time() - start_time

            # 解析输出结果
            if result.status == TaskStatus.COMPLETED:
                result.metrics = {
                    'execution_time': execution_time,
                    'output_dir': params.output_dir,
                    'gpu_device': params.gpu_device
                }

            return result

        except Exception as e:
            logger.error(f"Subprocess execution failed: {e}", exc_info=True)
            return TaskResult(
                task_id=task_id,
                status=TaskStatus.FAILED,
                error=f"Subprocess execution failed: {str(e)}"
            )

    def _execute_command(self, cmd: str, task_dir: Path) -> TaskResult:
        """执行命令并返回结果"""
        try:
            process = subprocess.Popen(
                cmd,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                cwd=str(task_dir)
            )

            # 等待命令完成
            stdout, stderr = process.communicate()

            if process.returncode == 0:
                return TaskResult(
                    task_id=0,  # 会在调用处设置
                    status=TaskStatus.COMPLETED,
                    output=stdout
                )
            else:
                return TaskResult(
                    task_id=0,
                    status=TaskStatus.FAILED,
                    error=stderr or "Merging-EVAL task failed"
                )

        except Exception as e:
            return TaskResult(
                task_id=0,
                status=TaskStatus.FAILED,
                error=f"Command execution failed: {str(e)}"
            )


class GPUResourceManager:
    """GPU 资源管理器"""

    def __init__(self):
        self.available_gpus = self._detect_available_gpus()

    def _detect_available_gpus(self) -> list:
        """检测可用GPU设备"""
        try:
            import torch
            return list(range(torch.cuda.device_count()))
        except ImportError:
            logger.warning("PyTorch not available, cannot detect GPUs")
            return []
        except Exception as e:
            logger.warning(f"Failed to detect GPUs: {e}")
            return []

    def select_gpu_for_task(self, model_size: str, gpu_selection: str = "auto") -> Optional[int]:
        """为任务选择合适的GPU设备"""
        if not self.available_gpus:
            return None

        if gpu_selection == "specific":
            # 使用特定GPU（需要在参数中指定）
            return None

        # 自动选择策略
        if "70B" in model_size or "22B" in model_size:
            # 大模型使用第一个GPU（通常性能最好）
            return self.available_gpus[0] if self.available_gpus else None
        elif "13B" in model_size or "14B" in model_size:
            # 中等模型使用第二个GPU
            return self.available_gpus[1] if len(self.available_gpus) > 1 else self.available_gpus[0]
        else:
            # 小模型使用其他GPU
            return self.available_gpus[-1] if self.available_gpus else None