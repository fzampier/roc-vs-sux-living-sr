# Running the Embase search (Ovid): for the PI

1. Log in to Ovid and select **Embase** (the segment covering 1974 to present; record its exact name as shown,
   e.g. "Embase <1974 to 2026 September 30>").
2. Open **Multi-Line** search (or "Advanced Search" and enter one line at a time). Paste the lines from
   `search/embase_ovid.txt` **without** their leading line numbers, in order. Ovid numbers them itself; check that
   Ovid's numbering matches the file (line 1 = `exp rocuronium/`). If Ovid reports a syntax error, copy the
   message and the line and send them to Claude; do not edit the line yourself.
3. When the last line has run: from **Search History**, copy the full history with hit counts (or export it as text)
   and save it as `search/runs/embase-YYYY-MM-DD-history.txt`.
4. Tick the **last line** → **Export** → Format: **RIS** → Fields: **Complete Reference** → Include: (none needed) →
   save as `search/runs/embase-YYYY-MM-DD.ris`. If Ovid limits export size, export in batches
   (1–1000, 1001–2000, …) with suffixes `-a`, `-b`, … .
5. Tell Claude. Claude runs:
   `python3 scripts/ris_recall.py --ris search/runs/embase-YYYY-MM-DD.ris --refs search/reference_set.csv`
   (concatenate batches first) and updates `search/validation.md`.
