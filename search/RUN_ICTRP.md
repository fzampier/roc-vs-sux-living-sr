# Running the WHO ICTRP search: for the PI

The ICTRP Search Portal has no reliable API, so the PI runs it by hand, as with Embase. The terms match the
ClinicalTrials.gov search (`search/registries.md`).

1. Go to https://trialsearch.who.int/ and use the **basic search** box. It covers title, condition, intervention,
   sponsor, countries and trial IDs, and adds synonyms.
2. Enter exactly: `rocuronium OR succinylcholine OR suxamethonium`. Do not use truncation (`*`): it switches off
   synonym searching. Leave every filter off (all recruitment statuses, all phases, all registries).
3. Record the number of trials the portal reports, the date, and the data-update dates it shows for the registries.
4. **Export results to XML** (all results) and save the file as
   `~/Desktop/nmb-rsi-sr-private/search/runs/ictrp-YYYY-MM-DD.xml`. If the portal limits the export size, export in
   batches with suffixes `-a`, `-b`, … .
5. Tell Claude. Claude converts the XML into records and removes registrations already in the records
   (ClinicalTrials.gov IDs from Embase and from the direct ClinicalTrials.gov search). The new records then go
   through the same screening pipeline.
