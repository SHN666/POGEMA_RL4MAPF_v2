#!/usr/bin/env python3
"""测试 PYTHONPATH 设置效果"""

import sys
print("=== Python 路径测试 ===")
print(f"当前工作目录: {__import__('os').getcwd()}")
print(f"Python 版本: {sys.version}")

print(f"\n=== 模块搜索路径 ===")
for i, path in enumerate(sys.path[:5]):  # 显示前5个路径
    print(f"{i+1}. {path}")

# 测试导入
print(f"\n=== 模块导入测试 ===")
try:
    import agents
    print("✓ agents 模块导入成功")
except ImportError as e:
    print(f"✗ agents 模块导入失败: {e}")

try:
    from agents.maddpg.agent import MADDPGAgent
    print("✓ MADDPGAgent 导入成功")
except ImportError as e:
    print(f"✗ MADDPGAgent 导入失败: {e}")

try:
    import env
    print("✓ env 模块导入成功")
except ImportError as e:
    print(f"✗ env 模块导入失败: {e}")

try:
    import ppe
    print("✓ ppe 模块导入成功")
except ImportError as e:
    print(f"✗ ppe 模块导入失败: {e}")

try:
    import tools
    print("✓ tools 模块导入成功")
except ImportError as e:
    print(f"✗ tools 模块导入失败: {e}")

print(f"\n=== 建议 ===")
print("如果导入失败，请使用以下命令:")
print("PowerShell: $env:PYTHONPATH = \".\"; python scripts/test_pythonpath.py")
print("CMD: set PYTHONPATH=. && python scripts\test_pythonpath.py")