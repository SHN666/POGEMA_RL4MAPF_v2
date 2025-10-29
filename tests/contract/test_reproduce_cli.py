from __future__ import annotations

import importlib
import inspect

import pytest
import typer


@pytest.fixture
def cli_app() -> typer.Typer:
    module = importlib.import_module("scripts.reproduce")
    app = getattr(module, "app", None)
    if not isinstance(app, typer.Typer):
        pytest.fail("scripts.reproduce.app must be a Typer application")
    return app


def test_reproduce_cli_exposes_expected_options(cli_app: typer.Typer) -> None:
    command = cli_app.registered_commands[0]
    signature = inspect.signature(command.callback)
    expected = {"config", "base_config", "results_dir", "out", "dry_run"}
    assert expected.issubset(set(signature.parameters)), "Missing reproduce CLI options"
