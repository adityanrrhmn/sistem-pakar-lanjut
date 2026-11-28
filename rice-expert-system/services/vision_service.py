"""Layanan Computer Vision (diagnosis citra daun padi).

Mode Simulasi: hasil deterministik berdasarkan nama berkas / isi berkas.
Mode Live: sambungkan ke Roboflow / YOLOv8 / Gemini Vision di ``_analisis_live``.
"""
import hashlib

from config import config
from data.mock_data import SCENARIOS

_URUTAN = ["tungro", "blas", "kresek"]


def _analisis_mock(data: bytes, nama_berkas: str) -> dict:
    nama = (nama_berkas or "").lower()
    kunci = next((k for k in _URUTAN if k in nama), None)
    if kunci is None:  # deterministik berdasarkan isi gambar
        kunci = _URUTAN[int(hashlib.md5(data).hexdigest(), 16) % len(_URUTAN)]
    label, conf = SCENARIOS[kunci]["deteksi_visual"]
    return {"kunci": kunci, "label": label, "confidence": conf, "provider": "mock_vision"}


def _analisis_live(data: bytes, nama_berkas: str) -> dict:
    """PLACEHOLDER integrasi nyata.

    Contoh (Roboflow): POST ``config.PLANT_VISION_ENDPOINT`` dengan
    ``api_key=config.PLANT_VISION_API_KEY``; petakan kelas hasil ke kunci skenario,
    dan tolak bila confidence < ``config.IMAGE_CONFIDENCE_THRESHOLD``.
    """
    raise NotImplementedError(f"Provider '{config.VISION_MODEL_PROVIDER}' belum disambungkan.")


def analisis_gambar(data: bytes, nama_berkas: str = "") -> dict:
    """Mengembalikan {kunci, label, confidence, provider}."""
    if config.USE_MOCK_DATA or config.VISION_MODEL_PROVIDER == "mock_vision":
        return _analisis_mock(data, nama_berkas)
    return _analisis_live(data, nama_berkas)


def teks_deteksi(hasil: dict) -> str:
    return f"Deteksi Visual: {int(hasil['confidence'] * 100)}% {hasil['label']}"
