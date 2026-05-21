"""RSS 抓取模块：使用 feedparser 解析 RSS/Atom 订阅源"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional
from time import mktime

import feedparser
import requests

from .config import RssSource

logger = logging.getLogger(__name__)


@dataclass
class NewsEntry:
    title: str
    link: str
    summary: str = ""
    published_at: str = ""
    source_name: str = ""
    feed_url: str = ""


def _parse_date(entry) -> str:
    """从 feedparser entry 中提取日期，返回 ISO 格式字符串"""
    time_struct = entry.get("published_parsed") or entry.get("updated_parsed")
    if time_struct:
        try:
            return datetime.fromtimestamp(mktime(time_struct)).isoformat()
        except Exception:
            pass
    return ""


def _extract_summary(entry, max_len: int = 500) -> str:
    """提取摘要并截断"""
    raw = entry.get("summary") or entry.get("description") or ""
    # 去除 HTML 标签（简单处理）
    import re
    text = re.sub(r"<[^>]+>", "", raw)
    text = text.strip()
    if len(text) > max_len:
        text = text[:max_len] + "..."
    return text


def fetch_feed(source: RssSource, max_entries: int = 5) -> List[NewsEntry]:
    """抓取单个 RSS 源，返回标准化新闻条目列表"""
    logger.info(f"正在抓取: {source.name} ({source.url})")

    try:
        resp = requests.get(source.url, timeout=15, headers={
            "User-Agent": "NewsPushBot/1.0 (RSS Reader)"
        })
        resp.raise_for_status()
    except requests.RequestException as e:
        logger.error(f"网络请求失败 [{source.name}]: {e}")
        return []

    feed = feedparser.parse(resp.content)

    if feed.bozo and not feed.entries:
        logger.warning(f"RSS 解析异常 [{source.name}]: {feed.bozo_exception}")
        return []

    entries = []
    for entry in feed.entries[:max_entries]:
        title = entry.get("title", "").strip()
        link = entry.get("link", "").strip()

        if not title or not link:
            continue

        entries.append(NewsEntry(
            title=title,
            link=link,
            summary=_extract_summary(entry),
            published_at=_parse_date(entry),
            source_name=source.name,
            feed_url=source.url,
        ))

    logger.info(f"抓取完成 [{source.name}]: {len(entries)} 条")
    return entries
