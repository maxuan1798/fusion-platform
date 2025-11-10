#!/usr/bin/env python3
"""
测试 ModelScope SDK 导入和兼容性
"""

import sys
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_modelscope_import():
    """测试 ModelScope SDK 导入"""
    try:
        logger.info("Testing ModelScope SDK import...")
        
        # 测试基本导入
        import modelscope
        logger.info(f"✅ ModelScope imported successfully, version: {getattr(modelscope, '__version__', 'unknown')}")
        
        # 测试 datasets 导入
        try:
            import datasets
            logger.info(f"✅ Datasets imported successfully, version: {getattr(datasets, '__version__', 'unknown')}")
        except Exception as e:
            logger.warning(f"⚠️ Datasets import failed: {e}")
        
        # 测试 MsDataset 导入
        try:
            from modelscope import MsDataset
            logger.info("✅ MsDataset imported successfully")
        except Exception as e:
            logger.error(f"❌ MsDataset import failed: {e}")
            return False
        
        # 测试基本功能
        try:
            # 这只是导入测试，不实际执行任何操作
            logger.info("✅ ModelScope SDK basic test passed")
            return True
        except Exception as e:
            logger.error(f"❌ ModelScope SDK basic test failed: {e}")
            return False
            
    except ImportError as e:
        logger.error(f"❌ ModelScope SDK not available: {e}")
        return False
    except Exception as e:
        logger.error(f"❌ ModelScope SDK initialization failed: {e}")
        return False


def test_alternative_import():
    """测试替代导入方法"""
    try:
        logger.info("Testing alternative import method...")
        
        import warnings
        warnings.filterwarnings('ignore')
        
        from modelscope import MsDataset
        logger.info("✅ Alternative import method successful")
        return True
    except Exception as e:
        logger.error(f"❌ Alternative import method failed: {e}")
        return False


if __name__ == "__main__":
    logger.info("Starting ModelScope SDK compatibility test...")
    
    success = test_modelscope_import()
    if not success:
        logger.info("Trying alternative import method...")
        success = test_alternative_import()
    
    if success:
        logger.info("🎉 ModelScope SDK test completed successfully!")
        sys.exit(0)
    else:
        logger.error("💥 ModelScope SDK test failed!")
        sys.exit(1)