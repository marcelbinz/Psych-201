"""Psych-201 prompts for the factorial survey of Van Loon & Decancq (2022), Innovation in Aging.

Put `Welzijnsmeter_w1-5_vig.dta` from https://doi.org/10.5281/zenodo.22208795 next to this file, then run
`python generate_prompts.py`. Writes `prompts.jsonl`: one line per respondent and wave (7 rated vignettes each).
"""
import json
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = sys.argv[1] if len(sys.argv) > 1 else HERE

INSTRUCTIONS = (
    "This survey is about what makes a good life for people aged 50 and older. You will read short descriptions of "
    "the life situation of an older person. Each description differs in six aspects: physical or mental health "
    "problems, contact with family or friends, hobby or leisure activities, useful or meaningful activities, time spent "
    "on religion or spirituality, and total net household income per month. For each situation, say how much "
    "well-being it would bring about, on a scale from 0 to 10.")
OWN = [("q31", "Do you have physical or mental health problems?"),
       ("q32", "How often do you have contact with family or friends?"),
       ("q33", "How often do you do useful or meaningful activities?"),
       ("q34", "How often do you do hobby or leisure activities?"),
       ("q35", "How often do you spend time on religion or spirituality?"),
       ("q36", "What is the total net income of your household per month?")]
FREQ = {1: "several times per week", 2: "once per week", 3: "less than once per week", 4: "no"}
ATTR = [("vig_hea", "physical or mental health problems", {1: "severe", 2: "moderately severe", 3: "nonsevere", 4: "no"}),
        ("vig_soc", "contact with family or friends", FREQ), ("vig_lei", "hobby or leisure activities", FREQ),
        ("vig_eng", "useful or meaningful activities", FREQ), ("vig_rel", "time spent on religion or spirituality", FREQ),
        ("vig_inc", "total net household income per month", {1: "€1,500", 2: "€2,700", 3: "€3,900", 4: "€5,000"})]
SCALE = "Use a scale from 0 to 10."
# answer options of the own-situation questions (codes as in the .dta), in the paper's wording (Table 1)
OWN_LABELS = {'q31': {1: 'severe physical or mental health problems', 2: 'moderately severe physical or mental health problems', 3: 'nonsevere physical or mental health problems', 4: 'no physical or mental health problems'}, 'q32': {1: 'several times per week', 2: 'once per week', 3: 'less than once per week', 4: 'no'}, 'q33': {1: 'several times per week', 2: 'once per week', 3: 'less than once per week', 4: 'no'}, 'q34': {1: 'several times per week', 2: 'once per week', 3: 'less than once per week', 4: 'no'}, 'q35': {1: 'several times per week', 2: 'once per week', 3: 'less than once per week', 4: 'no'}, 'q36': {1: 'less than €1,000', 2: '€1,000 to €1,499', 3: '€1,500 to €1,999', 4: '€2,000 to €2,499', 5: '€2,500 to €2,999', 6: '€3,000 to €3,499', 7: '€3,500 to €3,999', 8: '€4,000 to €4,499', 9: '€4,500 to €4,999', 10: '€5,000 to €5,499', 11: '€5,500 to €5,999', 12: '€6,000 to €6,499', 13: '€6,500 to €6,999', 14: '€7,000 or more'}}


def valid(v):
    return pd.notna(v) and 0 <= v <= 10


def session(g, labels):
    g = g.sort_values("vig_run")
    first = g.iloc[0]
    lines = [INSTRUCTIONS, ""]
    own = []
    for col, q in OWN:
        v = first[col]
        if pd.notna(v) and int(v) in labels[col]:
            opts = ", ".join(labels[col][k] for k in sorted(labels[col]))
            own.append(f"{q} Options: {opts}. You answer <<{labels[col][int(v)]}>>.")
    if own:
        lines += ["First, some questions about your own situation."] + own
    if valid(first.q37):
        lines.append("Taking these aspects together, how much well-being does your own life situation bring about? "
                     f"{SCALE} You answer <<{int(first.q37)}>>.")
    if len(lines) > 2:
        lines.append("")
    lines.append("Now the situations of other people.")
    for i, (_, r) in enumerate(g.iterrows(), 1):
        if not valid(r.vig):
            continue
        desc = "; ".join(f"{name}: {lev[int(r[col])]}" for col, name, lev in ATTR)
        lines.append(f"Situation {i}. {desc[:1].upper() + desc[1:]}. How much well-being would this situation bring "
                     f"about? {SCALE} You answer <<{int(r.vig)}>>.")
    return "\n".join(lines).rstrip() + "\n"


def main():
    path = os.path.join(DATA, "Welzijnsmeter_w1-5_vig.dta")
    cols = ["wave", "id_res", "vig_run", "vig", "q37"] + [c for c, _ in OWN] + [c for c, _, _ in ATTR]
    df = pd.read_stata(path, columns=cols, convert_categoricals=False)
    labels = OWN_LABELS
    out, counters = [], {}
    for (wave, person), g in sorted(df.groupby(["wave", "id_res"]), key=lambda x: (float(x[0][0]), str(x[0][1]))):
        exp = f"vanloon2022using/wave{int(wave)}"
        text = session(g, labels)
        if "<<" not in text.split("Now the situations of other people.")[1]:
            continue
        out.append({"text": text, "experiment": exp, "participant": str(counters.get(exp, 0))})
        counters[exp] = counters.get(exp, 0) + 1
    with open(os.path.join(HERE, "prompts.jsonl"), "w", encoding="utf-8") as fh:
        for rec in out:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(len(out), "sessions", counters)


if __name__ == "__main__":
    main()
