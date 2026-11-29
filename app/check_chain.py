"""Cek mandiri: rantai valid, manipulasi terdeteksi, tambalan sebagian tetap putus."""
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import app as sip  # noqa: E402

sip.DB = os.path.join(HERE, "bantuan_cek.db")
if os.path.exists(sip.DB):
    os.remove(sip.DB)
sip.init()

c = sip.koneksi()

# 1. seed utuh
baris = sip.rantai(c)
v = sip.ringkas(baris)
assert v["valid"] is True, v
assert v["jumlah"] == 12, v
assert baris[0]["prev_hash"] == "0" * 64, "blok 1 harus genesis"
assert baris[1]["prev_hash"] == baris[0]["hash"], "blok 2 harus merantai ke blok 1"

# 2. ubah nominal langsung di DB, tanpa memperbarui hash
c.execute("UPDATE blok SET nominal = 1500000 WHERE id = 7")
c.commit()
v = sip.ringkas(sip.rantai(c))
assert v["valid"] is False, v
assert v["rusak"][0]["blok"] == 7, v
assert v["rusak"][0]["sebab"] == "hash tidak cocok", v
assert v["pesan"] == "Blok #7 rusak: hash tidak cocok", v

# 3. penyerang menulis ulang hash blok 7 saja -> blok 8 putus
row = dict(c.execute("SELECT * FROM blok WHERE id = 7").fetchone())
c.execute("UPDATE blok SET hash = ? WHERE id = 7", (sip.hitung_hash(row, row["prev_hash"]),))
c.commit()
v = sip.ringkas(sip.rantai(c))
assert v["valid"] is False, v
assert v["rusak"][0]["blok"] == 8, v
assert v["rusak"][0]["sebab"] == "prev_hash tidak nyambung", v

# 4. reset mengembalikan rantai sehat
c.close()
os.remove(sip.DB)
sip.init()
c = sip.koneksi()
assert sip.ringkas(sip.rantai(c))["valid"] is True
c.close()
os.remove(sip.DB)

print("OK: 12 blok, genesis benar, rantai utuh, manipulasi terdeteksi di blok 7,")
print("    tambalan hash blok 7 memutus blok 8, reset memulihkan rantai.")
