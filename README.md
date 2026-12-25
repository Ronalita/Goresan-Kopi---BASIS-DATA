# Cafe POS (cafe_db)

| Berkas | Lapisan |
|---|---|
| `models.py` | Plain object |
| `dal.py` | Data Access Layer (semua SQL) |
| `business.py` | Aturan bisnis |
| `app.py` | Flask: login Admin, Waiter, Cashier |

## Syarat database
1. Semua tabel `cafe_db` dan tabel `users` (kolom `password`) sudah dibuat, dengan minimal satu akun Admin.
2. `objek_cafe_db.sql` dan `telepon_cafe_db.sql` sudah dijalankan (stok dan total bergantung pada trigger).

## Menjalankan
    pip install -r requirements.txt
    python app.py

Halaman belum bisa dibuka di browser sebelum folder `templates/` dibuat.

## Templates yang dibutuhkan
login.html, dashboard.html, pesanan.html, menu.html, pegawai.html, waiter.html, kasir.html
