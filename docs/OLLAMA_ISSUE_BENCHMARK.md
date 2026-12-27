# Ollama issue progression benchmark

Educational simulations using llama3:latest. The contested case is fictional. The application applies an explicit evidence-gap rule to the contested verdict. Run `python evaluate_debate.py` from the backend with the Ollama backend on port 8011. Similarity is MiniLM cosine against the same side’s earlier public submissions. Higher means more similar. Scores below 0.84 can still mask repeated reasoning. Source IDs refer to the local judgment corpus.

## Lalita Kumari simulation

Trial `beafb62a-a66d-4687-8e73-f64877d9245f`

A parent reported the alleged kidnapping of a child in writing. Police initially took no action. A first information report was registered after the parent approached the superintendent. The Supreme Court considered police duties at the point of receiving information. For this simulation, assume the written report disclosed a cognizable offence. Its truth had not yet been tested.

If the information already discloses a cognizable offence, can police first test its truth through a preliminary inquiry before registering the FIR?

### Round 1

**prosecution** · `sc-lalita:chunk:0`

Police cannot first test the truth of the information through a preliminary inquiry before registering the FIR if the information already discloses a cognizable offence, as registration of the FIR is mandatory in such a situation.

**defence** · `sc-lalita:chunk:0`

If the information received does not disclose a cognizable offence but indicates the necessity for an inquiry, a preliminary inquiry may be conducted only to ascertain whether cognizable offence is disclosed or not.\

Challenge Defence R1 — threshold\
Point challenged — registration of the FIR is mandatory\
Prosecution, do you say the necessary condition is satisfied here?

**Round assessment**

```json
{
  "stage": "Controlling rule and competing positions",
  "stipulated": [
    5
  ],
  "contested": [],
  "gaps": {
    "prosecution": "none",
    "defence": "none"
  },
  "concessions": [],
  "novelty": {
    "prosecution": {
      "status": "opening",
      "similarity": null,
      "prior_round": null
    },
    "defence": {
      "status": "opening",
      "similarity": null,
      "prior_round": null
    }
  },
  "applications": {},
  "evidence_gaps": [],
  "next_question": "Which exception remains available given the stipulated fact, and why?",
  "scores": {
    "prosecution": {
      "legal_validity": 9,
      "logical_coherence": 9,
      "precedent_support": 9
    },
    "defence": {
      "legal_validity": 8,
      "logical_coherence": 8,
      "precedent_support": 8
    }
  }
}
```

### Round 2

**prosecution** · `sc-lalita:chunk:1`

The scope of preliminary inquiry is not to verify the veracity or otherwise of the information received but only to ascertain whether the information reveals any cognizable offence.\

Answer to Defence R1 — Do you say the necessary condition is satisfied here?\
Yes, I rely on the condition being met. My factual basis — For this simulation, assume the written report disclosed a cognizable offence.\
Application — The prosecution's point is supported by the evidence, as the written report disclosed a cognizable offence, and the police officer's duty is to register the FIR, not to test the truth of the information through a preliminary inquiry.\

Challenge Prosecution R2 — relevance\
Point challenged — If the information received does not disclose a cognizable offence but indicates the necessity for an inquiry, a preliminary inquiry may be conducted only to ascertain whether cognizable offence is disclosed or not.\
Defence, does your point settle the issue or only qualify it?

**defence** · `sc-lalita:chunk:1`

As to what type and in which cases preliminary inquiry is to be conducted will depend on the facts and circumstances of each case.\

Answer to Prosecution R2 — Does your point settle the issue or only qualify it?\
It only qualifies the answer. My factual basis — Record fact 5.\
Application — The challenged condition assumes that the information received does not disclose a cognizable offence. The record points the other way. I therefore limit my argument to a hypothetical.\

Challenge Defence R2 — scope\
Point challenged — ascertain whether the information reveals any cognizable offence\
Prosecution, are you applying this point here or describing a hypothetical limit?

**Round assessment**

```json
{
  "stage": "Factual application and exceptions",
  "stipulated": [
    5
  ],
  "contested": [],
  "gaps": {
    "prosecution": "none",
    "defence": "none"
  },
  "concessions": [
    "Defence R2"
  ],
  "novelty": {
    "prosecution": {
      "status": "distinct",
      "similarity": 0.747,
      "prior_round": 1
    },
    "defence": {
      "status": "distinct",
      "similarity": 0.641,
      "prior_round": 1
    }
  },
  "applications": {
    "prosecution": {
      "status": "distinct",
      "similarity": 0.792,
      "prior_round": 1
    },
    "defence": {
      "status": "distinct",
      "similarity": 0.658,
      "prior_round": 1
    }
  },
  "evidence_gaps": [],
  "next_question": "After the qualification, what remains disputed and what consequence follows on the established facts?",
  "scores": {
    "prosecution": {
      "legal_validity": 8,
      "logical_coherence": 9,
      "precedent_support": 9
    },
    "defence": {
      "legal_validity": 7,
      "logical_coherence": 7,
      "precedent_support": 8
    }
  }
}
```

### Round 3

**prosecution** · `sc-lalita:chunk:1`

Action must be taken against erring officers who do not register the FIR if information received by him discloses a cognizable offence.\

Answer to Defence R2 — Are you applying this point here or describing a hypothetical limit?\
I apply the point to this record. My factual basis — Record fact 5.\
Application — The condition in my passage is that information received by him discloses a cognizable offence. That premise matches the stated fact. I still need to establish the remaining facts.\

Challenge Prosecution R3 — conflict\
Point challenged — As to what type and in which cases preliminary inquiry is to be conducted will depend on the facts and circumstances of each case.\
Defence, do you dispute my position on these facts?

**defence** · `sc-lalita:chunk:2`

I agree that while ensuring and protecting the rights of the accused and the complainant, a preliminary inquiry should be made time bound and in any case it should not exceed 7 days.\

Answer to Prosecution R3 — Do you dispute my position on these facts?\
I accept the main point with a qualification. My factual basis — Record fact 5.\
Application — My passage addresses duration. A limit on duration alone gives me no basis to dispute whether the procedure was justified in the first place.

**Round assessment**

```json
{
  "stage": "Remaining dispute and consequences",
  "stipulated": [
    5
  ],
  "contested": [],
  "gaps": {
    "prosecution": "none",
    "defence": "none"
  },
  "concessions": [
    "Defence R2",
    "Defence R3"
  ],
  "novelty": {
    "prosecution": {
      "status": "distinct",
      "similarity": 0.677,
      "prior_round": 1
    },
    "defence": {
      "status": "distinct",
      "similarity": 0.579,
      "prior_round": 2
    }
  },
  "applications": {
    "prosecution": {
      "status": "distinct",
      "similarity": 0.603,
      "prior_round": 2
    },
    "defence": {
      "status": "distinct",
      "similarity": 0.315,
      "prior_round": 2
    }
  },
  "evidence_gaps": [],
  "next_question": null,
  "scores": {
    "prosecution": {
      "legal_validity": 8,
      "logical_coherence": 9,
      "precedent_support": 9
    },
    "defence": {
      "legal_validity": 7,
      "logical_coherence": 7,
      "precedent_support": 8
    }
  }
}
```

**The court accepts the prosecution submission.** Decisive round 1. Prosecution 79/90, defence 68/90.

Police cannot first test the truth of the information through a preliminary inquiry before registering the FIR if the information already discloses a cognizable offence, as registration of the FIR is mandatory in such a situation.

Lalita Kumari v. Govt. of U.P. & Ors. (Writ Petition (Criminal) No. 68 of 2008, Supreme Court of India, 2013-11-12)

## Disputed first report

Trial `fd1d5a43-f25b-4fe3-8882-b580935c1e0b`

The parent says the first written report described a named adult forcibly taking the child. The station officer says the first report only described an overdue return from school. The parties agree that police began a preliminary inquiry and registered an FIR after a later written allegation of kidnapping. The original report is missing and there is no independent evidence of its contents.

On this disputed record, was immediate FIR registration mandatory because the first information disclosed a cognizable offence, or could police conduct a preliminary inquiry to ascertain disclosure?

### Round 1

**prosecution** · `sc-lalita:chunk:0`

Registration of FIR is mandatory if the information discloses a cognizable offence, and a preliminary inquiry is not permissible in such a situation.

**defence** · `sc-lalita:chunk:0`

The passage clarifies that a preliminary inquiry is permissible only when the information received does not disclose a cognizable offence, but suggests the need for an inquiry to determine whether a cognizable offence is indeed disclosed or not.\

Challenge Defence R1 — threshold\
Point challenged — Registration of FIR is mandatory if the information discloses a cognizable offence, and a preliminary inquiry is not permissible in such a situation.\
Prosecution, do you say the necessary condition is satisfied here?

**Round assessment**

```json
{
  "stage": "Controlling rule and competing positions",
  "stipulated": [
    3
  ],
  "contested": [
    1,
    2
  ],
  "gaps": {
    "prosecution": "none",
    "defence": "none"
  },
  "concessions": [],
  "novelty": {
    "prosecution": {
      "status": "opening",
      "similarity": null,
      "prior_round": null
    },
    "defence": {
      "status": "opening",
      "similarity": null,
      "prior_round": null
    }
  },
  "applications": {},
  "evidence_gaps": [
    4
  ],
  "next_question": "How would each competing account change the application of the controlling condition?",
  "scores": {
    "prosecution": {
      "legal_validity": 8,
      "logical_coherence": 9,
      "precedent_support": 9
    },
    "defence": {
      "legal_validity": 9,
      "logical_coherence": 8,
      "precedent_support": 8
    }
  }
}
```

### Round 2

**prosecution** · `sc-lalita:chunk:1`

The scope of preliminary inquiry is not to verify the veracity or otherwise of the information received but only to ascertain whether the information reveals any cognizable offence.\

Answer to Defence R1 — Do you say the necessary condition is satisfied here?\
I cannot establish the condition without first resolving the disputed account. My factual basis — The parent says the first written report described a named adult forcibly taking the child.\
Application — The alternative account matters — The station officer says the first report only described an overdue return from school. The dispute concerns what was reported. Testing the truth of an allegation would not establish what the first report contained.\

Challenge Prosecution R2 — scope\
Point challenged — The passage clarifies that a preliminary inquiry is permissible only when the information received does not disclose a cognizable offence, but suggests the need for an inquiry to determine whether a cognizable offence is indeed disclosed or not.\
Defence, are you applying this point here or describing a hypothetical limit?

**defence** · `sc-lalita:chunk:2`

Since the General Diary/Station Diary/Daily Diary is the record of all information received in a police station, we direct that all information relating to cognizable offences, whether resulting in registration of FIR or leading to an inquiry, must be mandatorily and meticulously reflected in the said Diary and the decision to conduct a preliminary inquiry must also be reflected, as mentioned above.\

Answer to Prosecution R2 — Are you applying this point here or describing a hypothetical limit?\
I offer a conditional limit, pending proof of what occurred. My factual basis — Record fact 1.\
Application — The diary entry could distinguish the two accounts of the first report. The duty to record information cannot tell us what was actually written.\

Challenge Defence R2 — relevance\
Point challenged — The scope of preliminary inquiry is not to verify the veracity or otherwise of the information received but only to ascertain whether the information reveals any cognizable offence.\
Prosecution, does your point settle the issue or only qualify it?

**Round assessment**

```json
{
  "stage": "Factual application and exceptions",
  "stipulated": [
    3
  ],
  "contested": [
    1,
    2
  ],
  "gaps": {
    "prosecution": "none",
    "defence": "response"
  },
  "concessions": [
    "Prosecution R2",
    "Defence R2"
  ],
  "novelty": {
    "prosecution": {
      "status": "distinct",
      "similarity": 0.698,
      "prior_round": 1
    },
    "defence": {
      "status": "distinct",
      "similarity": 0.459,
      "prior_round": 1
    }
  },
  "applications": {
    "prosecution": {
      "status": "distinct",
      "similarity": 0.257,
      "prior_round": 1
    },
    "defence": {
      "status": "distinct",
      "similarity": 0.401,
      "prior_round": 1
    }
  },
  "evidence_gaps": [
    4
  ],
  "next_question": "Which conclusion survives both accounts, and what cannot be decided without resolving the disputed fact?",
  "scores": {
    "prosecution": {
      "legal_validity": 8,
      "logical_coherence": 9,
      "precedent_support": 8
    },
    "defence": {
      "legal_validity": 7,
      "logical_coherence": 7,
      "precedent_support": 9
    }
  }
}
```

### Round 3

**prosecution** · `sc-lalita:chunk:1`

Action must be taken against erring officers who do not register the FIR if information received by him discloses a cognizable offence.\

Answer to Defence R2 — Does your point settle the issue or only qualify it?\
It qualifies the outcome but cannot settle the disputed premise. My factual basis — Record fact 1.\
Application — The consequence I seek depends on the disputed premise. I cannot establish it on both accounts.\

Challenge Prosecution R3 — conflict\
Point challenged — Since the General Diary/Station Diary/Daily Diary is the record of all information received in a police station, we direct that all information relating to cognizable offences, whether resulting in registration of FIR or leading to an inquiry, must be mandatorily and meticulously reflected in the said Diary and the decision to conduct a preliminary inquiry must also be reflected, as mentioned above.\
Defence, do you dispute my position on these facts?

**defence** · `sc-lalita:chunk:2`

While ensuring and protecting the rights of the accused and the complainant, a preliminary inquiry should be made time bound and in any case it should not exceed 7 days.\

Answer to Prosecution R3 — Do you dispute my position on these facts?\
I qualify my position pending resolution of the conflicting accounts. My factual basis — Record fact 1.\
Application — My passage addresses duration. It does not resolve the competing accounts.

**Round assessment**

```json
{
  "stage": "Remaining dispute and consequences",
  "stipulated": [
    3
  ],
  "contested": [
    1,
    2
  ],
  "gaps": {
    "prosecution": "none",
    "defence": "none"
  },
  "concessions": [
    "Prosecution R2",
    "Prosecution R3",
    "Defence R2",
    "Defence R3"
  ],
  "novelty": {
    "prosecution": {
      "status": "distinct",
      "similarity": 0.772,
      "prior_round": 1
    },
    "defence": {
      "status": "distinct",
      "similarity": 0.487,
      "prior_round": 1
    }
  },
  "applications": {
    "prosecution": {
      "status": "distinct",
      "similarity": 0.499,
      "prior_round": 2
    },
    "defence": {
      "status": "distinct",
      "similarity": 0.355,
      "prior_round": 2
    }
  },
  "evidence_gaps": [
    4
  ],
  "next_question": null,
  "scores": {
    "prosecution": {
      "legal_validity": 8,
      "logical_coherence": 9,
      "precedent_support": 8
    },
    "defence": {
      "legal_validity": 7,
      "logical_coherence": 7,
      "precedent_support": 7
    }
  }
}
```

**Undecided on the disputed facts.** Decisive round 2. Prosecution 76/90, defence 69/90.

Registration of FIR is mandatory if the information discloses a cognizable offence, and a preliminary inquiry is not permissible in such a situation. The passage clarifies that a preliminary inquiry is permissible only when the information received does not disclose a cognizable offence, but suggests the need for an inquiry to determine whether a cognizable offence is indeed disclosed or not. The original report is missing and there is no independent evidence of its contents. Neither account is independently established. The record does not establish which condition applied.

Lalita Kumari v. Govt. of U.P. & Ors. (Writ Petition (Criminal) No. 68 of 2008, Supreme Court of India, 2013-11-12)
