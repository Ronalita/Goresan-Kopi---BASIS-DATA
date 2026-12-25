USE cafe_db;

CREATE TABLE menu (
    id_menu INT NOT NULL AUTO_INCREMENT,
    menu_name VARCHAR(100) NOT NULL UNIQUE,
    category ENUM('Beverage', 'Food', 'Dessert') NOT NULL,
    price DECIMAL(10, 2) NOT NULL 
        CHECK (price >= 0),
    daily_stock INT NOT NULL DEFAULT 0 
        CHECK (daily_stock >= 0) ,
    PRIMARY KEY (id_menu)
);

CREATE TABLE waiters (
    id_waiter INT NOT NULL AUTO_INCREMENT,
    waiters_name VARCHAR(100) NOT NULL,
    active_status ENUM('Active', 'Inactive') NOT NULL DEFAULT 'Active',
    PRIMARY KEY (id_waiter)
);

CREATE TABLE cashiers (
    id_cashier INT NOT NULL AUTO_INCREMENT,
    cashier_name VARCHAR(100) NOT NULL,
    active_status ENUM('Active', 'Inactive') NOT NULL DEFAULT 'Active',
    PRIMARY KEY (id_cashier)
); 

CREATE TABLE orders (
    id_order INT NOT NULL AUTO_INCREMENT,
    order_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    table_number INT NOT NULL 
        CHECK (table_number > 0),
    payment_status ENUM('Paid', 'Unpaid') NOT NULL DEFAULT 'Unpaid',
    total_amount DECIMAL(10, 2) NOT NULL DEFAULT 0.00 
        CHECK (total_amount >= 0),
    id_waiter INT NOT NULL,
    id_cashier INT DEFAULT NULL,
    PRIMARY KEY (id_order),
    CONSTRAINT chk_paid_cashier 
        CHECK (payment_status = 'Unpaid' OR id_cashier IS NOT NULL),
    FOREIGN KEY (id_waiter) REFERENCES waiters(id_waiter) 
        ON DELETE RESTRICT
        ON UPDATE RESTRICT,
    FOREIGN KEY (id_cashier) REFERENCES cashiers(id_cashier)
        ON DELETE RESTRICT
        ON UPDATE RESTRICT
);

CREATE TABLE order_details (
    id_detail INT NOT NULL AUTO_INCREMENT,
    id_order INT NOT NULL,
    id_menu INT NOT NULL,
    quantity INT NOT NULL 
        CHECK (quantity > 0),
    subtotal DECIMAL(10, 2) NOT NULL
        CHECK (subtotal >= 0),
    PRIMARY KEY (id_detail),
    CONSTRAINT uq_order_menu UNIQUE (id_order, id_menu),
    FOREIGN KEY (id_order) REFERENCES orders(id_order)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    FOREIGN KEY (id_menu) REFERENCES menu(id_menu)
        ON DELETE RESTRICT
        ON UPDATE CASCADE
);

CREATE TABLE waiter_telephone (
    id_waiter INT NOT NULL,
    sequence_number TINYINT NOT NULL 
        CHECK (sequence_number IN (1, 2)),
    phone_number VARCHAR(15) NOT NULL UNIQUE,
    PRIMARY KEY (id_waiter, sequence_number),
    FOREIGN KEY (id_waiter) REFERENCES waiters(id_waiter)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

CREATE TABLE cashier_telephone (
    id_cashier INT NOT NULL,
    sequence_number TINYINT NOT NULL 
        CHECK (sequence_number IN (1, 2)),
    phone_number VARCHAR(15) NOT NULL UNIQUE,
    PRIMARY KEY (id_cashier, sequence_number),
    FOREIGN KEY (id_cashier) REFERENCES cashiers(id_cashier)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

CREATE TABLE users (
    id_user INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    role ENUM('Admin', 'Cashier', 'Waiter') NOT NULL,
    id_waiter INT UNIQUE,
    id_cashier INT UNIQUE,
    FOREIGN KEY (id_waiter) REFERENCES waiters(id_waiter),
    FOREIGN KEY (id_cashier) REFERENCES cashiers(id_cashier),
    CHECK (
        (role = 'Admin'   AND id_waiter IS NULL     AND id_cashier IS NULL) OR
        (role = 'Waiter'  AND id_waiter IS NOT NULL AND id_cashier IS NULL) OR
        (role = 'Cashier' AND id_waiter IS NULL     AND id_cashier IS NOT NULL)
    )
);