"""Web 管理界面 - FastAPI 应用"""

import sys
from pathlib import Path

# 将 news_push_service 目录加入路径，以便导入 core 模块
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

app = FastAPI(title="News Push Service - Web Manager")

templates_dir = Path(__file__).parent / "templates"
static_dir = Path(__file__).parent / "static"

templates = Jinja2Templates(directory=str(templates_dir))
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# 配置文件和数据文件路径（相对于 news_push_service/ 根目录）
BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "config.yaml"
DB_PATH = BASE_DIR / "data" / "news_push.db"


def get_config():
    """重新加载配置（非严格模式，允许 SMTP 未配置）"""
    from core.config import load_config, ConfigError
    try:
        return load_config(str(CONFIG_PATH), strict=False)
    except ConfigError as e:
        # 配置严重损坏时返回空配置让界面能加载
        from core.config import Config, SmtpConfig, PollingConfig
        return Config(
            sources=[],
            keywords=[],
            smtp=SmtpConfig(host="", port=465, user="", password=""),
            polling=PollingConfig(),
            recipients=[],
        )


def get_storage():
    from core.storage import NewsStorage
    return NewsStorage(str(DB_PATH))


# ---- Routes ----

from fastapi import Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    config = get_config()
    storage = get_storage()
    stats = storage.get_stats()
    recent = storage.get_recent(limit=20)

    return templates.TemplateResponse(request, "index.html", {
        "request": request,
        "config": config,
        "stats": stats,
        "recent": recent,
    })


@app.get("/sources", response_class=HTMLResponse)
def sources_page(request: Request):
    config = get_config()
    return templates.TemplateResponse(request, "sources.html", {
        "request": request,
        "sources": config.sources,
    })


@app.post("/sources/add")
def add_source(
    request: Request,
    name: str = Form(...),
    url: str = Form(...),
    enabled: bool = Form(False),
):
    import yaml

    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    raw["sources"].append({
        "name": name,
        "url": url,
        "enabled": enabled,
    })

    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        yaml.dump(raw, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

    return RedirectResponse("/sources", status_code=303)


@app.get("/sources/toggle/{index}")
def toggle_source(index: int):
    import yaml

    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    if 0 <= index < len(raw["sources"]):
        raw["sources"][index]["enabled"] = not raw["sources"][index].get("enabled", True)

    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        yaml.dump(raw, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

    return RedirectResponse("/sources", status_code=303)


@app.get("/sources/delete/{index}")
def delete_source(index: int):
    import yaml

    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    if 0 <= index < len(raw["sources"]):
        raw["sources"].pop(index)

    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        yaml.dump(raw, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

    return RedirectResponse("/sources", status_code=303)


@app.get("/history", response_class=HTMLResponse)
def history_page(request: Request, source: str = ""):
    storage = get_storage()
    source_name = source if source else None
    entries = storage.get_recent(limit=100, source_name=source_name)
    return templates.TemplateResponse(request, "history.html", {
        "request": request,
        "entries": entries,
        "current_source": source,
    })


@app.post("/config/update")
def update_config(
    request: Request,
    keywords: str = Form(""),
    interval_minutes: int = Form(5),
    recipients: str = Form(""),
):
    import yaml

    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    raw["keywords"] = [k.strip() for k in keywords.split(",") if k.strip()]
    raw["polling"]["interval_minutes"] = interval_minutes
    raw["recipients"] = [r.strip() for r in recipients.split(",") if r.strip()]

    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        yaml.dump(raw, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

    return RedirectResponse("/", status_code=303)
