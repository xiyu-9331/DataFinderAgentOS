# app/controllers/base.py
import tornado.web


class BaseHandler(tornado.web.RequestHandler):
    def get_current_user(self):
        user_id = self.get_secure_cookie("user_id")
        return user_id.decode("utf-8") if user_id else None

    def get_current_username(self):
        cookie = self.get_secure_cookie("username")
        return cookie.decode("utf-8") if cookie else None

    def get_current_role(self):
        cookie = self.get_secure_cookie("role_code")
        return cookie.decode("utf-8") if cookie else "user"

    def get_current_role_id(self):
        cookie = self.get_secure_cookie("role_id")
        return int(cookie.decode("utf-8")) if cookie else 1
