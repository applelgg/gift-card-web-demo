"""主调度模块：编排抓取 → 过滤 → 去重 → 推送 → 记录的完整流程"""

import logging
import signal
import sys
import time
from typing import Optional

from .config import Config, load_config
from .fetcher import fetch_feed
from .filter import matches_keywords
from .pusher import send_email
from .storage import NewsStorage

logger = logging.getLogger(__name__)

_running = True


def _handle_signal(signum, frame):
    global _running
    logger.info("收到停止信号，正在退出...")
    _running = False


def run_polling(config: Config, storage: NewsStorage):
    """主轮询循环"""
    global _running
    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    logger.info("=" * 50)
    logger.info("网络新闻推送服务已启动")
    logger.info(f"监控 {len(config.sources)} 个 RSS 源")
    logger.info(f"关键词: {', '.join(config.keywords)}")
    logger.info(f"轮询间隔: {config.polling.interval_minutes} 分钟")
    logger.info(f"邮件接收: {', '.join(config.recipients)}")
    logger.info("=" * 50)

    enabled_sources = [s for s in config.sources if s.enabled]
    if not enabled_sources:
        logger.warning("没有启用的 RSS 源，服务将空闲运行")

    while _running:
        cycle_start = time.time()
        total_fetched = 0
        total_matched = 0
        total_pushed = 0

        for source in enabled_sources:
            try:
                entries = fetch_feed(source, config.polling.max_entries_per_feed)
            except Exception:
                logger.exception(f"抓取异常 [{source.name}]")
                continue

            total_fetched += len(entries)

            for entry in entries:
                try:
                    # 去重检查
                    if storage.is_pushed(entry.link):
                        continue

                    # 关键词过滤
                    matched = matches_keywords(entry, config.keywords)
                    if not matched:
                        continue

                    total_matched += 1

                    # 发送邮件
                    success = send_email(config, entry, matched)
                    status = "sent" if success else "failed"

                    # 记录入库（发送失败也入库，避免死循环重试）
                    storage.mark_pushed(
                        source_name=entry.source_name,
                        feed_url=entry.feed_url,
                        title=entry.title,
                        link=entry.link,
                        summary=entry.summary,
                        published_at=entry.published_at,
                        matched_keywords=matched,
                        status=status,
                    )

                    if success:
                        total_pushed += 1

                except Exception:
                    logger.exception(f"处理条目异常: {entry.title[:50]}")

        elapsed = time.time() - cycle_start
        logger.info(
            f"本轮完成: 抓取={total_fetched}, 匹配={total_matched}, "
            f"推送={total_pushed}, 耗时={elapsed:.1f}s"
        )

        # 计算剩余等待时间
        sleep_seconds = config.polling.interval_minutes * 60 - elapsed
        if sleep_seconds > 0 and _running:
            logger.debug(f"等待 {sleep_seconds:.0f} 秒后进入下一轮...")
            # 分段 sleep，以便响应中断信号
            while sleep_seconds > 0 and _running:
                chunk = min(sleep_seconds, 10)
                time.sleep(chunk)
                sleep_seconds -= chunk

    logger.info("服务已停止")
