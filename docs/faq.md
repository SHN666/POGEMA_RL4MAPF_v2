# FAQ — Multi-AGV Energy-Efficiency Suite

## 如何快速确认环境与资产有效？

运行以下命令，可快速校验地图与任务文件并生成示意图：

```bash
python scripts/validate_assets.py --map maps/base_82x66.yaml --tasks tasks/base_30.yaml --output tmp/asset_report.json
python scripts/plot_map.py --map maps/base_82x66.yaml --tasks tasks/base_30.yaml --out renders/maps
```

报告会指出不可达坐标或预约冲突建议，常见修复方式包括：

- 调整任务坐标至合法网格（`validate_assets.py` 报告中会给出示例）；
- 检查 `maps/base_82x66.yaml` 中的障碍物是否遮挡关键区域。

## 如何运行带 PPE 模块的消融实验？

`configs/experiments.yaml` 列出了基线与四个模块组合。使用 `make reproduce` 会按配置执行全部实验：

```bash
make reproduce  # 默认输出至 results/bundles
```

如需快速干跑验证，可加 `--dry-run`：

```bash
python scripts/reproduce.py --config configs/experiments.yaml --dry-run --out tmp/bundles
```

运行结束后可在 `results/bundles/bundle_manifest.json` 中查看各实验生成的指标文件，并在 `summary.json` 中查看能耗平均值。

## 训练或评估出现收敛异常怎么办？

- **奖励振荡/能耗发散**：尝试降低 `configs/baseline_maddpg.yaml` 中的学习率或提高 `tau`；
- **RAM 队列过长**：调整 `configs/experiments.yaml` 中 RAM 监控单元或缩短 `timeout_steps`；
- **ERL 残差不稳定**：检查 `ppe/erl/energy_residual.py` 的更新间隔，必要时增大 `update_interval` 或降低 `lr`；
- **CAES ε 过高**：调小 `caes.kappa` 或 `epsilon_max`，并确保拥堵指标输入合理。

## 生成的工件放在哪里？

- 训练：`results/<exp_name>/<timestamp>/` 包含 `metrics_episode.jsonl`、`manifest.json`、`checkpoints/`。
- 评估：同目录下的 `eval/` 子目录保存轨迹与评估指标。
- 打包：`results/bundles/` 内的 ZIP 归档及 `bundle_manifest.json` 汇总所有工件。

## 我可以自定义实验矩阵吗？

是的，编辑 `configs/experiments.yaml` 并添加自定义实验块即可。字段说明：

- `name`: 实验输出目录与图表标签。
- `enable/disable`: 需要开启/禁用的模块，`ALL` 可一次开启四个模块。
- `seeds`: 随机种子列表。

自定义后执行 `scripts/reproduce.py --config <your_config>` 即可重跑。
