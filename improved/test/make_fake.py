"""Made-up Burning Glass-like files for testing. Never real data; the true AI effect is set here (0.15) and is not the paper's number.

    python3 test/make_fake.py <paper pdf> <out folder> [--scale 1.0] [--seed 349]

Layout as the vendor's yearly delivery: postings/Main_<year>.txt and skills/Skills_<year>.txt, tab-separated, one skill per row,
blanks where the vendor leaves blanks (employer for staffing agencies, location, salary). Sizes are scaled down about 100 times.
"""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "code"))
from table_a1 import read_table_a1  # noqa: E402

TRUE_AI = 0.15
GROUPS = ["Software", "Computer", "Cognitive", "Social", "Character", "Writing", "Customer Service", "Project Management",
          "People Management", "Finance & Accounting"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("out")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--seed", type=int, default=349)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    ai_list = read_table_a1(a.pdf)
    os.makedirs(os.path.join(a.out, "postings"), exist_ok=True)
    os.makedirs(os.path.join(a.out, "skills"), exist_ok=True)
    link = os.path.join(a.out, "paper.pdf")
    if not os.path.exists(link):
        os.symlink(os.path.abspath(a.pdf), link)

    # skill map: four made-up skills per group
    gmap = pd.DataFrame([(f"{g} skill {j}", g) for g in GROUPS for j in "ABCD"], columns=["skill", "group"])
    gmap.to_csv(os.path.join(a.out, "skill_groups.tsv"), sep="\t", index=False)
    gskills = {g: [f"{g} skill {j}" for j in "ABCD"] for g in GROUPS}
    g_eff = dict(zip(GROUPS, [0.06, -0.05, 0.03, 0.02, -0.04, 0.01, -0.02, 0.10, 0.08, 0.09]))
    g_prob = dict(zip(GROUPS, [0.20, 0.24, 0.28, 0.40, 0.20, 0.05, 0.39, 0.08, 0.14, 0.15]))
    other = [f"Other skill {j:02d}" for j in range(40)]

    # firms, markets, titles
    F = 1200
    firm_fe = rng.normal(0, 0.3, F)
    firm_ai = 1 / (1 + np.exp(-(-0.4 + 2.5 * firm_fe)))  # firms that pay more ask AI more often
    naics = np.array([f"{x}" for x in rng.choice(np.arange(311, 925), 30, replace=False)])
    firm_naics = rng.choice(naics, F)
    firm_name = np.array([f"Employer {i:04d} Inc." for i in range(F)])
    socs = np.array([f"{m}-{rng.integers(1000, 9999)}" for m in rng.choice([11, 13, 15, 17, 19, 23, 27, 29, 41, 43], 40)])
    soc_fe = rng.normal(0, 0.25, len(socs))
    msas = np.array([str(x) for x in rng.choice(np.arange(10180, 49740), 50, replace=False)])
    msa_fe = rng.normal(0, 0.1, len(msas))
    title_fe = rng.normal(0, 0.1, (len(socs), 5))

    months = pd.period_range("2010-01", "2019-07", freq="M")
    rows, skills, jid = [], [], 100000000
    truth_share = {}
    for m in months:
        n = int((2000 if m.year >= 2016 else 500) * a.scale)
        f = rng.integers(0, F, n)
        s = rng.integers(0, len(socs), n)
        k = rng.integers(0, len(msas), n)
        t = rng.integers(0, 5, n)
        intern = rng.random(n) < 0.06
        trend = 0.25 + 0.75 * (m.year - 2010) / 9
        p_ai = np.clip(0.09 * trend * firm_ai[f] * np.where(intern, 3, 1), 0, 1)
        ai = rng.random(n) < p_ai
        decoy = rng.random(n) < 0.08  # independent of AI
        flags = {g: rng.random(n) < np.where(ai & (g == "Software"), 0.7, g_prob[g]) for g in GROUPS}
        lw = (10.8 + firm_fe[f] + soc_fe[s] + msa_fe[k] + title_fe[s, t] + 0.002 * (m.year - 2010) + TRUE_AI * ai
              - 0.9 * intern - 0.3 * decoy + sum(g_eff[g] * flags[g] for g in GROUPS) + rng.normal(0, 0.25, n))
        w = np.exp(lw)
        has = rng.random(n) < (0.45 if m.year >= 2016 else 0.3)
        half = rng.uniform(0, 0.15, n)
        lo, hi = np.round(w * np.exp(-half)), np.round(w * np.exp(half))
        kind = rng.random(n)
        lo = np.where(has & (kind < 0.95), lo, np.nan)
        hi = np.where(has & ((kind < 0.75) | (kind >= 0.95)), hi, np.nan)
        junk = has & (rng.random(n) < 0.003)
        lo = np.where(junk, 5000.0, lo)
        hi = np.where(junk, 5000.0, hi)
        emp = np.where(rng.random(n) < 0.15, "", firm_name[f])
        nai = np.where((emp == "") & (rng.random(n) < 0.5), "", firm_naics[f])
        msa = np.where(rng.random(n) < 0.03, "", msas[k])
        days = rng.integers(1, 28, n)
        ids = np.arange(jid, jid + n)
        jid += n + 7
        date = [f"{m.year}-{m.month:02d}-{d:02d}" for d in days]
        rows.append(pd.DataFrame({
            "BGTJobId": ids, "JobID": ids + 5, "CleanTitle": [f"Title {s_}-{t_}" for s_, t_ in zip(s, t)],
            "CanonTitle": [f"Title {s_}" for s_ in s], "SOC": socs[s], "SOCName": "", "JobDate": date, "Employer": emp,
            "Sector": [x[:2] if x else "" for x in nai], "NAICS3": nai, "City": "", "State": "", "MSA": msa,
            "MinSalary": lo, "MaxSalary": hi, "PayFrequency": np.where(has, "Yearly", ""), "Internship": intern.astype(int),
            "Edu": "", "MaxEdu": "", "Exp": ""}))
        sk_j, sk_s, sk_d = [], [], []
        for i in range(n):
            if ai[i]:
                for nm in rng.choice(ai_list, rng.integers(1, 4), replace=False):
                    sk_j.append(ids[i]); sk_s.append(nm if rng.random() < 0.8 else nm.upper())
            if decoy[i]:
                sk_j.append(ids[i]); sk_s.append(rng.choice(ai_list) + " Administration")
            for g in GROUPS:
                if flags[g][i]:
                    sk_j.append(ids[i]); sk_s.append(rng.choice(gskills[g]))
            for nm in rng.choice(other, rng.integers(0, 4), replace=False):
                sk_j.append(ids[i]); sk_s.append(nm)
        pos = {v: i for i, v in enumerate(ids)}
        sk_d = [date[pos[j]] for j in sk_j]
        skills.append(pd.DataFrame({"BGTJobId": sk_j, "JobDate": sk_d, "Skill": sk_s,
                                    "SkillCluster": "", "IsSoftware": 0}))
        keep = ~intern
        tot, aic = truth_share.get(m.year, (0, 0))
        truth_share[m.year] = (tot + int(keep.sum()), aic + int((ai & keep).sum()))
    P, S = pd.concat(rows, ignore_index=True), pd.concat(skills, ignore_index=True)
    for y in range(2010, 2020):
        yr = P["JobDate"].str[:4] == str(y)
        P[yr].to_csv(os.path.join(a.out, "postings", f"Main_{y}.txt"), sep="\t", index=False)
        S[S["JobDate"].str[:4] == str(y)].to_csv(os.path.join(a.out, "skills", f"Skills_{y}.txt"), sep="\t", index=False)
    json.dump({"true_ai": TRUE_AI, "share_by_year": {str(y): v for y, v in truth_share.items()}, "postings": len(P),
               "skill_rows": len(S)}, open(os.path.join(a.out, "truth.json"), "w"), indent=1)
    print(f"made-up files: {len(P)} postings, {len(S)} skill rows in {a.out}")


if __name__ == "__main__":
    main()
