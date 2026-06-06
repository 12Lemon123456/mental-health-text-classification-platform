#!/usr/bin/env python3
"""
若 data/sample/test_data.csv 不存在，则自动生成均衡测试集（≥50 条，四类）。
也可强制覆盖：python scripts/gen_test_data.py --force
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "sample" / "test_data.csv"

SAMPLES: dict[str, list[str]] = {
    "抑郁": [
        "最近什么都不想做，觉得活着很累",
        "早上醒得太早，整天心情都很差",
        "对以前喜欢的事情完全提不起兴趣",
        "觉得自己一无是处，经常自责",
        "食欲很差，体重掉得有点快",
        "晚上翻来覆去睡不着，心里很空",
        "不想见人，就想一个人待着",
        "工作时注意力很难集中",
        "觉得未来没有希望",
        "常常想哭，又哭不出来",
        "走路都觉得费劲，身体很沉",
        "和家人说话也越来越少",
        "觉得日子一天天在重复，很麻木",
    ],
    "焦虑": [
        "心里老是慌慌的，坐不住",
        "担心工作会出错，反复检查邮件",
        "半夜会突然惊醒，心跳特别快",
        "在人多的地方手心出汗、发紧",
        "脑子里停不下来想最坏的结果",
        "胃也不舒服，有点想吐",
        "怕接电话，怕别人问东问西",
        "出门前反复确认门锁了好几遍",
        "胸闷气短，去医院检查又说没事",
        "一闲下来就更紧张",
        "喝咖啡后心跳更快，更难受",
        "孩子晚回来十分钟就开始乱想",
        "开会时怕轮到自己发言",
    ],
    "精分": [
        "有时觉得隔壁在议论我，针对我",
        "耳边好像有人小声说话，又听不清",
        "觉得路上有人跟踪我",
        "脑子里念头很乱，说话有时接不上",
        "有一段时间情感很淡，像隔着一层雾",
        "坚信电视里的新闻在暗示我",
        "睡眠颠倒，白天没精神晚上清醒",
        "觉得自己的想法被别人知道了",
        "偶尔闻到不存在的气味",
        "跟人聊天时注意力很难跟上",
        "觉得同事的眼神不太对劲",
        "有时话很少，有时又说很多",
        "觉得世界不真实，像在演戏",
    ],
    "抑郁伴焦虑": [
        "又低落又紧张，心里像压着石头",
        "睡不着又早醒，白天很烦躁",
        "担心身体出问题，心情也更差",
        "工作压力大，又抑郁又焦虑",
        "一点小事就心慌，过后又很丧",
        "胃不舒服，情绪也跟着起伏",
        "对未来又怕又看不到希望",
        "想休息又不敢停下来的感觉",
        "和家人吵架后既后悔又焦虑",
        "刷手机越刷越烦，又停不下来",
        "头疼和情绪低落一起出现",
        "不想社交又害怕一个人待着",
        "吃饭没胃口，心里还老惦记着事",
    ],
}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--force", action="store_true", help="覆盖已存在文件")
    args = p.parse_args()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    if OUT.is_file() and not args.force:
        print(f"已存在，跳过：{OUT}")
        return

    rows: list[tuple[str, str]] = []
    for label, texts in SAMPLES.items():
        for t in texts:
            rows.append((t.strip(), label))

    assert len(rows) >= 50
    assert len(SAMPLES) == 4
    for lb in SAMPLES:
        assert sum(1 for _, y in rows if y == lb) == len(SAMPLES[lb])

    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["text", "label"])
        w.writerows(rows)

    print(f"已写入 {len(rows)} 条：{OUT}")


if __name__ == "__main__":
    main()
