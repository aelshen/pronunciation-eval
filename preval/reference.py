"""Draft hints for full-reply review. A hint supplies context for an ambiguous word."""
from functools import lru_cache

from . import bank
from .phones import ipa


@lru_cache(None)
def sources():
    """Obtain plain-text readings from the actual source files. Never use a model's prediction."""
    details = {}
    for _, (word, meaning, pos, *rest) in bank.rows("homographs.txt"):
        details[rest[-1]] = f"Here “{word}” means {meaning} ({pos})."
    for _, (word, forms, wrong, typ, amb, sentence) in bank.rows("numbers.txt"):
        details[sentence] = " or ".join(f"“{p.strip()}”" for p in forms.split(";") if p.strip())
    return details


def reference(item):
    """A human-readable contextual clue plus a precise form list. The latter is a draft."""
    sentence = item["prefix"] + "[" + item["target"] + "]" + item["suffix"]
    cat = item["category"]
    if cat in ("homograph", "number"):
        hint = sources()[sentence]
    elif cat == "place":
        hint = item["map_query"] + ". Use the local form for this location."
    elif cat == "name":
        hint = "No speaker preference is documented. Allow credible variants and flag gaps in the guide."
    elif cat == "drug":
        hint = "Use a pharmacy reviewer if the name is unfamiliar. Flag any possible mix-up."
    else:
        hint = "An established US reading and a source-language reading can both count."
    return dict(prefix=item["prefix"], target=item["target"], suffix=item["suffix"], hint=hint,
                forms=list(dict.fromkeys(ipa(x) for x in item["accepted"])), status=item["evidence"])
