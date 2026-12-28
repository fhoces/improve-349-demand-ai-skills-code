"""All checks of the build. Writes out/checks.txt (each check, its pair of numbers, passed or failed).

    python3 test/run_tests.py <paper pdf> [--out <folder>]

1. The fixed-effects solver equals OLS with dummy variables (coefficient and one-way clustered standard error).
2. The Table A1 reader on the paper's PDF.
3. The whole chain on made-up files with a known AI effect (not the paper's number): every column with firm fixed effects within the band.
4. The AI share by year equals the generator's own count.
5. Four planted errors, each must leave the band or stop the run.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "code"))
from hdfe import codes, drop_singletons, fit  # noqa: E402
from table_a1 import read_table_a1  # noqa: E402

BAND = 0.03
lines, failures = [], 0


def check(name, ok, detail):
    global failures
    failures += 0 if ok else 1
    lines.append(f"{'PASS' if ok else 'FAIL'}\t{name}\t{detail}")
    print(lines[-1])


def solver_vs_dummies():
    rng = np.random.default_rng(7)
    n = 3000
    a, b, c = rng.integers(0, 40, n), rng.integers(0, 25, n), rng.integers(0, 12, n)
    X = np.column_stack([rng.random(n) < 0.2, rng.normal(size=n)]).astype(float)
    y = 0.3 * X[:, 0] - 0.2 * X[:, 1] + rng.normal(size=40)[a] + rng.normal(size=25)[b] + rng.normal(size=n)
    r = fit(y, X, [a, b], [c], tol=1e-13)
    D = np.column_stack([X, np.eye(40)[a], np.eye(25)[b][:, 1:]])
    beta = np.linalg.lstsq(D, y, rcond=None)[0]
    e = y - D @ beta
    inv = np.linalg.pinv(D.T @ D)
    S = np.zeros((12, D.shape[1]))
    np.add.at(S, c, D * e[:, None])
    V = inv @ (S.T @ S) @ inv * 12 / 11 * (n - 1) / (n - 2)
    check("solver = dummy OLS, coefficient", abs(r["b"][0] - beta[0]) < 1e-8, f"{r['b'][0]:.10f} vs {beta[0]:.10f}")
    check("solver = dummy OLS, clustered se", abs(r["se"][0] - np.sqrt(V[0, 0])) < 1e-8, f"{r['se'][0]:.10f} vs {np.sqrt(V[0, 0]):.10f}")


def singletons():
    # firm 9 has one row; dropping it leaves market "m3" with one row, which must go in a second pass
    firm = codes(np.array(["a", "a", "b", "b", "9", "c", "c"]))
    market = codes(np.array(["m1", "m1", "m2", "m2", "m3", "m3", "m4"]))
    keep = drop_singletons([firm, market])
    check("singletons dropped until none is left", keep.tolist() == [True] * 4 + [False] * 3, str(keep.astype(int).tolist()))


def table_a1(pdf):
    names = read_table_a1(pdf)
    check("Table A1: items read, numbered 1..N without gap", len(names) == 71, f"{len(names)} vs 71 printed")
    check("Table A1: no page number or ligature in a name", all(not n.split()[-1].isdigit() and "\ufb01" not in n for n in names),
          f"last item '{names[-1]}', item 5 '{names[4]}'")


def run(fake, st, tmp, tag):
    sp = os.path.join(tmp, f"settings_{tag}.json")
    json.dump(st, open(sp, "w"))
    out = os.path.join(tmp, f"out_{tag}")
    p = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "code", "run_all.py"), fake, "--out", out, "--settings", sp],
                       capture_output=True, text=True)
    if p.returncode != 0:
        return None, (p.stderr.strip().splitlines() or ["stopped"])[-1]
    t = pd.read_csv(os.path.join(out, "table3.tsv"), sep="\t")
    return t[t["variable"] == "AI"].set_index("column"), out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--out", default=os.path.join(ROOT, "out"))
    a = ap.parse_args()
    solver_vs_dummies()
    singletons()
    table_a1(a.pdf)
    base = json.load(open(os.path.join(ROOT, "code", "settings.json")))
    with tempfile.TemporaryDirectory() as tmp:
        fake = os.path.join(tmp, "fake")
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "test", "make_fake.py"), a.pdf, fake, "--scale", "3"], check=True,
                       capture_output=True)
        truth = json.load(open(os.path.join(fake, "truth.json")))
        t0 = truth["true_ai"]
        ai, out = run(fake, base, tmp, "base")
        if ai is None:
            check("chain runs on made-up files", False, out)
        else:
            for col in (2, 3, 4):
                b, se = ai.loc[col, "b"], ai.loc[col, "se"]
                check(f"made-up files, column {col}: AI within {BAND} of the true effect", abs(b - t0) < BAND,
                      f"{b:.4f} (se {se:.4f}) vs {t0}")
            sh = pd.read_csv(os.path.join(out, "ai_share_by_year.tsv"), sep="\t").set_index("year")
            mism = [y for y, (tot, n_ai) in truth["share_by_year"].items()
                    if (sh.loc[int(y), "postings"], sh.loc[int(y), "ai_postings"]) != (tot, n_ai)]
            y18 = truth["share_by_year"]["2018"]
            check("AI share by year = generator's count", not mism,
                  f"2018: {sh.loc[2018, 'ai_postings']}/{sh.loc[2018, 'postings']} vs {y18[1]}/{y18[0]}; years differing {mism}")
        planted = {
            "internships kept": dict(drop_internships=False),
            "skills joined on the wrong key (JobDate)": dict(skill_cols={"job_id": "JobDate", "skill": "Skill"}),
            "AI names matched as substrings": dict(ai_match="substring"),
            "firm fixed effect left out of column 3": dict(columns={**base["columns"], "3": ["yearmonth", "market"]}),
        }
        for i, (name, change) in enumerate(planted.items()):
            ai, out = run(fake, {**base, **change}, tmp, f"planted{i}")
            if ai is None:
                check(f"planted error caught: {name}", True, f"run stopped: {out[:120]}")
            else:
                b = ai.loc[3, "b"]
                check(f"planted error caught: {name}", not abs(b - t0) < BAND, f"{b:.4f} vs {t0}, band {BAND}")
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "checks.txt"), "w") as f:
        f.write("result\tcheck\tpair\n" + "\n".join(lines) + "\n")
    print(f"{len(lines) - failures} of {len(lines)} passed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
