# app/controllers/agent.py
import tornado.web
import json
from app.controllers.base import BaseHandler
from app.models.agent import (
    AgentRepository, AgentLLMConfigRepository,
    AgentAPIConfigRepository, AgentSkillRepository, AgentLogRepository
)
from app.models.user import MenuRepository


class AdminAgentsHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        if self.get_current_role() != "admin":
            self.redirect("/admin/login")
            return
        username = self.get_current_username()
        role_id = self.get_current_role_id()
        menus = MenuRepository.get_menus_by_role(role_id)
        keyword = self.get_argument("keyword", "")
        agent_type = int(self.get_argument("type", 0))
        page = int(self.get_argument("page", 1))
        agents, total = AgentRepository.get_all_agents(keyword, agent_type, page, 10)
        total_pages = (total + 9) // 10
        self.render("admin/agents.html", username=username, menus=menus,
                    agents=agents, total=total, page=page, total_pages=total_pages,
                    keyword=keyword, agent_type=agent_type)


class AdminAgentAddHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        name = self.get_argument("name", "").strip()
        code = self.get_argument("code", "").strip()
        agent_type = int(self.get_argument("type", 1))
        description = self.get_argument("description", "").strip()

        if not name or not code:
            self.write(json.dumps({"code": 1, "msg": "名称和编码不能为空"}))
            return

        agent_id = AgentRepository.create_agent(name, code, agent_type, description)
        if agent_id:
            # 根据类型初始化配置
            if agent_type == 1:
                AgentLLMConfigRepository.save_config(agent_id, "", "", "", 0.7, 2048, 0, "")
            else:
                AgentAPIConfigRepository.save_config(agent_id, "GET", "", "{}", "{}", "", "json", "", 30)
            self.write(json.dumps({"code": 0, "msg": "创建成功", "id": agent_id}))
        else:
            self.write(json.dumps({"code": 1, "msg": "编码已存在"}))


class AdminAgentUpdateHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        agent_id = int(self.get_argument("id", 0))
        name = self.get_argument("name", "").strip()
        description = self.get_argument("description", "").strip()
        avatar = self.get_argument("avatar", "").strip()
        status = int(self.get_argument("status", 1))
        AgentRepository.update_agent(agent_id, name, description, avatar, status)
        self.write(json.dumps({"code": 0, "msg": "更新成功"}))


class AdminAgentDeleteHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        agent_id = int(self.get_argument("id", 0))
        AgentRepository.delete_agent(agent_id)
        self.write(json.dumps({"code": 0, "msg": "删除成功"}))


class AdminAgentDetailHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        if self.get_current_role() != "admin":
            self.redirect("/admin/login")
            return
        agent_id = int(self.get_argument("id", 0))
        agent = AgentRepository.get_agent_by_id(agent_id)
        if not agent:
            self.redirect("/admin/agents")
            return

        username = self.get_current_username()
        role_id = self.get_current_role_id()
        menus = MenuRepository.get_menus_by_role(role_id)

        llm_config = None
        api_config = None
        skills = []

        if agent["type"] == 1:
            llm_config = AgentLLMConfigRepository.get_config(agent_id)
            skills = AgentSkillRepository.get_skills(agent_id)
        else:
            api_config = AgentAPIConfigRepository.get_config(agent_id)

        self.render("admin/agent_detail.html", username=username, menus=menus,
                    agent=dict(agent), llm_config=llm_config, api_config=api_config, skills=skills)


class AdminAgentSaveLLMHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        agent_id = int(self.get_argument("agent_id", 0))
        model_name = self.get_argument("model_name", "").strip()
        model_endpoint = self.get_argument("model_endpoint", "").strip()
        system_prompt = self.get_argument("system_prompt", "").strip()
        temperature = float(self.get_argument("temperature", 0.7))
        max_tokens = int(self.get_argument("max_tokens", 2048))
        use_crawl4ai = int(self.get_argument("use_crawl4ai", 0))
        crawl4ai_config = self.get_argument("crawl4ai_config", "").strip()

        AgentLLMConfigRepository.save_config(
            agent_id, model_name, model_endpoint, system_prompt,
            temperature, max_tokens, use_crawl4ai, crawl4ai_config
        )
        self.write(json.dumps({"code": 0, "msg": "LLM配置已保存"}))


class AdminAgentSaveAPIHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        agent_id = int(self.get_argument("agent_id", 0))
        method = self.get_argument("method", "GET").strip()
        endpoint = self.get_argument("endpoint", "").strip()
        headers = self.get_argument("headers", "{}").strip()
        params = self.get_argument("params", "{}").strip()
        body_template = self.get_argument("body_template", "").strip()
        response_type = self.get_argument("response_type", "json").strip()
        card_template = self.get_argument("card_template", "").strip()
        timeout = int(self.get_argument("timeout", 30))

        AgentAPIConfigRepository.save_config(
            agent_id, method, endpoint, headers, params,
            body_template, response_type, card_template, timeout
        )
        self.write(json.dumps({"code": 0, "msg": "API配置已保存"}))


class AdminAgentAddSkillHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        agent_id = int(self.get_argument("agent_id", 0))
        skill_name = self.get_argument("skill_name", "").strip()
        skill_type = self.get_argument("skill_type", "builtin").strip()
        skill_config = self.get_argument("skill_config", "").strip()
        if skill_name:
            AgentSkillRepository.add_skill(agent_id, skill_name, skill_type, skill_config)
            self.write(json.dumps({"code": 0, "msg": "技能已添加"}))
        else:
            self.write(json.dumps({"code": 1, "msg": "技能名称不能为空"}))


class AdminAgentDeleteSkillHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        skill_id = int(self.get_argument("id", 0))
        AgentSkillRepository.delete_skill(skill_id)
        self.write(json.dumps({"code": 0, "msg": "技能已删除"}))


class AdminAgentPreviewHandler(BaseHandler):
    """预览数字员工响应（模拟调用）"""
    @tornado.web.authenticated
    def post(self):
        agent_id = int(self.get_argument("agent_id", 0))
        input_text = self.get_argument("input", "").strip()

        agent = AgentRepository.get_agent_by_id(agent_id)
        if not agent:
            self.write(json.dumps({"code": 1, "msg": "员工不存在"}))
            return

        # v0.1 不调用真实模型/API，返回模拟响应
        if agent["type"] == 1:
            llm_config = AgentLLMConfigRepository.get_config(agent_id)
            output = f"[模拟LLM响应] 员工「{agent['name']}」收到指令：{input_text}\n"
            output += f"使用模型：{llm_config['model_name'] if llm_config else '默认模型'}\n"
            output += "（v0.1版本为模拟响应，真实调用将在后续版本实现）"
        else:
            api_config = AgentAPIConfigRepository.get_config(agent_id)
            output = json.dumps({
                "agent": agent["name"],
                "type": "API响应模拟",
                "input": input_text,
                "endpoint": api_config["endpoint"] if api_config else "",
                "result": {"status": "模拟数据", "message": "v0.1版本为模拟响应"}
            }, ensure_ascii=False, indent=2)

        # 记录日志
        AgentLogRepository.add_log(agent_id, "admin_preview", input_text, output, "success", 100)

        self.write(json.dumps({"code": 0, "data": output}))


class AdminAgentLogsHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        if self.get_current_role() != "admin":
            self.redirect("/admin/login")
            return
        username = self.get_current_username()
        role_id = self.get_current_role_id()
        menus = MenuRepository.get_menus_by_role(role_id)
        agent_id = int(self.get_argument("agent_id", 0))
        page = int(self.get_argument("page", 1))
        logs, total = AgentLogRepository.get_logs(agent_id, page, 20)
        total_pages = (total + 19) // 20
        self.render("admin/agent_logs.html", username=username, menus=menus,
                    logs=logs, total=total, page=page, total_pages=total_pages, agent_id=agent_id)
