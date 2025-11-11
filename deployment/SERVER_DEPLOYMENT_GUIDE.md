# 🚀 POGEMA RL4MAPF 服务器部署指南

本指南将帮助您在服务器上部署和运行 POGEMA RL4MAPF 项目。

## 📋 系统要求

### 硬件要求
- **CPU**: 4核心以上 (推荐8核心)
- **内存**: 8GB以上 (推荐16GB)
- **存储**: 20GB可用空间
- **GPU**: 可选，但强烈推荐 (NVIDIA GPU with CUDA support)

### 软件要求
- **操作系统**: Linux (Ubuntu 18.04+, CentOS 7+) 或 macOS
- **Python**: 3.7-3.9
- **Git**: 用于版本控制

## 🛠️ 部署步骤

### 步骤1: 获取项目代码

```bash
# 克隆项目 (如果使用Git)
git clone <repository-url>
cd POGEMA_RL4MAPF_v2

# 或者上传项目文件到服务器
# scp -r POGEMA_RL4MAPF_v2 user@server:/path/to/
```

### 步骤2: 运行自动部署脚本

```bash
# 进入项目目录
cd POGEMA_RL4MAPF_v2

# 运行部署脚本
chmod +x deployment/server_setup.sh
./deployment/server_setup.sh
```

### 步骤3: 手动部署 (可选)

如果自动脚本失败，可以手动执行以下步骤：

#### 3.1 创建虚拟环境

```bash
# 使用conda (推荐)
conda create -n pogema_rl python=3.8 -y
conda activate pogema_rl

# 或使用venv
python3 -m venv pogema_rl
source pogema_rl/bin/activate
```

#### 3.2 安装依赖

```bash
# 升级pip
pip install --upgrade pip

# 安装基础依赖
pip install -r requirements/requirements.txt
```

#### 3.3 创建目录结构

```bash
mkdir -p results report logs
```

## 🏃‍♂️ 运行实验

### 基础训练

```bash
# 运行基线训练
python scripts/train.py --config configs/baseline_maddpg.yaml

# 运行simple_test实验
python scripts/train.py --config configs/experiments_simple.yaml
```

### 评估模型

```bash
# 评估训练好的模型
python scripts/eval.py --config configs/eval.yaml
```

### 批量实验

```bash
# 运行完整实验矩阵
python scripts/train.py --config configs/experiments.yaml

# 复现实验结果
python scripts/reproduce.py --config configs/experiments.yaml
```

## 📊 分析结果

### 运行分析工具

```bash
# 详细对比分析 (推荐)
python analysis/tools/detailed_comparison_analysis.py

# 基础分析
python analysis/tools/simple_test_analysis_simple.py

# 生成摘要
python analysis/tools/analysis_summary_with_file.py
```

### 查看结果

```bash
# 查看分析报告
cat report/detailed_comparison_analysis.md

# 查看性能数据
cat report/performance_metrics.csv
```

## 🗂️ 项目结构

```
POGEMA_RL4MAPF_v2/
├── core/                           # 核心代码
│   ├── agents/                      # 智能体实现
│   ├── env/                         # 环境实现
│   └── ppe/                         # PPE模块
├── scripts/                        # 执行脚本
│   ├── train.py                     # 训练脚本
│   ├── eval.py                      # 评估脚本
│   └── reproduce.py                 # 复现脚本
├── configs/                        # 配置文件
├── maps/                          # 地图文件
├── tasks/                          # 任务定义
├── analysis/                       # 分析工具
│   └── tools/
├── results/                        # 实验结果
├── report/                         # 分析报告
├── requirements/                   # 依赖文件
└── deployment/                     # 部署脚本
```

## ⚙️ 配置说明

### 训练配置
主要配置文件位于 `configs/` 目录：

- `baseline_maddpg.yaml` - 基线MADDPG算法配置
- `experiments_simple.yaml` - 简化实验矩阵
- `experiments.yaml` - 完整实验矩阵
- `eval.yaml` - 评估配置

### 关键参数
```yaml
# 在配置文件中调整这些参数
train:
  episodes: 1000           # 训练轮数
  save_interval: 100       # 保存间隔

env:
  num_agents: 30           # AGV数量
  max_steps: 128          # 最大步数

algorithm:
  learning_rate: 0.001     # 学习率
  batch_size: 64          # 批量大小
```

## 🔧 故障排除

### 常见问题

#### 1. 内存不足
```bash
# 解决方案：减少批量大小或AGV数量
# 修改配置文件中的 batch_size 和 num_agents
```

#### 2. GPU不可用
```bash
# 检查CUDA安装
nvidia-smi

# 检查PyTorch CUDA支持
python -c "import torch; print(torch.cuda.is_available())"

# 如果GPU不可用，强制使用CPU
export CUDA_VISIBLE_DEVICES=""
```

#### 3. 依赖安装失败
```bash
# 更新pip
pip install --upgrade pip

# 清理缓存
pip cache purge

# 重新安装
pip install -r requirements/requirements.txt --no-cache-dir
```

#### 4. 权限问题
```bash
# 设置执行权限
chmod +x scripts/*.py
chmod +x analysis/tools/*.py
```

### 日志和调试

```bash
# 查看训练日志
tail -f logs/training.log

# 启用详细日志
python scripts/train.py --config configs/baseline_maddpg.yaml --verbose

# 使用调试模式
python -m pdb scripts/train.py --config configs/baseline_maddpg.yaml
```

## 📈 性能优化

### GPU优化
```bash
# 设置GPU内存增长
export PYTORCH_CUDA_ALLOC_CONF=max_split_size_mb:128

# 使用混合精度训练
# 在配置文件中设置
train:
  mixed_precision: true
```

### 并行化
```bash
# 使用多进程数据加载
# 在配置文件中设置
env:
  num_workers: 4
```

## 🔐 安全注意事项

1. **权限管理**: 确保适当的文件权限
2. **端口安全**: 如果使用Web界面，配置防火墙
3. **数据备份**: 定期备份实验结果
4. **资源监控**: 监控CPU和内存使用

## 📞 获取帮助

### 查看文档
```bash
# 查看完整文档
cat docs/README.md

# 查看快速开始指南
cat QUICK_START_GUIDE.md
```

### 调试模式
```bash
# 启用调试输出
export PYTHONPATH=$PYTHONPATH:.
python -v scripts/train.py --config configs/baseline_maddpg.yaml
```

---

🎉 **恭喜！** 您现在可以在服务器上运行 POGEMA RL4MAPF 项目了！

如果遇到问题，请检查日志文件或参考故障排除部分。