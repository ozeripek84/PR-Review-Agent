import os

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama")
LLM_MODEL = os.getenv("LLM_MODEL", "qwen3.5:4b")
LLM_TIMEOUT = 300  # seconds

MAX_SUSPECTS = 3  # suspicions per changed function
MAX_TRIES = 2  # a test that does not run, or that shows nothing, gets one more try
MAX_COMMENTS = 5  # per pull request
TEST_SECONDS = 20
