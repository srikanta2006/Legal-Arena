# Moot Court practice

[User guide](user_guide.md) / Moot Court · [Move contract](api_reference.md#moot-court)

Choose a side and a level at registration. Both are fixed for that session. Prosecution opens. Defence first receives the opposing submission. Choose **Argue** when it is your turn. The judge applies the same scoring dimensions at all levels. The choice of assistance is excluded from judicial scoring inputs.

![One role and level with checkpointed turns](assets/diagrams/08-moot.svg)

## Guided

![Guided editor and coaching prompts](assets/screenshots/13-guided.png)

Start with the fact selector. Ask for a hint or research help. Read the proposed rule and identify a condition. Use the concrete fact to explain why that condition is met or remains uncertain. Write your own conclusion. Draft review is optional and transmits the draft to the configured model. The coach selects from bounded prompts and rules.

## Assisted

![Assisted editor and rule research](assets/screenshots/14-assisted.png)

This is the default. Request a relevant rule or inspect available passages. Develop the application and reply independently. Hints and draft review are unavailable. Both Guided and Assisted require one sentence per field, within 54 combined words. Cite using the selector. Without a supporting authority keep the point factual.

## Expert

![Expert brief and manual library](assets/screenshots/15-expert.png)

Use the manual library to find a case or statutory citation. Search is literal and unranked. No automated research, hints or review are available. Select one to eight facts and up to five evidence chunks. Write 20–3,500 characters in complete sentences, address the selected facts and put the conclusion last. Enter an optional single question ending in a question mark when a reply remains possible. Model checks still apply to accepted submissions.

## A practice exercise

In the watch dispute, distinguish the initial handover from later conduct. Ask yourself what the record actually establishes about consent. An application can point out that the lender handed over the watch. A narrower conclusion might state that the handover supports initial permission. This is an example of reasoning structure. The editor verifies the actual selected fact and rule independently.

When an opposing position exists, choose **challenge**, **qualify** or **concede**. Identify the premise you are answering. A qualification accepts a fact while disputing its reach. Look for a judicial clarification before pressing **Submit to court**. The last defence reply cannot add a new question.

## Resume and feedback

A committed move updates the SQLite checkpoint and revision. Help can also change the revision without consuming the turn. If another request has already advanced it, reload the saved version. A failed move is not an accepted argument. Do not repeatedly resubmit while a move is processing. The browser advances automated steps individually.

Refresh the same tab to restore a checkpoint. Keep your own notes separately if you intend to leave the editor. After the verdict, compare the lowest scoring dimension with the strongest point and identify one fact or authority that would improve your next reply. No score represents professional competence.
