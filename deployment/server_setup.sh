#!/bin/bash

# POGEMA RL4MAPF 服务器部署脚本

set -e

echo "======================================="
echo "POGEMA RL4MAPF 服务器部署脚本"
echo "======================================="

# 检查Python版本
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "检测到Python版本: $python_version"

# 检查是否存在conda
if command -v conda &> /dev/null; then
    echo "检测到conda环境"
    USE_CONDA=true
else
    echo "未检测到conda，将使用pip"
    USE_CONDA=false
fi

# 创建虚拟环境
if [ "$USE_CONDA" = true ]; then
    echo "创建conda环境..."
    conda create -n pogema_rl python=3.8 -y
    echo "激活conda环境..."
    source activate pogema_rl
else
    echo "创建Python虚拟环境..."
    python3 -m venv pogema_rl
    echo "激活虚拟环境..."
    source pogema_rl/bin/activate
fi

# 安装系统依赖
echo "安装系统依赖..."
if command -v apt-get &> /dev/null; then
    sudo apt-get update
    sudo apt-get install -y build-essential cmake
elif command -v yum &> /dev/null; then
    sudo yum groupinstall -y "Development Tools"
    sudo yum install -y cmake
fi

# 安装Python依赖
echo "安装Python依赖..."
pip install --upgrade pip

# 基础依赖
pip install numpy scipy matplotlib seaborn pandas
pip install torch torchvision torchaudio
pip install gymnasium pettingzoo
pip install tqdm tensorboard
pip install pyyaml argparse
pip install opencv-python
pip install networkx

# 机器学习依赖
pip install scikit-learn
pip install stable-baselines3

# 可视化依赖
pip install plotly dash
pip install jupyter notebook

# 开发工具
pip install pytest black flake8

echo "依赖安装完成!"

# 创建必要的目录
echo "创建目录结构..."
mkdir -p results
mkdir -p report
mkdir -p logs

# 设置权限
chmod +x scripts/*.py
chmod +x analysis/tools/*.py

echo "======================================="
echo "部署完成!"
echo "======================================="

if [ "$USE_CONDA" = true ]; then
    echo "激活环境命令: conda activate pogema_rl"
else
    echo "激活环境命令: source pogema_rl/bin/activate"
fi

echo ""
echo "运行训练命令:"
echo "python scripts/train.py --config configs/baseline_maddpg.yaml"
echo ""
echo "运行评估命令:"
echo "python scripts/eval.py --config configs/eval.yaml"