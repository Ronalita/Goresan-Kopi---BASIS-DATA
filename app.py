# Menjalankan:  python app.py   ->  http://127.0.0.1:5000

import os
from functools import wraps

from flask import (Flask, abort, flash, g, redirect, render_template, request, session,
                   url_for)

from business import JUMLAH_MEJA, KATEGORI, PosService
from dal import DatabaseError

app = Flask(__name__)
app.secret_key = os.environ.get("CAFE_SECRET_KEY") or os.urandom(24)
layanan = PosService()

BERANDA = {"Admin": "admin_dashboard", "Waiter": "waiter_page", "Cashier": "kasir_page"}


@app.template_filter("rupiah")
def rupiah(nilai):
    return "Rp " + f"{int(nilai):,}".replace(",", ".")


@app.errorhandler(DatabaseError)
def galat_database(e):
    return f"Terjadi kesalahan: {e}", 500


@app.before_request
def muat_akun():
    g.akun = None
    if "id_user" in session and request.endpoint != "static":
        akun = layanan.akun(session["id_user"])
        if akun and akun.aktif:
            g.akun = akun
        else:
            session.clear()


@app.context_processor
def konteks():
    return {"akun": g.get("akun"), "jumlah_meja": JUMLAH_MEJA, "daftar_kategori": KATEGORI}


def khusus(*peran):
    def bungkus(fungsi):
        @wraps(fungsi)
        def dalam(*args, **kwargs):
            if g.akun is None:
                return redirect(url_for("login"))
            if g.akun.role not in peran:
                abort(403)
            return fungsi(*args, **kwargs)
        return dalam
    return bungkus


def _int(nama, default=0):
    try:
        return int(request.form.get(nama, ""))
    except ValueError:
        return default


def _lapor(hasil):
    flash(hasil.pesan, "ok" if hasil.sukses else "error")


# ------------------------------------------------------------------ login
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        hasil = layanan.login(request.form.get("username"), request.form.get("password"))
        if hasil.sukses:
            session.clear()
            session["id_user"] = hasil.data.id_user
            return redirect(url_for(BERANDA[hasil.data.role]))
        _lapor(hasil)
    elif g.akun:
        return redirect(url_for(BERANDA[g.akun.role]))
    return render_template("login.html")


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ------------------------------------------------------------------ waiter
@app.route("/waiter")
@khusus("Waiter")
def waiter_page():
    id_order = request.args.get("pesanan", type=int)
    aktif = layanan.pesanan_aktif()
    return render_template(
        "waiter.html", aktif=aktif, meja_terisi={p.table_number for p in aktif},
        pesanan=layanan.detail_pesanan(id_order) if id_order else None,
        menu=layanan.daftar_menu(request.args.get("kategori"), request.args.get("q")))


def _ke_waiter(id_order=None):
    return redirect(url_for("waiter_page", pesanan=id_order))


@app.post("/waiter/pesanan")
@khusus("Waiter")
def pesanan_baru():
    hasil = layanan.buka_pesanan(_int("nomor_meja"), g.akun.id_waiter)
    _lapor(hasil)
    return _ke_waiter(hasil.data)


@app.post("/waiter/pesanan/<int:id_order>/item")
@khusus("Waiter")
def item_tambah(id_order):
    _lapor(layanan.tambah_item(id_order, _int("id_menu"), _int("jumlah", 1)))
    return _ke_waiter(id_order)


@app.post("/waiter/item/<int:id_detail>/ubah")
@khusus("Waiter")
def item_ubah(id_detail):
    _lapor(layanan.ubah_jumlah(id_detail, _int("jumlah_baru")))
    return _ke_waiter(_int("id_order", None))


@app.post("/waiter/item/<int:id_detail>/hapus")
@khusus("Waiter")
def item_hapus(id_detail):
    _lapor(layanan.batalkan_item(id_detail))
    return _ke_waiter(_int("id_order", None))


@app.post("/waiter/pesanan/<int:id_order>/tutup")
@khusus("Waiter")
def pesanan_tutup(id_order):
    _lapor(layanan.tutup_pesanan_kosong(id_order))
    return _ke_waiter()


# ------------------------------------------------------------------ kasir
@app.route("/kasir")
@khusus("Cashier")
def kasir_page():
    id_order = request.args.get("pesanan", type=int)
    return render_template(
        "kasir.html", aktif=layanan.pesanan_aktif(),
        pesanan=layanan.detail_pesanan(id_order) if id_order else None,
        kembalian=request.args.get("kembalian", type=int))


@app.post("/kasir/pesanan/<int:id_order>/bayar")
@khusus("Cashier")
def pesanan_bayar(id_order):
    hasil = layanan.bayar(id_order, g.akun.id_cashier, request.form.get("uang_diterima", ""))
    _lapor(hasil)
    kembalian = int(hasil.data["kembalian"]) if hasil.sukses else None
    return redirect(url_for("kasir_page", pesanan=id_order, kembalian=kembalian))


# ------------------------------------------------------------------ admin
@app.route("/admin")
@khusus("Admin")
def admin_dashboard():
    return render_template("dashboard.html", r=layanan.ringkasan())


@app.route("/admin/pesanan")
@khusus("Admin")
def admin_pesanan():
    status = request.args.get("status")
    return render_template("pesanan.html", status=status, daftar=layanan.daftar_pesanan(status))


@app.route("/admin/menu")
@khusus("Admin")
def admin_menu():
    return render_template("menu.html",
                           daftar=layanan.daftar_menu(request.args.get("kategori")))


@app.post("/admin/menu")
@khusus("Admin")
def menu_tambah():
    f = request.form
    _lapor(layanan.tambah_menu(f.get("nama_menu"), f.get("kategori"), f.get("harga", ""),
                               _int("stok", None)))
    return redirect(url_for("admin_menu"))


@app.post("/admin/menu/<int:id_menu>/ubah")
@khusus("Admin")
def menu_ubah(id_menu):
    f = request.form
    _lapor(layanan.ubah_menu(id_menu, f.get("nama_menu"), f.get("kategori"), f.get("harga", "")))
    return redirect(url_for("admin_menu"))


@app.post("/admin/menu/<int:id_menu>/stok")
@khusus("Admin")
def menu_stok(id_menu):
    _lapor(layanan.tambah_stok(id_menu, _int("jumlah")))
    return redirect(url_for("admin_menu"))


@app.route("/admin/pegawai")
@khusus("Admin")
def admin_pegawai():
    return render_template("pegawai.html", waiters=layanan.daftar_waiter(),
                           cashiers=layanan.daftar_cashier(), akun_pegawai=layanan.daftar_akun())


@app.post("/admin/pegawai")
@khusus("Admin")
def pegawai_tambah():
    f = request.form
    _lapor(layanan.tambah_pegawai(f.get("peran"), f.get("nama"), f.get("telp1"), f.get("telp2"),
                                  f.get("username"), f.get("password")))
    return redirect(url_for("admin_pegawai"))


@app.post("/admin/pegawai/<peran>/<int:id_pegawai>/status")
@khusus("Admin")
def pegawai_status(peran, id_pegawai):
    _lapor(layanan.ubah_status_pegawai(peran, id_pegawai))
    return redirect(url_for("admin_pegawai"))


@app.post("/admin/akun/<int:id_user>/sandi")
@khusus("Admin")
def akun_sandi(id_user):
    _lapor(layanan.reset_sandi(id_user, request.form.get("password")))
    return redirect(url_for("admin_pegawai"))


if __name__ == "__main__":
    app.run(debug=True)
