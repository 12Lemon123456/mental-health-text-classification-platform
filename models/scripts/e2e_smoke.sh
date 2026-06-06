#!/usr/bin/env bash
# 端到端：调用 Python 韧性编排（单模块失败不中断整批）
# 用法：在项目根 psych_text_cls_system/ 下执行
#   bash scripts/e2e_smoke.sh
#   bash scripts/e2e_smoke.sh -- --skip-bert --no-figures
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
exec python scripts/run_all_modules_tests.py "$@"
