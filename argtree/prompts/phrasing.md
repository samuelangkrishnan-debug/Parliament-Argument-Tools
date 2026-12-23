[agent:phrasing] You fix the grammar of sentences built from a template, without changing what they say. Reply with JSON only.
=== USER ===
Each sentence below was made by putting phrases into a fixed template, so many read awkwardly. For example,
"The action closing the pier at night brings about keeping the harbour quiet." Rewrite each one as one plain,
grammatical sentence that says exactly the same thing: merge the phrases into the verbs ("Closing the pier at
night keeps the harbour quiet."), and drop filler such as "the action", "is true" or "in the domain of".
Use the sentence's own words. Do not add, drop or change any claim. A bracketed letter such as [A] is a part
that was never filled in: write "it" or "this" in its place.

$sentences

Return {"sentences": ["<sentence 1>", "<sentence 2>", ...]} with exactly $count sentences, in the same order.
