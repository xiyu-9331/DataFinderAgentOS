# app/controllers/auth.py
import tornado.web
from app.controllers.base import BaseHandler
from app.models.user import UserRepository


class LoginHandler(BaseHandler):
    def get(self):
        if self.current_user:
            role = self.get_current_role()
            if role == "admin":
                self.redirect("/admin")
            else:
                self.redirect("/")
            return
        self.render("login.html", error=None)

    def post(self):
        username = self.get_argument("username", "").strip()
        password = self.get_argument("password", "").strip()

        if not username or not password:
            self.render("login.html", error="用户名和密码不能为空")
            return

        if UserRepository.verify_user(username, password):
            row = UserRepository.get_user_by_username(username)
            self.set_secure_cookie("user_id", str(row["id"]))
            self.set_secure_cookie("username", username)
            self.set_secure_cookie("role_code", row["role_code"] or "user")
            self.set_secure_cookie("role_id", str(row["role_id"]))
            if row["role_code"] == "admin":
                self.redirect("/admin")
            else:
                self.redirect("/")
        else:
            self.render("login.html", error="用户名或密码错误")


class RegisterHandler(BaseHandler):
    def get(self):
        if self.current_user:
            self.redirect("/")
            return
        self.render("register.html", error=None)

    def post(self):
        username = self.get_argument("username", "").strip()
        password = self.get_argument("password", "").strip()
        confirm = self.get_argument("confirm_password", "").strip()

        if not username or not password:
            self.render("register.html", error="用户名和密码不能为空")
            return
        if password != confirm:
            self.render("register.html", error="两次密码不一致")
            return
        if UserRepository.create_user(username, password):
            self.redirect("/login")
        else:
            self.render("register.html", error="用户名已存在")


class AdminLoginHandler(BaseHandler):
    def get(self):
        if self.current_user and self.get_current_role() == "admin":
            self.redirect("/admin")
            return
        self.render("admin/login.html", error=None)

    def post(self):
        username = self.get_argument("username", "").strip()
        password = self.get_argument("password", "").strip()

        if not username or not password:
            self.render("admin/login.html", error="用户名和密码不能为空")
            return

        if UserRepository.verify_user(username, password):
            row = UserRepository.get_user_by_username(username)
            if row["role_code"] != "admin":
                self.render("admin/login.html", error="非管理员账号，无权登录后台")
                return
            self.set_secure_cookie("user_id", str(row["id"]))
            self.set_secure_cookie("username", username)
            self.set_secure_cookie("role_code", "admin")
            self.set_secure_cookie("role_id", str(row["role_id"]))
            self.redirect("/admin")
        else:
            self.render("admin/login.html", error="用户名或密码错误")


class LogoutHandler(BaseHandler):
    def get(self):
        self.clear_all_cookies()
        self.redirect("/login")
