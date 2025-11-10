"""Central configuration for the hybrid retrieval-augmented chatbot."""

from pathlib import Path


class HybridConfig:
    """Project wide configuration constants.

    Update these values to match your local environment before running the
    application.
    """

    # MySQL connection details -------------------------------------------------
    MYSQL_HOST = "localhost"
    MYSQL_PORT = 3306
    MYSQL_USER = "root"
    MYSQL_PASSWORD = "root"  # Replace with the real password
    MYSQL_DATABASE = "gyro_chatbot"

    # Qdrant local file-store ---------------------------------------------------
    QDRANT_PATH = Path(__file__).parent / "qdrant_storage"
    COLLECTION_NAME = "gyro_vectors"
    VECTOR_SCORE_THRESHOLD = 0.45

    # Embeddings ---------------------------------------------------------------
    EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

    # GPT4All configuration ----------------------------------------------------
    LLM_MODEL = "orca-mini-3b-gguf2-q4_0.gguf"
    LLM_CACHE = Path(__file__).parent / "llm_cache"
    LLM_DEVICE = "cpu"


def ensure_directories() -> None:
    """Create required local directories if they are missing."""

    HybridConfig.QDRANT_PATH.mkdir(parents=True, exist_ok=True)
    HybridConfig.LLM_CACHE.mkdir(parents=True, exist_ok=True)

