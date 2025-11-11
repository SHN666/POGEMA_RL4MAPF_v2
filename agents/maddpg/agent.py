# -*- coding: utf-8 -*-
"""MADDPG智能体实现

实现了多智能体深度确定性策略梯度算法，支持集中训练分散执行。
包含Actor-Critic架构、经验回放和目标网络。
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, Iterable, Mapping

import numpy as np
import torch
from torch import nn
from torch.optim import Adam

from agents.maddpg.replay_buffer import ReplayBuffer
from configs import MADDPGConfig


# 构建多层感知机网络
def _build_mlp(input_dim: int, hidden_dim: int, output_dim: int, activation: Callable[[], nn.Module]) -> nn.Sequential:
    return nn.Sequential(
        nn.Linear(input_dim, hidden_dim),
        activation(),
        nn.Linear(hidden_dim, hidden_dim),
        activation(),
        nn.Linear(hidden_dim, output_dim),
    )


# Actor网络：策略网络，输出确定性动作
class Actor(nn.Module):
    def __init__(self, observation_dim: int, action_dim: int, hidden_dim: int = 128) -> None:
        super().__init__()
        # 构建MLP网络
        self.net = _build_mlp(observation_dim, hidden_dim, action_dim, nn.ReLU)
        # 使用tanh激活函数限制动作范围
        self.tanh = nn.Tanh()

    # 前向传播
    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        return self.tanh(self.net(obs))


# Critic网络：值函数网络，评估状态-动作对的价值
class Critic(nn.Module):
    def __init__(self, total_observation_dim: int, total_action_dim: int, hidden_dim: int = 256) -> None:
        super().__init__()
        # 输入维度为所有智能体的观察和动作
        input_dim = total_observation_dim + total_action_dim
        # 构建MLP网络，输出单一Q值
        self.net = _build_mlp(input_dim, hidden_dim, 1, nn.ReLU)

    # 前向传播，连接观察和动作
    def forward(self, obs: torch.Tensor, actions: torch.Tensor) -> torch.Tensor:
        x = torch.cat([obs, actions], dim=-1)
        return self.net(x)


# MADDPG算法状态
@dataclass
class MADDPGState:
    # 当前探索率
    epsilon: float
    # 训练步数
    step: int = 0


# MADDPG智能体主类
class MADDPGAgent:
    # 初始化MADDPG智能体
    def __init__(
        self,
        num_agents: int,
        observation_dim: int,
        action_dim: int,
        config: MADDPGConfig,
        device: torch.device | None = None,
    ) -> None:
        # 保存配置参数
        self._config = config
        self._num_agents = num_agents
        self._observation_dim = observation_dim
        self._action_dim = action_dim
        self._device = device or torch.device("cpu")
        # 创建经验回放缓冲区
        self._buffer = ReplayBuffer(
            capacity=config.buffer_size,
            num_agents=num_agents,
            observation_dim=observation_dim,
            action_dim=action_dim,
        )
        # 网络隐藏层维度
        hidden_dim = 128
        # 初始化Actor网络和目标网络
        self.actor = Actor(observation_dim, action_dim, hidden_dim).to(self._device)
        self.actor_target = Actor(observation_dim, action_dim, hidden_dim).to(self._device)
        # 初始化Critic网络和目标网络（输入所有智能体的观察和动作）
        self.critic = Critic(num_agents * observation_dim, num_agents * action_dim, hidden_dim * 2).to(self._device)
        self.critic_target = Critic(
            num_agents * observation_dim, num_agents * action_dim, hidden_dim * 2
        ).to(self._device)
        # 目标网络权重初始化
        self.actor_target.load_state_dict(self.actor.state_dict())
        self.critic_target.load_state_dict(self.critic.state_dict())
        # 初始化优化器
        self.actor_optimizer = Adam(self.actor.parameters(), lr=config.actor_lr)
        self.critic_optimizer = Adam(self.critic.parameters(), lr=config.critic_lr)
        # 初始化算法状态
        self._state = MADDPGState(epsilon=config.epsilon_start)

    # 获取经验回放缓冲区
    @property
    def replay_buffer(self) -> ReplayBuffer:
        return self._buffer

    # 选择动作（带探索噪声）
    def select_action(self, observation: np.ndarray, explore: bool = True) -> np.ndarray:
        # 将观察转换为张量
        obs_tensor = torch.from_numpy(observation.astype(np.float32)).to(self._device)
        # Actor网络输出确定性动作
        with torch.no_grad():
            action = self.actor(obs_tensor).cpu().numpy()
        # 添加探索噪声
        if explore:
            noise = np.random.normal(0, self._state.epsilon, size=action.shape)
            action = np.clip(action + noise, -1.0, 1.0)
        # 衰减探索率
        self._decay_epsilon()
        return action

    # 存储转移经验到回放缓冲区
    def store_transition(
        self,
        observations: np.ndarray,
        actions: np.ndarray,
        rewards: np.ndarray,
        next_observations: np.ndarray,
        dones: np.ndarray,
    ) -> None:
        # 将数据转换为适当类型并存储
        self._buffer.add(
            observations.astype(np.float32),
            actions.astype(np.float32),
            rewards.astype(np.float32),
            next_observations.astype(np.float32),
            dones.astype(np.bool_),
        )

    # 更新网络参数
    def update(self, batch_size: int) -> Dict[str, float]:
        # 检查缓冲区是否有足够数据
        if len(self._buffer) < batch_size:
            return {"critic_loss": 0.0, "actor_loss": 0.0}
        # 从缓冲区采样批次数据
        batch = self._buffer.sample(batch_size)
        obs = torch.from_numpy(batch.observations).to(self._device)
        actions = torch.from_numpy(batch.actions).to(self._device)
        rewards = torch.from_numpy(batch.rewards).to(self._device)
        next_obs = torch.from_numpy(batch.next_observations).to(self._device)
        dones = torch.from_numpy(batch.dones.astype(np.float32)).to(self._device)

        # 展平数据以适应Critic网络输入
        obs_flat = obs.view(batch_size, -1)
        actions_flat = actions.view(batch_size, -1)
        next_obs_flat = next_obs.view(batch_size, -1)

        # 计算目标Q值
        with torch.no_grad():
            next_actions_list = []
            # 为每个智能体计算下一状态动作
            for agent_idx in range(self._num_agents):
                agent_obs = next_obs[:, agent_idx, :]
                next_actions_list.append(self.actor_target(agent_obs))
            next_actions = torch.stack(next_actions_list, dim=1)
            next_actions_flat = next_actions.view(batch_size, -1)
            # 使用目标Critic网络计算目标Q值
            target_q = self.critic_target(next_obs_flat, next_actions_flat)
            # 确保rewards和dones的维度与target_q匹配
            if rewards.dim() == 2:  # [batch_size, num_agents]
                rewards_sum = rewards.sum(dim=1, keepdim=True)  # [batch_size, 1]
            else:  # [batch_size]
                rewards_sum = rewards.unsqueeze(1)  # [batch_size, 1]

            if dones.dim() == 2:  # [batch_size, num_agents]
                dones = dones[:, 0:1]  # 取第一个智能体的done状态 [batch_size, 1]
            elif dones.dim() == 1:  # [batch_size]
                dones = dones.unsqueeze(1)  # [batch_size, 1]

            # TD目标：r + γ * (1 - done) * Q'
            y = rewards_sum + self._config.gamma * (1.0 - dones) * target_q

        # 计算当前Q值并更新Critic网络
        current_q = self.critic(obs_flat, actions_flat)
        critic_loss = torch.nn.functional.mse_loss(current_q, y)
        self.critic_optimizer.zero_grad()
        critic_loss.backward()
        # 梯度裁剪
        torch.nn.utils.clip_grad_norm_(self.critic.parameters(), max_norm=1.0)
        self.critic_optimizer.step()

        # 更新Actor网络
        current_actions_list = []
        # 为每个智能体计算当前动作
        for agent_idx in range(self._num_agents):
            agent_obs = obs[:, agent_idx, :]
            current_actions_list.append(self.actor(agent_obs))
        current_actions = torch.stack(current_actions_list, dim=1)
        current_actions_flat = current_actions.view(batch_size, -1)
        # Actor通过最大化Q值进行策略梯度更新
        actor_loss = -self.critic(obs_flat, current_actions_flat).mean()
        self.actor_optimizer.zero_grad()
        actor_loss.backward()
        # 梯度裁剪
        torch.nn.utils.clip_grad_norm_(self.actor.parameters(), max_norm=1.0)
        self.actor_optimizer.step()

        # 软更新目标网络
        self._soft_update(self.actor_target, self.actor)
        self._soft_update(self.critic_target, self.critic)

        return {
            "critic_loss": float(critic_loss.item()),
            "actor_loss": float(actor_loss.item()),
            "epsilon": self._state.epsilon,
        }

    # 获取当前探索率
    @property
    def epsilon(self) -> float:
        return self._state.epsilon

    # 设置探索率
    def set_epsilon(self, value: float) -> None:
        self._state.epsilon = max(self._config.epsilon_final, min(self._config.epsilon_start, value))

    # 软更新目标网络
    def _soft_update(self, target: nn.Module, source: nn.Module) -> None:
        for target_param, source_param in zip(target.parameters(), source.parameters()):
            # θ' = τ * θ + (1 - τ) * θ'
            target_param.data.copy_(
                (1.0 - self._config.tau) * target_param.data + self._config.tau * source_param.data
            )

    # 衰减探索率
    def _decay_epsilon(self) -> None:
        self._state.step += 1
        # 线性衰减
        decay = (self._config.epsilon_start - self._config.epsilon_final) / max(
            1, self._config.epsilon_decay_steps
        )
        self._state.epsilon = max(self._config.epsilon_final, self._state.epsilon - decay)

    # 保存模型检查点
    def save(self, path: str | Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save(
            {
                "actor": self.actor.state_dict(),
                "critic": self.critic.state_dict(),
                "actor_target": self.actor_target.state_dict(),
                "critic_target": self.critic_target.state_dict(),
                "actor_optimizer": self.actor_optimizer.state_dict(),
                "critic_optimizer": self.critic_optimizer.state_dict(),
                "epsilon": self._state.epsilon,
                "step": self._state.step,
            },
            path,
        )

    # 加载模型检查点
    def load(self, path: str | Path) -> None:
        checkpoint = torch.load(path, map_location=self._device)
        self.actor.load_state_dict(checkpoint["actor"])
        self.critic.load_state_dict(checkpoint["critic"])
        self.actor_target.load_state_dict(checkpoint["actor_target"])
        self.critic_target.load_state_dict(checkpoint["critic_target"])
        self.actor_optimizer.load_state_dict(checkpoint["actor_optimizer"])
        self.critic_optimizer.load_state_dict(checkpoint["critic_optimizer"])
        # 恢复训练状态
        self._state.epsilon = checkpoint.get("epsilon", self._config.epsilon_final)
        self._state.step = checkpoint.get("step", 0)
