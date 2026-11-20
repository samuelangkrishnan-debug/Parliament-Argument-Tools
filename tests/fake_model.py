"""A scripted stand-in for a real model, for MT_45 (the capitalism / surpluses passage).
On the first try at every stage it makes a deliberate mistake, so every retry path is exercised."""
import json
import re

calls = []


def fake(system: str, prompt: str, sample: int) -> str:
    agent = re.search(r"\[agent:(\w+)\]", system).group(1)
    retry = "previous" in prompt or "was not found" in prompt or "Fix these" in prompt
    calls.append(agent)

    if agent == "conclusion":
        quote = "It didn’t flow into those industrial activities" if retry else "the money never went to industry"
        return json.dumps({"speaker": "MT", "addressing": "Claire", "is_questioner": False, "argumentative": True,
                           "conclusion": {"text": "the money didn't flow into industrial activities",
                                          "inferred": False, "quote": quote, "based_on": []}})

    if agent == "structure":
        n3 = "that form of capitalism wasn’t generating sufficient surpluses" if retry else "capitalism was failing"
        return json.dumps({
            "nodes": [{"id": "n1", "text": "money didn't flow into industrial activities", "quote": "x"},
                      {"id": "n2", "text": "industrial activities in the developed world weren't making enough money",
                       "quote": "in the developed world that wasn’t making enough money"},
                      {"id": "n3", "text": "that form of capitalism wasn't generating sufficient surpluses", "quote": n3}],
            "steps": [{"id": "s1", "claim": "n1", "reasons": ["n2"], "link": "linked"},
                      {"id": "s2", "claim": "n2", "reasons": ["n3"], "link": "linked"}]})

    if agent == "analyst":
        items = [
            {"id": "a1", "kind": "validity", "step": "s1", "status": "contested", "importance": 3,
             "warrant": "lack of profit is the reason the money went elsewhere", "why": "other causes are possible"},
            {"id": "a2", "kind": "soundness", "step": "s2", "node": "n3", "status": "contested", "importance": 3,
             "why": "asserted with no support"},
            # listed BEFORE a4 on purpose: in the real Gemini Flash run, the weaker definition won a tie this way
            {"id": "a5", "kind": "definition", "step": "s2", "node": "n3", "term": "that form of capitalism",
             "status": "contested", "importance": 1, "why": "which form is unclear, but it hardly matters"},
            {"id": "a4", "kind": "definition", "step": "s2", "node": "n3", "term": "sufficient surpluses",
             "status": "contested", "importance": 3, "why": "no measure given"},
        ]
        if retry:  # the first try forgot to check step s2's validity
            items.insert(2, {"id": "a3", "kind": "validity", "step": "s2", "status": "unclear", "importance": 2,
                             "warrant": "low surpluses mean the activities weren't making enough money",
                             "why": "depends on the comparison", "sub_link": "linked", "sub_premises": [
                {"id": "a3.1", "text": "the surpluses were lower than what was needed to invest",
                 "status": "contested", "why": "not shown", "same_as": "a2"},
                {"id": "a3.2", "text": "activities that don't generate surpluses don't make enough money",
                 "status": "assumable", "why": "common sense"}]})
        return json.dumps({"items": items})

    if agent == "writer":
        qs = []
        for pid, kind in re.findall(r"^\[([\w.]+)\] (\w+)\.", prompt, re.M):
            if kind == "VALIDITY":
                qs.append({"point": pid, "framing": "The argument links those activities not making enough money to where the money went.",
                           "question": "Is a lack of money the only reason it didn't flow into those industrial activities?" if retry
                           else "Was Federal Reserve monetary policy the real cause of the investment slowdown?"})
            elif kind == "DEFINITION":
                qs.append({"point": pid, "framing": "Whether the money had reason to go elsewhere depends on what counts as sufficient surpluses.",
                           "question": "What does MT mean by \"sufficient surpluses\"?"})
            else:
                qs.append({"point": pid, "framing": "If that form of capitalism wasn't generating sufficient surpluses, the money leaving would follow.",
                           "question": "What shows that form of capitalism wasn't generating sufficient surpluses?"})
        return json.dumps({"questions": qs})

    if agent == "baseline":
        return json.dumps({"questions": ["What evidence is there that the money didn't flow into industrial activities?",
                                         "Where did the money flow instead?", "What is meant by the developed world?"]})
    raise AssertionError(agent)
