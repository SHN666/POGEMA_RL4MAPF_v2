# 📚 POGEMA RL4MAPF 文档中心

欢迎来到POGEMA RL4MAPF项目的文档中心！这里包含了项目的所有重要文档，帮助您快速了解和使用这个多AGV能量效率优化项目。

## 🚀 快速导航

### 📖 核心文档（必读）

| 文档 | 描述 | 适合人群 |
|------|------|----------|
| [📋 项目说明](../README.md) | 项目概述、架构、快速开始 | 所有用户 |
| [🎯 项目目标](../target.md) | 项目范围、成功标准、非目标 | 研究人员 |
| [🔧 技术实现说明](./POGEMA实现说明.md) | POGEMA架构、定制化设计、改进方向 | 开发者 |
| [🛠️ 完整工作流程](./COMPLETE_WORKFLOW_GUIDE.md) | GPU训练、实验矩阵、自动化分析 | 实验人员 |

### 📊 分析工具指南

| 文档 | 描述 | 适用场景 |
|------|------|----------|
| [📊 分析工具完整指南](./ANALYSIS_TOOLS_GUIDE.md) | 所有分析工具的详细使用说明 | 数据分析 |
| [🔬 高级模块分析](../report/detailed_comparison_analysis.md) | 详细对比分析报告（自动生成） | 性能评估 |
| [📝 分析摘要](../report/analysis_summary.md) | 简明扼要的分析结果（自动生成） | 快速查看 |

### 🚀 部署相关

| 文档 | 描述 | 适用场景 |
|------|------|----------|
| [🖥️ 服务器部署总结](./DEPLOYMENT_SUMMARY.md) | 项目优化、部署工具、使用指南 | 服务器部署 |
| [👨‍💻 开发指南](./DEVELOPMENT_GUIDE.md) | 开发规范、代码结构、测试指南 | 开发者 |
| [📋 版本更新记录](../CHANGELOG.md) | 项目版本历史和更新内容 | 所有用户 |

## 📂 文档结构

```
docs/
├── README.md                           # 📚 文档中心（本文件）
├── ANALYSIS_TOOLS_GUIDE.md             # 📊 分析工具指南
├── POGEMA实现说明.md                     # 🔧 技术实现说明
├── COMPLETE_WORKFLOW_GUIDE.md          # 🛠️ 完整工作流程
├── DEPLOYMENT_SUMMARY.md               # 🖥️ 服务器部署总结
└── DEVELOPMENT_GUIDE.md                # 👨‍💻 开发指南

project_root/
├── README.md                           # 📋 项目主说明
├── target.md                           # 🎯 项目目标和成功标准
├── CHANGELOG.md                        # 📋 版本更新记录
├── report/                             # 📊 自动生成的分析报告
└── deployment/                         # 🚀 部署工具和脚本
```

## 🎯 按使用场景导航

### 🔰 我是新用户
1. 阅读 [项目说明](../README.md) 了解项目概况
2. 查看 [快速开始部分](../README.md#quick-start) 快速上手
3. 运行 [分析工具](./ANALYSIS_TOOLS_GUIDE.md#快速开始) 查看结果

### 🧪 我是研究人员
1. 了解 [项目目标和成功标准](../target.md)
2. 阅读 [技术实现说明](./POGEMA实现说明.md) 理解技术细节
3. 使用 [完整工作流程](./COMPLETE_WORKFLOW_GUIDE.md) 运行实验
4. 查看 [分析工具指南](./ANALYSIS_TOOLS_GUIDE.md) 分析结果

### 👨‍💻 我是开发者
1. 遵循 [开发指南](./DEVELOPMENT_GUIDE.md) 进行开发
2. 理解 [技术实现说明](./POGEMA实现说明.md) 的架构设计
3. 查看 [版本更新记录](../CHANGELOG.md) 了解项目进展

### 🚀 我要部署到服务器
1. 阅读 [服务器部署总结](./DEPLOYMENT_SUMMARY.md)
2. 使用部署脚本自动配置环境
3. 运行实验验证部署结果

## 🔍 关键特性

### 🎯 核心研究内容
- **30个AGV** 在仓库环境中的能量效率优化
- **MADDPG算法** 作为基线强化学习方法
- **4个PPE模块**: RAM、CAES、ERL、MMP
- **消融研究**: 单模块 vs 模块组合效果

### 📊 分析能力
- **能量效率分析**: 详细排名和改进百分比
- **奖励性能分析**: 任务完成质量评估
- **协同效应分析**: 模块间相互作用量化
- **时间序列分析**: 训练过程追踪

### 🚀 部署优化
- **80%空间节省**: 从595MB优化到120MB
- **一键部署**: 自动环境配置和依赖安装
- **模块化设计**: 清晰的项目结构便于维护

## 💡 使用建议

### 🏃‍♂️ 快速体验
```bash
# 1. 运行详细分析
python analysis/tools/detailed_comparison_analysis.py

# 2. 查看结果
cat report/detailed_comparison_analysis.md
```

### 🔬 深入研究
```bash
# 1. 运行完整实验
python scripts/train.py --config configs/experiments_simple.yaml

# 2. 分析结果
python analysis/tools/detailed_comparison_analysis.py
```

### 🚀 服务器部署
```bash
# 1. 打包项目
python deployment/package_for_server.py

# 2. 上传并部署
./deployment/server_setup.sh
```

## 🤝 贡献指南

### 📝 文档贡献
- 保持文档的准确性和时效性
- 使用清晰的语言和结构化的格式
- 包含实际可运行的示例代码

### 🔧 代码贡献
- 遵循 [开发指南](./DEVELOPMENT_GUIDE.md) 中的规范
- 确保所有测试通过
- 更新相关文档

### 🐛 问题报告
- 提供详细的错误信息和复现步骤
- 包含系统环境和配置信息
- 附加相关的日志文件

## 📞 获取帮助

### 📚 查看文档
- 本文档中心提供完整的项目文档
- 每个文档都有详细的使用说明和示例

### 🔍 搜索技巧
- 使用文档目录快速定位相关内容
- 按使用场景导航找到适合的文档

### 💬 社区支持
- 查看项目的GitHub Issues
- 参与讨论和贡献

---

**🎉 开始您的POGEMA RL4MAPF探索之旅吧！**

如果您是第一次使用，建议从 [项目说明](../README.md) 开始，然后根据您的需求选择相应的文档进行深入学习。