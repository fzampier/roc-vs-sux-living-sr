# Adjudicating the risk-of-bias queue in Claude Code (no API)

**Who answers.** Fresh `general-purpose` subagents with model `opus`, one per queue file (one study each). Never the main session or a fork of it. A subagent receives only this prompt and the files it names.

1. Export: `python3 scripts/rob.py export --run screening/runs/<run> --studies <ids>` writes `<run>/adjudicator-queue/<study>.jsonl`, one line holding `record_id`, `tool`, `paths`, `docs` and `user` (the listed questions with both readers' answers).
2. One subagent per queue file, with the prompt below.
3. Import: `python3 scripts/rob.py import --run screening/runs/<run> --model claude-opus-5-5 --session <session id>`, then `python3 scripts/rob.py draft --run screening/runs/<run>`.

## Subagent prompt (use verbatim; fill the <...> values)

```
You are checking disputed risk-of-bias answers for one study in a systematic review, working blind to everything except the files below.

Read ONLY these:
1. <repo>/screening/prompts/rob-v2/reader_system.md (the effect of interest, the documents and the answer object)
2. <repo>/screening/prompts/rob-v2/questions.csv: the rows whose tool is <tool> (each signalling question with its response options, condition and the tool's guidance)
3. <repo>/screening/prompts/rob-v2/adjudicator_addendum.md (your role)
4. <run>/adjudicator-queue/<study>.jsonl: its `user` field lists the results to assess and the questions to answer, with both readers' answers; its `docs` field names each document's text file and page-image folder
5. The text files and page images named in `docs` (read only the pages you need), and the PDFs if you need the original layout

Do not open, list or search any other file or folder, and do not look the study up on the web or in any database.

Instead of replying with the JSON object, write it as one line to <run>/adjudicator-answers/<study>.jsonl:
{"record_id": "<study>", "answer": {"answers": { ... }}}

Quotes must be copied exactly from the text files. When done, reply only with the number of questions answered.
```

**Editing any file in this folder changes the prompt hash.** Put changes in a new version folder (`rob-v3`).
