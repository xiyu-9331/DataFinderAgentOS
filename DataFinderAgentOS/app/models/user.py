# app/models/user.py
import hashlib
import secrets
import sqlite3
from app.models.db import get_connection


def _hash_password(password: str, salt: bytes) -> str:
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return dk.hex()


class UserRepository:
    @staticmethod
    def create_user(username: str, password: str, role_id: int = 1) -> bool:
        salt = secrets.token_bytes(16)
        password_hash = _hash_password(password, salt)
        try:
            with get_connection() as conn:
                conn.execute(
                    "INSERT INTO users (username, password_hash, salt, role_id) VALUES (?, ?, ?, ?)",
                    (username, password_hash, salt.hex(), role_id)
                )
                conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    @staticmethod
    def get_user_by_username(username: str):
        with get_connection() as conn:
            cursor = conn.execute(
                "SELECT u.id, u.username, u.password_hash, u.salt, u.role_id, u.status, r.code as role_code, r.name as role_name "
                "FROM users u LEFT JOIN roles r ON u.role_id = r.id WHERE u.username=?",
                (username,)
            )
            return cursor.fetchone()

    @staticmethod
    def verify_user(username: str, password: str) -> bool:
        row = UserRepository.get_user_by_username(username)
        if not row:
            return False
        if row["status"] != 1:
            return False
        salt = bytes.fromhex(row["salt"])
        return _hash_password(password, salt) == row["password_hash"]

    @staticmethod
    def get_all_users(keyword: str = ""):
        with get_connection() as conn:
            if keyword:
                cursor = conn.execute(
                    "SELECT u.id, u.username, u.role_id, u.status, u.created_at, r.name as role_name "
                    "FROM users u LEFT JOIN roles r ON u.role_id = r.id "
                    "WHERE u.username LIKE ? ORDER BY u.id",
                    (f"%{keyword}%",)
                )
            else:
                cursor = conn.execute(
                    "SELECT u.id, u.username, u.role_id, u.status, u.created_at, r.name as role_name "
                    "FROM users u LEFT JOIN roles r ON u.role_id = r.id ORDER BY u.id"
                )
            return [dict(row) for row in cursor.fetchall()]

    @staticmethod
    def delete_user(user_id: int) -> bool:
        with get_connection() as conn:
            conn.execute("DELETE FROM users WHERE id=? AND username != 'admin'", (user_id,))
            conn.commit()
            return True

    @staticmethod
    def update_user(user_id: int, role_id: int, status: int) -> bool:
        with get_connection() as conn:
            conn.execute("UPDATE users SET role_id=?, status=? WHERE id=?",
                         (role_id, status, user_id))
            conn.commit()
            return True

    @staticmethod
    def get_user_count() -> int:
        with get_connection() as conn:
            cursor = conn.execute("SELECT COUNT(*) as cnt FROM users")
            return cursor.fetchone()["cnt"]


class RoleRepository:
    @staticmethod
    def get_all_roles():
        with get_connection() as conn:
            cursor = conn.execute("SELECT * FROM roles ORDER BY id")
            return [dict(row) for row in cursor.fetchall()]

    @staticmethod
    def create_role(name: str, code: str, description: str = "") -> bool:
        try:
            with get_connection() as conn:
                conn.execute("INSERT INTO roles (name, code, description) VALUES (?, ?, ?)",
                             (name, code, description))
                conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    @staticmethod
    def update_role(role_id: int, name: str, description: str, status: int) -> bool:
        with get_connection() as conn:
            conn.execute("UPDATE roles SET name=?, description=?, status=? WHERE id=?",
                         (name, description, status, role_id))
            conn.commit()
            return True

    @staticmethod
    def delete_role(role_id: int) -> bool:
        # 不允许删除默认角色
        if role_id in (1, 2):
            return False
        with get_connection() as conn:
            conn.execute("DELETE FROM roles WHERE id=?", (role_id,))
            conn.execute("DELETE FROM role_functions WHERE role_id=?", (role_id,))
            conn.execute("DELETE FROM menus WHERE role_id=?", (role_id,))
            conn.commit()
            return True


class FunctionRepository:
    @staticmethod
    def get_all_functions():
        with get_connection() as conn:
            cursor = conn.execute("SELECT * FROM functions ORDER BY sort_order")
            return [dict(row) for row in cursor.fetchall()]

    @staticmethod
    def create_function(name: str, code: str, url: str, icon: str, parent_id: int, sort_order: int) -> bool:
        try:
            with get_connection() as conn:
                conn.execute(
                    "INSERT INTO functions (name, code, url, icon, parent_id, sort_order) VALUES (?, ?, ?, ?, ?, ?)",
                    (name, code, url, icon, parent_id, sort_order))
                conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    @staticmethod
    def update_function(func_id: int, name: str, url: str, icon: str, status: int, sort_order: int) -> bool:
        with get_connection() as conn:
            conn.execute(
                "UPDATE functions SET name=?, url=?, icon=?, status=?, sort_order=? WHERE id=?",
                (name, url, icon, status, sort_order, func_id))
            conn.commit()
            return True

    @staticmethod
    def delete_function(func_id: int) -> bool:
        with get_connection() as conn:
            conn.execute("DELETE FROM functions WHERE id=?", (func_id,))
            conn.execute("DELETE FROM role_functions WHERE function_id=?", (func_id,))
            conn.execute("DELETE FROM menus WHERE function_id=?", (func_id,))
            conn.commit()
            return True

    @staticmethod
    def get_functions_by_role(role_id: int):
        with get_connection() as conn:
            cursor = conn.execute(
                "SELECT f.* FROM functions f "
                "INNER JOIN role_functions rf ON f.id = rf.function_id "
                "WHERE rf.role_id=? AND f.status=1 ORDER BY f.sort_order",
                (role_id,)
            )
            return [dict(row) for row in cursor.fetchall()]


class MenuRepository:
    @staticmethod
    def get_menus_by_role(role_id: int):
        with get_connection() as conn:
            cursor = conn.execute(
                "SELECT m.*, f.name, f.code, f.url, f.icon, f.parent_id, f.status as func_status "
                "FROM menus m INNER JOIN functions f ON m.function_id = f.id "
                "WHERE m.role_id=? AND f.status=1 ORDER BY m.sort_order",
                (role_id,)
            )
            return [dict(row) for row in cursor.fetchall()]

    @staticmethod
    def update_menu_order(role_id: int, function_id: int, sort_order: int):
        with get_connection() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO menus (role_id, function_id, sort_order) VALUES (?, ?, ?)",
                (role_id, function_id, sort_order))
            conn.commit()

    @staticmethod
    def sync_from_role_functions(role_id: int):
        """从角色功能关联同步菜单"""
        with get_connection() as conn:
            conn.execute("DELETE FROM menus WHERE role_id=?", (role_id,))
            funcs = conn.execute(
                "SELECT function_id FROM role_functions WHERE role_id=? ORDER BY function_id",
                (role_id,)
            ).fetchall()
            for i, f in enumerate(funcs):
                conn.execute("INSERT INTO menus (role_id, function_id, sort_order) VALUES (?, ?, ?)",
                             (role_id, f["function_id"], i + 1))
            conn.commit()
