# app/models/source.py
import sqlite3
import json
import urllib.request
import urllib.parse
from app.models.db import get_connection


class SourceRepository:
    @staticmethod
    def get_all_sources(page=1, page_size=10):
        offset = (page - 1) * page_size
        with get_connection() as conn:
            count_row = conn.execute("SELECT COUNT(*) as cnt FROM sources").fetchone()
            total = count_row["cnt"]
            rows = conn.execute(
                "SELECT * FROM sources ORDER BY id DESC LIMIT ? OFFSET ?",
                (page_size, offset)
            ).fetchall()
            return [dict(r) for r in rows], total

    @staticmethod
    def get_active_sources():
        with get_connection() as conn:
            rows = conn.execute("SELECT * FROM sources WHERE status=1 ORDER BY id").fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def get_source_by_id(source_id):
        with get_connection() as conn:
            row = conn.execute("SELECT * FROM sources WHERE id=?", (source_id,)).fetchone()
            return dict(row) if row else None

    @staticmethod
    def create_source(name, url, method, headers, params, description):
        try:
            with get_connection() as conn:
                conn.execute(
                    "INSERT INTO sources (name, url, method, headers, params, description) VALUES (?,?,?,?,?,?)",
                    (name, url, method, headers, params, description)
                )
                conn.commit()
            return True
        except:
            return False

    @staticmethod
    def update_source(source_id, name, url, method, headers, params, description, status):
        with get_connection() as conn:
            conn.execute(
                "UPDATE sources SET name=?, url=?, method=?, headers=?, params=?, description=?, status=? WHERE id=?",
                (name, url, method, headers, params, description, status, source_id)
            )
            conn.commit()

    @staticmethod
    def delete_source(source_id):
        with get_connection() as conn:
            conn.execute("DELETE FROM sources WHERE id=?", (source_id,))
            conn.execute("DELETE FROM collect_results WHERE source_id=?", (source_id,))
            conn.commit()

    @staticmethod
    def test_source(source_id):
        """测试采集源，发起真实请求"""
        source = SourceRepository.get_source_by_id(source_id)
        if not source:
            return {"success": False, "msg": "源不存在"}
        try:
            headers = json.loads(source["headers"]) if source["headers"] else {}
            url = source["url"]
            req = urllib.request.Request(url, headers=headers, method=source["method"])
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = resp.read().decode("utf-8")
                return {"success": True, "status": resp.status, "data": data[:500]}
        except Exception as e:
            return {"success": False, "msg": str(e)}

    @staticmethod
    def do_collect(source_id, keyword=""):
        """通过瞭源规则发起采集"""
        source = SourceRepository.get_source_by_id(source_id)
        if not source:
            return []
        try:
            headers = json.loads(source["headers"]) if source["headers"] else {}
            params = json.loads(source["params"]) if source["params"] else {}

            # 替换关键字占位符
            url = source["url"].replace("{keyword}", urllib.parse.quote(keyword))
            for k, v in params.items():
                params[k] = v.replace("{keyword}", keyword) if isinstance(v, str) else v

            if source["method"] == "GET" and params:
                url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(params)

            req = urllib.request.Request(url, headers=headers, method=source["method"])

            if source["method"] == "POST" and params:
                req.data = urllib.parse.urlencode(params).encode("utf-8")

            with urllib.request.urlopen(req, timeout=15) as resp:
                raw = resp.read().decode("utf-8")

            # 尝试解析JSON
            try:
                data = json.loads(raw)
            except:
                data = {"raw": raw[:1000]}

            # 存储结果
            results = []
            items = []

            # 尝试从常见JSON结构提取列表
            if isinstance(data, list):
                items = data[:12]
            elif isinstance(data, dict):
                for key in ["data", "results", "items", "list", "records", "hits"]:
                    if key in data and isinstance(data[key], list):
                        items = data[key][:12]
                        break
                if not items and "data" in data and isinstance(data["data"], dict):
                    for key in ["list", "items", "records"]:
                        if key in data["data"] and isinstance(data["data"][key], list):
                            items = data["data"][key][:12]
                            break

            if not items:
                items = [{"title": "采集结果", "summary": str(data)[:200]}]

            with get_connection() as conn:
                for item in items:
                    title = ""
                    summary = ""
                    img = ""
                    link = ""

                    if isinstance(item, dict):
                        title = item.get("title") or item.get("name") or item.get("headline") or ""
                        summary = item.get("summary") or item.get("description") or item.get("content") or item.get("abstract") or ""
                        img = item.get("image") or item.get("img") or item.get("thumbnail") or item.get("pic") or ""
                        link = item.get("url") or item.get("link") or item.get("href") or ""
                    else:
                        title = str(item)[:100]

                    conn.execute(
                        "INSERT INTO collect_results (source_id, keyword, title, summary, url, image, raw_data) VALUES (?,?,?,?,?,?,?)",
                        (source_id, keyword, title, summary[:300], link, img, json.dumps(item, ensure_ascii=False)[:1000])
                    )
                    results.append({"title": title, "summary": summary[:150], "url": link, "image": img})
                conn.commit()

            return results
        except Exception as e:
            return [{"title": "采集失败", "summary": str(e), "url": "", "image": ""}]


class CollectResultRepository:
    @staticmethod
    def get_results(keyword="", source_id=0, page=1, page_size=12):
        offset = (page - 1) * page_size
        with get_connection() as conn:
            where = []
            params_list = []
            if keyword:
                where.append("keyword LIKE ?")
                params_list.append(f"%{keyword}%")
            if source_id > 0:
                where.append("source_id = ?")
                params_list.append(source_id)

            where_sql = "WHERE " + " AND ".join(where) if where else ""
            count_row = conn.execute(f"SELECT COUNT(*) as cnt FROM collect_results {where_sql}", params_list).fetchone()
            total = count_row["cnt"]
            rows = conn.execute(
                f"SELECT * FROM collect_results {where_sql} ORDER BY id DESC LIMIT ? OFFSET ?",
                params_list + [page_size, offset]
            ).fetchall()
            return [dict(r) for r in rows], total
