CREATE DATABASE IF NOT EXISTS labtrack
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;
USE labtrack;

CREATE TABLE IF NOT EXISTS laboratories (
    lab_id INT AUTO_INCREMENT PRIMARY KEY,
    lab_name VARCHAR(50) NOT NULL UNIQUE,
    location VARCHAR(100) NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS categories (
    category_id INT AUTO_INCREMENT PRIMARY KEY,
    category_name VARCHAR(50) NOT NULL UNIQUE,
    asset_type ENUM('Computer', 'Peripheral', 'Gadget') NOT NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS suppliers (
    supplier_id INT AUTO_INCREMENT PRIMARY KEY,
    supplier_name VARCHAR(100) NOT NULL,
    contact_no VARCHAR(20) NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS assets (
    asset_id INT AUTO_INCREMENT PRIMARY KEY,
    asset_tag VARCHAR(30) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    brand VARCHAR(50) NULL,
    model VARCHAR(50) NULL,
    serial_no VARCHAR(60) NULL UNIQUE,
    category_id INT NOT NULL,
    lab_id INT NOT NULL,
    supplier_id INT NULL,
    purchase_cost DECIMAL(10,2) NULL,
    date_acquired DATE NULL,
    warranty_expiry DATE NULL,
    condition_status ENUM('Good', 'Fair', 'Poor', 'Defective') NOT NULL DEFAULT 'Good',
    status ENUM('Active', 'Under Repair', 'Retired', 'Missing') NOT NULL DEFAULT 'Active',
    CONSTRAINT fk_assets_category
        FOREIGN KEY (category_id) REFERENCES categories(category_id),
    CONSTRAINT fk_assets_laboratory
        FOREIGN KEY (lab_id) REFERENCES laboratories(lab_id),
    CONSTRAINT fk_assets_supplier
        FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS issue_reports (
    issue_id INT AUTO_INCREMENT PRIMARY KEY,
    asset_id INT NOT NULL,
    reported_by VARCHAR(100) NOT NULL,
    description VARCHAR(300) NOT NULL,
    date_reported DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status ENUM('Open', 'In Progress', 'Resolved') NOT NULL DEFAULT 'Open',
    CONSTRAINT fk_issue_reports_asset
        FOREIGN KEY (asset_id) REFERENCES assets(asset_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS maintenance_logs (
    log_id INT AUTO_INCREMENT PRIMARY KEY,
    asset_id INT NOT NULL,
    issue_id INT NULL,
    performed_by VARCHAR(100) NOT NULL,
    maintenance_type ENUM('Setup', 'Preventive', 'Repair', 'Upgrade') NOT NULL,
    description VARCHAR(300) NULL,
    cost DECIMAL(10,2) DEFAULT 0.00,
    date_done DATE NOT NULL,
    CONSTRAINT fk_maintenance_logs_asset
        FOREIGN KEY (asset_id) REFERENCES assets(asset_id),
    CONSTRAINT fk_maintenance_logs_issue
        FOREIGN KEY (issue_id) REFERENCES issue_reports(issue_id)
) ENGINE=InnoDB;
