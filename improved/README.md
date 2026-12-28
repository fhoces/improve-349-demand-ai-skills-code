# Code for Table 3 and the AI share by year, written from the paper

The study is "The Demand for AI Skills in the Labor Market" (Alekseeva, Azar, Giné, Samila and Taska, Labour Economics, 2021). The code goes
from the vendor's posting and skill files to the four columns of Table 3 (equation 7) and the share of AI postings by year (equation 1).
**It has never been run on the authors' data. It has no result.** What was done and checked: [the report](../IMPROVEMENT-REPORT.md).

## The chain
1. `code/table_a1.py`: reads the 71 AI skills of Table A1 from the paper's PDF. The list is never typed in the code.
2. `code/sample.py`: flags a posting as AI when one of its skills has a Table A1 name, sets the ten control flags from the skill map, and
   builds the posted salary.
3. `code/hdfe.py`: least squares with the fixed effects absorbed, singletons dropped, errors clustered by CBSA, SOC and 3-digit NAICS.
4. `code/run_all.py`: runs all of it and writes `table3.tsv`, `table3_n.tsv`, `sample_steps.tsv` and `ai_share_by_year.tsv`.

`code/settings.json` holds every setting, with the column names of the vendor's files; `out/choices.tsv` gives each choice its place in the
paper. `log/frozen.txt` is the note written before any run.

## How to run it on the vendor's files

Put `paper.pdf`, the folders `postings/` and `skills/` and `skill_groups.tsv` in one folder, then:

    python3 code/run_all.py <that folder> --out <output folder>

Set the column names of your delivery in `code/settings.json` first. A name the files lack stops the run with a message.

## The tests, on made-up files

    python3 test/run_tests.py <path to paper.pdf>
    python3 test/make_fake.py <path to paper.pdf> <folder>     # the made-up files alone

The made-up files of the tests are written into a temporary folder and deleted. Their postings and wages are invented and say nothing about
the study. Their true AI effect is 0.15.
