# Kelas plain object. Tanpa SQL dan tanpa library database.
# Nama atribut mengikuti nama kolom di cafe_db.
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import List, Optional


@dataclass
class Akun:
    id_user: int
    username: str
    role: str                              # Admin | Cashier | Waiter
    id_waiter: Optional[int] = None
    id_cashier: Optional[int] = None
    active_status: str = "Active"

    @property
    def aktif(self) -> bool:
        return self.active_status == "Active"


@dataclass
class Menu:
    id_menu: int
    menu_name: str
    category: str                          # Beverage | Food | Dessert
    price: Decimal
    daily_stock: int

    @property
    def tersedia(self) -> bool:
        return self.daily_stock > 0


@dataclass
class Waiter:
    id_waiter: int
    waiters_name: str
    active_status: str
    phone_numbers: List[str] = field(default_factory=list)

    @property
    def aktif(self) -> bool:
        return self.active_status == "Active"


@dataclass
class Cashier:
    id_cashier: int
    cashier_name: str
    active_status: str
    phone_numbers: List[str] = field(default_factory=list)

    @property
    def aktif(self) -> bool:
        return self.active_status == "Active"


@dataclass
class OrderDetail:
    id_detail: int
    id_order: int
    id_menu: int
    quantity: int
    subtotal: Decimal
    menu: Optional[Menu] = None

    @property
    def harga_satuan(self) -> Decimal:     # harga saat dipesan
        return self.subtotal / self.quantity


@dataclass
class Order:
    id_order: int
    order_date: datetime
    table_number: int
    payment_status: str                    # Unpaid | Paid
    total_amount: Decimal
    id_waiter: int
    id_cashier: Optional[int] = None
    waiters_name: str = ""
    cashier_name: Optional[str] = None
    items: List[OrderDetail] = field(default_factory=list)

    @property
    def lunas(self) -> bool:
        return self.payment_status == "Paid"


@dataclass
class RekapKasir:                          # V_RekapPenjualanKasir
    id_cashier: int
    cashier_name: str
    paid_orders: int
    total_revenue: Decimal


@dataclass
class MenuTerlaris:                        # diringkas dari V_MenuTerlarisHarian
    menu_name: str
    total_sold: int
    total_revenue: Decimal
