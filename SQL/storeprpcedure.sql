CREATE PROCEDURE SP_BuatPesanan(
  IN p_table_number INT, IN p_id_waiter INT, OUT p_id_order INT)
BEGIN
  DECLARE v_status VARCHAR(20);
  DECLARE v_active INT;
  DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;

  IF p_table_number IS NULL OR p_table_number <= 0 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Nomor meja harus lebih dari 0';
  END IF;
  START TRANSACTION;
  SELECT active_status INTO v_status FROM waiters WHERE id_waiter = p_id_waiter;
  IF v_status IS NULL THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Waiter tidak ditemukan';
  ELSEIF v_status <> 'Active' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Waiter tidak aktif';
  END IF;
  SELECT COUNT(*) INTO v_active FROM orders
  WHERE table_number = p_table_number AND payment_status = 'Unpaid' FOR UPDATE;
  IF v_active > 0 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Meja masih terisi';
  END IF;
  INSERT INTO orders (table_number, id_waiter) VALUES (p_table_number, p_id_waiter);
  SET p_id_order = LAST_INSERT_ID();
  COMMIT;
END;

CREATE PROCEDURE SP_TambahItemPesanan(
  IN p_id_order INT, IN p_id_menu INT, IN p_quantity INT)
BEGIN
  DECLARE v_status VARCHAR(20);
  DECLARE v_price DECIMAL(10,2);
  DECLARE v_stock INT;
  DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;

  IF p_quantity IS NULL OR p_quantity <= 0 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Jumlah beli harus lebih dari 0';
  END IF;
  START TRANSACTION;
  SELECT payment_status INTO v_status FROM orders WHERE id_order = p_id_order FOR UPDATE;
  IF v_status IS NULL THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Pesanan tidak ditemukan';
  ELSEIF v_status = 'Paid' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Pesanan sudah lunas';
  END IF;
  SELECT price, daily_stock INTO v_price, v_stock FROM menu WHERE id_menu = p_id_menu FOR UPDATE;
  IF v_price IS NULL THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Menu tidak ditemukan';
  ELSEIF v_stock < p_quantity THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Stok menu tidak mencukupi';
  END IF;
  IF EXISTS (SELECT 1 FROM order_details WHERE id_order = p_id_order AND id_menu = p_id_menu) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Menu sudah ada pada pesanan, ubah jumlahnya';
  END IF;
  INSERT INTO order_details (id_order, id_menu, quantity, subtotal)
  VALUES (p_id_order, p_id_menu, p_quantity, p_quantity * v_price);
  COMMIT;
END;

CREATE PROCEDURE SP_UbahJumlahItem(IN p_id_detail INT, IN p_new_quantity INT)
BEGIN
  DECLARE v_id_order, v_id_menu, v_old_quantity, v_stock INT;
  DECLARE v_subtotal DECIMAL(10,2);
  DECLARE v_status VARCHAR(20);
  DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;

  IF p_new_quantity IS NULL OR p_new_quantity <= 0 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Jumlah baru harus lebih dari 0';
  END IF;
  START TRANSACTION;
  SELECT id_order, id_menu, quantity, subtotal
    INTO v_id_order, v_id_menu, v_old_quantity, v_subtotal
  FROM order_details WHERE id_detail = p_id_detail FOR UPDATE;
  IF v_id_order IS NULL THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Item pesanan tidak ditemukan';
  END IF;
  SELECT payment_status INTO v_status FROM orders WHERE id_order = v_id_order FOR UPDATE;
  IF v_status = 'Paid' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Pesanan sudah lunas, item tidak dapat diubah';
  END IF;
  SELECT daily_stock INTO v_stock FROM menu WHERE id_menu = v_id_menu FOR UPDATE;
  IF p_new_quantity - v_old_quantity > v_stock THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Stok menu tidak mencukupi';
  END IF;
  UPDATE order_details
  SET quantity = p_new_quantity,
      subtotal = p_new_quantity * (v_subtotal / v_old_quantity)
  WHERE id_detail = p_id_detail;
  COMMIT;
END;

CREATE PROCEDURE SP_BatalkanItemPesanan(IN p_id_detail INT)
BEGIN
  DECLARE v_id_order INT;
  DECLARE v_status VARCHAR(20);
  DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;

  START TRANSACTION;
  SELECT id_order INTO v_id_order FROM order_details WHERE id_detail = p_id_detail FOR UPDATE;
  IF v_id_order IS NULL THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Item pesanan tidak ditemukan';
  END IF;
  SELECT payment_status INTO v_status FROM orders WHERE id_order = v_id_order FOR UPDATE;
  IF v_status = 'Paid' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Pesanan sudah lunas, item tidak dapat dibatalkan';
  END IF;
  DELETE FROM order_details WHERE id_detail = p_id_detail;
  COMMIT;
END;

CREATE PROCEDURE SP_BayarPesanan(
  IN p_id_order INT, IN p_id_cashier INT, OUT p_total_amount DECIMAL(10,2))
BEGIN
  DECLARE v_status, v_cashier_status VARCHAR(20);
  DECLARE v_total DECIMAL(10,2);
  DECLARE v_items INT;
  DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;

  START TRANSACTION;
  SELECT payment_status, total_amount INTO v_status, v_total
  FROM orders WHERE id_order = p_id_order FOR UPDATE;
  IF v_status IS NULL THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Pesanan tidak ditemukan';
  ELSEIF v_status = 'Paid' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Pesanan sudah lunas';
  END IF;
  SELECT COUNT(*) INTO v_items FROM order_details WHERE id_order = p_id_order;
  IF v_items = 0 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Pesanan belum memiliki item';
  END IF;
  SELECT active_status INTO v_cashier_status FROM cashiers WHERE id_cashier = p_id_cashier;
  IF v_cashier_status IS NULL THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Kasir tidak ditemukan';
  ELSEIF v_cashier_status <> 'Active' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Kasir tidak aktif';
  END IF;
  UPDATE orders SET payment_status = 'Paid', id_cashier = p_id_cashier
  WHERE id_order = p_id_order;
  SET p_total_amount = v_total;
  COMMIT;
END;

CREATE PROCEDURE SP_TambahStokMenu(IN p_id_menu INT, IN p_amount INT)
BEGIN
  IF p_amount IS NULL OR p_amount <= 0 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Jumlah tambah stok harus lebih dari 0';
  END IF;
  UPDATE menu SET daily_stock = daily_stock + p_amount WHERE id_menu = p_id_menu;
  IF ROW_COUNT() = 0 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Menu tidak ditemukan';
  END IF;
END;

SHOW CREATE PROCEDURE SP_BayarPesanan;