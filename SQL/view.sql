CREATE OR REPLACE VIEW V_KontakPegawai AS
SELECT 'Waiter' AS role, w.id_waiter AS id_employee, w.waiters_name AS name,
       GROUP_CONCAT(t.phone_number ORDER BY t.sequence_number SEPARATOR ' / ') AS phone_number
FROM waiters w
LEFT JOIN waiter_telephone t ON t.id_waiter = w.id_waiter
GROUP BY w.id_waiter, w.waiters_name
UNION ALL
SELECT 'Cashier', c.id_cashier, c.cashier_name,
       GROUP_CONCAT(t.phone_number ORDER BY t.sequence_number SEPARATOR ' / ')
FROM cashiers c
LEFT JOIN cashier_telephone t ON t.id_cashier = c.id_cashier
GROUP BY c.id_cashier, c.cashier_name;

CREATE OR REPLACE VIEW V_MenuStokMenipis AS
SELECT id_menu, menu_name, category, daily_stock
FROM menu
WHERE daily_stock <= 5;

CREATE OR REPLACE VIEW V_MenuTerlarisHarian AS
SELECT DATE(o.order_date) AS order_day, m.menu_name,
       SUM(d.quantity) AS total_sold, SUM(d.subtotal) AS total_revenue
FROM orders o
JOIN order_details d ON d.id_order = o.id_order
JOIN menu m ON m.id_menu = d.id_menu
WHERE o.payment_status = 'Paid'
GROUP BY DATE(o.order_date), m.id_menu, m.menu_name;

CREATE OR REPLACE VIEW V_PesananAktifMeja AS
SELECT o.table_number, o.id_order, o.order_date, w.waiters_name,
       d.id_detail, m.menu_name, m.category, d.quantity, d.subtotal
FROM orders o
JOIN waiters w ON w.id_waiter = o.id_waiter
JOIN order_details d ON d.id_order = o.id_order
JOIN menu m ON m.id_menu = d.id_menu
WHERE o.payment_status = 'Unpaid';

CREATE OR REPLACE VIEW V_RekapPenjualanKasir AS
SELECT c.id_cashier, c.cashier_name,
       COUNT(o.id_order) AS paid_orders,
       COALESCE(SUM(o.total_amount), 0) AS total_revenue
FROM cashiers c
LEFT JOIN orders o ON o.id_cashier = c.id_cashier AND o.payment_status = 'Paid'
GROUP BY c.id_cashier, c.cashier_name;

CREATE OR REPLACE VIEW V_TagihanBelumBayar AS
SELECT o.id_order, o.table_number, o.order_date, w.waiters_name, o.total_amount
FROM orders o
JOIN waiters w ON w.id_waiter = o.id_waiter
WHERE o.payment_status = 'Unpaid';

