"""From the Burning Glass posting and skill files to one row per posting with its AI flag and ten control flags."""
import glob
import os
import sys

import numpy as np
import pandas as pd

from table_a1 import norm


def _need_cols(f, sep, cols):
    """Stop with a clear message when the delivered file lacks a column named in settings.json."""
    head = pd.read_csv(f, sep=sep, nrows=0).columns
    miss = [c for c in cols if c not in head]
    if miss:
        sys.exit(f"STOP: {os.path.basename(f)} has no column {miss}; set the names of your delivery in code/settings.json")


def _files(folder):
    fs = sorted(f for f in glob.glob(os.path.join(folder, "*")) if os.path.isfile(f) and not os.path.basename(f).startswith("."))
    if not fs:
        sys.exit("STOP: no file in " + folder)
    return fs


def ai_names(table_a1, delivered_skills, join_split):
    """Normalized AI names; join_split also joins two consecutive one-word items whose joined name is a delivered skill."""
    names = [norm(s) for s in table_a1]
    if join_split:
        for a, b in zip(names, names[1:]):
            if " " not in a and " " not in b and f"{a} {b}" in delivered_skills:
                names.append(f"{a} {b}")
    return set(names)


def skill_flags(skills_dir, st, table_a1, groups_map):
    """One row per posting id with columns AI and the ten groups (0/1). Reads the skill files in chunks."""
    jc, sc = st["skill_cols"]["job_id"], st["skill_cols"]["skill"]
    pieces, delivered = [], set()
    for f in _files(skills_dir):
        _need_cols(f, st["file_sep"], [jc, sc])
        for ch in pd.read_csv(f, sep=st["file_sep"], usecols=[jc, sc], dtype=str, chunksize=st["chunk_rows"]):
            ch = ch.dropna()
            ch["k"] = ch[sc].map(norm)
            delivered.update(ch["k"].unique())
            pieces.append(ch[[jc, "k"]])
    sk = pd.concat(pieces, ignore_index=True)
    ai = ai_names(table_a1, delivered, st["join_split_items"])
    if st["ai_match"] == "exact":
        is_ai = sk["k"].isin(ai)
    elif st["ai_match"] == "substring":
        uk = pd.Series(sk["k"].unique())
        hit = set(uk[uk.map(lambda s: any(a in s for a in ai))])
        is_ai = sk["k"].isin(hit)
    else:
        sys.exit("STOP: ai_match must be exact or substring")
    out = pd.DataFrame({jc: sk.loc[is_ai, jc], "flag": "AI"})
    gm = groups_map.assign(k=groups_map["skill"].map(norm))
    unknown = set(gm["group"]) - set(st["control_groups"])
    if unknown:
        sys.exit("STOP: groups in the skill map that the settings do not name: " + str(sorted(unknown)))
    g = sk.merge(gm[["k", "group"]], on="k", how="inner")
    out = pd.concat([out, pd.DataFrame({jc: g[jc], "flag": g["group"]})], ignore_index=True).drop_duplicates()
    wide = pd.crosstab(out[jc], out["flag"]).clip(upper=1)
    for c in ["AI"] + st["control_groups"]:
        if c not in wide:
            wide[c] = 0
    stats = {"skill_rows": len(sk), "ai_skill_rows": int(is_ai.sum()), "ai_names_in_list": len(ai),
             "ai_names_delivered": len(ai & delivered)}
    return wide[["AI"] + st["control_groups"]].astype(np.int8), stats


def postings(postings_dir, st):
    pc = st["posting_cols"]
    cols = [pc[k] for k in ("job_id", "date", "employer", "soc", "naics3", "cbsa", "title", "min_salary", "max_salary", "internship")]
    parts = []
    for f in _files(postings_dir):
        _need_cols(f, st["file_sep"], cols)
        for ch in pd.read_csv(f, sep=st["file_sep"], usecols=cols, dtype=str, chunksize=st["chunk_rows"]):
            parts.append(ch)
    p = pd.concat(parts, ignore_index=True)
    p = p.rename(columns={v: k for k, v in pc.items() if not k.startswith("_")})
    if p["job_id"].duplicated().any():
        sys.exit("STOP: repeated posting id in the posting files")
    d = pd.to_datetime(p["date"], errors="coerce")
    p["year"] = d.dt.year
    p["yearmonth"] = d.dt.strftime("%Y-%m")
    for c in ("min_salary", "max_salary"):
        p[c] = pd.to_numeric(p[c], errors="coerce")
    p["internship"] = pd.to_numeric(p["internship"], errors="coerce").fillna(0).astype(int)
    for c in ("employer", "soc", "naics3", "cbsa", "title"):
        p[c] = p[c].fillna("").str.strip()
    return p


def salary(p, st):
    lo, hi = p["min_salary"], p["max_salary"]
    if st["salary_field"] == "mid":
        s = pd.concat([lo, hi], axis=1).mean(axis=1, skipna=True)
    elif st["salary_field"] in ("min", "max"):
        s = p[st["salary_field"] + "_salary"]
    else:
        sys.exit("STOP: salary_field must be mid, min or max")
    return s
