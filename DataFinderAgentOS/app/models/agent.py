# app/models/agent.py
import sqlite3
import json
from app.models.db import get_connection


class AgentRepository:
    @staticmethod
    def get_all_agents(keyword="", agent_type=0, page=1, page_size=10):
        offset = (page - 1) * page_size
        with get_connection() as conn:
            where_clauses = []
            params = []
            if keyword:
                where_clauses.append("a.name LIKE ?")
                params.append(f"%{keyword}%")
            if agent_type > 0:
                where_clauses.append("a.type = ?")
                params.append(agent_type)

            where_sql = "WHERE " + " AND ".join(where_clauses) if where_clauses else ""

            # 总数
            count_row = conn.execute(
                f"SELECT COUNT(*) as cnt FROM agents a {where_sql}", params
            ).fetchone()
            total = count_row["cnt"]

            # 分页数据
            rows = conn.execute(
                f"SELECT a.* FROM agents a {where_sql} ORDER BY a.id DESC LIMIT ? OFFSET ?",
                params + [page_size, offset]
            ).fetchall()

            return [dict(r) for r in rows], total

    @staticmethod
    def get_agent_by_id(agent_id):
        with get_connection() as conn:
            return conn.execute("SELECT * FROM agents WHERE id=?", (agent_id,)).fetchone()

    @staticmethod
    def get_agent_by_code(code):
        with get_connection() as conn:
            return conn.execute("SELECT * FROM agents WHERE code=?", (code,)).fetchone()

    @staticmethod
    def create_agent(name, code, agent_type, description="", avatar=""):
        try:
            with get_connection() as conn:
                cursor = conn.execute(
                    "INSERT INTO agents (name, code, type, description, avatar) VALUES (?, ?, ?, ?, ?)",
                    (name, code, agent_type, description, avatar)
                )
                conn.commit()
                return cursor.lastrowid
        except sqlite3.IntegrityError:
            return None

    @staticmethod
    def update_agent(agent_id, name, description, avatar, status):
        with get_connection() as conn:
            conn.execute(
                "UPDATE agents SET name=?, description=?, avatar=?, status=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                (name, description, avatar, status, agent_id)
            )
            conn.commit()
            return True

    @staticmethod
    def delete_agent(agent_id):
        with get_connection() as conn:
            conn.execute("DELETE FROM agents WHERE id=?", (agent_id,))
            conn.execute("DELETE FROM agent_llm_config WHERE agent_id=?", (agent_id,))
            conn.execute("DELETE FROM agent_api_config WHERE agent_id=?", (agent_id,))
            conn.execute("DELETE FROM agent_skills WHERE agent_id=?", (agent_id,))
            conn.commit()
            return True


class AgentLLMConfigRepository:
    @staticmethod
    def get_config(agent_id):
        with get_connection() as conn:
            row = conn.execute("SELECT * FROM agent_llm_config WHERE agent_id=?", (agent_id,)).fetchone()
            return dict(row) if row else None

    @staticmethod
    def save_config(agent_id, model_name, model_endpoint, system_prompt,
                    temperature, max_tokens, use_crawl4ai, crawl4ai_config):
        with get_connection() as conn:
            existing = conn.execute("SELECT id FROM agent_llm_config WHERE agent_id=?", (agent_id,)).fetchone()
            if existing:
                conn.execute(
                    "UPDATE agent_llm_config SET model_name=?, model_endpoint=?, system_prompt=?, "
                    "temperature=?, max_tokens=?, use_crawl4ai=?, crawl4ai_config=? WHERE agent_id=?",
                    (model_name, model_endpoint, system_prompt, temperature, max_tokens,
                     use_crawl4ai, crawl4ai_config, agent_id)
                )
            else:
                conn.execute(
                    "INSERT INTO agent_llm_config (agent_id, model_name, model_endpoint, system_prompt, "
                    "temperature, max_tokens, use_crawl4ai, crawl4ai_config) VALUES (?,?,?,?,?,?,?,?)",
                    (agent_id, model_name, model_endpoint, system_prompt, temperature, max_tokens,
                     use_crawl4ai, crawl4ai_config)
                )
            conn.commit()


class AgentAPIConfigRepository:
    @staticmethod
    def get_config(agent_id):
        with get_connection() as conn:
            row = conn.execute("SELECT * FROM agent_api_config WHERE agent_id=?", (agent_id,)).fetchone()
            return dict(row) if row else None

    @staticmethod
    def save_config(agent_id, method, endpoint, headers, params,
                    body_template, response_type, card_template, timeout):
        with get_connection() as conn:
            existing = conn.execute("SELECT id FROM agent_api_config WHERE agent_id=?", (agent_id,)).fetchone()
            if existing:
                conn.execute(
                    "UPDATE agent_api_config SET method=?, endpoint=?, headers=?, params=?, "
                    "body_template=?, response_type=?, card_template=?, timeout=? WHERE agent_id=?",
                    (method, endpoint, headers, params, body_template, response_type,
                     card_template, timeout, agent_id)
                )
            else:
                conn.execute(
                    "INSERT INTO agent_api_config (agent_id, method, endpoint, headers, params, "
                    "body_template, response_type, card_template, timeout) VALUES (?,?,?,?,?,?,?,?,?)",
                    (agent_id, method, endpoint, headers, params, body_template,
                     response_type, card_template, timeout)
                )
            conn.commit()


class AgentSkillRepository:
    @staticmethod
    def get_skills(agent_id):
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM agent_skills WHERE agent_id=? ORDER BY sort_order", (agent_id,)
            ).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def add_skill(agent_id, skill_name, skill_type, skill_config):
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO agent_skills (agent_id, skill_name, skill_type, skill_config) VALUES (?,?,?,?)",
                (agent_id, skill_name, skill_type, skill_config)
            )
            conn.commit()

    @staticmethod
    def delete_skill(skill_id):
        with get_connection() as conn:
            conn.execute("DELETE FROM agent_skills WHERE id=?", (skill_id,))
            conn.commit()

    @staticmethod
    def update_skill_status(skill_id, status):
        with get_connection() as conn:
            conn.execute("UPDATE agent_skills SET status=? WHERE id=?", (status, skill_id))
            conn.commit()


class AgentLogRepository:
    @staticmethod
    def get_logs(agent_id=0, page=1, page_size=20):
        offset = (page - 1) * page_size
        with get_connection() as conn:
            if agent_id > 0:
                rows = conn.execute(
                    "SELECT l.*, a.name as agent_name FROM agent_logs l "
                    "LEFT JOIN agents a ON l.agent_id = a.id "
                    "WHERE l.agent_id=? ORDER BY l.id DESC LIMIT ? OFFSET ?",
                    (agent_id, page_size, offset)
                ).fetchall()
                count_row = conn.execute(
                    "SELECT COUNT(*) as cnt FROM agent_logs WHERE agent_id=?", (agent_id,)
                ).fetchone()
            else:
                rows = conn.execute(
                    "SELECT l.*, a.name as agent_name FROM agent_logs l "
                    "LEFT JOIN agents a ON l.agent_id = a.id "
                    "ORDER BY l.id DESC LIMIT ? OFFSET ?",
                    (page_size, offset)
                ).fetchall()
                count_row = conn.execute("SELECT COUNT(*) as cnt FROM agent_logs").fetchone()
            return [dict(r) for r in rows], count_row["cnt"]

    @staticmethod
    def add_log(agent_id, caller, input_text, output_text, status, duration_ms):
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO agent_logs (agent_id, caller, input_text, output_text, status, duration_ms) "
                "VALUES (?,?,?,?,?,?)",
                (agent_id, caller, input_text, output_text, status, duration_ms)
            )
            conn.commit()
