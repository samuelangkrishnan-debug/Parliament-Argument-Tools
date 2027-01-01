"""Stage 5 (optional, maximum AI): the CQ pipeline's 'what must be true' regression (V1), run on the
same statements as stages 1-2, so its requirements line up with the speaker's own nodes.

A requirement the speaker argues is recorded as a match on the statements that argue it (the page
can show "this statement covers: ..."). A requirement nobody argues becomes an AI suggestion, hung
under the nearest claim the speaker did state; requirements split below it stay nested under it.
Suggestions are shown only when the user switches them on.
"""
from __future__ import annotations

from pathlib import Path

from critical_question_generator.structuring import (_with_retry, check_regression, number, points_list, repair_regression,
                                serious)


def add_ai(m: dict, points: list[dict], pdir: Path, agents: dict, retries: int = 1) -> dict:
    raw, problems, tries = _with_retry(agents["regression"], pdir, "a5_regression",
                                       lambda r: serious(check_regression(r, points, m["speaker"])), retries,
                                       passage=m["passage"], speaker=m["speaker"], points=points_list(points))
    trees, notes = repair_regression(raw, points, m["speaker"])
    number(trees)
    nodes, main = m["nodes"], next((r["id"] for r in m["roots"] if r.get("main")), m["roots"][0]["id"])
    m["suggestions"]["ai"], m["matches"]["ai"] = [], {}

    def stated(item):                                   # the points holding the statements it names
        out = []
        for n in item.get("answered_by") or item.get("from") or []:
            pid = m["statement_node"].get(str(n))
            if pid and pid not in out:
                out.append(pid)
        return out

    def walk(owner, anchor):
        for r in owner.get("requirements") or []:
            covered = stated(r)
            if covered:
                for s in covered:
                    m["matches"]["ai"].setdefault(s, []).append({"claim": anchor, "requirement": r["text"]})
                walk(r, covered[0])
            else:
                sid = f"ai-{r['id']}"
                m["suggestions"]["ai"].append({"id": sid, "kind": "ai", "role": "premise", "parent": anchor,
                                               "text": r["text"], "type": r.get("kind")})
                walk(r, sid)

    for t in trees:
        claim = t.get("claim") or {}
        anchor = (stated(claim) or [main])[0]
        walk(t, anchor)
    m["meta"]["ai"] = {"model": agents["regression"].model, "attempts": tries,
                       "problems_after_retry": problems, "fixed_by_code": notes}
    return m
