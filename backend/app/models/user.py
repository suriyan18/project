from datetime import datetime

from app import _db


user_categories = _db.Table(
    "user_categories",
    _db.Column("user_id", _db.BigInteger().with_variant(_db.Integer, "sqlite"), _db.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    _db.Column("category_id", _db.SmallInteger, _db.ForeignKey("categories.id", ondelete="CASCADE"), primary_key=True),
)


class User(_db.Model):
    __tablename__ = "users"

    id = _db.Column(_db.BigInteger().with_variant(_db.Integer, "sqlite"), primary_key=True)
    email = _db.Column(_db.String(255), unique=True, nullable=False)
    password_hash = _db.Column(_db.String(255), nullable=False)
    full_name = _db.Column(_db.String(150), nullable=False)
    is_active = _db.Column(_db.Boolean, nullable=False, default=True)
    created_at = _db.Column(_db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = _db.Column(_db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    profile = _db.relationship("Profile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    categories = _db.relationship("Category", secondary=user_categories, back_populates="users")


class Profile(_db.Model):
    __tablename__ = "profiles"

    id = _db.Column(_db.BigInteger().with_variant(_db.Integer, "sqlite"), primary_key=True)
    user_id = _db.Column(_db.BigInteger().with_variant(_db.Integer, "sqlite"), _db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    date_of_birth = _db.Column(_db.Date, nullable=True)
    timezone = _db.Column(_db.String(64), nullable=False, default="UTC")
    primary_goal = _db.Column(_db.String(255), nullable=True)

    user = _db.relationship("User", back_populates="profile")


class Category(_db.Model):
    __tablename__ = "categories"

    id = _db.Column(_db.Integer, primary_key=True, autoincrement=True)
    name = _db.Column(_db.String(50), unique=True, nullable=False)
    users = _db.relationship("User", secondary=user_categories, back_populates="categories")
