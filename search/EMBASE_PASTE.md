# Embase (Ovid): paste-ready strategy, 24 lines

**Already ran lines 1–8? Jump to "CONTINUE HERE" below (line 9).**

Use your normal library Ovid session (**Embase 1974 to present**, Advanced Search).

1. **Untick "Map Term to Subject Heading".**
2. Start from an **empty search history**: later lines refer to earlier ones by number.
3. Paste **one block at a time**, in order, clicking Search after each. Ovid's history must read #1 to #24.
4. Tick **#24**, click Export, and choose Format **RIS** and Fields **Complete Reference**. Also copy or screenshot the search history with hit counts.

Lines 9–21 are the Cochrane filter's exclusion lines, pasted separately exactly as published, because Ovid rejects them merged into one line ("Unbalanced index indicators"). This 24-line form is logically identical to the 64-line strategy in the protocol (`search/embase_ovid.txt`).

## Line 1: all neuromuscular blocker terms

```
exp rocuronium/ or exp suxamethonium/ or exp neuromuscular blocking agent/ or (rocuronium or zemuron or esmeron or succinylcholine or suxamethonium or succinyl choline or anectine or quelicin or scoline or neuromuscular block* or paralytic* or muscle relaxant*).ti,ab,kw.
```

## Line 2: intubation terms

```
exp intubation/ or (intubat* or rapid sequence or rapid-sequence or RSI or crash induction or laryngoscop* or airway management).ti,ab,kw.
```

## Line 3: rocuronium AND succinylcholine

```
(exp rocuronium/ or (rocuronium or zemuron or esmeron).ti,ab,kw.) and (exp suxamethonium/ or (succinylcholine or suxamethonium or succinyl choline or anectine or quelicin or scoline).ti,ab,kw.)
```

## Line 4: harm terms

```
exp hyperkalemia/ or exp anaphylaxis/ or exp malignant hyperthermia/ or exp heart arrest/ or exp bradycardia/ or exp heart arrhythmia/ or exp adverse drug reaction/ or (hyperkal* or potassium or anaphyla* or awareness or malignant hyperthermia or cardiac arrest or heart arrest or bradycard* or arrhythm* or dysrhythm* or asystol* or awake* or allerg* or adverse event* or adverse effect* or side effect* or complication* or safety).ti,ab,kw.
```

## Line 5: setting terms

```
exp emergency ward/ or exp emergency health service/ or exp emergency care/ or exp intensive care unit/ or exp intensive care/ or exp critical illness/ or (emergenc* or prehospital or pre-hospital or out-of-hospital or paramedic* or helicopter* or air medical or aeromedical or HEMS or ambulance* or resuscitat* or critically ill or critical illness or intensive care or ICU or acutely ill or trauma*).ti,ab,kw.
```

## Line 6: Block B (harms) before exclusions

```
(3 or (1 and 4)) and (2 or exp artificial ventilation/ or (mechanically ventilated or mechanical ventilation).ti,ab,kw.) and 5
```

## Line 7: Block B final

```
6 not (case report/ or ((exp animal/ or nonhuman/) not exp human/))
```

## Line 8: Cochrane RCT filter: inclusion part

```
exp randomized controlled trial/ or controlled clinical trial/ or random$.ti,ab. or randomization/ or intermethod comparison/ or placebo.ti,ab. or (compare OR compared OR comparison).ti,ab. or ((evaluated OR evaluate OR evaluating OR assessed OR assess) AND (compare OR compared OR comparing OR comparison)).ab. or (open adj label).ti,ab. or ((double OR single OR doubly OR singly) adj (blind OR blinded OR blindly)).ti,ab. or double blind procedure/ or parallel group$1.ti,ab. or (crossover OR cross over).ti,ab. or ((assign$ OR match OR matched OR allocation) adj5 (alternate OR group$1 OR intervention$1 OR patient$1 OR subject$1 OR participant$1)).ti,ab. or (assigned OR allocated).ti,ab. or (controlled adj7 (study OR design OR trial)).ti,ab. or (volunteer OR volunteers).ti,ab. or human experiment/ or trial.ti.
```

---

# >>> CONTINUE HERE: your history should show #1 to #8 (a rejected line is not added) <<<

## Line 9: Cochrane RCT filter: exclusion line 1 of 13

```
(random$ adj sampl$ adj7 ("cross section$" OR questionnaire$1 OR survey$ OR database$1)).ti,ab. NOT (comparative study/ OR controlled study/ OR randomi?ed controlled.ti,ab. OR randomly assigned.ti,ab.)
```

## Line 10: Cochrane RCT filter: exclusion line 2 of 13

```
cross-sectional study/ NOT (exp randomized controlled trial/ OR controlled clinical trial/ OR controlled study/ OR randomi?ed controlled.ti,ab. OR control group$1.ti,ab.)
```

## Line 11: Cochrane RCT filter: exclusion line 3 of 13

```
(((case adj control$) and random$) not randomi?ed controlled).ti,ab.
```

## Line 12: Cochrane RCT filter: exclusion line 4 of 13

```
systematic review.ti,ab. NOT (trial OR study).ti.
```

## Line 13: Cochrane RCT filter: exclusion line 5 of 13

```
(nonrandom$ NOT random$).ti,ab.
```

## Line 14: Cochrane RCT filter: exclusion line 6 of 13

```
"random field$".ti,ab.
```

## Line 15: Cochrane RCT filter: exclusion line 7 of 13

```
(random cluster adj3 sampl$).ti,ab.
```

## Line 16: Cochrane RCT filter: exclusion line 8 of 13

```
(review.ab. AND review.pt.) NOT trial.ti.
```

## Line 17: Cochrane RCT filter: exclusion line 9 of 13

```
"we searched".ab. AND (review.ti. OR review.pt.)
```

## Line 18: Cochrane RCT filter: exclusion line 10 of 13

```
"update review".ab.
```

## Line 19: Cochrane RCT filter: exclusion line 11 of 13

```
(databases adj4 searched).ab.
```

## Line 20: Cochrane RCT filter: exclusion line 12 of 13

```
(rat OR rats OR mouse OR mice OR swine OR porcine OR murine OR sheep OR lambs OR pigs OR piglets OR rabbit OR rabbits OR cat OR cats OR dog OR dogs OR cattle OR bovine OR monkey OR monkeys OR trout OR marmoset$1).ti. AND animal experiment/
```

## Line 21: Cochrane RCT filter: exclusion line 13 of 13

```
animal experiment/ NOT (human experiment/ OR human/)
```

## Line 22: Cochrane RCT filter: exclusion part combined

```
or/9-21
```

## Line 23: Block A (RCTs) final

```
1 and 2 and (8 not 22)
```

## Line 24: FINAL RESULT (A OR B): export this line

```
7 or 23
```
