"""Proksi hanya-baca di depan GraphDB, supaya GraphDB aman dibuka lewat tunnel publik.

    python engine/proksi_graphdb.py                 # 127.0.0.1:7201 -> 127.0.0.1:7200
    python engine/proksi_graphdb.py --port 7201 --hulu http://127.0.0.1:7200

GraphDB Free berjalan tanpa kata sandi. Bila port 7200 dibuka langsung ke internet, siapa pun
yang memegang tautannya bisa menghapus repositori atau mengganti isinya. Proksi ini meneruskan
semua yang hanya membaca dan menolak sisanya:

- GET, HEAD, dan OPTIONS diteruskan (Workbench, daftar repositori, ekspor statement).
- POST diteruskan hanya ke /repositories/<id> bila isinya kueri SPARQL (parameter query),
  bukan update, dan tidak memakai SERVICE (kueri federasi ke server lain).
- PUT, DELETE, PATCH, dan POST lain ditolak dengan 403.

Tunnel diarahkan ke proksi ini, bukan ke GraphDB. GraphDB sendiri tetap hanya mendengarkan
di 127.0.0.1 (lihat docker-compose.yml).
"""

import argparse
import re
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BATAS_BADAN = 2 * 1024 * 1024
POLA_REPO = re.compile(r"^/repositories/[A-Za-z0-9_-]+/?$")
KATA_UBAH = re.compile(r"\b(INSERT|DELETE|LOAD|CLEAR|DROP|CREATE|COPY|MOVE|ADD|SERVICE)\b", re.IGNORECASE)
# Header hop-by-hop tidak boleh diteruskan proksi (RFC 9110 bagian 7.6.1).
HOP = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailer",
       "transfer-encoding", "upgrade", "host", "content-length", "accept-encoding"}


def _buang_teks_dan_komentar(sparql):
    inti = re.sub(r"<[^>\s]*>", " ", sparql)
    inti = re.sub(r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'', " ", inti)
    return re.sub(r"#[^\n]*", " ", inti)


def boleh(metode, jalur, tipe, badan):
    """(boleh?, alasan). Keputusan murni, supaya mudah diuji tanpa server."""
    metode = metode.upper()
    if metode in ("GET", "HEAD", "OPTIONS"):
        return True, ""
    if metode != "POST":
        return False, f"Metode {metode} ditolak: GraphDB publik ini hanya-baca."
    alamat = urllib.parse.urlsplit(jalur)
    if not POLA_REPO.match(alamat.path):
        return False, "POST hanya diizinkan untuk kueri SPARQL ke /repositories/<id>."
    tipe = (tipe or "").split(";")[0].strip().lower()
    parameter = urllib.parse.parse_qs(alamat.query)
    if tipe == "application/x-www-form-urlencoded":
        parameter.update(urllib.parse.parse_qs(badan.decode("utf-8", errors="replace")))
        kueri = " ".join(parameter.get("query", []))
    elif tipe == "application/sparql-query":
        kueri = badan.decode("utf-8", errors="replace")
    else:
        return False, f"Tipe isi {tipe or '(kosong)'} ditolak; kirim kueri sebagai form atau application/sparql-query."
    if "update" in parameter:
        return False, "SPARQL update ditolak: GraphDB publik ini hanya-baca."
    if not kueri.strip():
        return False, "Tidak ada kueri."
    if KATA_UBAH.search(_buang_teks_dan_komentar(kueri)):
        return False, "Kueri berisi kata kunci pengubah data atau SERVICE; ditolak."
    return True, ""


def buat_penangan(hulu):
    hulu = hulu.rstrip("/")

    class Penangan(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        server_version = "ProksiGraphDB/1.0"

        def log_message(self, format, *args):  # noqa: A002 - nama dari kelas induk
            pass

        def _tolak(self, kode, pesan):
            isi = pesan.encode("utf-8")
            self.send_response(kode)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(isi)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(isi)

        def _teruskan(self):
            panjang = int(self.headers.get("Content-Length") or 0)
            if panjang > BATAS_BADAN:
                self._tolak(413, "Permintaan terlalu besar.")
                return
            badan = self.rfile.read(panjang) if panjang else b""
            ok, alasan = boleh(self.command, self.path, self.headers.get("Content-Type"), badan)
            if not ok:
                self._tolak(403, alasan)
                return
            kepala = {k: v for k, v in self.headers.items() if k.lower() not in HOP}
            permintaan = urllib.request.Request(hulu + self.path, data=badan or None, method=self.command, headers=kepala)
            try:
                jawab = urllib.request.urlopen(permintaan, timeout=120)
            except urllib.error.HTTPError as galat:
                jawab = galat
            except (urllib.error.URLError, OSError) as galat:
                self._tolak(502, f"GraphDB tidak bisa dihubungi di {hulu}: {galat}")
                return
            with jawab:
                isi = jawab.read()
                self.send_response(jawab.status if hasattr(jawab, "status") else jawab.code)
                for k, v in jawab.headers.items():
                    if k.lower() not in HOP:
                        self.send_header(k, v)
                self.send_header("Content-Length", str(len(isi)))
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(isi)

        do_GET = do_HEAD = do_OPTIONS = do_POST = do_PUT = do_DELETE = do_PATCH = _teruskan

    return Penangan


class _Server(ThreadingHTTPServer):
    # Antrean bawaan hanya 5 koneksi. Visual graph Workbench mengirim puluhan permintaan sekaligus,
    # dan di Windows koneksi di luar antrean langsung ditolak (cloudflared lalu menjawab 502).
    request_queue_size = 256


def jalankan(port=7201, hulu="http://127.0.0.1:7200", latar=False):
    """Nyalakan proksi. latar=True: jalan di thread daemon dan kembalikan servernya."""
    server = _Server(("127.0.0.1", port), buat_penangan(hulu))
    server.daemon_threads = True
    if latar:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        return server
    print(f"Proksi hanya-baca: http://127.0.0.1:{port} -> {hulu}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return server


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--port", type=int, default=7201)
    p.add_argument("--hulu", default="http://127.0.0.1:7200")
    a = p.parse_args()
    jalankan(a.port, a.hulu)
    sys.exit(0)
