import pytest

from main import create_app
from oxii.core.config import AppEnv, get_settings
from tests.integration.workspace_case import ROUTES


@pytest.mark.parametrize("env", list(AppEnv))
def test_only_workspace_settings_stay_local(monkeypatch, env: AppEnv) -> None:
    monkeypatch.setattr(get_settings(), "app_env", env)
    paths = create_app().openapi()["paths"]
    for route in ROUTES.values():
        path = f"/api/v1/{route}"
        if route != "workspace/settings" or env in {AppEnv.DEVELOPMENT, AppEnv.TEST}:
            assert "post" in paths[path]
        else:
            assert path not in paths
