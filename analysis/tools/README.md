# 分析工具目录

本目录包含了用于分析实验结果的各种Python脚本。

## 主要分析脚本

### 1. `detailed_comparison_analysis.py` - 详细对比分析 (推荐)
- 生成详细的模块对比分析报告
- 从奖励和能量两方面进行分析
- 类似于 `detailed_bundles_analysis.md` 格式

**使用方法:**
```bash
cd /path/to/project
python analysis/tools/detailed_comparison_analysis.py
```

### 2. `simple_test_analysis_simple.py` - 基础分析
- 全面的模块对比分析
- 生成CSV数据和详细报告

### 3. `advanced_module_analysis.py` - 高级分析
- 深度协同效应分析
- 模块贡献度分析

### 4. `analysis_summary_with_file.py` - 摘要生成
- 生成简明扼要的分析摘要

## 输出文件
所有分析报告都保存在 `report/` 目录中。