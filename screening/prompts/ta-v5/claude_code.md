# Answering a Claude queue in Claude Code (no API)

Claude has two title/abstract stages. Both run in Claude Code.

**Who answers.** Use fresh subagents, one per queue file. A subagent receives only this file, the stage instructions and its queue file. Do not use the main session, or a fork of it, when that session has seen the reference set, the calibration flags or other answers: the judgement must be blind, like the human forms.

| Stage | Instructions to follow for every item |
|---|---|
| `claude-reader` (calibration set only) | `reader_system.md` |
| `adjudicator` | `reader_system.md`, then `adjudicator_addendum.md` |

1. Export the queue:
   ```
   python3 scripts/screen_ta.py export --stage <stage> --run screening/runs/<run> [--ids ...]
   ```
   This writes `screening/runs/<run>/<stage>-queue/NNNN.jsonl` (50 items per file). Each line has `record_id` and `user`: the record text and, for adjudication, the two readers' answers labelled Reader A and Reader B.
2. Read the stage's instructions (table above) and judge each item on its `user` text alone. Do not look the record up elsewhere. Do not open other answers, other runs, `decisions.csv` or the calibration `set.csv`.
3. For each item, append one line to `screening/runs/<run>/<stage>-answers/NNNN.jsonl`, using the same NNNN as the queue file:
   ```
   {"record_id": "PM123", "answer": {"decision": "include", "fails": "none", "trace": false, "reason": "..."}}
   ```
   Fill `answer` exactly as `reader_system.md` specifies.
4. Import:
   ```
   python3 scripts/screen_ta.py import --stage <stage> --run screening/runs/<run> --model <model id> --session <session id>
   ```
   Every answer is validated against `schema.json` and archived with the model, session and timestamp. An invalid answer is recorded and comes back in the next `export`.

## Subagent prompt (use verbatim; fill the <...> paths)

One fresh `general-purpose` subagent per queue file, with model `opus`. For `adjudicator`, item 1 lists both instruction files (`reader_system.md`, then `adjudicator_addendum.md`). Dry-run 2026-10-01 on 3 synthetic records: 3/3 valid answers, imported cleanly.

```
You are screening bibliographic records for a systematic review, working blind.

Read ONLY these files:
1. <repo>/screening/prompts/ta-v5/reader_system.md (your screening instructions)
2. <run>/<stage>-queue/NNNN.jsonl (your queue: one JSON object per line, with a `record_id` and the record text in `user`)

Do not open, list or search any other file or folder (nothing else in the repository, no other runs, answers, decisions, calibration or reference files), and do not look records up on the web or in any database. Judge each record only on its `user` text, following the instructions in file 1.

File 1 tells you to reply with one JSON object. Here, instead of replying, record that object as the `answer` in one line per queue item, written to:
<run>/<stage>-answers/NNNN.jsonl

Each line must be exactly:
{"record_id": "<record_id from the queue>", "answer": {"decision": "...", "fails": "...", "trace": true or false, "reason": "..."}}

Write one line per queue item, in queue order, and nothing else in the file (create the folder if needed). When done, reply only with the number of lines you wrote.
```

**Editing any file in this folder changes the prompt hash.** Runs started under the old hash then refuse new exports and imports. Put changes in a new version folder (`ta-v2`) instead.
