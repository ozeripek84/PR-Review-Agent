import os

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama")
LLM_MODEL = os.getenv("LLM_MODEL", "qwen3.5:9b")
LLM_TIMEOUT = 300  # seconds

MAX_SUSPECTS = 3  # suspicions per changed function
MAX_TRIES = 3  # an experiment that does not run, or that shows nothing, gets two more tries
MAX_COMMENTS = 5  # per pull request
TEST_SECONDS = 20
