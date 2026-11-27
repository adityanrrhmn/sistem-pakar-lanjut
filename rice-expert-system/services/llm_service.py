"""Layanan LLM sebagai Natural Language Interface.

Mode Simulasi: pemetaan kata kunci sederhana ke skenario.
Mode Live: panggil OpenRouter/OpenAI di ``_pahami_live``.
"""
from config import config
from data.mock_data import KEYWORD_MAP

PESAN_TIDAK_PAHAM = (
    "Maaf, saya belum menangkap gejalanya dengan jelas. Boleh diceritakan lebih rinci? "
    "Misalnya warna daun, bentuk bercak, atau apakah ada serangga di rumpun. "
    "Anda juga bisa mengirim foto daun."
)


def _pahami_mock(teks: str):
    t = (teks or "").lower()
    for kunci, kata_kunci in KEYWORD_MAP:
        if any(k in t for k in kata_kunci):
            return kunci
    return None


def _pahami_live(teks: str):
    """PLACEHOLDER: kirim ``teks`` ke ``config.LLM_MODEL_NAME`` (suhu ``config.LLM_TEMPERATURE``)
    dan minta keluaran JSON berisi entitas gejala; petakan ke kunci skenario."""
    raise NotImplementedError("LLM live belum disambungkan.")


def deteksi_skenario(teks: str):
    """Mengembalikan kunci skenario atau None bila tidak dikenali."""
    if config.USE_MOCK_DATA:
        return _pahami_mock(teks)
    return _pahami_live(teks)
