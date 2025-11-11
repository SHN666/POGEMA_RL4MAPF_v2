# 🚀 POGEMA PPE模块实验完整工作流程指南

## 📋 项目概览

本项目提供了一个完整的多AGV系统PPE（Plug-in Energy Efficiency）模块性能评估框架，使用POGEMA环境进行强化学习实验。

### 🎯 核心功能
- **GPU加速训练** - 支持CUDA加速，大幅提升训练速度
- **全面实验矩阵** - 16种配置 × 5种子 = 80次完整实验
- **自动化分析** - 统计显著性检验、协同效应分析
- **高级可视化** - 交互式图表和专业报告生成
- **模块化设计** - RAM、CAES、ERL、MMP四种PPE模块

## 🛠️ 环境准备

### 1. 激活GPU环境
```bash
conda activate pogema-gpu-pt311
```

### 2. 验证GPU支持
```bash
python -c "import torch; print(f'CUDA available: {torch.cuda.is_available()}, GPU count: {torch.cuda.device_count()}')"
```

预期输出: `CUDA available: True, GPU count: 1`

### 3. 验证实验系统
```bash
python scripts/reproduce.py --config configs/experiments.yaml --results-dir results --out results/bundles --dry-run
```

## 📊 实验执行

### 方式1: Dry Run测试
```bash
python scripts/reproduce.py --config configs/experiments.yaml --results-dir results --out results/bundles --dry-run
```

### 方式2: GPU加速完整运行
```bash
python scripts/reproduce.py --config configs/experiments.yaml --results-dir results --out results/bundles
```

### 方式3: 验证配置
```bash
python scripts/validate_experiment_matrix.py configs/experiments.yaml
```

## 📈 实验结果分析

### 1. 综合统计分析
```bash
python tools/comprehensive_analysis.py --results-dir results --output analysis_output
```

**输出文件:**
- `comprehensive_analysis_report.json` - 详细分析结果
- `experiments_summary.csv` - 实验摘要表格

### 2. 高级可视化生成
```bash
python scripts/advanced_plotting.py --results-dir results --output plots
```

**生成图表:**
- `performance_comparison.png` - 性能对比图
- `statistical_heatmap.png` - 统计显著性热图
- `module_synergy.png` - 模块协同效应图
- `training_curves.png` - 训练收敛曲线
- `comprehensive_dashboard.png` - 综合仪表板

### 3. 完整报告生成
```bash
python scripts/generate_final_report.py --results-dir results --output reports
```

**报告包含:**
- `PPE_Analysis_Report.html` - 交互式HTML报告
- 多个CSV数据表格
- 所有可视化图表
- 完整的分析结果

## 📁 项目结构

```
POGEMA_RL4MAPF_v2/
├── 📋 配置文件
│   ├── configs/experiments.yaml          # 实验矩阵配置
│   ├── configs/baseline_maddpg.yaml      # 基线训练配置
│   └── configs/eval.yaml                 # 评估配置
├── 🧠 核心算法
│   ├── agents/maddpg/                     # MADDPG智能体实现
│   ├── ppe/                              # PPE模块实现
│   │   ├── ram.py                        # RAM模块
│   │   ├── caes.py                       # CAES模块
│   │   ├── erl.py                        # ERL模块
│   │   └── mmp.py                        # MMP模块
├── 🛠️ 工具脚本
│   ├── scripts/reproduce.py              # 主实验执行器
│   ├── scripts/train.py                  # 训练脚本
│   ├── scripts/eval.py                   # 评估脚本
│   ├── scripts/advanced_plotting.py      # 高级可视化
│   ├── scripts/generate_final_report.py  # 报告生成器
│   └── tools/comprehensive_analysis.py   # 综合分析工具
├── 📊 输出目录
│   ├── results/                          # 实验结果
│   ├── plots/                            # 可视化图表
│   ├── reports/                          # 分析报告
│   └── analysis_output/                  # 分析结果
└── 📖 文档
    ├── EXPERIMENT_RUN_GUIDE.md           # 运行指南
    └── COMPLETE_WORKFLOW_GUIDE.md         # 完整流程指南（本文件）
```

## 🎯 实验矩阵详解

### 实验配置类型
1. **基线实验** (1个): 无PPE模块
2. **单模块实验** (4个): RAM/CAES/ERL/MMP单独启用
3. **双模块实验** (6个): 所有两两组合
4. **三模块实验** (4个): 所有三三组合
5. **四模块实验** (1个): 全部模块启用

### 统计可靠性
- **种子数量**: 每个配置使用5个不同随机种子
- **总运行次数**: 16配置 × 5种子 = 80次完整实验
- **统计检验**: Mann-Whitney U检验评估显著性

## 📊 分析维度

### 1. 性能指标
- **总能耗**: 主要优化目标
- **任务时长**: 完成时间
- **稳定性**: 结果一致性

### 2. 统计分析
- **显著性检验**: p < 0.05为统计显著
- **置信区间**: 95%置信度
- **效应大小**: Cohen's d值

### 3. 模块协同效应
- **叠加效应**: 多模块组合性能
- **协同增益**: 超过预期的性能提升
- **组合优化**: 最佳模块组合推荐

## 🔧 故障排除

### 常见问题

#### 1. GPU不可用
```bash
# 检查CUDA环境
nvidia-smi

# 重新激活环境
conda activate pogema-gpu-pt311
```

#### 2. 依赖包缺失
```bash
# 安装缺失依赖
pip install typer pyyaml pandas matplotlib seaborn jinja2
```

#### 3. 内存不足
```bash
# 减少并行实验数量
# 或使用更小的地图配置
```

#### 4. 路径问题
```bash
# 确保在项目根目录执行
cd G:\POGEMA_RL4MAPF_v2
```

## 📈 预期运行时间

### 硬件要求
- **GPU**: NVIDIA RTX 4060 Ti 或类似
- **内存**: 16GB+ 推荐
- **存储**: 20GB+ 可用空间

### 时间估算
- **单次实验**: 15-30分钟 (GPU加速)
- **完整矩阵**: 20-40小时 (单GPU)
- **分析报告**: 10-30分钟

### 优化建议
- 使用多GPU并行训练
- 分批执行实验
- 使用更小的测试集进行快速验证

## 🎯 成功标准

### 实验成功指标
1. **无错误完成**: 80次实验全部成功
2. **数据完整性**: 所有metrics文件生成
3. **统计分析**: 显著性检验通过
4. **报告生成**: HTML和CSV文件完整

### 性能提升目标
1. **能耗降低**: 目标 > 10% 改进
2. **任务时长**: 目标 > 5% 减少
3. **稳定性**: 标准差 < 均值的20%

## 📞 技术支持

### 检查日志
```bash
# 查看训练日志
tail -f results/{experiment_name}/{seed}/train.log

# 查看错误信息
grep -i error results/*/train.log
```

### 验证结果
```bash
# 检查结果文件完整性
ls -la results/bundles/
ls -la plots/
ls -la reports/
```

### 性能监控
```bash
# GPU使用率
nvidia-smi -l 1

# 系统资源
htop
```

---

## 🎉 快速开始

如果你是新用户，按以下步骤快速开始：

1. **激活环境**: `conda activate pogema-gpu-pt311`
2. **验证设置**: `python scripts/reproduce.py --config configs/experiments.yaml --dry-run`
3. **开始实验**: `python scripts/reproduce.py --config configs/experiments.yaml`
4. **生成报告**: `python scripts/generate_final_report.py`

**🎯 预计完整时间**: 24-48小时（包括实验和分析）

祝您实验顺利！如遇问题，请参考故障排除部分或检查日志文件。