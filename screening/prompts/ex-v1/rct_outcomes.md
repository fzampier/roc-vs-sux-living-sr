## Part: outcomes (randomised trial)

For each review outcome:
- status: reported (results are given), not_reported (not mentioned), or measured_not_reported (the methods or the registration say it was measured, but no results are given; quote where it says so).
- definition and time_window: as the study defines them.
- itt and per_protocol: events and total per arm, with the arm keys of the characteristics part.
- effect: only an adjusted effect estimate that the trial reports (cluster, stepped-wedge and default-policy trials); otherwise null.

Review outcomes:
- first_attempt_success: successful intubation at the first attempt, as the study defines it.
- mortality: death at the time point closest to 28 days; give the time point in time_window and list other time points in notes.
- cardiac_arrest: peri-intubation cardiac arrest.
- severe_hypoxaemia: an outcome the study defines by an SpO2 threshold of 80% or lower; give the threshold in definition.
- any_hypoxaemia: the study's hypoxaemia or desaturation outcome, as it defines it. definition_type: relative (a fall from baseline), absolute (below a threshold) or other. If the study reports several, use the one it names as its hypoxaemia outcome and list the others in notes. If its only hypoxaemia outcome is at 80% or lower, give it here and under severe_hypoxaemia.
- hypotension: hypotension or cardiovascular collapse.
- bradycardia_arrhythmia: bradycardia or arrhythmia.
- aspiration.
- failed_intubation_rescue: failed intubation needing a rescue airway (supraglottic device or surgical airway).
- awareness: awareness with paralysis.
- hyperkalaemia, anaphylaxis, malignant_hyperthermia.

## Answer structure

<!-- template:start -->
```json
{
 "outcomes": {
  "first_attempt_success": {
   "status": "cat: reported|not_reported|measured_not_reported",
   "definition": "text",
   "time_window": "text",
   "itt": {
    "<arm>": {
     "events": "int",
     "total": "int"
    }
   },
   "per_protocol": {
    "<arm>": {
     "events": "int",
     "total": "int"
    }
   },
   "effect": {
    "measure": "cat: OR|RR|HR|RD|other",
    "direction": "cat: roc_vs_sux|sux_vs_roc",
    "estimate": "num",
    "ci_low": "num",
    "ci_high": "num",
    "adjusted_for": "text"
   }
  },
  "mortality": {
   "status": "cat: reported|not_reported|measured_not_reported",
   "definition": "text",
   "time_window": "text",
   "itt": {
    "<arm>": {
     "events": "int",
     "total": "int"
    }
   },
   "per_protocol": {
    "<arm>": {
     "events": "int",
     "total": "int"
    }
   },
   "effect": {
    "measure": "cat: OR|RR|HR|RD|other",
    "direction": "cat: roc_vs_sux|sux_vs_roc",
    "estimate": "num",
    "ci_low": "num",
    "ci_high": "num",
    "adjusted_for": "text"
   }
  },
  "cardiac_arrest": {
   "status": "cat: reported|not_reported|measured_not_reported",
   "definition": "text",
   "time_window": "text",
   "itt": {
    "<arm>": {
     "events": "int",
     "total": "int"
    }
   },
   "per_protocol": {
    "<arm>": {
     "events": "int",
     "total": "int"
    }
   },
   "effect": {
    "measure": "cat: OR|RR|HR|RD|other",
    "direction": "cat: roc_vs_sux|sux_vs_roc",
    "estimate": "num",
    "ci_low": "num",
    "ci_high": "num",
    "adjusted_for": "text"
   }
  },
  "severe_hypoxaemia": {
   "status": "cat: reported|not_reported|measured_not_reported",
   "definition": "text",
   "time_window": "text",
   "itt": {
    "<arm>": {
     "events": "int",
     "total": "int"
    }
   },
   "per_protocol": {
    "<arm>": {
     "events": "int",
     "total": "int"
    }
   },
   "effect": {
    "measure": "cat: OR|RR|HR|RD|other",
    "direction": "cat: roc_vs_sux|sux_vs_roc",
    "estimate": "num",
    "ci_low": "num",
    "ci_high": "num",
    "adjusted_for": "text"
   }
  },
  "any_hypoxaemia": {
   "status": "cat: reported|not_reported|measured_not_reported",
   "definition": "text",
   "time_window": "text",
   "itt": {
    "<arm>": {
     "events": "int",
     "total": "int"
    }
   },
   "per_protocol": {
    "<arm>": {
     "events": "int",
     "total": "int"
    }
   },
   "effect": {
    "measure": "cat: OR|RR|HR|RD|other",
    "direction": "cat: roc_vs_sux|sux_vs_roc",
    "estimate": "num",
    "ci_low": "num",
    "ci_high": "num",
    "adjusted_for": "text"
   },
   "definition_type": "cat: relative|absolute|other"
  },
  "hypotension": {
   "status": "cat: reported|not_reported|measured_not_reported",
   "definition": "text",
   "time_window": "text",
   "itt": {
    "<arm>": {
     "events": "int",
     "total": "int"
    }
   },
   "per_protocol": {
    "<arm>": {
     "events": "int",
     "total": "int"
    }
   },
   "effect": {
    "measure": "cat: OR|RR|HR|RD|other",
    "direction": "cat: roc_vs_sux|sux_vs_roc",
    "estimate": "num",
    "ci_low": "num",
    "ci_high": "num",
    "adjusted_for": "text"
   }
  },
  "bradycardia_arrhythmia": {
   "status": "cat: reported|not_reported|measured_not_reported",
   "definition": "text",
   "time_window": "text",
   "itt": {
    "<arm>": {
     "events": "int",
     "total": "int"
    }
   },
   "per_protocol": {
    "<arm>": {
     "events": "int",
     "total": "int"
    }
   },
   "effect": {
    "measure": "cat: OR|RR|HR|RD|other",
    "direction": "cat: roc_vs_sux|sux_vs_roc",
    "estimate": "num",
    "ci_low": "num",
    "ci_high": "num",
    "adjusted_for": "text"
   }
  },
  "aspiration": {
   "status": "cat: reported|not_reported|measured_not_reported",
   "definition": "text",
   "time_window": "text",
   "itt": {
    "<arm>": {
     "events": "int",
     "total": "int"
    }
   },
   "per_protocol": {
    "<arm>": {
     "events": "int",
     "total": "int"
    }
   },
   "effect": {
    "measure": "cat: OR|RR|HR|RD|other",
    "direction": "cat: roc_vs_sux|sux_vs_roc",
    "estimate": "num",
    "ci_low": "num",
    "ci_high": "num",
    "adjusted_for": "text"
   }
  },
  "failed_intubation_rescue": {
   "status": "cat: reported|not_reported|measured_not_reported",
   "definition": "text",
   "time_window": "text",
   "itt": {
    "<arm>": {
     "events": "int",
     "total": "int"
    }
   },
   "per_protocol": {
    "<arm>": {
     "events": "int",
     "total": "int"
    }
   },
   "effect": {
    "measure": "cat: OR|RR|HR|RD|other",
    "direction": "cat: roc_vs_sux|sux_vs_roc",
    "estimate": "num",
    "ci_low": "num",
    "ci_high": "num",
    "adjusted_for": "text"
   }
  },
  "awareness": {
   "status": "cat: reported|not_reported|measured_not_reported",
   "definition": "text",
   "time_window": "text",
   "itt": {
    "<arm>": {
     "events": "int",
     "total": "int"
    }
   },
   "per_protocol": {
    "<arm>": {
     "events": "int",
     "total": "int"
    }
   },
   "effect": {
    "measure": "cat: OR|RR|HR|RD|other",
    "direction": "cat: roc_vs_sux|sux_vs_roc",
    "estimate": "num",
    "ci_low": "num",
    "ci_high": "num",
    "adjusted_for": "text"
   }
  },
  "hyperkalaemia": {
   "status": "cat: reported|not_reported|measured_not_reported",
   "definition": "text",
   "time_window": "text",
   "itt": {
    "<arm>": {
     "events": "int",
     "total": "int"
    }
   },
   "per_protocol": {
    "<arm>": {
     "events": "int",
     "total": "int"
    }
   },
   "effect": {
    "measure": "cat: OR|RR|HR|RD|other",
    "direction": "cat: roc_vs_sux|sux_vs_roc",
    "estimate": "num",
    "ci_low": "num",
    "ci_high": "num",
    "adjusted_for": "text"
   }
  },
  "anaphylaxis": {
   "status": "cat: reported|not_reported|measured_not_reported",
   "definition": "text",
   "time_window": "text",
   "itt": {
    "<arm>": {
     "events": "int",
     "total": "int"
    }
   },
   "per_protocol": {
    "<arm>": {
     "events": "int",
     "total": "int"
    }
   },
   "effect": {
    "measure": "cat: OR|RR|HR|RD|other",
    "direction": "cat: roc_vs_sux|sux_vs_roc",
    "estimate": "num",
    "ci_low": "num",
    "ci_high": "num",
    "adjusted_for": "text"
   }
  },
  "malignant_hyperthermia": {
   "status": "cat: reported|not_reported|measured_not_reported",
   "definition": "text",
   "time_window": "text",
   "itt": {
    "<arm>": {
     "events": "int",
     "total": "int"
    }
   },
   "per_protocol": {
    "<arm>": {
     "events": "int",
     "total": "int"
    }
   },
   "effect": {
    "measure": "cat: OR|RR|HR|RD|other",
    "direction": "cat: roc_vs_sux|sux_vs_roc",
    "estimate": "num",
    "ci_low": "num",
    "ci_high": "num",
    "adjusted_for": "text"
   }
  }
 }
}
```
<!-- template:end -->
