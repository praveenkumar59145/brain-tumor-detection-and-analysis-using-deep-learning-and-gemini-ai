CREATE DATABASE IF NOT EXISTS brain_tumor_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE brain_tumor_db;

CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(120) NOT NULL,
  email VARCHAR(255) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role VARCHAR(20) NOT NULL DEFAULT 'user',
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_users_role (role)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS scans (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  original_filename VARCHAR(255) NOT NULL,
  stored_filename VARCHAR(80) NOT NULL UNIQUE,
  mime_type VARCHAR(30) NOT NULL,
  image_width INT NOT NULL,
  image_height INT NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_scans_user_id (user_id),
  INDEX ix_scans_created_at (created_at),
  CONSTRAINT fk_scans_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS analysis_reports (
  id INT AUTO_INCREMENT PRIMARY KEY,
  scan_id INT NOT NULL UNIQUE,
  tumor_detected VARCHAR(40) NOT NULL,
  possible_tumor_type VARCHAR(500) NOT NULL,
  observations TEXT NOT NULL,
  confidence_or_uncertainty TEXT NOT NULL,
  recommendation TEXT NOT NULL,
  disclaimer TEXT NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_analysis_reports_scan_id (scan_id),
  CONSTRAINT fk_analysis_reports_scan FOREIGN KEY (scan_id) REFERENCES scans(id) ON DELETE CASCADE
) ENGINE=InnoDB;
