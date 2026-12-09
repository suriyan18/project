from flask import Blueprint, jsonify
from sqlalchemy import text

from app import _db

health_bp = Blueprint("health", __name__, url_prefix="/api")


@health_bp.get("/health")
def health():
    try:
        with _db.engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        database_status = "connected"
        status_code = 200
    except Exception:
        database_status = "unavailable"
        status_code = 503

    return jsonify({
        "app": "MindMotion AI",
        "status": "ready" if database_status == "connected" else "degraded",
        "database": database_status,
    }), status_code
