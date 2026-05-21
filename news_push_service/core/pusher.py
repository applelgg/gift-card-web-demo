"""邮件推送模块：通过 SMTP 发送 HTML 格式新闻邮件"""

import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import List

from .config import Config
from .fetcher import NewsEntry

logger = logging.getLogger(__name__)


def _build_html(entry: NewsEntry, matched_keywords: List[str]) -> str:
    keywords_str = "、".join(matched_keywords)
    published = entry.published_at or "未知"
    summary = entry.summary or "（无摘要）"

    return f"""\
<html>
<body style="font-family: 'Microsoft YaHei', Arial, sans-serif; max-width: 600px; margin: 0 auto;">
    <h2 style="color: #333;">{entry.title}</h2>
    <p><strong>来源：</strong>{entry.source_name}</p>
    <p><strong>匹配关键词：</strong>{keywords_str}</p>
    <p><strong>发布时间：</strong>{published}</p>
    <blockquote style="background: #f5f5f5; padding: 12px; border-left: 3px solid #2196F3; margin: 12px 0;">
        {summary}
    </blockquote>
    <p><a href="{entry.link}" style="color: #2196F3;">阅读全文</a></p>
    <hr style="border: none; border-top: 1px solid #eee; margin-top: 20px;">
    <p style="color: #999; font-size: 12px;">此邮件由 News Push Service 自动发送</p>
</body>
</html>"""


def send_email(config: Config, entry: NewsEntry, matched_keywords: List[str]) -> bool:
    """发送单条新闻邮件，返回是否成功"""
    subject = f"[{entry.source_name}] {entry.title}"
    # 截断过长的标题
    if len(subject) > 200:
        subject = subject[:197] + "..."

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"{config.smtp.from_name} <{config.smtp.user}>"
    msg["To"] = ", ".join(config.recipients)

    html_body = _build_html(entry, matched_keywords)
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    try:
        if config.smtp.use_ssl:
            server = smtplib.SMTP_SSL(config.smtp.host, config.smtp.port, timeout=10)
        else:
            server = smtplib.SMTP(config.smtp.host, config.smtp.port, timeout=10)
            server.starttls()

        server.login(config.smtp.user, config.smtp.password)
        server.sendmail(config.smtp.user, config.recipients, msg.as_string())
        server.quit()
        logger.info(f"邮件发送成功: {entry.title[:50]}")
        return True

    except smtplib.SMTPException as e:
        logger.error(f"邮件发送失败 [{entry.source_name}]: {e}")
        return False
