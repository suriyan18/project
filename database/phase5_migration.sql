USE mindmotion_db;

ALTER TABLE activities
  ADD COLUMN IF NOT EXISTS activity_date DATE NULL AFTER activity_type,
  ADD COLUMN IF NOT EXISTS distance_km DECIMAL(7,2) NULL AFTER duration_minutes,
  ADD COLUMN IF NOT EXISTS calories SMALLINT UNSIGNED NULL AFTER distance_km,
  ADD COLUMN IF NOT EXISTS pace_minutes_per_km DECIMAL(6,2) NULL AFTER calories,
  ADD COLUMN IF NOT EXISTS sport_context VARCHAR(50) NULL AFTER pace_minutes_per_km;

UPDATE activities
SET activity_date = COALESCE(activity_date, DATE(started_at))
WHERE activity_date IS NULL;

ALTER TABLE activities
  MODIFY activity_date DATE NOT NULL,
  MODIFY duration_minutes SMALLINT UNSIGNED NOT NULL;

CREATE TABLE IF NOT EXISTS cricket_profiles (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id BIGINT UNSIGNED NOT NULL,
  role VARCHAR(20) NOT NULL,
  batting_style VARCHAR(80) NULL,
  bowling_style VARCHAR(80) NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_cricket_profile_user (user_id),
  CONSTRAINT fk_cricket_profile_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS cricket_matches (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id BIGINT UNSIGNED NOT NULL,
  match_date DATE NOT NULL,
  opponent VARCHAR(150) NOT NULL,
  format VARCHAR(20) NOT NULL DEFAULT 'Other',
  runs SMALLINT UNSIGNED NULL,
  balls SMALLINT UNSIGNED NULL,
  fours SMALLINT UNSIGNED NULL,
  sixes SMALLINT UNSIGNED NULL,
  overs DECIMAL(5,1) NULL,
  runs_conceded SMALLINT UNSIGNED NULL,
  wickets TINYINT UNSIGNED NULL,
  strike_rate DECIMAL(7,2) NULL,
  economy_rate DECIMAL(7,2) NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  CONSTRAINT fk_cricket_match_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT chk_cricket_overs CHECK (overs >= 0),
  CONSTRAINT chk_cricket_runs CHECK (runs >= 0),
  CONSTRAINT chk_cricket_wickets CHECK (wickets BETWEEN 0 AND 20)
) ENGINE=InnoDB;
