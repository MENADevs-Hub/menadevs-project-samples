<div align="center">

# SMILE Dataset

### Sample coding tasks: real-world requests paired with complete reference responses

**Five languages. Three kinds of coding work. Everyday domains.**

**MENADevs** · Datasets · December 2026

[Overview](#overview) · [Record format](#1-record-format) · [The tasks](#2-the-tasks) · [Coverage](#3-what-the-sample-covers) · [Working with the data](#4-working-with-the-data) · [Contents](#5-folder-contents)

</div>

---

<table align="center">
  <tr>
    <td align="center" width="220"><h1>5</h1><b>tasks</b><br><sub>one per language</sub></td>
    <td align="center" width="220"><h1>5</h1><b>languages</b><br><sub>C, C++, C#, Go, JavaScript</sub></td>
    <td align="center" width="220"><h1>3</h1><b>task types</b><br><sub>generate, explain, debug</sub></td>
    <td align="center" width="220"><h1>867</h1><b>lines of code</b><br><sub>across the five responses</sub></td>
  </tr>
</table>

## Overview

SMILE is a dataset of coding tasks. Each record pairs a request, written the way a real user would ask it, with a complete reference response. This folder holds a sample of five records in the original Excel workbook.

The requests come from everyday domains such as running a bakery, building a game, tracking health, and budgeting a trip. They ask for three different kinds of work: writing a program from a plain-language specification, explaining and documenting existing code, and fixing a program that does not compile. Each response is a full deliverable, not a fragment: a complete program, a commented file with an explanation, or a corrected file with every fix marked.

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/tasks-dark.svg">
  <img src="assets/tasks-light.svg" width="860" alt="The five sample tasks. 1: Finance, C, generate, prompt 79 words, response 68 lines of code. 2: Games, C++, generate, 164 words, 95 lines. 3: Finance, C#, explain, 499 words, 129 lines. 4: Health, Go, debug, 531 words, 218 lines. 5: Tourism, JavaScript, generate, 185 words, 357 lines. Total 1,458 words and 867 lines of code.">
</picture>
</p>

<p align="center"><b>Figure 1.</b> The five tasks at a glance. Prompt length is counted in words, and response size in lines of code inside the response's code blocks.</p>

---

## 1. Record format

Each record is one row of the `Smile` sheet:

| Column | Contents | Example |
| --- | --- | --- |
| `SN` | Serial number | `1` |
| `Category` | The real-world domain of the request | `finance`, `games`, `health`, `tourism` |
| `Language` | The programming language of the task | `c`, `c++`, `csharp`, `go`, `javascript` |
| `Prompt` | The user's request in Markdown. When the task involves existing code, the prompt includes it in a fenced code block | *"Someone asks me to calculate the profitability for his bakery…"* |
| `Response` | The reference response in Markdown: fenced code, with prose where the task asks for an explanation | A complete C program |

## 2. The tasks

### 1 · Finance · C · Generate

**Request:** a profitability calculator for a bakery. The user enters raw-material, wage, and operating costs, fixed costs, and total revenue, and the program applies *profitability = revenue − (production costs + fixed costs)*.

**Response:** a 68-line C console program that collects the ten inputs, totals production and fixed costs, prints the breakdown, and reports whether the bakery is profitable, at a loss, or breaking even.

### 2 · Games · C++ · Generate

**Request:** a two-player stone-picking game. Ten stones lie in a line with hidden values, and only the two stones at each end are shown. Players take turns picking from either end, and the odd total rules out a draw. The user can enter a custom list of stones, which must be checked against these rules.

**Response:** a 95-line C++ console game that shows the board with hidden values masked, runs five rounds of alternating turns, accepts a custom list checked for length and an odd total, and announces the winner.

### 3 · Finance · C# · Explain

**Request:** an existing C# program that joins orders, customers, and products with LINQ and prints a report, including each customer's order count for the last month. The user wants the LINQ query explained and the code commented.

**Response:** the same program with 43 explanatory comments added and its logic unchanged, followed by a step-by-step explanation of the query: the two joins, the grouping by customer, the projection of order details, and the last-month count.

### 4 · Health · Go · Debug

**Request:** a command-line health tracker (weight, blood pressure, and steps, stored as JSON) that fails to compile. The user wants it fixed, with a comment at each fix.

**Response:** the corrected 218-line program with five fixes, each marked by a `Bug#` comment. The fixes cover an out-of-range argument access, a missing closing brace, arithmetic on a string instead of parsing a number, a division that mixes float and integer types, and a reference to a field that does not exist.

### 5 · Tourism · JavaScript · Generate

**Request:** a responsive web app for travellers to record expenses by category, amount, currency, and date. It should include spending summaries, a pie chart by category, a line chart of daily spending, PDF and CSV export, and persistence in `localStorage`.

**Response:** a 357-line single-page app in one HTML file. It has an expense form with currency conversion, an expense table, a category pie chart and a daily-spending line chart built with Chart.js, CSV and PDF export (jsPDF), and storage in `localStorage`.

## 3. What the sample covers

| Task type | Tasks | What it exercises |
| --- | --- | --- |
| **Generate** | 1, 2, 5 | Turning a plain-language specification into a complete program: input handling, business formulas, game rules, input validation, charts, file export, and client-side storage |
| **Explain** | 3 | Reading someone else's code, explaining a LINQ query step by step, and documenting the code without changing its behaviour |
| **Debug** | 4 | Finding compile-time and runtime errors in a provided program, fixing them, and marking each fix where it was made |

The five tasks span C and C++, C# and Go, and JavaScript for the web, and cover both console programs and a browser application.

## 4. Working with the data

The workbook loads directly with pandas:

```python
import pandas as pd

df = pd.read_excel("SMILE Dataset - Sample TasksAug.xlsx", sheet_name="Smile").dropna(how="all")

for task in df.itertuples():
    print(task.SN, task.Category, task.Language, len(task.Prompt.split()), "prompt words")
```

`dropna(how="all")` skips the formatted but empty rows below the five records. Prompts and responses are Markdown strings, so the code can be taken from their fenced blocks.

## 5. Folder contents

| File | What it is |
| --- | --- |
| [`SMILE Dataset - Sample TasksAug.xlsx`](SMILE%20Dataset%20-%20Sample%20TasksAug.xlsx) | The source workbook, unmodified: one sheet, `Smile`, with the five records in rows 2 to 6 |
| `assets/` | Figure for this page (light and dark) |

---

<div align="center">

**MENADevs** · [hello@menadevs.io](mailto:hello@menadevs.io) · [www.menadevs.io](https://www.menadevs.io/)

</div>
