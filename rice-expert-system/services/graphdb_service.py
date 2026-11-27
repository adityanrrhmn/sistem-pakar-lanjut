"""Layanan Knowledge Graph (GraphDB / SPARQL).

Mode Simulasi: data dari ``data/ontology.py``.
Mode Live: jalankan query SPARQL ke ``config.GRAPHDB_ENDPOINT`` di ``_query_live``.
"""
from config import config
from data.mock_data import ENTITAS, TRIPLETS


def _query_live(sparql: str):
    """PLACEHOLDER: POST query ke GraphDB (auth: GRAPHDB_USERNAME/PASSWORD,
    timeout: SPARQL_QUERY_TIMEOUT_MS)."""
    raise NotImplementedError("GraphDB live belum disambungkan.")


def daftar_entitas(kategori: str = "Semua"):
    if not config.USE_MOCK_DATA:
        return _query_live("SELECT ?s WHERE { ?s a :Entitas }")
    return [e for e in ENTITAS if kategori == "Semua" or e["kategori"] == kategori]


def daftar_triplet(kategori: str = "Semua"):
    if not config.USE_MOCK_DATA:
        return _query_live("SELECT ?s ?p ?o WHERE { ?s ?p ?o }")
    return [t for t in TRIPLETS if kategori == "Semua" or t[3] == kategori]
