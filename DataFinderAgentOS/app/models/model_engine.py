# app/models/model_engine.py
import sqlite3
import json
from app.models.db import get_connection


class ModelRepository:
    @staticmethod
    def get_all_models(category="", page=1, page_size=6):
        offset = (page - 1) * page_size
        with get_connection() as conn:
            if category:
                count_row = conn.execute("SELECT COUNT(*) as cnt FROM models WHERE category=?", (category,)).fetchone()
                total = count_row["cnt"]
                rows = conn.execute(
                    "SELECT * FROM models WHERE category=? ORDER BY is_default DESC, id DESC LIMIT ? OFFSET ?",
                    (category, page_size, offset)
                ).fetchall()
            else:
                count_row = conn.execute("SELECT COUNT(*) as cnt FROM models").fetchone()
                total = count_row["cnt"]
                rows = conn.execute(
                    "SELECT * FROM models ORDER BY is_default DESC, id DESC LIMIT ? OFFSET ?",
                    (page_size, offset)
                ).fetchall()
            return [dict(r) for r in rows], total

    @staticmethod
    def get_model_by_id(model_id):
        with get_connection() as conn:
            row = conn.execute("SELECT * FROM models WHERE id=?", (model_id,)).fetchone()
            return dict(row) if row else None

    @staticmethod
    def get_default_model():
        with get_connection() as conn:
            row = conn.execute("SELECT * FROM models WHERE is_default=1 AND status=1 LIMIT 1").fetchone()
            return dict(row) if row else None

    @staticmethod
    def create_model(name, code, category, endpoint, api_key, description):
        try:
            with get_connection() as conn:
                conn.execute(
                    "INSERT INTO models (name, code, category, endpoint, api_key, description) VALUES (?,?,?,?,?,?)",
                    (name, code, category, endpoint, api_key, description)
                )
                conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    @staticmethod
    def update_model(model_id, name, category, endpoint, api_key, description, status):
        with get_connection() as conn:
            conn.execute(
                "UPDATE models SET name=?, category=?, endpoint=?, api_key=?, description=?, status=? WHERE id=?",
                (name, category, endpoint, api_key, description, status, model_id)
            )
            conn.commit()

    @staticmethod
    def update_model_settings(model_id, system_prompt, temperature, top_p, max_tokens, context_count):
        with get_connection() as conn:
            conn.execute(
                "UPDATE models SET system_prompt=?, temperature=?, top_p=?, max_tokens=?, context_count=? WHERE id=?",
                (system_prompt, temperature, top_p, max_tokens, context_count, model_id)
            )
            conn.commit()

    @staticmethod
    def set_default(model_id):
        with get_connection() as conn:
            conn.execute("UPDATE models SET is_default=0")
            conn.execute("UPDATE models SET is_default=1 WHERE id=?", (model_id,))
            conn.commit()

    @staticmethod
    def delete_model(model_id):
        with get_connection() as conn:
            conn.execute("DELETE FROM models WHERE id=?", (model_id,))
            conn.execute("DELETE FROM model_chat_logs WHERE model_id=?", (model_id,))
            conn.commit()

    @staticmethod
    def add_tokens(model_id, tokens):
        with get_connection() as conn:
            conn.execute(
                "UPDATE models SET total_tokens = total_tokens + ?, total_calls = total_calls + 1 WHERE id=?",
                (tokens, model_id)
            )
            conn.commit()


class ModelChatLogRepository:
    @staticmethod
    def get_recent_logs(model_id, limit=20):
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM model_chat_logs WHERE model_id=? ORDER BY id DESC LIMIT ?",
                (model_id, limit)
            ).fetchall()
            return [dict(r) for r in reversed(rows)]

    @staticmethod
    def add_log(model_id, role, content, tokens_used=0):
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO model_chat_logs (model_id, role, content, tokens_used) VALUES (?,?,?,?)",
                (model_id, role, content, tokens_used)
            )
            conn.commit()
