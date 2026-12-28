"""Equation 7 of the paper (Table 3) and the AI share by year (equation 1), from Burning Glass files.

    python3 code/run_all.py <inputs folder> [--out <folder>] [--settings <file>]

The inputs folder holds the paper's PDF, the posting files, the skill files and the skill-to-group map (names in settings.json).
"""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from hdfe import codes, drop_singletons, fit  # noqa: E402
from sample import postings, salary, skill_flags  # noqa: E402
from table_a1 import read_table_a1  # noqa: E402


def need(path):
    if not os.path.exists(path):
        sys.exit("STOP: input missing: " + path)
    return path


def build(inputs, st):
    a1 = read_table_a1(need(os.path.join(inputs, st["paper_pdf"])))
    gm = pd.read_csv(need(os.path.join(inputs, st["skill_group_map"])), sep="\t", dtype=str)
    flags, sstats = skill_flags(need(os.path.join(inputs, st["skills_dir"])), st, a1, gm)
    p = postings(need(os.path.join(inputs, st["postings_dir"])), st)
    p = p.merge(flags, left_on="job_id", right_index=True, how="left")
    fcols = ["AI"] + st["control_groups"]
    p[fcols] = p[fcols].fillna(0).astype(np.int8)
    if st["firm_id"] == "employer_lower":
        p["firm"] = p["employer"].str.lower()
    else:
        sys.exit("STOP: unknown firm_id")
    p["market"] = np.where((p["soc"] != "") & (p["cbsa"] != ""), p["soc"] + "|" + p["cbsa"], "")
    return p, a1, sstats


def ai_share(p, st):
    y0, y1 = st["share_years"]
    q = p[(p["year"] >= y0) & (p["year"] <= y1)]
    if st["drop_internships"]:
        q = q[q["internship"] != 1]
    t = q.groupby("year").agg(postings=("AI", "size"), ai_postings=("AI", "sum")).reset_index()
    t["ai_share_pct"] = 100 * t["ai_postings"] / t["postings"]
    return t


def regression_sample(p, st):
    y0, y1 = st["regression_years"]
    q = p[(p["year"] >= y0) & (p["year"] <= y1)].copy()
    steps = [("years", len(q))]
    if st["drop_internships"]:
        q = q[q["internship"] != 1]
        steps.append(("no internships", len(q)))
    q["salary"] = salary(q, st)
    q = q[q["salary"].notna() & (q["salary"] > 0)]
    steps.append(("salary present", len(q)))
    if st["salary_bounds"]:
        lo, hi = st["salary_bounds"]
        q = q[(q["salary"] >= lo) & (q["salary"] <= hi)]
        steps.append(("salary within bounds", len(q)))
    q["log_wage"] = np.log(q["salary"])
    return q, steps


def run_column(q, fe_names, st):
    need_cols = list(dict.fromkeys(fe_names + st["clusters"]))
    s = q[(q[need_cols] != "").all(axis=1)]
    n_blank = len(q) - len(s)
    fes = [codes(s[f].to_numpy()) for f in fe_names]
    keep = drop_singletons(fes) if st["drop_singletons"] else np.ones(len(s), bool)
    s = s[keep]
    if s["AI"].nunique() < 2:
        sys.exit("STOP: the AI flag does not vary in the sample of column with " + "+".join(fe_names) + " (check the join key and the skill names)")
    xcols = ["AI"] + st["control_groups"]
    r = fit(s["log_wage"].to_numpy(), s[xcols].to_numpy(float), [s[f].to_numpy() for f in fe_names],
            [s[c].to_numpy() for c in st["clusters"]], st["fe_tolerance"], st["se_small_sample"])
    r.update(dropped_blank=n_blank, dropped_singletons=int((~keep).sum()), xcols=xcols)
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(HERE), "out"))
    ap.add_argument("--settings", default=os.path.join(HERE, "settings.json"))
    a = ap.parse_args()
    st = json.load(open(a.settings))
    os.makedirs(a.out, exist_ok=True)
    p, a1, sstats = build(a.inputs, st)
    ai_share(p, st).to_csv(os.path.join(a.out, "ai_share_by_year.tsv"), sep="\t", index=False, float_format="%.4f")
    q, steps = regression_sample(p, st)
    rows, ns = [], []
    for col, fe_names in st["columns"].items():
        if col.startswith("_"):
            continue
        r = run_column(q, fe_names, st)
        for x, b, se in zip(r["xcols"], r["b"], r["se"]):
            rows.append({"column": col, "variable": x, "b": b, "se": se, "pct_exp": 100 * (np.exp(b) - 1)})
        ns.append({"column": col, "fixed_effects": "+".join(fe_names), "n": r["n"], "r2": r["r2"],
                   "dropped_blank": r["dropped_blank"], "dropped_singletons": r["dropped_singletons"], "fe_iterations": r["iters"]})
    pd.DataFrame(rows).to_csv(os.path.join(a.out, "table3.tsv"), sep="\t", index=False, float_format="%.6f")
    pd.DataFrame(ns).to_csv(os.path.join(a.out, "table3_n.tsv"), sep="\t", index=False, float_format="%.6f")
    with open(os.path.join(a.out, "sample_steps.tsv"), "w") as f:
        f.write("step\tpostings\n" + "".join(f"{k}\t{v}\n" for k, v in steps))
        f.write("".join(f"{k}\t{v}\n" for k, v in sstats.items()))
        f.write(f"table_a1_items\t{len(a1)}\n")
    main_ai = [r for r in rows if r["column"] == st["main_column"] and r["variable"] == "AI"][0]
    print(f"Table 3 column {st['main_column']}: AI = {main_ai['b']:.4f} (se {main_ai['se']:.4f}), exp(b)-1 = {main_ai['pct_exp']:.1f}%")


if __name__ == "__main__":
    main()
