## app/controllers/home.py
import tornado.web
import json
from app.controllers.base import BaseHandler
from app.models.user import UserRepository, RoleRepository, FunctionRepository, MenuRepository


class AdminIndexHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        if self.get_current_role() != "admin":
            self.redirect("/admin/login")
            return
        username = self.get_current_username()
        role_id = self.get_current_role_id()
        menus = MenuRepository.get_menus_by_role(role_id)
        user_count = UserRepository.get_user_count()
        self.render("admin/index.html", username=username, menus=menus, user_count=user_count)


class AdminUsersHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        if self.get_current_role() != "admin":
            self.redirect("/admin/login")
            return
        username = self.get_current_username()
        role_id = self.get_current_role_id()
        menus = MenuRepository.get_menus_by_role(role_id)
        keyword = self.get_argument("keyword", "")
        users = UserRepository.get_all_users(keyword)
        roles = RoleRepository.get_all_roles()
        self.render("admin/users.html", username=username, menus=menus,
                    users=users, roles=roles, keyword=keyword)


class AdminUserAddHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        username = self.get_argument("username", "").strip()
        password = self.get_argument("password", "").strip()
        role_id = int(self.get_argument("role_id", 1))
        if UserRepository.create_user(username, password, role_id):
            self.write(json.dumps({"code": 0, "msg": "添加成功"}))
        else:
            self.write(json.dumps({"code": 1, "msg": "用户名已存在"}))


class AdminUserDeleteHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        user_id = int(self.get_argument("id", 0))
        UserRepository.delete_user(user_id)
        self.write(json.dumps({"code": 0, "msg": "删除成功"}))


class AdminUserUpdateHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        user_id = int(self.get_argument("id", 0))
        role_id = int(self.get_argument("role_id", 1))
        status = int(self.get_argument("status", 1))
        UserRepository.update_user(user_id, role_id, status)
        self.write(json.dumps({"code": 0, "msg": "更新成功"}))


class AdminRolesHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        if self.get_current_role() != "admin":
            self.redirect("/admin/login")
            return
        username = self.get_current_username()
        role_id = self.get_current_role_id()
        menus = MenuRepository.get_menus_by_role(role_id)
        roles = RoleRepository.get_all_roles()
        functions = FunctionRepository.get_all_functions()
        self.render("admin/roles.html", username=username, menus=menus,
                    roles=roles, functions=functions)


class AdminRoleAddHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        name = self.get_argument("name", "").strip()
        code = self.get_argument("code", "").strip()
        desc = self.get_argument("description", "").strip()
        if RoleRepository.create_role(name, code, desc):
            self.write(json.dumps({"code": 0, "msg": "添加成功"}))
        else:
            self.write(json.dumps({"code": 1, "msg": "角色编码已存在"}))


class AdminRoleDeleteHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        role_id = int(self.get_argument("id", 0))
        if RoleRepository.delete_role(role_id):
            self.write(json.dumps({"code": 0, "msg": "删除成功"}))
        else:
            self.write(json.dumps({"code": 1, "msg": "默认角色不允许删除"}))


class AdminFunctionsHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        if self.get_current_role() != "admin":
            self.redirect("/admin/login")
            return
        username = self.get_current_username()
        role_id = self.get_current_role_id()
        menus = MenuRepository.get_menus_by_role(role_id)
        functions = FunctionRepository.get_all_functions()
        self.render("admin/functions.html", username=username, menus=menus, functions=functions)


class AdminFuncAddHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        name = self.get_argument("name", "").strip()
        code = self.get_argument("code", "").strip()
        url = self.get_argument("url", "").strip()
        icon = self.get_argument("icon", "").strip()
        parent_id = int(self.get_argument("parent_id", 0))
        sort_order = int(self.get_argument("sort_order", 0))
        if FunctionRepository.create_function(name, code, url, icon, parent_id, sort_order):
            self.write(json.dumps({"code": 0, "msg": "添加成功"}))
        else:
            self.write(json.dumps({"code": 1, "msg": "功能编码已存在"}))


class AdminFuncUpdateHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        func_id = int(self.get_argument("id", 0))
        name = self.get_argument("name", "").strip()
        url = self.get_argument("url", "").strip()
        icon = self.get_argument("icon", "").strip()
        status = int(self.get_argument("status", 1))
        sort_order = int(self.get_argument("sort_order", 0))
        FunctionRepository.update_function(func_id, name, url, icon, status, sort_order)
        self.write(json.dumps({"code": 0, "msg": "更新成功"}))


class AdminFuncDeleteHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        func_id = int(self.get_argument("id", 0))
        FunctionRepository.delete_function(func_id)
        self.write(json.dumps({"code": 0, "msg": "删除成功"}))


class AdminMenusHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        if self.get_current_role() != "admin":
            self.redirect("/admin/login")
            return
        username = self.get_current_username()
        role_id = self.get_current_role_id()
        menus = MenuRepository.get_menus_by_role(role_id)
        roles = RoleRepository.get_all_roles()
        self.render("admin/menus.html", username=username, menus=menus, roles=roles)


class AdminMenuPreviewHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        role_id = int(self.get_argument("role_id", 2))
        menus = MenuRepository.get_menus_by_role(role_id)
        self.write(json.dumps({"code": 0, "data": menus}))


class AdminMenuSortHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        role_id = int(self.get_argument("role_id", 0))
        orders = self.get_argument("orders", "")
        if orders:
            for item in orders.split(","):
                parts = item.split(":")
                if len(parts) == 2:
                    MenuRepository.update_menu_order(role_id, int(parts[0]), int(parts[1]))
        self.write(json.dumps({"code": 0, "msg": "排序已保存"}))


class AdminCollectTasksHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        if self.get_current_role() != "admin":
            self.redirect("/admin/login")
            return
        username = self.get_current_username()
        role_id = self.get_current_role_id()
        menus = MenuRepository.get_menus_by_role(role_id)
        self.render("admin/collect_tasks.html", username=username, menus=menus)


class AdminCollectRulesHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        if self.get_current_role() != "admin":
            self.redirect("/admin/login")
            return
        username = self.get_current_username()
        role_id = self.get_current_role_id()
        menus = MenuRepository.get_menus_by_role(role_id)
        self.render("admin/collect_rules.html", username=username, menus=menus)


class AdminCollectLogsHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        if self.get_current_role() != "admin":
            self.redirect("/admin/login")
            return
        username = self.get_current_username()
        role_id = self.get_current_role_id()
        menus = MenuRepository.get_menus_by_role(role_id)
        self.render("admin/collect_logs.html", username=username, menus=menus)


class AdminSourceConfigHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        if self.get_current_role() != "admin":
            self.redirect("/admin/login")
            return
        username = self.get_current_username()
        role_id = self.get_current_role_id()
        menus = MenuRepository.get_menus_by_role(role_id)
        self.render("admin/source_config.html", username=username, menus=menus)


class AdminSourceMonitorHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        if self.get_current_role() != "admin":
            self.redirect("/admin/login")
            return
        username = self.get_current_username()
        role_id = self.get_current_role_id()
        menus = MenuRepository.get_menus_by_role(role_id)
        self.render("admin/source_monitor.html", username=username, menus=menus)


class AdminSourceApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        if self.get_current_role() != "admin":
            self.redirect("/admin/login")
            return
        username = self.get_current_username()
        role_id = self.get_current_role_id()
        menus = MenuRepository.get_menus_by_role(role_id)
        self.render("admin/source_api.html", username=username, menus=menus)


class AdminWarehouseTablesHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        if self.get_current_role() != "admin":
            self.redirect("/admin/login")
            return
        username = self.get_current_username()
        role_id = self.get_current_role_id()
        menus = MenuRepository.get_menus_by_role(role_id)
        self.render("admin/warehouse_tables.html", username=username, menus=menus)


class AdminWarehouseQualityHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        if self.get_current_role() != "admin":
            self.redirect("/admin/login")
            return
        username = self.get_current_username()
        role_id = self.get_current_role_id()
        menus = MenuRepository.get_menus_by_role(role_id)
        self.render("admin/warehouse_quality.html", username=username, menus=menus)


class AdminWarehouseEtlHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        if self.get_current_role() != "admin":
            self.redirect("/admin/login")
            return
        username = self.get_current_username()
        role_id = self.get_current_role_id()
        menus = MenuRepository.get_menus_by_role(role_id)
        self.render("admin/warehouse_etl.html", username=username, menus=menus)


class AdminModelsListHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        if self.get_current_role() != "admin":
            self.redirect("/admin/login")
            return
        username = self.get_current_username()
        role_id = self.get_current_role_id()
        menus = MenuRepository.get_menus_by_role(role_id)
        self.render("admin/models_list.html", username=username, menus=menus)


class AdminModelsTrainHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        if self.get_current_role() != "admin":
            self.redirect("/admin/login")
            return
        username = self.get_current_username()
        role_id = self.get_current_role_id()
        menus = MenuRepository.get_menus_by_role(role_id)
        self.render("admin/models_train.html", username=username, menus=menus)


class AdminModelsInferenceHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        if self.get_current_role() != "admin":
            self.redirect("/admin/login")
            return
        username = self.get_current_username()
        role_id = self.get_current_role_id()
        menus = MenuRepository.get_menus_by_role(role_id)
        self.render("admin/models_inference.html", username=username, menus=menus)
