"""网络新闻推送服务 - 入口脚本

用法:
    python run.py                     # 使用默认配置文件 config.yaml
    python run.py -c my_config.yaml   # 使用指定配置文件
"""

import argparse
import logging
import sys

from core.config import ConfigError, load_config
from core.scheduler import run_polling
from core.storage import NewsStorage


def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        stream=sys.stdout,
    )


def main():
    parser = argparse.ArgumentParser(description="网络新闻推送服务")
    parser.add_argument(
        "-c", "--config",
        default="config.yaml",
        help="配置文件路径（默认: config.yaml）",
    )
    args = parser.parse_args()

    setup_logging()
    logger = logging.getLogger(__name__)

    logger.info("正在加载配置...")
    try:
        config = load_config(args.config, strict=True)
    except ConfigError as e:
        logger.error(f"配置错误: {e}")
        sys.exit(1)

    storage = NewsStorage("data/news_push.db")
    logger.info(f"数据库已就绪: data/news_push.db")

    try:
        run_polling(config, storage)
    except KeyboardInterrupt:
        logger.info("用户中断")
    except Exception:
        logger.exception("服务异常退出")
        sys.exit(1)


if __name__ == "__main__":
    main()
