"""SIPANTAU - demo pelayanan sosial dengan hash chain.

Satu file, stdlib saja (flask + hashlib + sqlite3).
Jalankan: python app.py  ->  http://127.0.0.1:5000
"""
import hashlib
import os
import sqlite3
from datetime import datetime

from flask import Flask, jsonify, redirect, render_template, request, url_for

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "bantuan.db")
GENESIS = "0" * 64
KOLOM = ("id", "ts", "nik", "nama", "jenis", "nominal", "petugas")
JENIS = {"PKH": 750000, "BPNT": 200000, "BLT": 300000, "PIP": 450000}
PETUGAS = ("Rina Kartika", "Agus Priyanto", "Sri Wahyuni", "Joko Prasetyo")

SCHEMA = """
CREATE TABLE IF NOT EXISTS blok (
    id        INTEGER PRIMARY KEY,
    ts        TEXT    NOT NULL,
    nik       TEXT    NOT NULL,
    nama      TEXT    NOT NULL,
    jenis     TEXT    NOT NULL,
    nominal   INTEGER NOT NULL,
    petugas   TEXT    NOT NULL,
    prev_hash TEXT    NOT NULL,
    hash      TEXT    NOT NULL UNIQUE
);
"""

SEED = [
    ("2026-11-02 08:15:00", "3204012507810003", "Siti Aminah", "PKH", 750000, "Rina Kartika"),
    ("2026-11-02 08:22:00", "3204011203650002", "Budi Santoso", "BPNT", 200000, "Rina Kartika"),
    ("2026-11-03 09:05:00", "3204024408900001", "Nurhayati", "BLT", 300000, "Agus Priyanto"),
    ("2026-11-03 09:18:00", "3204020109700004", "Dedi Mulyana", "PKH", 750000, "Agus Priyanto"),
    ("2026-11-04 10:02:00", "3204035506850002", "Wati Suryani", "PIP", 450000, "Sri Wahyuni"),
    ("2026-11-04 10:31:00", "3204031102880003", "Rahmat Hidayat", "BPNT", 200000, "Sri Wahyuni"),
    ("2026-11-05 08:47:00", "3204042005750001", "Sumarni", "BLT", 300000, "Joko Prasetyo"),
    ("2026-11-05 09:12:00", "3204043009920005", "Fajar Nugroho", "PIP", 450000, "Joko Prasetyo"),
    ("2026-11-06 08:05:00", "3204051506600002", "Tuminah", "PKH", 750000, "Rina Kartika"),
    ("2026-11-06 08:40:00", "3204052211870004", "Asep Saepudin", "BPNT", 200000, "Rina Kartika"),
    ("2026-11-07 09:25:00", "3204061004780003", "Lestari Ningsih", "BLT", 300000, "Agus Priyanto"),
    ("2026-11-07 09:58:00", "3204061805830001", "Hendra Gunawan", "PKH", 750000, "Agus Priyanto"),
]

app = Flask(__name__)


def koneksi():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c


def hitung_hash(row, prev_hash):
    payload = "|".join(str(row[k]) for k in KOLOM) + "|" + prev_hash
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def tambah(c, ts, nik, nama, jenis, nominal, petugas):
    baris = c.execute("SELECT hash FROM blok ORDER BY id DESC LIMIT 1").fetchone()
    prev = baris["hash"] if baris else GENESIS
    nid = c.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM blok").fetchone()[0]
    row = {"id": nid, "ts": ts, "nik": nik, "nama": nama, "jenis": jenis,
           "nominal": int(nominal), "petugas": petugas}
    h = hitung_hash(row, prev)
    c.execute(
        "INSERT INTO blok (id, ts, nik, nama, jenis, nominal, petugas, prev_hash, hash) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (nid, ts, nik, nama, jenis, int(nominal), petugas, prev, h),
    )
    c.commit()
    return nid


def init():
    c = koneksi()
    c.executescript(SCHEMA)
    if c.execute("SELECT COUNT(*) FROM blok").fetchone()[0] == 0:
        for s in SEED:
            tambah(c, *s)
    c.close()


def rantai(c):
    """Baris + hash hasil hitung ulang + tanda lolos/tidak."""
    rows = c.execute(
        "SELECT id, ts, nik, nama, jenis, nominal, petugas, prev_hash, hash "
        "FROM blok ORDER BY id"
    ).fetchall()
    hasil, prev = [], GENESIS
    for r in rows:
        d = dict(r)
        d["hash_ulang"] = hitung_hash(d, d["prev_hash"])
        d["prev_ok"] = d["prev_hash"] == prev
        d["hash_ok"] = d["hash_ulang"] == d["hash"]
        d["ok"] = d["prev_ok"] and d["hash_ok"]
        d["sebab"] = "" if d["ok"] else (
            "prev_hash tidak nyambung" if not d["prev_ok"] else "hash tidak cocok")
        hasil.append(d)
        prev = d["hash"]
    return hasil


def ringkas(baris):
    rusak = [b for b in baris if not b["ok"]]
    if not baris:
        return {"valid": False, "jumlah": 0, "rusak": [], "pesan": "Ledger kosong"}
    if not rusak:
        return {"valid": True, "jumlah": len(baris), "rusak": [],
                "pesan": f"Rantai valid, {len(baris)} blok"}
    return {"valid": False, "jumlah": len(baris),
            "rusak": [{"blok": b["id"], "sebab": b["sebab"]} for b in rusak],
            "pesan": f"Blok #{rusak[0]['id']} rusak: {rusak[0]['sebab']}",
            "catatan": (f"{len(rusak)} blok tidak lolos verifikasi" if len(rusak) > 1 else None)}


def samar(nik):
    return f"{nik[:6]}••••{nik[-4:]}" if len(nik) >= 10 else nik


def rupiah(n):
    return "Rp {:,}".format(int(n)).replace(",", ".")


app.jinja_env.globals.update(samar=samar, rupiah=rupiah)


@app.get("/")
def beranda():
    c = koneksi()
    baris = rantai(c)
    v = ringkas(baris)
    c.close()
    terakhir = baris[-1] if baris else None
    return render_template("index.html", aktif="beranda", baris=list(reversed(baris)),
                           v=v, terakhir=terakhir)


@app.get("/ajukan")
def ajukan():
    c = koneksi()
    baris = rantai(c)
    c.close()
    prev = baris[-1]["hash"] if baris else GENESIS
    nid = (baris[-1]["id"] + 1) if baris else 1
    return render_template("ajukan.html", aktif="ajukan", jenis=JENIS, petugas=PETUGAS,
                           prev=prev, nid=nid, galat={}, isian={})


@app.post("/ajukan")
def ajukan_simpan():
    f = {k: (request.form.get(k) or "").strip() for k in
         ("nik", "nama", "jenis", "nominal", "petugas")}
    galat = {}
    if not f["nama"]:
        galat["nama"] = "Nama wajib diisi."
    if not (f["nik"].isdigit() and len(f["nik"]) == 16):
        galat["nik"] = "NIK harus 16 digit angka."
    if f["jenis"] not in JENIS:
        galat["jenis"] = "Pilih jenis bantuan."
    try:
        nominal = int(f["nominal"])
    except ValueError:
        nominal = 0
    if nominal <= 0:
        galat["nominal"] = "Nominal harus angka lebih dari nol."
    if f["petugas"] not in PETUGAS:
        galat["petugas"] = "Pilih petugas pencatat."

    if galat:
        c = koneksi()
        baris = rantai(c)
        c.close()
        prev = baris[-1]["hash"] if baris else GENESIS
        nid = (baris[-1]["id"] + 1) if baris else 1
        return render_template("ajukan.html", aktif="ajukan", jenis=JENIS, petugas=PETUGAS,
                               prev=prev, nid=nid, galat=galat, isian=f), 400

    c = koneksi()
    nid = tambah(c, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), f["nik"], f["nama"],
                 f["jenis"], nominal, f["petugas"])
    c.close()
    return redirect(url_for("bukti", blok=nid))


@app.get("/bukti/<int:blok>")
def bukti(blok):
    c = koneksi()
    baris = {b["id"]: b for b in rantai(c)}
    c.close()
    b = baris.get(blok)
    if b is None:
        return render_template("kosong.html", aktif="ledger",
                               pesan=f"Blok #{blok} tidak ada di ledger."), 404
    return render_template("bukti.html", aktif="ledger", b=b)


@app.get("/ledger")
def ledger():
    c = koneksi()
    baris = rantai(c)
    c.close()
    return render_template("ledger.html", aktif="ledger", baris=baris, v=ringkas(baris),
                           waktu=datetime.now().strftime("%d-%m-%Y %H:%M:%S"))


@app.get("/verifikasi")
def verifikasi_json():
    c = koneksi()
    baris = rantai(c)
    c.close()
    return jsonify(ringkas(baris))


@app.post("/demo/rusak")
def demo_rusak():
    """Ubah nominal langsung lewat SQL, tanpa memperbarui hash. Ini yang dilakukan penyusup."""
    c = koneksi()
    target = c.execute("SELECT id FROM blok ORDER BY id").fetchall()
    if target:
        nid = target[len(target) // 2]["id"]
        c.execute("UPDATE blok SET nominal = nominal + 750000 WHERE id = ?", (nid,))
        c.commit()
    c.close()
    return redirect(url_for("ledger") + "#putusan")


@app.post("/demo/reset")
def demo_reset():
    if os.path.exists(DB):
        os.remove(DB)
    init()
    return redirect(url_for("ledger") + "#putusan")


init()

if __name__ == "__main__":
    print("SIPANTAU jalan di http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=False)
