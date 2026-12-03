CREATE DATABASE IF NOT EXISTS nepal_ride
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE nepal_ride;

CREATE TABLE IF NOT EXISTS users (
    id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    username VARCHAR(191) COLLATE utf8mb4_unicode_ci NOT NULL,
    password_hash CHAR(64) NOT NULL,
    salt CHAR(32) NOT NULL,
    role ENUM('customer', 'driver', 'administrator') NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY users_username_unique (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS customers (
    user_id INT UNSIGNED NOT NULL,
    name VARCHAR(255) NOT NULL,
    address TEXT NOT NULL,
    phone VARCHAR(50) NOT NULL,
    email VARCHAR(254) NOT NULL,
    PRIMARY KEY (user_id),
    CONSTRAINT customers_user_fk
        FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS drivers (
    user_id INT UNSIGNED NOT NULL,
    name VARCHAR(255) NOT NULL,
    phone VARCHAR(50) NOT NULL,
    PRIMARY KEY (user_id),
    CONSTRAINT drivers_user_fk
        FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS bookings (
    id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    customer_id INT UNSIGNED NOT NULL,
    assigned_driver_id INT UNSIGNED NULL,
    pickup TEXT NOT NULL,
    dropoff TEXT NOT NULL,
    booking_date CHAR(10) NOT NULL,
    booking_time CHAR(5) NOT NULL,
    status ENUM('booked', 'cancelled') NOT NULL DEFAULT 'booked',
    PRIMARY KEY (id),
    KEY bookings_customer_idx (customer_id),
    KEY bookings_driver_idx (assigned_driver_id, booking_date, booking_time),
    CONSTRAINT bookings_customer_fk
        FOREIGN KEY (customer_id) REFERENCES customers (user_id),
    CONSTRAINT bookings_driver_fk
        FOREIGN KEY (assigned_driver_id) REFERENCES drivers (user_id)
        ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

