# Credits

Work by other people that is included here, and its licence.

| What | Where | From | Licence |
| --- | --- | --- | --- |
| 90 short argument texts, adapted from the original files | `data/human_trees.json`, `data/sealed_trees.json` | [arg-microtexts](https://github.com/peldszus/arg-microtexts) (Peldszus and Stede) and [part 2](https://github.com/discourse-lab/arg-microtexts-part2) (Skeppstedt, Peldszus and Stede) | [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). These two files are shared under the same licence |
| Debate passages and critical questions | `archive/data/` (`validation.json`, `test.json`, `sample.json`), with excerpts in `archive/experiments/` and `archive/critical_question_generator/example.html` | [CQs-Gen](https://huggingface.co/datasets/HiTZ/CQs-Gen) (Calvo Figueras and Agerri; [shared task paper](https://aclanthology.org/2025.argmining-1.23)) | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| US Supreme Court openings and questions, cut into sentences and labelled | `archive/data/scotus_open.json`, `archive/grading_data/` | [Oyez](https://www.oyez.org), through [this copy](https://github.com/walkerdb/supreme_court_transcripts) | [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) |
| Argument types | `archive/first_argument_tree/schemes/` | [Walton's schemes for Carneades](https://github.com/Austin-Routt/walton-argumentation-schemes-for-carneades-4) | MPL 2.0, included in that folder |
| D3, a drawing library | `archive/first_argument_tree/vendor/` | [Mike Bostock](https://d3js.org) | ISC, included in that folder |

Some of these licences do not allow commercial use. `argument_tree/` itself does not need any of these files to run.

## Used but not included

These have no licence that allows sharing, or their terms are unclear, so they are not in this repository:

- **Student essays** (Stab and Gurevych, 2017). `argument_tree.essays` downloads them when it runs.
- **ChangeMyView posts** from [Jo et al. (2020)](https://github.com/yohanjo/emnlp20_arg_attack). `archive/experiments/grading/build_cmv.py` rebuilds the set from their repository.
- **The scoring script and marking guidelines** of the [critical questions shared task](https://github.com/hitz-zentroa/shared-task-critical-questions-generation).
- **A comparison prompt** by Midhun Kanadan, used in early tests of the question generator.
