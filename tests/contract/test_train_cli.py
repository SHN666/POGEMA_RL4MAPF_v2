from __future__ import annotations

import importlib
import inspect

import pytest
import typer
from typing import get_origin, get_args


@pytest.fixture
def cli_app() -> typer.Typer:
    module = importlib.import_module("scripts.train")
    app = getattr(module, "app", None)
    if app is None:
        pytest.fail("scripts.train must expose a Typer app named 'app'")
    if not isinstance(app, typer.Typer):
        pytest.fail("scripts.train.app must be a Typer application instance")
    return app


def test_train_cli_exposes_expected_options(cli_app: typer.Typer) -> None:
    command_info = cli_app.registered_commands[0]
    callback = command_info.callback
    sig = inspect.signature(callback)
    params = set(sig.parameters.keys())
    expected = {"config", "seed", "enable", "disable", "exp_name", "dry_run"}
    missing = expected - params
    assert not missing, f"train CLI missing required options: {missing}"


def test_train_cli_supports_multiple_enable_disable_flags(cli_app: typer.Typer) -> None:
    command_info = cli_app.registered_commands[0]
    callback = command_info.callback
    sig = inspect.signature(callback)
    enable_default = sig.parameters["enable"].default
    disable_default = sig.parameters["disable"].default
    assert isinstance(enable_default, typer.models.OptionInfo)
    assert isinstance(disable_default, typer.models.OptionInfo)
    enable_annotation = sig.parameters["enable"].annotation
    disable_annotation = sig.parameters["disable"].annotation
    assert "List" in str(enable_annotation) or "list" in str(enable_annotation), "enable option expects list input"
    assert "List" in str(disable_annotation) or "list" in str(disable_annotation), "disable option expects list input"
