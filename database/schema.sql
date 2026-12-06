-- ========================================================
-- QueueFlow: Smart Queue and Token Management System
-- MySQL Database Schema
-- B.Tech CSE Innovation Lab Project
-- ========================================================

CREATE DATABASE IF NOT EXISTS queueflow_db
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

USE queueflow_db;

-- 1. Admins Table
CREATE TABLE IF NOT EXISTS admins (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 2. Customers Table
CREATE TABLE IF NOT EXISTS customers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    phone VARCHAR(20) NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 3. Service Categories Table
CREATE TABLE IF NOT EXISTS service_categories (
    id INT AUTO_INCREMENT PRIMARY KEY,
    category_code VARCHAR(10) NOT NULL UNIQUE,
    category_name VARCHAR(100) NOT NULL,
    description TEXT NULL,
    avg_service_time_mins INT DEFAULT 5,
    is_active TINYINT(1) DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 4. Service Counters Table
CREATE TABLE IF NOT EXISTS service_counters (
    id INT AUTO_INCREMENT PRIMARY KEY,
    counter_name VARCHAR(50) NOT NULL,
    service_category_id INT NULL,
    is_active TINYINT(1) DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_counter_category FOREIGN KEY (service_category_id) 
        REFERENCES service_categories(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- 5. Tokens Table
CREATE TABLE IF NOT EXISTS tokens (
    id INT AUTO_INCREMENT PRIMARY KEY,
    token_number VARCHAR(20) NOT NULL,
    customer_id INT NOT NULL,
    service_category_id INT NOT NULL,
    counter_id INT NULL,
    status ENUM('waiting', 'serving', 'completed', 'skipped', 'cancelled') DEFAULT 'waiting',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    called_at DATETIME NULL,
    completed_at DATETIME NULL,
    INDEX idx_token_status (status),
    INDEX idx_token_created (created_at),
    CONSTRAINT fk_token_customer FOREIGN KEY (customer_id) 
        REFERENCES customers(id) ON DELETE CASCADE,
    CONSTRAINT fk_token_category FOREIGN KEY (service_category_id) 
        REFERENCES service_categories(id) ON DELETE CASCADE,
    CONSTRAINT fk_token_counter FOREIGN KEY (counter_id) 
        REFERENCES service_counters(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- 6. Queue History Table
CREATE TABLE IF NOT EXISTS queue_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    token_id INT NOT NULL,
    action VARCHAR(50) NOT NULL,
    action_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    performed_by VARCHAR(50) DEFAULT 'System',
    description VARCHAR(255) NULL,
    INDEX idx_history_token (token_id),
    INDEX idx_history_time (action_time),
    CONSTRAINT fk_history_token FOREIGN KEY (token_id) 
        REFERENCES tokens(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ========================================================
-- Sample Initial Data for Immediate Demonstration
-- ========================================================

-- Insert Default Admin (Password: admin123, hashed with werkzeug scrypt)
-- Note: Python seed.py creates this automatically using current hash method.
INSERT INTO admins (username, password_hash, full_name) 
VALUES ('admin', 'scrypt:32768:8:1$KqJp2w$f57d60ff3ebbb41fa83efad44a047da3a69a473a2416c14ae2dcbda2c2a967733abec4b4914d7ea56a064cba3fb1ee5f6631ad18b7fb6a1ad616db619db7c374', 'System Administrator')
ON DUPLICATE KEY UPDATE full_name=VALUES(full_name);

-- Insert Default Service Categories
INSERT INTO service_categories (category_code, category_name, description, avg_service_time_mins, is_active) VALUES
('GEN', 'General Enquiry', 'General student & visitor questions, information desk, and campus navigation', 4, 1),
('FEE', 'Fee Payment & Accounts', 'Tuition fees, scholarship queries, dues clearance, and receipt collection', 6, 1),
('DOC', 'Document Verification', 'Degree certificates, transcripts, migration letters, and ID cards', 8, 1),
('SUP', 'Student Support & Counseling', 'Academic guidance, exam grievance, and student welfare services', 10, 1),
('CAN', 'Canteen Express Counter', 'Meal coupons, bulk canteen tokens, and special snacks orders', 3, 1)
ON DUPLICATE KEY UPDATE category_name=VALUES(category_name);

-- Insert Service Counters
INSERT INTO service_counters (counter_name, service_category_id, is_active) VALUES
('Counter 1 - General Help', 1, 1),
('Counter 2 - Accounts & Fees', 2, 1),
('Counter 3 - Verification Desk', 3, 1),
('Counter 4 - Student Affairs', 4, 1),
('Counter 5 - Canteen Token Desk', 5, 1);

