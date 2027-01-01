"""Build the ChangeMyView grading set from Jo et al. (EMNLP 2020), "Detecting Attackable Sentences in Arguments".
No API calls. Needs pandas and a clone of https://github.com/yohanjo/emnlp20_arg_attack (about 3 GB).

    python3 experiments/grading/build_cmv.py <path to emnlp20_arg_attack> [--n 100] [--seed 0]

Each post is one argument: the title states the view, the body gives the reasons. Jo et al. label every body
sentence from what happened in the thread: ATTACKED if a comment quoted it (directly with ">" or by 4+ words),
SUCCESSFULLY ATTACKED if a comment that quoted it (or a reply under that comment) won the poster's delta,
i.e. changed their view. Here: hit = attacked, crucial = successfully attacked.

Choices (all general, made before looking at any results):
  test split only; a post is cut at its first edit ("EDIT:", "UPDATE:", a delta sign), because edits are often
  written after the view changed and would leak the answer; 6-25 sentences and at most 450 words after the
  cut (like the CQs-Gen passages); at least one crucial sentence; a random sample (seed 0), in random order,
  so --limit N on the run gives a random N.
Writes:
  data/cmv_attack.json      the pipeline's input format ("POSTER: <title>\\n<sentence>\\n...")
  grading_data/cmv_attack.json   per post: each sentence's text, its character span in the passage, hit, crucial
"""
import argparse, html, json, random, re, zipfile
from pathlib import Path
import pandas as pd

EDIT = re.compile(r"^\W*(edit|update|eta|e\s*:|addendum)\b|[\u0394\u2206]|!delta", re.I)


def clean(s: str) -> str:
    s = html.unescape(str(s))
    s = re.sub(r"\\([*_\[\]()#>~`-])", r"\1", s)          # markdown escapes
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)          # [text](link) -> text
    return re.sub(r"\s+", " ", s).strip()


def titles(repo: Path) -> dict:
    out = {}
    with zipfile.ZipFile(repo / "data/cmv/posts.jsonlist.zip") as z:
        for name in z.namelist():
            if name.endswith(".jsonlist"):
                with z.open(name) as f:
                    for line in f:
                        d = json.loads(line)
                        out["t3_" + d["id"]] = d.get("title", "")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=".")
    a = ap.parse_args()
    repo, out = Path(a.repo), Path(a.out)
    f = pd.read_csv(repo / "data/feat-combined.csv.zip",
                    usecols=["split", "post_id", "sentence_no", "direct", "success_direct", "all_4", "success_all_4"])
    s = pd.read_csv(repo / "data/posts-sents.csv.zip", usecols=["post_id", "sentence_no", "sentence"])
    f = f[f.split == "test"].merge(s, on=["post_id", "sentence_no"], how="left").sort_values(["post_id", "sentence_no"])
    tt = titles(repo)
    pool = []
    for pid, g in f.groupby("post_id", sort=True):
        title = clean(tt.get(pid, ""))
        if not title:
            continue
        sents = []
        for r in g.itertuples():
            text = clean(r.sentence) if isinstance(r.sentence, str) else ""
            if EDIT.search(text):
                break                                           # cut at the first edit
            if text:
                sents.append({"n": int(r.sentence_no), "text": text,
                              "hit": bool(r.direct or r.all_4),
                              "crucial": bool(r.success_direct or r.success_all_4)})
        words = sum(len(x["text"].split()) for x in sents)
        if 6 <= len(sents) <= 25 and words <= 450 and any(x["crucial"] for x in sents):
            pool.append((pid, title, sents))
    rng = random.Random(a.seed)
    rng.shuffle(pool)
    pool = pool[:a.n]
    data, grading = {}, {}
    for pid, title, sents in pool:
        iid = "CMV_" + pid.removeprefix("t3_")
        head = "POSTER: "
        text = head + title
        title_span = (len(head), len(text))
        for x in sents:
            text += "\n"
            x["start"] = len(text)
            text += x["text"]
            x["end"] = len(text)
        data[iid] = {"intervention_id": iid, "intervention": text, "dataset": "CMV-Jo2020", "schemes": [], "cqs": []}
        grading[iid] = {"source": "cmv", "post_id": pid, "speaker": "POSTER", "title": title,
                        "title_span": list(title_span), "sentences": sents,
                        "labels": {"hit": "quoted by a challenger", "crucial": "quoted by a challenger who won the poster's delta"}}
    (out / "data").mkdir(parents=True, exist_ok=True)
    (out / "grading_data").mkdir(parents=True, exist_ok=True)
    (out / "data/cmv_attack.json").write_text(json.dumps(data, indent=1, ensure_ascii=False))
    (out / "grading_data/cmv_attack.json").write_text(json.dumps(grading, indent=1, ensure_ascii=False))
    n_s = sum(len(g["sentences"]) for g in grading.values())
    print(f"{len(pool)} posts written (of {len(pool)} sampled); {n_s} sentences, "
          f"{sum(x['hit'] for g in grading.values() for x in g['sentences'])} attacked, "
          f"{sum(x['crucial'] for g in grading.values() for x in g['sentences'])} successfully attacked")


if __name__ == "__main__":
    main()
