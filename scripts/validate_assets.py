from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Optional

import typer

from env.entities import (
    AssetValidationError,
    load_map,
    load_tasks,
    validate_map,
    validate_tasks,
)

app = typer.Typer(pretty_exceptions_enable=False)


@app.command()
def main(
    map_path: Path = typer.Option(
        ..., exists=True, readable=True, help="Path to map YAML file"
    ),
    tasks_path: Optional[Path] = typer.Option(
        None, exists=True, readable=True, help="Optional path to tasks YAML file"
    ),
    output: Optional[Path] = typer.Option(
        None, help="Optional path to write structured validation report (JSON)"
    ),
) -> None:
    report = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "map_path": str(map_path),
        "tasks_path": str(tasks_path) if tasks_path else None,
        "map": {"valid": False, "errors": []},
        "tasks": {"valid": False, "errors": []},
    }
    exit_code = 0

    try:
        grid = load_map(map_path)
        validate_map(grid)
        report["map"]["valid"] = True
        report["map"]["dimensions"] = {
            "width": grid.grid_size[0],
            "height": grid.grid_size[1],
        }
        report["map"]["obstacles"] = len(grid.obstacles)
    except AssetValidationError as exc:
        report["map"]["errors"].append(str(exc))
        exit_code = 1

    if tasks_path is not None:
        try:
            tasks = load_tasks(tasks_path, grid if report["map"]["valid"] else None)
            validate_tasks(tasks, grid if report["map"]["valid"] else None)
            report["tasks"]["valid"] = True
            report["tasks"]["count"] = len(tasks)
        except AssetValidationError as exc:
            report["tasks"]["errors"].append(str(exc))
            exit_code = 1

    serialized = json.dumps(report, indent=2)
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(serialized + "\n", encoding="utf-8")
    typer.echo(serialized)
    raise typer.Exit(code=exit_code)


if __name__ == "__main__":
    app()
