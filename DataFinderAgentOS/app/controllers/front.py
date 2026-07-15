# app/controllers/front.py
import tornado.web
import json
from app.controllers.base import BaseHandler
from app.models.chat import ChatSessionRepository, ChatMessageRepository, ChatService, TaskRepository
from app.models.model_engine import ModelRepository
from app.models.agent import AgentRepository


class FrontIndexHandler(BaseHandler):
    """前台主页"""
    @tornado.web.authenticated
    def get(self):
        user_id = int(self.current_user)
        username = self.get_current_username()
        sessions = ChatSessionRepository.get_user_sessions(user_id, 20)
        agents = []
        try:
            from app.models.db import get_connection
            with get_connection() as conn:
                rows = conn.execute("SELECT id, name, code, type, description FROM agents WHERE status=1").fetchall()
                agents = [dict(r) for r in rows]
        except:
            pass
        default_model = ModelRepository.get_default_model()
        models, _ = ModelRepository.get_all_models("", 1, 20)
        self.render("front_index.html", username=username, user_id=user_id,
                    sessions=sessions, agents=agents, default_model=default_model, models=models)


class FrontNewSessionHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        user_id = int(self.current_user)
        model_id = int(self.get_argument("model_id", 0))
        session_id = ChatSessionRepository.create_session(user_id, "新对话", model_id)
        self.write(json.dumps({"code": 0, "session_id": session_id}))


class FrontGetMessagesHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        session_id = int(self.get_argument("session_id", 0))
        messages = ChatMessageRepository.get_messages(session_id, 50)
        self.write(json.dumps({"code": 0, "data": messages}, ensure_ascii=False))


class FrontSendMessageHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        user_id = int(self.current_user)
        session_id = int(self.get_argument("session_id", 0))
        message = self.get_argument("message", "").strip()

        if not message:
            self.write(json.dumps({"code": 1, "msg": "消息不能为空"}))
            return

        # 如果没有session，创建一个
        if session_id <= 0:
            session_id = ChatSessionRepository.create_session(user_id, message[:20])

        result = ChatService.process_message(user_id, session_id, message)

        # 保存助手回复
        agent_code = ""
        if message.startswith("@"):
            parts = message.split(" ", 1)
            agent_code = parts[0][1:]

        ChatMessageRepository.add_message(
            session_id, "assistant", result["content"],
            agent_code, result.get("tokens", 0)
        )

        result["session_id"] = session_id
        result["code"] = 0
        self.write(json.dumps(result, ensure_ascii=False))


class FrontTasksHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        user_id = int(self.current_user)
        username = self.get_current_username()
        page = int(self.get_argument("page", 1))
        tasks, total = TaskRepository.get_user_tasks(user_id, page, 10)
        total_pages = (total + 9) // 10
        self.render("front_tasks.html", username=username, tasks=tasks,
                    total=total, page=page, total_pages=total_pages)


class FrontCreateTaskHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        user_id = int(self.current_user)
        title = self.get_argument("title", "").strip()
        description = self.get_argument("description", "").strip()
        agent_code = self.get_argument("agent_code", "").strip()
        if not title:
            self.write(json.dumps({"code": 1, "msg": "标题不能为空"}))
            return
        task_id = TaskRepository.create_task(user_id, title, description, agent_code)

        # 如果指定了数字员工，自动执行
        if agent_code:
            result = ChatService._call_agent(agent_code, f"{title} {description}", user_id)
            TaskRepository.update_task(task_id, "done", result["content"])

        self.write(json.dumps({"code": 0, "msg": "任务已创建", "id": task_id}))


class FrontSwitchModelHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        """用户切换当前使用的模型（仅影响当前会话）"""
        model_id = int(self.get_argument("model_id", 0))
        model = ModelRepository.get_model_by_id(model_id)
        if model:
            self.set_secure_cookie("current_model_id", str(model_id))
            self.write(json.dumps({"code": 0, "msg": f"已切换到 {model['name']}"}))
        else:
            self.write(json.dumps({"code": 1, "msg": "模型不存在"}))
