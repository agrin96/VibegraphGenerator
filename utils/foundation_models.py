import dspy
from dataclasses import dataclass
from settings import AppSettings


type Cost = float


@dataclass(slots = True)
class FoundationModel:
    name: str
    input_tokens: Cost
    output_tokens: Cost
    long_context_input_tokens: Cost | None = None
    long_context_output_tokens: Cost | None = None

    @property
    def openrouter_identifier(self) -> str:
        return f'openrouter/{self.name}'

    def __str__(self):
        return self.name


CLAUDE_OPUS_4_6 = FoundationModel(
    name='anthropic/claude-opus-4.6',
    input_tokens = 5.0,
    output_tokens = 25.0,
    long_context_input_tokens = 10.0,
    long_context_output_tokens = 37.50,
)

CLAUDE_SONNET_4_6 = FoundationModel(
    name='anthropic/claude-sonnet-4.6',
    input_tokens = 3.0,
    output_tokens = 15.0,
    long_context_input_tokens = 6.9,
    long_context_output_tokens = 22.50,
)

CLAUDE_HAIKU_4_5 = FoundationModel(
    name='anthropic/claude-haiku-4.5',
    input_tokens = 1.0,
    output_tokens = 5.0,
)

KIMI_K2_6 = FoundationModel(
    name='moonshotai/kimi-k2.6',
    input_tokens = 0.74,
    output_tokens = 3.49,
)

DEEPSEEK_V4_PRO = FoundationModel(
    name='deepseek/deepseek-v4-pro',
    input_tokens = 0.435,
    output_tokens = 0.87,
)

QWEN_3_6_PLUS = FoundationModel(
    name='qwen/qwen3.6-plus',
    input_tokens = 0.325,
    output_tokens = 1.95,
)


def opus_orchestration_model(temperature: float = 0.4, max_tokens: int = 2048):
    return dspy.LM(
        model = CLAUDE_OPUS_4_6.openrouter_identifier,
        temperature = temperature,
        max_tokens = max_tokens,
        api_key = AppSettings.openrouter_api_key,
        api_base = AppSettings.openrouter_base_url,
        timeout = 600,
    )


def sonnet_orchestration_model(temperature: float = 0.4, max_tokens: int = 2048):
    return dspy.LM(
        model = CLAUDE_SONNET_4_6.openrouter_identifier,
        temperature = temperature,
        max_tokens = max_tokens,
        api_key = AppSettings.openrouter_api_key,
        api_base = AppSettings.openrouter_base_url,
        timeout = 600,
    )


def haiku_orchestration_model(temperature: float = 0.4, max_tokens: int = 2048):
    return dspy.LM(
        model = CLAUDE_HAIKU_4_5.openrouter_identifier,
        temperature = temperature,
        max_tokens = max_tokens,
        api_key = AppSettings.openrouter_api_key,
        api_base = AppSettings.openrouter_base_url,
        timeout = 600,
    )


def kimi_worker_model(temperature: float = 0.4, max_tokens: int = 10_000):
    return dspy.LM(
        model = KIMI_K2_6.openrouter_identifier,
        temperature = temperature,
        max_tokens = max_tokens,
        api_key = AppSettings.openrouter_api_key,
        api_base = AppSettings.openrouter_base_url,
        cache = False,
        timeout = 600,
    )


def qwen_worker_model(temperature: float = 0.4, max_tokens: int = 10_000):
    return dspy.LM(
        model = QWEN_3_6_PLUS.openrouter_identifier,
        temperature = temperature,
        max_tokens = max_tokens,
        api_key = AppSettings.openrouter_api_key,
        api_base = AppSettings.openrouter_base_url,
        cache = True,
        timeout = 600,
    )


def deepseek_worker_model(temperature: float = 0.4, max_tokens: int = 10_000):
    return dspy.LM(
        model = DEEPSEEK_V4_PRO.openrouter_identifier,
        temperature = temperature,
        max_tokens = max_tokens,
        api_key = AppSettings.openrouter_api_key,
        api_base = AppSettings.openrouter_base_url,
        timeout = 600,
        cache = False,
    )
