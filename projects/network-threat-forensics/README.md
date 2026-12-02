<div align="center">

# Network Threat Forensics

### A SkillsBench task: reconstruct a multi-stage intrusion from a week of network logs

**DNS tunneling. C2 beaconing. Lateral movement. Data exfiltration.**

**MENADevs** · SkillsBench Tasks · December 2026

[Overview](#overview) · [The task](#1-the-task) · [The skills](#2-the-skills) · [Results](#3-results) · [Verification](#4-verification) · [Layout](#5-repository-layout)

</div>

---

<table align="center">
  <tr>
    <td align="center" width="220"><h1>9 / 9</h1><b>checks with skills</b><br><sub>recorded Claude Code run</sub></td>
    <td align="center" width="220"><h1>2 / 9</h1><b>checks without skills</b><br><sub>same model, same brief</sub></td>
    <td align="center" width="220"><h1>4</h1><b>attack stages</b><br><sub>hidden in normal traffic</sub></td>
    <td align="center" width="220"><h1>25.6k</h1><b>log records</b><br><sub>NetFlow and DNS, 7 days</sub></td>
  </tr>
</table>

## Overview

A company has had a security incident, and an AI agent takes the role of the incident responder. It receives a week of NetFlow records and DNS query logs from a 15-host internal network. It must find four stages of an attack hidden in ordinary traffic, attribute each to a host and an external server, put them on a timeline, and write a structured forensic report.

Each stage needs a different detection technique: entropy analysis for DNS tunneling, inter-arrival jitter for command-and-control (C2) beaconing, graph comparison for lateral movement, and robust statistics for exfiltration. Five skills are mounted with the task. They explain each technique and define the exact format of the report.

In the recorded runs, the same model with the same brief passed all 9 checks with the skills and 2 of 9 without them. Without skills the agent found three of the four stages, but it missed the DNS tunnel entirely, placed two stages at the wrong time, and reported its findings in a format of its own (see [Results](#3-results)).

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/incident-timeline-dark.svg">
  <img src="assets/incident-timeline-light.svg" width="860" alt="Incident timeline for host 10.0.1.7 from 1 to 7 March 2025. Baseline period 1 to 4 March, investigation period 5 to 7 March. DNS tunneling to example.net from 5 March 02:15, 627 high-entropy queries. C2 beaconing to 203.0.113.50 from 5 March 02:17, every 300 seconds, 838 times. Lateral movement to 3 internal hosts never contacted before, from 6 March 09:30. Data exfiltration to 198.51.100.77 on 7 March from 14:00, 516 MB in under 2 hours.">
</picture>
</p>

<p align="center"><b>Figure 1.</b> The intrusion planted in the data. All four stages come from one compromised host, 10.0.1.7. Computed from the task's own log files.</p>

---

## 1. The task

> *We had a security incident this week and I need you to investigate the network logs to figure out what happened.*
>
> From [`instruction.md`](network-threat-forensics/instruction.md)

### Inputs and output

| | File | Contents |
| --- | --- | --- |
| **Input** | `/root/netflow.csv` | 19,727 flow records from 1 to 7 March: endpoints, ports, protocol, bytes, packets, and duration |
| **Input** | `/root/dns_queries.csv` | 5,890 DNS queries over the same period |
| **Input** | `/root/investigation_config.json` | The internal subnet, the baseline period (1 to 4 March), the investigation period (5 to 7 March), and the detection thresholds |
| **Output** | `/root/forensic_report.json` | The compromised hosts, the C2 server, the exfiltration destination, one section per threat, and a four-event timeline |

**Environment:** Ubuntu 24.04 with Python 3, pandas, and NumPy, 1 CPU, 4 GB of memory, and a 900-second agent timeout. The task is rated hard, in the security-forensics category.

### What is hidden in the data

Fifteen internal hosts generate a week of ordinary web, DNS, and internal traffic. On 5 March, one of them, 10.0.1.7, is compromised:

| Stage | What was planted | How it is detected |
| --- | --- | --- |
| **DNS tunneling** | 627 queries to random 30-character subdomains of `example.net`, from 5 March 02:15 | The Shannon entropy of the subdomain label is above 3.5 bits per character |
| **C2 beaconing** | 838 connections to 203.0.113.50, every 300 ± 5 seconds, from 5 March 02:17 | The inter-arrival jitter (standard deviation divided by mean) is far below 0.1 |
| **Lateral movement** | Connections to 10.0.1.3, 10.0.1.11, and 10.0.1.14 from 6 March 09:30 | New internal edges that never appear in the baseline connection graph |
| **Data exfiltration** | 516 MB sent to 198.51.100.77 in under two hours on 7 March, 289 MB of it between 15:00 and 16:00 | The modified z-score (median absolute deviation, MAD) of hourly bytes against the host's baseline is 6,377 |

The data comes from a seeded generator, [`generate_data.py`](network-threat-forensics/environment/generate_data.py), so the scenario is fully reproducible.

### What the verifier checks

Nine checks cover the report structure, the compromised host, and the specific evidence for each stage: domain, entropy, and query count; interval, jitter, and connection count; new targets; peak hour, volume, and MAD score; and the order of the timeline. The score is the fraction of checks passed, so partial investigations earn partial credit.

## 2. The skills

The brief tells the agent to read the guides in `/root/skills/` before writing any code. They are also mounted at `/root/.claude/skills`.

| Skill | What it teaches | Report section it defines |
| --- | --- | --- |
| [`netflow-analysis`](network-threat-forensics/environment/skills/netflow-analysis/SKILL.md) | Loading flows, separating internal and external traffic, hourly aggregation, and splitting the baseline from the investigation period | |
| [`entropy-analysis`](network-threat-forensics/environment/skills/entropy-analysis/SKILL.md) | Shannon entropy of subdomain labels, with reference values and a 3.5-bit threshold | `dns_tunneling` |
| [`beaconing-detection`](network-threat-forensics/environment/skills/beaconing-detection/SKILL.md) | Inter-arrival intervals and the jitter coefficient, with typical ranges for C2, keepalives, polling, and human browsing | `c2_beaconing` |
| [`graph-forensics`](network-threat-forensics/environment/skills/graph-forensics/SKILL.md) | Building the baseline graph of internal connections and finding new directed edges | `lateral_movement` |
| [`anomaly-detection`](network-threat-forensics/environment/skills/anomaly-detection/SKILL.md) | MAD-based modified z-scores per host and per hour, and finding the destination for the peak hour | `exfiltration` |

Each guide is a general method that applies to any network, not an answer key, and each ends with the exact field names its section of the report must use.

## 3. Results

Three runs were recorded with [Harbor](https://github.com/harbor-framework/harbor), the evaluation framework SkillsBench uses. The two agent runs used the same model, the same agent version, and the same brief. The only difference was whether the skill guides were present.

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/check-matrix-dark.svg">
  <img src="assets/check-matrix-light.svg" width="860" alt="Pass/fail for the 9 verifier checks. Reference solution 9 of 9 and with skills 9 of 9, score 1.00. Without skills 2 of 9, score 0.22: it passed the report-structure and compromised-host checks and failed all seven threat-finding checks.">
</picture>
</p>

<p align="center"><b>Figure 2.</b> Verifier results for the three recorded runs. The score is the fraction of checks passed.</p>

| Run | Agent | Skills | Checks | Score | Agent time | Recorded run |
| --- | --- | --- | :-: | :-: | :-: | --- |
| Reference solution | `oracle` | not applicable | 9 / 9 | **1.00** | 2 s | [View run](network-threat-forensics/jobs/2026-04-06__14-47-55/) |
| With skills | Claude Code 2.1.92 · Claude Sonnet 4 | read all five guides, invoked four | 9 / 9 | **1.00** | 215 s | [View run](network-threat-forensics/jobs/2026-04-06__14-32-54/) |
| Without skills | Claude Code 2.1.92 · Claude Sonnet 4 | none: `/root/skills/` held no guides | 2 / 9 | **0.22** | 97 s | [View run](network-threat-forensics/jobs/2026-04-06__14-39-13/) |

### What made the difference

Without skills, the agent identified the right host and found three of the four stages. The checks failed for two reasons: method and format.

| Stage | Without skills | Reference |
| --- | --- | --- |
| DNS tunneling | **Not detected.** It reported that no domains had suspicious entropy | `example.net` from 10.0.1.7: 627 queries, mean entropy 3.65, from 5 March 02:15 |
| C2 beaconing | Correct: 203.0.113.50, 838 connections, a 299.8-second interval, jitter 0.0098 | The same values, under the field names the skill defines |
| Lateral movement | Correct targets, but dated 5 March 00:00, the start of the investigation window | First seen 6 March 09:30 |
| Exfiltration | Correct destination, but measured per day (516 MB, 50 times the baseline), with no peak hour or MAD score | Peak hour 7 March 15:00: 289 MB, MAD z-score 6,377, baseline median 156,370 bytes per hour |
| Timeline | Three of the four events, two of them at the wrong time | Four events in chronological order |

**With skills, the agent read all five guides first,** applied each method, and reported every stage in the required format. It passed all nine checks.

The difference is partly method and partly format. The brief tells the agent that the skills define the report's field names, so without them it had to invent its own. But format alone does not explain the result: without the methods, the agent also missed the DNS tunnel and mis-timed two stages. A responder working from that report would have missed the first sign of the breach.

> [!NOTE]
> Each configuration was run once, on 6 April 2026, with Claude Sonnet 4, which has since been retired. The brief in the recorded runs differs from the current [`instruction.md`](network-threat-forensics/instruction.md) by one punctuation mark.

## 4. Verification

The task was re-run with Harbor on 2 December 2026, in a clean container built from its own Dockerfile. The reference solution must earn the full score, and the no-op agent, which changes nothing, must earn zero.

| Check | Result | |
| --- | --- | :-: |
| `oracle` (reference solution) | 9 / 9 checks, score 1.00 | ✅ |
| `nop` (does nothing) | 0 / 9 checks, score 0.00 | ✅ |
| Data reproducibility | `generate_data.py` regenerates both log files with identical content, all 19,727 flows and 5,890 queries (the committed copies use Unix line endings) | ✅ |

<details>
<summary><b>Reproduce</b></summary>

```bash
# Reference solution and no-op baseline
harbor run -p network-threat-forensics -a oracle
harbor run -p network-threat-forensics -a nop

# Agent run with skills (needs ANTHROPIC_API_KEY)
harbor run -p network-threat-forensics -a claude-code -m anthropic/claude-sonnet-5-5

# Regenerate the dataset
cd network-threat-forensics/environment && python3 generate_data.py
```

To run the without-skills condition, build the environment without the `skills/` directory.

</details>

## 5. Repository layout

```
network-threat-forensics/
├── network-threat-forensics/
│   ├── instruction.md                 Brief given to the agent
│   ├── task.toml                      Metadata, timeouts, resources
│   ├── environment/
│   │   ├── Dockerfile                 Ubuntu 24.04, Python 3, pandas, NumPy
│   │   ├── netflow.csv                19,727 flow records
│   │   ├── dns_queries.csv            5,890 DNS queries
│   │   ├── investigation_config.json  Subnet, periods, detection thresholds
│   │   ├── generate_data.py           Seeded generator for both log files
│   │   └── skills/                    5 detection guides
│   ├── solution/solve.sh              Reference investigation
│   ├── tests/                         Verifier: 9 checks and proportional scoring
│   └── jobs/                          Recorded Harbor runs with logs and agent trajectories
└── assets/                            Figures for this page (light and dark)
```

The task follows the standard SkillsBench layout and runs with `harbor run -p network-threat-forensics`.

---

<div align="center">

**MENADevs** · [hello@menadevs.io](mailto:hello@menadevs.io) · [www.menadevs.io](https://www.menadevs.io/)

</div>
