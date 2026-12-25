INSERT INTO menu (menu_name, category, price, daily_stock) VALUES
('Iced Americano', 'Beverage', 22000.00, 30),
('Iced Tea', 'Beverage', 10000.00, 25),
('Matcha Latte', 'Beverage', 27000.00, 25),
('Spaghetti Bolognese', 'Food', 35000.00, 20),
('Chicken Fried Rice', 'Food', 25000.00, 15),
('Matcha Cheesecake', 'Dessert', 30000.00, 15),
('Chocolate Lava Cake', 'Dessert', 30000.00, 15),
('Salt Bread', 'Dessert', 23000.00, 20);

INSERT INTO waiters (waiters_name, active_status) VALUES
('Claude de Alger Obelia', 'Active'),
('Rezef Hill', 'Active'),
('Cayena Hill', 'Inactive'),
('Leticia Grey Halstead', 'Active'),
('Roxana Agriche', 'Active');

INSERT INTO cashiers (cashier_name, active_status) VALUES
('Regis Adrey Floyen', 'Active'),
('Charteris Kartazen', 'Active'),
('Raylin Shan Candmione', 'Inactive');

INSERT INTO orders (table_number, payment_status, total_amount, id_waiter, id_cashier) VALUES
(1, 'Paid', 45000.00, 1, 1),
(2, 'Paid', 57000.00, 4, 1),
(3, 'Paid', 35000.00, 2, 1),
(4, 'Unpaid', 97000.00, 2, NULL);
DESCRIBE waiter_telephone;
INSERT INTO order_details (id_order, id_menu, quantity, subtotal) VALUES
(1, 2, 1, 10000.00),
(1, 4, 1, 35000.00),
(2, 6, 1, 30000.00),
(2, 3, 1, 27000.00),
(3, 4, 1, 35000.00),
(4, 8, 1, 23000.00),
(4, 1, 2, 44000.00),
(4, 7, 1, 30000.00);

INSERT INTO waiter_telephone (id_waiter, sequence_number, phone_number) VALUES
(1, 1, '08123456789'),
(1, 2, '08122233321'),
(2, 1, '08512343210'),
(3, 1, '089789678567'),
(4, 1, '082123321123'),
(4, 2, '081111222333'),
(5, 1, '087908000888');

INSERT INTO cashier_telephone (id_cashier, sequence_number, phone_number) VALUES
(1, 1, '08571234999'),
(2, 1, '0819998881111'),
(3, 1, '08911111444');

INSERT INTO users (username, password, role) VALUES 
('admin', 'admin123', 'Admin');
INSERT INTO users (username, password, role, id_waiter) VALUES
('waiter1', 'waiter123', 'Waiter', 1),
('waiter2', 'waiter234', 'Waiter', 2),
('waiter3', 'waiter345', 'Waiter', 3),
('waiter4', 'waiter456', 'Waiter', 4),
('waiter5', 'waiter567', 'Waiter', 5);
INSERT INTO users (username, password, role, id_cashier) VALUES
('cashier1', 'cashier123', 'Cashier', 1),
('cashier2', 'cashier234', 'Cashier', 2),
('cashier3', 'cashier345', 'Cashier', 3);