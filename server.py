∑#!/usr/bin/env python3
"""
溱溱有味 · 美食手帳作品集
"""
from PIL import Image
import io
import os
import json
import uuid
import cgi
import html
import secrets
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, unquote, parse_qs
from http.cookies import SimpleCookie

PORT = int(os.environ.get("PORT", 8080))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
DATA_FILE = os.path.join(BASE_DIR, "data", "works.json")
MEMORIES_FILE = os.path.join(BASE_DIR, "data", "memories.json")
INGREDIENTS_FILE = os.path.join(BASE_DIR, "data", "ingredients.json")
STATIC_DIR = os.path.join(BASE_DIR, "static")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")

ADMIN_PASSWORD = "66798961"
SESSIONS = {}

CATEGORIES = ["前菜", "伴菜", "主食", "湯類", "小菜", "甜品", "小食"]
COUNTRIES = ["日本", "韓國", "法國", "中國", "台灣", "香港", "意大利", "美國", "泰國", "西班牙", "威爾士", "印度", "Fusion"]

FLAG_EMOJI = {
    "日本": "🇯🇵", "韓國": "🇰🇷", "法國": "🇫🇷", "中國": "🇨🇳",
    "台灣": "🇹🇼", "香港": "🇭🇰", "意大利": "🇮🇹", "美國": "🇺🇸",
    "泰國": "🇹🇭", "西班牙": "🇪🇸", "威爾士": "🏴󠁧󠁢󠁷󠁬󠁳󠁿", "印度": "🇮🇳",
    "Fusion": "🔀"
}

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)

ALLOWED_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif"}

def load_works():
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            works = json.load(f)
            for w in works:
                w.setdefault("steps", "")
                w.setdefault("likes", 0)
                w.setdefault("comments", [])
                w.setdefault("category", "主食")
                w.setdefault("tags", [])
                w.setdefault("country", "")
                w.setdefault("season", "")
                w.setdefault("description", "")
            return works
    except:
        return []

def compress_image(file_data, max_size=1200, quality=85):
    try:
        img = Image.open(io.BytesIO(file_data))
        if img.mode in ('RGBA', 'P'):
            img = img.convert('RGB')
        ratio = min(max_size / img.width, max_size / img.height, 1)
        if ratio < 1:
            new_size = (int(img.width * ratio), int(img.height * ratio))
            img = img.resize(new_size, Image.LANCZOS)
        output = io.BytesIO()
        img.save(output, format='JPEG', quality=quality, optimize=True)
        return output.getvalue()
    except:
        return file_data

def save_works(works):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(works, f, ensure_ascii=False, indent=2)
EXPIRY_FILE = os.path.join(BASE_DIR, "data", "expiry.json")
SHOPPING_FILE = os.path.join(BASE_DIR, "data", "shopping.json")

def load_shopping():
    if not os.path.exists(SHOPPING_FILE):
        return []
    try:
        with open(SHOPPING_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []

def save_shopping(items):
    with open(SHOPPING_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

def load_expiry():
    if not os.path.exists(EXPIRY_FILE):
        return []
    try:
        with open(EXPIRY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []

def save_expiry(items):
    with open(EXPIRY_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

def load_ingredients():
    if not os.path.exists(INGREDIENTS_FILE):
        return []
    try:
        with open(INGREDIENTS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []

def save_ingredients(ingredients):
    with open(INGREDIENTS_FILE, "w", encoding="utf-8") as f:
        json.dump(ingredients, f, ensure_ascii=False, indent=2)

def load_memories():
    if not os.path.exists(MEMORIES_FILE):
        return []
    try:
        with open(MEMORIES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []

def save_memories(memories):
    with open(MEMORIES_FILE, "w", encoding="utf-8") as f:
        json.dump(memories, f, ensure_ascii=False, indent=2)

def get_session_id(handler):
    cookie = SimpleCookie(handler.headers.get("Cookie", ""))
    if "sid" in cookie:
        sid = cookie["sid"].value
        if sid in SESSIONS:
            return sid
    return None

def create_session():
    sid = secrets.token_hex(16)
    SESSIONS[sid] = {"logged_in": True}
    return sid

def is_logged_in(handler):
    sid = get_session_id(handler)
    return sid is not None and SESSIONS.get(sid, {}).get("logged_in")

def render_index(works):
    with open(os.path.join(TEMPLATES_DIR, "index.html"), "r", encoding="utf-8") as f:
        tpl = f.read()
    cat_buttons = '<button class="filter-btn active" data-filter="all">全部</button>\n'
    for cat in CATEGORIES:
        cat_buttons += f'        <button class="filter-btn" data-filter="{html.escape(cat)}">{html.escape(cat)}</button>\n'
    if works:
        cards = []
        for w in works:
            steps = w.get("steps", "") or ""
            steps_attr = html.escape(steps).replace("\n", "&#10;")
            desc = w.get("description", "") or ""
            desc_attr = html.escape(desc).replace("\n", "&#10;")
            likes = w.get("likes", 0)
            category = w.get("category", "主食")
            tags = w.get("tags", [])
            tags_str = ",".join(tags)
            country = w.get("country", "")
            flag = FLAG_EMOJI.get(country, "")
            season = w.get("season", "") or ""
            season_list = [s.strip() for s in season.split(",") if s.strip()]
            season_emoji_map = {"春": "🌸", "夏": "☀️", "秋": "🍂", "冬": "❄️"}
            season_html = "".join(
                f'<div class="season-flag" style="position:absolute;top:{10+i*26}px;left:10px;width:22px;height:22px;font-size:0.7rem;border-radius:50%;background:rgba(255,254,249,0.92);display:flex;align-items:center;justify-content:center;box-shadow:0 1px 4px rgba(74,63,53,0.12);z-index:4;" title="{html.escape(s)}">{season_emoji_map.get(s,"")}</div>'
                for i, s in enumerate(season_list) if season_emoji_map.get(s)
            )
            ing_ids = w.get("ingredients", [])
            all_ings = load_ingredients()
            ing_info = []
            for iid in ing_ids:
                for ing in all_ings:
                    if ing.get("id") == iid:
                        ing_info.append(f"{iid}|{ing.get('name', '')}|{ing.get('department', '')}")
                        break
            ingredients_attr = ",".join(ing_info)

            card = f'''      <article class="work-card" data-id="{html.escape(w['id'])}" data-title="{html.escape(w['title'])}" data-src="/uploads/{html.escape(w['filename'])}" data-steps="{steps_attr}" data-description="{desc_attr}" data-category="{html.escape(category)}" data-tags="{html.escape(tags_str)}" data-country="{html.escape(country)}" data-season="{html.escape(season)}" data-ingredients="{ingredients_attr}">
        <div class="work-image-wrap">
          <img src="/uploads/{html.escape(w['filename'])}" alt="{html.escape(w['title'])}" loading="lazy">
          <div class="country-flag" title="{html.escape(country)}">{flag}</div>
          {season_html}
        </div>
        <div class="work-info">
          <h2 class="work-title">{html.escape(w['title'])}</h2>
        </div>
        <div class="like-area">
          <button class="like-btn" data-id="{html.escape(w['id'])}" aria-label="喜歡">♡</button>
          <span class="like-count">{likes}</span>
        </div>
        <div class="comment-area" data-id="{html.escape(w['id'])}">
          <span class="comment-icon">💬</span>
          <span class="comment-count">{len(w.get('comments', []))}</span>
        </div>
      </article>'''
            cards.append(card)
        works_html = "\n".join(cards)
    else:
        works_html = '<div class="empty-state" style="grid-column: 1 / -1;"><p>還沒有菜色</p></div>'
    tpl = tpl.replace("<!-- FILTER_PLACEHOLDER -->", cat_buttons)
    return tpl.replace("<!-- WORKS_PLACEHOLDER -->", works_html)
def render_edit_dish(work):
    ingredients = load_ingredients()
    selected = work.get("ingredients", [])
    ing_checks = ''.join(f'<label style="display:block;margin:0.3rem 0;"><input type="checkbox" name="ingredients" value="{i["id"]}" {"checked" if i["id"] in selected else ""}> {html.escape(i["name"])}</label>' for i in ingredients)
    return f'''<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8">
  <title>編輯菜色</title>
  <link rel="stylesheet" href="/static/css/style.css">
</head>
<body>
  <div class="admin-dashboard">
    <div class="admin-header">
      <h1>編輯菜色</h1>
      <a href="/admin/dishes">← 返回</a>
    </div>
    <section class="upload-section">
      <form method="POST" action="/admin/edit/{html.escape(work['id'])}">
        <div class="form-group">
          <label>目前圖片</label>
          <img src="/uploads/{html.escape(work['filename'])}" style="max-width:150px;">
        </div>
        <div class="form-group">
          <label>菜色名稱</label>
          <input type="text" name="title" value="{html.escape(work['title'])}" style="width:100%;padding:0.7rem;border:1px solid #ccc;border-radius:4px;">
        </div>
        <div class="form-group">
          <label>菜色簡介</label>
          <textarea name="description" rows="3" style="width:100%;padding:0.7rem;border:1px solid #ccc;border-radius:4px;">{html.escape(work.get('description',''))}</textarea>
        </div>
        <div class="form-group">
          <label>使用食材（可多選）</label>
          <input type="text" id="ing-filter" placeholder="搜尋食材..." onkeyup="filterIngredients(this.value)" style="width:100%;padding:0.5rem;margin-bottom:0.5rem;border:1px solid #ccc;border-radius:4px;">
          <div id="ing-list" style="max-height:200px;overflow-y:auto;border:1px solid #ccc;border-radius:4px;padding:0.5rem;">
            {''.join(f'<label style="display:block;"><input type="checkbox" name="ingredients" value="{i["id"]}"> {html.escape(i["name"])}</label>' for i in load_ingredients())}
          </div>
        </div>
        <div class="form-group">
          <label>季節（可多選）</label>
          <div style="display:flex;gap:1rem;margin-top:0.4rem;">
            <label style="cursor:pointer;display:flex;align-items:center;gap:0.3rem;"><input type="checkbox" name="season" value="春" {"checked" if "春" in (work.get("season") or "") else ""}> <span style="font-size:1.4rem;">🌸</span></label>
            <label style="cursor:pointer;display:flex;align-items:center;gap:0.3rem;"><input type="checkbox" name="season" value="夏" {"checked" if "夏" in (work.get("season") or "") else ""}> <span style="font-size:1.4rem;">☀️</span></label>
            <label style="cursor:pointer;display:flex;align-items:center;gap:0.3rem;"><input type="checkbox" name="season" value="秋" {"checked" if "秋" in (work.get("season") or "") else ""}> <span style="font-size:1.4rem;">🍂</span></label>
            <label style="cursor:pointer;display:flex;align-items:center;gap:0.3rem;"><input type="checkbox" name="season" value="冬" {"checked" if "冬" in (work.get("season") or "") else ""}> <span style="font-size:1.4rem;">❄️</span></label>
          </div>
        </div>
        <div class="form-group">
          <label>煮食步驟</label>
          <textarea name="steps" rows="6" style="width:100%;padding:0.7rem;border:1px solid #ccc;border-radius:4px;">{html.escape(work.get('steps',''))}</textarea>
        </div>
        <button type="submit" class="btn">儲存</button>
      </form>
    </section>
  </div>
  <script>
    function filterIngredients(kw) {{
      kw = kw.toLowerCase();
      var labels = document.querySelectorAll('#ing-list label');
      for (var i = 0; i < labels.length; i++) {{
        if (labels[i].textContent.toLowerCase().indexOf(kw) >= 0) {{
          labels[i].style.display = '';
        }} else {{
          labels[i].style.display = 'none';
        }}
      }}
    }}
  </script>
  <script>
    function filterRecipes(kw) {{
      kw = kw.toLowerCase();
      var labels = document.querySelectorAll('#recipe-list label');
      for (var i = 0; i < labels.length; i++) {{
        if (labels[i].textContent.toLowerCase().indexOf(kw) >= 0) {{
          labels[i].style.display = '';
        }} else {{
          labels[i].style.display = 'none';
        }}
      }}
    }}
  </script>
  <script>
    function filterIngredients(kw) {{
      kw = kw.toLowerCase();
      var labels = document.querySelectorAll('#ing-list label');
      for (var i = 0; i < labels.length; i++) {{
        if (labels[i].textContent.toLowerCase().indexOf(kw) >= 0) {{
          labels[i].style.display = '';
        }} else {{
          labels[i].style.display = 'none';
        }}
      }}
    }}
  </script>
</body>
</html>'''

def render_shopping(items):
    works = load_works()
    dish_options = '<option value="">-- 揀菜色 --</option>'
    for w in works:
        title = html.escape(w.get("title", ""))
        wid = html.escape(w.get("id", ""))
        dish_options += f'<option value="{wid}">{title}</option>'

    if items:
        rows = []
        for item in items:
            checked = "checked" if item.get("done") else ""
            style = "text-decoration:line-through;color:#999;" if item.get("done") else ""
            row = f'''<div class="shop-item" style="display:flex;align-items:center;padding:0.8rem;border-bottom:1px solid #eee;">
          <input type="checkbox" {checked} onchange="toggleItem('{item.get("id")}')" style="margin-right:0.8rem;width:18px;height:18px;">
          <span style="flex:1;{style}">{html.escape(item.get("name",""))}</span>
          <button onclick="deleteItem('{item.get("id")}')" style="background:none;border:none;color:#c45a5a;cursor:pointer;">×</button>
        </div>'''
            rows.append(row)
        list_html = "\n".join(rows)
    else:
        list_html = '<div style="text-align:center;padding:2rem;color:#999;">清單是空的</div>'

    return f'''<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8">
  <title>購物清單 · 溱溱有味</title>
  <link rel="stylesheet" href="/static/css/style.css">
  <style>
    body {{ background: #f5efe6; margin: 0; }}
    .menu-wrap {{ position: fixed; top: 1rem; left: 1rem; z-index: 100; }}
    .menu-btn {{ width: 42px; height: 42px; border-radius: 50%; background: rgba(255,254,249,0.95); border: 1px solid rgba(212,165,116,0.4); font-size: 1.3rem; cursor: pointer; }}
    .menu-dropdown {{ display: none; position: absolute; top: 50px; left: 0; background: #fffef9; border-radius: 8px; box-shadow: 0 4px 16px rgba(74,63,53,0.15); min-width: 140px; }}
    .menu-dropdown.show {{ display: block; }}
    .menu-dropdown a {{ display: block; padding: 0.7rem 1.2rem; color: #4a3f35; text-decoration: none; }}
    .container {{ max-width: 500px; margin: 2rem auto; padding: 1rem; }}
    h1 {{ text-align: center; color: #4a3f35; }}
    .add-form {{ display: flex; gap: 0.5rem; margin-bottom: 1rem; }}
    .add-form input, .add-form select {{ flex: 1; padding: 0.7rem; border: 1px solid #ddd; border-radius: 8px; }}
    .add-form button {{ padding: 0.7rem 1.2rem; background: #c47a5a; color: #fff; border: none; border-radius: 8px; cursor: pointer; }}
    .shop-list {{ background: #fff; border-radius: 8px; overflow: hidden; }}
    .send-btn {{ width: 100%; padding: 0.8rem; background: #5a8ac4; color: #fff; border: none; border-radius: 8px; margin-top: 1rem; cursor: pointer; font-size: 1rem; }}
  </style>
</head>
<body>
  <div id="menu-container"></div>
  <div class="container">
    <h1>購物清單</h1>
    <div class="add-form">
      <select id="dish-select">
        {dish_options}
      </select>
      <button onclick="addDish()">加入食材</button>
    </div>
    <div class="add-form">
      <input type="text" id="new-item" placeholder="輸入要買的東西...">
      <button onclick="addItem()">新增</button>
    </div>
    <div class="shop-list" id="shop-list">
      {list_html}
    </div>
    <button class="send-btn" onclick="sendToTelegram()">📤 發送到 Telegram</button>
  </div>
  <script>
    function addDish() {{
      var wid = document.getElementById('dish-select').value;
      if (!wid) return;
      fetch('/shopping/add-dish/' + wid, {{method: 'POST'}}).then(function() {{ location.reload(); }});
    }}
    function addItem() {{
      var name = document.getElementById('new-item').value.trim();
      if (!name) return;
      fetch('/shopping/add', {{
        method: 'POST',
        headers: {{'Content-Type': 'application/x-www-form-urlencoded'}},
        body: 'name=' + encodeURIComponent(name)
      }}).then(function() {{ location.reload(); }});
    }}
    function toggleItem(id) {{
      fetch('/shopping/toggle/' + id, {{method: 'POST'}}).then(function() {{ location.reload(); }});
    }}
    function deleteItem(id) {{
      fetch('/shopping/delete/' + id, {{method: 'POST'}}).then(function() {{ location.reload(); }});
    }}
    function sendToTelegram() {{
      fetch('/shopping/send', {{method: 'POST'}}).then(function(r) {{ return r.json(); }}).then(function(d) {{
        alert(d.success ? '已發送到 Telegram！' : '發送失敗');
      }});
    }}
    document.getElementById('new-item').onkeypress = function(e) {{
      if (e.key === 'Enter') addItem();
    }};
  </script>
  <script>
  fetch("/_menu.html").then(r=>r.text()).then(html=>{{
    document.getElementById("menu-container").innerHTML = html;
    const btn = document.getElementById("menu-btn");
    const drop = document.getElementById("menu-dropdown");
    if(btn && drop){{
      btn.onclick = () => drop.classList.toggle("show");
      document.addEventListener("click", e => {{
        if(!btn.contains(e.target) && !drop.contains(e.target)) drop.classList.remove("show");
      }});
    }}
  }});
  </script>
</body>
</html>'''

def render_expiry(items):
    if items:
        rows = []
        for item in items:
            days = item.get("days_left", 999)
            if days < 0:
                status = "已過期"
                color = "#c45a5a"
            elif days <= 3:
                status = f"剩 {days} 天"
                color = "#c47a5a"
            elif days <= 7:
                status = f"剩 {days} 天"
                color = "#c4a55a"
            else:
                status = f"剩 {days} 天"
                color = "#5a8a5a"
            row = f'''<div class="expiry-item" style="display:flex;align-items:center;padding:0.8rem;border-bottom:1px solid #eee;">
          <div style="flex:1;">
            <div style="font-weight:500;">{html.escape(item.get("name",""))}</div>
            <div style="font-size:0.85rem;color:#999;">{html.escape(item.get("location",""))} · 過期：{html.escape(item.get("expiry_date",""))}</div>
          </div>
          <div style="color:{color};font-weight:500;margin-right:1rem;">{status}</div>
          <form method="POST" action="/admin/delete-expiry/{html.escape(item.get("id",""))}" style="margin:0;">
            <button type="submit" class="btn-delete" style="padding:0.3rem 0.6rem;">刪除</button>
          </form>
        </div>'''
            rows.append(row)
        list_html = "\n".join(rows)
    else:
        list_html = '<div style="text-align:center;padding:2rem;color:#999;">目前沒有食材記錄</div>'
    return f'''<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8">
  <title>食材過期提醒 · 溱溱有味</title>
  <link rel="stylesheet" href="/static/css/style.css">
  <style>
    body {{ background: #f5efe6; margin: 0; }}
    .menu-wrap {{ position: fixed; top: 1rem; left: 1rem; z-index: 100; }}
    .menu-btn {{ width: 42px; height: 42px; border-radius: 50%; background: rgba(255,254,249,0.95); border: 1px solid rgba(212,165,116,0.4); font-size: 1.3rem; cursor: pointer; }}
    .menu-dropdown {{ display: none; position: absolute; top: 50px; left: 0; background: #fffef9; border-radius: 8px; box-shadow: 0 4px 16px rgba(74,63,53,0.15); min-width: 140px; }}
    .menu-dropdown.show {{ display: block; }}
    .menu-dropdown a {{ display: block; padding: 0.7rem 1.2rem; color: #4a3f35; text-decoration: none; }}
    .container {{ max-width: 600px; margin: 2rem auto; padding: 1rem; }}
    h1 {{ text-align: center; color: #4a3f35; font-family: 'ZCOOL XiaoWei', serif; }}
    .expiry-list {{ background: #fff; border-radius: 8px; overflow: hidden; }}
    .search-box {{ width: 100%; padding: 0.7rem; border: 1px solid #ddd; border-radius: 8px; margin-bottom: 1rem; }}
  </style>
</head>
<body>
  <div id="menu-container"></div>
  </div>
  <div class="container">
    <h1>食材過期提醒</h1>
    <input type="text" class="search-box" id="search" placeholder="搜尋食材...">
    <div class="expiry-list" id="expiry-list">
      {list_html}
    </div>
  </div>
  <script>
    document.getElementById('menu-btn').onclick = function(e) {{
      e.stopPropagation();
      document.getElementById('menu-dropdown').classList.toggle('show');
    }};
    document.onclick = function() {{
      document.getElementById('menu-dropdown').classList.remove('show');
    }};
    document.getElementById('search').oninput = function() {{
      var kw = this.value.toLowerCase();
      document.querySelectorAll('.expiry-item').forEach(function(item) {{
        item.style.display = item.textContent.toLowerCase().indexOf(kw) >= 0 ? '' : 'none';
      }});
    }};
  </script>
<script>
fetch("/_menu.html").then(r=>r.text()).then(html=>{{
  document.getElementById("menu-container").innerHTML = html;
  const btn = document.getElementById("menu-btn");
  const drop = document.getElementById("menu-dropdown");
  if(btn && drop){{
    btn.onclick = () => drop.classList.toggle("show");
    document.addEventListener("click", e => {{
      if(!btn.contains(e.target) && !drop.contains(e.target)) drop.classList.remove("show");
    }});
  }}
}});
</script>
</body>
</html>'''

def render_admin(works):
    return '''<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>後台管理 · 溱溱有味</title>
  <link rel="stylesheet" href="/static/css/style.css">
  <style>
    .admin-menu { display: flex; gap: 1.5rem; justify-content: center; margin-top: 3rem; }
    .admin-menu a { display: block; padding: 2rem 3rem; background: #fffef9; border: 1px solid rgba(212,165,116,0.4); border-radius: 12px; text-decoration: none; color: #4a3f35; font-size: 1.2rem; box-shadow: 0 4px 12px rgba(74,63,53,0.08); }
    .admin-menu a:hover { transform: translateY(-2px); }
  </style>
</head>
<body>
  <div class="admin-dashboard">
    <div class="admin-header">
      <h1>後台管理</h1>
      <div class="admin-actions">
        <a href="/" target="_blank">查看前台</a>
        <a href="/admin/logout">登出</a>
      </div>
    </div>
    <div class="admin-menu">
      <a href="/admin/dishes">上傳菜色</a>
      <a href="/admin/memories">上傳 Memories</a>
      <a href="/admin/ingredients">上傳食材</a>
      <a href="/admin/expiry">過期提醒</a>
    </div>
  </div>
</body>
</html>'''

def render_admin_login(error=None):
    with open(os.path.join(TEMPLATES_DIR, "admin_login.html"), "r", encoding="utf-8") as f:
        tpl = f.read()
    error_html = f'<div class="error-msg">{html.escape(error)}</div>' if error else ""
    return tpl.replace("<!-- ERROR_PLACEHOLDER -->", error_html)

def render_dishes_admin(works):
    count = str(len(works))
    if works:
        items = []
        for w in works:
            cat = w.get("category", "主食")
            country = w.get("country", "")
            item = f'''        <div class="work-item">
          <img src="/uploads/{html.escape(w['filename'])}" alt="{html.escape(w['title'])}">
          <div class="work-item-info">
            <div class="title">{html.escape(w['title'])} <span style="font-size:0.8rem;color:#999;">[{html.escape(cat)}]</span></div>
            <div class="date">{html.escape(w.get('created_at', ''))}</div>
          </div>
          <div style="display:flex;gap:0.5rem;">
            <a href="/admin/edit/{html.escape(w['id'])}" class="btn-delete" style="text-decoration:none;">編輯</a>
            <form method="POST" action="/admin/delete/{html.escape(w['id'])}" onsubmit="return confirm('確定刪除？');" style="margin:0;">
              <button type="submit" class="btn-delete">刪除</button>
            </form>
          </div>
        </div>'''
            items.append(item)
        list_html = '<div class="works-list">\n' + "\n".join(items) + '\n      </div>'
    else:
        list_html = '<div class="empty-state"><p>目前沒有菜色</p></div>'
    return f'''<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8">
  <title>上傳菜色 · 後台</title>
  <link rel="stylesheet" href="/static/css/style.css">
</head>
<body>
  <div class="admin-dashboard">
    <div class="admin-header">
      <h1>上傳菜色</h1>
      <div class="admin-actions">
        <a href="/admin/dashboard">← 返回</a>
        <a href="/admin/logout">登出</a>
      </div>
    </div>
    <section class="upload-section">
      <h2>上傳新菜色</h2>
      <form method="POST" action="/admin/upload" enctype="multipart/form-data">
        <div class="form-group">
          <label for="title">菜色名稱</label>
          <input type="text" id="title" name="title" required>
        </div>
        <div class="form-group">
          <label for="category">主分類</label>
          <select id="category" name="category" style="width:100%;padding:0.7rem;border:1px solid rgba(212,165,116,0.45);border-radius:4px;">
            {''.join(f'<option value="{c}">{c}</option>' for c in CATEGORIES)}
          </select>
        </div>
        <div class="form-group">
          <label for="country">國家</label>
          <select id="country" name="country" style="width:100%;padding:0.7rem;border:1px solid rgba(212,165,116,0.45);border-radius:4px;">
            {''.join(f'<option value="{c}">{c}</option>' for c in COUNTRIES)}
          </select>
        </div>
        <div class="form-group">
        <div class="form-group">
          <label>季節（可多選）</label>
          <div style="display:flex;gap:1rem;margin-top:0.4rem;">
            <label style="cursor:pointer;display:flex;align-items:center;gap:0.3rem;"><input type="checkbox" name="season" value="春"> <span style="font-size:1.4rem;">🌸</span></label>
            <label style="cursor:pointer;display:flex;align-items:center;gap:0.3rem;"><input type="checkbox" name="season" value="夏"> <span style="font-size:1.4rem;">☀️</span></label>
            <label style="cursor:pointer;display:flex;align-items:center;gap:0.3rem;"><input type="checkbox" name="season" value="秋"> <span style="font-size:1.4rem;">🍂</span></label>
            <label style="cursor:pointer;display:flex;align-items:center;gap:0.3rem;"><input type="checkbox" name="season" value="冬"> <span style="font-size:1.4rem;">❄️</span></label>
          </div>
        </div>
        <div class="form-group">
          <label for="description">菜色簡介</label>
          <textarea id="description" name="description" rows="3" style="width:100%;padding:0.7rem;border:1px solid rgba(212,165,116,0.45);border-radius:4px;"></textarea>
        </div>
        <div class="form-group">
          <label>使用食材（可多選）</label>
          <input type="text" placeholder="搜尋食材..." onkeyup="filterIng(this.value)" style="width:100%;padding:0.5rem;margin-bottom:0.5rem;border:1px solid #ccc;border-radius:4px;">
          <div id="upload-ing-list" style="max-height:200px;overflow-y:auto;border:1px solid #ccc;border-radius:4px;padding:0.5rem;">
            {''.join(f'<label style="display:block;"><input type="checkbox" name="ingredients" value="{i["id"]}"> {html.escape(i["name"])}</label>' for i in load_ingredients())}
          </div>
        </div>
        <div class="form-group">
          <label for="steps">煮食步驟</label>
          <textarea id="steps" name="steps" rows="6" style="width:100%;padding:0.7rem;border:1px solid rgba(212,165,116,0.45);border-radius:4px;"></textarea>
        </div>
        <div class="form-group">
          <label for="image">選擇圖片</label>
          <input type="file" id="image" name="image" accept="image/*" required>
        </div>
        <button type="submit" class="btn">上傳</button>
      </form>
    </section>
    <section style="margin-top:2rem;">
      <h2>已上傳菜色（{count}）</h2>
      {list_html}
    </section>
  </div>
  <script>
    document.getElementById('ing-search').oninput = function() {{
      var kw = this.value.toLowerCase();
      document.querySelectorAll('.work-item').forEach(function(item) {{
        var title = item.querySelector('.title').textContent.toLowerCase();
        item.style.display = title.indexOf(kw) >= 0 ? '' : 'none';
      }});
    }};
  </script>
  <script>
    function filterIng(kw) {{
      kw = kw.toLowerCase();
      var labels = document.querySelectorAll('#upload-ing-list label');
      for (var i = 0; i < labels.length; i++) {{
        labels[i].style.display = labels[i].textContent.toLowerCase().indexOf(kw) >= 0 ? '' : 'none';
      }}
    }}
  </script>
</body>
</html>'''

def render_expiry_admin(items):
    count = str(len(items))
    if items:
        rows = []
        for item in items:
            row = f'''<div class="work-item">
          <div class="work-item-info">
            <div class="title">{html.escape(item.get("name",""))} × {item.get("quantity", 1)}</div>
            <div class="date">{html.escape(item.get("location",""))} · 過期：{html.escape(item.get("expiry_date",""))}</div>
          </div>
          <form method="POST" action="/admin/delete-expiry/{html.escape(item.get("id",""))}" style="margin:0;">
            <button type="submit" class="btn-delete">刪除</button>
          </form>
        </div>'''
            rows.append(row)
        list_html = '<div class="works-list">' + "\n".join(rows) + '</div>'
    else:
        list_html = '<div class="empty-state"><p>目前沒有記錄</p></div>'
    return f'''<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8">
  <title>過期提醒 · 後台</title>
  <link rel="stylesheet" href="/static/css/style.css">
</head>
<body>
  <div class="admin-dashboard">
    <div class="admin-header">
      <h1>過期提醒管理</h1>
      <div class="admin-actions">
        <a href="/admin/dashboard">← 返回</a>
        <a href="/admin/logout">登出</a>
      </div>
    </div>
    <section class="upload-section">
      <h2>新增食材</h2>
      <form method="POST" action="/admin/upload-expiry">
        <div class="form-group">
          <label>名稱</label>
          <input type="text" name="name" required style="width:100%;padding:0.7rem;border:1px solid #ccc;border-radius:4px;">
        </div>
        <div class="form-group">
          <label>數量</label>
          <input type="number" name="quantity" value="1" min="1" style="width:100%;padding:0.7rem;border:1px solid #ccc;border-radius:4px;">
        </div>
        <div class="form-group">
          <label>存放位置</label>
          <select name="location" style="width:100%;padding:0.7rem;border:1px solid #ccc;border-radius:4px;">
            <option value="雪櫃">雪櫃</option>
            <option value="冷凍">冷凍</option>
            <option value="室溫">室溫</option>
          </select>
        </div>
        <div class="form-group">
          <label>過期日期</label>
          <input type="date" name="expiry_date" required style="width:100%;padding:0.7rem;border:1px solid #ccc;border-radius:4px;">
        </div>
        <button type="submit" class="btn">新增</button>
      </form>
    </section>
    <section style="margin-top:2rem;">
      <h2>已記錄（{count}）</h2>
      {list_html}
    </section>
  </div>
</body>
</html>'''

def render_ingredients_admin(ingredients):
    count = str(len(ingredients))
    if ingredients:
        items = []
        for i in ingredients:
            item = f'''        <div class="work-item">
          <img src="/uploads/{html.escape(i.get('filename',''))}" alt="" style="width:60px;height:60px;object-fit:cover;">
          <div class="work-item-info">
            <div class="title">{html.escape(i.get('name',''))}</div>
            <div class="date">{html.escape(i.get('department',''))}</div>
          </div>
          <div style="display:flex;gap:0.5rem;">
            <a href="/admin/edit-ingredient/{html.escape(i.get('id',''))}" class="btn-delete" style="text-decoration:none;">編輯</a>
            <form method="POST" action="/admin/delete-ingredient/{html.escape(i.get('id',''))}" onsubmit="return confirm('確定刪除？');" style="margin:0;">
              <button type="submit" class="btn-delete">刪除</button>
            </form>
          </div>
        </div>'''
            items.append(item)
        list_html = '<div class="works-list">\n' + "\n".join(items) + '\n      </div>'
    else:
        list_html = '<div class="empty-state"><p>目前沒有食材</p></div>'
    return f'''<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8">
  <title>上傳食材 · 後台</title>
  <link rel="stylesheet" href="/static/css/style.css">
</head>
<body>
  <div class="admin-dashboard">
    <div class="admin-header">
      <h1>上傳食材</h1>
      <div class="admin-actions" style="display:flex;align-items:center;gap:1rem;">
        <input type="text" id="ing-search" placeholder="搜尋食材..." style="padding:0.4rem 0.8rem;border:1px solid rgba(212,165,116,0.45);border-radius:16px;">
        <a href="/admin/dashboard">← 返回</a>
        <a href="/admin/logout">登出</a>
      </div>
    </div>
    <section class="upload-section">
      <h2>上傳新食材</h2>
      <form method="POST" action="/admin/upload-ingredient" enctype="multipart/form-data">
        <div class="form-group">
          <label for="ing-name">名稱</label>
          <input type="text" id="ing-name" name="name" required style="width:100%;padding:0.7rem;border:1px solid rgba(212,165,116,0.45);border-radius:4px;">
        </div>
        <div class="form-group">
          <label for="ing-dept">所屬部門</label>
          <select id="ing-dept" name="department" style="width:100%;padding:0.7rem;border:1px solid rgba(212,165,116,0.45);border-radius:4px;">
            <option value="meat">肉類部</option>
            <option value="seafood">海鮮市場</option>
            <option value="produce">蔬菜果物</option>
            <option value="seasoning">調味部</option>
            <option value="grocery">雜貨部</option>
          </select>
        </div>
        <div class="form-group" id="meat-type-group"
style="display:none;">
          <label>肉類分類</label>
          <select name="meat_type" style="width:100%;padding:0.7rem;border:1px solid rgba(212,165,116,0.45);border-radius:4px;">
            <option value="">不分類</option>
            <option value="chicken">雞肉</option>
            <option value="beef">牛肉</option>
            <option value="pork">豬肉</option>
            <option value="lamb">羊肉</option>
          </select>
        </div>
        <div class="form-group" id="seafood-type-group" style="display:none;">
          <label>海鮮分類</label>
          <select name="seafood_type" style="width:100%;padding:0.7rem;border:1px solid rgba(212,165,116,0.45);border-radius:4px;">
            <option value="">不分類</option>
            <option value="fish">魚類</option>
            <option value="crustacean">甲殼類</option>
            <option value="shellfish">貝類</option>
            <option value="echinoderm">棘皮類</option>
          </select>
        </div>
        <div class="form-group" id="produce-type-group" style="display:none;">
          <label>農產分類</label>
          <select name="produce_type" style="width:100%;padding:0.7rem;border:1px solid rgba(212,165,116,0.45);border-radius:4px;">
            <option value="">不分類</option>
            <option value="vegetable">蔬菜類</option>
            <option value="mushroom">菇類</option>
            <option value="fruit">水果類</option>
            <option value="other">其他</option>
          </select>
        </div>
        <div class="form-group" id="produce-type-group" style="display:none;">
          <label>農產分類</label>
          <select name="produce_type" style="width:100%;padding:0.7rem;border:1px solid rgba(212,165,116,0.45);border-radius:4px;">
            <option value="">不分類</option>
            <option value="vegetable">蔬菜類</option>
            <option value="mushroom">菇類</option>
            <option value="fruit">水果類</option>
            <option value="other">其他</option>
          </select>
        </div>
        <div class="form-group">
          <label for="ing-desc">簡介</label>
          <textarea id="ing-desc" name="description" rows="3" style="width:100%;padding:0.7rem;border:1px solid rgba(212,165,116,0.45);border-radius:4px;"></textarea>
        </div>
        <div class="form-group">
          <label>可煮食譜（可多選）</label>
          <input type="text" id="recipe-filter" placeholder="搜尋菜色..." onkeyup="filterRecipes(this.value)" style="width:100%;padding:0.5rem;margin-bottom:0.5rem;border:1px solid #ccc;border-radius:4px;">
          <div id="recipe-list" style="max-height:120px;overflow-y:auto;border:1px solid #ccc;border-radius:4px;padding:0.5rem;">
{''.join(f'<label style="display:block;"><input type="checkbox" name="recipes" value="{w["id"]}"> {html.escape(w["title"])}</label>' for w in load_works())}
          </div>
        </div>
        <div class="form-group">
          <label for="ing-image">選擇圖片</label>
          <input type="file" id="ing-image" name="image" accept="image/*" required>
        </div>
        <button type="submit" class="btn">上傳</button>
      </form>
    </section>
    <section style="margin-top:2rem;">
      <h2>已上傳食材（{count}）</h2>
      {list_html}
    </section>
  </div>
  <script>
    document.getElementById('ing-search').oninput = function() {{
      var kw = this.value.toLowerCase();
      var items = document.querySelectorAll('.work-item');
      for (var i = 0; i < items.length; i++) {{
        var title = items[i].querySelector('.title');
        var text = title ? title.textContent.toLowerCase() : '';
        items[i].style.display = text.indexOf(kw) >= 0 ? '' : 'none';
      }}
    }};
  </script>
  <script>
    function filterRecipes(kw) {{
      kw = kw.toLowerCase();
      var labels = document.querySelectorAll('#recipe-list label');
      for (var i = 0; i < labels.length; i++) {{
        if (labels[i].textContent.toLowerCase().indexOf(kw) >= 0) {{
          labels[i].style.display = '';
        }} else {{
          labels[i].style.display = 'none';
        }}
      }}
    }}
  </script>
  <script>
    document.getElementById('ing-dept').onchange = function() {{
      var meatGroup = document.getElementById('meat-type-group');
      var seafoodGroup = document.getElementById('seafood-type-group');
      var produceGroup = document.getElementById('produce-type-group');
      if (meatGroup) meatGroup.style.display = this.value === 'meat' ? 'block' : 'none';
      if (seafoodGroup) seafoodGroup.style.display = this.value === 'seafood' ? 'block' : 'none';
      if (produceGroup) produceGroup.style.display = this.value === 'produce' ? 'block' : 'none';
    }};
    // 頁面載入時檢查
    (function() {{
      var dept = document.getElementById('ing-dept').value;
      var meatGroup = document.getElementById('meat-type-group');
      var seafoodGroup = document.getElementById('seafood-type-group');
      var produceGroup = document.getElementById('produce-type-group');
      if (meatGroup) meatGroup.style.display = dept === 'meat' ? 'block' : 'none';
      if (seafoodGroup) seafoodGroup.style.display = dept === 'seafood' ? 'block' : 'none';
      if (produceGroup) produceGroup.style.display = dept === 'produce' ? 'block' : 'none';
    }})();
  </script>
</body>
</html>'''

def render_memories_admin(memories):
    count = str(len(memories))
    if memories:
        items = []
        for m in memories:
            item = f'''        <div class="work-item">
          <img src="/uploads/{html.escape(m['filename'])}" alt="" style="width:60px;height:60px;object-fit:cover;">
          <div class="work-item-info">
            <div class="title">{html.escape(m.get('created_at', ''))}</div>
            <div class="date">{html.escape(m.get('note', ''))}</div>
          </div>
          <div style="display:flex;gap:0.5rem;">
            <a href="/admin/edit-memory/{html.escape(m['id'])}" class="btn-delete" style="text-decoration:none;">編輯</a>
            <form method="POST" action="/admin/delete-memory/{html.escape(m['id'])}" onsubmit="return confirm('確定刪除？');" style="margin:0;">
              <button type="submit" class="btn-delete">刪除</button>
            </form>
          </div>
        </div>'''
            items.append(item)
        list_html = '<div class="works-list">\n' + "\n".join(items) + '\n      </div>'
    else:
        list_html = '<div class="empty-state"><p>目前沒有 Memories</p></div>'
    return f'''<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8">
  <title>上傳 Memories · 後台</title>
  <link rel="stylesheet" href="/static/css/style.css">
</head>
<body>
  <div class="admin-dashboard">
    <div class="admin-header">
      <h1>上傳 Memories</h1>
      <div class="admin-actions">
        <a href="/admin/dashboard">← 返回</a>
        <a href="/admin/logout">登出</a>
      </div>
    </div>
    <section class="upload-section">
      <h2>上傳新照片</h2>
      <form method="POST" action="/admin/upload-memory" enctype="multipart/form-data">
        <div class="form-group">
          <label for="memory-date">日期</label>
          <input type="text" id="memory-date" name="date" placeholder="例如：2026-11-20" style="width:100%;padding:0.7rem;border:1px solid rgba(212,165,116,0.45);border-radius:4px;">
        </div>
        <div class="form-group">
          <label for="memory-note">照片資訊</label>
          <input type="text" id="memory-note" name="note" placeholder="一句話描述" style="width:100%;padding:0.7rem;border:1px solid rgba(212,165,116,0.45);border-radius:4px;">
        </div>
        <div class="form-group">
          <label for="memory-image">選擇照片</label>
          <input type="file" id="memory-image" name="image" accept="image/*" required>
        </div>
        <button type="submit" class="btn">上傳</button>
      </form>
    </section>
    <section style="margin-top:2rem;">
      <h2>已上傳 Memories（{count}）</h2>
      {list_html}
    </section>
  </div>
</body>
</html>'''

class PortfolioHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        print(f"[{self.log_date_time_string()}] {args[0]}")

    def send_html(self, content, status=200):
        data = content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, data, status=200):
        content = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def send_redirect(self, location, set_cookie=None):
        self.send_response(302)
        self.send_header("Location", location)
        if set_cookie:
            self.send_header("Set-Cookie", set_cookie)
        self.end_headers()

    def send_file(self, path, content_type=None):
        if not os.path.exists(path):
            self.send_error(404)
            return
        with open(path, "rb") as f:
            data = f.read()
        if not content_type:
            ext = os.path.splitext(path)[1].lower()
            types = {".css": "text/css", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif"}
            content_type = types.get(ext, "application/octet-stream")
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = unquote(parsed.path)

        if path == "/" or path == "/index.html":
            with open(os.path.join(TEMPLATES_DIR, "home.html"), "r", encoding="utf-8") as f:
                self.send_html(f.read())
            return

        if path == "/admin/ingredients":
            if not is_logged_in(self):
                self.send_redirect("/admin")
                return
            ingredients = load_ingredients()
            self.send_html(render_ingredients_admin(ingredients))
            return

        if path == "/admin/expiry":
            if not is_logged_in(self):
                self.send_redirect("/admin")
                return
            items = load_expiry()
            self.send_html(render_expiry_admin(items))
            return

        if path.startswith("/admin/edit-ingredient/"):
            if not is_logged_in(self):
                self.send_redirect("/admin")
                return
            ing_id = path.split("/")[-1]
            ingredients = load_ingredients()
            ing = None
            for i in ingredients:
                if i.get("id") == ing_id:
                    ing = i
                    break
            if not ing:
                self.send_redirect("/admin/ingredients")
                return
            works = load_works()
            selected = ing.get("recipes", [])
            recipe_checks = ''.join(f'<label style="display:block;"><input type="checkbox" name="recipes" value="{w["id"]}"> {html.escape(w["title"])}</label>' for w in load_works())
            self.send_html(f'''<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8">
  <title>編輯食材</title>
  <link rel="stylesheet" href="/static/css/style.css">
</head>
<body>
  <div class="admin-dashboard">
    <div class="admin-header">
      <h1>編輯食材</h1>
      <a href="/admin/ingredients">← 返回</a>
    </div>
    <section class="upload-section">
      <form method="POST" action="/admin/edit-ingredient/{html.escape(ing['id'])}">
        <div class="form-group">
          <img src="/uploads/{html.escape(ing.get('filename',''))}" style="max-width:150px;">
        </div>
        <div class="form-group">
          <label>名稱</label>
          <input type="text" name="name" value="{html.escape(ing.get('name',''))}" style="width:100%;padding:0.7rem;border:1px solid #ccc;border-radius:4px;">
        </div>
        <div class="form-group">
          <label>所屬部門</label>
          <select name="department" style="width:100%;padding:0.7rem;border:1px solid #ccc;border-radius:4px;">
            <option value="meat" {"selected" if ing.get("department")=="meat" else ""}>肉類部</option>
            <option value="seafood" {"selected" if ing.get("department")=="seafood" else ""}>海鮮市場</option>
            <option value="produce" {"selected" if ing.get("department")=="produce" else ""}>蔬菜果物</option>
            <option value="seasoning" {"selected" if ing.get("department")=="seasoning" else ""}>調味部</option>
            <option value="grocery" {"selected" if ing.get("department")=="grocery" else ""}>雜貨部</option>
          </select>
        </div>
        <div class="form-group">
          <label>簡介</label>
          <textarea name="description" rows="3" style="width:100%;padding:0.7rem;border:1px solid #ccc;border-radius:4px;">{html.escape(ing.get('description',''))}</textarea>
        </div>
        <div class="form-group">
          <label>可煮食譜（可多選）</label>
          <div style="max-height:120px;overflow-y:auto;border:1px solid #ccc;border-radius:4px;padding:0.5rem;">
{''.join(f'<label style="display:block;"><input type="checkbox" name="recipes" value="{w["id"]}"> {html.escape(w["title"])}</label>' for w in load_works())}          </div>
        </div>
        <button type="submit" class="btn">儲存</button>
      </form>
    </section>
  </div>
</body>
</html>''')
            return

        if path == "/menu":
            works = load_works()
            works = sorted(works, key=lambda x: x.get("likes", 0), reverse=True)
            self.send_html(render_index(works))
            return

        if path == "/_menu.html":
            with open(os.path.join(TEMPLATES_DIR, "_menu.html"), "r", encoding="utf-8") as f:
                self.send_html(f.read())
            return

        if path == "/about":
            with open(os.path.join(TEMPLATES_DIR, "about.html"), "r", encoding="utf-8") as f:
                self.send_html(f.read())
            return
        if path == "/supermarket":
            with open(os.path.join(TEMPLATES_DIR, "supermarket.html"), "r", encoding="utf-8") as f:
                self.send_html(f.read())
            return

        if path == "/meat-market":
            with open(os.path.join(TEMPLATES_DIR, "meat-market.html"), "r", encoding="utf-8") as f:
                self.send_html(f.read())
            return

        if path == "/seafood-market":
            with open(os.path.join(TEMPLATES_DIR, "seafood-market.html"), "r", encoding="utf-8") as f:
                self.send_html(f.read())
            return

        if path == "/produce-market":
            with open(os.path.join(TEMPLATES_DIR, "produce-market.html"), "r", encoding="utf-8") as f:
                self.send_html(f.read())
            return

        if path == "/expiry":
            items = load_expiry()
            from datetime import datetime
            today = datetime.now().date()
            for item in items:
                try:
                    exp_date = datetime.strptime(item.get("expiry_date", ""), "%Y-%m-%d").date()
                    item["days_left"] = (exp_date - today).days
                except:
                    item["days_left"] = 999
            items = sorted(items, key=lambda x: x.get("days_left", 999))
            self.send_html(render_expiry(items))
            return

        if path == "/shopping":
            items = load_shopping()
            self.send_html(render_shopping(items))
            return

        if path == "/chicken-anatomy":
            with open(os.path.join(TEMPLATES_DIR, "chicken-anatomy.html"), "r", encoding="utf-8") as f:
                self.send_html(f.read())
            return

        if path.startswith("/market/"):
            dept = path.split("/")[-1]
            names = {"meat": "肉類部", "seafood": "海鮮市場", "produce": "蔬菜果物", "seasoning": "調味部", "grocery": "雜貨部"}
            name = names.get(dept, "部門")
            ingredients = load_ingredients()
            parsed_qs = parse_qs(parsed.query)
            seafood_type = parsed_qs.get("type", [""])[0]
            produce_type = parsed_qs.get("type", [""])[0]
            parsed_qs = parse_qs(parsed.query) if hasattr(parsed, 'query') else {}
            meat_type = parsed_qs.get("type", [""])[0]
            seafood_type = parsed_qs.get("type", [""])[0]
            if dept == "meat" and meat_type:
                dept_items = [i for i in ingredients if i.get("department") == dept and i.get("meat_type") == meat_type]
            elif dept == "seafood" and seafood_type:
                dept_items = [i for i in ingredients if i.get("department") == dept and i.get("seafood_type") == seafood_type]
            elif dept == "produce" and produce_type:
                dept_items = [i for i in ingredients if i.get("department") == dept and i.get("produce_type") == produce_type]
            else:
                dept_items = [i for i in ingredients if i.get("department") == dept]
            if dept_items:
                cards = []
                for item in dept_items:
                    recipe_ids = item.get("recipes", [])
                    works = load_works()
                    recipe_info = []
                    for rid in recipe_ids:
                        for w in works:
                            if w.get("id") == rid:
                                recipe_info.append(f"{rid}|{w.get('title', '')}")
                                break
                    recipes_attr = ",".join(recipe_info)
                    card = f'''<div class="ing-card" data-name="{html.escape(item.get('name',''))}" data-desc="{html.escape(item.get('description',''))}" data-recipes="{html.escape(recipes_attr)}" data-src="/uploads/{html.escape(item.get('filename',''))}">
          <img src="/uploads/{html.escape(item.get('filename',''))}" alt="{html.escape(item.get('name',''))}">
          <div class="ing-name">{html.escape(item.get('name',''))}</div>
        </div>'''
                    cards.append(card)
                cards_html = "\n".join(cards)
            else:
                cards_html = '<p style="text-align:center;color:#999;">這個部門還沒有食材</p>'
            self.send_html(f'''<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8">
  <title>{name} · 超級市場</title>
  <link rel="stylesheet" href="/static/css/style.css">
  <style>
    body {{ background: #f5efe6; margin: 0; padding: 2rem; }}
    h1 {{ font-family: 'ZCOOL XiaoWei', serif; color: #4a3f35; text-align: center; }}
    .back {{ display: block; text-align: center; color: #c47a5a; margin-bottom: 1rem; }}
    .ing-grid {{ display: flex; flex-wrap: wrap; gap: 1.5rem; justify-content: center; max-width: 1000px; margin: 0 auto; }}
    .ing-card {{ width: 180px; background: #fff; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 8px rgba(74,63,53,0.1); cursor: pointer; }}
    .ing-card img {{ width: 100%; height: 140px; object-fit: cover; }}
    .ing-name {{ padding: 0.6rem; text-align: center; font-size: 0.95rem; color: #4a3f35; }}
    .ing-modal {{ display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(30,25,20,0.85); z-index: 500; align-items: center; justify-content: center; }}
    .ing-modal.show {{ display: flex; }}
    .ing-detail {{ background: #fffef9; border-radius: 8px; max-width: 500px; width: 90%; max-height: 80vh; overflow-y: auto; }}
    .ing-detail img {{ width: 100%; height: 250px; object-fit: cover; }}
    .ing-detail-info {{ padding: 1.2rem; }}
    .ing-detail h2 {{ margin: 0 0 0.5rem; color: #4a3f35; }}
    .ing-detail p {{ margin: 0.4rem 0; color: #5a4e44; font-size: 0.95rem; }}
    .ing-detail .label {{ color: #999; font-size: 0.85rem; }}
    .ing-close {{ position: absolute; top: 1rem; right: 1rem; background: rgba(255,255,255,0.2); border: none; color: #fff; width: 36px; height: 36px; border-radius: 50%; font-size: 1.3rem; cursor: pointer; }}
  </style>
</head>
<body>
  <a href="/supermarket" class="back">← 返回超級市場</a>
  <h1>{name}</h1>
  <div class="ing-grid">{cards_html}</div>
  <div class="ing-modal" id="ing-modal">
    <button class="ing-close" id="ing-close">×</button>
    <div class="ing-detail">
      <img src="" alt="" id="ing-img">
      <div class="ing-detail-info">
        <h2 id="ing-name"></h2>
        <p><span class="label">簡介：</span><span id="ing-desc"></span></p>
       <p><span class="label">可煮食譜：</span></p>
       <div id="ing-recipes"></div>
       <button id="add-to-shopping" style="margin-top:1rem;padding:0.5rem 1rem;background:#c47a5a;color:#fff;border:none;border-radius:6px;cursor:pointer;float:right;">新增至購物清單</button>
       <div style="clear:both;"></div>
     </div>
    </div>
  </div>
  <script>
    var modal = document.getElementById('ing-modal');
    document.querySelectorAll('.ing-card').forEach(function(card) {{
      card.onclick = function() {{
        document.getElementById('ing-img').src = this.dataset.src;
        document.getElementById('ing-name').textContent = this.dataset.name;
        document.getElementById('ing-desc').textContent = this.dataset.desc || '暫無';
        document.getElementById('ing-desc').textContent = this.dataset.desc || '暫無';
        var recipes = this.dataset.recipes || '';
        var recipesHtml = '';
        if (recipes) {{
          var list = recipes.split(',');
          for (var i = 0; i < list.length; i++) {{
            var parts = list[i].split('|');
            if (parts.length >= 2) {{
              recipesHtml += '<a href="/menu?open=' + parts[0] + '" style="display:block;color:#c47a5a;margin:0.3rem 0;">' + parts[1] + '</a>';
            }}
          }}
        }}
        document.getElementById('ing-recipes').innerHTML = recipesHtml || '暫無';
        modal.classList.add('show');
      }};
    }});
    document.getElementById('ing-close').onclick = function() {{ modal.classList.remove('show'); }};
    document.getElementById('add-to-shopping').onclick = function() {{
      var name = document.getElementById('ing-name').textContent;
      if (!name) return;
      fetch('/shopping/add-ingredient', {{
        method: 'POST',
        headers: {{'Content-Type': 'application/json'}},
        body: JSON.stringify({{name: name}})
      }}).then(function() {{
        alert('已加入購物清單！');
      }});
    }};
    modal.onclick = function(e) {{ if (e.target === modal) modal.classList.remove('show'); }};
  </script>
</body>
</html>''')
            return

        if path == "/memories":
            memories = load_memories()
            memories = sorted(memories, key=lambda x: x.get("created_at", ""))
            with open(os.path.join(TEMPLATES_DIR, "memories.html"), "r", encoding="utf-8") as f:
                tpl = f.read()
            if memories:
                photos = []
                for i, m in enumerate(memories):
                    x = m.get("x", 40 + (i % 6) * 180)
                    y = m.get("y", 40 + (i // 6) * 200)
                    rot = m.get("rot", 0)
                    scale = m.get("scale", 1)
                    photo = f'<div class="polaroid" data-id="{html.escape(m["id"])}" data-rot="{rot}" data-scale="{scale}" data-src="/uploads/{html.escape(m["filename"])}" data-date="{html.escape(m.get("created_at", ""))}" data-note="{html.escape(m.get("note", ""))}" style="left:{x}px;top:{y}px;transform:rotate({rot}deg) scale({scale});"><img src="/uploads/{html.escape(m["filename"])}" alt=""><div class="date-label">{html.escape(m.get("created_at", ""))}</div></div>'
                    photos.append(photo)
                photos_html = "\n".join(photos)
            else:
                photos_html = '<div class="empty-msg">還沒有回憶</div>'
            self.send_html(tpl.replace("<!-- PHOTOS_PLACEHOLDER -->", photos_html))
            return

        if path == "/admin":
            if is_logged_in(self):
                self.send_redirect("/admin/dashboard")
            else:
                self.send_html(render_admin_login())
            return

        if path == "/admin/dashboard":
            if not is_logged_in(self):
                self.send_redirect("/admin")
                return
            works = load_works()
            works = sorted(works, key=lambda x: x.get("created_at", ""), reverse=True)
            self.send_html(render_admin(works))
            return        
        if path == "/admin/dishes":
            if not is_logged_in(self):
                self.send_redirect("/admin")
                return
            works = load_works()
            works = sorted(works, key=lambda x: x.get("created_at", ""), reverse=True)
            self.send_html(render_dishes_admin(works))
            return

        if path == "/admin/memories":
            if not is_logged_in(self):
                self.send_redirect("/admin")
                return
            memories = load_memories()
            memories = sorted(memories, key=lambda x: x.get("created_at", ""), reverse=True)
            self.send_html(render_memories_admin(memories))
            return


        if path.startswith("/admin/edit-memory/"):
            if not is_logged_in(self):
                self.send_redirect("/admin")
                return
            mem_id = path.split("/")[-1]
            memories = load_memories()
            mem = None
            for m in memories:
                if m.get("id") == mem_id:
                    mem = m
                    break
            if not mem:
                self.send_redirect("/admin/dashboard")
                return
            html_content = f'''<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8">
  <title>編輯 Memories</title>
  <link rel="stylesheet" href="/static/css/style.css">
</head>
<body>
  <div class="admin-dashboard">
    <div class="admin-header">
      <h1>編輯 Memories</h1>
      <a href="/admin/dashboard">← 返回</a>
    </div>
    <section class="upload-section">
      <form method="POST" action="/admin/edit-memory/{html.escape(mem['id'])}">
        <div class="form-group">
          <img src="/uploads/{html.escape(mem['filename'])}" style="max-width:200px;">
        </div>
        <div class="form-group">
          <label>日期</label>
          <input type="text" name="date" value="{html.escape(mem.get('created_at', ''))}" style="width:100%;padding:0.7rem;border:1px solid #ccc;border-radius:4px;">
        </div>
        <div class="form-group">
          <label>照片資訊</label>
          <input type="text" name="note" value="{html.escape(mem.get('note', ''))}" style="width:100%;padding:0.7rem;border:1px solid #ccc;border-radius:4px;">
        </div>
        <button type="submit" class="btn">儲存</button>
      </form>
    </section>
  </div>
</body>
</html>'''
            self.send_html(html_content)
            return

        if path.startswith("/admin/edit/"):
            if not is_logged_in(self):
                self.send_redirect("/admin")
                return
            work_id = path.split("/")[-1]
            works = load_works()
            work = None
            for w in works:
                if w.get("id") == work_id:
                    work = w
                    break
            if not work:
                self.send_redirect("/admin/dashboard")
                return
            self.send_html(render_edit_dish(work))
            return

        if path == "/admin/logout":
            sid = get_session_id(self)
            if sid and sid in SESSIONS:
                del SESSIONS[sid]
            self.send_redirect("/admin", set_cookie="sid=; Path=/; Max-Age=0")
            return

        if path.startswith("/uploads/"):
            filename = os.path.basename(path)
            filepath = os.path.join(UPLOAD_DIR, filename)
            self.send_file(filepath)
            return

        if path.startswith("/static/"):
            rel = path[len("/static/"):]
            filepath = os.path.join(STATIC_DIR, rel)
            self.send_file(filepath)
            return

        if path.startswith("/like/"):
            work_id = path.split("/")[-1]
            works = load_works()
            for w in works:
                if w.get("id") == work_id:
                    self.send_json({"likes": w.get("likes", 0)})
                    return
            self.send_json({"likes": 0}, 404)
            return

        if path.startswith("/comments/"):
            work_id = path.split("/")[-1]
            works = load_works()
            for w in works:
                if w.get("id") == work_id:
                    self.send_json({"comments": w.get("comments", [])})
                    return
            self.send_json({"comments": []}, 404)
            return

        self.send_error(404)

    def do_POST(self):
        try:
            parsed = urlparse(self.path)
            path = unquote(parsed.path)

            if path.startswith("/shopping/add-dish/"):
                wid = path.split("/")[-1]
                works = load_works()
                dish = next((w for w in works if w.get("id") == wid), None)
                if dish and dish.get("ingredients"):
                    ingredients_db = load_ingredients()
                    id_to_name = {ing["id"]: ing["name"] for ing in ingredients_db}
                    items = load_shopping()
                    for ing_id in dish["ingredients"]:
                        name = id_to_name.get(ing_id)
                        if name and name.strip():
                            items.append({"id": uuid.uuid4().hex[:8], "name": name.strip(), "done": False})
                    save_shopping(items)
                self.send_redirect("/shopping")
                return

            if path == "/memories/move":
                length = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(length).decode("utf-8")
                try:
                    data = json.loads(body)
                    mid = data.get("id")
                    x = data.get("x", 0)
                    y = data.get("y", 0)
                    memories = load_memories()
                    for m in memories:
                        if m.get("id") == mid:
                            m["x"] = int(x)
                            m["y"] = int(y)
                            break
                    save_memories(memories)
                except:
                    pass
                self.send_json({"success": True})
                return

            if path == "/memories/state":
                length = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(length).decode("utf-8")
                try:
                    data = json.loads(body)
                    mid = data.get("id")
                    rot = data.get("rot", 0)
                    zoomed = data.get("zoomed", 0)
                    memories = load_memories()
                    for m in memories:
                        if m.get("id") == mid:
                            m["rot"] = int(rot)
                            m["scale"] = float(data.get("scale", 1))
                            break
                    save_memories(memories)
                except:
                    pass
                self.send_json({"success": True})
                return

            if path == "/shopping/add":
                length = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(length).decode("utf-8")
                params = parse_qs(body)
                name = params.get("name", [""])[0].strip()
                if name:
                    items = load_shopping()
                    items.append({"id": str(uuid.uuid4())[:8], "name": name, "done": False})
                    save_shopping(items)
                self.send_json({"success": True})
                return


            if path.startswith("/shopping/toggle/"):
                item_id = path.split("/")[-1]
                items = load_shopping()
                for item in items:
                    if item.get("id") == item_id:
                        item["done"] = not item.get("done", False)
                        break
                save_shopping(items)
                self.send_json({"success": True})
                return

            if path.startswith("/shopping/delete/"):
                item_id = path.split("/")[-1]
                items = load_shopping()
                items = [i for i in items if i.get("id") != item_id]
                save_shopping(items)
                self.send_json({"success": True})
                return

            if path == "/shopping/add-ingredient":
                length = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(length).decode("utf-8")
                try:
                    data = json.loads(body)
                    name = data.get("name", "").strip()
                    if name:
                        items = load_shopping()
                        items.append({"id": uuid.uuid4().hex[:8], "name": name, "done": False})
                        save_shopping(items)
                except:
                    pass
                self.send_json({"success": True})
                return

            if path == "/shopping/send":
                items = load_shopping()
                pending = [i["name"] for i in items if not i.get("done")]
                if pending:
                    message = "🛒 購物清單\n\n" + "\n".join(f"• {name}" for name in pending)
                    import subprocess
                    subprocess.run(["python3", "-c", f'''
import urllib.request
TOKEN = "9238204766:AAF6kdNY90qyUcFgi2Htt4t5zwUKrrI8Ra8"
CHAT_ID = "966309508"
message = """{message}"""
url = f"https://api.telegram.org/bot{{TOKEN}}/sendMessage?chat_id={{CHAT_ID}}&text={{urllib.parse.quote(message)}}"
import urllib.parse
urllib.request.urlopen(url)
'''], capture_output=True)
                self.send_json({"success": True})
                return


            if path == "/admin":
                length = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(length).decode("utf-8")
                params = parse_qs(body)
                password = params.get("password", [""])[0]
                if password == ADMIN_PASSWORD:
                    sid = create_session()
                    self.send_redirect("/admin/dashboard", set_cookie=f"sid={sid}; Path=/; HttpOnly")
                else:
                    self.send_html(render_admin_login("密碼錯誤"))
                return

            if path == "/admin/upload-expiry":
                if not is_logged_in(self):
                    self.send_redirect("/admin")
                    return
                length = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(length).decode("utf-8")
                params = parse_qs(body)
                name = params.get("name", [""])[0].strip()
                if not name:
                    self.send_redirect("/admin/expiry")
                    return
                items = load_expiry()
                items.append({
                    "id": str(uuid.uuid4())[:8],
                    "name": name,
                    "quantity": int(params.get("quantity", ["1"])[0] or 1),
                    "location": params.get("location", ["雪櫃"])[0],
                    "expiry_date": params.get("expiry_date", [""])[0]
                })
                save_expiry(items)
                self.send_redirect("/admin/expiry")
                return

            if path.startswith("/admin/delete-expiry/"):
                if not is_logged_in(self):
                    self.send_redirect("/admin")
                    return
                item_id = path.split("/")[-1]
                items = load_expiry()
                items = [i for i in items if i.get("id") != item_id]
                save_expiry(items)
                self.send_redirect("/admin/expiry")
                return

            if path == "/admin/upload-ingredient":
                if not is_logged_in(self):
                    self.send_redirect("/admin")
                    return
                content_type = self.headers.get("Content-Type", "")
                form = cgi.FieldStorage(fp=self.rfile, headers=self.headers, environ={"REQUEST_METHOD": "POST", "CONTENT_TYPE": content_type})
                name = (form.getvalue("name") or "").strip() if "name" in form else ""
                if not name or "image" not in form:
                    self.send_redirect("/admin/ingredients")
                    return
                file_item = form["image"]
                filename = getattr(file_item, "filename", None)
                if not filename:
                    self.send_redirect("/admin/ingredients")
                    return
                ext = os.path.splitext(filename)[1].lower()
                if ext not in ALLOWED_EXT:
                    self.send_redirect("/admin/ingredients")
                    return
                new_filename = f"ing_{uuid.uuid4().hex[:8]}{ext}"
                filepath = os.path.join(UPLOAD_DIR, new_filename)
                file_data = file_item.file.read()
                compressed = compress_image(file_data)
                with open(filepath, "wb") as f:
                    f.write(compressed)
                ingredients = load_ingredients()
                ingredients.append({
                    "id": str(uuid.uuid4())[:8],
                    "name": name,
                    "filename": new_filename,
                    "department": form.getvalue("department") or "meat",
                    "seafood_type": form.getvalue("seafood_type") or "",
                    "meat_type": form.getvalue("meat_type") or "",
                    "produce_type": (form.getlist("produce_type")[0] if form.getlist("produce_type") else "") if hasattr(form, "getlist") else (form.getvalue("produce_type") or ""),
                    "description": form.getvalue("description") or "",
                    "recipes": form.getlist("recipes") if hasattr(form, "getlist") else []
                })
                save_ingredients(ingredients)
                print(f"上傳食材：{name}")
                self.send_redirect("/admin/ingredients")
                return

            if path.startswith("/admin/edit-ingredient/"):
                if not is_logged_in(self):
                    self.send_redirect("/admin")
                    return
                ing_id = path.split("/")[-1]
                length = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(length).decode("utf-8")
                params = parse_qs(body)
                ingredients = load_ingredients()
                for i in ingredients:
                    if i.get("id") == ing_id:
                        i["name"] = params.get("name", [i.get("name","")])[0]
                        i["department"] = params.get("department", ["meat"])[0]
                        i["description"] = params.get("description", [""])[0]
                        i["recipes"] = params.get("recipes", [])
                        break
                save_ingredients(ingredients)
                self.send_redirect("/admin/ingredients")
                return

            if path.startswith("/admin/delete-ingredient/"):
                if not is_logged_in(self):
                    self.send_redirect("/admin")
                    return
                ing_id = path.split("/")[-1]
                ingredients = load_ingredients()
                new_ingredients = []
                for i in ingredients:
                    if i.get("id") == ing_id:
                        fp = os.path.join(UPLOAD_DIR, i.get("filename", ""))
                        if os.path.exists(fp):
                            os.remove(fp)
                    else:
                        new_ingredients.append(i)
                save_ingredients(new_ingredients)
                self.send_redirect("/admin/ingredients")
                return

            if path == "/admin/upload-memory":
                if not is_logged_in(self):
                    self.send_redirect("/admin")
                    return
                content_type = self.headers.get("Content-Type", "")
                form = cgi.FieldStorage(fp=self.rfile, headers=self.headers, environ={"REQUEST_METHOD": "POST", "CONTENT_TYPE": content_type})
                if "image" not in form:
                    self.send_redirect("/admin/dashboard")
                    return
                file_item = form["image"]
                filename = getattr(file_item, "filename", None)
                if not filename:
                    self.send_redirect("/admin/dashboard")
                    return
                ext = os.path.splitext(filename)[1].lower()
                if ext not in ALLOWED_EXT:
                    self.send_redirect("/admin/dashboard")
                    return
                new_filename = f"mem_{uuid.uuid4().hex[:8]}{ext}"
                filepath = os.path.join(UPLOAD_DIR, new_filename)
                with open(filepath, "wb") as f:
                    f.write(file_item.file.read())
                memories = load_memories()
                mem_date = (form.getvalue("date") or "").strip() if "date" in form else datetime.now().strftime("%Y-%m-%d")
                mem_note = (form.getvalue("note") or "").strip() if "note" in form else ""
                memories.append({"id": str(uuid.uuid4())[:8], "filename": new_filename, "created_at": mem_date, "note": mem_note})
                save_memories(memories)
                print(f"上傳 Memories：{new_filename}")
                self.send_redirect("/admin/dashboard")
                return

            if path.startswith("/admin/edit-memory/"):
                if not is_logged_in(self):
                    self.send_redirect("/admin")
                    return
                mem_id = path.split("/")[-1]
                length = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(length).decode("utf-8")
                params = parse_qs(body)
                new_date = params.get("date", [""])[0].strip()
                new_note = params.get("note", [""])[0].strip()
                memories = load_memories()
                for m in memories:
                    if m.get("id") == mem_id:
                        if new_date:
                            m["created_at"] = new_date
                        m["note"] = new_note
                        break
                save_memories(memories)
                self.send_redirect("/admin/dashboard")
                return
            if path.startswith("/admin/edit/") and "/edit-memory/" not in path:
                if not is_logged_in(self):
                    self.send_redirect("/admin")
                    return
                work_id = path.split("/")[-1]
                length = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(length).decode("utf-8")
                params = parse_qs(body)
                works = load_works()
                for w in works:
                    if w.get("id") == work_id:
                        w["title"] = params.get("title", [w["title"]])[0]
                        w["description"] = params.get("description", [""])[0]
                        w["steps"] = params.get("steps", [""])[0]
                        w["ingredients"] = params.get("ingredients", [])
                        seasons = params.get("season", [])
                        w["season"] = ",".join(seasons) if seasons else ""
                        break
                save_works(works)
                self.send_redirect("/admin/dishes")
                return

            if path.startswith("/admin/delete-memory/"):
                if not is_logged_in(self):
                    self.send_redirect("/admin")
                    return
                mem_id = path.split("/")[-1]
                memories = load_memories()
                new_memories = []
                for m in memories:
                    if m.get("id") == mem_id:
                        fp = os.path.join(UPLOAD_DIR, m.get("filename", ""))
                        if os.path.exists(fp):
                            os.remove(fp)
                    else:
                        new_memories.append(m)
                save_memories(new_memories)
                self.send_redirect("/admin/dashboard")
                return

            if path == "/admin/upload":
                if not is_logged_in(self):
                    self.send_redirect("/admin")
                    return
                content_type = self.headers.get("Content-Type", "")
                form = cgi.FieldStorage(fp=self.rfile, headers=self.headers, environ={"REQUEST_METHOD": "POST", "CONTENT_TYPE": content_type})
                title = (form.getvalue("title") or "").strip() if "title" in form else ""
                if not title or "image" not in form:
                    self.send_redirect("/admin/dashboard")
                    return
                file_item = form["image"]
                filename = getattr(file_item, "filename", None)
                if not filename:
                    self.send_redirect("/admin/dashboard")
                    return
                ext = os.path.splitext(filename)[1].lower()
                if ext not in ALLOWED_EXT:
                    self.send_redirect("/admin/dashboard")
                    return
                new_filename = f"{uuid.uuid4().hex[:8]}{ext}"
                filepath = os.path.join(UPLOAD_DIR, new_filename)
                with open(filepath, "wb") as f:
                    f.write(file_item.file.read())
                steps = (form.getvalue("steps") or "").strip() if "steps" in form else ""
                description = (form.getvalue("description") or "").strip() if "description" in form else ""
                category = (form.getvalue("category") or "主食").strip() if "category" in form else "主食"
                country = (form.getvalue("country") or "").strip() if "country" in form else ""
                seasons = form.getlist("season") if hasattr(form, "getlist") else []
                season = ",".join(seasons) if isinstance(seasons, list) else ""
                works = load_works()
                works.append({"id": str(uuid.uuid4())[:8], "title": title, "filename": new_filename, "created_at": datetime.now().strftime("%Y-%m-%d"), "steps": steps, "likes": 0, "comments": [], "category": category, "tags": [], "country": country, "season": season, "description": description, "ingredients": form.getlist("ingredients") if hasattr(form, "getlist") else []})
                save_works(works)
                print(f"上傳菜色：{title}")
                self.send_redirect("/admin/dashboard")
                return

            if path.startswith("/admin/delete/"):
                if not is_logged_in(self):
                    self.send_redirect("/admin")
                    return
                work_id = path.split("/")[-1]
                works = load_works()
                new_works = []
                for w in works:
                    if w.get("id") == work_id:
                        fp = os.path.join(UPLOAD_DIR, w.get("filename", ""))
                        if os.path.exists(fp):
                            os.remove(fp)
                    else:
                        new_works.append(w)
                save_works(new_works)
                self.send_redirect("/admin/dashboard")
                return

            if path.startswith("/like/"):
                work_id = path.split("/")[-1]
                works = load_works()
                for w in works:
                    if w.get("id") == work_id:
                        w["likes"] = w.get("likes", 0) + 1
                        save_works(works)
                        self.send_json({"success": True, "likes": w["likes"]})
                        return
                self.send_json({"success": False}, 404)
                return

            if path.startswith("/comment/"):
                work_id = path.split("/")[-1]
                length = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(length).decode("utf-8")
                params = parse_qs(body)
                name = params.get("name", [""])[0].strip() or "匿名"
                text = params.get("text", [""])[0].strip()
                if not text:
                    self.send_json({"success": False}, 400)
                    return
                works = load_works()
                for w in works:
                    if w.get("id") == work_id:
                        comment = {"id": str(uuid.uuid4())[:8], "name": name, "text": text, "time": datetime.now().strftime("%Y-%m-%d %H:%M")}
                        w.setdefault("comments", []).append(comment)
                        save_works(works)
                        self.send_json({"success": True, "comments": w["comments"]})
                        return
                self.send_json({"success": False}, 404)
                return

            self.send_error(404)
        except Exception as e:
            print(f"POST Error: {e}")
            self.send_error(500)

def main():
    print("=" * 40)
    print("  溱溱有味 · 美食手帳")
    print("=" * 40)
    print(f"前台： http://127.0.0.1:{PORT}/")
    print(f"後台： http://127.0.0.1:{PORT}/admin")
    print(f"密碼： {ADMIN_PASSWORD}")
    print("按 Ctrl+C 停止")
    print("=" * 40)
    server = HTTPServer(("0.0.0.0", PORT), PortfolioHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n伺服器已停止")
        server.server_close()

if __name__ == "__main__":
    main()

