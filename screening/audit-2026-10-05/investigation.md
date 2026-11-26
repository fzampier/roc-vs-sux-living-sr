# Check (b): investigation of SF's include and unsure decisions (2026-10-05)

SF returned the audit sheet on 2026-10-05 (`NMB-RSI_audit_SF_done.xlsx`, kept as received). Of 250 records SF marked
216 exclude, 31 unsure and 1 include, and left 2 blank. SF gave both blanks as exclude afterwards (relayed by FGZ);
they were imported with `--fill` into `human_SF.csv`.

**FGZ rules on every record below.** The protocol's trigger is an *eligible* record found by the audit (cause
investigated and corrected, all automated exclusions at that stage re-screened, audit repeated on a new sample); the
README treats each include or unsure as a potential miss. The assessments here are Claude's, for FGZ's ruling, and
cite the criterion and, where one exists, FGZ's own decision on a comparable record in the review sheet
(`screening/review-2026-10-05/`) or the calibration consensus.

## Where the flags fall

| Frame | Drawn | No abstract | SF include/unsure | of which no abstract | Blank |
|---|---|---|---|---|---|
| `all_three_excluded` | 200 | 3 | 2 | 1 | 2 |
| `adjudicator_excluded` | 50 | 35 | 30 | 21 | 0 |

The adjudicator frame is, by construction, records on which at least one reader was unsure or the readers disagreed.
Of SF's 30 flags there, 22 are records only GPT-6.1 Sol kept (`third_kept`) and 8 records GLM 5.3 and DeepSeek
disagreed on or were unsure about. In the frame that holds 99.1% of the automated exclusions (17,774 of 17,943), SF
flagged 2 of 200.

Human and reader decisions vary on the same record. "Severe bronchospasm or anaphylaxis?" (EM355784677, #247) was in
the calibration set: there SF chose exclude, FGZ unsure and the consensus exclude; here SF chose unsure.

## Blank (SF: exclude, given afterwards)

| # | Record | Title | Readers |
|---|---|---|---|
| 105 | PM31756361 | Advanced airway management success rates in a national cohort of EMS agencies (Resuscitation 2020) | All three exclude (comparison): compares airway techniques (conventional, NMBA-assisted, SGA, cricothyroidotomy), not agents |
| 165 | EM2043730146 | Effect of stellate ganglion block on internal mammary artery dynamics: an RCT (2026) | All three exclude (setting): elective CABG; stellate ganglion block, not a blocker comparison |

## Group A: no abstract, judged on the title (22 records)

Reader rule (`ta-v5/reader_system.md`): "If there is no abstract, judge on the title and lean towards include or unsure
unless the title shows the record is ineligible." Protocol §Selection: "judged on its title, leaning towards
inclusion." **Precedent:** FGZ's review sheet held 15 records without an abstract and FGZ excluded all 15, among them
"Rocuronium in emergent intubation [8]", "Suxamethonium or rocuronium for rapid sequence induction of anaesthesia?",
"Rocuronium vs. succinylcholine revisited", "Anaesthesia for trauma patients", "Airway management during transport" and
"Muscle relaxants, intubation quality and laryngeal morbidity. A randomized controlled study".

**A1. Published before rocuronium was in clinical use (1994).** A rocuronium comparison is impossible.

| # | Record | Title | SF note | Readers |
|---|---|---|---|---|
| 27 | PM3160516 | Anesthetic emergencies (Clin Obstet Gynecol 1985) | Not clear what type of study based on title | GLM exclude, DeepSeek unsure; adjudicator exclude (comparison: predates rocuronium) |
| 31 | PM14017295 | Danger of suxamethonium and endotracheal intubation in anaesthesia for burns (BMJ 1962) | Not clear what type of study, but does use sux | GLM, DeepSeek exclude; Sol unsure; adjudicator exclude (comparison) |
| 186 | EM11011315 | Malignant hyperthermia: immediate treatment and management during renewed operation (1981) | Could be sux and MH, unclear if roc was looked at | GLM, DeepSeek exclude; Sol unsure; adjudicator exclude (comparison) |

**A2. Letters, notes, comments, reviews and a conference paper, whose title shows no rocuronium–succinylcholine
comparison.** Design criterion: editorials, commentaries, narrative reviews and letters without original comparative
data are excluded; conference abstracts are excluded as a report type.

| # | Record | Title (type) | SF note | Readers |
|---|---|---|---|---|
| 14 | EM24368171 | Medical direction of prehospital care [5] (Letter, 1994) | Not clear what type; labelled letter | Sol only unsure; adjudicator exclude (comparison) |
| 24 | EM2011023458 | Optimizing emergency medicine pharmacists' practice during the COVID-19 pandemic (Letter) | Not clear what type; labelled letter | Sol only unsure; adjudicator exclude (comparison) |
| 36 | EM36113338 | A case for 'doing it in theatre' (Letter, 2003) | No idea what this is | Sol only unsure; adjudicator exclude (design) |
| 46 | EM44292487 | Asystole during direct laryngoscopy (Letter, 2006) | Unsure what this is | Sol only unsure; adjudicator exclude (design: case report) |
| 64 | EM2035926288 | Video laryngoscopy for surgical endotracheal intubation (Letter, JAMA 2024) | Suspect VL vs DL | Sol only unsure; adjudicator exclude (comparison: laryngoscope) |
| 83 | EM606590635 | Masseter spasm after muscle relaxant (Letter, 2015) | Suspect case series | Sol only unsure; adjudicator exclude (design) |
| 125 | EM354871001 | Prehospital management of severe traumatic brain injury (Review, BMJ 2009) | Unsure if includes NMBs | All three exclude (design) |
| 130 | EM640234272 | Rocuronium increases the risk of awareness with paralysis in mechanically ventilated ED patients: the need for multidisciplinary educational efforts (Evid Based Nurs 2023) | Unsure if sux used; awareness is a listed harm | GLM exclude, DeepSeek unsure; adjudicator exclude (design: commentary) |
| 134 | EM2021061246 | From Other Journals (Note, Emerg Med Australas 2023) | No clue what this is about | Sol only unsure; adjudicator exclude (design: digest column) |
| 189 | EM28447877 | Adverse effects in the perioperative period (Conference paper, 1998) | Very unclear | GLM exclude, DeepSeek unsure; adjudicator exclude (report type) |
| 219 | EM350143271 | Residual neuromuscular blockade in recovery room [5] (Letter, 2006) | Unclear | Sol only unsure; adjudicator exclude (comparison: postoperative) |
| 247 | EM355784677 | Severe bronchospasm or anaphylaxis? (Letter, 2010) | Is this related to NMB? | Sol only unsure; adjudicator exclude (design). **Calibration consensus: exclude** |
| 249 | EM52122209 | Ventilation before paralysis: crossing the rubicon, slowly (Note, Anesthesiology 2012) | Unsure besides involving paralytics | Sol only unsure; adjudicator exclude (design: editorial) |

Checked for #130: PubMed lists PMID 36725307 (https://doi.org/10.1136/ebnurs-2022-103621) as a *Comment* (single
author, Cascella, Evid Based Nurs 2023;26:104),
i.e. a commentary on a published study of awareness with paralysis in ED patients, not original data. The primary
studies on this question in the reference set, Fuller 2022 (PM35866657) and Pappal 2021 (ED-AWARENESS, PM33485698),
are both at full text (`screening/ta_final.csv`).

**A3. Article-type records with a generic title.**

| # | Record | Title | SF note | Readers |
|---|---|---|---|---|
| 12 | EM354988824 | Intubation and mechanical ventilation of the asthmatic patient in respiratory failure (J Allergy Clin Immunol 2009) | Unclear type of study | **GLM and DeepSeek both unsure**; adjudicator exclude (design: topic overview) |
| 18 | EM364688087 | Sedation and analgesia in emergency structure. Which sedation and/or analgesia for tracheal intubation? (Ann Fr Anesth Reanim 2012) | Unsure type and whether NMBs | GLM unsure, DeepSeek exclude; adjudicator exclude (design: recommendation section) |
| 128 | EM52807040 | A checklist for trauma and emergency anesthesia (Anesth Analg 2013) | Unless NMB use was part of this | Sol only unsure; adjudicator exclude (design: checklist) |
| 181 | EM36379282 | Acute shortness of breath (J Emerg Med 2003) | Unsure if intubation and NMB | **GLM and DeepSeek both unsure**; adjudicator exclude (design) |
| 220 | PM9099304 | Onset time of neuromuscular block and intubating conditions: influence of different stimulation patterns (RCT, Acta Anaesthesiol Belg 1997) | ?RCT, unclear if sux vs roc | Sol only unsure; adjudicator exclude (comparison: stimulation pattern) |
| 238 | EM2038311212 | Use of neuromuscular blocking agent for rapid sequence intubation in China: a large survey in the Hubei province (Eur J Emerg Med 2025) | Could be sux or roc; not an RCT | Sol only unsure; adjudicator exclude (design: practice survey) |

#12 and #181 are the two records where both primary readers applied the no-abstract lean and the adjudicator excluded
on design read from the title alone.

## Group B: rocuronium–succinylcholine (or blocker) trials in the operating room (6 records)

Criterion (Table 1): elective operating-room intubation is excluded; surgery counts only if the study calls it
emergency or urgent; elective rapid sequence induction for aspiration risk (obesity) is excluded. None of these
abstracts mentions emergency or urgent surgery. **Precedent:** on the review sheet FGZ excluded comparable operating-room
rocuronium–succinylcholine trials (EM26183530, EM26120668, EM359656581, EM2023432744, and PM7902034 "rocuronium,
succinylcholine, and vecuronium for rapid-sequence induction of anesthesia") and kept one as unsure, PM39910022 (rapid sequence induction in the elderly:
"needs full text to extract urgent surgeries").

| # | Record | Design and population (from the abstract) | SF | Readers |
|---|---|---|---|---|
| 13 | PM19284121 | RCT, 80 morbidly obese patients, sux vs roc by real or ideal weight (Rev Esp Anestesiol Reanim 2009) | unsure: purely elective? | Sol only unsure; adjudicator exclude (setting: obesity, Table 1 exclusion) |
| 147 | EM2033183347 | Clinical trial, 60 adults, general anaesthesia for general surgery, roc 0.6 vs sux 1 mg/kg (2023) | unsure: elective or emergent? | Sol only unsure; adjudicator exclude (setting) |
| 182 | PM15892403 | RCT, 376 ASA I–III adults, sux vs roc with priming (Eur J Anaesthesiol 2005) | unsure | Sol only unsure; adjudicator exclude (setting: priming 4 min before) |
| 195 | EM38596117 | RCT, 60 ASA I–II, balanced anaesthesia, mivacurium vs roc vs sux (Turk 2004) | **include** | Sol only unsure; adjudicator exclude (setting: conclusion targets outpatient surgery) |
| 223 | EM29123643 | RCT, ASA I–II, roc 0.3/0.6/0.9 vs sux, intubation at T1 ≤ 5% (Acta Anaesthesiol Ital 1998) | unsure | GLM exclude, DeepSeek unsure; adjudicator exclude (setting) |
| 198 | EMNCT05620108 | Registry (Mayo Clinic, 170): intubation at TOF count 1 vs 2 min after rocuronium | unsure: roc and sux? | GLM, DeepSeek both unsure; adjudicator exclude (comparison) |

Checked for #198 (ClinicalTrials.gov NCT05620108): inclusion "patients undergoing elective surgical procedures" with
rocuronium; exclusion "patients receiving a rapid sequence induction"; the arms are two intubation timings after
rocuronium. No succinylcholine arm, elective.

## Group C: observational studies in which the blocker is not a compared exposure (4 records)

Criterion (Table 3): comparative non-randomised studies of rocuronium versus succinylcholine; before–after comparisons
and single-arm incidence studies are excluded.

| # | Record | Design (from the record) | SF note | Readers |
|---|---|---|---|---|
| 72 | EM50130066 | Before–after impact of 1999 French sedation guidelines on prehospital RSI use (1998/2000/2004) | Outcomes unclear | All three exclude (comparison) |
| 109 | PM21828342 | Prospective one-month audit of 164 out-of-theatre intubations in 9 UK hospitals; 96% received a blocker, agents not named; 39% adverse events (BJA 2011) | Harms and NMBs unspecified | Sol only unsure; adjudicator exclude (comparison) |
| 179 | CTNCT06374030 | Registration of a retrospective study of airway management in Dutch EDs, 2019–2023, aim descriptive (status unknown, no results) | Unclear if NMB use examined | Sol only unsure; adjudicator exclude (comparison) |
| 211 | EM2016323886 | Prospective ED study, 186 adults, risk factors for complications incl. cardiac arrest, dysrhythmia, bradycardia (J Exp Clin Med 2021) | Unclear if NMB type was a factor | Sol only unsure; adjudicator exclude (comparison) |

Checked for #211 (full text: https://doi.org/10.52142/omujecm.38.4.48, open-access PDF at
https://dergipark.org.tr/en/download/article-file/1608253, the link in the Embase record): "Vecuronium and rocuronium were used
as neuromuscular blocking agents"; Table 4 gives rocuronium 3 patients and vecuronium 138. **No succinylcholine:
ineligible on comparison.** Embase's drug index for the record also lists rocuronium and vecuronium only.

Checked for #179 (ClinicalTrials.gov NCT06374030): the registration's *other outcome measures*, which are not in the
screened record (registry records carry the brief summary and detailed description only, Embase's layout; changes
log 2026-10-05), include "Paralytic agent used: Rocuronium / Succinylcholine", and its primary outcome lists
complications including significant bradycardia and cardiac arrest. The registered aim is descriptive; no comparison
by agent is planned. No publication was found in PubMed (2024–2026, Dutch EDs, intubation).

#109 is the remaining record whose eligibility depends on what the full text reports; the abstract names no agents.

## For FGZ to decide

1. ~~**Blanks:** SF's decisions for #105 and #165~~: both exclude (SF, relayed by FGZ, 2026-10-05).
2. **Whether any record above is eligible**, i.e. whether the audit found a miss. Each group above lists the criterion
   and, where one exists, the precedent from FGZ's review sheet.
3. **The standard for "eligible".** Judged on title and abstract, as the screening was, or confirmed at full text for
   borderline records (#109, #179)? A confirmed miss triggers the protocol's investigation, the re-screen of all
   automated exclusions at title and abstract, and a repeat audit on a new random sample. For #179 the cause would
   already be known: the record layout, not a reader. The readers never saw the registered "Paralytic agent used"
   field, so the correction would change how registry records are built. Whether that is operational or a
   methodological amendment is FGZ's call.
4. **The no-abstract rule.** For #12 and #181, both primary readers were unsure under the no-abstract lean and the
   adjudicator excluded on design read from the title. Does that application of the rule stand (as on the review sheet,
   where FGZ excluded 15 of 15 no-abstract records)?

## FGZ's rulings (2026-10-05)

1. Standard: a flagged record is a miss if it should have gone forward on its title and abstract, the record as the
   screening saw it (Claude's suggestion, agreed by FGZ).
2. Groups A1 and A2 (16 records without an abstract: #27, #31, #186; #14, #24, #36, #46, #64, #83, #125, #130, #134,
   #189, #219, #247, #249): all correctly excluded; no miss.
3. Group A3 (#12, #18, #128, #181, #220, #238): all correctly excluded; no miss. This also answers question 4: the
   adjudicator's application of the no-abstract rule on #12 and #181 stands.
4. Group B (#13, #147, #182, #195, #198, #223): all correctly excluded; no miss. FGZ: #13 is elective surgery, as are
   most of these papers.
5. Group C (#72, #109, #179, #211): all correctly excluded; no miss.

**Outcome:** none of SF's 32 include or unsure decisions is a miss, so the audit found no eligible record. Check (b)
passes; no re-screen and no repeat audit are triggered.

## Follow-up: ClinicalTrials.gov record layout (from #179)

ClinicalTrials.gov records are screened in Embase's layout (brief summary and detailed description), so arms,
interventions and outcomes are not shown. `registry_layout_check.py` (output `registry_layout_check.csv`) measured
the effect: 396 of the 669 ClinicalTrials.gov-batch records name neither drug in the screened text. Of the 984
ClinicalTrials.gov registrations held (669 in that batch, 315 in the main batch through Embase), 38 name both
rocuronium and succinylcholine in the registration but not both in the screened text. All 38 were excluded. Only
NCT01718236 has a rocuronium arm against a succinylcholine arm, and it is a caesarean-section trial, excluded on
population. ICTRP records include the intervention field and are not affected. **FGZ (2026-10-05): keep the layout
and log the check.**
