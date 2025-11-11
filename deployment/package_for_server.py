#!/usr/bin/env python3
"""
项目打包脚本
将项目打包并压缩，准备上传到服务器
"""

import os
import shutil
import tarfile
import zipfile
from pathlib import Path
import argparse

class ProjectPackager:
    def __init__(self, project_root: str):
        self.project_root = Path(project_root).resolve()
        self.package_name = "POGEMA_RL4MAPF_server"

    def create_package_structure(self, target_dir: Path):
        """创建服务器部署的项目结构"""
        print(f"创建项目结构在: {target_dir}")

        # 核心目录
        core_dirs = [
            "core",
            "scripts",
            "configs",
            "maps",
            "tasks",
            "analysis/tools",
            "requirements",
            "docs"
        ]

        for dir_name in core_dirs:
            src = self.project_root / dir_name
            dst = target_dir / dir_name

            if src.exists():
                print(f"复制目录: {dir_name}")
                shutil.copytree(src, dst, dirs_exist_ok=True)
            else:
                print(f"警告: 目录不存在 {dir_name}")
                dst.mkdir(parents=True, exist_ok=True)

        # 复制关键文件
        key_files = [
            "README.md",
            "setup.py",
            "Makefile",
            ".gitignore"
        ]

        for file_name in key_files:
            src = self.project_root / file_name
            dst = target_dir / file_name

            if src.exists():
                print(f"复制文件: {file_name}")
                shutil.copy2(src, dst)

        # 创建必要的空目录
        empty_dirs = ["results", "report", "logs"]
        for dir_name in empty_dirs:
            (target_dir / dir_name).mkdir(exist_ok=True)
            (target_dir / dir_name / ".gitkeep").touch()

        # 复制部署脚本
        deploy_src = self.project_root / "deployment"
        if deploy_src.exists():
            deploy_dst = target_dir / "deployment"
            shutil.copytree(deploy_src, deploy_dst, dirs_exist_ok=True)

        # 创建服务器专用README
        server_readme = """# POGEMA RL4MAPF - 服务器部署版本

## 快速开始

### 1. 解压项目
```bash
tar -xzf POGEMA_RL4MAPF_server.tar.gz
cd POGEMA_RL4MAPF_server
```

### 2. 运行部署脚本
```bash
chmod +x deployment/server_setup.sh
./deployment/server_setup.sh
```

### 3. 运行实验
```bash
# 使用快速运行脚本
chmod +x deployment/run_experiment.sh
./deployment/run_experiment.sh --config configs/experiments_simple.yaml

# 或直接运行
python scripts/train.py --config configs/experiments_simple.yaml
```

### 4. 分析结果
```bash
python analysis/tools/detailed_comparison_analysis.py
cat report/detailed_comparison_analysis.md
```

## 项目结构
- `core/` - 核心代码 (agents, env, ppe)
- `scripts/` - 执行脚本
- `configs/` - 配置文件
- `analysis/tools/` - 分析工具
- `deployment/` - 部署脚本

更多信息请查看 `deployment/SERVER_DEPLOYMENT_GUIDE.md`
"""

        with open(target_dir / "README_SERVER.md", "w", encoding="utf-8") as f:
            f.write(server_readme)

        # 创建.gitignore (服务器版)
        server_gitignore = """# Python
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

# 实验结果
results/
report/
*.csv
*.jsonl
*.log

# 临时文件
tmp/
renders/
logs/

# 环境文件
.env
.venv
env/
venv/
ENV/

# IDE
.vscode/
.idea/
*.swp
*.swo

# 系统
.DS_Store
Thumbs.db

# 分析缓存
.pytest_cache/
.coverage
htmlcov/
"""

        with open(target_dir / ".gitignore", "w", encoding="utf-8") as f:
            f.write(server_gitignore)

    def get_package_size(self, package_dir: Path) -> str:
        """获取打包后的大小"""
        total_size = 0
        for dirpath, dirnames, filenames in os.walk(package_dir):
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

    def create_tarball(self, package_dir: Path, output_dir: Path):
        """创建tar.gz压缩包"""
        tarball_path = output_dir / f"{self.package_name}.tar.gz"

        print(f"创建压缩包: {tarball_path}")

        with tarfile.open(tarball_path, "w:gz") as tar:
            tar.add(package_dir, arcname=self.package_name)

        return tarball_path

    def create_zip(self, package_dir: Path, output_dir: Path):
        """创建zip压缩包"""
        zip_path = output_dir / f"{self.package_name}.zip"

        print(f"创建ZIP包: {zip_path}")

        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for file_path in package_dir.rglob('*'):
                if file_path.is_file():
                    arcname = file_path.relative_to(package_dir.parent)
                    zipf.write(file_path, arcname)

        return zip_path

    def package(self, output_dir: str = ".", format: str = "tar", include_dev: bool = False):
        """执行打包流程"""
        output_path = Path(output_dir).resolve()
        package_dir = output_path / self.package_name

        print("=======================================")
        print("POGEMA RL4MAPF 项目打包工具")
        print("=======================================")
        print(f"源目录: {self.project_root}")
        print(f"输出目录: {output_path}")
        print(f"打包格式: {format}")
        print("=======================================")

        # 清理旧的打包目录
        if package_dir.exists():
            print(f"清理旧目录: {package_dir}")
            shutil.rmtree(package_dir)

        # 创建项目结构
        self.create_package_structure(package_dir)

        # 获取大小信息
        size = self.get_package_size(package_dir)
        print(f"打包大小: {size}")

        # 创建压缩包
        if format.lower() == "tar":
            archive_path = self.create_tarball(package_dir, output_path)
        elif format.lower() == "zip":
            archive_path = self.create_zip(package_dir, output_path)
        else:
            raise ValueError(f"不支持的格式: {format}")

        # 清理临时目录
        shutil.rmtree(package_dir)

        # 显示结果
        archive_size = self.get_package_size(archive_path)
        print("=======================================")
        print("打包完成!")
        print(f"压缩包: {archive_path}")
        print(f"压缩包大小: {archive_size}")
        print("=======================================")

        return archive_path

def main():
    parser = argparse.ArgumentParser(description="POGEMA项目打包工具")
    parser.add_argument("--project-root", default=".", help="项目根目录")
    parser.add_argument("--output-dir", default=".", help="输出目录")
    parser.add_argument("--format", choices=["tar", "zip"], default="tar", help="压缩格式")
    parser.add_argument("--package-name", default="POGEMA_RL4MAPF_server", help="打包名称")

    args = parser.parse_args()

    packager = ProjectPackager(args.project_root)
    packager.package_name = args.package_name

    try:
        archive_path = packager.package(args.output_dir, args.format)
        print(f"\n✅ 成功创建: {archive_path}")
    except Exception as e:
        print(f"\n❌ 打包失败: {e}")
        return 1

    return 0

if __name__ == "__main__":
    exit(main())