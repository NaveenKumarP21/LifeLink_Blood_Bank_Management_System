-- LifeLink - Blood Bank Management System
-- MariaDB / MySQL Compatible Schema for XAMPP & Docker

CREATE DATABASE IF NOT EXISTS lifelink_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE lifelink_db;

CREATE TABLE IF NOT EXISTS admins (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(180) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(180) NOT NULL UNIQUE,
    phone VARCHAR(20) NOT NULL,
    blood_group ENUM('A+','A-','B+','B-','AB+','AB-','O+','O-') NULL,
    location VARCHAR(150) NULL,
    password_hash VARCHAR(255) NOT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS donor_registrations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    full_name VARCHAR(120) NOT NULL,
    age INT NOT NULL,
    gender VARCHAR(20) NULL,
    blood_group ENUM('A+','A-','B+','B-','AB+','AB-','O+','O-') NOT NULL,
    phone VARCHAR(20) NOT NULL,
    email VARCHAR(180) NOT NULL,
    location VARCHAR(150) NOT NULL,
    availability VARCHAR(120) NOT NULL,
    is_willing TINYINT(1) NOT NULL DEFAULT 1,
    additional_info TEXT NULL,
    status ENUM(
        'Pending Verification',
        'Verified',
        'Matched',
        'Donation Scheduled',
        'Completed',
        'Rejected'
    ) NOT NULL DEFAULT 'Pending Verification',
    rejection_reason TEXT NULL,
    verified_by_admin_id INT NULL,
    verified_at DATETIME NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_donor_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_donor_admin FOREIGN KEY (verified_by_admin_id) REFERENCES admins(id) ON DELETE SET NULL,
    INDEX idx_donor_blood_group (blood_group),
    INDEX idx_donor_status (status)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS blood_requests (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    patient_name VARCHAR(120) NOT NULL,
    required_blood_group ENUM('A+','A-','B+','B-','AB+','AB-','O+','O-') NOT NULL,
    required_units INT NOT NULL,
    hospital_name VARCHAR(180) NOT NULL,
    hospital_location VARCHAR(150) NOT NULL,
    contact_number VARCHAR(20) NOT NULL,
    required_date DATE NOT NULL,
    reason TEXT NOT NULL,
    status ENUM(
        'Pending',
        'Under Review',
        'Donor Matched',
        'Approved',
        'Rejected',
        'Fulfilled'
    ) NOT NULL DEFAULT 'Pending',
    rejection_reason TEXT NULL,
    reviewed_by_admin_id INT NULL,
    reviewed_at DATETIME NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_request_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_request_admin FOREIGN KEY (reviewed_by_admin_id) REFERENCES admins(id) ON DELETE SET NULL,
    INDEX idx_request_blood_group (required_blood_group),
    INDEX idx_request_status (status)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS donor_matches (
    id INT AUTO_INCREMENT PRIMARY KEY,
    blood_request_id INT NOT NULL,
    donor_registration_id INT NOT NULL,
    matched_by_admin_id INT NULL,
    donor_consented TINYINT(1) NOT NULL DEFAULT 0,
    consent_updated_at DATETIME NULL,
    status ENUM('Pending Consent','Approved','Rejected','Completed') NOT NULL DEFAULT 'Pending Consent',
    admin_notes TEXT NULL,
    rejection_reason TEXT NULL,
    approved_at DATETIME NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT uq_request_donor UNIQUE (blood_request_id, donor_registration_id),
    CONSTRAINT fk_match_request FOREIGN KEY (blood_request_id) REFERENCES blood_requests(id) ON DELETE CASCADE,
    CONSTRAINT fk_match_donor FOREIGN KEY (donor_registration_id) REFERENCES donor_registrations(id) ON DELETE CASCADE,
    CONSTRAINT fk_match_admin FOREIGN KEY (matched_by_admin_id) REFERENCES admins(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS blood_inventory (
    id INT AUTO_INCREMENT PRIMARY KEY,
    blood_group ENUM('A+','A-','B+','B-','AB+','AB-','O+','O-') NOT NULL UNIQUE,
    units_available INT NOT NULL DEFAULT 0,
    last_updated_by_admin_id INT NULL,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_inventory_admin FOREIGN KEY (last_updated_by_admin_id) REFERENCES admins(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS donation_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    donor_registration_id INT NOT NULL,
    user_id INT NOT NULL,
    blood_request_id INT NULL,
    blood_group ENUM('A+','A-','B+','B-','AB+','AB-','O+','O-') NOT NULL,
    units_donated INT NOT NULL DEFAULT 1,
    donation_date DATE NOT NULL,
    center_name VARCHAR(180) NOT NULL,
    notes TEXT NULL,
    verified_by_admin_id INT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_history_donor FOREIGN KEY (donor_registration_id) REFERENCES donor_registrations(id) ON DELETE CASCADE,
    CONSTRAINT fk_history_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_history_request FOREIGN KEY (blood_request_id) REFERENCES blood_requests(id) ON DELETE SET NULL,
    CONSTRAINT fk_history_admin FOREIGN KEY (verified_by_admin_id) REFERENCES admins(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS inventory_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    blood_group ENUM('A+','A-','B+','B-','AB+','AB-','O+','O-') NOT NULL,
    change_type ENUM('Addition','Deduction','Adjustment') NOT NULL,
    units_changed INT NOT NULL,
    units_after INT NOT NULL,
    reference_note VARCHAR(255) NOT NULL,
    admin_id INT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_inv_hist_admin FOREIGN KEY (admin_id) REFERENCES admins(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    title VARCHAR(150) NOT NULL,
    message TEXT NOT NULL,
    category VARCHAR(50) NOT NULL DEFAULT 'info',
    is_read TINYINT(1) NOT NULL DEFAULT 0,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_notification_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_notification_user_read (user_id, is_read)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS contact_messages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(180) NOT NULL,
    subject VARCHAR(180) NOT NULL,
    message TEXT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- Seed all 8 standard blood groups into blood_inventory
INSERT IGNORE INTO blood_inventory (blood_group, units_available) VALUES
    ('A+', 0),
    ('A-', 0),
    ('B+', 0),
    ('B-', 0),
    ('AB+', 0),
    ('AB-', 0),
    ('O+', 0),
    ('O-', 0);
