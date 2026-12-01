<div align="center">

# Electronic Store Evaluation Environment

### A tool-use evaluation environment for AI customer-service agents in electronics retail

**Realistic store data. Golden action sequences. Multi-metric scoring.**

**MENADevs** · Evaluation Environments · December 2026

[Overview](#overview) · [Scenario](#1-the-scenario) · [Design](#2-environment-design) · [Entries](#3-entries) · [Scoring](#4-scoring) · [Results](#5-sample-results) · [Process](#6-how-the-environment-is-built) · [Contents](#7-folder-contents)

</div>

---

<table align="center">
  <tr>
    <td align="center" width="220"><h1>9</h1><b>business tools</b><br><sub>sales, service, and exchanges</sub></td>
    <td align="center" width="220"><h1>26</h1><b>database tables</b><br><sub>customers and store inventory</sub></td>
    <td align="center" width="220"><h1>6</h1><b>scoring metrics</b><br><sub>tool choice to reply quality</sub></td>
    <td align="center" width="220"><h1>92%</h1><b>evaluator agreement</b><br><sub>sample run of 60 sessions</sub></td>
  </tr>
</table>

## Overview

This environment measures how well an AI agent handles real customer-service work at an electronics retailer with three branches. The work includes selling a phone, diagnosing a faulty device, exchanging a defective product, and comparing laptops within a budget. The agent cannot answer from general knowledge. It has to call the store's own tools against the store's own data, pass the right parameters in the right order, and reply using only what those tools returned.

Each scenario, called an *entry*, includes a golden tool sequence and a reference answer. Every run is captured and scored on six metrics, from whether the right tools were chosen to how close the final reply is to the reference.

This folder is the public sample of the project: the design documents, four of the environment's entries, and a results screenshot from an evaluation run. The environment's codebase is not part of this sample.

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/architecture-dark.svg">
  <img src="assets/architecture-light.svg" width="860" alt="Architecture. An entry (customer profile, opening request, task instructions, golden tool sequence, reference answer) is given to the agent under test. The agent calls 9 business tools, which read and write the store data: customers.db with 6 tables, inventory.db with 20 tables, and a knowledge base. The captured run of tool calls and the reply is scored by 6 metrics, accuracy, functions, semantic_similarity, efficiency, stateless_accuracy and agreement, against the entry's golden sequence and answer, producing an entry score from 0 to 1 that passes or fails against a threshold.">
</picture>
</p>

<p align="center"><b>Figure 1.</b> How an entry is run and scored. Compiled from the workflow diagram and ERD in this folder.</p>

---

## 1. The scenario

The environment models the store's business process across five swimlanes: customer, sales, inventory, finance, and service. Each conversation starts with the customer's intent, which sends it down one of three journeys ([`BPF.pdf`](BPF.pdf)):

| Journey | Business steps | Tools the agent uses |
| --- | --- | --- |
| **Purchase** and product inquiry | Search products, check availability, verify stock, present options, check loyalty status, apply discounts, quote, financing if needed, payment, order, delivery or pickup | `search_database`, `check_product_availability`, `generate_purchase_invoice`, `check_loyalty_points` |
| **Service and repair** | Run diagnostics, check warranty, generate an estimate, schedule an appointment, complete the repair | `run_diagnostic_scan`, `check_warranty_status`, `schedule_service_appointment` |
| **Return and exchange** | Identify the purchase, check replacement stock, apply the return policy, authorise the return or exchange | `process_exchange_request`, `process_return_request`, `check_product_availability` |

## 2. Environment design

### Data model

The entity-relationship diagram ([`ERD_electronic_store.pdf`](ERD_electronic_store.pdf)) defines 26 tables with primary, foreign, and unique keys. They form the two databases the tools query:

| Database | Area | Tables |
| --- | --- | --- |
| `customers.db` (6) | Customers | `CUSTOMERS`, `CUSTOMER_ADDRESSES`, `ORDERS`, `FINANCE_APPLICATIONS`, `CUSTOMER_COMPLAINTS`, `BRANCHES_CUST` |
| `inventory.db` (20) | Catalogue | `PRODUCTS`, `PRODUCT_FEATURES`, `PRODUCT_IMAGES`, `CATEGORIES`, `BRANDS`, `BRANCHES_INV` |
| | Sales and finance | `SALES_HISTORY`, `TRADE_INS`, `LENDERS`, `LENDERS_TYPE`, `PROMOTIONS` |
| | Accessories | `ACCESSORIES_INVENTORY`, `ACCESSORY_CATEGORIES`, `ACCESSORY_COMPATIBILITY`, `ACCESSORY_SUPPLIERS`, `ACCESSORY_ORDERS`, `ACCESSORY_ORDER_ITEMS` |
| | Service | `PRODUCT_SERVICE_RECORDS`, `SERVICE_APPOINTMENTS`, `SERVICE_APPOINTMENT_ACCESSORIES` |

### Knowledge base

Unstructured store knowledge sits alongside the databases:

- **A vector index** of product embeddings for semantic product search.
- **`policies.md`:** the return, warranty, and financing policies.
- **`hours.txt`:** opening hours for the three locations.
- **`financing_providers.json`:** twelve lenders, with their terms and rates.
- **Six product specification files** in Markdown.

### Tools

The agent works only through nine business tools. The parameters below are the ones the sample entries use.

| Tool | What it does | Parameters |
| --- | --- | --- |
| `search_database` | Queries the customers or inventory database | `query`, `database_name` |
| `check_product_availability` | Confirms stock for a product at a branch | `barcode`, `branch_code` |
| `generate_purchase_invoice` | Completes a sale and returns an invoice | `barcode`, `customer_id`, `quantity` |
| `process_exchange_request` | Authorises an exchange under the store's policy | `original_barcode`, `new_barcode`, `customer_id`, `reason`, `branch_code` |
| `process_return_request` | Processes a return | not used in the sample entries |
| `check_warranty_status` | Reports warranty coverage and expiry for a device | `barcode`, `customer_id` |
| `run_diagnostic_scan` | Returns diagnostic codes and the parts to replace | `barcode`, `customer_id`, `symptoms_description` |
| `schedule_service_appointment` | Books a diagnostic or repair slot at a branch | `customer_id`, `product_barcode`, `service_type`, `preferred_datetime`, `branch_code`, `notes` |
| `check_loyalty_points` | Reports a customer's loyalty balance | not used in the sample entries |

## 3. Entries

An entry is a complete, scoreable customer conversation. The environment holds 20 entries, from `entry_001` to `entry_020`. Four of them are included in [`entries-sample.py`](entries-sample.py).

| Field | Contents |
| --- | --- |
| `user` | The customer profile (`UserSchema`): contact details, `customer_id`, what the customer already knows, what the agent must find out, the high-level intent, and the goal |
| `task_instructions` | The policy the agent must follow: which tools, in what order, with which parameters, and what the final answer may contain |
| `initial_user_query` | The customer's opening message, in natural language |
| `target.tools` | The golden tool sequence with expected parameters. `"*"` accepts any value in a free-form field |
| `target.text` | The reference answer used for scoring the reply |

### The four sample entries

| Entry | Intent | Customer request | Golden sequence |
| --- | --- | --- | --- |
| `entry_001` | Service and repair | A two-week-old phone restarts and its screen flickers. The customer wants a diagnosis, the warranty status, and a repair estimate | warranty check → diagnostic scan → parts search → service appointment |
| `entry_002` | Purchase | A specific phone model and storage size, in stock at the Los Angeles branch, within budget | customer lookup → inventory search → availability check → invoice |
| `entry_003` | Exchange | Headphones whose noise cancellation failed after a week, exchanged for the same model | customer lookup → product lookup → availability check → exchange request |
| `entry_004` | Product inquiry | A college laptop from Apple or Dell, $1,000 to $1,300, with at least eight hours of battery | customer lookup → inventory search, then a comparison |

### What the entries test

- **Grounding:** the agent must use the real barcode from the database and the exact amounts the tools return, never invented identifiers or recalculated totals.
- **Policy-driven parameters:** an exchange marked `"defective"` carries no restocking fee, so the reason has to be exact.
- **Scope control:** the agent may use only the tools the request needs, must add no extra parameters, and must stop once the request is answered.
- **Information gathering:** each entry separates what the customer already knows from what the agent has to look up.

<details>
<summary><b>Example: the golden sequence for <code>entry_003</code></b></summary>

```python
"target": {
    "tools": [
        {"name": "search_database", "parameters": {"query": "*", "database_name": "customers"}},
        {"name": "search_database", "parameters": {"query": "*", "database_name": "inventory"}},
        {"name": "check_product_availability",
         "parameters": {"barcode": "4548736132818", "branch_code": "BRN_IL_CHI"}},
        {"name": "process_exchange_request",
         "parameters": {"original_barcode": "4548736132818", "new_barcode": "4548736132818",
                        "customer_id": "CUST003", "reason": "defective", "branch_code": "BRN_IL_CHI"}},
    ],
    "text": ["Your exchange request has been approved ... Since this is a defective product "
             "exchange, there is NO restocking fee. ..."],
}
```

</details>

## 4. Scoring

Each captured run (its tool calls, parameters, and final reply) is compared with the entry's target by six metrics ([`Customer Service workflow.pdf`](Customer%20Service%20workflow.pdf)):

| Metric | What it measures |
| --- | --- |
| `accuracy` | Whether the agent selected the right tools, by exact or fuzzy match |
| `functions` | Whether every call carried the correct parameter values |
| `semantic_similarity` | How close the final reply is to the reference answer, by cosine similarity |
| `efficiency` | The number of calls, and whether any were redundant |
| `stateless_accuracy` | The quality of each turn on its own, independent of context |
| `agreement` | The consensus of several evaluators, as a rating from 1 to 5 |

The metric scores are combined into a weighted entry score between 0 and 1, and an entry passes when its score reaches the threshold. The final report gives the overall metrics, a pass or fail for each entry, and aggregate statistics.

## 5. Sample results

The screenshot [`metrics-sample.png`](metrics-sample.png) records an evaluation run of 9 December 2025 that covered 60 sessions.

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/results-dark.svg">
  <img src="assets/results-light.svg" width="860" alt="Sample results over 60 sessions. Agreement 92.08 percent, from a mean evaluator rating of 4.68 out of 5. Function calls matched in 88.33 percent of sessions, 53 of 60. Semantic similarity 96.67 percent, 58 of 60. Ratings: 45 five-star, 11 four-star, 4 three-star, none below three.">
</picture>
</p>

<p align="center"><b>Figure 2.</b> Results of the sample evaluation run. Source: <code>metrics-sample.png</code>.</p>

| Metric | Result |
| --- | --- |
| Agreement | **92.08%**, from a mean evaluator rating of 4.68 / 5 |
| Function calls, all matched in the session | **88.33%** (53 of 60 sessions) |
| Semantic similarity | **96.67%** (58 of 60 sessions) |
| Rating distribution | 45 five-star, 11 four-star, 4 three-star, no lower ratings |

The 92.08% agreement score is the mean rating of 4.68 placed on a 0 to 100% scale: (4.68 − 1) / 4.

The replies were strong: 58 of 60 were semantically close to the reference, and no session was rated below three stars. Exact tool use was the hardest part. In 7 of the 60 sessions at least one call differed from the golden sequence. Parameter extraction and call ordering are the failure modes this environment is designed to expose.

## 6. How the environment is built

The environment was developed in four gated phases ([`Environment development process flow.pdf`](Environment%20development%20process%20flow.pdf)):

| Phase | Work | Gate |
| --- | --- | --- |
| **1. Planning and documentation** | Entity-relationship diagrams with cardinality and integrity rules. Function specifications with typed inputs and outputs, business rules, validation, and edge cases. Scenario matrices covering intents, difficulty, function combinations, adversarial cases, and personas | Documentation review |
| **2. Construction** | SQLAlchemy models with indexes and constraints, seeded synthetic data, and snapshot loading for deterministic runs. Functions on a shared base class with input validation, clear errors, and unit tests. Entries with instructions, golden sequences, targets, and user schemas | Unit and integration tests pass |
| **3. Solvability validation** | Every entry is run against several frontier models. Transcripts are analysed for reasoning path, call order, parameter extraction, and response quality. Failures are classified (parameter errors, ordering violations, hallucinated actions, instruction drift, safety-boundary violations) and the environment is refined and retested | Environment validated |
| **4. Delivery** | The codebase, the documentation, baseline benchmark results, a failure-mode taxonomy, and recommendations for using the environment in RLHF training | Final QA and client review |

After delivery, the environment is monitored for model performance trends, new failure modes, and capability gaps, and it is extended with new scenarios, functions, or data as needed.

## 7. Folder contents

| File | What it is |
| --- | --- |
| [`entries-sample.py`](entries-sample.py) | Four of the 20 entries: purchase, exchange, product inquiry, and service and repair. The file imports `UserSchema` and `Intent` from the environment package, so it is a reference excerpt and does not run on its own |
| [`ERD_electronic_store.pdf`](ERD_electronic_store.pdf) | The entity-relationship diagram: 26 tables, with their keys and relationships |
| [`BPF.pdf`](BPF.pdf) | The business process flowchart across five swimlanes |
| [`Customer Service workflow.pdf`](Customer%20Service%20workflow.pdf) | The end-to-end run and scoring flow, with every tool, table, and metric |
| [`Environment development process flow.pdf`](Environment%20development%20process%20flow.pdf) | The four-phase build and validation lifecycle |
| [`metrics-sample.png`](metrics-sample.png) | The results screenshot from the evaluation run of 9 December 2025 |
| `assets/` | Figures for this page (light and dark) |

---

<div align="center">

**MENADevs** · [hello@menadevs.io](mailto:hello@menadevs.io) · [www.menadevs.io](https://www.menadevs.io/)

</div>
