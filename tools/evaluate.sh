#!/bin/sh
# Official automatic score (similarity to reference questions, threshold 0.6).
# Usage: sh tools/evaluate.sh runs/<run>/submission.json data/validation.json
# Needs: pip install sentence-transformers  (downloads stsb-mpnet-base-v2 on first run)
# Note: the official script also imports `evaluate` for BLEURT; we pass --metric similarity,
# and tools/official_evaluation.py has that import made optional.
SUB=${1:?submission.json}
REF=${2:-data/validation.json}
python tools/official_evaluation.py --metric similarity --input_path "$REF" --submission_path "$SUB" --threshold 0.6
