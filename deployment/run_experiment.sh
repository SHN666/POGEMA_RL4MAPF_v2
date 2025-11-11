#!/bin/bash

# POGEMA RL4MAPF 实验运行脚本

set -e

# 默认参数
CONFIG_FILE="configs/experiments_simple.yaml"
OUTPUT_DIR="results"
LOG_FILE="logs/experiment_$(date +%Y%m%d_%H%M%S).log"
GPU_ID="0"
SEED="0"

# 解析命令行参数
while [[ $# -gt 0 ]]; do
    case $1 in
        --config)
            CONFIG_FILE="$2"
            shift 2
            ;;
        --output)
            OUTPUT_DIR="$2"
            shift 2
            ;;
        --log)
            LOG_FILE="$2"
            shift 2
            ;;
        --gpu)
            GPU_ID="$2"
            shift 2
            ;;
        --seed)
            SEED="$2"
            shift 2
            ;;
        -h|--help)
            echo "用法: $0 [选项]"
            echo ""
            echo "选项:"
            echo "  --config FILE     配置文件路径 (默认: configs/experiments_simple.yaml)"
            echo "  --output DIR      输出目录 (默认: results)"
            echo "  --log FILE        日志文件路径"
            echo "  --gpu ID          GPU设备ID (默认: 0)"
            echo "  --seed NUM        随机种子 (默认: 0)"
            echo "  -h, --help        显示帮助信息"
            exit 0
            ;;
        *)
            echo "未知选项: $1"
            exit 1
            ;;
    esac
done

# 创建必要目录
mkdir -p "$OUTPUT_DIR"
mkdir -p logs
mkdir -p report

# 设置环境变量
export CUDA_VISIBLE_DEVICES="$GPU_ID"
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

echo "======================================="
echo "POGEMA RL4MAPF 实验运行"
echo "======================================="
echo "配置文件: $CONFIG_FILE"
echo "输出目录: $OUTPUT_DIR"
echo "日志文件: $LOG_FILE"
echo "GPU设备: $GPU_ID"
echo "随机种子: $SEED"
echo "开始时间: $(date)"
echo "======================================="

# 运行实验
python scripts/train.py \
    --config "$CONFIG_FILE" \
    --output-dir "$OUTPUT_DIR" \
    --seed "$SEED" \
    2>&1 | tee "$LOG_FILE"

# 检查实验是否成功
if [ $? -eq 0 ]; then
    echo "======================================="
    echo "实验完成!"
    echo "结束时间: $(date)"
    echo "======================================="

    # 运行分析 (如果安装了分析工具)
    if [ -f "analysis/tools/detailed_comparison_analysis.py" ]; then
        echo "运行结果分析..."
        python analysis/tools/detailed_comparison_analysis.py
        echo "分析报告已生成到 report/ 目录"
    fi
else
    echo "======================================="
    echo "实验失败!"
    echo "请检查日志文件: $LOG_FILE"
    echo "======================================="
    exit 1
fi