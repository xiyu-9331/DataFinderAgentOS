# app/controllers/source_ctrl.py
import tornado.web
import json
from app.controllers.base import BaseHandler
from app.models.source import SourceRepository, CollectResultRepository
from app.models.user import MenuRepository


class AdminSourcesManageHandler(BaseHandler):
    """瞭源管理列表页"""
    @tornado.web.authenticated
    def get(self):
        if self.get_current_role() != "admin":
            self.redirect("/admin/login")
            return
        username = self.get_current_username()
        role_id = self.get_current_role_id()
        menus = MenuRepository.get_menus_by_role(role_id)
        page = int(self.get_argument("page", 1))
        sources, total = SourceRepository.get_all_sources(page, 10)
        total_pages = (total + 9) // 10
        self.render("admin/sources_manage.html", username=username, menus=menus,
                    sources=sources, total=total, page=page, total_pages=total_pages)


class AdminSourceAddHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        name = self.get_argument("name", "").strip()
        url = self.get_argument("url", "").strip()
        method = self.get_argument("method", "GET").strip()
        headers = self.get_argument("headers", "{}").strip()
        params = self.get_argument("params", "{}").strip()
        description = self.get_argument("description", "").strip()
        if SourceRepository.create_source(name, url, method, headers, params, description):
            self.write(json.dumps({"code": 0, "msg": "添加成功"}))
        else:
            self.write(json.dumps({"code": 1, "msg": "添加失败"}))


class AdminSourceUpdateHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        source_id = int(self.get_argument("id", 0))
        name = self.get_argument("name", "").strip()
        url = self.get_argument("url", "").strip()
        method = self.get_argument("method", "GET").strip()
        headers = self.get_argument("headers", "{}").strip()
        params = self.get_argument("params", "{}").strip()
        description = self.get_argument("description", "").strip()
        status = int(self.get_argument("status", 1))
        SourceRepository.update_source(source_id, name, url, method, headers, params, description, status)
        self.write(json.dumps({"code": 0, "msg": "更新成功"}))


class AdminSourceDeleteHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        source_id = int(self.get_argument("id", 0))
        SourceRepository.delete_source(source_id)
        self.write(json.dumps({"code": 0, "msg": "删除成功"}))


class AdminSourceTestHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        source_id = int(self.get_argument("id", 0))
        result = SourceRepository.test_source(source_id)
        self.write(json.dumps(result, ensure_ascii=False))


class AdminWatchHandler(BaseHandler):
    """瞭望管理 - 独立风格采集页面"""
    @tornado.web.authenticated
    def get(self):
        if self.get_current_role() != "admin":
            self.redirect("/admin/login")
            return
        username = self.get_current_username()
        role_id = self.get_current_role_id()
        menus = MenuRepository.get_menus_by_role(role_id)
        sources = SourceRepository.get_active_sources()
        page = int(self.get_argument("page", 1))
        keyword = self.get_argument("keyword", "")
        results, total = CollectResultRepository.get_results(keyword, 0, page, 12)
        total_pages = (total + 11) // 12
        self.render("admin/watch.html", username=username, menus=menus,
                    sources=sources, results=results, total=total,
                    page=page, total_pages=total_pages, keyword=keyword)


class AdminWatchCollectHandler(BaseHandler):
    """执行采集"""
    @tornado.web.authenticated
    def post(self):
        source_ids = self.get_argument("source_ids", "")
        keyword = self.get_argument("keyword", "").strip()
        all_results = []
        for sid in source_ids.split(","):
            if sid.strip():
                results = SourceRepository.do_collect(int(sid.strip()), keyword)
                all_results.extend(results)
        self.write(json.dumps({"code": 0, "data": all_results, "total": len(all_results)}, ensure_ascii=False))
