# SIPANTAU

Sistem Pencatatan Bantuan Sosial dengan rantai hash SHA-256. Dibuat untuk Tugas 12 mata kuliah Rekayasa Blockchain: satu aplikasi sederhana pelayanan sosial yang menerapkan konsep digital trust.

Aplikasi ini membuktikan satu hal: catatan bantuan tidak bisa diubah diam-diam, dan siapa pun bisa memeriksanya tanpa perlu percaya pada pengelola sistem.

## Cara menjalankan

Cara termudah di Windows: klik dua kali **`app/Jalankan SIPANTAU.bat`**. Browser akan terbuka sendiri di `http://127.0.0.1:5000`.

Kalau ingin lewat terminal:

```bash
cd app
python -m venv .venv && .venv\Scripts\activate
pip install flask
python app.py
```

Berkas `bantuan.db` dibuat otomatis saat pertama dijalankan, berisi 12 blok contoh.

## Tiga halaman

| Halaman | Isi |
| --- | --- |
| `/` | Baris kepercayaan: jumlah blok, blok terakhir, hash terakhir, status rantai |
| `/ajukan` | Formulir permohonan + panel pratinjau delapan nilai yang akan dicatat |
| `/ledger` | Verifikasi publik: hash tersimpan dibandingkan hash hasil hitung ulang |

Ada juga `/bukti/<nomor>` untuk kuitansi per blok dan `/verifikasi` yang mengembalikan hasil pemeriksaan dalam JSON.

## Cara kerja rantai

Setiap blok menyimpan tujuh nilai data ditambah hash blok sebelumnya. Kedelapannya disatukan dengan pemisah `|` dengan urutan tetap, lalu di-hash SHA-256:

```
payload = id|ts|nik|nama|jenis|nominal|petugas|prev_hash
hash    = sha256(payload)
```

Blok pertama memakai `prev_hash` berisi 64 angka nol sebagai penanda blok genesis. Verifikasi berjalan dari blok pertama ke blok terakhir dan menguji dua hal per blok:

1. hash hasil hitung ulang harus sama dengan hash yang tersimpan
2. `prev_hash` harus sama dengan hash blok sebelumnya

Kegagalan uji pertama berarti isi blok berubah. Kegagalan uji kedua berarti ada blok yang dihapus atau disisipkan.

## Yang bisa ditunjukkan di layar

1. **Ajukan bantuan** menghasilkan blok baru dengan hash 64 karakter dan `prev_hash` yang menyambung ke blok sebelumnya.
2. **Verifikasi rantai** menampilkan stempel Terverifikasi dan kolom hash tersimpan berdampingan dengan hash hitung ulang.
3. **Simulasi ubah nominal** mengubah satu nominal langsung di SQLite, melewati aplikasi, lalu verifikasi menunjuk blok mana yang rusak.

## Uji mandiri

```bash
cd app
python check_chain.py
```

Empat skenario diuji: rantai seed harus valid, perubahan langsung di basis data harus terdeteksi pada blok yang diubah, penulisan ulang hash blok tersebut harus memutus blok sesudahnya, dan reset harus memulihkan rantai.

## Tangkapan layar

| | |
| --- | --- |
| ![Beranda](shots/01-beranda.png) | ![Formulir](shots/02-ajukan-terisi.png) |
| Beranda dengan baris kepercayaan | Formulir dengan pratinjau nilai yang dicatat |
| ![Bukti blok](shots/03-bukti-blok1.png) | ![Verifikasi valid](shots/04-ledger-valid.png) |
| Bukti blok #1, `prev_hash` berisi 64 nol | Verifikasi rantai pada keadaan utuh |
| ![Manipulasi terdeteksi](shots/05-ledger-rusak.png) | ![Galat validasi](shots/06-ajukan-galat.png) |
| Nominal blok #7 diubah, rantai putus | Lima bidang ditolak dengan pesan masing-masing |

## Batas aplikasi

Ini demo praktikum, bukan sistem produksi:

- SQLite pada satu mesin, belum ada konsensus antar node
- pengelola basis data masih bisa menghapus seluruh rantai lalu membangun ulang dari awal
- belum ada tanda tangan digital pemilik data, identitas pencatat masih berupa pilihan nama
- SHA-256 tanpa penguatan kunci, belum ada mekanisme pemulihan kunci

Untuk penggunaan nyata, rantai perlu direplikasi ke beberapa node milik instansi berbeda, setiap penulisan ditandatangani kunci privat petugas, dan hash dokumen disimpan bersama tanda tangan penerbit.

## Isi repositori

```
app/                 kode aplikasi Flask
  app.py             seluruh logika: hash, verifikasi, route
  check_chain.py     uji mandiri empat skenario
  templates/         lima template Jinja
  static/style.css   satu berkas CSS
shots/               enam tangkapan layar dari aplikasi yang berjalan
```

Laporan tugas dikumpulkan terpisah, tidak disimpan di repositori ini.

Seluruh nama dan NIK pada aplikasi adalah data contoh, bukan data warga sebenarnya.

---

Seva Rasya Alifi · 2410631170166 · Kelas 5F · Program Studi Informatika, Universitas Singaperbangsa Karawang
