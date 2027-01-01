"""The only file that knows which model answers. Switching it is one setting: LLM_PROVIDER."""

from functools import lru_cache

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel

from pr_review import config


@lru_cache(maxsize=8)
def model(seed: int = 0, temperature: float = 0) -> BaseChatModel:
    if config.LLM_PROVIDER == "ollama":
        options = {
            "temperature": temperature,
            "seed": seed,
            "num_ctx": 8192,
            "num_predict": 900,
            "reasoning": False,
            "client_kwargs": {"timeout": config.LLM_TIMEOUT},
        }
    else:  # hosted models do not all accept temperature and seed, so they get neither
        options = {"max_tokens": 1000, "timeout": config.LLM_TIMEOUT, "max_retries": 2}
    return init_chat_model(config.LLM_MODEL, model_provider=config.LLM_PROVIDER, **options)
