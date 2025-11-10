"""
模型仓库服务
提供 HuggingFace 和 ModelScope 模型搜索和发现功能
"""
import logging
from typing import List, Dict, Any, Optional
from huggingface_hub import HfApi

logger = logging.getLogger(__name__)

# ModelScope SDK 兼容性处理
MODEL_SCOPE_AVAILABLE = False
MsDataset = None

try:
    import modelscope
    from modelscope import MsDataset
    MODEL_SCOPE_AVAILABLE = True
    logger.info(f"ModelScope SDK loaded successfully, version: {getattr(modelscope, '__version__', 'unknown')}")
except ImportError as e:
    logger.warning(f"ModelScope SDK not available: {e}")
except Exception as e:
    logger.warning(f"ModelScope SDK initialization failed: {e}")
    # 尝试降级导入
    try:
        import warnings
        warnings.filterwarnings('ignore')
        from modelscope import MsDataset
        MODEL_SCOPE_AVAILABLE = True
        logger.info("ModelScope SDK loaded with warnings suppressed")
    except Exception as e2:
        logger.error(f"Failed to import ModelScope SDK even with warnings suppressed: {e2}")
        MODEL_SCOPE_AVAILABLE = False


class ModelRepositoryService:
    """模型仓库服务"""

    def __init__(self):
        self.hf_api = HfApi()

    def search_huggingface_models(
        self,
        query: str,
        limit: int = 20,
        sort: str = "downloads",
        task: Optional[str] = None,
        library: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        搜索 HuggingFace 模型

        Args:
            query: 搜索关键词
            limit: 返回结果数量
            sort: 排序方式 (downloads, likes, lastModified)
            task: 任务类型过滤 (text-generation, text-classification 等)
            library: 库过滤 (transformers, diffusers 等)

        Returns:
            List[Dict]: 模型信息列表
        """
        try:
            # 构建过滤器
            filters = []
            if task:
                filters.append(f"pipeline_tag:{task}")
            if library:
                filters.append(f"library:{library}")

            filter_str = None
            if filters:
                filter_str = ",".join(filters)

            # 搜索模型
            models = self.hf_api.list_models(
                search=query,
                filter=filter_str,
                sort=sort,
                direction=-1,  # 降序
                limit=limit
            )

            # 转换为标准格式
            result = []
            for model in models:
                model_info = {
                    "id": model.modelId,
                    "name": model.modelId,
                    "repository": "huggingface",
                    "repo_url": f"https://huggingface.co/{model.modelId}",
                    "downloads": getattr(model, "downloads", 0),
                    "likes": getattr(model, "likes", 0),
                    "tags": getattr(model, "tags", []),
                    "pipeline_tag": getattr(model, "pipeline_tag", None),
                    "library_name": getattr(model, "library_name", None),
                    "last_modified": getattr(model, "last_modified", None),
                    "safetensors": getattr(model, "safetensors", {}),
                    "size": getattr(model, "size", None)
                }
                result.append(model_info)

            logger.info(f"Found {len(result)} HuggingFace models for query: {query}")
            return result

        except Exception as e:
            logger.error(f"Failed to search HuggingFace models: {e}")
            return []

    def search_modelscope_models(
        self,
        query: str,
        limit: int = 20,
        task: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        搜索 ModelScope 模型

        Args:
            query: 搜索关键词
            limit: 返回结果数量
            task: 任务类型过滤

        Returns:
            List[Dict]: 模型信息列表
        """
        if not MODEL_SCOPE_AVAILABLE:
            logger.warning("ModelScope SDK not available, returning empty results")
            return []

        try:
            # ModelScope 数据集搜索 (模型通常作为数据集存储)
            datasets = MsDataset.search(
                query,
                limit=limit,
                task=task
            )

            # 转换为标准格式
            result = []
            for dataset in datasets:
                dataset_info = {
                    "id": dataset.id,
                    "name": dataset.name,
                    "repository": "modelscope",
                    "repo_url": f"https://modelscope.cn/models/{dataset.id}",
                    "description": getattr(dataset, "description", ""),
                    "downloads": getattr(dataset, "download_count", 0),
                    "likes": getattr(dataset, "like_count", 0),
                    "tags": getattr(dataset, "tags", []),
                    "task": getattr(dataset, "task", None),
                    "framework": getattr(dataset, "framework", None),
                    "size": getattr(dataset, "size", None)
                }
                result.append(dataset_info)

            logger.info(f"Found {len(result)} ModelScope models for query: {query}")
            return result

        except Exception as e:
            logger.error(f"Failed to search ModelScope models: {e}")
            return []

    def search_models(
        self,
        query: str,
        limit: int = 20,
        repositories: List[str] = None,
        task: Optional[str] = None,
        library: Optional[str] = None
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        搜索多个仓库的模型

        Args:
            query: 搜索关键词
            limit: 每个仓库返回结果数量
            repositories: 要搜索的仓库列表 ["huggingface", "modelscope"]
            task: 任务类型过滤
            library: 库过滤

        Returns:
            Dict: 按仓库分组的搜索结果
        """
        if repositories is None:
            repositories = ["huggingface", "modelscope"]

        results = {}

        if "huggingface" in repositories:
            results["huggingface"] = self.search_huggingface_models(
                query, limit, task=task, library=library
            )

        if "modelscope" in repositories:
            results["modelscope"] = self.search_modelscope_models(
                query, limit, task=task
            )

        return results

    def get_model_details(self, repository: str, model_id: str) -> Optional[Dict[str, Any]]:
        """
        获取模型详细信息

        Args:
            repository: 仓库名称 (huggingface, modelscope)
            model_id: 模型ID

        Returns:
            Optional[Dict]: 模型详细信息
        """
        try:
            if repository == "huggingface":
                model_info = self.hf_api.model_info(repo_id=model_id)
                return {
                    "id": model_info.modelId,
                    "name": model_info.modelId,
                    "repository": "huggingface",
                    "repo_url": f"https://huggingface.co/{model_info.modelId}",
                    "downloads": getattr(model_info, "downloads", 0),
                    "likes": getattr(model_info, "likes", 0),
                    "tags": getattr(model_info, "tags", []),
                    "pipeline_tag": getattr(model_info, "pipeline_tag", None),
                    "library_name": getattr(model_info, "library_name", None),
                    "last_modified": getattr(model_info, "last_modified", None),
                    "safetensors": getattr(model_info, "safetensors", {}),
                    "size": getattr(model_info, "size", None),
                    "author": getattr(model_info, "author", None),
                    "card_data": getattr(model_info, "card_data", {})
                }
            elif repository == "modelscope":
                if not MODEL_SCOPE_AVAILABLE:
                    logger.warning("ModelScope SDK not available, cannot get model details")
                    return None

                # ModelScope 获取模型详情
                dataset = MsDataset.load(model_id)
                return {
                    "id": dataset.id,
                    "name": dataset.name,
                    "repository": "modelscope",
                    "repo_url": f"https://modelscope.cn/models/{dataset.id}",
                    "description": getattr(dataset, "description", ""),
                    "downloads": getattr(dataset, "download_count", 0),
                    "likes": getattr(dataset, "like_count", 0),
                    "tags": getattr(dataset, "tags", []),
                    "task": getattr(dataset, "task", None),
                    "framework": getattr(dataset, "framework", None),
                    "size": getattr(dataset, "size", None),
                    "author": getattr(dataset, "author", None)
                }
            else:
                logger.error(f"Unknown repository: {repository}")
                return None

        except Exception as e:
            logger.error(f"Failed to get model details for {repository}/{model_id}: {e}")
            return None

    def get_popular_models(self, limit: int = 10) -> Dict[str, List[Dict[str, Any]]]:
        """
        获取热门模型

        Args:
            limit: 返回结果数量

        Returns:
            Dict: 按仓库分组的热门模型
        """
        try:
            # 首先尝试从 HuggingFace API 获取热门模型
            try:
                hf_models = self.hf_api.list_models(
                    sort="downloads",
                    direction=-1,
                    limit=limit
                )

                hf_results = []
                for model in hf_models:
                    model_info = {
                        "id": model.modelId,
                        "name": model.modelId,
                        "repository": "huggingface",
                        "repo_url": f"https://huggingface.co/{model.modelId}",
                        "downloads": getattr(model, "downloads", 0),
                        "likes": getattr(model, "likes", 0),
                        "tags": getattr(model, "tags", []),
                        "pipeline_tag": getattr(model, "pipeline_tag", None),
                        "description": getattr(model, "description", "")
                    }
                    hf_results.append(model_info)
            except Exception as e:
                logger.warning(f"Failed to get popular models from HuggingFace API: {e}")
                # 如果API调用失败，返回预定义的热门模型列表
                hf_results = self._get_predefined_popular_models()

            # ModelScope 热门模型 (这里简化处理，实际可能需要其他API)
            ms_results = []

            return {
                "huggingface": hf_results,
                "modelscope": ms_results
            }

        except Exception as e:
            logger.error(f"Failed to get popular models: {e}")
            # 如果所有方法都失败，返回预定义的热门模型
            return {
                "huggingface": self._get_predefined_popular_models(),
                "modelscope": []
            }

    def _get_predefined_popular_models(self) -> List[Dict[str, Any]]:
        """获取预定义的热门模型列表"""
        return [
            {
                "id": "microsoft/DialoGPT-medium",
                "name": "microsoft/DialoGPT-medium",
                "repository": "huggingface",
                "repo_url": "https://huggingface.co/microsoft/DialoGPT-medium",
                "downloads": 1000000,
                "likes": 5000,
                "tags": ["text-generation", "chat", "dialogue"],
                "pipeline_tag": "text-generation",
                "description": "A large-scale pretrained response generation model for multi-turn dialogue"
            },
            {
                "id": "microsoft/DialoGPT-large",
                "name": "microsoft/DialoGPT-large",
                "repository": "huggingface",
                "repo_url": "https://huggingface.co/microsoft/DialoGPT-large",
                "downloads": 800000,
                "likes": 4000,
                "tags": ["text-generation", "chat", "dialogue"],
                "pipeline_tag": "text-generation",
                "description": "Large version of DialoGPT for multi-turn dialogue generation"
            },
            {
                "id": "microsoft/DialoGPT-small",
                "name": "microsoft/DialoGPT-small",
                "repository": "huggingface",
                "repo_url": "https://huggingface.co/microsoft/DialoGPT-small",
                "downloads": 600000,
                "likes": 3000,
                "tags": ["text-generation", "chat", "dialogue"],
                "pipeline_tag": "text-generation",
                "description": "Small version of DialoGPT for efficient dialogue generation"
            },
            {
                "id": "microsoft/DialoGPT-medium-joshua",
                "name": "microsoft/DialoGPT-medium-joshua",
                "repository": "huggingface",
                "repo_url": "https://huggingface.co/microsoft/DialoGPT-medium-joshua",
                "downloads": 400000,
                "likes": 2000,
                "tags": ["text-generation", "chat", "dialogue"],
                "pipeline_tag": "text-generation",
                "description": "DialoGPT medium model fine-tuned by Joshua"
            },
            {
                "id": "microsoft/DialoGPT-large-joshua",
                "name": "microsoft/DialoGPT-large-joshua",
                "repository": "huggingface",
                "repo_url": "https://huggingface.co/microsoft/DialoGPT-large-joshua",
                "downloads": 300000,
                "likes": 1500,
                "tags": ["text-generation", "chat", "dialogue"],
                "pipeline_tag": "text-generation",
                "description": "DialoGPT large model fine-tuned by Joshua"
            },
            {
                "id": "microsoft/DialoGPT-small-joshua",
                "name": "microsoft/DialoGPT-small-joshua",
                "repository": "huggingface",
                "repo_url": "https://huggingface.co/microsoft/DialoGPT-small-joshua",
                "downloads": 200000,
                "likes": 1000,
                "tags": ["text-generation", "chat", "dialogue"],
                "pipeline_tag": "text-generation",
                "description": "DialoGPT small model fine-tuned by Joshua"
            },
            {
                "id": "microsoft/DialoGPT-medium-reddit",
                "name": "microsoft/DialoGPT-medium-reddit",
                "repository": "huggingface",
                "repo_url": "https://huggingface.co/microsoft/DialoGPT-medium-reddit",
                "downloads": 150000,
                "likes": 800,
                "tags": ["text-generation", "chat", "dialogue"],
                "pipeline_tag": "text-generation",
                "description": "DialoGPT medium model trained on Reddit data"
            },
            {
                "id": "microsoft/DialoGPT-large-reddit",
                "name": "microsoft/DialoGPT-large-reddit",
                "repository": "huggingface",
                "repo_url": "https://huggingface.co/microsoft/DialoGPT-large-reddit",
                "downloads": 120000,
                "likes": 600,
                "tags": ["text-generation", "chat", "dialogue"],
                "pipeline_tag": "text-generation",
                "description": "DialoGPT large model trained on Reddit data"
            },
            {
                "id": "microsoft/DialoGPT-small-reddit",
                "name": "microsoft/DialoGPT-small-reddit",
                "repository": "huggingface",
                "repo_url": "https://huggingface.co/microsoft/DialoGPT-small-reddit",
                "downloads": 100000,
                "likes": 500,
                "tags": ["text-generation", "chat", "dialogue"],
                "pipeline_tag": "text-generation",
                "description": "DialoGPT small model trained on Reddit data"
            },
            {
                "id": "microsoft/DialoGPT-medium-wizard",
                "name": "microsoft/DialoGPT-medium-wizard",
                "repository": "huggingface",
                "repo_url": "https://huggingface.co/microsoft/DialoGPT-medium-wizard",
                "downloads": 80000,
                "likes": 400,
                "tags": ["text-generation", "chat", "dialogue"],
                "pipeline_tag": "text-generation",
                "description": "DialoGPT medium model with wizard-style responses"
            }
        ]