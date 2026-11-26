# PRISMA 2020 flow: counts

Built by `python3 scripts/reporting.py prisma` from the search and screening files (plan `docs/superpowers/plans/2026-11-09-reporting.md`). Every box is checked against the boxes before it; the figure is drawn by `Rscript analysis/R/reporting.R` from `prisma.gv`.

- **identified**: Records identified from:; Databases (n = 18,706); – PubMed/MEDLINE (n = 2,809); – Embase (n = 15,897); Registers (n = 2,348); – ClinicalTrials.gov (n = 984); – WHO ICTRP (n = 1,364)
- **removed**: Records removed before screening:; Duplicate records (n = 2,984); – between databases (n = 2,262); – registry records already held (n = 722)
- **screened**: Records screened (n = 18,070)
- **excluded**: Records excluded (n = 18,022); – by LLM readers or adjudicator (n = 17,943); – by a human reviewer (n = 79)
- **sought**: Reports sought for retrieval (n = 49)*
- **not retrieved**: Reports not retrieved (n = 1)
- **assessed**: Reports assessed for eligibility (n = 48)
- **reports excluded**: Reports excluded (n = 21):; – Population or setting (n = 8); – No eligible outcome (n = 6); – Report type (n = 4); – Comparison (n = 3); Registrations of ongoing trials (n = 3)
- **other identified**: Records identified from:; Citation searching (n = 692); – new among 1,138 linked works
- **other screened**: Records screened (n = 692)
- **other excluded**: Records excluded (n = 685); – by LLM readers or adjudicator (n = 656); – by a human reviewer (n = 29)
- **other sought**: Reports sought for retrieval (n = 6)**
- **other not retrieved**: Reports not retrieved (n = 0)
- **other assessed**: Reports assessed for eligibility (n = 6)
- **other reports excluded**: Reports excluded (n = 3):; – Report type (n = 2); – Design (n = 1)
- **eligible**: Studies meeting the eligibility criteria (n = 22); – randomised trials (n = 9); – non-randomised studies (n = 13); Reports (n = 27)
- **inspect**: Excluded for serious concerns about trustworthiness (INSPECT-SR): randomised trials (n = 5; 6 reports); – at assessment (n = 1); – rule for unregistered trials (n = 4)
- **included**: Studies included in review (n = 17); – randomised trials (n = 4); – non-randomised studies of harms (n = 13); Reports of included studies (n = 21)
- **synthesis**: Primary randomised analyses (n = 2 trials); Emergency-surgery trials, sensitivity analysis 1 only (n = 2); Non-randomised studies with results by agent, narrative synthesis (n = 12); Non-randomised studies with no result by agent (n = 1)
- **awaiting**: Studies awaiting classification (n = 1; not retrieved); Ongoing trials (n = 3)

- * Includes the full report of Ramsey 2023, traced from its conference abstract, which was kept at title and abstract.
- ** Seven records kept; one was a duplicate of a report already sought (Bhardwaj 1999).
- LLM, large language model.
