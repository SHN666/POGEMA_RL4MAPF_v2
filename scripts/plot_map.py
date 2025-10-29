from __future__ import annotations

from pathlib import Path
from typing import Optional

import imageio.v2 as imageio
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import typer
from matplotlib.backends.backend_agg import FigureCanvasAgg

from env.entities import GridMap, Task, load_map, load_tasks

matplotlib.use("Agg")

app = typer.Typer(pretty_exceptions_enable=False)

ZONE_COLORS = {
    "door": "#1f77b4",
    "charging": "#ff7f0e",
    "parking": "#2ca02c",
    "office": "#9467bd",
    "repair": "#8c564b",
}


@app.command()
def main(
    map_path: Path = typer.Option(
        ..., exists=True, readable=True, help="Path to map YAML file"
    ),
    tasks_path: Optional[Path] = typer.Option(
        None, exists=True, readable=True, help="Optional path to tasks YAML file"
    ),
    out: Path = typer.Option(
        Path("renders/maps"), help="Output directory for generated artefacts"
    ),
    basename: Optional[str] = typer.Option(
        None, help="Optional base filename; defaults to derived map/tasks names"
    ),
) -> None:
    grid = load_map(map_path)
    tasks = load_tasks(tasks_path, grid) if tasks_path else []

    out.mkdir(parents=True, exist_ok=True)
    stem = basename or _default_stem(map_path, tasks_path)

    fig, ax = plt.subplots(figsize=(12, 10))
    _draw_grid(ax, grid)
    _draw_zones(ax, grid)
    _draw_tasks(ax, tasks)
    ax.set_title(f"Map: {grid.name} ({grid.grid_size[0]}x{grid.grid_size[1]})")
    ax.set_xlim(0, grid.grid_size[0])
    ax.set_ylim(0, grid.grid_size[1])
    ax.set_aspect("equal")
    ax.invert_yaxis()
    ax.axis("off")

    png_path = out / f"{stem}.png"
    svg_path = out / f"{stem}.svg"
    gif_path = out / f"{stem}.gif"

    fig.savefig(png_path, bbox_inches="tight", dpi=200)
    fig.savefig(svg_path, bbox_inches="tight")

    # Generate GIF (single frame for now)
    canvas = FigureCanvasAgg(fig)
    canvas.draw()
    frame = np.frombuffer(canvas.tostring_rgb(), dtype=np.uint8)
    frame = frame.reshape(canvas.get_width_height()[::-1] + (3,))
    imageio.imwrite(gif_path, frame, format="GIF")

    typer.echo(f"Saved map render to {png_path}, {svg_path}, and {gif_path}")


def _default_stem(map_path: Path, tasks_path: Optional[Path]) -> str:
    stem = map_path.stem
    if tasks_path:
        stem = f"{stem}_{tasks_path.stem}"
    return stem


def _draw_grid(ax: plt.Axes, grid: GridMap) -> None:
    width, height = grid.grid_size
    ax.set_xticks(range(width + 1))
    ax.set_yticks(range(height + 1))
    ax.grid(which="both", linestyle=":", linewidth=0.2, color="#cccccc")

    for x, y in grid.obstacles:
        rect = matplotlib.patches.Rectangle(
            (x, y), 1, 1, facecolor="#333333", edgecolor="#333333"
        )
        ax.add_patch(rect)


def _draw_zones(ax: plt.Axes, grid: GridMap) -> None:
    for name, cells in grid.zones.items():
        color = ZONE_COLORS.get(name, "#17becf")
        for x, y in cells:
            rect = matplotlib.patches.Rectangle(
                (x, y), 1, 1, facecolor=color, alpha=0.6
            )
            ax.add_patch(rect)
        if cells:
            centroid = np.mean(np.array(cells), axis=0)
            ax.text(
                centroid[0] + 0.5,
                centroid[1] + 0.5,
                name,
                ha="center",
                va="center",
                fontsize=8,
            )


def _draw_tasks(ax: plt.Axes, tasks: list[Task]) -> None:
    if not tasks:
        return
    loads = np.array([task.load for task in tasks])
    unloads = np.array([task.unload for task in tasks])
    ax.scatter(
        loads[:, 0] + 0.5,
        loads[:, 1] + 0.5,
        c="#d62728",
        marker="s",
        label="Load",
        s=20,
    )
    ax.scatter(
        unloads[:, 0] + 0.5,
        unloads[:, 1] + 0.5,
        c="#1f77b4",
        marker="o",
        label="Unload",
        s=20,
    )
    ax.legend(loc="upper right", fontsize=8)


if __name__ == "__main__":
    app()
