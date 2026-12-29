"""Sentence-level comparisons with cluster resampling. Keep both sides of a pair together."""
from collections import defaultdict

import numpy as np


def interval(values, keys, seed=729, reps=5000):
    groups = defaultdict(list)
    for key, x in zip(keys, values, strict=True):
        groups[key].append(x)
    if len(groups) < 2:
        return None
    numer = np.array([sum(v) for v in groups.values()])
    denom = np.array([len(v) for v in groups.values()])
    rng = np.random.default_rng(seed)
    pick = rng.integers(len(groups), size=(reps, len(groups)))
    sample = numer[pick].sum(axis=1) / denom[pick].sum(axis=1)
    return [round(float(v), 4) for v in np.percentile(sample, (2.5, 97.5))]


def paired(before, after, keys):
    diff = [int(b) - int(a) for a, b in zip(before, after, strict=True)]
    return dict(n=len(diff), before=sum(before), after=sum(after), gains=diff.count(1),
                losses=diff.count(-1), unchanged=diff.count(0),
                delta=round(sum(diff)/len(diff), 4) if diff else None, clusters=len(set(keys)),
                interval=interval(diff, keys))
