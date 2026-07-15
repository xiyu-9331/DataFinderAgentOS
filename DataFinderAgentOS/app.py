# app.py
import os
import tornado.ioloop
import tornado.web
from tornado.httpserver import HTTPServer
from app.controllers.auth import LoginHandler, RegisterHandler, LogoutHandler, AdminLoginHandler
from app.controllers.home import (
    AdminIndexHandler,
    AdminUsersHandler, AdminUserAddHandler, AdminUserDeleteHandler, AdminUserUpdateHandler,
    AdminRolesHandler, AdminRoleAddHandler, AdminRoleDeleteHandler,
    AdminFunctionsHandler, AdminFuncAddHandler, AdminFuncUpdateHandler, AdminFuncDeleteHandler,
    AdminMenusHandler, AdminMenuPreviewHandler, AdminMenuSortHandler,
    AdminCollectTasksHandler, AdminCollectRulesHandler, AdminCollectLogsHandler,
    AdminSourceConfigHandler, AdminSourceMonitorHandler, AdminSourceApiHandler,
    AdminWarehouseTablesHandler, AdminWarehouseQualityHandler, AdminWarehouseEtlHandler,
    AdminModelsListHandler, AdminModelsTrainHandler, AdminModelsInferenceHandler,
)
from app.controllers.agent import (
    AdminAgentsHandler, AdminAgentAddHandler, AdminAgentUpdateHandler,
    AdminAgentDeleteHandler, AdminAgentDetailHandler,
    AdminAgentSaveLLMHandler, AdminAgentSaveAPIHandler,
    AdminAgentAddSkillHandler, AdminAgentDeleteSkillHandler,
    AdminAgentPreviewHandler, AdminAgentLogsHandler,
)
from app.controllers.source_ctrl import (
    AdminSourcesManageHandler, AdminSourceAddHandler, AdminSourceUpdateHandler,
    AdminSourceDeleteHandler, AdminSourceTestHandler,
    AdminWatchHandler, AdminWatchCollectHandler,
)
from app.controllers.model_ctrl import (
    AdminModelsEngineHandler, AdminModelAddHandler, AdminModelUpdateHandler,
    AdminModelDeleteHandler, AdminModelSettingsHandler, AdminModelSetDefaultHandler,
    AdminModelChatHandler, AdminModelChatSendHandler,
)
from app.controllers.front import (
    FrontIndexHandler, FrontNewSessionHandler, FrontGetMessagesHandler,
    FrontSendMessageHandler, FrontTasksHandler, FrontCreateTaskHandler, FrontSwitchModelHandler,
)
from app.models.db import init_db
from app.models.user import UserRepository


def make_app():
    import secrets as _secrets
    cookie_secret = os.environ.get("DATAFINDER_COOKIE_SECRET", _secrets.token_hex(32))

    settings = {
        "template_path": os.path.join(os.path.dirname(__file__), "app", "templates"),
        "static_path": os.path.join(os.path.dirname(__file__), "app", "static"),
        "cookie_secret": cookie_secret,
        "login_url": "/login",
        "xsrf_cookies": True,
        "debug": os.environ.get("DATAFINDER_DEBUG", "0") == "1",
    }

    return tornado.web.Application([
        # 前台
        (r"/", FrontIndexHandler),
        (r"/login", LoginHandler),
        (r"/register", RegisterHandler),
        (r"/logout", LogoutHandler),
        (r"/front/tasks", FrontTasksHandler),
        (r"/front/session/new", FrontNewSessionHandler),
        (r"/front/messages", FrontGetMessagesHandler),
        (r"/front/send", FrontSendMessageHandler),
        (r"/front/task/create", FrontCreateTaskHandler),
        (r"/front/switch_model", FrontSwitchModelHandler),
        # 后台
        (r"/admin/login", AdminLoginHandler),
        (r"/admin", AdminIndexHandler),
        (r"/admin/users", AdminUsersHandler),
        (r"/admin/user/add", AdminUserAddHandler),
        (r"/admin/user/delete", AdminUserDeleteHandler),
        (r"/admin/user/update", AdminUserUpdateHandler),
        (r"/admin/roles", AdminRolesHandler),
        (r"/admin/role/add", AdminRoleAddHandler),
        (r"/admin/role/delete", AdminRoleDeleteHandler),
        (r"/admin/functions", AdminFunctionsHandler),
        (r"/admin/func/add", AdminFuncAddHandler),
        (r"/admin/func/update", AdminFuncUpdateHandler),
        (r"/admin/func/delete", AdminFuncDeleteHandler),
        (r"/admin/menus", AdminMenusHandler),
        (r"/admin/menu/preview", AdminMenuPreviewHandler),
        (r"/admin/menu/sort", AdminMenuSortHandler),
        (r"/admin/collect/tasks", AdminCollectTasksHandler),
        (r"/admin/collect/rules", AdminCollectRulesHandler),
        (r"/admin/collect/logs", AdminCollectLogsHandler),
        (r"/admin/sources/config", AdminSourceConfigHandler),
        (r"/admin/sources/monitor", AdminSourceMonitorHandler),
        (r"/admin/sources/api", AdminSourceApiHandler),
        (r"/admin/warehouse/tables", AdminWarehouseTablesHandler),
        (r"/admin/warehouse/quality", AdminWarehouseQualityHandler),
        (r"/admin/warehouse/etl", AdminWarehouseEtlHandler),
        (r"/admin/models/list", AdminModelsListHandler),
        (r"/admin/models/train", AdminModelsTrainHandler),
        (r"/admin/models/inference", AdminModelsInferenceHandler),
        (r"/admin/agents", AdminAgentsHandler),
        (r"/admin/agent/add", AdminAgentAddHandler),
        (r"/admin/agent/update", AdminAgentUpdateHandler),
        (r"/admin/agent/delete", AdminAgentDeleteHandler),
        (r"/admin/agent/detail", AdminAgentDetailHandler),
        (r"/admin/agent/save_llm", AdminAgentSaveLLMHandler),
        (r"/admin/agent/save_api", AdminAgentSaveAPIHandler),
        (r"/admin/agent/add_skill", AdminAgentAddSkillHandler),
        (r"/admin/agent/delete_skill", AdminAgentDeleteSkillHandler),
        (r"/admin/agent/preview", AdminAgentPreviewHandler),
        (r"/admin/agents/logs", AdminAgentLogsHandler),
        # 瞭源管理
        (r"/admin/sources_manage", AdminSourcesManageHandler),
        (r"/admin/source/add", AdminSourceAddHandler),
        (r"/admin/source/update", AdminSourceUpdateHandler),
        (r"/admin/source/delete", AdminSourceDeleteHandler),
        (r"/admin/source/test", AdminSourceTestHandler),
        # 瞭望管理
        (r"/admin/watch", AdminWatchHandler),
        (r"/admin/watch/collect", AdminWatchCollectHandler),
        # 模型引擎
        (r"/admin/model_engine", AdminModelsEngineHandler),
        (r"/admin/model/add", AdminModelAddHandler),
        (r"/admin/model/update", AdminModelUpdateHandler),
        (r"/admin/model/delete", AdminModelDeleteHandler),
        (r"/admin/model/settings", AdminModelSettingsHandler),
        (r"/admin/model/set_default", AdminModelSetDefaultHandler),
        (r"/admin/model/chat", AdminModelChatHandler),
        (r"/admin/model/chat/send", AdminModelChatSendHandler),
    ], **settings)


def ensure_admin():
    if not UserRepository.get_user_by_username("admin"):
        UserRepository.create_user("admin", "123456", role_id=2)


if __name__ == "__main__":
    port = int(os.environ.get("DATAFINDER_PORT", 10010))
    init_db()
    ensure_admin()
    app = make_app()
    server = HTTPServer(app)
    server.listen(port)
    print(f"瞭望与问数系统 v0.1 启动")
    print(f"前台: http://localhost:{port}/")
    print(f"后台: http://localhost:{port}/admin/login")
    print(f"演示管理员: admin / 123456")
    tornado.ioloop.IOLoop.current().start()
