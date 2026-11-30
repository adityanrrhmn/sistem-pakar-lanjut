"""Proksi hanya-baca GraphDB: aturan izinnya, dan penerusan nyata ke server hulu tiruan."""

import json
import threading
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from engine.proksi_graphdb import boleh, jalankan

FORM = "application/x-www-form-urlencoded"


def form(**isi):
    return urllib.parse.urlencode(isi).encode()


@pytest.mark.parametrize("metode", ["GET", "HEAD", "OPTIONS"])
def test_baca_diizinkan(metode):
    assert boleh(metode, "/rest/repositories", None, b"")[0]


@pytest.mark.parametrize("metode", ["PUT", "DELETE", "PATCH"])
def test_ubah_ditolak(metode):
    assert not boleh(metode, "/repositories/padi/statements", "text/turtle", b"x")[0]


def test_select_lewat_form_diizinkan():
    assert boleh("POST", "/repositories/padi", FORM, form(query="SELECT * WHERE { ?s ?p ?o } LIMIT 1"))[0]


def test_ask_lewat_sparql_query_diizinkan():
    assert boleh("POST", "/repositories/padi", "application/sparql-query", b"ASK { ?s ?p ?o }")[0]


def test_kata_di_dalam_teks_tidak_dianggap_update():
    kueri = 'SELECT * WHERE { ?s ?p "DELETE ini hanya teks" }  # INSERT di komentar'
    assert boleh("POST", "/repositories/padi", FORM, form(query=kueri))[0]


@pytest.mark.parametrize("isi", [
    form(update="DELETE WHERE { ?s ?p ?o }"),
    form(query="DELETE WHERE { ?s ?p ?o }"),
    form(query="SELECT * WHERE { SERVICE <http://contoh.org/sparql> { ?s ?p ?o } }"),
    form(query=""),
])
def test_update_service_dan_kosong_ditolak(isi):
    assert not boleh("POST", "/repositories/padi", FORM, isi)[0]


def test_post_ke_jalur_lain_ditolak():
    assert not boleh("POST", "/rest/repositories", "multipart/form-data", b"")[0]
    assert not boleh("POST", "/repositories/padi/statements", FORM, form(update="CLEAR ALL"))[0]


def test_update_lewat_query_string_ditolak():
    assert not boleh("POST", "/repositories/padi?update=CLEAR%20ALL", FORM, form(query="ASK {}"))[0]


@pytest.fixture()
def hulu():
    """Server tiruan GraphDB yang mencatat permintaan yang sampai kepadanya."""
    diterima = []

    class Hulu(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _jawab(self):
            panjang = int(self.headers.get("Content-Length") or 0)
            diterima.append((self.command, self.path, self.rfile.read(panjang)))
            isi = json.dumps({"ok": True, "jalur": self.path}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(isi)))
            self.end_headers()
            self.wfile.write(isi)

        do_GET = do_POST = do_PUT = do_DELETE = _jawab

    server = ThreadingHTTPServer(("127.0.0.1", 0), Hulu)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}", diterima
    server.shutdown()


@pytest.fixture()
def proksi(hulu):
    alamat, diterima = hulu
    server = jalankan(port=0, hulu=alamat, latar=True)
    yield f"http://127.0.0.1:{server.server_address[1]}", diterima
    server.shutdown()


def minta(url, metode="GET", data=None, tipe=None):
    p = urllib.request.Request(url, data=data, method=metode, headers={"Content-Type": tipe} if tipe else {})
    try:
        with urllib.request.urlopen(p, timeout=10) as j:
            return j.status, j.read().decode()
    except urllib.error.HTTPError as g:
        return g.code, g.read().decode()


def test_proksi_meneruskan_bacaan(proksi):
    url, diterima = proksi
    kode, isi = minta(url + "/rest/repositories")
    assert kode == 200 and json.loads(isi)["jalur"] == "/rest/repositories"
    kode, _ = minta(url + "/repositories/padi", "POST", form(query="ASK { ?s ?p ?o }"), FORM)
    assert kode == 200
    assert [d[0] for d in diterima] == ["GET", "POST"]


def test_proksi_tahan_banyak_koneksi_serentak(proksi):
    """Visual graph Workbench membuka puluhan koneksi sekaligus; tidak boleh ada yang ditolak."""
    from concurrent.futures import ThreadPoolExecutor

    url, _ = proksi
    with ThreadPoolExecutor(64) as ex:
        hasil = list(ex.map(lambda i: minta(f"{url}/rest/explore-graph/node?i={i}")[0], range(200)))
    assert hasil == [200] * 200


def test_proksi_menahan_perubahan_sebelum_sampai_hulu(proksi):
    url, diterima = proksi
    assert minta(url + "/repositories/padi/statements", "DELETE")[0] == 403
    assert minta(url + "/repositories/padi", "POST", form(update="CLEAR ALL"), FORM)[0] == 403
    assert minta(url + "/rest/repositories/padi", "PUT", b"x", "text/turtle")[0] == 403
    assert diterima == []
