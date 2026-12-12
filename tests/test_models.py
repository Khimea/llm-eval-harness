import asyncio
from types import SimpleNamespace

from llm_eval.models import OpenAIModel


class FakeCompletions:
    """Stands in for client.chat.completions and records what the adapter sends."""

    def __init__(self):
        self.kwargs = None

    async def create(self, **kwargs):
        self.kwargs = kwargs
        message = SimpleNamespace(content="hola")
        usage = SimpleNamespace(prompt_tokens=3, completion_tokens=2)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)], usage=usage)


def test_openai_adapter_sends_max_completion_tokens_not_max_tokens():
    # Newer OpenAI models reject `max_tokens` with a 400 and require `max_completion_tokens`.
    completions = FakeCompletions()
    client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    model = OpenAIModel("some-model", max_tokens=50, client=client)
    response = asyncio.run(model.generate("hi"))
    assert completions.kwargs["max_completion_tokens"] == 50
    assert "max_tokens" not in completions.kwargs
    assert (response.text, response.input_tokens, response.output_tokens) == ("hola", 3, 2)
