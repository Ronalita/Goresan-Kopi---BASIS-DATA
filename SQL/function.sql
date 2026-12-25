DROP FUNCTION IF EXISTS FN_HitungTotalPesanan;
CREATE FUNCTION FN_HitungTotalPesanan(p_id_order INT)
RETURNS DECIMAL(10,2)
READS SQL DATA
RETURN (
  SELECT COALESCE(SUM(subtotal), 0)
  FROM order_details
  WHERE id_order = p_id_order
);

DROP FUNCTION IF EXISTS FN_HitungTotalPendapatanStaf;
CREATE FUNCTION FN_HitungTotalPendapatanStaf(p_id_cashier INT, p_date DATE)
RETURNS DECIMAL(12,2)
READS SQL DATA
RETURN (
  SELECT COALESCE(SUM(total_amount), 0)
  FROM orders
  WHERE id_cashier = p_id_cashier
    AND payment_status = 'Paid'
    AND order_date >= p_date
    AND order_date < p_date + INTERVAL 1 DAY
);
