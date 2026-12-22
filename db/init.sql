-- Testler için ayrı veritabanı (test belgesindeki "MySQL test veritabanı")
CREATE DATABASE IF NOT EXISTS muadil_test CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
GRANT ALL PRIVILEGES ON muadil_test.* TO 'muadil'@'%';
FLUSH PRIVILEGES;
