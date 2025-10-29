from __future__ import annotations

from pathlib import Path

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from tools.reproduce.bundler import BundleBuilder, RunArtifact


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    experiment=st.text(min_size=1, max_size=5),
    seed=st.integers(min_value=0, max_value=5),
)
def test_bundle_builder_collects_records(
    tmp_path: Path, experiment: str, seed: int
) -> None:
    run_dir = tmp_path / f"run_{seed}_{len(list(tmp_path.iterdir()))}"
    run_dir.mkdir(parents=True, exist_ok=True)
    metrics = run_dir / "metrics_episode.jsonl"
    manifest = run_dir / "manifest.json"
    metrics.write_text("{}", encoding="utf-8")
    manifest.write_text("{}", encoding="utf-8")
    builder = BundleBuilder(tmp_path / "bundle")
    builder.add_run(
        RunArtifact(
            experiment=experiment,
            seed=seed,
            run_dir=run_dir,
            metrics_file=metrics,
            manifest_file=manifest,
        )
    )
    records = builder.manifest()
    assert records, "Expected records after adding a run"
    record = records[0]
    assert record["experiment"] == experiment
    assert record["seed"] == seed
