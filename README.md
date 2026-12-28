# Improvement of "The Demand for AI Skills in the Labor Market" (Alekseeva, Azar, Giné, Samila and Taska)

Labour Economics, vol. 71, 102002, 2021. The version used is the authors' accepted manuscript of 5 May 2021.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, for the AI wage premium of Table 3 (columns 1 to 4, equation 7) and the share of AI postings by year (equation 1).
**It holds code and no result.** The job postings belong to a data vendor, so the code has been run only on made-up files, and no result was
compared with the paper. **It has never run on the authors' data.**
Everything is in `improved/`. It holds none of the authors' materials and no data.

## Where to get the original materials

- **The paper**: the accepted manuscript at https://lirias.kuleuven.be/retrieve/0d1a16de-e2c3-4a25-9d68-6a14ecac338b (sha256
  360e3e7f1be2b6d669189d20ba488fc3349787820fd0b33ee1ac9d6282fda114); the article at https://doi.org/10.1016/j.labeco.2021.102002.
  The code reads the 71 AI skills of Table A1 (pages 45 and 46) from this PDF, so the code and the tests need it. Download it and save it as
  `paper.pdf`. Without it the code stops and says where to get it. No code and no data of the authors were found. Section 2 of the report
  lists the places searched.
- **The job postings**: Burning Glass Technologies, now Lightcast, sold under licence. The code needs the yearly posting files and skill files
  (one row per posting and skill). The paper does not print column names: set those of your delivery in `improved/code/settings.json`.
- **The map from skills to the ten control groups**: a file `skill_groups.tsv` (columns `skill` and `group`) built from the delivered skill
  names by the rules in the Appendix of Deming and Noray (2019), "STEM Careers and the Changing Skill Requirements of Work" (NBER Working
  Paper 25065). Section 7 of the report says more. It was not built here.

## Running

Python 3 with numpy, pandas and PyMuPDF. From `improved/`:

    python3 test/run_tests.py <path to paper.pdf>      # made-up files and planted errors, about two minutes

The command for a holder of the data is in `improved/README.md`.
