# ADR-001 — Energy, Reward, and PPE Governance

**Status**: Accepted  
**Date**: 2025-10-28  
**Context**: Feature branch `001-multi-agv-energy-efficiency`

## Decision

1. **Energy Model**: Adopt a hybrid physical model with linear velocity and angular components (`env/energy.py`). Idle cost equals `30%` 的行驶功率，保证能耗曲线连续；能源目标由 D* Lite 路径估计并通过 ERL（启用时）进行残差修正。
2. **Reward Structure**: 使用五项权重组合（距离推进、对齐项、能耗差、拥堵缓解、障碍惩罚），并额外叠加 MMP 微操惩罚与碰撞惩罚。可在 `configs/baseline_maddpg.yaml` 中配置。
3. **PPE 模块治理**：
   - **RAM**：关键交叉单元以 ReservationBoard 管理；失败尝试达到 `timeout_steps` 自动退避。
   - **CAES**：ε 根据拥堵指标与 RAM 失败率动态调整，确保探索强度与拥堵程度正相关。
   - **ERL**：以残差网络学习真实能耗与目标能耗差异，训练频率和学习率在配置文件内受控。
   - **MMP**：对急停与大角速度施加惩罚，保证轨迹平滑。

## Rationale

- 通过显式能耗模型与残差校正，保证与 target.md 中的能源分析保持一致；
- RAM/CAES/MMP 均为轻量级调整，能够独立启用并在日志中输出指标，方便消融分析；
- 统一在 `configs/experiments.yaml` 中定义实验矩阵，确保 reproduce 流程可追溯；
- 指标记录扩展为 `ram_reserve_rate`、`ram_queue_avg`、`congestion_index`、`residual_error` 等，支持性能回归和统计检验。

## Consequences

- 训练脚本必须随运行记录启用的模块集合、配置哈希与指标；
- reproduce 管道需确保模块启用顺序与配置一致，并在 bundle 中保留 manifest；
- 日志文件体积将增大，但结构化 JSONL 允许后续过滤与聚合。

## Alternatives Considered

- **单一奖励函数**：无法针对拥堵与微操行为做细粒度控制；
- **全局 ε 调度**：缺乏拥堵反馈，无法体现 CAES 模块价值；
- **仅使用能量差**：在不同地图/任务难以适配，残差学习提供额外自适应能力。
