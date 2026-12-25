-- =====================================================================
-- ĐỀ TÀI STIN2302_40: THIẾT KẾ WEBSITE GIỚI THIỆU VIỆC LÀM VÀ THỰC TẬP NGÀNH CNTT
-- Kịch bản CSDL chuẩn MySQL / MariaDB (9 bảng chuẩn hóa 3NF)
-- =====================================================================

CREATE DATABASE IF NOT EXISTS it_career_center
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE it_career_center;

-- 1. Bảng Người dùng & Phân quyền (users)
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    phone VARCHAR(20),
    role ENUM('candidate', 'employer', 'admin') NOT NULL DEFAULT 'candidate',
    status ENUM('active', 'locked') NOT NULL DEFAULT 'active',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 2. Bảng Hồ sơ Ứng viên / Sinh viên CNTT (candidate_profiles)
CREATE TABLE candidate_profiles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    university VARCHAR(200),
    major VARCHAR(150),
    student_code VARCHAR(30),
    gpa DECIMAL(3,2),
    graduation_year INT,
    skills TEXT,
    github_url VARCHAR(255),
    address VARCHAR(255),
    bio TEXT,
    projects TEXT,
    default_cv VARCHAR(255),
    CONSTRAINT fk_profile_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 3. Bảng Doanh nghiệp / Nhà tuyển dụng (companies)
CREATE TABLE companies (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    company_name VARCHAR(200) NOT NULL,
    tax_code VARCHAR(30),
    logo_text VARCHAR(10),
    logo_color VARCHAR(20) DEFAULT '#00b14f',
    cover_image VARCHAR(255) DEFAULT 'company_office_tech.jpg',
    industry VARCHAR(150) DEFAULT 'Công nghệ thông tin & Phần mềm',
    company_size VARCHAR(50) DEFAULT '50 - 200 nhân sự',
    website VARCHAR(255),
    city VARCHAR(100),
    address VARCHAR(255),
    description TEXT,
    is_verified TINYINT(1) NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_company_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 4. Bảng Danh mục Chuyên ngành CNTT (categories)
CREATE TABLE categories (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    slug VARCHAR(120) NOT NULL UNIQUE,
    icon VARCHAR(50) DEFAULT '💻'
) ENGINE=InnoDB;

-- 5. Bảng Tin Tuyển dụng Việc làm & Thực tập (jobs)
CREATE TABLE jobs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    company_id INT NOT NULL,
    category_id INT NOT NULL,
    title VARCHAR(220) NOT NULL,
    job_type ENUM('internship', 'fresher', 'fulltime', 'parttime') NOT NULL DEFAULT 'fulltime',
    level VARCHAR(80) DEFAULT 'Sinh viên / Thực tập',
    work_mode VARCHAR(60) DEFAULT 'Tại văn phòng',
    location_city VARCHAR(100) NOT NULL,
    work_address VARCHAR(255),
    salary_min DECIMAL(10,2) DEFAULT 0,
    salary_max DECIMAL(10,2) DEFAULT 0,
    salary_label VARCHAR(100) NOT NULL,
    vacancies INT NOT NULL DEFAULT 1,
    experience_req VARCHAR(100) DEFAULT 'Không yêu cầu kinh nghiệm',
    skills_tags VARCHAR(255),
    description TEXT NOT NULL,
    requirements TEXT NOT NULL,
    benefits TEXT NOT NULL,
    deadline DATE NOT NULL,
    is_urgent TINYINT(1) NOT NULL DEFAULT 0,
    views_count INT NOT NULL DEFAULT 0,
    status ENUM('approved', 'pending', 'closed', 'rejected') NOT NULL DEFAULT 'approved',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_job_company FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE,
    CONSTRAINT fk_job_category FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE RESTRICT,
    INDEX idx_jobs_search (location_city, job_type, status),
    INDEX idx_jobs_salary (salary_min, salary_max)
) ENGINE=InnoDB;

-- 6. Bảng Hồ sơ Ứng tuyển (applications)
CREATE TABLE applications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    job_id INT NOT NULL,
    candidate_id INT NOT NULL,
    cv_file VARCHAR(255),
    cover_letter TEXT,
    available_date VARCHAR(100),
    status ENUM('pending', 'reviewing', 'interview', 'accepted', 'rejected') NOT NULL DEFAULT 'pending',
    employer_note TEXT,
    applied_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_app_job FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
    CONSTRAINT fk_app_candidate FOREIGN KEY (candidate_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY uq_job_candidate (job_id, candidate_id)
) ENGINE=InnoDB;

-- 7. Bảng Lưu tin việc làm yêu thích (saved_jobs)
CREATE TABLE saved_jobs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    job_id INT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_saved_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_saved_job FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
    UNIQUE KEY uq_saved_user_job (user_id, job_id)
) ENGINE=InnoDB;

-- 8. Bảng Thông báo Hệ thống (notifications)
CREATE TABLE notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    title VARCHAR(180) NOT NULL,
    message TEXT NOT NULL,
    link VARCHAR(255) DEFAULT '/',
    is_read TINYINT(1) NOT NULL DEFAULT 0,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_notif_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_notif_user_read (user_id, is_read)
) ENGINE=InnoDB;

-- 9. Bảng Tin tức & Cẩm nang Nghề nghiệp CNTT (articles)
CREATE TABLE articles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(240) NOT NULL,
    slug VARCHAR(200) NOT NULL UNIQUE,
    category VARCHAR(80) NOT NULL,
    summary TEXT NOT NULL,
    content TEXT NOT NULL,
    cover_image VARCHAR(255) NOT NULL,
    source_ref VARCHAR(150) DEFAULT 'DTHU IT Career',
    views_count INT NOT NULL DEFAULT 0,
    published_at DATE NOT NULL
) ENGINE=InnoDB;
