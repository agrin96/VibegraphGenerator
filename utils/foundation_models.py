from re import A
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

KIMI_K2_5 = FoundationModel(
    name='moonshotai/kimi-k2.5',
    input_tokens = 0.45,
    output_tokens = 2.25,
)

DEEPSEEK_V3_2 = FoundationModel(
    name='deepseek/deepseek-v3.2',
    input_tokens = 0.25,
    output_tokens = 0.40,
)

DEEPSEEK_R1 = FoundationModel(
    name = 'deepseek/deepseek-r1-0528',
    input_tokens = 0.50,
    output_tokens = 2.15,
)

QWEN_3_5_397B = FoundationModel(
    name='qwen/qwen3.5-397b-a17b',
    input_tokens = 0.39,
    output_tokens = 2.34,
)


def opus_orchestration_model(temperature: float = 0.4, max_tokens: int = 2048):
    return dspy.LM(
        model = CLAUDE_OPUS_4_6.openrouter_identifier,
        temperature = temperature,
        max_tokens = max_tokens,
        api_key = AppSettings.openrouter_api_key,
        api_base = AppSettings.openrouter_base_url,
    )


def sonnet_orchestration_model(temperature: float = 0.4, max_tokens: int = 2048):
    return dspy.LM(
        model = CLAUDE_SONNET_4_6.openrouter_identifier,
        temperature = temperature,
        max_tokens = max_tokens,
        api_key = AppSettings.openrouter_api_key,
        api_base = AppSettings.openrouter_base_url,
    )


def haiku_orchestration_model(temperature: float = 0.4, max_tokens: int = 2048):
    return dspy.LM(
        model = CLAUDE_HAIKU_4_5.openrouter_identifier,
        temperature = temperature,
        max_tokens = max_tokens,
        api_key = AppSettings.openrouter_api_key,
        api_base = AppSettings.openrouter_base_url,
    )


def kimi_worker_model(temperature: float = 0.4, max_tokens: int = 10_000):
    return dspy.LM(
        model = KIMI_K2_5.openrouter_identifier,
        temperature = temperature,
        max_tokens = max_tokens,
        api_key = AppSettings.openrouter_api_key,
        api_base = AppSettings.openrouter_base_url,
    )


def qwen_worker_model(temperature: float = 0.4, max_tokens: int = 10_000):
    return dspy.LM(
        model = QWEN_3_5_397B.openrouter_identifier,
        temperature = temperature,
        max_tokens = max_tokens,
        api_key = AppSettings.openrouter_api_key,
        api_base = AppSettings.openrouter_base_url,
        cache = False,
    )


def deepseek_worker_model(temperature: float = 0.4, max_tokens: int = 10_000):
    return dspy.LM(
        model = DEEPSEEK_V3_2.openrouter_identifier,
        temperature = temperature,
        max_tokens = max_tokens,
        api_key = AppSettings.openrouter_api_key,
        api_base = AppSettings.openrouter_base_url,
    )


def deepseek_r1_worker_model(temperature: float = 0.4, max_tokens: int = 10_000):
    return dspy.LM(
        model = DEEPSEEK_R1.openrouter_identifier,
        temperature = temperature,
        max_tokens = max_tokens,
        api_key = AppSettings.openrouter_api_key,
        api_base = AppSettings.openrouter_base_url,
    )
