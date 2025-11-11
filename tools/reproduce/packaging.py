from __future__ import annotations

import shutil
from pathlib import Path


def create_archive(bundle_dir: Path, archive_name: str | None = None) -> Path:
    """Create a zip archive from the bundle directory."""
    archive_root = bundle_dir.resolve()
    output_base = archive_root / (archive_name or archive_root.name)

    # 兼容不同Python版本的参数
    try:
        # 新版本Python
        archive_path = shutil.make_archive(str(output_base), "zip", root_dir=str(archive_root))
    except TypeError:
        # 旧版本Python
        archive_path = shutil.make_archive(str(output_base), "zip", str(archive_root))

    return Path(archive_path)
