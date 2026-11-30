"""Psych-201 prompts for HAIID (Vodrahalli, Daneshjou, Gerstenberg & Zou, 2022).

Put `haiid_dataset.csv` and the `tasks/` folder from https://github.com/kailas-v/human-ai-interactions next to this
file, then run `python generate_prompts.py`. Writes `prompts.jsonl` (one line per participant).
Only the text tasks (census, sarcasm) are included. The image tasks (art, cities, dermatology) cannot be put into
language without losing the stimulus.
"""
import json
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = sys.argv[1] if len(sys.argv) > 1 else HERE
TASKS = ["census", "sarcasm"]

INSTRUCTIONS = (
    "In this study you will judge {n} {task}. For each item you first give your own answer on a slider. The closer "
    "you move it to one end, the more sure you are. Then you see the answer of {source} ({accuracy}% accurate on this "
    "task) on the same slider, and you give your final answer. You get no feedback on whether your answers are right. "
    "Your bonus depends on how accurate all your answers are, before and after the advice.")
SOURCES = {"ai": ("an AI algorithm", "The AI's answer is {pos}.", "the AI"),
           "human": ("another person", "The other person's answer is {pos}.", "an artificial intelligence (AI) algorithm")}
TASK = {
    "census": dict(description="descriptions of people from the US census and say whether each earns at least $50,000 a year",
                   question="Does this person earn at least $50,000 a year?",
                   labels={">=50k": "at least $50,000", "<50k": "less than $50,000"},
                   order=["less than $50,000", "at least $50,000"]),
    "sarcasm": dict(description="short texts and say whether each is sarcastic", question="Is it sarcastic?",
                    labels={"sarcasm": "sarcastic", "no_sarcasm": "not sarcastic"}, order=None),
}


def slider(value, correct_is_right):
    v = max(-1.0, min(1.0, float(value)))
    return int(round((v + 1) * 50 if correct_is_right else (1 - v) * 50))


def stimulus(task, path):
    for p in (path, path.replace(">=", "ge").replace("<", "lt")):      # '<' and '>' are not allowed in Windows names
        f = os.path.join(DATA, "tasks", *p.split("/"))
        if os.path.exists(f):
            raw = open(f, encoding="utf-8").read().strip()
            break
    else:
        raise FileNotFoundError(path)
    if task == "sarcasm":
        return 'The text is: "' + raw.replace("\n", " ") + '"'
    d = {k.replace("-", "_"): v for k, v in json.loads(raw).items()}
    return (f"A person from {d['state']}, age {d['age']}, education: {d['education']}, "
            f"marital status: {d['marital_status']}, sex: {d['sex']}, race: {d['race']}.")


def session(df):
    df = df.sort_values("order_appearing_in_survey")
    first = df.iloc[0]
    t = TASK[first.task_name]
    name, says, prior_ai = SOURCES[first.advice_source]
    lines = [INSTRUCTIONS.format(n=len(df), task=t["description"], source=name,
                                 accuracy=int(float(first.perceived_accuracy))), ""]
    for i, (_, r) in enumerate(df.iterrows(), 1):
        a, b = t["labels"][r.correct_label], t["labels"][r.incorrect_label]
        lo, hi = (t["order"] if t["order"] and {a, b} == set(t["order"]) else sorted((a, b)))
        right = a == hi
        lines.append(f"Item {i}. {stimulus(r.task_name, r.path_to_task)} {t['question']} The slider goes from 0 "
                     f"(Definitely {lo}) to 100 (Definitely {hi}). Your first answer is <<{slider(r.response_1, right)}>>. "
                     f"{says.format(pos=slider(r.advice, right))} Your final answer is <<{slider(r.response_2, right)}>>.")
    q4 = first.survey_q4_prefers_human_or_AI
    if pd.notna(q4):
        lines += ["", f"Do you think {prior_ai} or the average person (without help) can do better on this task? "
                      f"The slider goes from 0 (the average person) to 100 ({prior_ai}). You answer <<{slider(q4, True)}>>."]
    return "\n".join(lines).rstrip() + "\n"


def main():
    df = pd.read_csv(os.path.join(DATA, "haiid_dataset.csv"))
    out, counters = [], {}
    for pid, g in sorted(df.groupby("participant_id"), key=lambda x: x[0]):
        if g.task_name.nunique() != 1 or g.task_name.iloc[0] not in TASKS:
            continue
        exp = "vodrahalli2022humans/" + g.task_name.iloc[0]
        out.append({"text": session(g), "experiment": exp, "participant": str(counters.get(exp, 0))})
        counters[exp] = counters.get(exp, 0) + 1
    with open(os.path.join(HERE, "prompts.jsonl"), "w", encoding="utf-8") as fh:
        for rec in out:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(len(out), "participants", counters)


if __name__ == "__main__":
    main()
