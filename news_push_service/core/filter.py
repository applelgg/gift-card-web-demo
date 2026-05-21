"""关键词过滤模块：大小写不敏感的子串匹配"""

from typing import List

from .fetcher import NewsEntry


def matches_keywords(entry: NewsEntry, keywords: List[str]) -> List[str]:
    """检查新闻条目是否匹配关键词，返回命中的关键词列表"""
    if not keywords:
        return []

    search_text = f"{entry.title} {entry.summary}".lower()
    matched = []

    for kw in keywords:
        if kw.lower() in search_text:
            matched.append(kw)

    return matched
