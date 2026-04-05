import os
from datetime import datetime, date
from flask import Flask, jsonify, request, abort
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import CheckConstraint, UniqueConstraint, func, text


# ---- Config ----
DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+psycopg2://mikayelharutyunyan@localhost:5432/fpms"
)
app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = DATABASE_URL
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# ---- Models (mapped from the DDL) ----

class Season(db.Model):
    __tablename__ = "season"
    season_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    __table_args__ = (CheckConstraint("end_date >= start_date", name="ck_season_dates"),)

    def to_dict(self):
        return {
            "season_id": self.season_id,
            "name": self.name,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
        }


class Competition(db.Model):
    __tablename__ = "competition"
    competition_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    type = db.Column(db.String(50), nullable=False)

    def to_dict(self):
        return {"competition_id": self.competition_id, "name": self.name, "type": self.type}


class Team(db.Model):
    __tablename__ = "team"
    team_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), unique=True, nullable=False)
    founded_year = db.Column(db.SmallInteger)
    points = db.Column(db.Integer, default=0)
    wins = db.Column(db.Integer, default=0)
    losses = db.Column(db.Integer, default=0)
    draws = db.Column(db.Integer, default=0)
    goals_for = db.Column(db.Integer, default=0)
    goals_against = db.Column(db.Integer, default=0)
    competition_id = db.Column(db.Integer, db.ForeignKey("competition.competition_id"))
    competition = db.relationship("Competition", backref="teams")

    def to_dict(self):
        return {
            "team_id": self.team_id,
            "name": self.name,
            "founded_year": self.founded_year,
            "points": self.points,
            "wins": self.wins,
            "losses": self.losses,
            "draws": self.draws,
            "goals_for": self.goals_for,
            "goals_against": self.goals_against,
            "competition_id": self.competition_id,
        }


class Player(db.Model):
    __tablename__ = "player"
    player_id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    dob = db.Column(db.Date)
    nationality = db.Column(db.String(100))
    height_cm = db.Column(db.Numeric(5,2))
    weight_kg = db.Column(db.Numeric(5,2))
    position = db.Column(db.String(30))
    shirt_number = db.Column(db.SmallInteger)
    is_active = db.Column(db.Boolean, default=True)
    team_id = db.Column(db.Integer, db.ForeignKey("team.team_id"))
    team = db.relationship("Team", backref="players")

    def to_dict(self):
        return {
            "player_id": self.player_id,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "dob": self.dob.isoformat() if self.dob else None,
            "nationality": self.nationality,
            "height_cm": float(self.height_cm) if self.height_cm is not None else None,
            "weight_kg": float(self.weight_kg) if self.weight_kg is not None else None,
            "position": self.position,
            "shirt_number": self.shirt_number,
            "is_active": self.is_active,
            "team_id": self.team_id,
        }


class MatchFixtures(db.Model):
    __tablename__ = "match_fixtures"
    match_id = db.Column(db.Integer, primary_key=True)
    competition_id = db.Column(db.Integer, db.ForeignKey("competition.competition_id"))
    season_id = db.Column(db.Integer, db.ForeignKey("season.season_id"))
    match_date = db.Column(db.Date)
    home_team_id = db.Column(db.Integer, db.ForeignKey("team.team_id"))
    away_team_id = db.Column(db.Integer, db.ForeignKey("team.team_id"))
    home_score = db.Column(db.SmallInteger, default=0)
    away_score = db.Column(db.SmallInteger, default=0)
    stats = db.Column(db.Text)

    competition = db.relationship("Competition", foreign_keys=[competition_id])
    season = db.relationship("Season", foreign_keys=[season_id])
    home_team = db.relationship("Team", foreign_keys=[home_team_id], lazy="joined")
    away_team = db.relationship("Team", foreign_keys=[away_team_id], lazy="joined")

    def to_dict(self):
        return {
            "match_id": self.match_id,
            "competition_id": self.competition_id,
            "season_id": self.season_id,
            "match_date": self.match_date.isoformat() if self.match_date else None,
            "home_team_id": self.home_team_id,
            "away_team_id": self.away_team_id,
            "home_score": self.home_score,
            "away_score": self.away_score,
            "stats": self.stats,
        }


class PlayerMatchStats(db.Model):
    __tablename__ = "player_match_stats"
    player_match_stats_id = db.Column(db.Integer, primary_key=True)
    match_id = db.Column(db.Integer, db.ForeignKey("match_fixtures.match_id", ondelete="CASCADE"), nullable=False)
    player_id = db.Column(db.Integer, db.ForeignKey("player.player_id"), nullable=False)
    minutes_played = db.Column(db.SmallInteger)
    assists = db.Column(db.SmallInteger)
    goals = db.Column(db.SmallInteger)
    red_cards = db.Column(db.SmallInteger)
    yellow_cards = db.Column(db.SmallInteger)
    rating = db.Column(db.Numeric(3,1))
    __table_args__ = (UniqueConstraint("match_id", "player_id", name="uq_player_match"),)

    match = db.relationship("MatchFixtures", backref="player_stats")
    player = db.relationship("Player", backref="match_stats")

    def to_dict(self):
        return {
            "player_match_stats_id": self.player_match_stats_id,
            "match_id": self.match_id,
            "player_id": self.player_id,
            "minutes_played": self.minutes_played,
            "assists": self.assists,
            "goals": self.goals,
            "red_cards": self.red_cards,
            "yellow_cards": self.yellow_cards,
            "rating": float(self.rating) if self.rating is not None else None,
        }


class Lineup(db.Model):
    __tablename__ = "lineup"
    lineup_id = db.Column(db.Integer, primary_key=True)
    match_id = db.Column(db.Integer, db.ForeignKey("match_fixtures.match_id", ondelete="CASCADE"), nullable=False)
    team_id = db.Column(db.Integer, db.ForeignKey("team.team_id"), nullable=False)
    player_id = db.Column(db.Integer, db.ForeignKey("player.player_id"), nullable=False)
    is_starting = db.Column(db.Boolean, nullable=False)
    position = db.Column(db.String(30))
    __table_args__ = (UniqueConstraint("match_id", "player_id", name="uq_lineup_player_match"),)

    match = db.relationship("MatchFixtures", backref="lineups")
    team = db.relationship("Team")
    player = db.relationship("Player")

    def to_dict(self):
        return {
            "lineup_id": self.lineup_id,
            "match_id": self.match_id,
            "team_id": self.team_id,
            "player_id": self.player_id,
            "is_starting": self.is_starting,
            "position": self.position,
        }


class Injury(db.Model):
    __tablename__ = "injury"
    injury_id = db.Column(db.Integer, primary_key=True)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date)
    injury_type = db.Column(db.String(100), nullable=False)

    def to_dict(self):
        return {
            "injury_id": self.injury_id,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "injury_type": self.injury_type,
        }


class Transfer(db.Model):
    __tablename__ = "transfer"
    transfer_id = db.Column(db.Integer, primary_key=True)
    transfer_date = db.Column(db.Date, nullable=False)
    contract_length_months = db.Column(db.Integer)
    fee = db.Column(db.Numeric(12,2))

    def to_dict(self):
        return {
            "transfer_id": self.transfer_id,
            "transfer_date": self.transfer_date.isoformat() if self.transfer_date else None,
            "contract_length_months": self.contract_length_months,
            "fee": float(self.fee) if self.fee is not None else None,
        }


# User account and subtypes
class UserAccount(db.Model):
    __tablename__ = "user_account"
    user_id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), nullable=False, unique=True)
    email = db.Column(db.String(255), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    first_name = db.Column(db.String(150))
    last_name = db.Column(db.String(100))
    registration_date = db.Column(db.Date, nullable=False, default=func.current_date())
    status = db.Column(db.String(20), default="active")
    dob = db.Column(db.Date)
    last_login = db.Column(db.DateTime)

    def to_dict(self):
        return {
            "user_id": self.user_id,
            "username": self.username,
            "email": self.email,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "registration_date": self.registration_date.isoformat() if self.registration_date else None,
            "status": self.status,
            "dob": self.dob.isoformat() if self.dob else None,
            "last_login": self.last_login.isoformat() if self.last_login else None,
        }


class AdminUser(db.Model):
    __tablename__ = "admin_user"
    user_id = db.Column(db.Integer, db.ForeignKey("user_account.user_id", ondelete="CASCADE"), primary_key=True)
    permissions = db.Column(db.Text)
    role_title = db.Column(db.String(100))
    user = db.relationship("UserAccount", backref="admin_profile")


class TeamManager(db.Model):
    __tablename__ = "team_manager"
    user_id = db.Column(db.Integer, db.ForeignKey("user_account.user_id", ondelete="CASCADE"), primary_key=True)
    contract_start_date = db.Column(db.Date)
    contract_end_date = db.Column(db.Date)
    user = db.relationship("UserAccount", backref="manager_profile")


class Fan(db.Model):
    __tablename__ = "fan"
    user_id = db.Column(db.Integer, db.ForeignKey("user_account.user_id", ondelete="CASCADE"), primary_key=True)
    favorite_team = db.Column(db.Integer, db.ForeignKey("team.team_id"))
    favorite_player = db.Column(db.Integer, db.ForeignKey("player.player_id"))
    membership = db.Column(db.String(50))
    user = db.relationship("UserAccount", backref="fan_profile")


# N-M linked tables as explicit tables
class PlayerInjury(db.Model):
    __tablename__ = "player_injury"
    player_id = db.Column(db.Integer, db.ForeignKey("player.player_id", ondelete="CASCADE"), primary_key=True)
    injury_id = db.Column(db.Integer, db.ForeignKey("injury.injury_id", ondelete="CASCADE"), primary_key=True)


class PlayerTransfer(db.Model):
    __tablename__ = "player_transfer"
    player_id = db.Column(db.Integer, db.ForeignKey("player.player_id", ondelete="CASCADE"), primary_key=True)
    transfer_id = db.Column(db.Integer, db.ForeignKey("transfer.transfer_id", ondelete="CASCADE"), primary_key=True)


class TransferFromTeam(db.Model):
    __tablename__ = "transfer_from_team"
    transfer_id = db.Column(db.Integer, db.ForeignKey("transfer.transfer_id", ondelete="CASCADE"), primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey("team.team_id"), primary_key=True)


class TransferToTeam(db.Model):
    __tablename__ = "transfer_to_team"
    transfer_id = db.Column(db.Integer, db.ForeignKey("transfer.transfer_id", ondelete="CASCADE"), primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey("team.team_id"), primary_key=True)


class CompetitionTeam(db.Model):
    __tablename__ = "competition_team"
    competition_id = db.Column(db.Integer, db.ForeignKey("competition.competition_id", ondelete="CASCADE"), primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey("team.team_id", ondelete="CASCADE"), primary_key=True)


# ---- Utility helpers ----

def get_int_arg(data, key, default=None):
    val = data.get(key, default)
    if val is None:
        return None
    try:
        return int(val)
    except Exception:
        return default

def parse_date(s):
    if not s:
        return None
    if isinstance(s, date):
        return s
    try:
        return datetime.fromisoformat(s).date()
    except Exception:
        return None

# ---- DB initialization endpoint ----
@app.route("/init-db", methods=["POST"])
def init_db():
    """Create tables. WARNING: this will create missing tables but not drop existing data."""
    db.create_all()
    return jsonify({"status": "ok", "message": "Tables created (if not exist)."}), 201

# ---- CRUD endpoints ----

# seasons
@app.route("/seasons", methods=["GET", "POST"])
def seasons():
    if request.method == "GET":
        rows = Season.query.all()
        return jsonify([r.to_dict() for r in rows])
    data = request.json or {}
    name = data.get("name")
    start_date = parse_date(data.get("start_date"))
    end_date = parse_date(data.get("end_date"))
    if not name or not start_date or not end_date:
        return jsonify({"error": "name, start_date, end_date required"}), 400
    s = Season(name=name, start_date=start_date, end_date=end_date)
    db.session.add(s)
    db.session.commit()
    return jsonify(s.to_dict()), 201

@app.route("/seasons/<int:season_id>", methods=["GET", "PUT", "DELETE"])
def season_item(season_id):
    s = Season.query.get_or_404(season_id)
    if request.method == "GET":
        return jsonify(s.to_dict())
    if request.method == "PUT":
        data = request.json or {}
        if "name" in data: s.name = data["name"]
        if "start_date" in data: s.start_date = parse_date(data.get("start_date"))
        if "end_date" in data: s.end_date = parse_date(data.get("end_date"))
        db.session.commit()
        return jsonify(s.to_dict())
    db.session.delete(s)
    db.session.commit()
    return jsonify({"status": "deleted"}), 200

# competitions
@app.route("/competitions", methods=["GET", "POST"])
def competitions():
    if request.method == "GET":
        return jsonify([c.to_dict() for c in Competition.query.all()])
    data = request.json or {}
    name = data.get("name")
    type_ = data.get("type")
    if not name or not type_:
        return jsonify({"error": "name and type required"}), 400
    c = Competition(name=name, type=type_)
    db.session.add(c)
    db.session.commit()
    return jsonify(c.to_dict()), 201

@app.route("/competitions/<int:competition_id>", methods=["GET", "PUT", "DELETE"])
def competition_item(competition_id):
    c = Competition.query.get_or_404(competition_id)
    if request.method == "GET":
        return jsonify(c.to_dict())
    if request.method == "PUT":
        data = request.json or {}
        if "name" in data: c.name = data["name"]
        if "type" in data: c.type = data["type"]
        db.session.commit()
        return jsonify(c.to_dict())
    db.session.delete(c)
    db.session.commit()
    return jsonify({"status": "deleted"})

# teams
@app.route("/teams", methods=["GET", "POST"])
def teams_list():
    if request.method == "GET":
        q = Team.query
        comp = request.args.get("competition_id")
        if comp:
            q = q.filter_by(competition_id=comp)
        return jsonify([t.to_dict() for t in q.all()])
    data = request.json or {}
    name = data.get("name")
    if not name:
        return jsonify({"error": "name required"}), 400
    t = Team(
        name=name,
        founded_year=get_int_arg(data, "founded_year"),
        competition_id=get_int_arg(data, "competition_id"),
    )
    db.session.add(t)
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": "db error", "detail": str(e)}), 400
    return jsonify(t.to_dict()), 201

@app.route("/teams/<int:team_id>", methods=["GET", "PUT", "DELETE"])
def team_item(team_id):
    t = Team.query.get_or_404(team_id)
    if request.method == "GET":
        return jsonify(t.to_dict())
    if request.method == "PUT":
        data = request.json or {}
        for field in ("name","founded_year","points","wins","losses","draws","goals_for","goals_against","competition_id"):
            if field in data:
                setattr(t, field, data[field])
        db.session.commit()
        return jsonify(t.to_dict())
    db.session.delete(t)
    db.session.commit()
    return jsonify({"status": "deleted"})

# players
@app.route("/players", methods=["GET", "POST"])
def players():
    if request.method == "GET":
        q = Player.query
        team = request.args.get("team_id")
        if team:
            q = q.filter_by(team_id=team)
        return jsonify([p.to_dict() for p in q.all()])
    data = request.json or {}
    required = ("first_name","last_name")
    if not all(k in data for k in required):
        return jsonify({"error": "first_name and last_name required"}), 400
    p = Player(
        first_name=data["first_name"],
        last_name=data["last_name"],
        dob=parse_date(data.get("dob")),
        nationality=data.get("nationality"),
        height_cm=data.get("height_cm"),
        weight_kg=data.get("weight_kg"),
        position=data.get("position"),
        shirt_number=get_int_arg(data, "shirt_number"),
        is_active=data.get("is_active", True),
        team_id=get_int_arg(data, "team_id"),
    )
    db.session.add(p)
    db.session.commit()
    return jsonify(p.to_dict()), 201

@app.route("/players/<int:player_id>", methods=["GET", "PUT", "DELETE"])
def player_item(player_id):
    p = Player.query.get_or_404(player_id)
    if request.method == "GET":
        return jsonify(p.to_dict())
    if request.method == "PUT":
        data = request.json or {}
        for field in ("first_name","last_name","nationality","position"):
            if field in data:
                setattr(p, field, data[field])
        if "dob" in data: p.dob = parse_date(data.get("dob"))
        if "height_cm" in data: p.height_cm = data["height_cm"]
        if "weight_kg" in data: p.weight_kg = data["weight_kg"]
        if "shirt_number" in data: p.shirt_number = get_int_arg(data, "shirt_number")
        if "is_active" in data: p.is_active = bool(data["is_active"])
        if "team_id" in data: p.team_id = get_int_arg(data, "team_id")
        db.session.commit()
        return jsonify(p.to_dict())
    db.session.delete(p)
    db.session.commit()
    return jsonify({"status": "deleted"})

# matches
@app.route("/matches", methods=["GET", "POST"])
def matches():
    if request.method == "GET":
        q = MatchFixtures.query
        season = request.args.get("season_id")
        comp = request.args.get("competition_id")
        if season: q = q.filter_by(season_id=season)
        if comp: q = q.filter_by(competition_id=comp)
        return jsonify([m.to_dict() for m in q.all()])
    data = request.json or {}
    m = MatchFixtures(
        competition_id=get_int_arg(data, "competition_id"),
        season_id=get_int_arg(data, "season_id"),
        match_date=parse_date(data.get("match_date")),
        home_team_id=get_int_arg(data, "home_team_id"),
        away_team_id=get_int_arg(data, "away_team_id"),
        home_score=get_int_arg(data, "home_score", 0),
        away_score=get_int_arg(data, "away_score", 0),
        stats=data.get("stats")
    )
    db.session.add(m)
    db.session.commit()
    return jsonify(m.to_dict()), 201

@app.route("/matches/<int:match_id>", methods=["GET","PUT","DELETE"])
def match_item(match_id):
    m = MatchFixtures.query.get_or_404(match_id)
    if request.method == "GET":
        return jsonify(m.to_dict())
    if request.method == "PUT":
        data = request.json or {}
        for f in ("competition_id","season_id","home_team_id","away_team_id","home_score","away_score","stats"):
            if f in data:
                setattr(m, f, data[f])
        if "match_date" in data:
            m.match_date = parse_date(data.get("match_date"))
        db.session.commit()
        return jsonify(m.to_dict())
    db.session.delete(m)
    db.session.commit()
    return jsonify({"status": "deleted"})

# player match stats
@app.route("/player-stats", methods=["GET","POST"])
def player_stats_list():
    if request.method == "GET":
        match_id = request.args.get("match_id")
        player_id = request.args.get("player_id")
        q = PlayerMatchStats.query
        if match_id: q = q.filter_by(match_id=match_id)
        if player_id: q = q.filter_by(player_id=player_id)
        return jsonify([r.to_dict() for r in q.all()])
    data = request.json or {}
    required = ("match_id","player_id")
    if not all(k in data for k in required):
        return jsonify({"error":"match_id and player_id required"}), 400
    r = PlayerMatchStats(
        match_id=get_int_arg(data, "match_id"),
        player_id=get_int_arg(data, "player_id"),
        minutes_played=get_int_arg(data, "minutes_played"),
        assists=get_int_arg(data, "assists"),
        goals=get_int_arg(data, "goals"),
        red_cards=get_int_arg(data, "red_cards"),
        yellow_cards=get_int_arg(data, "yellow_cards"),
        rating=data.get("rating"),
    )
    db.session.add(r)
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return jsonify({"error":"db error","detail":str(e)}), 400
    return jsonify(r.to_dict()), 201

@app.route("/player-stats/<int:stats_id>", methods=["GET","PUT","DELETE"])
def player_stats_item(stats_id):
    r = PlayerMatchStats.query.get_or_404(stats_id)
    if request.method == "GET":
        return jsonify(r.to_dict())
    if request.method == "PUT":
        data = request.json or {}
        for f in ("minutes_played","assists","goals","red_cards","yellow_cards","rating"):
            if f in data:
                setattr(r, f, data[f])
        db.session.commit()
        return jsonify(r.to_dict())
    db.session.delete(r)
    db.session.commit()
    return jsonify({"status":"deleted"})

# lineup
@app.route("/lineups", methods=["GET","POST"])
def lineups_list():
    if request.method == "GET":
        q = Lineup.query
        match_id = request.args.get("match_id")
        team_id = request.args.get("team_id")
        if match_id: q = q.filter_by(match_id=match_id)
        if team_id: q = q.filter_by(team_id=team_id)
        return jsonify([l.to_dict() for l in q.all()])
    data = request.json or {}
    required = ("match_id","team_id","player_id","is_starting")
    if not all(k in data for k in required):
        return jsonify({"error":"match_id, team_id, player_id, is_starting required"}), 400
    l = Lineup(
        match_id=get_int_arg(data,"match_id"),
        team_id=get_int_arg(data,"team_id"),
        player_id=get_int_arg(data,"player_id"),
        is_starting=bool(data.get("is_starting")),
        position=data.get("position"),
    )
    db.session.add(l)
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return jsonify({"error":"db error","detail":str(e)}), 400
    return jsonify(l.to_dict()), 201

@app.route("/lineups/<int:lineup_id>", methods=["GET","PUT","DELETE"])
def lineup_item(lineup_id):
    l = Lineup.query.get_or_404(lineup_id)
    if request.method == "GET":
        return jsonify(l.to_dict())
    if request.method == "PUT":
        data = request.json or {}
        if "is_starting" in data: l.is_starting = bool(data["is_starting"])
        if "position" in data: l.position = data["position"]
        db.session.commit()
        return jsonify(l.to_dict())
    db.session.delete(l)
    db.session.commit()
    return jsonify({"status":"deleted"})

# injuries
@app.route("/injuries", methods=["GET","POST"])
def injuries_list():
    if request.method == "GET":
        q = Injury.query
        return jsonify([i.to_dict() for i in q.all()])
    data = request.json or {}
    if not data.get("start_date") or not data.get("injury_type"):
        return jsonify({"error":"start_date and injury_type required"}), 400
    i = Injury(
        start_date=parse_date(data.get("start_date")),
        end_date=parse_date(data.get("end_date")),
        injury_type=data.get("injury_type")
    )
    db.session.add(i)
    db.session.commit()
    return jsonify(i.to_dict()), 201

@app.route("/injuries/<int:injury_id>", methods=["GET","PUT","DELETE"])
def injury_item(injury_id):
    i = Injury.query.get_or_404(injury_id)
    if request.method == "GET":
        return jsonify(i.to_dict())
    if request.method == "PUT":
        data = request.json or {}
        if "start_date" in data: i.start_date = parse_date(data.get("start_date"))
        if "end_date" in data: i.end_date = parse_date(data.get("end_date"))
        if "injury_type" in data: i.injury_type = data.get("injury_type")
        db.session.commit()
        return jsonify(i.to_dict())
    db.session.delete(i)
    db.session.commit()
    return jsonify({"status":"deleted"})

# transfers
@app.route("/transfers", methods=["GET","POST"])
def transfers_list():
    if request.method == "GET":
        return jsonify([t.to_dict() for t in Transfer.query.all()])
    data = request.json or {}
    if not data.get("transfer_date"):
        return jsonify({"error":"transfer_date required"}), 400
    t = Transfer(
        transfer_date=parse_date(data.get("transfer_date")),
        contract_length_months=get_int_arg(data,"contract_length_months"),
        fee=data.get("fee")
    )
    db.session.add(t)
    db.session.commit()
    return jsonify(t.to_dict()), 201

@app.route("/transfers/<int:transfer_id>", methods=["GET","PUT","DELETE"])
def transfer_item(transfer_id):
    t = Transfer.query.get_or_404(transfer_id)
    if request.method == "GET":
        return jsonify(t.to_dict())
    if request.method == "PUT":
        data = request.json or {}
        if "transfer_date" in data: t.transfer_date = parse_date(data.get("transfer_date"))
        if "contract_length_months" in data: t.contract_length_months = get_int_arg(data,"contract_length_months")
        if "fee" in data: t.fee = data.get("fee")
        db.session.commit()
        return jsonify(t.to_dict())
    db.session.delete(t)
    db.session.commit()
    return jsonify({"status":"deleted"})

# user accounts
@app.route("/users", methods=["GET","POST"])
def users_list():
    if request.method == "GET":
        return jsonify([u.to_dict() for u in UserAccount.query.all()])
    data = request.json or {}
    required = ("username","email","password_hash")
    if not all(k in data for k in required):
        return jsonify({"error":"username,email,password_hash required"}), 400
    u = UserAccount(
        username=data["username"],
        email=data["email"],
        password_hash=data["password_hash"],
        first_name=data.get("first_name"),
        last_name=data.get("last_name"),
        dob=parse_date(data.get("dob")),
    )
    db.session.add(u)
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return jsonify({"error":"db error","detail":str(e)}), 400
    return jsonify(u.to_dict()), 201

@app.route("/users/<int:user_id>", methods=["GET","PUT","DELETE"])
def user_item(user_id):
    u = UserAccount.query.get_or_404(user_id)
    if request.method == "GET":
        return jsonify(u.to_dict())
    if request.method == "PUT":
        data = request.json or {}
        for f in ("username","email","first_name","last_name","status"):
            if f in data:
                setattr(u, f, data[f])
        if "dob" in data: u.dob = parse_date(data.get("dob"))
        db.session.commit()
        return jsonify(u.to_dict())
    db.session.delete(u)
    db.session.commit()
    return jsonify({"status":"deleted"})

# user subtypes crud
@app.route("/admins", methods=["POST"])
def create_admin():
    data = request.json or {}
    user_id = get_int_arg(data, "user_id")
    if not user_id:
        return jsonify({"error":"user_id required"}), 400
    au = AdminUser(user_id=user_id, permissions=data.get("permissions"), role_title=data.get("role_title"))
    db.session.add(au)
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return jsonify({"error":"db error","detail":str(e)}), 400
    return jsonify({"status":"created","user_id":user_id}), 201

@app.route("/managers", methods=["POST"])
def create_manager():
    data = request.json or {}
    user_id = get_int_arg(data,"user_id")
    if not user_id:
        return jsonify({"error":"user_id required"}), 400
    tm = TeamManager(user_id=user_id, contract_start_date=parse_date(data.get("contract_start_date")), contract_end_date=parse_date(data.get("contract_end_date")))
    db.session.add(tm)
    db.session.commit()
    return jsonify({"status":"created","user_id":user_id}), 201

@app.route("/fans", methods=["POST"])
def create_fan():
    data = request.json or {}
    user_id = get_int_arg(data,"user_id")
    if not user_id:
        return jsonify({"error":"user_id required"}), 400
    f = Fan(user_id=user_id, favorite_team=get_int_arg(data,"favorite_team"), favorite_player=get_int_arg(data,"favorite_player"), membership=data.get("membership"))
    db.session.add(f)
    db.session.commit()
    return jsonify({"status":"created","user_id":user_id}), 201

# N-M relations endpoints (simple add/remove)
@app.route("/player-injuries", methods=["POST","DELETE"])
def player_injuries():
    data = request.json or {}
    player_id = get_int_arg(data,"player_id")
    injury_id = get_int_arg(data,"injury_id")
    if not player_id or not injury_id:
        return jsonify({"error":"player_id and injury_id required"}), 400
    if request.method == "POST":
        rec = PlayerInjury(player_id=player_id, injury_id=injury_id)
        db.session.add(rec)
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return jsonify({"error":"db error","detail":str(e)}), 400
        return jsonify({"status":"added"}), 201
    else:
        rec = PlayerInjury.query.get((player_id, injury_id))
        if not rec:
            return jsonify({"error":"not found"}), 404
        db.session.delete(rec)
        db.session.commit()
        return jsonify({"status":"deleted"})

@app.route("/player-transfers", methods=["POST","DELETE"])
def player_transfers():
    data = request.json or {}
    player_id = get_int_arg(data,"player_id")
    transfer_id = get_int_arg(data,"transfer_id")
    if not player_id or not transfer_id:
        return jsonify({"error":"player_id and transfer_id required"}), 400
    if request.method == "POST":
        rec = PlayerTransfer(player_id=player_id, transfer_id=transfer_id)
        db.session.add(rec)
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return jsonify({"error":"db error","detail":str(e)}), 400
        return jsonify({"status":"added"}), 201
    else:
        rec = PlayerTransfer.query.get((player_id, transfer_id))
        if not rec:
            return jsonify({"error":"not found"}), 404
        db.session.delete(rec)
        db.session.commit()
        return jsonify({"status":"deleted"})

@app.route("/transfer-from-team", methods=["POST","DELETE"])
def transfer_from_team():
    data = request.json or {}
    transfer_id = get_int_arg(data,"transfer_id")
    team_id = get_int_arg(data,"team_id")
    if not transfer_id or not team_id:
        return jsonify({"error":"transfer_id and team_id required"}), 400
    if request.method == "POST":
        rec = TransferFromTeam(transfer_id=transfer_id, team_id=team_id)
        db.session.add(rec)
        db.session.commit()
        return jsonify({"status":"added"}), 201
    else:
        rec = TransferFromTeam.query.get((transfer_id, team_id))
        if not rec:
            return jsonify({"error":"not found"}), 404
        db.session.delete(rec)
        db.session.commit()
        return jsonify({"status":"deleted"})

@app.route("/transfer-to-team", methods=["POST","DELETE"])
def transfer_to_team():
    data = request.json or {}
    transfer_id = get_int_arg(data,"transfer_id")
    team_id = get_int_arg(data,"team_id")
    if not transfer_id or not team_id:
        return jsonify({"error":"transfer_id and team_id required"}), 400
    if request.method == "POST":
        rec = TransferToTeam(transfer_id=transfer_id, team_id=team_id)
        db.session.add(rec)
        db.session.commit()
        return jsonify({"status":"added"}), 201
    else:
        rec = TransferToTeam.query.get((transfer_id, team_id))
        if not rec:
            return jsonify({"error":"not found"}), 404
        db.session.delete(rec)
        db.session.commit()
        return jsonify({"status":"deleted"})

@app.route("/competition-team", methods=["POST","DELETE"])
def competition_team():
    data = request.json or {}
    competition_id = get_int_arg(data,"competition_id")
    team_id = get_int_arg(data,"team_id")
    if not competition_id or not team_id:
        return jsonify({"error":"competition_id and team_id required"}), 400
    if request.method == "POST":
        rec = CompetitionTeam(competition_id=competition_id, team_id=team_id)
        db.session.add(rec)
        db.session.commit()
        return jsonify({"status":"added"}), 201
    else:
        rec = CompetitionTeam.query.get((competition_id, team_id))
        if not rec:
            return jsonify({"error":"not found"}), 404
        db.session.delete(rec)
        db.session.commit()
        return jsonify({"status":"deleted"})

# ---- Simple report endpoints ----

@app.route("/reports/player-summary/<int:player_id>", methods=["GET"])
def player_summary(player_id):
    """Player career profile summary"""
    row = db.session.query(
        Player.player_id,
        Player.first_name,
        Player.last_name,
        func.count(PlayerMatchStats.match_id).label("matches_played"),
        func.coalesce(func.sum(PlayerMatchStats.goals), 0).label("total_goals"),
        func.coalesce(func.sum(PlayerMatchStats.assists), 0).label("total_assists"),
        func.coalesce(func.sum(PlayerMatchStats.yellow_cards), 0).label("total_yellow_cards"),
        func.coalesce(func.sum(PlayerMatchStats.red_cards), 0).label("total_red_cards"),
        func.round(func.avg(PlayerMatchStats.rating), 2).label("avg_rating")
    ).outerjoin(PlayerMatchStats, Player.player_id == PlayerMatchStats.player_id).filter(Player.player_id == player_id).group_by(Player.player_id).first()

    if not row:
        abort(404)
    return jsonify({
        "player_id": row.player_id,
        "first_name": row.first_name,
        "last_name": row.last_name,
        "matches_played": int(row.matches_played or 0),
        "total_goals": int(row.total_goals or 0),
        "total_assists": int(row.total_assists or 0),
        "total_yellow_cards": int(row.total_yellow_cards or 0),
        "total_red_cards": int(row.total_red_cards or 0),
        "avg_rating": float(row.avg_rating) if row.avg_rating is not None else None
    })

@app.route("/reports/league-table", methods=["GET"])
def league_table():
    """Query params: season_id, competition_id"""
    season_id = request.args.get("season_id", type=int)
    competition_id = request.args.get("competition_id", type=int)
    if not season_id or not competition_id:
        return jsonify({"error":"season_id and competition_id required as query params"}), 400

    sql = """
    WITH results AS (
      SELECT
        mf.season_id,
        mf.competition_id,
        mf.home_team_id AS team_id,
        CASE WHEN mf.home_score > mf.away_score THEN 3 WHEN mf.home_score = mf.away_score THEN 1 ELSE 0 END AS points,
        CASE WHEN mf.home_score > mf.away_score THEN 1 ELSE 0 END AS wins,
        CASE WHEN mf.home_score = mf.away_score THEN 1 ELSE 0 END AS draws,
        CASE WHEN mf.home_score < mf.away_score THEN 1 ELSE 0 END AS losses,
        mf.home_score AS goals_for,
        mf.away_score AS goals_against
      FROM match_fixtures mf
      WHERE mf.season_id = :season_id AND mf.competition_id = :competition_id
      UNION ALL
      SELECT
        mf.season_id,
        mf.competition_id,
        mf.away_team_id AS team_id,
        CASE WHEN mf.away_score > mf.home_score THEN 3 WHEN mf.away_score = mf.home_score THEN 1 ELSE 0 END AS points,
        CASE WHEN mf.away_score > mf.home_score THEN 1 ELSE 0 END AS wins,
        CASE WHEN mf.away_score = mf.home_score THEN 1 ELSE 0 END AS draws,
        CASE WHEN mf.away_score < mf.home_score THEN 1 ELSE 0 END AS losses,
        mf.away_score AS goals_for,
        mf.home_score AS goals_against
      FROM match_fixtures mf
      WHERE mf.season_id = :season_id AND mf.competition_id = :competition_id
    ),
    aggregated AS (
      SELECT team_id, SUM(points) AS points, SUM(wins) AS wins, SUM(draws) AS draws, SUM(losses) AS losses,
             SUM(goals_for) AS goals_for, SUM(goals_against) AS goals_against
      FROM results
      GROUP BY team_id
    )
    SELECT t.team_id, t.name, a.points, a.wins, a.draws, a.losses, a.goals_for, a.goals_against,
           (a.goals_for - a.goals_against) AS gd
    FROM aggregated a JOIN team t ON t.team_id = a.team_id
    ORDER BY a.points DESC, gd DESC, a.goals_for DESC
    """
    res = db.session.execute(text(sql), {"season_id": season_id, "competition_id": competition_id}).fetchall()
    out = []
    for r in res:
        out.append({
            "team_id": r.team_id,
            "team_name": r.name,
            "points": int(r.points or 0),
            "wins": int(r.wins or 0),
            "draws": int(r.draws or 0),
            "losses": int(r.losses or 0),
            "goals_for": int(r.goals_for or 0),
            "goals_against": int(r.goals_against or 0),
            "goal_difference": int((r.goals_for or 0) - (r.goals_against or 0))
        })
    return jsonify(out)

# ---- Basic health route ----
@app.route("/")
def index():
    return jsonify({"status":"ok","time":datetime.utcnow().isoformat()})

# ---- Run ----
if __name__ == "__main__":
    # Create DB if it doesn't exist
    with app.app_context():
        db.create_all()
    port = int(os.environ.get("PORT", 5050))
    app.run(host="0.0.0.0", port=port, debug=True)
