"""argtree: the speaker's own argument as an interactive tree for parliamentarians (Sam, 22 Dec).

Separate from the CQ pipeline (cqpipe). Stages:
  1 statements   the speaker's argumentative statements, copied exactly (cqpipe pass 1, reused)
  2 links        which of those statements supports or answers which; the AI adds no premises
  3 tree         the map file: nodes, reason groups, objections; the page builds the thinking prompts
  4 walton       optional: each step's argument type (Walton scheme), the premises that type needs,
                 matched against the reasons given; the rest are suggestions (off by default)
  5 ai           optional: the CQ pipeline's 'what must be true' requirements as suggestions (off by default)
"""
