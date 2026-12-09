USE mindmotion_db;

CREATE TABLE IF NOT EXISTS recommendations (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id BIGINT UNSIGNED NOT NULL,
  recommendation_text VARCHAR(1000) NOT NULL,
  source_type VARCHAR(50) NOT NULL,
  model_name VARCHAR(120) NULL,
  is_acknowledged BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  INDEX idx_recommendations_user_created (user_id, created_at),
  CONSTRAINT fk_recommendations_user_phase6 FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;
