# app/controllers/model_ctrl.py
import tornado.web
import json
import urllib.request
import time
from app.controllers.base import BaseHandler
from app.models.model_engine import ModelRepository, ModelChatLogRepository
from app.models.user import MenuRepository


class AdminModelsEngineHandler(BaseHandler):
    """模型引擎 - 橱窗列表"""
    @tornado.web.authenticated
    def get(self):
        if self.get_current_role() != "admin":
            self.redirect("/admin/login")
            return
        username = self.get_current_username()
        role_id = self.get_current_role_id()
        menus = MenuRepository.get_menus_by_role(role_id)
        category = self.get_argument("category", "")
        page = int(self.get_argument("page", 1))
        models, total = ModelRepository.get_all_models(category, page, 6)
        total_pages = (total + 5) // 6
        self.render("admin/model_engine.html", username=username, menus=menus,
                    models=models, total=total, page=page, total_pages=total_pages, category=category)


class AdminModelAddHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        name = self.get_argument("name", "").strip()
        code = self.get_argument("code", "").strip()
        category = self.get_argument("category", "text").strip()
        endpoint = self.get_argument("endpoint", "").strip()
        api_key = self.get_argument("api_key", "").strip()
        description = self.get_argument("description", "").strip()
        if ModelRepository.create_model(name, code, category, endpoint, api_key, description):
            self.write(json.dumps({"code": 0, "msg": "添加成功"}))
        else:
            self.write(json.dumps({"code": 1, "msg": "模型编码已存在"}))


class AdminModelUpdateHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        model_id = int(self.get_argument("id", 0))
        name = self.get_argument("name", "").strip()
        category = self.get_argument("category", "text").strip()
        endpoint = self.get_argument("endpoint", "").strip()
        api_key = self.get_argument("api_key", "").strip()
        description = self.get_argument("description", "").strip()
        status = int(self.get_argument("status", 1))
        ModelRepository.update_model(model_id, name, category, endpoint, api_key, description, status)
        self.write(json.dumps({"code": 0, "msg": "更新成功"}))


class AdminModelDeleteHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        model_id = int(self.get_argument("id", 0))
        ModelRepository.delete_model(model_id)
        self.write(json.dumps({"code": 0, "msg": "删除成功"}))


class AdminModelSettingsHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        model_id = int(self.get_argument("id", 0))
        system_prompt = self.get_argument("system_prompt", "").strip()
        temperature = float(self.get_argument("temperature", 0.7))
        top_p = float(self.get_argument("top_p", 0.9))
        max_tokens = int(self.get_argument("max_tokens", 2048))
        context_count = int(self.get_argument("context_count", 10))
        ModelRepository.update_model_settings(model_id, system_prompt, temperature, top_p, max_tokens, context_count)
        self.write(json.dumps({"code": 0, "msg": "设置已保存"}))


class AdminModelSetDefaultHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        model_id = int(self.get_argument("id", 0))
        ModelRepository.set_default(model_id)
        self.write(json.dumps({"code": 0, "msg": "已设为默认模型"}))


class AdminModelChatHandler(BaseHandler):
    """模型对话页面"""
    @tornado.web.authenticated
    def get(self):
        if self.get_current_role() != "admin":
            self.redirect("/admin/login")
            return
        model_id = int(self.get_argument("id", 0))
        model = ModelRepository.get_model_by_id(model_id)
        if not model:
            self.redirect("/admin/model_engine")
            return
        username = self.get_current_username()
        role_id = self.get_current_role_id()
        menus = MenuRepository.get_menus_by_role(role_id)
        logs = ModelChatLogRepository.get_recent_logs(model_id, model["context_count"])
        self.render("admin/model_chat.html", username=username, menus=menus, model=model, logs=logs)


class AdminModelChatSendHandler(BaseHandler):
    """发送对话（SSE流式响应）"""
    @tornado.web.authenticated
    def post(self):
        model_id = int(self.get_argument("id", 0))
        message = self.get_argument("message", "").strip()

        model = ModelRepository.get_model_by_id(model_id)
        if not model:
            self.write(json.dumps({"code": 1, "msg": "模型不存在"}))
            return

        # 记录用户消息
        ModelChatLogRepository.add_log(model_id, "user", message, 0)

        # 调用模型API（OpenAI范式）
        try:
            # 构建消息列表
            history = ModelChatLogRepository.get_recent_logs(model_id, model["context_count"])
            messages = []
            if model["system_prompt"]:
                messages.append({"role": "system", "content": model["system_prompt"]})
            for log in history:
                messages.append({"role": log["role"], "content": log["content"]})

            # 发起请求
            request_body = json.dumps({
                "model": model["code"],
                "messages": messages,
                "temperature": model["temperature"],
                "top_p": model["top_p"],
                "max_tokens": model["max_tokens"],
                "stream": False
            }).encode("utf-8")

            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {model['api_key']}"
            }

            req = urllib.request.Request(
                model["endpoint"] + "/chat/completions",
                data=request_body,
                headers=headers,
                method="POST"
            )

            start = time.time()
            with urllib.request.urlopen(req, timeout=60) as resp:
                result = json.loads(resp.read().decode("utf-8"))

            duration = int((time.time() - start) * 1000)

            # 解析响应
            assistant_msg = result["choices"][0]["message"]["content"]
            tokens_used = result.get("usage", {}).get("total_tokens", 0)

            # 记录助手消息
            ModelChatLogRepository.add_log(model_id, "assistant", assistant_msg, tokens_used)
            ModelRepository.add_tokens(model_id, tokens_used)

            self.write(json.dumps({
                "code": 0,
                "data": {
                    "content": assistant_msg,
                    "tokens": tokens_used,
                    "duration": duration
                }
            }, ensure_ascii=False))

        except Exception as e:
            error_msg = f"调用失败: {str(e)}"
            ModelChatLogRepository.add_log(model_id, "assistant", error_msg, 0)
            self.write(json.dumps({"code": 1, "msg": error_msg}))
