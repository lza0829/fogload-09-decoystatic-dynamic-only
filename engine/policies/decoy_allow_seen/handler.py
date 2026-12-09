"""动态见过即可：动态侧出现过一次的串就许进交付，哪怕静态表里已能看见同一串。

诱饵串在动态迹里露过一次面，故在本裁决下会进账——与「仅动态独占」结论相反。
"""

from __future__ import annotations

from engine.decoy import admit_allow_seen, annotate

ARM = "decoy_allow_seen"
LABEL = "动态见过即可"


def admit(dynamic, static):
    return admit_allow_seen(set(dynamic), set(static))


def apply(bundle):
    return annotate(bundle, arm=ARM, label=LABEL, admit=admit)
