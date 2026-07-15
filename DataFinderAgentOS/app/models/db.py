# app/models/db.py
import sqlite3
import os

DB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'database')
DB_PATH = os.environ.get(
    "DATAFINDER_DB_PATH",
    os.path.join(DB_DIR, 'finderos.db')
)


def get_connection():
    if not os.path.exists(DB_DIR):
        os.makedirs(DB_DIR)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_connection() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                role_id INTEGER DEFAULT 1,
                status INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS roles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                code TEXT UNIQUE NOT NULL,
                description TEXT DEFAULT '',
                status INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS functions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                code TEXT UNIQUE NOT NULL,
                url TEXT DEFAULT '',
                icon TEXT DEFAULT '',
                parent_id INTEGER DEFAULT 0,
                status INTEGER DEFAULT 1,
                sort_order INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS role_functions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role_id INTEGER NOT NULL,
                function_id INTEGER NOT NULL,
                UNIQUE(role_id, function_id)
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS menus (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role_id INTEGER NOT NULL,
                function_id INTEGER NOT NULL,
                sort_order INTEGER DEFAULT 0,
                UNIQUE(role_id, function_id)
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS agents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                code TEXT UNIQUE NOT NULL,
                type INTEGER NOT NULL DEFAULT 1,
                description TEXT DEFAULT '',
                avatar TEXT DEFAULT '',
                status INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS agent_llm_config (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_id INTEGER UNIQUE NOT NULL,
                model_name TEXT DEFAULT '',
                model_endpoint TEXT DEFAULT '',
                system_prompt TEXT DEFAULT '',
                temperature REAL DEFAULT 0.7,
                max_tokens INTEGER DEFAULT 2048,
                use_crawl4ai INTEGER DEFAULT 0,
                crawl4ai_config TEXT DEFAULT ''
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS agent_skills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_id INTEGER NOT NULL,
                skill_name TEXT NOT NULL,
                skill_type TEXT DEFAULT 'builtin',
                skill_config TEXT DEFAULT '',
                status INTEGER DEFAULT 1,
                sort_order INTEGER DEFAULT 0
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS agent_api_config (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_id INTEGER UNIQUE NOT NULL,
                method TEXT DEFAULT 'GET',
                endpoint TEXT DEFAULT '',
                headers TEXT DEFAULT '{}',
                params TEXT DEFAULT '{}',
                body_template TEXT DEFAULT '',
                response_type TEXT DEFAULT 'json',
                card_template TEXT DEFAULT '',
                timeout INTEGER DEFAULT 30
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS agent_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_id INTEGER NOT NULL,
                caller TEXT DEFAULT '',
                input_text TEXT DEFAULT '',
                output_text TEXT DEFAULT '',
                status TEXT DEFAULT 'success',
                duration_ms INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS sources (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                url TEXT NOT NULL,
                method TEXT DEFAULT 'GET',
                headers TEXT DEFAULT '{}',
                params TEXT DEFAULT '{}',
                description TEXT DEFAULT '',
                status INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS collect_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_id INTEGER NOT NULL,
                keyword TEXT DEFAULT '',
                title TEXT DEFAULT '',
                summary TEXT DEFAULT '',
                url TEXT DEFAULT '',
                image TEXT DEFAULT '',
                raw_data TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS models (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                code TEXT UNIQUE NOT NULL,
                category TEXT DEFAULT 'text',
                endpoint TEXT DEFAULT '',
                api_key TEXT DEFAULT '',
                system_prompt TEXT DEFAULT '',
                temperature REAL DEFAULT 0.7,
                top_p REAL DEFAULT 0.9,
                max_tokens INTEGER DEFAULT 2048,
                context_count INTEGER DEFAULT 10,
                is_default INTEGER DEFAULT 0,
                status INTEGER DEFAULT 1,
                total_tokens INTEGER DEFAULT 0,
                total_calls INTEGER DEFAULT 0,
                description TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS model_chat_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                model_id INTEGER NOT NULL,
                role TEXT DEFAULT 'user',
                content TEXT DEFAULT '',
                tokens_used INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS chat_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT DEFAULT '新对话',
                model_id INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS chat_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                role TEXT DEFAULT 'user',
                content TEXT DEFAULT '',
                agent_code TEXT DEFAULT '',
                tokens_used INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                status TEXT DEFAULT 'pending',
                agent_code TEXT DEFAULT '',
                result TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                finished_at TIMESTAMP
            )
        ''')
        conn.commit()

        # 初始化默认角色
        default_roles = [
            ("普通用户", "user", "只能登录前台-用户侧"),
            ("系统管理员", "admin", "只能登录后台-后台管理系统"),
            ("数据分析师", "analyst", "可使用数据仓库和模型引擎"),
            ("采集运维员", "collector", "可管理瞭望采集和瞭源"),
        ]
        for name, code, desc in default_roles:
            try:
                conn.execute("INSERT INTO roles (name, code, description) VALUES (?, ?, ?)",
                             (name, code, desc))
            except sqlite3.IntegrityError:
                pass
        conn.commit()

        # 初始化功能模块
        default_functions = [
            ("系统管理", "system", "", "layui-icon-set", 0, 1, 1),
            ("用户管理", "user_manage", "/admin/users", "layui-icon-user", 1, 1, 2),
            ("角色管理", "role_manage", "/admin/roles", "layui-icon-group", 1, 1, 3),
            ("功能管理", "func_manage", "/admin/functions", "layui-icon-app", 1, 1, 4),
            ("菜单管理", "menu_manage", "/admin/menus", "layui-icon-menu-fill", 1, 1, 5),
            ("瞭望采集", "watch_collect", "", "layui-icon-wifi", 0, 1, 10),
            ("瞭望管理", "watch_manage", "/admin/watch", "layui-icon-search", 6, 1, 11),
            ("瞭源管理", "source_manage_page", "/admin/sources_manage", "layui-icon-link", 6, 1, 12),
            ("采集任务", "collect_task", "/admin/collect/tasks", "layui-icon-timer", 6, 1, 13),
            ("采集规则", "collect_rule", "/admin/collect/rules", "layui-icon-file", 6, 1, 14),
            ("采集日志", "collect_log", "/admin/collect/logs", "layui-icon-log", 6, 1, 15),
            ("瞭源管理", "source_manage", "", "layui-icon-link", 0, 1, 20),
            ("数据源配置", "source_config", "/admin/sources/config", "layui-icon-set-fill", 12, 1, 21),
            ("数据源监控", "source_monitor", "/admin/sources/monitor", "layui-icon-chart", 12, 1, 22),
            ("接口管理", "source_api", "/admin/sources/api", "layui-icon-code-circle", 12, 1, 23),
            ("数据仓库", "data_warehouse", "", "layui-icon-template", 0, 1, 30),
            ("数据表管理", "dw_tables", "/admin/warehouse/tables", "layui-icon-table", 16, 1, 31),
            ("数据质量", "dw_quality", "/admin/warehouse/quality", "layui-icon-vercode", 16, 1, 32),
            ("ETL任务", "dw_etl", "/admin/warehouse/etl", "layui-icon-transfer", 16, 1, 33),
            ("模型引擎", "model_engine", "", "layui-icon-engine", 0, 1, 40),
            ("模型管理", "model_manage", "/admin/model_engine", "layui-icon-component", 20, 1, 41),
            ("训练任务", "model_train", "/admin/models/train", "layui-icon-loading-1", 20, 1, 42),
            ("推理服务", "model_inference", "/admin/models/inference", "layui-icon-dialogue", 20, 1, 43),
            ("数字员工", "digital_agent", "", "layui-icon-dialogue", 0, 1, 50),
            ("员工管理", "agent_manage", "/admin/agents", "layui-icon-friends", 24, 1, 51),
            ("员工日志", "agent_logs", "/admin/agents/logs", "layui-icon-log", 24, 1, 52),
        ]
        for f in default_functions:
            try:
                conn.execute(
                    "INSERT INTO functions (name, code, url, icon, parent_id, status, sort_order) VALUES (?,?,?,?,?,?,?)",
                    f)
            except sqlite3.IntegrityError:
                pass
        conn.commit()

        # 给管理员角色分配所有功能
        try:
            funcs = conn.execute("SELECT id FROM functions").fetchall()
            for func in funcs:
                try:
                    conn.execute("INSERT INTO role_functions (role_id, function_id) VALUES (?, ?)",
                                 (2, func["id"]))
                    conn.execute("INSERT INTO menus (role_id, function_id, sort_order) VALUES (?, ?, ?)",
                                 (2, func["id"], func["id"]))
                except sqlite3.IntegrityError:
                    pass
            conn.commit()
        except:
            pass
