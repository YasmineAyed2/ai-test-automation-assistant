from types import SimpleNamespace

import pytest
from openai import OpenAIError

from spec_generator.config import Settings
from spec_generator.exceptions import SpecGenerationError
from spec_generator.models import WorkItem
from spec_generator.services.prompt_builder import build_messages, load_system_prompt
from spec_generator.services.spec_generator import SpecGenerator, strip_code_fences

WORK_ITEM = WorkItem(id=5, title="Checkout", steps="1. Pay")


class FakeOpenAI:
    """Minimal stand-in for AzureOpenAI exposing chat.completions.create."""

    def __init__(self, content=None, error=None):
        self._content, self._error = content, error
        self.calls = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        if self._error:
            raise self._error
        message = SimpleNamespace(content=self._content)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


@pytest.fixture
def settings(tmp_path):
    return Settings(
        ado_org="org",
        ado_project="proj",
        openai_endpoint="https://example.invalid",
        openai_api_key="secret",
        openai_deployment="gpt-test",
        output_dir=tmp_path,
    )


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("const a = 1;", "const a = 1;"),
        ("```typescript\nconst a = 1;\n```", "const a = 1;"),
        ("```ts\nconst a = 1;```", "const a = 1;"),
        ("  ```\nline1\nline2\n```  ", "line1\nline2"),
    ],
)
def test_strip_code_fences(raw, expected):
    assert strip_code_fences(raw) == expected


def test_system_prompt_is_loaded_and_clean():
    prompt = load_system_prompt()
    assert "Playwright" in prompt
    assert not prompt.endswith('"')  # regression: stray quote in the original inline prompt


def test_build_messages_contains_work_item_details():
    system, user = build_messages(WORK_ITEM)
    assert system["role"] == "system"
    assert user["role"] == "user"
    assert "Test Case ID: 5" in user["content"]
    assert "Title: Checkout" in user["content"]
    assert "Description:\n(none)" in user["content"]


def test_generate_returns_cleaned_code(settings):
    fake = FakeOpenAI(content="```typescript\n// ok\n```")
    assert SpecGenerator(settings, client=fake).generate(WORK_ITEM) == "// ok"
    assert fake.calls[0]["model"] == "gpt-test"


def test_generate_wraps_api_errors(settings):
    generator = SpecGenerator(settings, client=FakeOpenAI(error=OpenAIError("boom")))
    with pytest.raises(SpecGenerationError):
        generator.generate(WORK_ITEM)


@pytest.mark.parametrize("content", [None, "", "   \n"])
def test_generate_rejects_empty_output(settings, content):
    with pytest.raises(SpecGenerationError):
        SpecGenerator(settings, client=FakeOpenAI(content=content)).generate(WORK_ITEM)
