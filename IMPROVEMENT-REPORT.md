# Improvement report: the AI wage premium in online job postings

| | |
|---|---|
| Study | The demand for AI skills in the labor market |
| Authors | Liudmila Alekseeva, José Azar, Mireia Giné, Sampsa Samila and Bledi Taska, 2021 (Labour Economics, vol. 71, 102002) |
| Version used | The authors' accepted manuscript of 5 May 2021, https://lirias.kuleuven.be/retrieve/0d1a16de-e2c3-4a25-9d68-6a14ecac338b (not the typeset article) |
| Census score before | 2 of 6: code not published |
| Census score after | 3 of 6: code written from the paper, tested on made-up files; mark "our code, never run on the authors' data" |
| Date | 28 December 2026 |
| Done by | Claude Opus 5.5, under the census project's improvement protocol |
| Cost | 4.77 dollars at API list prices: 2.54 for the searches, the code and its checks and 2.23 for the second check and this repository |

## 1. Summary
The authors published no code, and their data (Burning Glass job postings, now sold by Lightcast) cannot be shared. This repository adds code that follows the paper step by step. It goes from the vendor's posting and skill files to the wage premium of Table 3 and the yearly share of AI postings. The code was tested on made-up files with a known answer, and it has never run on the authors' data. So the paper's 11 percent is not reproduced here. What changes is that a holder of the data can now run the whole chain with one command.

## 2. What the authors published
The paper, and nothing else that was found. The paper has no data or code statement. The census searched the following on 1 and 2 December 2026: the European Corporate Governance Institute page of the article, the home pages of José Azar and Mireia Giné, and the IDEAS listing of the 2020 discussion paper. None links to code or data. On 28 December 2026 the following came back empty: GitHub (two searches, no repository), DataCite (three searches, which cover openICPSR, Harvard Dataverse, Zenodo, Mendeley Data, figshare and OSF), Crossref (no linked dataset or supplement) and Zenodo (three unrelated records). Two places refuse automated requests and were not read. These are the journal's page of the article (https://doi.org/10.1016/j.labeco.2021.102002), where a supplement or data statement could sit, and the Harvard Dataverse search. No result of the paper runs on public data. Figure 1 and Tables 1 to 7 use the postings, and the firm tables add Compustat, which is also licensed.

## 3. What was improved
`code/table_a1.py` reads the 71 AI skills of Table A1 (pages 45 and 46) from the paper's PDF, by word positions. The list is never typed into the code. The reader joins names that wrap onto a second line, drops the page number and stops if the numbering has a gap.

`code/sample.py` reads the posting and skill files in chunks. It flags a posting as an AI vacancy when one of its skills has a Table A1 name. It also sets the ten control flags of footnote 11 from a map of skills to groups. And it builds the posted salary.

`code/hdfe.py` estimates equation 7 (page 18) by least squares with the fixed effects absorbed. It drops cells with a single posting until none is left. Standard errors are clustered three ways, by CBSA, 6-digit SOC and 3-digit NAICS, as in the note of Table 3.

`code/run_all.py` runs the four columns of Table 3, each with its own fixed effects, and the AI share by year of equation 1 (Figure 1). Its outputs are `table3.tsv` (each coefficient with its standard error and exp(b)-1), `table3_n.tsv` (N, R-squared and the rows dropped), `sample_steps.tsv` and `ai_share_by_year.tsv`. Every open choice is a switch in `code/settings.json`, with its place in the paper.

`test/make_fake.py` writes made-up files in the vendor's layout. There is one posting file and one skill file a year, 2010 to July 2019, with blank employers, locations and salaries where the vendor leaves blanks. It is about 100 times smaller than the real data. The true AI effect is set to 0.15, which is not the paper's number. `test/run_tests.py` runs every check below.

## 4. How it was checked
The builder ran the checks below. A second agent then checked the build (last point).
- The fixed-effects estimator equals least squares with dummy variables on a small made-up file. Coefficient and clustered standard error agree to 1e-8.
- Dropping singletons goes on until none is left (a planted cascade).
- The Table A1 reader returns 71 names numbered without a gap, with no page number or ligature in a name.
- On made-up files three times the size of the reference set, the AI coefficient of columns 2, 3 and 4 lies within 0.03 of the true 0.15. The results are 0.146, 0.153 and 0.151 (standard errors 0.007 to 0.010).
- The AI share by year equals the generator's own count in every year.
- Four planted errors are each caught. Keeping internships gives 0.041. Joining skills on the date in place of the posting id stops the run. Matching AI names as substrings gives -0.179. Leaving the firm fixed effect out of column 3 gives 0.276.
- The reference run on the smaller made-up set gives 0.133 (standard error 0.009) for column 3. Five other seeds gave 0.138 to 0.169, with a mean of 0.152, so the estimator shows no bias.
- A run from a clean copy gave byte-identical outputs.
- Second check, by a new agent that had not built the code. It first wrote its own version of column 3 from the paper and the note written before any run, with another solver (least squares on the full set of dummies). On the reference made-up files it gave 0.133062 (standard error 0.009108, N 29,873), equal to the code's result to six digits. It reran all checks from a clean copy (13 of 13 pass, outputs byte-identical) and reran five other seeds (0.138 to 0.169). It planted two errors of its own. Postings joined to skills on the vendor's second id column gives -0.009, so the checks catch it. A market of SOC alone, without the CBSA, gives 0.152, so the checks do not catch it: in the made-up files the CBSA effect is small and unrelated to AI. It added two clear stops, for a missing PDF and for a column name that the delivered files lack. The numbers did not change.

## 5. What it does not do
It does not reproduce 0.107 or any other number of the paper. It has never seen a Burning Glass record. The map from skills to the ten control groups comes from the Appendix of Deming and Noray (2019) and is not rebuilt here, so a user must supply it. The column names of the vendor's files are not printed in the paper. They are set in the settings file and must be checked against the delivered files. Tables 2 and 4 to 7 and the appendix tables are not built (Tables 4 and 5 are the same regression on subsets). Nothing from Compustat is built.

## 6. Choices the paper does not state
Each choice has a default and a switch, and `out/choices.tsv` gives the place in the paper. The ones most likely to move the main number come first.
- Which salary is used. Default: the mean of the posted minimum and maximum, or the one present.
- How a firm is identified. Default: the employer name. Postings with no employer are left out of the columns with firm fixed effects.
- Salary bounds. Default: 10,000 to 350,000, from the range printed in Table 1.
- Singletons. Default: dropped, which fits the fall of N from column 2 to column 3.
- AI names. Default: an exact match. Table A1 prints "Vowpal" and "Wabbit" as two items (68 and 69). They are read as printed by default, and a switch joins them.
- The small-sample factor of the clustered standard errors. It affects only the standard errors.
- The job title of column 4. Default: the vendor's cleaned title.
- The paper reads log points as percent (0.107 as 11 percent). Both readings are reported.

## 7. How to get the data
- The paper: the accepted manuscript, from the KU Leuven repository (address above). It is not included. The code reads Table A1 from it.
- The job postings: Burning Glass Technologies, now Lightcast, sold under licence. The census project did not obtain them.
- The map from skills to the ten groups: a file `skill_groups.tsv` with two columns, `skill` and `group`, one row per skill name of the delivered skill file. The rules that sort skills into groups are in the Appendix of Deming and Noray (2019), "STEM Careers and the Changing Skill Requirements of Work" (NBER Working Paper 25065). Footnote 4 of the paper gives two of them: Software skills are those the vendor labels both "software" and "specialized", and Cognitive skills contain words such as "solving", "research", "decision" or "thinking". The group names must be those of `code/settings.json`. The map was not built here.
The repository holds no data.

## 8. How to run it
Python 3.11 with numpy 1.26, pandas 2.2 and PyMuPDF 1.27. From the folder `improved/`. Download the paper's PDF (address in section 7) and save it as `paper.pdf`. Put it, the folders `postings/` and `skills/` and the file `skill_groups.tsv` in one folder, then run:

    python3 code/run_all.py <inputs folder> --out out

The checks: `python3 test/run_tests.py <paper pdf>` (about one minute). The made-up files alone: `python3 test/make_fake.py <paper pdf> <folder>`.

## 9. Files
- `improved/code/`: the chain (`run_all.py`, `sample.py`, `hdfe.py`, `table_a1.py`) and `settings.json`.
- `improved/test/`: the made-up file generator and the checks.
- `improved/out/`: `checks.txt` and `choices.tsv`.
- `improved/log/frozen.txt`: the note written before any run. It names the main number, the match rule, the inputs, the choices and the tests that must fail.
