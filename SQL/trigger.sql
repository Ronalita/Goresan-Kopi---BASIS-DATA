CREATE TRIGGER TR_Detail_AfterInsert AFTER INSERT ON order_details
FOR EACH ROW
UPDATE menu SET daily_stock = daily_stock - NEW.quantity
WHERE id_menu = NEW.id_menu;

CREATE TRIGGER TR_Detail_AfterInsert_Total AFTER INSERT ON order_details
FOR EACH ROW
UPDATE orders SET total_amount = total_amount + NEW.subtotal
WHERE id_order = NEW.id_order;

CREATE TRIGGER TR_Detail_AfterUpdate AFTER UPDATE ON order_details
FOR EACH ROW
UPDATE menu
SET daily_stock = daily_stock
    + IF(id_menu = OLD.id_menu, OLD.quantity, 0)
    - IF(id_menu = NEW.id_menu, NEW.quantity, 0)
WHERE id_menu IN (OLD.id_menu, NEW.id_menu);

CREATE TRIGGER TR_Detail_AfterUpdate_Total AFTER UPDATE ON order_details
FOR EACH ROW
UPDATE orders SET total_amount = FN_HitungTotalPesanan(id_order)
WHERE id_order IN (OLD.id_order, NEW.id_order);

CREATE TRIGGER TR_Detail_AfterDelete AFTER DELETE ON order_details
FOR EACH ROW
UPDATE menu SET daily_stock = daily_stock + OLD.quantity
WHERE id_menu = OLD.id_menu;

CREATE TRIGGER TR_Detail_AfterDelete_Total AFTER DELETE ON order_details
FOR EACH ROW
UPDATE orders SET total_amount = FN_HitungTotalPesanan(OLD.id_order)
WHERE id_order = OLD.id_order;

CREATE TRIGGER TR_Order_BeforeDelete BEFORE DELETE ON orders
FOR EACH ROW
UPDATE menu m
JOIN order_details d ON d.id_menu = m.id_menu
SET m.daily_stock = m.daily_stock + d.quantity
WHERE d.id_order = OLD.id_order AND OLD.payment_status = 'Unpaid';
