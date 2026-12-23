#!/usr/bin/env python3
"""读取模板图尺寸，给出最接近的模型支持画幅比例与建议输出宽高。

用法:
    python3 fit_ratio.py <模板图路径> [--long-edge 1536]

输出为 JSON，字段:
    template: 模板原图宽高、宽高比
    ratio:    选中的比例字符串（如 "3:4"）与偏差
    size:     建议传给图片生成工具的 width / height
    note:     构图提示
"""

import argparse
import json
import sys

# 图片生成工具支持的常用比例（覆盖文档中列出的全部档位）
RATIOS = [
    ("1:1", 1 / 1),
    ("4:5", 4 / 5),
    ("3:4", 3 / 4),
    ("2:3", 2 / 3),
    ("9:16", 9 / 16),
    ("1:2", 1 / 2),
    ("1:3", 1 / 3),
    ("1:4", 1 / 4),
    ("16:9", 16 / 9),
    ("4:3", 4 / 3),
    ("3:2", 3 / 2),
    ("1.91:1", 1.91 / 1),
    ("2.35:1", 2.35 / 1),
    ("3:1", 3 / 1),
    ("4:1", 4 / 1),
]


def round_multiple(value, base=8):
    return max(base, int(round(value / base)) * base)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("image")
    parser.add_argument("--long-edge", type=int, default=1536,
                        help="输出长边像素，默认 1536")
    args = parser.parse_args()

    try:
        from PIL import Image
    except ImportError:
        print(json.dumps({"error": "缺少 Pillow，请先 pip install pillow"}, ensure_ascii=False))
        return 1

    try:
        with Image.open(args.image) as im:
            w, h = im.size
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"error": f"无法读取图片: {exc}"}, ensure_ascii=False))
        return 1

    if w <= 0 or h <= 0:
        print(json.dumps({"error": "图片尺寸异常"}, ensure_ascii=False))
        return 1

    target = w / h
    best = min(RATIOS, key=lambda item: abs(item[1] - target) / target)
    name, value = best
    drift = abs(value - target) / target

    if value >= 1:
        out_w = args.long_edge
        out_h = round_multiple(args.long_edge / value)
    else:
        out_h = args.long_edge
        out_w = round_multiple(args.long_edge * value)

    if target > 1.15:
        note = "横向构图：人物偏侧、环境占比大，注意保留模板的机位与留白方向"
    elif target < 0.85:
        note = "竖向构图：注意模板的头顶留白与下半身裁切位置"
    else:
        note = "接近方形：注意模板主体的居中程度与边缘裁切"

    result = {
        "template": {"width": w, "height": h, "aspect": round(target, 4)},
        "ratio": {"value": name, "drift": round(drift, 4),
                  "warning": "偏差较大，输出构图会与模板有差异" if drift > 0.08 else ""},
        "size": {"width": out_w, "height": out_h},
        "note": note,
        "low_resolution_template": max(w, h) < 768,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
