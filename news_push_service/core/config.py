"""配置加载模块：读取和校验 config.yaml"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

import yaml


class ConfigError(Exception):
    """配置错误"""
    pass


@dataclass
class RssSource:
    name: str
    url: str
    enabled: bool = True


@dataclass
class SmtpConfig:
    host: str
    port: int
    user: str
    password: str
    use_ssl: bool = True
    from_name: str = "News Monitor"


@dataclass
class PollingConfig:
    interval_minutes: int = 5
    max_entries_per_feed: int = 5


@dataclass
class Config:
    sources: List[RssSource]
    keywords: List[str]
    smtp: SmtpConfig
    polling: PollingConfig
    recipients: List[str]
    data_dir: Path = field(default_factory=lambda: Path("data"))


def load_config(config_path: str = "config.yaml", strict: bool = True) -> Config:
    """加载并校验配置文件。

    strict=True: SMTP/邮箱等必填字段缺失时抛出 ConfigError（用于轮询服务）
    strict=False: 必填字段缺失时使用空默认值（用于 Web 管理界面）
    """
    path = Path(config_path)
    if not path.exists():
        raise ConfigError(f"配置文件不存在: {config_path}")

    with open(path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    if raw is None:
        raise ConfigError(f"配置文件为空: {config_path}")

    # 解析 sources
    sources = []
    for s in raw.get("sources", []):
        sources.append(RssSource(
            name=s["name"],
            url=s["url"],
            enabled=s.get("enabled", True),
        ))

    if not sources:
        if strict:
            raise ConfigError("配置文件中没有定义任何 RSS 源 (sources)")

    # 解析 keywords
    keywords = raw.get("keywords", [])
    if not keywords and strict:
        print("[WARN] 未配置关键词 (keywords)，所有文章都将被跳过")

    # 解析 SMTP
    smtp_raw = raw.get("smtp", {})
    smtp_password = smtp_raw.get("password", "")
    if not smtp_password:
        smtp_password = os.environ.get("NEWS_SMTP_PASSWORD", "")
    if not smtp_password:
        smtp_password = os.environ.get("SMTP_PASSWORD", "")

    smtp = SmtpConfig(
        host=smtp_raw.get("host", "smtp.qq.com"),
        port=smtp_raw.get("port", 465),
        user=smtp_raw.get("user", ""),
        password=smtp_password,
        use_ssl=smtp_raw.get("use_ssl", True),
        from_name=smtp_raw.get("from_name", "News Monitor"),
    )

    if strict:
        if not smtp.user:
            raise ConfigError("未配置 SMTP 用户名 (smtp.user)")
        if not smtp.password:
            raise ConfigError(
                "未配置 SMTP 密码，请在 config.yaml 的 smtp.password 中填写，"
                "或设置环境变量 NEWS_SMTP_PASSWORD"
            )

    # 解析 polling
    polling_raw = raw.get("polling", {})
    polling = PollingConfig(
        interval_minutes=polling_raw.get("interval_minutes", 5),
        max_entries_per_feed=polling_raw.get("max_entries_per_feed", 5),
    )

    # 解析 recipients
    recipients = raw.get("recipients", [])
    if not recipients and strict:
        raise ConfigError("未配置邮件接收人 (recipients)")

    return Config(
        sources=sources,
        keywords=keywords,
        smtp=smtp,
        polling=polling,
        recipients=recipients,
    )
