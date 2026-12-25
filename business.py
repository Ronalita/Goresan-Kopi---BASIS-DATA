import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

from dal import (AkunDAL, CashierDAL, DatabaseError, LaporanDAL, MenuDAL, OrderDAL,
                 WaiterDAL)

JUMLAH_MEJA = 20
KATEGORI = ["Beverage", "Food", "Dessert"]
POLA_TELP = re.compile(r"\d{8,15}")
NILAI_MAKS = Decimal("99999999.99")           


@dataclass
class Hasil:
    sukses: bool
    pesan: str
    data: Any = None


def _ok(pesan, data=None):
    return Hasil(True, pesan, data)


def _gagal(pesan):
    return Hasil(False, pesan)


def _uang(nilai):
    """Decimal yang valid (0 sampai NILAI_MAKS) atau None."""
    try:
        d = Decimal(str(nilai).strip())
    except InvalidOperation:
        return None
    return d if d.is_finite() and 0 <= d <= NILAI_MAKS else None


class PosService:
    def __init__(self, akun_dal=None, menu_dal=None, waiter_dal=None, cashier_dal=None,
                 order_dal=None, laporan_dal=None):
        self.akun_dal = akun_dal or AkunDAL()
        self.menu_dal = menu_dal or MenuDAL()
        self.waiter_dal = waiter_dal or WaiterDAL()
        self.cashier_dal = cashier_dal or CashierDAL()
        self.order_dal = order_dal or OrderDAL()
        self.laporan_dal = laporan_dal or LaporanDAL()

    # ------------------------------------------------------------ akun
    def login(self, username, sandi):
        akun, tersimpan = self.akun_dal.get_for_login((username or "").strip())
        if akun is None or tersimpan != sandi:        # sandi peka huruf besar/kecil
            return _gagal("Username atau password salah.")
        if not akun.aktif:
            return _gagal("Akun tidak aktif.")
        return _ok("Login berhasil.", akun)

    def akun(self, id_user):
        return self.akun_dal.get_by_id(id_user)

    def daftar_akun(self):
        return self.akun_dal.get_all()

    def reset_sandi(self, id_user, sandi):
        if not sandi:
            return _gagal("Password baru wajib diisi.")
        if self.akun_dal.get_by_id(id_user) is None:
            return _gagal("Akun tidak ditemukan.")
        return self._coba(lambda: self.akun_dal.ubah_sandi(id_user, sandi), "Password diganti.")

    def _coba(self, aksi, pesan):
        try:
            data = aksi()
        except DatabaseError as e:
            return _gagal(str(e))
        return _ok(pesan, data)

    # ------------------------------------------------------------ pembacaan
    def daftar_menu(self, kategori=None, cari=None):
        menu = self.menu_dal.get_all()
        if kategori in KATEGORI:
            menu = [m for m in menu if m.category == kategori]
        if cari:
            menu = [m for m in menu if cari.lower() in m.menu_name.lower()]
        return menu

    def pesanan_aktif(self):
        return self.order_dal.get_all("Unpaid")

    def daftar_pesanan(self, status=None):
        return self.order_dal.get_all(status if status in ("Paid", "Unpaid") else None)

    def detail_pesanan(self, id_order):
        return self.order_dal.get_by_id(id_order)

    def daftar_waiter(self):
        return self.waiter_dal.get_all()

    def daftar_cashier(self):
        return self.cashier_dal.get_all()

    # ------------------------------------------------------------ pesanan
    def buka_pesanan(self, meja, id_waiter):
        if not 1 <= meja <= JUMLAH_MEJA:
            return _gagal(f"Nomor meja harus 1 sampai {JUMLAH_MEJA}.")
        waiter = self.waiter_dal.get_by_id(id_waiter)
        if waiter is None or not waiter.aktif:
            return _gagal("Waiter tidak ditemukan atau tidak aktif.")
        for p in self.pesanan_aktif():
            if p.table_number == meja:
                return Hasil(False, f"Meja {meja} masih terisi.", p.id_order)
        return self._coba(lambda: self.order_dal.buat(meja, id_waiter),
                          f"Pesanan meja {meja} dibuka.")

    def tambah_item(self, id_order, id_menu, jumlah=1):
        if jumlah <= 0:
            return _gagal("Jumlah harus lebih dari 0.")
        pesanan = self.order_dal.get_by_id(id_order)
        if pesanan is None or pesanan.lunas:
            return _gagal("Pesanan tidak ditemukan atau sudah lunas.")
        menu = self.menu_dal.get_by_id(id_menu)
        if menu is None:
            return _gagal("Menu tidak ditemukan.")
        if menu.daily_stock < jumlah:
            return _gagal(f"Stok {menu.menu_name} tinggal {menu.daily_stock}.")
        ada = next((i for i in pesanan.items if i.id_menu == id_menu), None)
        if ada:
            aksi = lambda: self.order_dal.ubah_jumlah(ada.id_detail, ada.quantity + jumlah)
        else:
            aksi = lambda: self.order_dal.tambah_item(id_order, id_menu, jumlah)
        return self._coba(aksi, f"{menu.menu_name} ditambahkan.")

    def _item_yang_boleh_diubah(self, id_detail):
        item = self.order_dal.get_detail(id_detail)
        if item is None:
            return None, _gagal("Item tidak ditemukan.")
        if self.order_dal.get_by_id(item.id_order).lunas:
            return None, _gagal("Pesanan sudah lunas.")
        return item, None

    def ubah_jumlah(self, id_detail, jumlah):
        if jumlah <= 0:
            return _gagal("Jumlah harus lebih dari 0.")
        item, galat = self._item_yang_boleh_diubah(id_detail)
        if galat:
            return galat
        if jumlah - item.quantity > item.menu.daily_stock:
            return _gagal(f"Stok {item.menu.menu_name} tinggal {item.menu.daily_stock}.")
        return self._coba(lambda: self.order_dal.ubah_jumlah(id_detail, jumlah),
                          "Jumlah diperbarui.")

    def batalkan_item(self, id_detail):
        item, galat = self._item_yang_boleh_diubah(id_detail)
        if galat:
            return galat
        return self._coba(lambda: self.order_dal.hapus_item(id_detail),
                          f"{item.menu.menu_name} dibatalkan.")

    def tutup_pesanan_kosong(self, id_order):
        return self._coba(lambda: self.order_dal.hapus_order_kosong(id_order),
                          "Pesanan kosong dihapus, meja tersedia lagi.")

    def bayar(self, id_order, id_cashier, uang):
        uang = _uang(uang)
        if uang is None:
            return _gagal("Uang diterima harus berupa angka yang valid.")
        pesanan = self.order_dal.get_by_id(id_order)
        if pesanan is None or pesanan.lunas:
            return _gagal("Pesanan tidak ditemukan atau sudah lunas.")
        if not pesanan.items:
            return _gagal("Pesanan belum memiliki item.")
        kasir = self.cashier_dal.get_by_id(id_cashier)
        if kasir is None or not kasir.aktif:
            return _gagal("Kasir tidak ditemukan atau tidak aktif.")
        if uang < pesanan.total_amount:
            return _gagal(f"Uang kurang Rp {int(pesanan.total_amount - uang):,}".replace(",", "."))
        hasil = self._coba(lambda: self.order_dal.bayar(id_order, id_cashier, uang),
                           "Pembayaran berhasil.")
        if hasil.sukses:
            hasil.data = {"total": hasil.data, "kembalian": uang - hasil.data}
        return hasil

    # ------------------------------------------------------------ data master
    def _validasi_menu(self, nama, kategori, harga):
        nama = (nama or "").strip()
        harga = _uang(harga)
        if not nama or len(nama) > 100:
            return None, "Nama menu wajib diisi (maksimal 100 karakter)."
        if kategori not in KATEGORI:
            return None, "Kategori tidak valid."
        if harga is None:
            return None, "Harga harus angka dan tidak negatif."
        return (nama, kategori, harga), None

    def tambah_menu(self, nama, kategori, harga, stok):
        data, galat = self._validasi_menu(nama, kategori, harga)
        if galat:
            return _gagal(galat)
        if stok is None or stok < 0:
            return _gagal("Stok harus angka dan tidak negatif.")
        return self._coba(lambda: self.menu_dal.tambah(*data, stok), f"Menu {data[0]} ditambahkan.")

    def ubah_menu(self, id_menu, nama, kategori, harga):
        data, galat = self._validasi_menu(nama, kategori, harga)
        if galat:
            return _gagal(galat)
        if self.menu_dal.get_by_id(id_menu) is None:
            return _gagal("Menu tidak ditemukan.")
        return self._coba(lambda: self.menu_dal.ubah(id_menu, *data), f"Menu {data[0]} diperbarui.")

    def tambah_stok(self, id_menu, jumlah):
        if jumlah <= 0:
            return _gagal("Jumlah stok harus lebih dari 0.")
        if self.menu_dal.get_by_id(id_menu) is None:
            return _gagal("Menu tidak ditemukan.")
        return self._coba(lambda: self.menu_dal.tambah_stok(id_menu, jumlah), "Stok ditambahkan.")

    def _dal_pegawai(self, peran):
        return {"waiter": self.waiter_dal, "cashier": self.cashier_dal}.get(peran)

    def tambah_pegawai(self, peran, nama, telp1, telp2, username, sandi):
        dal = self._dal_pegawai(peran)
        nama, username = (nama or "").strip(), (username or "").strip()
        if dal is None:
            return _gagal("Peran harus waiter atau cashier.")
        if not nama or len(nama) > 100:
            return _gagal("Nama wajib diisi (maksimal 100 karakter).")
        if not (telp1 or "").strip():
            return _gagal("Nomor telepon pertama wajib diisi.")
        nomor = [t.strip() for t in (telp1, telp2) if t and t.strip()]
        if len(set(nomor)) != len(nomor):
            return _gagal("Kedua nomor tidak boleh sama.")
        if not all(POLA_TELP.fullmatch(n) for n in nomor):
            return _gagal("Nomor telepon harus 8 sampai 15 digit.")
        # nomor tidak boleh sama dengan milik waiter maupun kasir mana pun
        terpakai = {t for orang in self.daftar_waiter() + self.daftar_cashier()
                    for t in orang.phone_numbers}
        if terpakai.intersection(nomor):
            return _gagal("Nomor telepon sudah dipakai.")
        if not username or len(username) > 50 or not sandi:
            return _gagal("Username (maksimal 50 karakter) dan password wajib diisi.")
        return self._coba(lambda: dal.tambah(nama, nomor, username, sandi), f"{nama} ditambahkan.")

    def ubah_status_pegawai(self, peran, id_pegawai):
        dal = self._dal_pegawai(peran)
        orang = dal.get_by_id(id_pegawai) if dal else None
        if orang is None:
            return _gagal("Pegawai tidak ditemukan.")
        baru = "Inactive" if orang.aktif else "Active"
        return self._coba(lambda: dal.ubah_status(id_pegawai, baru), f"Status menjadi {baru}.")

    # ------------------------------------------------------------ laporan
    def ringkasan(self):
        rekap = self.laporan_dal.rekap_kasir()
        return {
            "total_pendapatan": sum((r.total_revenue for r in rekap), Decimal(0)),
            "jumlah_lunas": sum(r.paid_orders for r in rekap),
            "pesanan_aktif": self.pesanan_aktif(),
            "menu_terlaris": self.laporan_dal.menu_terlaris(),
            "rekap_kasir": rekap,
            "stok_menipis": self.menu_dal.stok_menipis(),
        }
