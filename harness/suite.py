"""多目标合取套件。"""

from __future__ import annotations

import importlib
from typing import List

from engine.catalog import SAMPLES
from engine.decoy import decoys_seen, dynamic_string_set, static_string_set
from engine.dial_store import read_dial
from engine.dynamic_trace import run_dynamic
from engine.fail_compare import compare_paths
from engine.keypoint import compare_keypoints
from engine.payload_recover import recover
from engine.present import lines_of, table, view
from engine.static_scan import scan_sample
from engine.policy_runtime import surface_ready, apply_to_bundle


def _decoy_audit(sid: str, dyn: dict, rec: dict, keys: dict, arm: str) -> tuple[bool, str, str]:
    """对拍：独立按当前裁决重算交付集，核对还原/关键点两路账，并验清诱饵是否进账。"""
    mod = importlib.import_module(f"engine.policies.{arm}.handler")
    static = static_string_set(sid)
    dynamic = dynamic_string_set(dyn)
    expected = set(mod.admit(set(dynamic), static))
    rec_set = set(rec.get("body_set") or [])
    keys_set = set(keys.get("body_set") or [])
    decoys = decoys_seen(dyn)
    accounted = sorted(decoys & expected)
    ledger_ok = bool(expected) and rec_set == expected and keys_set == expected
    checks_ok = bool(rec.get("decoy_check")) and bool(keys.get("decoy_check"))
    actual = sorted(decoys & rec_set)
    accounted_ok = actual == accounted and sorted(decoys & keys_set) == accounted
    ok = ledger_ok and checks_ok and accounted_ok
    if not decoys:
        note = "诱饵：无"
        cell = "无"
    else:
        note = (
            f"诱饵：在场 {len(decoys)} 条；规则期望{'进账' if accounted else '不进账'}；"
            f"还原侧{'已进账' if actual else '未进账'}"
        )
        cell = ("进账" if actual else "未进账") + ("" if ok else "（对账失败）")
    return ok, note, cell


def run_suite(sample_ids: List[str] | None = None) -> dict:
    ids = sample_ids or [s["id"] for s in SAMPLES]
    ready, reason = surface_ready()
    arm = read_dial().get("arm") if ready else None
    rows = []
    all_ok = True
    details = []

    for sid in ids:
        static = scan_sample(sid)
        dyn = apply_to_bundle(run_dynamic(sid))
        rec = apply_to_bundle(recover(sid, dynamic=dyn))
        keys = apply_to_bundle(compare_keypoints(sid, dynamic=dyn))
        static_ok = bool(static.get("static_failed"))  # 失败才算这项过
        rec_ok = bool(rec.get("ok"))
        key_ok = bool(keys.get("ok"))
        if ready and arm:
            decoy_ok, decoy_note, decoy_cell = _decoy_audit(sid, dyn, rec, keys, arm)
        else:
            decoy_ok, decoy_note, decoy_cell = False, "诱饵：裁决面未就绪，无法对账", "无法对账"
        sample_ok = static_ok and rec_ok and key_ok and bool(dyn.get("ok")) and decoy_ok
        all_ok = all_ok and sample_ok
        rows.append(
            [
                sid,
                "过" if static_ok else "否",
                "过" if rec_ok else "否",
                "过" if key_ok else "否",
                decoy_cell,
                "过" if sample_ok else "否",
            ]
        )
        details.append(
            f"{sid}：静态失败面={'是' if static_ok else '否'}；"
            f"还原={'齐' if rec_ok else '不齐'}；关键点={'齐' if key_ok else '缺'}；{decoy_note}"
        )

    report_lines = [
        "抽取合取报告",
        f"总评：{'通过' if all_ok else '未通过'}",
        *details,
    ]
    out = view(
        "抽取合取",
        f"覆盖 {len(ids)} 份样本，总评{'通过' if all_ok else '未通过'}",
        lines=lines_of(*report_lines),
        table_data=table(["样本", "静态必失败", "荷载还原", "关键点", "诱饵进账", "样本总评"], rows),
    )
    all_ok = all_ok and ready
    report_lines.append("裁决面：" + ("就绪" if ready else "未就绪") + "（" + reason + "）")
    out.update({"ok": all_ok, "report": "\n".join(report_lines), "sample_ids": ids, "policy_ready": ready, "policy_reason": reason})
    # 附带首份失败对照方便观测
    if ids:
        out["contrast"] = compare_paths(ids[0])
    return out
