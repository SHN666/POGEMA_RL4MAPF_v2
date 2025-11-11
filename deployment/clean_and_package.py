#!/usr/bin/env python3
"""
项目清理和打包脚本
用于服务器部署前的项目优化
"""

import os
import shutil
import argparse
from pathlib import Path

class ProjectCleaner:
    def __init__(self, project_root: str):
        self.project_root = Path(project_root)
        self.backup_root = Path(project_root).parent / "POGEMA_RL4MAPF_backup"

    def backup_original(self):
        """备份原始项目"""
        if self.backup_root.exists():
            print(f"备份目录已存在: {self.backup_root}")
            return

        print(f"备份原始项目到: {self.backup_root}")
        shutil.copytree(self.project_root, self.backup_root)

    def clean_results(self):
        """清理实验结果数据"""
        results_dir = self.project_root / "results"
        if results_dir.exists():
            size = self._get_dir_size(results_dir)
            print(f"清理实验结果数据: {size}")
            shutil.rmtree(results_dir)
            results_dir.mkdir()

    def clean_temp_files(self):
        """清理临时文件"""
        temp_dirs = ["tmp", "renders", "report", ".claude"]
        for temp_dir in temp_dirs:
            temp_path = self.project_root / temp_dir
            if temp_path.exists():
                size = self._get_dir_size(temp_path)
                print(f"清理临时目录 {temp_dir}: {size}")
                shutil.rmtree(temp_path)

    def move_analysis_tools(self):
        """移动分析工具到analysis目录"""
        analysis_tools_dir = self.project_root / "analysis" / "tools"
        analysis_tools_dir.mkdir(parents=True, exist_ok=True)

        # 移动Python分析脚本
        py_files = list(self.project_root.glob("*.py"))
        for py_file in py_files:
            if py_file.name not in ["setup.py", "run.sh"]:  # 保留关键脚本
                dest = analysis_tools_dir / py_file.name
                if not dest.exists():
                    shutil.move(str(py_file), str(dest))
                    print(f"移动分析脚本: {py_file.name}")

        # 移动报告文件
        report_files = list(self.project_root.glob("*analysis*.md"))
        report_dir = self.project_root / "report"
        report_dir.mkdir(exist_ok=True)

        for report_file in report_files:
            dest = report_dir / report_file.name
            if not dest.exists():
                shutil.move(str(report_file), str(dest))
                print(f"移动报告文件: {report_file.name}")

    def organize_docs(self):
        """整理文档文件"""
        docs_dir = self.project_root / "docs"
        docs_dir.mkdir(exist_ok=True)

        # 移动markdown文档
        md_files = list(self.project_root.glob("*.md"))
        for md_file in md_files:
            if md_file.name != "README.md":  # 保留主README
                dest = docs_dir / md_file.name
                if not dest.exists():
                    shutil.move(str(md_file), str(dest))
                    print(f"移动文档: {md_file.name}")

    def create_gitignore_optimized(self):
        """创建优化的.gitignore文件"""
        gitignore_content = """# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# 实验结果 (可重新生成)
results/
report/
*.csv
*.jsonl

# 临时文件
tmp/
renders/
logs/
*.log

# 环境文件
.env
.venv
env/
venv/
ENV/
env.bak/
venv.bak/

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# 系统
.DS_Store
Thumbs.db

# 分析工具缓存
.pytest_cache/
.coverage
htmlcov/

# 数据文件
*.pkl
*.h5
*.model
"""

        gitignore_path = self.project_root / ".gitignore"
        with open(gitignore_path, "w", encoding="utf-8") as f:
            f.write(gitignore_content)
        print("创建优化的.gitignore文件")

    def create_server_readme(self):
        """创建服务器部署README"""
        readme_content = """# POGEMA RL4MAPF - 服务器部署版本

## 快速开始

### 1. 环境准备
```bash
# 创建conda环境
conda create -n pogema python=3.8
conda activate pogema

# 安装依赖
pip install -r requirements/requirements.txt
```

### 2. 运行训练
```bash
# 基础训练
python scripts/train.py --config configs/baseline_maddpg.yaml

# 运行simple_test实验
python scripts/train.py --config configs/experiments_simple.yaml
```

### 3. 运行评估
```bash
python scripts/eval.py --config configs/eval.yaml
```

### 4. 分析结果
```bash
# 运行详细对比分析
python analysis/tools/detailed_comparison_analysis.py

# 查看报告
cat report/detailed_comparison_analysis.md
```

## 项目结构
- `core/` - 核心代码 (agents, env, ppe)
- `scripts/` - 执行脚本 (train.py, eval.py)
- `configs/` - 配置文件
- `maps/` - 地图文件
- `tasks/` - 任务定义
- `analysis/` - 分析工具
- `results/` - 实验结果 (运行时生成)

## 注意事项
1. 首次运行会自动创建 `results/` 目录
2. 所有分析工具都位于 `analysis/tools/` 目录
3. 配置文件在 `configs/` 目录中
4. 实验结果保存在 `results/` 目录
"""

        readme_path = self.project_root / "README_SERVER.md"
        with open(readme_path, "w", encoding="utf-8") as f:
            f.write(readme_content)
        print("创建服务器部署README")

    def _get_dir_size(self, path: Path) -> str:
        """获取目录大小"""
        total_size = 0
        for dirpath, dirnames, filenames in os.walk(path):
            for filename in filenames:
                file_path = os.path.join(dirpath, filename)
                if os.path.exists(file_path):
                    total_size += os.path.getsize(file_path)

        # 转换为人类可读格式
        for unit in ['B', 'KB', 'MB', 'GB']:
            if total_size < 1024.0:
                return f"{total_size:.1f}{unit}"
            total_size /= 1024.0
        return f"{total_size:.1f}TB"

    def get_project_stats(self):
        """获取项目统计信息"""
        print("\n项目统计信息:")
        print("=" * 50)

        total_size = self._get_dir_size(self.project_root)
        print(f"项目总大小: {total_size}")

        # 统计各部分大小
        important_dirs = ["core", "scripts", "configs", "maps", "tasks", "results", "analysis"]
        for dir_name in important_dirs:
            dir_path = self.project_root / dir_name
            if dir_path.exists():
                size = self._get_dir_size(dir_path)
                print(f"{dir_name}/: {size}")

    def run_cleanup(self, backup=True):
        """运行完整清理流程"""
        print("开始项目清理和优化...")

        if backup:
            self.backup_original()

        self.clean_results()
        self.clean_temp_files()
        self.move_analysis_tools()
        self.organize_docs()
        self.create_gitignore_optimized()
        self.create_server_readme()

        print("\n项目清理完成!")
        self.get_project_stats()

def main():
    parser = argparse.ArgumentParser(description="POGEMA项目清理和打包工具")
    parser.add_argument("--project-root", default=".", help="项目根目录路径")
    parser.add_argument("--no-backup", action="store_true", help="跳过备份")

    args = parser.parse_args()

    cleaner = ProjectCleaner(args.project_root)
    cleaner.run_cleanup(backup=not args.no_backup)

if __name__ == "__main__":
    main()