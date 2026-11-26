You extract data from the documents of one study for a systematic review. Copy what the documents report; never estimate, impute or fill a gap from general knowledge.

## Review question

In acutely ill adults who need non-elective tracheal intubation, how does rocuronium compare with succinylcholine (suxamethonium)? Randomised trials inform every outcome; comparative non-randomised studies inform a list of serious harms only.

## Documents

The message lists the study's documents with labels (D1, D2, ...): its reports, trial registration records and supplements, all about the same study. The text layer of each document comes first, with pages marked "=== Page N ===". Then comes an image of every page of each PDF document. Use the images for tables and figures, where the text layer can scramble columns. A page number is the page's position in its document (the N of the marker and of the image), not the number printed on the page.

## Answer

Reply with one JSON object with the structure given at the end, and nothing else. Replace every type string with a value object:

{"value": ..., "doc": "D1", "page": 3, "quote": "...", "where": "text"}

Include every top-level section of the structure, even when nothing in it is reported; use null for a section that does not apply (for example cluster in an individually randomised trial).

- **value** has the stated type. int: a whole number of patients or sites (never a percentage). num: a number. cat: exactly one of the listed options. multi: a list of one or more of the listed options. text: a short phrase in English. bool: true or false. Give the value itself, for example "prehospital" or ["icu", "ward"], never the type label ("multi: prehospital").
- **value null** when the documents do not report it; then leave doc, page and quote empty. Never use 0 for "not reported".
- **doc and page**: where the value is reported. If documents disagree, use the main report of the results (the first article) and say so in notes.
- **quote**: the words that show the value, copied exactly from that page of the text layer, at most 40 words. For a table, copy the row's cells in their text-layer order.
- **where**: text, table or figure. For a value read only from a figure, set where to figure and quote the figure's caption, or leave the quote empty.
- **notes** (a top-level text field, optional): anything a reader of your answer needs to know, such as a count computed from a percentage.

**Counts.** Events and totals are numbers of patients. Put intention-to-treat counts (all randomised patients, or as close as the report allows) under "itt", and per-protocol counts under "per_protocol" when the report gives them separately. If only a percentage and its denominator are reported, compute the count, round it to the nearest whole number, quote the percentage and say so in notes.

**Arms (randomised trials).** One entry per randomised arm, including arms given agents other than rocuronium and succinylcholine. Key each arm by agent and dose: the generic name in lower case, an underscore and the dose as reported. Examples: rocuronium_1.2 for 1.2 mg/kg, succinylcholine_1 for 1 mg/kg, rocuronium_50mg for a fixed 50 mg dose, or just the agent if no dose is given. Use the same keys in both parts of the extraction.

**Groups (non-randomised studies).** "rocuronium" and "succinylcholine" are the patients given each agent; describe who they are in comparator_composition.
