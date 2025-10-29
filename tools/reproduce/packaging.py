from __future__ import annotations

import shutil
from pathlib import Path


def create_archive(bundle_dir: Path, archive_name: str | None = None) -> Path:
    """Create a zip archive from the bundle directory."""
    archive_root = bundle_dir.resolve()
    output_base = archive_root / (archive_name or archive_root.name)
    archive_path = shutil.make_archive(str(output_base), "zip", root_dir=archive_root)
    return Path(archive_path)
