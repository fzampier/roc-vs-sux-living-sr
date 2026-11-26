# Cochrane RCT search filters (verbatim)

Source: Lefebvre C, Glanville J, Briscoe S, et al. Technical Supplement to Chapter 4: Searching for and selecting
studies. In: Higgins JPT, Thomas J, et al. (eds). *Cochrane Handbook for Systematic Reviews of Interventions*,
version 6.5 (September 2024). PDF: <https://www.cochrane.org/authors/handbooks-and-manuals/handbook/chapter04-tech-supplonlinepdfv65270924>
(landing page: <https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-04-technical-supplement-searching-and-selecting-studies>).
Accessed 2026-10-01.

Transcription notes: lines that wrap in the PDF are joined onto one line; the PDF's typographic hyphen (U+2010) in
box 3.f line 22 is written as an ASCII hyphen (`cross-sectional study/`), as Ovid requires. Nothing else is changed.

## Box 3.b — Cochrane Highly Sensitive Search Strategy for identifying randomized trials in MEDLINE: sensitivity- and precision-maximizing version (2008 revision); PubMed format

```text
#1  randomized controlled trial [pt]
#2  controlled clinical trial [pt]
#3  randomized [tiab]
#4  placebo [tiab]
#5  clinical trials as topic [mesh:noexp]
#6  randomly [tiab]
#7  trial [ti]
#8  #1 OR #2 OR #3 OR #4 OR #5 OR #6 OR #7
#9  animals [mh] NOT humans [mh]
#10 #8 NOT #9
```

How `search/pubmed.txt` uses it: lines #4–#6 contain exactly items #1–#7 (#4 = items 1–4, #5 = items 5–7,
#6 = their union); line #7 is item #9; the NOT is applied in the block lines. One documented addition:
`randomised[tiab]` (British spelling).

## Box 3.f — Cochrane Highly Sensitive Search Strategy used for identifying controlled trials in Embase for CENTRAL: 2023 revision; Ovid format (adapted from Glanville et al 2019a)

The supplement presents this as the Ovid version of the filter proposed for searchers.

```text
1 exp randomized controlled trial/
2 controlled clinical trial/
3 random$.ti,ab.
4 randomization/
5 intermethod comparison/
6 placebo.ti,ab.
7 (compare OR compared OR comparison).ti,ab.
8 ((evaluated OR evaluate OR evaluating OR assessed OR assess) AND (compare OR compared OR comparing OR comparison)).ab.
9 (open adj label).ti,ab.
10 ((double OR single OR doubly OR singly) adj (blind OR blinded OR blindly)).ti,ab.
11 double blind procedure/
12 parallel group$1.ti,ab.
13 (crossover OR cross over).ti,ab.
14 ((assign$ OR match OR matched OR allocation) adj5 (alternate OR group$1 OR intervention$1 OR patient$1 OR subject$1 OR participant$1)).ti,ab.
15 (assigned OR allocated).ti,ab.
16 (controlled adj7 (study OR design OR trial)).ti,ab.
17 (volunteer OR volunteers).ti,ab.
18 human experiment/
19 trial.ti.
20 or/1-19
21 (random$ adj sampl$ adj7 ("cross section$" OR questionnaire$1 OR survey$ OR database$1)).ti,ab. NOT (comparative study/ OR controlled study/ OR randomi?ed controlled.ti,ab. OR randomly assigned.ti,ab.)
22 cross-sectional study/ NOT (exp randomized controlled trial/ OR controlled clinical trial/ OR controlled study/ OR randomi?ed controlled.ti,ab. OR control group$1.ti,ab.)
23 (((case adj control$) AND random$.ti,ab.) NOT randomi?ed controlled).ti,ab.
24 systematic review.ti,ab. NOT (trial OR study).ti.
25 (nonrandom$ NOT random$).ti,ab.
26 "random field$".ti,ab.
27 (random cluster adj3 sampl$).ti,ab.
28 (review.ab. AND review.pt.) NOT trial.ti.
29 "we searched".ab. AND (review.ti. OR review.pt.)
30 "update review".ab.
31 (databases adj4 searched).ab.
32 (rat OR rats OR mouse OR mice OR swine OR porcine OR murine OR sheep OR lambs OR pigs OR piglets OR rabbit OR rabbits OR cat OR cats OR dog OR dogs OR cattle OR bovine OR monkey OR monkeys OR trout OR marmoset$1).ti. AND animal experiment/
33 animal experiment/ NOT (human experiment/ OR human/)
34 or/21-33
35 20 NOT 34
```

**Execution note (2026-10-01).** Ovid rejected line 23 as published ("Unbalanced index indicators": a field tag nested inside a tagged group). It is run as `(((case adj control$) and random$) not randomi?ed controlled).ti,ab.`. All its terms are searched in title and abstract in both forms, so the meaning is unchanged.
