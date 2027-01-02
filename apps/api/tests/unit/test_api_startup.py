import multiprocessing
import sys


def check_startup() -> None:
    from main import app
    from oxii.core.config import Settings
    from oxii.infrastructure.llm.factory import create_embedding_provider, create_reasoning_provider

    assert app.routes
    settings = Settings.model_validate({"llm_provider": "openai", "openai_api_key": "test-only"})
    assert create_embedding_provider(settings) is not None
    assert not create_reasoning_provider(settings).is_mock
    assert "langchain_openai" not in sys.modules
    assert "openai" not in sys.modules


def test_api_and_provider_setup_leave_ai_clients_unloaded() -> None:
    process = multiprocessing.get_context("spawn").Process(target=check_startup)
    process.start()
    process.join(60)
    if process.is_alive():
        process.kill()
        process.join()
    assert process.exitcode == 0
