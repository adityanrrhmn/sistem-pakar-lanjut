"""Satu perintah untuk menyalakan semuanya dan membukanya lewat HTTPS.

    python jalankan.py                  # GraphDB + UI + tunnel HTTPS untuk keduanya
    python jalankan.py --tanpa-tunnel   # hanya lokal
    python jalankan.py --tanpa-graphdb  # UI saja (engine tidak butuh GraphDB)

Urutannya:
1. GraphDB: `python engine/graphdb.py siapkan` (kontainer Docker, repositori, data). Dilewati
   dengan peringatan bila Docker tidak ada atau belum berjalan.
2. UI: `python app/server.py` di http://127.0.0.1:8000, ditunggu sampai menjawab.
3. Proksi hanya-baca GraphDB di 127.0.0.1:7201 (engine/proksi_graphdb.py), supaya GraphDB yang
   dibuka ke internet tidak bisa diubah atau dihapus orang lain.
4. Tunnel trycloudflare (tanpa akun) untuk UI dan untuk proksi GraphDB. Tautan HTTPS-nya dicetak
   di layar dan disimpan ke TAUTAN.txt.

Tekan Ctrl+C untuk mematikan UI, proksi, dan tunnel. Kontainer GraphDB dibiarkan hidup;
matikan dengan `python engine/graphdb.py matikan`.

cloudflared dicari di PATH, di folder tools/, dan di lokasi pemasangan winget. Pasang dengan:
    winget install --id Cloudflare.cloudflared
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

AKAR = Path(__file__).resolve().parent
FOLDER_LOG = AKAR / "log"
POLA_TAUTAN = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")


def _python_venv():
    """Jalankan ulang skrip ini dengan Python di .venv bila ada dan belum dipakai."""
    calon = AKAR / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if calon.exists() and Path(sys.executable).resolve() != calon.resolve() and not os.environ.get("PADI_SUDAH_VENV"):
        os.environ["PADI_SUDAH_VENV"] = "1"
        anak = subprocess.Popen([str(calon), str(Path(__file__).resolve()), *sys.argv[1:]])
        while True:
            try:
                sys.exit(anak.wait())
            except KeyboardInterrupt:
                # Ctrl+C juga sampai ke proses anak; tunggu ia mematikan semuanya dengan rapi.
                continue


def cetak(tanda, teks):
    print(f"[{tanda}] {teks}", flush=True)


def cari_cloudflared():
    lokasi = [shutil.which("cloudflared"), AKAR / "tools" / "cloudflared.exe", AKAR / "tools" / "cloudflared"]
    if os.name == "nt":
        lokal = Path(os.environ.get("LOCALAPPDATA", ""))
        lokasi += [
            lokal / "Microsoft" / "WinGet" / "Links" / "cloudflared.exe",
            Path(os.environ.get("ProgramFiles(x86)", "")) / "cloudflared" / "cloudflared.exe",
            Path(os.environ.get("ProgramFiles", "")) / "cloudflared" / "cloudflared.exe",
        ]
        lokasi += sorted((lokal / "Microsoft" / "WinGet" / "Packages").glob("Cloudflare.cloudflared*/cloudflared.exe"))
    for l in lokasi:
        if l and Path(l).is_file():
            return str(l)
    return None


def tunggu_http(url, detik):
    batas = time.time() + detik
    while time.time() < batas:
        try:
            with urllib.request.urlopen(url, timeout=3) as j:
                if j.status < 500:
                    return True
        except Exception:
            pass
        time.sleep(1)
    return False


def siapkan_graphdb():
    if not shutil.which("docker"):
        cetak("lewati", "Docker tidak ditemukan; GraphDB tidak dinyalakan. Pasang Docker Desktop untuk memakainya.")
        return False
    cetak("1/4", "Menyalakan GraphDB dan memuat data (pertama kali bisa beberapa menit)…")
    hasil = subprocess.run([sys.executable, str(AKAR / "engine" / "graphdb.py"), "siapkan"], cwd=AKAR)
    if hasil.returncode != 0:
        cetak("lewati", "GraphDB gagal disiapkan (lihat pesan di atas). UI tetap dijalankan dengan berkas TTL.")
        return False
    return True


def nyalakan_ui(port):
    FOLDER_LOG.mkdir(exist_ok=True)
    log = open(FOLDER_LOG / "server.log", "a", encoding="utf-8")
    env = dict(os.environ, PORT=str(port), PYTHONIOENCODING="utf-8")
    proses = subprocess.Popen([sys.executable, str(AKAR / "app" / "server.py")], cwd=AKAR, env=env,
                              stdout=log, stderr=subprocess.STDOUT)
    if not tunggu_http(f"http://127.0.0.1:{port}/api/status", 90):
        proses.terminate()
        raise SystemExit(f"UI tidak menjawab dalam 90 detik. Lihat {FOLDER_LOG / 'server.log'}.")
    return proses


def buka_tunnel(cloudflared, port, nama, konfig):
    """Jalankan satu quick tunnel dan kembalikan (proses, tautan)."""
    log = open(FOLDER_LOG / f"tunnel-{nama}.log", "a", encoding="utf-8")
    proses = subprocess.Popen(
        [cloudflared, "tunnel", "--no-autoupdate", "--config", konfig, "--protocol", "http2",
         "--url", f"http://127.0.0.1:{port}"],
        cwd=AKAR, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
    )
    tautan = {}
    siap = threading.Event()

    def baca():
        for baris in proses.stdout:
            log.write(baris)
            log.flush()
            cocok = POLA_TAUTAN.search(baris)
            if cocok and "url" not in tautan:
                tautan["url"] = cocok.group(0)
                siap.set()

    threading.Thread(target=baca, daemon=True).start()
    siap.wait(60)
    return proses, tautan.get("url")


def main():
    _python_venv()
    p = argparse.ArgumentParser(description="Nyalakan GraphDB, UI, dan tunnel HTTPS dengan satu perintah.")
    p.add_argument("--tanpa-graphdb", action="store_true", help="jangan nyalakan GraphDB")
    p.add_argument("--tanpa-tunnel", action="store_true", help="jangan buka tunnel HTTPS")
    p.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")), help="port UI (bawaan 8000)")
    a = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    anak = []
    try:
        graphdb = False if a.tanpa_graphdb else siapkan_graphdb()

        cetak("2/4", f"Menyalakan UI di http://127.0.0.1:{a.port} …")
        anak.append(nyalakan_ui(a.port))

        proksi = None
        if graphdb:
            sys.path.insert(0, str(AKAR))
            from engine.proksi_graphdb import jalankan as jalankan_proksi

            cetak("3/4", "Menyalakan proksi hanya-baca GraphDB di http://127.0.0.1:7201 …")
            proksi = jalankan_proksi(7201, os.environ.get("PADI_GRAPHDB_URL", "http://127.0.0.1:7200"), latar=True)

        tautan_ui = tautan_gdb = None
        if not a.tanpa_tunnel:
            cloudflared = cari_cloudflared()
            if not cloudflared:
                cetak("lewati", "cloudflared tidak ditemukan; tunnel HTTPS tidak dibuka. "
                                "Pasang dengan: winget install --id Cloudflare.cloudflared")
            else:
                cetak("4/4", "Membuka tunnel HTTPS trycloudflare …")
                konfig = Path(tempfile.gettempdir()) / "padi-cloudflared-kosong.yml"
                konfig.write_text("", encoding="utf-8")
                proses, tautan_ui = buka_tunnel(cloudflared, a.port, "ui", str(konfig))
                anak.append(proses)
                if proksi:
                    proses, tautan_gdb = buka_tunnel(cloudflared, 7201, "graphdb", str(konfig))
                    anak.append(proses)

        baris = [
            "",
            "=" * 66,
            "  Sistem pakar penyakit daun padi sudah berjalan",
            "=" * 66,
            f"  UI lokal        : http://127.0.0.1:{a.port}",
            f"  UI HTTPS        : {tautan_ui or '(tidak ada tunnel)'}",
        ]
        if graphdb:
            baris += [
                "  GraphDB lokal   : http://127.0.0.1:7200  (bisa menulis)",
                f"  GraphDB HTTPS   : {tautan_gdb or '(tidak ada tunnel)'}  (hanya-baca)",
            ]
            if tautan_gdb:
                baris.append(f"  Endpoint SPARQL : {tautan_gdb}/repositories/padi")
        baris += [
            "  Halaman UI      : /  /kasus  /kb  /sparql  /evaluasi",
            "  Log             : log/",
            "=" * 66,
            "  Ctrl+C untuk mematikan UI, proksi, dan tunnel.",
            "  Tautan trycloudflare berganti setiap kali perintah ini dijalankan ulang.",
            "",
        ]
        print("\n".join(baris), flush=True)
        (AKAR / "TAUTAN.txt").write_text("\n".join(b for b in baris if b.strip() and not b.startswith("=")) + "\n",
                                         encoding="utf-8")

        while True:
            for proses in anak:
                if proses.poll() is not None:
                    cetak("galat", f"Sebuah proses berhenti (kode {proses.returncode}). Lihat folder log/.")
                    return 1
            time.sleep(2)
    except KeyboardInterrupt:
        print("\nMematikan…", flush=True)
        return 0
    finally:
        for proses in anak:
            if proses.poll() is None:
                proses.terminate()
        for proses in anak:
            try:
                proses.wait(10)
            except subprocess.TimeoutExpired:
                proses.kill()


if __name__ == "__main__":
    sys.exit(main())
