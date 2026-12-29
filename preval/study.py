"""A learned text normalizer. Inputs at prediction time are sentences only.

The grammar is common to all arms. The data teaches which of two readings to use.
Never import the evaluation bank or the recognizer here.
"""
import calendar
import random
import re

import numpy as np
from num2words import num2words

PATTERN = re.compile(r"(?<![\w/])(?:[1-9]\d{4}|(?:[1-9]|1[0-2])/(?:[1-9]|[12]\d|3[01]))(?![\w/])")


def number(i, ordinal=False):
    return num2words(int(i), to="ordinal" if ordinal else "cardinal").replace("-", " ").replace(",", "").replace(" and ", " ")


def expansions(value):
    if "/" in value:
        n, d = map(int, value.split("/"))
        if n >= d or d < 2 or d > calendar.monthrange(2024, n)[1]:
            return None
        date = calendar.month_name[n].lower() + " " + number(d, True)
        tail = {2: "half", 4: "quarter"}.get(d, number(d, True))
        return (date, number(n) + " " + tail + ("s" if n != 1 else ""))
    return (" ".join(number(c) for c in value), number(value))


def parse(text):
    matches = list(PATTERN.finditer(text))
    if len(matches) != 1:
        return None
    m = matches[0]
    prefix, suffix = text[:m.start()], text[m.end():]
    # Mixed numbers and compound tokens are outside this study.
    if re.search(r"\d\s+$|[\d$+\-]$", prefix) or re.match(r"[\-/%]", suffix):
        return None
    candidates = expansions(m.group())
    if not candidates:
        return None
    words = sorted(set(re.findall(r"[a-z']+", (prefix + " " + suffix).lower())))
    family = "slash" if "/" in m.group() else "digits"
    return family, words, prefix, suffix, candidates


def train(rows, shuffle=False):
    """Fit one regularized linear least-squares classifier per ambiguity type."""
    rng = random.Random(138)
    models = {}
    for family in ("slash", "digits"):
        pairs = []
        for row in rows:
            if row["split"] != "train":
                raise ValueError("Training accepts only training rows")
            parsed = parse(row["text"])
            if parsed and parsed[0] == family:
                pairs.append((parsed[1], parsed[-1].index(row["spoken"])))
        if not pairs or len({y for _, y in pairs}) < 2:
            raise ValueError("Both labels must be present")
        vocab = sorted({w for words, _ in pairs for w in words})
        x = np.array([[float(w in words) for w in vocab] for words, _ in pairs])
        y = [1 if y else -1 for _, y in pairs]
        if shuffle:
            rng.shuffle(y)
        weights = np.linalg.solve(x.T @ x + np.eye(len(vocab)), x.T @ y)
        models[family] = dict(zip(vocab, weights.tolist()))
    return models


def normalize(text, model):
    parsed = parse(text)
    if not parsed or model is None:
        return text
    family, tokens, pre, post, forms = parsed
    weights = model.get(family, {})
    index = int(sum(weights.get(w, 0) for w in tokens) > 0)
    return pre + forms[index] + post
