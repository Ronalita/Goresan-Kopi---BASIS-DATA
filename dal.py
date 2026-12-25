import os
from contextlib import contextmanager
from decimal import Decimal

from sqlalchemy import bindparam, create_engine, text
from sqlalchemy.exc import DBAPIError

from models import (Akun, Cashier, Menu, MenuTerlaris, Order, OrderDetail,
                    RekapKasir, Waiter)

DB_URL = os.environ.get(
    "CAFE_DB_URL", "mysql+pymysql://root:PASSWORD@localhost:3306/cafe_db?charset=utf8mb4")

_engine = create_engine(DB_URL, pool_pre_ping=True)


class DatabaseError(Exception):
    """Aturan yang ditolak database, dengan pesan yang bisa ditampilkan."""


def _terjemah(e) -> str:
    args = getattr(e.orig, "args", ())
    kode = args[0] if args else None
    pesan = str(args[1]) if len(args) > 1 else str(e.orig)
    if kode == 1644:                                   # SIGNAL dari trigger
        return pesan
    if kode == 1062:
        if "username" in pesan:
            return "Username sudah dipakai."
        if "menu_name" in pesan:
            return "Nama menu sudah dipakai."
        if "phone_number" in pesan:
            return "Nomor telepon sudah dipakai."
        return "Data sudah ada."
    if kode == 3819 and "menu_chk" in pesan:
        return "Stok tidak mencukupi atau nilai menu tidak valid."
    if kode == 1213:
        return "Data sedang dipakai pengguna lain, coba lagi."
    if kode in (2002, 2003, 1045, 1049):
        return "Tidak bisa terhubung ke database."
    return f"Kesalahan database: {pesan}"


@contextmanager
def _transaksi():
    """COMMIT bila selesai, ROLLBACK bila ada kesalahan."""
    try:
        with _engine.begin() as conn:
            yield conn
    except DBAPIError as e:
        raise DatabaseError(_terjemah(e)) from e


def _baca(sql, **params):
    try:
        with _engine.connect() as conn:
            return [dict(r) for r in conn.execute(text(sql), params).mappings()]
    except DBAPIError as e:
        raise DatabaseError(_terjemah(e)) from e


def _baca_satu(sql, **params):
    hasil = _baca(sql, **params)
    return hasil[0] if hasil else None


def _jalankan(conn, sql, **params):
    return conn.execute(text(sql), params)


# ------------------------------------------------------------------ akun
class AkunDAL:
    _SQL = """
        SELECT u.id_user, u.username, u.password, u.role, u.id_waiter, u.id_cashier,
               COALESCE(w.active_status, c.active_status, 'Active') AS active_status
        FROM users u
        LEFT JOIN waiters w ON w.id_waiter = u.id_waiter
        LEFT JOIN cashiers c ON c.id_cashier = u.id_cashier
    """

    @staticmethod
    def _petakan(r):
        return Akun(r["id_user"], r["username"], r["role"], r["id_waiter"],
                    r["id_cashier"], r["active_status"])

    def get_by_id(self, id_user):
        r = _baca_satu(self._SQL + " WHERE u.id_user = :id", id=id_user)
        return self._petakan(r) if r else None

    def get_for_login(self, username):
        """Mengembalikan (Akun, sandi) atau (None, None)."""
        r = _baca_satu(self._SQL + " WHERE u.username = :u", u=username)
        return (self._petakan(r), r["password"]) if r else (None, None)

    def get_all(self):
        return [self._petakan(r) for r in _baca(self._SQL + " ORDER BY u.id_user")]

    def ubah_sandi(self, id_user, sandi):
        with _transaksi() as conn:
            _jalankan(conn, "UPDATE users SET password = :p WHERE id_user = :id",
                      p=sandi, id=id_user)


# ------------------------------------------------------------------ menu
class MenuDAL:
    _KOLOM = "id_menu, menu_name, category, price, daily_stock"

    def get_all(self):
        return [Menu(**r) for r in
                _baca(f"SELECT {self._KOLOM} FROM menu ORDER BY category, menu_name")]

    def get_by_id(self, id_menu):
        r = _baca_satu(f"SELECT {self._KOLOM} FROM menu WHERE id_menu = :id", id=id_menu)
        return Menu(**r) if r else None

    def stok_menipis(self):
        return [Menu(price=Decimal(0), **r) for r in _baca(
            "SELECT id_menu, menu_name, category, daily_stock FROM V_MenuStokMenipis "
            "ORDER BY daily_stock, menu_name")]

    def tambah(self, nama, kategori, harga, stok):
        with _transaksi() as conn:
            return _jalankan(
                conn, "INSERT INTO menu (menu_name, category, price, daily_stock) "
                      "VALUES (:n, :k, :h, :s)", n=nama, k=kategori, h=harga, s=stok).lastrowid

    def ubah(self, id_menu, nama, kategori, harga):
        with _transaksi() as conn:
            _jalankan(conn, "UPDATE menu SET menu_name = :n, category = :k, price = :h "
                            "WHERE id_menu = :id", n=nama, k=kategori, h=harga, id=id_menu)

    def tambah_stok(self, id_menu, jumlah):
        with _transaksi() as conn:
            _jalankan(conn, "UPDATE menu SET daily_stock = daily_stock + :j "
                            "WHERE id_menu = :id", j=jumlah, id=id_menu)


# ------------------------------------------------------------------ pegawai
class _PegawaiDAL:
    # Nilai ini tetap (bukan input pengguna), aman dipakai di f-string.
    tabel = kolom_id = kolom_nama = tabel_telp = peran = ""
    kelas = None

    def _ambil(self, syarat="", **params):
        baris = _baca(f"SELECT {self.kolom_id}, {self.kolom_nama}, active_status "
                      f"FROM {self.tabel} {syarat} ORDER BY {self.kolom_id}", **params)
        telepon = {}
        for t in _baca(f"SELECT {self.kolom_id} AS id, phone_number FROM {self.tabel_telp} "
                       "ORDER BY sequence_number"):
            telepon.setdefault(t["id"], []).append(t["phone_number"])
        return [self.kelas(phone_numbers=telepon.get(r[self.kolom_id], []), **r) for r in baris]

    def get_all(self):
        return self._ambil()

    def get_by_id(self, id_pegawai):
        hasil = self._ambil(f"WHERE {self.kolom_id} = :id", id=id_pegawai)
        return hasil[0] if hasil else None

    def tambah(self, nama, nomor, username, sandi):
        """Pegawai, nomor telepon, dan akun login dalam satu transaksi."""
        with _transaksi() as conn:
            id_baru = _jalankan(
                conn, f"INSERT INTO {self.tabel} ({self.kolom_nama}) VALUES (:n)",
                n=nama).lastrowid
            for urutan, no in enumerate(nomor, start=1):
                _jalankan(conn, f"INSERT INTO {self.tabel_telp} "
                                f"({self.kolom_id}, sequence_number, phone_number) "
                                "VALUES (:id, :u, :no)", id=id_baru, u=urutan, no=no)
            _jalankan(conn, f"INSERT INTO users (username, password, role, {self.kolom_id}) "
                            "VALUES (:u, :p, :r, :id)",
                      u=username, p=sandi, r=self.peran, id=id_baru)
            return id_baru

    def ubah_status(self, id_pegawai, status):
        with _transaksi() as conn:
            _jalankan(conn, f"UPDATE {self.tabel} SET active_status = :s "
                            f"WHERE {self.kolom_id} = :id", s=status, id=id_pegawai)


class WaiterDAL(_PegawaiDAL):
    tabel, kolom_id, kolom_nama = "waiters", "id_waiter", "waiters_name"
    tabel_telp, peran, kelas = "waiter_telephone", "Waiter", Waiter


class CashierDAL(_PegawaiDAL):
    tabel, kolom_id, kolom_nama = "cashiers", "id_cashier", "cashier_name"
    tabel_telp, peran, kelas = "cashier_telephone", "Cashier", Cashier


# ------------------------------------------------------------------ pesanan
_SQL_ORDER = """
    SELECT o.id_order, o.order_date, o.table_number, o.payment_status, o.total_amount,
           o.id_waiter, o.id_cashier, w.waiters_name, c.cashier_name
    FROM orders o
    JOIN waiters w ON w.id_waiter = o.id_waiter
    LEFT JOIN cashiers c ON c.id_cashier = o.id_cashier
"""

_SQL_DETAIL = """
    SELECT d.id_detail, d.id_order, d.id_menu, d.quantity, d.subtotal,
           m.menu_name, m.category, m.price, m.daily_stock
    FROM order_details d
    JOIN menu m ON m.id_menu = d.id_menu
"""


def _item_dari(r):
    menu = Menu(r["id_menu"], r["menu_name"], r["category"], r["price"], r["daily_stock"])
    return OrderDetail(r["id_detail"], r["id_order"], r["id_menu"],
                       r["quantity"], r["subtotal"], menu)


def _kunci_order_aktif(conn, id_order):
    """Mengunci pesanan agar tidak dibayar saat itemnya sedang diubah."""
    status = _jalankan(conn, "SELECT payment_status FROM orders WHERE id_order = :id "
                             "FOR UPDATE", id=id_order).scalar()
    if status is None:
        raise DatabaseError("Pesanan tidak ditemukan.")
    if status == "Paid":
        raise DatabaseError("Pesanan sudah lunas.")


class OrderDAL:
    def _rakit(self, baris):
        if not baris:
            return []
        stmt = text(_SQL_DETAIL + " WHERE d.id_order IN :ids ORDER BY d.id_detail") \
            .bindparams(bindparam("ids", expanding=True))
        try:
            with _engine.connect() as conn:
                detail = conn.execute(stmt, {"ids": [r["id_order"] for r in baris]}).mappings()
                per_order = {}
                for d in detail:
                    per_order.setdefault(d["id_order"], []).append(_item_dari(d))
        except DBAPIError as e:
            raise DatabaseError(_terjemah(e)) from e
        return [Order(items=per_order.get(r["id_order"], []), **r) for r in baris]

    def get_all(self, status=None):
        if status:
            return self._rakit(_baca(_SQL_ORDER + " WHERE o.payment_status = :s "
                                     "ORDER BY o.id_order DESC", s=status))
        return self._rakit(_baca(_SQL_ORDER + " ORDER BY o.id_order DESC"))

    def get_by_id(self, id_order):
        hasil = self._rakit(_baca(_SQL_ORDER + " WHERE o.id_order = :id", id=id_order))
        return hasil[0] if hasil else None

    def get_detail(self, id_detail):
        r = _baca_satu(_SQL_DETAIL + " WHERE d.id_detail = :id", id=id_detail)
        return _item_dari(r) if r else None

    def buat(self, meja, id_waiter):
        with _transaksi() as conn:
            terisi = _jalankan(conn, "SELECT id_order FROM orders WHERE table_number = :m "
                                     "AND payment_status = 'Unpaid' FOR UPDATE", m=meja).first()
            if terisi:
                raise DatabaseError("Meja masih terisi.")
            return _jalankan(conn, "INSERT INTO orders (table_number, id_waiter) "
                                   "VALUES (:m, :w)", m=meja, w=id_waiter).lastrowid

    def tambah_item(self, id_order, id_menu, jumlah):
        with _transaksi() as conn:
            _kunci_order_aktif(conn, id_order)
            menu = _jalankan(conn, "SELECT price, daily_stock FROM menu WHERE id_menu = :id "
                                   "FOR UPDATE", id=id_menu).mappings().first()
            if menu is None or menu["daily_stock"] < jumlah:
                raise DatabaseError("Stok tidak mencukupi.")
            # harga dibaca dulu: trigger mengubah tabel menu, jadi INSERT ini
            # tidak boleh sekaligus membaca menu (INSERT ... SELECT akan ditolak)
            _jalankan(conn, "INSERT INTO order_details (id_order, id_menu, quantity, subtotal) "
                            "VALUES (:o, :m, :j, :s)",
                      o=id_order, m=id_menu, j=jumlah, s=menu["price"] * jumlah)

    def ubah_jumlah(self, id_detail, jumlah):
        with _transaksi() as conn:
            id_order = _jalankan(conn, "SELECT id_order FROM order_details "
                                       "WHERE id_detail = :id", id=id_detail).scalar()
            _kunci_order_aktif(conn, id_order)
            _jalankan(conn, "UPDATE order_details SET subtotal = subtotal / quantity * :j, "
                            "quantity = :j WHERE id_detail = :id", j=jumlah, id=id_detail)

    def hapus_item(self, id_detail):
        with _transaksi() as conn:
            id_order = _jalankan(conn, "SELECT id_order FROM order_details "
                                       "WHERE id_detail = :id", id=id_detail).scalar()
            _kunci_order_aktif(conn, id_order)
            _jalankan(conn, "DELETE FROM order_details WHERE id_detail = :id", id=id_detail)

    def hapus_order_kosong(self, id_order):
        with _transaksi() as conn:
            _kunci_order_aktif(conn, id_order)
            jumlah = _jalankan(conn, "SELECT COUNT(*) FROM order_details WHERE id_order = :id",
                               id=id_order).scalar()
            if jumlah:
                raise DatabaseError("Pesanan masih memiliki item.")
            _jalankan(conn, "DELETE FROM orders WHERE id_order = :id", id=id_order)

    def bayar(self, id_order, id_cashier, uang):
        """Mengembalikan total. Total dibaca saat baris terkunci."""
        with _transaksi() as conn:
            _kunci_order_aktif(conn, id_order)
            total = _jalankan(conn, "SELECT total_amount FROM orders WHERE id_order = :id",
                              id=id_order).scalar()
            if uang < total:
                raise DatabaseError("Uang yang diterima kurang.")
            _jalankan(conn, "UPDATE orders SET payment_status = 'Paid', id_cashier = :c "
                            "WHERE id_order = :id", c=id_cashier, id=id_order)
            return total


# ------------------------------------------------------------------ laporan
class LaporanDAL:
    def rekap_kasir(self):
        return [RekapKasir(**r) for r in _baca(
            "SELECT id_cashier, cashier_name, paid_orders, total_revenue "
            "FROM V_RekapPenjualanKasir ORDER BY total_revenue DESC")]

    def menu_terlaris(self, batas=5):
        return [MenuTerlaris(r["menu_name"], int(r["sold"]), r["revenue"]) for r in _baca(
            "SELECT menu_name, SUM(total_sold) AS sold, SUM(total_revenue) AS revenue "
            "FROM V_MenuTerlarisHarian GROUP BY menu_name ORDER BY sold DESC LIMIT :b", b=batas)]
