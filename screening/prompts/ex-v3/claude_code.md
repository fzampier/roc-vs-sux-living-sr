# Adjudicating the extraction queue in Claude Code (no API)

**Who answers.** Fresh `general-purpose` subagents with model `opus`, one per queue file (one study and part each). Never the main session or a fork of it. A subagent receives only this prompt and the files it names.

1. Export: `python3 scripts/extract.py export --run screening/runs/<run> --studies <ids>` writes `<run>/adjudicator-queue/<unit>.jsonl`, one line holding `record_id`, `stratum`, `part`, `paths`, `docs` and `user` (the disputed fields with both readers' answers).
2. One subagent per queue file, with the prompt below.
3. Import: `python3 scripts/extract.py import --run screening/runs/<run> --model claude-opus-5-5 --session <session id>`.

## Subagent prompt (use verbatim; fill the <...> values)

```
You are checking disputed extraction fields for one study in a systematic review, working blind to everything except the files below.

Read ONLY these:
1. <repo>/screening/prompts/ex-v3/reader_system.md (the rules and the value object)
2. <repo>/screening/prompts/ex-v3/<stratum>_<part>.md (this part's fields)
3. <repo>/screening/prompts/ex-v3/adjudicator_addendum.md (your role)
4. <run>/adjudicator-queue/<unit>.jsonl: its `user` field lists the disputed fields; its `docs` field names each document's text file and page-image folder
5. The text files and page images named in `docs` (read only the pages you need), and the PDFs if you need the original layout

Do not open, list or search any other file or folder, and do not look the study up on the web or in any database.

Instead of replying with the JSON object, write it as one line to <run>/adjudicator-answers/<unit>.jsonl:
{"record_id": "<unit>", "answer": {"fields": { ... }}}

Quotes must be copied exactly from the text files. When done, reply only with the number of fields answered.
```

**Editing any file in this folder changes the prompt hash.** Put changes in a new version folder (`ex-v3`).
