#!/usr/bin/env python3
"""
命令行入口：在项目根目录执行
  python run.py --config configs/tfidf_nb.yaml
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.main import main

if __name__ == "__main__":
    import logging

    # 未配置 root 时，子模块 logger 的 INFO 也能落到控制台（便于 [参数联调] 排查）
    if not logging.root.handlers:
        logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    main()
