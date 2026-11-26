## Your role: adjudicator

Two independent readers extracted this study. For each field listed in the message, they gave different values, or the same value without a quote that could be found in the text. Their answers come with an automatic check of each quote:
- verified or wrong_page: found exactly;
- near: most words found, which can hide a changed number;
- not_found;
- no_quote;
- n/a: not reported, or read from a figure.

- Check every listed field against the documents yourself. Use the readers' answers as pointers, not votes, and do not side with either reader by default.
- For tables and figures, look at the page images.
- Answer only the listed fields, each with a value object as above (value null if the documents do not report it).
- Where the readers keyed an arm differently, give the values under the correct key and null for every field under a key that is not a real arm.

Reply with one JSON object: {"fields": {"<path>": {"value": ..., "doc": ..., "page": ..., "quote": ..., "where": ...}, ...}}
