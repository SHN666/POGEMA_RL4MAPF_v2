#!/bin/bash

# Multi-episode experiments runner
# Usage: bash scripts/run_experiments_50ep.sh

set -e  # Exit on any error

EPISODES=50
CONFIG="configs/experiments.yaml"
BASE_CONFIG="configs/baseline_maddpg.yaml"
RESULTS_DIR="results_multi_ep"
TEMP_CONFIG="temp_${EPISODES}ep_config.yaml"

echo "🚀 Starting multi-episode experiments"
echo "📊 Episodes per experiment: $EPISODES"
echo "📋 Experiments config: $CONFIG"
echo "💾 Results directory: $RESULTS_DIR"
echo "=" * 80

# Create temporary config with desired episode count
python -c "
import yaml
import sys

# Load base config
with open('$BASE_CONFIG', 'r') as f:
    config = yaml.safe_load(f)

# Set episode count
if 'env' not in config:
    config['env'] = {}
config['env']['episodes'] = $EPISODES

# Write temporary config
with open('$TEMP_CONFIG', 'w') as f:
    yaml.dump(config, f, default_flow_style=False)

print(f'✅ Created temporary config: $TEMP_CONFIG')
"

# Load experiments
python -c "
import yaml
import subprocess
import sys

# Load experiments
with open('$CONFIG', 'r') as f:
    experiments = yaml.safe_load(f)['experiments']

print(f'📋 Found {len(experiments)} experiments to run')

for i, exp in enumerate(experiments, 1):
    name = exp['name']
    seeds = exp.get('seeds', [0])
    enable = exp.get('enable', [])
    disable = exp.get('disable', [])

    print(f'\\n📊 Experiment {i}/{len(experiments)}: {name}')

    for seed in seeds:
        print(f'  🔄 Running {name} seed={seed}')

        cmd = [
            'python', 'scripts1/train.py',
            '--config', '$TEMP_CONFIG',
            '--seed', str(seed),
            '--exp-name', f'{name}_{EPISODES}ep',
            '--results-dir', '$RESULTS_DIR'
        ]

        for module in enable:
            cmd.extend(['--enable', module])
        for module in disable:
            cmd.extend(['--disable', module])

        subprocess.run(cmd, check=True)
        print(f'  ✅ Completed {name} seed={seed}')
"

# Clean up temporary config
if [ -f "$TEMP_CONFIG" ]; then
    rm "$TEMP_CONFIG"
    echo "🧹 Cleaned up temporary config"
fi

echo ""
echo "=" * 80
echo "✅ All experiments completed!"
echo "💾 Results saved to: $RESULTS_DIR"
echo "=" * 80