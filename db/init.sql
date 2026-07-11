-- ============================================================
-- Eat Where? — Database schema (Report 1 §9.4)
-- Runs once on first container init via /docker-entrypoint-initdb.d.
-- The MySQL entrypoint applies this within the MYSQL_DATABASE (eatwhere).
-- ============================================================

SET NAMES utf8mb4;
SET time_zone = '+00:00';

-- ---- users (authentication, authorization, RBAC) ----
CREATE TABLE IF NOT EXISTS users (
    user_id     INT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(255) NOT NULL,
    email       VARCHAR(255) NOT NULL UNIQUE,
    password    VARCHAR(255) NOT NULL,                       -- bcrypt hash (SR-01)
    role        ENUM('reviewer', 'merchant', 'administrator') NOT NULL DEFAULT 'reviewer',
    bio         TEXT,
    status      ENUM('active', 'pending', 'hidden', 'deactivated') NOT NULL DEFAULT 'pending',
    created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---- restaurants (owned by merchants) ----
CREATE TABLE IF NOT EXISTS restaurants (
    restaurant_id   INT AUTO_INCREMENT PRIMARY KEY,
    merchant_id     INT NOT NULL,
    restaurant_name VARCHAR(255) NOT NULL,
    cuisine_type    VARCHAR(100),
    location        VARCHAR(255),
    latitude        DECIMAL(10,7) DEFAULT NULL,
    longitude       DECIMAL(10,7) DEFAULT NULL,
    description     TEXT,
    status          ENUM('active', 'hidden', 'closed') NOT NULL DEFAULT 'active',
    created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_restaurant_merchant
        FOREIGN KEY (merchant_id) REFERENCES users (user_id) ON DELETE CASCADE,
    INDEX idx_restaurant_merchant (merchant_id),
    INDEX idx_restaurant_cuisine (cuisine_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---- reviews (written by reviewers, moderated by admins) ----
CREATE TABLE IF NOT EXISTS reviews (
    review_id     INT AUTO_INCREMENT PRIMARY KEY,
    user_id       INT NOT NULL,
    restaurant_id INT NOT NULL,
    rating        TINYINT NOT NULL,
    review_text   TEXT,
    status        ENUM('published', 'hidden', 'flagged') NOT NULL DEFAULT 'published',
    created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_review_user
        FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE,
    CONSTRAINT fk_review_restaurant
        FOREIGN KEY (restaurant_id) REFERENCES restaurants (restaurant_id) ON DELETE CASCADE,
    CONSTRAINT chk_review_rating CHECK (rating BETWEEN 1 AND 5),  -- input integrity (SR-04)
    INDEX idx_review_restaurant (restaurant_id),
    INDEX idx_review_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---- reports (content moderation queue) ----
CREATE TABLE IF NOT EXISTS reports (
    report_id   INT AUTO_INCREMENT PRIMARY KEY,
    reporter_id INT NOT NULL,
    target_type ENUM('review', 'restaurant') NOT NULL,
    target_id   INT NOT NULL,
    reason      VARCHAR(255) NOT NULL,
    details     TEXT,
    status      ENUM('open', 'reviewed', 'dismissed') NOT NULL DEFAULT 'open',
    created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_report_reporter
        FOREIGN KEY (reporter_id) REFERENCES users (user_id) ON DELETE CASCADE,
    INDEX idx_report_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---- audit_log (privileged / security-sensitive actions, SR-11) ----
CREATE TABLE IF NOT EXISTS audit_log (
    audit_id    INT AUTO_INCREMENT PRIMARY KEY,
    user_id     INT,
    action      VARCHAR(100) NOT NULL,
    target_type VARCHAR(50),
    target_id   INT,
    ip_address  VARCHAR(45),
    user_agent  VARCHAR(255),
    timestamp   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_audit_user
        FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE SET NULL,
    INDEX idx_audit_user (user_id),
    INDEX idx_audit_action (action)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ============================================================
-- Least-privilege application DB user (§8.3 data layer).
-- The compose-created MYSQL_USER gets ALL privileges by default;
-- we strip that down to DML only — the app can never run DDL
-- (CREATE/DROP/ALTER) or admin operations.
-- ============================================================
REVOKE ALL PRIVILEGES, GRANT OPTION FROM 'eatwhere_app'@'%';
GRANT SELECT, INSERT, UPDATE, DELETE ON eatwhere.* TO 'eatwhere_app'@'%';
FLUSH PRIVILEGES;
