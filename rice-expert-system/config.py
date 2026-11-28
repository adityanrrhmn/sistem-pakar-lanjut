"""Konfigurasi aplikasi Rice Expert System.

Modul ini menjadi satu-satunya tempat pengaturan mode Simulasi (Mock) dan
mode Live (Produksi), serta placeholder kredensial API. Nilai dibaca dari
environment variable atau berkas ``.env`` (opsional, tanpa dependensi tambahan).
"""
import os
from dataclasses import dataclass
from pathlib import Path


def _muat_dotenv(path: Path) -> None:
    """Membaca berkas .env sederhana (KEY=VALUE) ke os.environ bila ada."""
    if not path.exists():
        return
    for baris in path.read_text(encoding="utf-8").splitlines():
        baris = baris.strip()
        if not baris or baris.startswith("#") or "=" not in baris:
            continue
        kunci, nilai = baris.split("=", 1)
        os.environ.setdefault(kunci.strip(), nilai.strip().strip('"').strip("'"))


_muat_dotenv(Path(__file__).parent / ".env")


def _bool_env(nama: str, default: bool) -> bool:
    nilai = os.getenv(nama)
    if nilai is None:
        return default
    return nilai.strip().lower() in {"1", "true", "yes", "ya", "on"}


@dataclass
class AppConfig:
    # Saklar mode
    USE_MOCK_DATA: bool = _bool_env("USE_MOCK_DATA", True)  # Ubah ke False saat API live tersambung
    APP_ENV: str = os.getenv("APP_ENV", "development")

    # 1. Placeholder LLM (Natural Language Understanding & Dialog)
    OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "sk-or-v1-PLACEHOLDER_KEY")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "sk-PLACEHOLDER_KEY")
    LLM_MODEL_NAME: str = os.getenv("LLM_MODEL_NAME", "deepseek/deepseek-chat")
    LLM_TEMPERATURE: float = 0.2

    # 2. Placeholder Computer Vision / Diagnosis citra penyakit tanaman
    VISION_MODEL_PROVIDER: str = os.getenv("VISION_MODEL_PROVIDER", "mock_vision")  # 'roboflow', 'yolo_v8', 'gemini_vision'
    PLANT_VISION_API_KEY: str = os.getenv("PLANT_VISION_API_KEY", "vision_api_placeholder_key")
    PLANT_VISION_ENDPOINT: str = os.getenv("PLANT_VISION_ENDPOINT", "https://detect.roboflow.com/rice-leaf-diseases/1")
    IMAGE_CONFIDENCE_THRESHOLD: float = 0.75

    # 3. Placeholder Semantic Web / GraphDB & Ontologi
    GRAPHDB_ENDPOINT: str = os.getenv("GRAPHDB_ENDPOINT", "http://localhost:7200/repositories/rice-expert")
    GRAPHDB_USERNAME: str = os.getenv("GRAPHDB_USERNAME", "admin")
    GRAPHDB_PASSWORD: str = os.getenv("GRAPHDB_PASSWORD", "password_placeholder")
    SPARQL_QUERY_TIMEOUT_MS: int = 5000

    # 4. Placeholder API pertanian & cuaca eksternal (opsional / masa depan)
    BMKG_WEATHER_API_URL: str = os.getenv("BMKG_WEATHER_API_URL", "https://api.bmkg.go.id/v1/forecast/placeholder")


config = AppConfig()
