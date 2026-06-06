"""
Matplotlib 中文字体设置（macOS / Windows 常见字体回退）。
"""
from __future__ import annotations

import matplotlib.pyplot as plt


def apply_chinese_font() -> None:
    """论文插图需正确显示中文标签时调用。"""
    plt.rcParams["font.sans-serif"] = [
        "PingFang SC",
        "Heiti SC",
        "STHeiti",
        "Arial Unicode MS",
        "SimHei",
        "Microsoft YaHei",
        "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False
