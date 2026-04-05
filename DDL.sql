DROP TABLE IF EXISTS competition_team CASCADE;
DROP TABLE IF EXISTS transfer_to_team CASCADE;
DROP TABLE IF EXISTS transfer_from_team CASCADE;
DROP TABLE IF EXISTS player_transfer CASCADE;
DROP TABLE IF EXISTS player_injury CASCADE;

DROP TABLE IF EXISTS fan_favorite_player CASCADE;
DROP TABLE IF EXISTS fan CASCADE;
DROP TABLE IF EXISTS team_manager CASCADE;
DROP TABLE IF EXISTS admin_user CASCADE;
DROP TABLE IF EXISTS user_account CASCADE;

DROP TABLE IF EXISTS transfer CASCADE;
DROP TABLE IF EXISTS injury CASCADE;
DROP TABLE IF EXISTS lineup CASCADE;
DROP TABLE IF EXISTS player_match_stats CASCADE;
DROP TABLE IF EXISTS match_fixtures CASCADE;
DROP TABLE IF EXISTS player CASCADE;
DROP TABLE IF EXISTS team CASCADE;
DROP TABLE IF EXISTS competition CASCADE;
DROP TABLE IF EXISTS season CASCADE;


CREATE TABLE season (
    season_id      SERIAL PRIMARY KEY,
    name           VARCHAR(100) NOT NULL,
    start_date     DATE NOT NULL,
    end_date       DATE NOT NULL,
    CHECK (end_date >= start_date)
);

CREATE TABLE competition (
    competition_id SERIAL PRIMARY KEY,
    name           VARCHAR(150) NOT NULL,
    type           VARCHAR(50)  NOT NULL
);

CREATE TABLE team (
    team_id        SERIAL PRIMARY KEY,
    name           VARCHAR(150) NOT NULL UNIQUE,
    founded_year   SMALLINT,
    points         INT DEFAULT 0,
    wins           INT DEFAULT 0,
    losses         INT DEFAULT 0,
    draws          INT DEFAULT 0,
    goals_for      INT DEFAULT 0,
    goals_against  INT DEFAULT 0,
    competition_id INT REFERENCES competition(competition_id)
    -- manager link can be added later once we populate team_manager
);

CREATE TABLE player (
    player_id    SERIAL PRIMARY KEY,
    first_name   VARCHAR(100) NOT NULL,
    last_name    VARCHAR(100) NOT NULL,
    dob          DATE,
    nationality  VARCHAR(100),
    height_cm    NUMERIC(5,2),
    weight_kg    NUMERIC(5,2),
    position     VARCHAR(30),
    shirt_number SMALLINT,
    is_active    BOOLEAN DEFAULT TRUE,
    team_id      INT REFERENCES team(team_id)
);

CREATE TABLE match_fixtures (
    match_id      SERIAL PRIMARY KEY,
    competition_id INT REFERENCES competition(competition_id),
    season_id      INT REFERENCES season(season_id),
    match_date     DATE,
    home_team_id   INT REFERENCES team(team_id),
    away_team_id   INT REFERENCES team(team_id),
    home_score     SMALLINT DEFAULT 0,
    away_score     SMALLINT DEFAULT 0,
    stats          TEXT
);

CREATE TABLE player_match_stats (
    player_match_stats_id SERIAL PRIMARY KEY,
    match_id              INT NOT NULL REFERENCES match_fixtures(match_id) ON DELETE CASCADE,
    player_id             INT NOT NULL REFERENCES player(player_id),
    minutes_played        SMALLINT,
    assists               SMALLINT,
    goals                 SMALLINT,
    red_cards             SMALLINT,
    yellow_cards          SMALLINT,
    rating                NUMERIC(3,1),
    CONSTRAINT uq_player_match UNIQUE (match_id, player_id)
);

CREATE TABLE lineup (
    lineup_id   SERIAL PRIMARY KEY,
    match_id    INT NOT NULL REFERENCES match_fixtures(match_id) ON DELETE CASCADE,
    team_id     INT NOT NULL REFERENCES team(team_id),
    player_id   INT NOT NULL REFERENCES player(player_id),
    is_starting BOOLEAN NOT NULL,
    position    VARCHAR(30),
    CONSTRAINT uq_lineup_player_match UNIQUE (match_id, player_id)
);

CREATE TABLE injury (
    injury_id   SERIAL PRIMARY KEY,
    start_date  DATE NOT NULL,
    end_date    DATE,
    injury_type VARCHAR(100) NOT NULL
);

CREATE TABLE transfer (
    transfer_id             SERIAL PRIMARY KEY,
    transfer_date           DATE NOT NULL,
    contract_length_months  INT,
    fee                     NUMERIC(12,2)
);

-- USER_ACCOUNT (parent)

CREATE TABLE user_account (
    user_id           SERIAL PRIMARY KEY,
    username          VARCHAR(50)  NOT NULL UNIQUE,
    email             VARCHAR(255) NOT NULL UNIQUE,
    password_hash     VARCHAR(255) NOT NULL,
    first_name         VARCHAR(150),
    last_name         VARCHAR(100),
    registration_date DATE NOT NULL DEFAULT CURRENT_DATE,
    status            VARCHAR(20)  DEFAULT 'active',
    dob               DATE,
    last_login        TIMESTAMP
);

CREATE TABLE admin_user (
    user_id    INT PRIMARY KEY REFERENCES user_account(user_id) ON DELETE CASCADE,
    permissions TEXT[],
    role_title VARCHAR(100)
);

CREATE TABLE team_manager (
    user_id             INT PRIMARY KEY REFERENCES user_account(user_id) ON DELETE CASCADE,
    team_id             INT REFERENCES team(team_id) NOT NULL REFERENCES team(team_id),
    contract_start_date DATE,
    contract_end_date   DATE,
    CONSTRAINT uq_team_manager_team UNIQUE (team_id)
);

CREATE TABLE fan (
    user_id         INT PRIMARY KEY REFERENCES user_account(user_id) ON DELETE CASCADE,
    favorite_team   INT REFERENCES team(team_id),  -- club team
    favorite_country INT REFERENCES team(team_id), -- national team
    membership      VARCHAR(50)
);
-- Tables for N-M connections

CREATE TABLE fan_favorite_player (
    user_id   INT NOT NULL REFERENCES fan(user_id) ON DELETE CASCADE,
    player_id INT NOT NULL REFERENCES player(player_id) ON DELETE CASCADE,
    PRIMARY KEY (user_id, player_id)
);

CREATE TABLE player_injury (
    player_id  INT NOT NULL REFERENCES player(player_id) ON DELETE CASCADE,
    injury_id  INT NOT NULL REFERENCES injury(injury_id) ON DELETE CASCADE,
    PRIMARY KEY (player_id, injury_id)
);

CREATE TABLE player_transfer (
    player_id    INT NOT NULL REFERENCES player(player_id) ON DELETE CASCADE,
    transfer_id  INT NOT NULL REFERENCES transfer(transfer_id) ON DELETE CASCADE,
    PRIMARY KEY (player_id, transfer_id)
);

CREATE TABLE transfer_from_team (
    transfer_id INT NOT NULL REFERENCES transfer(transfer_id) ON DELETE CASCADE,
    team_id     INT NOT NULL REFERENCES team(team_id),
    PRIMARY KEY (transfer_id, team_id)
);

CREATE TABLE transfer_to_team (
    transfer_id INT NOT NULL REFERENCES transfer(transfer_id) ON DELETE CASCADE,
    team_id     INT NOT NULL REFERENCES team(team_id),
    PRIMARY KEY (transfer_id, team_id)
);

CREATE TABLE competition_team (
    competition_id INT NOT NULL REFERENCES competition(competition_id) ON DELETE CASCADE,
    team_id        INT NOT NULL REFERENCES team(team_id) ON DELETE CASCADE,
    PRIMARY KEY (competition_id, team_id)
);


-- Enforce total overlapping constraint for the users

CREATE OR REPLACE FUNCTION check_user_specialization()
RETURNS TRIGGER AS $$
DECLARE
    is_admin   BOOLEAN;
    is_manager BOOLEAN;
    is_fan     BOOLEAN;
BEGIN
    SELECT EXISTS (SELECT 1 FROM admin_user   WHERE user_id = NEW.user_id) INTO is_admin;
    SELECT EXISTS (SELECT 1 FROM team_manager WHERE user_id = NEW.user_id) INTO is_manager;
    SELECT EXISTS (SELECT 1 FROM fan          WHERE user_id = NEW.user_id) INTO is_fan;

    IF NOT (is_admin OR is_manager OR is_fan) THEN
        RAISE EXCEPTION
        'User % must belong to at least one subtype (admin_user, team_manager, fan)',
        NEW.user_id;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE CONSTRAINT TRIGGER enforce_user_specialization
AFTER INSERT OR UPDATE ON user_account
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW
EXECUTE FUNCTION check_user_specialization();

CREATE OR REPLACE FUNCTION enforce_fan_team_country_rules()
RETURNS TRIGGER AS $$
DECLARE
    team_type     TEXT;
    country_type  TEXT;
BEGIN
    -- Check favorite_team is not International
    IF NEW.favorite_team IS NOT NULL THEN
        SELECT c.type INTO team_type
        FROM team t
        JOIN competition c ON c.competition_id = t.competition_id
        WHERE t.team_id = NEW.favorite_team;

        IF team_type = 'International' THEN
            RAISE EXCEPTION 'favorite_team (%) must be a club (non-International competition)', NEW.favorite_team;
        END IF;
    END IF;

    -- Check favorite_country IS International
    IF NEW.favorite_country IS NOT NULL THEN
        SELECT c.type INTO country_type
        FROM team t
        JOIN competition c ON c.competition_id = t.competition_id
        WHERE t.team_id = NEW.favorite_country;

        IF country_type <> 'International' THEN
            RAISE EXCEPTION 'favorite_country (%) must be a national team (International competition)', NEW.favorite_country;
        END IF;
    END IF;

    -- Optional: prevent using same team as both club and country
    IF NEW.favorite_team IS NOT NULL
       AND NEW.favorite_country IS NOT NULL
       AND NEW.favorite_team = NEW.favorite_country THEN
        RAISE EXCEPTION 'favorite_team and favorite_country cannot be the same team (%).', NEW.favorite_team;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_enforce_fan_favorites
BEFORE INSERT OR UPDATE ON fan
FOR EACH ROW
EXECUTE FUNCTION enforce_fan_team_country_rules();

CREATE OR REPLACE FUNCTION validate_manager_contract_dates()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.contract_end_date IS NOT NULL
       AND NEW.contract_start_date IS NOT NULL
       AND NEW.contract_end_date < NEW.contract_start_date THEN
        RAISE EXCEPTION
        'Contract end date cannot be before start date';
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_manager_contract_dates
BEFORE INSERT OR UPDATE ON team_manager
FOR EACH ROW
EXECUTE FUNCTION validate_manager_contract_dates();

-- Prevent national teams from appearing in transfers

CREATE OR REPLACE FUNCTION enforce_club_only_transfers()
RETURNS TRIGGER AS $$
DECLARE
    team_comp_type TEXT;
BEGIN
    SELECT c.type INTO team_comp_type
    FROM team t
    JOIN competition c ON c.competition_id = t.competition_id
    WHERE t.team_id = NEW.team_id;

    IF team_comp_type <> 'League' THEN
        RAISE EXCEPTION 'Invalid transfer: team % is not a club team (national teams cannot be in transfers)', NEW.team_id;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger for transfer_from_team table
CREATE CONSTRAINT TRIGGER check_from_club_team
AFTER INSERT OR UPDATE ON transfer_from_team
DEFERRABLE INITIALLY IMMEDIATE
FOR EACH ROW
EXECUTE FUNCTION enforce_club_only_transfers();

-- Trigger for transfer_to_team table
CREATE CONSTRAINT TRIGGER check_to_club_team
AFTER INSERT OR UPDATE ON transfer_to_team
DEFERRABLE INITIALLY IMMEDIATE
FOR EACH ROW
EXECUTE FUNCTION enforce_club_only_transfers();
