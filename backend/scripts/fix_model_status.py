"""
修复模型状态脚本
用于修复卡在导入状态的模型
"""
import sys
import os

# 添加项目根目录到 Python 路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from application.services.model_import_service import ModelImportService


def main():
    """主函数"""
    print("开始检查卡在导入状态的模型...")

    # 获取卡在导入状态的模型
    stuck_models = ModelImportService.get_stuck_importing_models()

    if not stuck_models:
        print("✅ 没有发现卡在导入状态的模型")
        return

    print(f"发现 {len(stuck_models)} 个卡在导入状态的模型:")
    for model in stuck_models:
        print(f"  - 模型 ID: {model['id']}, 名称: {model['name']}")

    # 自动修复（无需用户确认）
    print("\n自动修复模型状态...")

    # 执行修复
    print("\n开始修复模型状态...")
    result = ModelImportService.fix_stuck_importing_models()

    print(f"\n修复结果:")
    print(f"  总共: {result['total']} 个模型")
    print(f"  修复成功: {result['fixed']} 个")
    print(f"  修复失败: {result['failed']} 个")
    print(f"  消息: {result['message']}")

    if result['fixed'] > 0:
        print("\n✅ 模型状态修复完成")
    else:
        print("\n❌ 模型状态修复失败")


if __name__ == "__main__":
    main()