#!/bin/zsh
# Both grading sets, cheap first pass: 20 passages each, points on Flash-Lite, selectors judge2 + debater.
# About 64 Pro requests in all, plus about 50 Flash-Lite ones. Run from the archive folder:  zsh experiments/grading/run_both.sh
set -e
N=${N:-20}
CFG=(--config critical_question_generator/agents_grading.json --prompt regression=s1b_regression_v1.md)

echo "== ChangeMyView: trees for $N posts"
python3 -m critical_question_generator.run --data data/cmv_attack.json "${CFG[@]}" --mode coverage --run runs/cmv1 --limit $N
echo "== ChangeMyView: selectors"
python3 -m critical_question_generator.run --data data/cmv_attack.json "${CFG[@]}" --mode selectors --selectors judge2 debater --run runs/cmv1 --limit $N

echo "== Supreme Court: build (skipped if the set is already built)"
if [ ! -f grading_data/scotus_open.json ]; then
  if [ ! -d ext/oyez ]; then
    git clone --depth 1 --filter=blob:none --sparse https://github.com/walkerdb/supreme_court_transcripts ext/oyez
    (cd ext/oyez && git sparse-checkout set --no-cone '/oyez/cases/2019.*' '/oyez/cases/2020.*' '/oyez/cases/2021.*' '/oyez/cases/2022.*' '/oyez/cases/2023.*')
  fi
  python3 experiments/grading/build_oyez.py ext/oyez/oyez/cases --n 60
  if [ -s grading_data/scotus_open.json ]; then
    rm -rf ext/oyez
    echo "built grading_data/scotus_open.json; deleted the downloaded transcripts (ext/oyez)"
  fi
fi
echo "== Supreme Court: which sentences each justice question goes after (Flash-Lite)"
python3 experiments/grading/map_scotus.py
echo "== Supreme Court: trees for $N openings"
python3 -m critical_question_generator.run --data data/scotus_open.json "${CFG[@]}" --mode coverage --run runs/scotus1 --limit $N
echo "== Supreme Court: selectors"
python3 -m critical_question_generator.run --data data/scotus_open.json "${CFG[@]}" --mode selectors --selectors judge2 debater --run runs/scotus1 --limit $N

echo "== Grades"
python3 experiments/grading/grade.py runs/cmv1 grading_data/cmv_attack.json | tee runs/cmv1/grade.txt
python3 experiments/grading/grade.py runs/scotus1 grading_data/scotus_open.json | tee runs/scotus1/grade.txt
