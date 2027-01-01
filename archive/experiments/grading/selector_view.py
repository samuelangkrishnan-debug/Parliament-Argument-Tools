import json, sys
sys.path.insert(0, ".")
from pathlib import Path
from critical_question_generator.selectors import load
run, data, ids = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3:]
for pid in ids:
    ctx = load(Path(run) / pid)
    print(f"\n################ {pid}\nPASSAGE:\n{data[pid]['intervention']}\nMAIN CLAIM: {ctx['claim']}\nTARGETS:")
    for t in ctx["pool"]:
        chain = (t.get("context") or {}).get("needed_for") or []
        up = chain[0]["text"] if chain else ""
        said = f' | said: "{t["quote"]}"' if t.get("quote") else ""
        ro = f' | rules out: {t["rules_out"]}' if t.get("rules_out") else ""
        print(f'  {t["id"]} [{t["at"]}, {t["type"]}] {t["text"]}{said}{ro}  <- {up[:90]}')
