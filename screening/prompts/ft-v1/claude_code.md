# Adjudicating the full-text queue in Claude Code (no API)

**Who answers.** Fresh `general-purpose` subagents with model `opus`, one per queue item (one report each). Never the main session or a fork of it. A subagent receives only this prompt and the files it names.

1. Export: `python3 scripts/screen_ft.py export --run screening/runs/<run>` writes `<run>/adjudicator-queue/0000.jsonl`. Each line has `record_id`, `text_path`, `pdf_path` and `user`: the report details and both readers' answers, each quote labelled with its automatic check.
2. One subagent per line, with the prompt below.
3. Import: `python3 scripts/screen_ft.py import --run screening/runs/<run> --model claude-opus-5-5 --session <session id>`. Answers are validated, their quotes checked against the text, and archived in `<run>/adjudicator/`.

## Subagent prompt (use verbatim; fill the <...> values)

```
You are checking one full-text report for a systematic review, working blind to everything except the files below.

Read ONLY these:
1. <repo>/screening/prompts/ft-v1/reader_system.md (the criteria and the answer format)
2. <repo>/screening/prompts/ft-v1/adjudicator_addendum.md (your role)
3. Line <n> of <run>/adjudicator-queue/0000.jsonl (record_id <id>): its `user` field holds the readers' answers
4. The report text: <text_path> (pages marked "=== Page N ===")
5. If a quote or a page needs checking against the original layout: <pdf_path> (read only the pages you need)

Do not open, list or search any other file or folder, and do not look the report up on the web or in any database.

Instead of replying with the JSON object, write it as one line to <run>/adjudicator-answers/<safe id>.jsonl:
{"record_id": "<id>", "answer": { ...the JSON object from file 1... }}

Quotes must be copied exactly from file 4. When done, reply only with the decision and fails.
```

**Editing any file in this folder changes the prompt hash.** Put changes in a new version folder (`ft-v2`).
