#!/usr/bin/env python3
"""
全模块韧性测试：单模块失败不中断，记录错误并继续；最后输出汇总报告。

策略：
- 不因任一子进程非零退出而终止整次编排
- 将每次 stdout/stderr 追加写入 results/logs/full_module_test_<timestamp>.log
- 生成 results/TEST_RUN_SUMMARY.md（PASS/FAIL 表）

说明：具体「代码级修复」需在失败记录后由开发者处理；本脚本保证「测完所有配置」。
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

DEFAULT_CONFIGS = [
    "configs/tfidf_nb.yaml",
    "configs/tfidf_rf.yaml",
    "configs/rnn.yaml",
    "configs/bilstm.yaml",
    "configs/bert.yaml",
    "configs/tfidf_nb_stability.yaml",
]


@dataclass
class StepResult:
    name: str
    cmd: list[str]
    returncode: int
    ok: bool
    stderr_tail: str = ""
    stdout_tail: str = ""


def _tail(s: str, max_chars: int = 4000) -> str:
    s = s or ""
    if len(s) <= max_chars:
        return s
    return "...[截断]...\n" + s[-max_chars:]


def main() -> int:
    p = argparse.ArgumentParser(description="全模块韧性测试（失败不中断）")
    p.add_argument(
        "--no-figures",
        action="store_true",
        help="传给 run.py，加快部分管线",
    )
    p.add_argument(
        "--skip-bert",
        action="store_true",
        help="跳过 BERT（资源受限时仍测完其余模块）",
    )
    args = p.parse_args()

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = ROOT / "results" / "logs" / f"full_module_test_{ts}.log"
    summary_path = ROOT / "results" / "TEST_RUN_SUMMARY.md"
    log_path.parent.mkdir(parents=True, exist_ok=True)

    configs = list(DEFAULT_CONFIGS)
    if args.skip_bert:
        configs = [c for c in configs if "bert.yaml" not in c]

    extra = ["--no-figures"] if args.no_figures else []

    results: list[StepResult] = []

    def log(msg: str) -> None:
        line = f"{datetime.now().isoformat()} {msg}\n"
        print(msg, flush=True)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(line)

    log("== 全模块测试开始 ==")
    log(f"ROOT={ROOT}")
    log(f"configs={configs}")

    # 依赖探测（失败仅记录，不退出）
    try:
        subprocess.run(
            [sys.executable, "-c", "import yaml, sklearn, torch, transformers"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        log("deps 检查: OK")
    except subprocess.CalledProcessError as e:
        log(f"deps 检查: FAIL rc={e.returncode} stderr={e.stderr!r}")

    for rel in configs:
        cfg_path = ROOT / rel
        name = rel
        cmd = [sys.executable, "run.py", "--config", rel, *extra]
        if not cfg_path.is_file():
            log(f"[SKIP] 配置文件不存在: {rel}")
            results.append(
                StepResult(
                    name=name,
                    cmd=cmd,
                    returncode=-1,
                    ok=False,
                    stderr_tail=f"配置文件不存在: {cfg_path}",
                )
            )
            continue

        log(f">>> 运行: {' '.join(cmd)}")
        try:
            proc = subprocess.run(
                cmd,
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=7200,
            )
        except subprocess.TimeoutExpired as e:
            log(f"[TIMEOUT] {name}")
            results.append(
                StepResult(
                    name=name,
                    cmd=cmd,
                    returncode=-2,
                    ok=False,
                    stderr_tail=str(e),
                )
            )
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(f"\n--- TIMEOUT {name} ---\n")
            continue
        except Exception as e:
            log(f"[EXCEPTION] {name}: {e!r}")
            results.append(
                StepResult(
                    name=name,
                    cmd=cmd,
                    returncode=-3,
                    ok=False,
                    stderr_tail=repr(e),
                )
            )
            continue

        ok = proc.returncode == 0
        st = _tail(proc.stderr or "")
        so = _tail(proc.stdout or "")
        results.append(
            StepResult(
                name=name,
                cmd=cmd,
                returncode=proc.returncode,
                ok=ok,
                stderr_tail=st,
                stdout_tail=so,
            )
        )
        status = "PASS" if ok else "FAIL"
        log(f"[{status}] {name} rc={proc.returncode}")
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(f"\n--- {name} rc={proc.returncode} ---\n")
            f.write("--- stdout ---\n")
            f.write(proc.stdout or "")
            f.write("\n--- stderr ---\n")
            f.write(proc.stderr or "")
            f.write("\n")

        if not ok:
            log(f"[记录] 失败模块: {name}，已写入完整日志 {log_path}，继续下一项…")

    # 汇总 Markdown
    passed = sum(1 for r in results if r.ok)
    total = len(results)
    lines = [
        "# 全模块测试汇总",
        "",
        f"- 时间: {ts}",
        f"- 通过: **{passed}** / {total}",
        f"- 详细日志: `results/logs/{log_path.name}`",
        "",
        "| 模块配置 | 结果 | returncode |",
        "|----------|------|------------|",
    ]
    for r in results:
        flag = "PASS" if r.ok else "FAIL"
        lines.append(f"| `{r.name}` | {flag} | {r.returncode} |")
    lines.extend(
        [
            "",
            "## 失败项 stderr 摘要（便于定位修复）",
            "",
        ]
    )
    for r in results:
        if not r.ok:
            lines.append(f"### {r.name}")
            lines.append("```")
            lines.append(r.stderr_tail or "(无 stderr)")
            lines.append("```")
            lines.append("")

    summary_text = "\n".join(lines)
    summary_path.write_text(summary_text, encoding="utf-8")
    log(f"== 汇总已写入: {summary_path} ==")
    log(f"完成: {passed}/{total} 通过")

    # 进程退出码：若全部通过则 0，否则 1（但所有模块都已尝试）
    return 0 if passed == total and total > 0 else (1 if total else 2)


if __name__ == "__main__":
    raise SystemExit(main())
