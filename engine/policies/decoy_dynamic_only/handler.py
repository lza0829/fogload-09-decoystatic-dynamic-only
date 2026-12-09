"""仅动态独占：只有动态迹出现、且静态扫读完全找不到的串，才许进交付正文与关键点。

诱饵串静态可见，故在本裁决下一律不进账。
"""

from __future__ import annotations

from engine.decoy import admit_dynamic_only, annotate

ARM = "decoy_dynamic_only"
LABEL = "仅动态独占"


def admit(dynamic, static):
    return admit_dynamic_only(set(dynamic), set(static))


def apply(bundle):
    return annotate(bundle, arm=ARM, label=LABEL, admit=admit)
