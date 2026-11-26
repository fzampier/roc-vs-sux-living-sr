## Part: outcomes (non-randomised study)

For each outcome:
- status, definition and time_window: as for trials (reported, not_reported, measured_not_reported).
- counts: events and total in each group.
- unadjusted and adjusted: the estimates comparing the two agents, as reported. Give the measure (OR, RR, HR, RD or other), the direction (roc_vs_sux if rocuronium is compared with succinylcholine, sux_vs_roc if the other way round; never invert an estimate), and the estimate and 95% CI. adjusted.method: for example multivariable logistic regression or propensity-score matching. adjusted.covariates: the full list.

Outcomes: cardiac_arrest (peri-intubation cardiac arrest); bradycardia_arrhythmia (bradycardia or arrhythmia); awareness (awareness with paralysis); hyperkalaemia; anaphylaxis; malignant_hyperthermia.

## Answer structure

<!-- template:start -->
```json
{
 "outcomes": {
  "cardiac_arrest": {
   "status": "cat: reported|not_reported|measured_not_reported",
   "definition": "text",
   "time_window": "text",
   "counts": {
    "rocuronium": {
     "events": "int",
     "total": "int"
    },
    "succinylcholine": {
     "events": "int",
     "total": "int"
    }
   },
   "unadjusted": {
    "measure": "cat: OR|RR|HR|RD|other",
    "direction": "cat: roc_vs_sux|sux_vs_roc",
    "estimate": "num",
    "ci_low": "num",
    "ci_high": "num"
   },
   "adjusted": {
    "measure": "cat: OR|RR|HR|RD|other",
    "direction": "cat: roc_vs_sux|sux_vs_roc",
    "estimate": "num",
    "ci_low": "num",
    "ci_high": "num",
    "method": "text",
    "covariates": "text"
   }
  },
  "bradycardia_arrhythmia": {
   "status": "cat: reported|not_reported|measured_not_reported",
   "definition": "text",
   "time_window": "text",
   "counts": {
    "rocuronium": {
     "events": "int",
     "total": "int"
    },
    "succinylcholine": {
     "events": "int",
     "total": "int"
    }
   },
   "unadjusted": {
    "measure": "cat: OR|RR|HR|RD|other",
    "direction": "cat: roc_vs_sux|sux_vs_roc",
    "estimate": "num",
    "ci_low": "num",
    "ci_high": "num"
   },
   "adjusted": {
    "measure": "cat: OR|RR|HR|RD|other",
    "direction": "cat: roc_vs_sux|sux_vs_roc",
    "estimate": "num",
    "ci_low": "num",
    "ci_high": "num",
    "method": "text",
    "covariates": "text"
   }
  },
  "awareness": {
   "status": "cat: reported|not_reported|measured_not_reported",
   "definition": "text",
   "time_window": "text",
   "counts": {
    "rocuronium": {
     "events": "int",
     "total": "int"
    },
    "succinylcholine": {
     "events": "int",
     "total": "int"
    }
   },
   "unadjusted": {
    "measure": "cat: OR|RR|HR|RD|other",
    "direction": "cat: roc_vs_sux|sux_vs_roc",
    "estimate": "num",
    "ci_low": "num",
    "ci_high": "num"
   },
   "adjusted": {
    "measure": "cat: OR|RR|HR|RD|other",
    "direction": "cat: roc_vs_sux|sux_vs_roc",
    "estimate": "num",
    "ci_low": "num",
    "ci_high": "num",
    "method": "text",
    "covariates": "text"
   }
  },
  "hyperkalaemia": {
   "status": "cat: reported|not_reported|measured_not_reported",
   "definition": "text",
   "time_window": "text",
   "counts": {
    "rocuronium": {
     "events": "int",
     "total": "int"
    },
    "succinylcholine": {
     "events": "int",
     "total": "int"
    }
   },
   "unadjusted": {
    "measure": "cat: OR|RR|HR|RD|other",
    "direction": "cat: roc_vs_sux|sux_vs_roc",
    "estimate": "num",
    "ci_low": "num",
    "ci_high": "num"
   },
   "adjusted": {
    "measure": "cat: OR|RR|HR|RD|other",
    "direction": "cat: roc_vs_sux|sux_vs_roc",
    "estimate": "num",
    "ci_low": "num",
    "ci_high": "num",
    "method": "text",
    "covariates": "text"
   }
  },
  "anaphylaxis": {
   "status": "cat: reported|not_reported|measured_not_reported",
   "definition": "text",
   "time_window": "text",
   "counts": {
    "rocuronium": {
     "events": "int",
     "total": "int"
    },
    "succinylcholine": {
     "events": "int",
     "total": "int"
    }
   },
   "unadjusted": {
    "measure": "cat: OR|RR|HR|RD|other",
    "direction": "cat: roc_vs_sux|sux_vs_roc",
    "estimate": "num",
    "ci_low": "num",
    "ci_high": "num"
   },
   "adjusted": {
    "measure": "cat: OR|RR|HR|RD|other",
    "direction": "cat: roc_vs_sux|sux_vs_roc",
    "estimate": "num",
    "ci_low": "num",
    "ci_high": "num",
    "method": "text",
    "covariates": "text"
   }
  },
  "malignant_hyperthermia": {
   "status": "cat: reported|not_reported|measured_not_reported",
   "definition": "text",
   "time_window": "text",
   "counts": {
    "rocuronium": {
     "events": "int",
     "total": "int"
    },
    "succinylcholine": {
     "events": "int",
     "total": "int"
    }
   },
   "unadjusted": {
    "measure": "cat: OR|RR|HR|RD|other",
    "direction": "cat: roc_vs_sux|sux_vs_roc",
    "estimate": "num",
    "ci_low": "num",
    "ci_high": "num"
   },
   "adjusted": {
    "measure": "cat: OR|RR|HR|RD|other",
    "direction": "cat: roc_vs_sux|sux_vs_roc",
    "estimate": "num",
    "ci_low": "num",
    "ci_high": "num",
    "method": "text",
    "covariates": "text"
   }
  }
 }
}
```
<!-- template:end -->
