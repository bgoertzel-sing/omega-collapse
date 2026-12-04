import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "vendor", "semantic-collapse-replication"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("OPENAI_API_KEY", "sk-offline-test-not-a-key")
# The vendored llm_clients builds DeepSeek and Azure clients at import time. Current openai
# releases refuse an empty api_key, so unused providers get inert placeholders (never called
# for gpt-* models). omega_harness.run does the same for real runs.
os.environ.setdefault("DEEPSEEK_API_KEY", "unused-placeholder")
os.environ.setdefault("AZURE_ENDPOINT", "https://unused.invalid")
os.environ.setdefault("AZURE_KEY", "unused-placeholder")

import pytest


@pytest.fixture(autouse=True)
def _fresh_chroma_systems():
    """chromadb caches one System per path string. The vendored RAG_DIR is the relative
    'rag_database', so a second in-process run in another cwd would reuse the first run's
    (deleted tmp) store -> 'disk I/O error' / 'Failed to pull logs'. Clear around each test."""
    from chromadb.api.shared_system_client import SharedSystemClient
    SharedSystemClient.clear_system_cache()
    yield
    SharedSystemClient.clear_system_cache()
