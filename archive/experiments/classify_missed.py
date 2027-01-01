"""Sort the reference Useful questions that no Stage 2 target matched into kinds, by keyword rules
(checked by hand on a sample).
Usage: python3 experiments/classify_missed.py runs/full1   or   ... runs/cov_v1/coverage/missed_useful.json"""
import json, re, sys, collections
arg = sys.argv[1]   # a run folder (uses <run>/missed_useful.json) or the json file itself
path = arg if arg.endswith(".json") else f"{arg}/missed_useful.json"
m = json.load(open(path))
RULES = [
 ("definition",      r"\bdefin|what is the \"?it\"?|refer(ring)? to|what (kind|sort) of|mean by|\bmeaning\b|distinguish between|subjective|what are the \"|what is meant"),
 ("alternatives",    r"alternative|other (measures|ways|solutions|options|approach)|accommodations|potential solutions|other relevant goals that conflict|not considered"),
 ("consequences",    r"consequence|drawback|downside|unintended|risks?\b|trade-?off|side effect|implication|impact on|affect (different|economic)|job losses|capital flight|lost in industries|precedent|stigmati"),
 ("other causes / generalising", r"other factors|special circumstances|typical case|generali[sz]|exception|counterexample|intentionally designed|reflect the demographics|solely due|other factors at play|underlying causes|root causes"),
 ("relevance of a point", r"relevan|purpose of bringing|how does .* (relate|inform|translate|square)|relationship between|emotional appeal|address the substance"),
 ("sources and experts", r"expert|credential|qualification|who are the|representative|independent|non-partisan|source|quoted|methodolog|assumptions and methodologies|consistent with what other"),
 ("speaker's fairness, record, bias", r"\bbias|fair (and objective )?assess|fair representation|fair to assume|caricature|straw|personal attack|animosity|own (record|temperament|behavior)|track record|past actions|align with (her|his) current|compare to (the|that of)|differ(s)? from (trump|clinton)|her opponent|accurate representation|characteri[sz]ation|legitimate reasons|counterarguments|criticisms|alternative perspectives"),
 ("how it would work (specifics, funding, measures)", r"how (will|would|does) .*(fund|implement|achieve|ensure|measure|address|balance|plan|coordinate|integrat|deliver|distribut|work|propose|define)|\bfund|timeline|specific (policies|plans|actions|details|provisions|measures|standards|values|benefits|intelligence|behaviors)|what (specific|concrete)|what are the specific|details of|mechanism|measur|metric|criteria|feasib|practically possible|cost\b|protocols|plan to"),
 ("evidence for a stated point", r"evidence|basis for|is it actually the case|accurate|verif|support (the|this|her|their) claim|how .* know|plausible|did these people|really|data|statistic|credible|empirical|proven|truly|as high as|as flawed|actually"),
]
cat = collections.defaultdict(list)
for p, qs in m.items():
    for q in qs:
        r = q["reference"]
        for name, pat in RULES:
            if re.search(pat, r, re.I): cat[name].append((p, r)); break
        else: cat["other"].append((p, r))
tot = sum(len(v) for v in cat.values())
out = {}
for name, _ in RULES + [("other", "")]:
    v = cat[name]
    print(f"\n=== {name}: {len(v)} ({len(v)/tot:.0%}), in {len({p for p,_ in v})} passages")
    for p, r in v: print(f"   [{p}] {r[:170]}")
    out[name] = v
json.dump(out, open(path.replace("missed_useful.json", "missed_by_kind.json"), "w"), indent=1)
