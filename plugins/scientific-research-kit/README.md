# Scientific Research Kit

From a research idea to a submitted paper in eight stages, for pharmacy and medical-science researchers, inside Claude Code.
Programs check what can be checked. The researcher decides the rest. ([بالعربي](README.ar.md))

| Stage | You leave with | What the program proves |
|---|---|---|
| 1 Define | one page about the study | no key line is empty |
| 2 Question | one question, the nearest papers, a novelty percentage | three searches in two databases, five papers compared, the percentage counted from them |
| 3 Design | hypothesis, groups, sample size | the sample size is calculated right |
| 4 Assays | what to measure and its cost | each assay has a question and fits the budget |
| 5 Evidence | papers and cards with exact quotes | the quote is in the paper, not cut, not second-hand |
| 6 Results | cleaned data, tests, figures | the plan was locked first; the numbers come out the same again |
| 7 Writing | a cited, reviewed draft | numbers have evidence, references exist, no seven words in a row from the collected papers |
| 8 Submission | letter, checklist, AI statement, ten hard questions | nothing is left empty |

Add-ons: prediction from a table, and pictures.

## Install

You need Claude Code with a paid plan, and Python 3.9 or newer. Tested on Windows; written for Mac and Linux too, not tried there yet.

1. Python: download it from python.org. On Windows tick **Add Python to PATH** in the first window. Then open a terminal and type `python --version`. It must show a number. On a Mac, if only `python3` answers, ask Claude to make `python` point to it.
2. In the terminal, one line at a time:

```
claude plugin marketplace add khalidelkhamisy1/kits-marketplace
```

```
claude plugin install scientific-research-kit@kits
```

3. Open a new Claude Code session and type `/research`. It asks for a name and makes the project folder.
4. Open a session in that folder and type `/research` again.

To check the installation, ask Claude in a session: "run tests/run_all.py of the scientific research kit". It ends with "all passed".

Extra programs, only when a stage asks and you say yes: scipy, numpy, matplotlib (stage 6); pymupdf, markitdown, Tesseract (PDF and scanned papers); pandoc (Word file); scikit-learn, torch (add-ons).

## Models

One place: `.claude/settings.json` in your project. Main and hard readings: Opus 4.8. Citations: Sonnet 5.5. Copying quotes: Haiku 5.5. Everyday effort is medium; the second readings run on high. If your plan does not offer one of them, change its name there.

## What it cannot do

- Prove that an idea is new. The novelty percentage is the distance from the nearest paper that was found, not from papers nobody found.
- Promise that a quote means what you think. A second model reads around it, and models miss things. You read the abstract, the conclusion and every sentence with a number yourself; the paper does not close without that.
- Replace a statistician for repeated measures, clusters, survival or dose-response curves.
- Prove to a model's safeguards who you are. Ordinary biology work is sometimes stopped. The kit logs the step, keeps your files, and you choose how to go on.
- Compare your text with the whole web. It compares with the papers you collected.

Your search words and paper numbers go to PubMed, Europe PMC, Crossref and doi.org. What you type and the files Claude reads go to Anthropic. Do not put patients' names in a project.

Writing, citations and review are **Smart Writer by Dr Mohamed Salah** (MIT). Method notes follow Dr Mahmoud's course. Details: `third_party/README.md`.

## A request

This kit exists because of Abeer. The maker writes:

> لو الكيت دي نفعتك، ادعي بالرحمة لعبير ابراهيم حسن المحضر.
> لولا مرضها ووفاتها ما كنتش هكمّل في شغل البحث العلمي ده، ولا كان هيبقى فيه كيت.

It is shown once, in the first session after installing.
