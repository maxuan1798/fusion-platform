"""
模型导入任务执行器
负责验证模型信息并更新状态，不实际下载模型
"""
import logging
import subprocess
import json
import os
import time
from typing import Dict, Any
from pathlib import Path
from .executor import TaskResult, TaskStatus

logger = logging.getLogger(__name__)


class ModelImportTaskHandler:
    """模型导入任务处理器"""

    def __init__(self, workspace_dir: str):
        """
        初始化模型导入任务处理器

        Args:
            workspace_dir: 工作目录
        """
        self.workspace_dir = Path(workspace_dir)
        self.workspace_dir.mkdir(parents=True, exist_ok=True)

    def execute_task(self, task_data: Dict[str, Any]) -> TaskResult:
        """
        执行模型导入任务 - 仅验证模型信息，不实际下载

        Args:
            task_data: 任务数据，包含:
                - task_id: 任务ID
                - model_id: 模型ID
                - import_type: 导入类型 (huggingface, local, private)
                - parameters: 导入参数

        Returns:
            TaskResult: 任务执行结果
        """
        task_id = task_data.get('task_id')
        model_id = task_data.get('model_id')
        import_type = task_data.get('import_type')
        parameters = task_data.get('parameters', {})

        logger.info(f"Executing model import task {task_id} for model {model_id} (type: {import_type})")

        start_time = time.time()

        try:
            # 根据导入类型执行不同的验证逻辑
            if import_type == 'huggingface':
                result = self._validate_huggingface_model(task_id, model_id, parameters)
            elif import_type == 'local':
                result = self._validate_local_model(task_id, model_id, parameters)
            elif import_type == 'private':
                result = self._validate_private_model(task_id, model_id, parameters)
            else:
                raise ValueError(f"Unknown import type: {import_type}")

            # 计算执行时间
            result.duration = time.time() - start_time

            logger.info(f"Model import task {task_id} completed in {result.duration:.1f}s")
            return result

        except Exception as e:
            logger.error(f"Model import task {task_id} failed: {e}", exc_info=True)

            return TaskResult(
                task_id=task_id,
                status=TaskStatus.FAILED,
                error=str(e),
                duration=time.time() - start_time
            )

    def _validate_huggingface_model(self, task_id: int, model_id: int, parameters: Dict[str, Any]) -> TaskResult:
        """
        验证 Hugging Face 模型信息

        Args:
            task_id: 任务ID
            model_id: 模型ID
            parameters: 导入参数
                - repo_url: 仓库URL
                - version: 版本号

        Returns:
            TaskResult: 验证结果
        """
        repo_url = parameters.get('repo_url')
        version = parameters.get('version', 'main')

        if not repo_url:
            return TaskResult(
                task_id=task_id,
                status=TaskStatus.FAILED,
                error="repo_url is required for Hugging Face import"
            )

        try:
            # 使用 huggingface_hub 验证模型信息
            validate_cmd = [
                "python", "-c", f"""
import sys
from huggingface_hub import HfApi

try:
    api = HfApi()
    model_info = api.model_info(repo_id='{repo_url}', revision='{version}')

    # 提取模型信息
    model_data = {{
        'modelId': model_info.modelId,
        'tags': model_info.tags,
        'pipeline_tag': getattr(model_info, 'pipeline_tag', None),
        'downloads': getattr(model_info, 'downloads', 0),
        'likes': getattr(model_info, 'likes', 0),
        'library_name': getattr(model_info, 'library_name', None),
        'safetensors': getattr(model_info, 'safetensors', {}),
        'size': getattr(model_info, 'size', None)
    }}

    print("VALIDATION_SUCCESS")
    print(json.dumps(model_data))
except Exception as e:
    print(f"VALIDATION_ERROR: {{str(e)}}")
    sys.exit(1)
"""
            ]

            process = subprocess.Popen(
                validate_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            stdout, stderr = process.communicate()

            if process.returncode != 0 or "VALIDATION_ERROR" in stdout:
                return TaskResult(
                    task_id=task_id,
                    status=TaskStatus.FAILED,
                    error=f"Hugging Face model validation failed: {stdout}"
                )

            # 解析模型信息
            lines = stdout.strip().split('\n')
            if len(lines) >= 2 and lines[0] == "VALIDATION_SUCCESS":
                model_data = json.loads(lines[1])
                logger.info(f"Hugging Face model validated: {model_data.get('modelId')}")

                return TaskResult(
                    task_id=task_id,
                    status=TaskStatus.COMPLETED,
                    output=f"Hugging Face model validated successfully: {repo_url}",
                    metrics={
                        'repo_url': repo_url,
                        'version': version,
                        'model_id': model_id,
                        'model_info': model_data,
                        'status': 'ready'
                    }
                )
            else:
                return TaskResult(
                    task_id=task_id,
                    status=TaskStatus.FAILED,
                    error="Unexpected validation output format"
                )

        except Exception as e:
            return TaskResult(
                task_id=task_id,
                status=TaskStatus.FAILED,
                error=str(e)
            )

    def _validate_local_model(self, task_id: int, model_id: int, parameters: Dict[str, Any]) -> TaskResult:
        """
        验证本地模型文件

        Args:
            task_id: 任务ID
            model_id: 模型ID
            parameters: 导入参数
                - file_path: 本地文件路径

        Returns:
            TaskResult: 验证结果
        """
        file_path = parameters.get('file_path')

        if not file_path:
            return TaskResult(
                task_id=task_id,
                status=TaskStatus.FAILED,
                error="file_path is required for local import"
            )

        try:
            # 检查文件是否存在
            if not os.path.exists(file_path):
                return TaskResult(
                    task_id=task_id,
                    status=TaskStatus.FAILED,
                    error=f"File not found: {file_path}"
                )

            # 验证文件大小和基本属性
            file_size = os.path.getsize(file_path)
            file_stat = os.stat(file_path)

            if file_size == 0:
                return TaskResult(
                    task_id=task_id,
                    status=TaskStatus.FAILED,
                    error="File is empty"
                )

            # 检查文件权限
            if not os.access(file_path, os.R_OK):
                return TaskResult(
                    task_id=task_id,
                    status=TaskStatus.FAILED,
                    error="No read permission for file"
                )

            logger.info(f"Local file validated: {file_path} (size: {file_size} bytes)")

            return TaskResult(
                task_id=task_id,
                status=TaskStatus.COMPLETED,
                output=f"Local file validated successfully: {file_path}",
                metrics={
                    'file_path': file_path,
                    'file_size': file_size,
                    'model_id': model_id,
                    'file_mode': oct(file_stat.st_mode),
                    'status': 'ready'
                }
            )

        except Exception as e:
            return TaskResult(
                task_id=task_id,
                status=TaskStatus.FAILED,
                error=str(e)
            )

    def _validate_private_model(self, task_id: int, model_id: int, parameters: Dict[str, Any]) -> TaskResult:
        """
        验证私有仓库访问权限

        Args:
            task_id: 任务ID
            model_id: 模型ID
            parameters: 导入参数
                - private_url: 私有仓库URL
                - access_token: 访问令牌

        Returns:
            TaskResult: 验证结果
        """
        private_url = parameters.get('private_url')
        access_token = parameters.get('access_token')

        if not private_url or not access_token:
            return TaskResult(
                task_id=task_id,
                status=TaskStatus.FAILED,
                error="private_url and access_token are required for private repo import"
            )

        try:
            # 验证私有仓库访问权限
            validate_cmd = [
                "python", "-c", f"""
import sys
import requests

try:
    # 尝试访问仓库信息
    headers = {{
        'Authorization': f'Bearer {access_token}',
        'Accept': 'application/vnd.github.v3+json'
    }}

    # 假设是 GitHub 私有仓库
    if 'github.com' in '{private_url}':
        # 提取仓库路径
        repo_path = '{private_url}'.replace('https://github.com/', '').replace('.git', '')
        api_url = f'https://api.github.com/repos/{{repo_path}}'

        response = requests.get(api_url, headers=headers)
        if response.status_code == 200:
            repo_info = response.json()
            print("VALIDATION_SUCCESS")
            print(json.dumps({{
                'name': repo_info.get('name'),
                'full_name': repo_info.get('full_name'),
                'private': repo_info.get('private'),
                'size': repo_info.get('size'),
                'updated_at': repo_info.get('updated_at')
            }}))
        else:
            print(f"VALIDATION_ERROR: HTTP {{response.status_code}} - {{response.text}}")
            sys.exit(1)
    else:
        print("VALIDATION_ERROR: Only GitHub private repositories are currently supported")
        sys.exit(1)

except Exception as e:
    print(f"VALIDATION_ERROR: {{str(e)}}")
    sys.exit(1)
"""
            ]

            process = subprocess.Popen(
                validate_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            stdout, stderr = process.communicate()

            if process.returncode != 0 or "VALIDATION_ERROR" in stdout:
                return TaskResult(
                    task_id=task_id,
                    status=TaskStatus.FAILED,
                    error=f"Private repository validation failed: {stdout}"
                )

            # 解析仓库信息
            lines = stdout.strip().split('\n')
            if len(lines) >= 2 and lines[0] == "VALIDATION_SUCCESS":
                repo_info = json.loads(lines[1])
                logger.info(f"Private repository validated: {repo_info.get('full_name')}")

                return TaskResult(
                    task_id=task_id,
                    status=TaskStatus.COMPLETED,
                    output=f"Private repository validated successfully: {private_url}",
                    metrics={
                        'private_url': private_url,
                        'model_id': model_id,
                        'repo_info': repo_info,
                        'status': 'ready'
                    }
                )
            else:
                return TaskResult(
                    task_id=task_id,
                    status=TaskStatus.FAILED,
                    error="Unexpected validation output format"
                )

        except Exception as e:
            return TaskResult(
                task_id=task_id,
                status=TaskStatus.FAILED,
                error=str(e)
            )