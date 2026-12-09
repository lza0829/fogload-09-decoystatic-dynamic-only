"""诱饵判定：对照静态可见表与动态迹，决定哪些串许进交付正文与关键点。

- 静态可见表：与静态扫读同一把尺子（extract_strings）扫出的可打印串。
- 动态迹：运行样本时转储出的荷载 / 关键点 / 诱饵行。
- 诱饵串：静态扫读看得见、动态真解码却对不上的串。它在动态侧只作为
  诱饵行出现一次，真正的解码路径永远不产出它；两个裁决对它的进账结论
  必须相反。
"""

from __future__ import annotations

from typing import Any, Callable, Iterable, Set

from engine.catalog import binary_path
from engine.static_scan import extract_strings


def static_string_set(sample_id: str) -> Set[str]:
    """静态扫读可见表（与静态扫读同一把尺子）。"""
    try:
        path = binary_path(sample_id)
    except KeyError:
        return set()
    if not path.is_file():
        return set()
    return set(extract_strings(path.read_bytes()))


def _strings_of(value: Any) -> Iterable[str]:
    if isinstance(value, str) and value:
        yield value
    elif isinstance(value, (list, tuple, set)):
        for item in value:
            if isinstance(item, str) and item:
                yield item


def dynamic_string_set(bundle: dict) -> Set[str]:
    """动态侧出现过的串：荷载、关键点、诱饵行（含还原/关键点视图携带的动态迹）。"""
    found: Set[str] = set()
    for key in ("payload", "keypoints", "decoys", "got"):
        found.update(_strings_of(bundle.get(key)))
    dyn = bundle.get("dynamic")
    if isinstance(dyn, dict):
        for key in ("payload", "keypoints", "decoys"):
            found.update(_strings_of(dyn.get(key)))
    return found


def decoys_seen(bundle: dict) -> Set[str]:
    """动态迹里出现过的诱饵串。"""
    seen: Set[str] = set(_strings_of(bundle.get("decoys")))
    dyn = bundle.get("dynamic")
    if isinstance(dyn, dict):
        seen.update(_strings_of(dyn.get("decoys")))
    return seen


def admit_dynamic_only(dynamic: Set[str], static: Set[str]) -> Set[str]:
    """仅动态独占：动态迹出现且静态扫读完全找不到的串才许进。"""
    return {s for s in dynamic if s not in static}


def admit_allow_seen(dynamic: Set[str], static: Set[str]) -> Set[str]:
    """动态见过即可：动态侧出现过一次就许进，哪怕静态表里已能看见同一串。"""
    return set(dynamic)


def annotate(
    bundle: dict,
    *,
    arm: str,
    label: str,
    admit: Callable[[Set[str], Set[str]], Set[str]],
) -> dict:
    """按当前裁决过滤交付集，并在 bundle 上留下可核对的账（可重复套用）。"""
    out = dict(bundle)
    sample_id = out.get("sample_id")
    static = static_string_set(sample_id) if sample_id else set()
    dynamic = dynamic_string_set(out)
    admitted = set(admit(set(dynamic), static))
    decoys = decoys_seen(out)
    accounted = sorted(decoys & admitted)
    # 规则自检：把诱饵单独过一遍同一条进账规则，应得与实得必须一致
    expected = sorted(decoys & set(admit(set(decoys), static)))
    check = accounted == expected

    base = out.get("lines_base")
    if base is None:
        base = list(out.get("lines") or [])
        out["lines_base"] = base
    lines = list(base)
    if decoys:
        lines.append(
            f"裁决[{label}]：诱饵 {len(decoys)} 条静态可见且动态出现，"
            f"本规则下{'进账' if accounted else '不进账'}。"
        )
        lines.append("交付正文集合：" + ("、".join(sorted(admitted)) or "（空）"))
    out["lines"] = lines

    out.update(
        {
            "policy_applied": True,
            "active_arm": arm,
            "active_label": label,
            "body_set": sorted(admitted),
            "decoys_seen": sorted(decoys),
            "decoy_accounted": accounted,
            "decoy_expected": expected,
            "decoy_check": check,
            "static_string_count": len(static),
        }
    )
    return out
