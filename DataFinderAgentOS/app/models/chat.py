# app/models/chat.py
import json
import urllib.request
import time
from app.models.db import get_connection
from app.models.model_engine import ModelRepository
from app.models.agent import AgentRepository, AgentLLMConfigRepository, AgentAPIConfigRepository, AgentLogRepository


class ChatSessionRepository:
    @staticmethod
    def create_session(user_id, title="新对话", model_id=0):
        with get_connection() as conn:
            cursor = conn.execute(
                "INSERT INTO chat_sessions (user_id, title, model_id) VALUES (?,?,?)",
                (user_id, title, model_id)
            )
            conn.commit()
            return cursor.lastrowid

    @staticmethod
    def get_user_sessions(user_id, limit=20):
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM chat_sessions WHERE user_id=? ORDER BY id DESC LIMIT ?",
                (user_id, limit)
            ).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def get_session(session_id):
        with get_connection() as conn:
            row = conn.execute("SELECT * FROM chat_sessions WHERE id=?", (session_id,)).fetchone()
            return dict(row) if row else None


class ChatMessageRepository:
    @staticmethod
    def add_message(session_id, role, content, agent_code="", tokens_used=0):
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO chat_messages (session_id, role, content, agent_code, tokens_used) VALUES (?,?,?,?,?)",
                (session_id, role, content, agent_code, tokens_used)
            )
            conn.commit()

    @staticmethod
    def get_messages(session_id, limit=50):
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM chat_messages WHERE session_id=? ORDER BY id LIMIT ?",
                (session_id, limit)
            ).fetchall()
            return [dict(r) for r in rows]


class TaskRepository:
    @staticmethod
    def create_task(user_id, title, description="", agent_code=""):
        with get_connection() as conn:
            cursor = conn.execute(
                "INSERT INTO tasks (user_id, title, description, agent_code) VALUES (?,?,?,?)",
                (user_id, title, description, agent_code)
            )
            conn.commit()
            return cursor.lastrowid

    @staticmethod
    def get_user_tasks(user_id, page=1, page_size=10):
        offset = (page - 1) * page_size
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM tasks WHERE user_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
                (user_id, page_size, offset)
            ).fetchall()
            count = conn.execute("SELECT COUNT(*) as cnt FROM tasks WHERE user_id=?", (user_id,)).fetchone()["cnt"]
            return [dict(r) for r in rows], count

    @staticmethod
    def update_task(task_id, status, result=""):
        with get_connection() as conn:
            conn.execute(
                "UPDATE tasks SET status=?, result=?, finished_at=CURRENT_TIMESTAMP WHERE id=?",
                (status, result, task_id)
            )
            conn.commit()


class ChatService:
    """前台智能问数核心服务"""

    @staticmethod
    def process_message(user_id, session_id, message):
        """处理用户消息，支持@数字员工调度"""

        # 检查是否@了数字员工
        agent_code = ""
        actual_message = message
        if message.startswith("@"):
            parts = message.split(" ", 1)
            agent_code = parts[0][1:]  # 去掉@
            actual_message = parts[1] if len(parts) > 1 else ""

        # 保存用户消息
        ChatMessageRepository.add_message(session_id, "user", message, agent_code)

        if agent_code:
            # 调度数字员工
            return ChatService._call_agent(agent_code, actual_message, user_id)
        else:
            # 使用默认模型回答
            return ChatService._call_default_model(actual_message, session_id)

    @staticmethod
    def _call_agent(agent_code, message, user_id):
        """调用数字员工"""
        agent = AgentRepository.get_agent_by_code(agent_code)
        if not agent:
            return {"type": "text", "content": f"未找到数字员工 @{agent_code}，请检查编码是否正确。"}

        if agent["status"] != 1:
            return {"type": "text", "content": f"数字员工 @{agent_code} 已禁用。"}

        start = time.time()

        if agent["type"] == 1:
            # LLM型
            result = ChatService._call_llm_agent(agent, message)
        else:
            # API型
            result = ChatService._call_api_agent(agent, message)

        duration = int((time.time() - start) * 1000)
        AgentLogRepository.add_log(agent["id"], f"user_{user_id}", message, result["content"], "success", duration)

        return result

    @staticmethod
    def _call_llm_agent(agent, message):
        """调用LLM型数字员工"""
        config = AgentLLMConfigRepository.get_config(agent["id"])
        if not config or not config["model_endpoint"]:
            # 尝试使用系统默认模型
            default_model = ModelRepository.get_default_model()
            if default_model:
                endpoint = default_model["endpoint"]
                api_key = default_model["api_key"]
                model_code = default_model["code"]
            else:
                return {"type": "text", "content": f"[{agent['name']}] 未配置模型且系统无默认模型，无法响应。"}
        else:
            endpoint = config["model_endpoint"]
            api_key = ""  # LLM config 暂无独立key，用默认模型的
            model_code = config["model_name"]
            default_model = ModelRepository.get_default_model()
            if default_model:
                api_key = default_model["api_key"]

        system_prompt = config["system_prompt"] if config else f"你是{agent['name']}，{agent['description']}"

        try:
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": message}
            ]
            body = json.dumps({
                "model": model_code,
                "messages": messages,
                "temperature": config["temperature"] if config else 0.7,
                "max_tokens": config["max_tokens"] if config else 2048,
                "stream": False
            }).encode("utf-8")

            headers = {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}
            req = urllib.request.Request(endpoint + "/chat/completions", data=body, headers=headers, method="POST")

            with urllib.request.urlopen(req, timeout=60) as resp:
                result = json.loads(resp.read().decode("utf-8"))

            content = result["choices"][0]["message"]["content"]
            tokens = result.get("usage", {}).get("total_tokens", 0)

            return {"type": "text", "content": content, "tokens": tokens, "agent": agent["name"]}

        except Exception as e:
            return {"type": "text", "content": f"[{agent['name']}] 调用失败: {str(e)}"}

    @staticmethod
    def _call_api_agent(agent, message):
        """调用API型数字员工"""
        config = AgentAPIConfigRepository.get_config(agent["id"])
        if not config or not config["endpoint"]:
            return {"type": "text", "content": f"[{agent['name']}] 未配置API接口。"}

        try:
            import urllib.parse
            headers = json.loads(config["headers"]) if config["headers"] else {}
            params = json.loads(config["params"]) if config["params"] else {}

            # 替换占位符
            endpoint = config["endpoint"].replace("{input}", urllib.parse.quote(message))
            for k, v in params.items():
                if isinstance(v, str):
                    params[k] = v.replace("{input}", message)

            url = endpoint
            if config["method"] == "GET" and params:
                url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(params)

            req = urllib.request.Request(url, headers=headers, method=config["method"])
            if config["method"] == "POST":
                body_tpl = config["body_template"].replace("{input}", message) if config["body_template"] else json.dumps(params)
                req.data = body_tpl.encode("utf-8")
                if "Content-Type" not in headers:
                    req.add_header("Content-Type", "application/json")

            with urllib.request.urlopen(req, timeout=config["timeout"]) as resp:
                raw = resp.read().decode("utf-8")

            # 根据响应类型处理
            if config["response_type"] == "json":
                try:
                    data = json.loads(raw)
                    content = json.dumps(data, ensure_ascii=False, indent=2)
                except:
                    content = raw[:2000]
                return {"type": "json", "content": content, "agent": agent["name"]}

            elif config["response_type"] == "card":
                try:
                    data = json.loads(raw)
                    card_html = config["card_template"]
                    if isinstance(data, dict):
                        for k, v in data.items():
                            card_html = card_html.replace("{data." + k + "}", str(v))
                    content = card_html
                except:
                    content = raw[:2000]
                return {"type": "card", "content": content, "agent": agent["name"]}

            else:
                return {"type": "text", "content": raw[:2000], "agent": agent["name"]}

        except Exception as e:
            return {"type": "text", "content": f"[{agent['name']}] API调用失败: {str(e)}"}

    @staticmethod
    def _call_default_model(message, session_id):
        """使用默认模型回答"""
        model = ModelRepository.get_default_model()
        if not model:
            return {"type": "text", "content": "系统未配置默认模型，请联系管理员在模型引擎中设置默认模型。"}

        try:
            # 获取历史消息作为上下文
            history = ChatMessageRepository.get_messages(session_id, model["context_count"])
            messages = []
            if model["system_prompt"]:
                messages.append({"role": "system", "content": model["system_prompt"]})
            for msg in history:
                messages.append({"role": msg["role"], "content": msg["content"]})

            body = json.dumps({
                "model": model["code"],
                "messages": messages,
                "temperature": model["temperature"],
                "top_p": model["top_p"],
                "max_tokens": model["max_tokens"],
                "stream": False
            }).encode("utf-8")

            headers = {"Content-Type": "application/json", "Authorization": f"Bearer {model['api_key']}"}
            req = urllib.request.Request(model["endpoint"] + "/chat/completions", data=body, headers=headers, method="POST")

            with urllib.request.urlopen(req, timeout=60) as resp:
                result = json.loads(resp.read().decode("utf-8"))

            content = result["choices"][0]["message"]["content"]
            tokens = result.get("usage", {}).get("total_tokens", 0)
            ModelRepository.add_tokens(model["id"], tokens)

            return {"type": "text", "content": content, "tokens": tokens}

        except Exception as e:
            return {"type": "text", "content": f"模型调用失败: {str(e)}"}
