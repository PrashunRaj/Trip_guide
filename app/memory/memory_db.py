"""
SQLite database helper for the Travel Planner.

Creates and manages the local SQLite database for:
- User preferences (auto-fill on next session)
- Trip history (past itineraries)
"""

import sqlite3
import logging
import os

from app.config.settings import SQLITE_DB_PATH

logger = logging.getLogger("ai-trip-planner")


def _get_connection() -> sqlite3.Connection:
    """Get a SQLite connection, creating the DB file if needed."""
    os.makedirs(os.path.dirname(SQLITE_DB_PATH), exist_ok=True)
    conn = sqlite3.connect(SQLITE_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't exist."""
    conn = _get_connection()
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS user_preferences (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_name TEXT DEFAULT 'default',
                destination TEXT,
                budget INTEGER DEFAULT 1500,
                interests TEXT,
                travel_style TEXT DEFAULT 'comfort',
                dietary_needs TEXT DEFAULT '',
                dates TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS trip_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_name TEXT DEFAULT 'default',
                destination TEXT,
                dates TEXT,
                budget INTEGER,
                travel_style TEXT,
                itinerary TEXT,
                weather_summary TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        conn.commit()
        logger.info("[Memory DB] Tables initialized")
    except Exception as e:
        logger.error(f"[Memory DB] Init failed: {e}")
    finally:
        conn.close()


def save_preferences(
    user_name: str,
    destination: str,
    budget: int,
    interests: list[str],
    travel_style: str = "comfort",
    dietary_needs: str = "",
    dates: str = "",
):
    """Save or update user preferences."""
    conn = _get_connection()
    try:
        # Check if user exists
        existing = conn.execute(
            "SELECT id FROM user_preferences WHERE user_name = ?",
            (user_name,),
        ).fetchone()

        interests_str = ",".join(interests)

        if existing:
            conn.execute(
                """UPDATE user_preferences
                   SET destination=?, budget=?, interests=?, travel_style=?,
                       dietary_needs=?, dates=?, updated_at=CURRENT_TIMESTAMP
                   WHERE user_name=?""",
                (destination, budget, interests_str, travel_style,
                 dietary_needs, dates, user_name),
            )
        else:
            conn.execute(
                """INSERT INTO user_preferences
                   (user_name, destination, budget, interests, travel_style,
                    dietary_needs, dates)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (user_name, destination, budget, interests_str, travel_style,
                 dietary_needs, dates),
            )

        conn.commit()
        logger.info(f"[Memory DB] Preferences saved for '{user_name}'")
    except Exception as e:
        logger.error(f"[Memory DB] Save preferences failed: {e}")
    finally:
        conn.close()


def load_preferences(user_name: str = "default") -> dict | None:
    """Load last saved preferences for a user."""
    conn = _get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM user_preferences WHERE user_name = ? ORDER BY updated_at DESC LIMIT 1",
            (user_name,),
        ).fetchone()

        if not row:
            return None

        return {
            "destination": row["destination"] or "",
            "budget": row["budget"] or 1500,
            "interests": row["interests"].split(",") if row["interests"] else [],
            "travel_style": row["travel_style"] or "comfort",
            "dietary_needs": row["dietary_needs"] or "",
            "dates": row["dates"] or "",
        }
    except Exception as e:
        logger.error(f"[Memory DB] Load preferences failed: {e}")
        return None
    finally:
        conn.close()


def save_trip(
    user_name: str,
    destination: str,
    dates: str,
    budget: int,
    travel_style: str,
    itinerary: str,
    weather_summary: str = "",
):
    """Save a completed trip to history."""
    conn = _get_connection()
    try:
        conn.execute(
            """INSERT INTO trip_history
               (user_name, destination, dates, budget, travel_style,
                itinerary, weather_summary)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (user_name, destination, dates, budget, travel_style,
             itinerary, weather_summary),
        )
        conn.commit()
        logger.info(f"[Memory DB] Trip saved for '{user_name}' → {destination}")
    except Exception as e:
        logger.error(f"[Memory DB] Save trip failed: {e}")
    finally:
        conn.close()


def load_trip_history(user_name: str = "default", limit: int = 10) -> list[dict]:
    """Load past trips for a user."""
    conn = _get_connection()
    try:
        rows = conn.execute(
            """SELECT destination, dates, budget, travel_style, itinerary,
                      weather_summary, created_at
               FROM trip_history
               WHERE user_name = ?
               ORDER BY created_at DESC
               LIMIT ?""",
            (user_name, limit),
        ).fetchall()

        return [dict(row) for row in rows]
    except Exception as e:
        logger.error(f"[Memory DB] Load history failed: {e}")
        return []
    finally:
        conn.close()
