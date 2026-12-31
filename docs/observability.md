# Reading the System Monitor

[User guide](user_guide.md) / Monitor · [Configuration, event fields, API and local results](phase21.md)

Open **Monitor** from the workspace. Select an authorized trial in this tab. Operators with a separately configured credential can inspect aggregate information. Operator access is disabled by default. Never include a credential in a URL or screenshot.

![Operational events and authorized readers](assets/diagrams/10-monitor.svg)

## Overview

![Monitor of recorded local activity](assets/screenshots/17-monitor.png)

Filter by period, mode, level, provider, model, status or campaign. Record the current sample size. Active slots count this server's current admissions. Unfinished includes paused or interrupted sessions. An abstention is a completed assessment. A dash indicates unavailable data.

## Execution timeline

![Llama 3 trial history and event durations](assets/screenshots/18-timeline.png)

Select a trial row. Compare the six advocate turns, three judicial assessments and final verdict. Scroll through model, retrieval and verification events. The parent duration already includes its child operations. Summing all rows double counts work.

## Agents, models and retrieval

![Agent performance cards](assets/screenshots/19-agents.png)

Use **Agents** to compare workload and **Models & retrieval** to inspect provider latency, reported usage and search volume. A count of 36 authority selections across six searches can include the same authority several times. Chunks can exceed authority counts after context expansion. Token totals are partial whenever fewer calls report usage than were measured.

## Reliability

![Operational reliability and error counts](assets/screenshots/20-reliability.png)

Inspect failed evidence checks, rejections and transport retries separately. A transport retry repeats a provider call. A correction asks for a changed draft. One failure can generate several events. Read the trial status before judging whether recovery succeeded. Missing telemetry can reflect queue saturation, truncation or retention. Use the [operations reference](phase21.md) for the 25,000-event read window, flush interval and retention policy.
