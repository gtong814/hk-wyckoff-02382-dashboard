from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any


def normalize_code(code: Any) -> str:
    s = str(code or "").strip().upper()
    if s.endswith(".HK"):
        s = s[:-3]
    digits = "".join(ch for ch in s if ch.isdigit())
    return digits.zfill(5) if digits else s


def safe_float(val: Any) -> float | None:
    if val is None or val == "":
        return None
    try:
        num = float(val)
        return None if num != num else num
    except (TypeError, ValueError):
        return None


def classify_row(row: dict[str, Any]) -> tuple[str, str, str, str]:
    n5 = safe_float(row.get("north_5d"))
    n20 = safe_float(row.get("north_20d"))
    c5 = safe_float(row.get("ccass_5d"))
    c20 = safe_float(row.get("ccass_20d"))

    if n5 is None and c5 is None:
        return ("數據不足", "待觀察", "amber", "缺少 CCASS 與北水數據")

    if n20 is None and c20 is None:
        n_val = n5 if n5 is not None else 0.0
        c_val = c5 if c5 is not None else 0.0
        if n_val > 0 and c_val > 0:
            return ("僅5D參考", "短線回流", "amber", "缺 20D 歷史，暫不判主升")
        if n_val < 0 or c_val < 0:
            return ("僅5D參考", "弱勢流出", "red", "缺 20D 歷史，5D 偏弱")
        return ("僅5D參考", "待觀察", "amber", "缺 20D 歷史，5D 持平")

    n_trend = n20 if n20 is not None else 0.0
    c_trend = c20 if c20 is not None else 0.0
    if n_trend > 0 and c_trend > 0:
        return ("持續流入", "主升吸籌", "green", "20D 北水與 CCASS 同步偏多")
    if n_trend >= 0 and c_trend >= 0:
        return ("低位輪動", "築底觀察", "amber", "20D 溫和換手")
    return ("流出或退潮", "派發/轉弱", "red", "20D 資金偏空")


def build_payload(raw_data: dict[str, Any]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = raw_data.get("rows", [])
    buckets: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "sector": "",
            "total": 0,
            "persistent_inflow": 0,
            "low_rotation": 0,
            "outflow_or_fade": 0,
            "reference_only_5d": 0,
            "insufficient_data": 0,
            "stale_price_count": 0,
            "sum_ccass_5d": 0.0,
            "sum_north_5d": 0.0,
            "ccass_5d_valid_count": 0,
            "north_5d_valid_count": 0,
        }
    )

    total_stale = 0
    normalized_rows: list[dict[str, Any]] = []

    for r in rows:
        item = dict(r)
        code = normalize_code(item.get("code"))
        sector = str(item.get("sector") or "未分類")
        item["code"] = code
        item["sector"] = sector

        stale = bool(item.get("price_stale", False))
        if stale:
            total_stale += 1

        n5 = safe_float(item.get("north_5d"))
        c5 = safe_float(item.get("ccass_5d"))
        item["north_5d"] = n5
        item["ccass_5d"] = c5

        persistence, phase, badge, note = classify_row(item)
        item["flow_persistence"] = persistence
        item["rotation_phase"] = phase
        item["flow_badge_color"] = badge
        item["rotation_note"] = note

        b = buckets[sector]
        b["sector"] = sector
        b["total"] += 1
        if stale:
            b["stale_price_count"] += 1

        if persistence == "數據不足":
            b["insufficient_data"] += 1
        elif persistence == "僅5D參考":
            b["reference_only_5d"] += 1
        elif persistence == "持續流入":
            b["persistent_inflow"] += 1
        elif persistence == "低位輪動":
            b["low_rotation"] += 1
        else:
            b["outflow_or_fade"] += 1

        if c5 is not None:
            b["sum_ccass_5d"] = round(b["sum_ccass_5d"] + c5, 2)
            b["ccass_5d_valid_count"] += 1
        if n5 is not None:
            b["sum_north_5d"] = round(b["sum_north_5d"] + n5, 2)
            b["north_5d_valid_count"] += 1

        normalized_rows.append(item)

    sectors_summary = sorted(
        buckets.values(),
        key=lambda x: (x["sum_ccass_5d"], x["sum_north_5d"]),
        reverse=True,
    )

    return {
        "updated_at": raw_data.get("updated_at", ""),
        "stale_price_count": total_stale,
        "sectors_summary": sectors_summary,
        "rows": normalized_rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/fundflow_5_20_50.json")
    parser.add_argument("--output", default="data/fundflow_5_20_50.json")
    args = parser.parse_args()

    src = Path(args.input)
    dst = Path(args.output)
    raw = json.loads(src.read_text(encoding="utf-8"))
    out = build_payload(raw)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
