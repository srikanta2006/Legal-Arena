# From a case to a decision

[Documentation](README.md) / User guide · [Installation](installation.md) · [Reviewer demo](demonstration.md)

These are actual desktop captures. The watch dispute is the built-in sample. The live FIR exercise, the saved evaluation and the monitoring record come from separate runs. [Capture notes](assets/screenshots/README.md) identify the source of each image.

## 1. Choose a path

| Landing page | Workspace |
| --- | --- |
| ![Landing page](assets/screenshots/01-landing.png) | ![Workspace with sample](assets/screenshots/02-workspace.png) |

Open the workspace. In a fresh tab choose **Explore sample** for an immediate walk-through. **Play demo** advances a prepared record. For a new live simulation or human participation choose **New case**.

## 2. Prepare the record

| Enter the facts | Choose your role |
| --- | --- |
| ![Filled registration form](assets/screenshots/03-registration.png) | ![Role and assistance selection](assets/screenshots/04-modes.png) |

Use **Use sample facts** or provide fictional facts. State one disputed question, jurisdiction and comma-separated laws. Separate what the record says from what you want the court to infer. Select **AI simulation** to watch both advocates, or [Moot Court](moot_court.md) to argue a side. Check the review screen carefully. **Start live trial** sends the case to the backend and may consume model credits.

## 3. Follow a round

![Local Llama 3 trial after the first judge assessment](assets/screenshots/05-courtroom.png)

Read the case file on the left. Open either submission to inspect the whole argument. Compare the judge's note and score bars on the right. Select an earlier round and return with **Latest round** when available. A pause between submissions can mean evidence checks are still running.

![Sample with side panels closed](assets/screenshots/06-focus.png)

Collapse the panel headings to focus on the speakers. Use **Show case file** and **Show scores** to restore them. If a connection fails, inspect the error before choosing **Restart simulation**. Confirmation begins again at round one.

## 4. Test an assertion

| Evidence | Argument map |
| --- | --- |
| ![Selected authority and passage](assets/screenshots/07-evidence.png) | ![Sample argument map](assets/screenshots/08-map.png) |

In **Evidence**, search by source or provision and read the actual passage. Ask which words support the inference. In **Argument map**, compare the two readings of a fact in the same round. Check the opposing response against the transcript before accepting it as a rebuttal.

| Transcript | Judicial assessment |
| --- | --- |
| ![Published transcript](assets/screenshots/09-transcript.png) | ![Judge note and scores](assets/screenshots/10-scores.png) |

Use **Transcript** to reconstruct the sequence. Open the judge's note and see whether the next round addresses the question. Legal validity, coherence and precedent support each contribute up to ten points per side.

## 5. Read the final assessment

![Sample final verdict](assets/screenshots/11-verdict.png)

Choose **Verdict** or **Read verdict**. Read the finding, the decisive issue and the round impacts. Check the authority list and strongest points. Consider whether a different interpretation of one material fact would change the result.

![Detailed decisive point and advocacy review](assets/screenshots/12-decisive.png)

Open **Case library** to filter saved trials by title, mode or status. Reopen a tab record or resume a saved Moot checkpoint. Refresh loses unsaved drafts. Removing a linked trial can delete the associated server checkpoint. Read the confirmation first.

## 6. Separate quality from execution

![Saved development smoke run](assets/screenshots/16-evaluation.png)

**Evaluation** displays saved benchmark runs. A fresh installation can be empty. Check the split, assigned cases, review status and denominators before interpreting metrics. Missing values may require review. See [evaluation methodology](evaluation.md).

**Monitor** answers different questions. Select a trial in this tab, open the timeline and compare provider calls with retrieval and verification activity. See the [illustrated monitor guide](observability.md).
