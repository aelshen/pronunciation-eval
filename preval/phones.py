"""Lexicon lookup, phone-set conversion and alignment. Everything is compared in ARPAbet, the CMUdict phone set."""
import functools, itertools, re, unicodedata
import cmudict
from . import ROOT

VOWELS = set("AA AE AH AO AW AY EH ER EY IH IY OW OY UH UW".split())
CONSONANTS = set("B CH D DH F G HH JH K L M N NG P R S SH T TH V W Y Z ZH".split())
LETTER = dict(A="EY1", B="B IY1", C="S IY1", D="D IY1", E="IY1", F="EH1 F", G="JH IY1", H="EY1 CH", I="AY1", J="JH EY1", K="K EY1",
              L="EH1 L", M="EH1 M", N="EH1 N", O="OW1", P="P IY1", Q="K Y UW1", R="AA1 R", S="EH1 S", T="T IY1", U="Y UW1",
              V="V IY1", W="D AH1 B AH0 L Y UW0", X="EH1 K S", Y="W AY1", Z="Z IY1")

def base(p): return p.rstrip("012")
def parse(s): return tuple(s.split())

def check(pron):
    """Raise if a pronunciation is not valid ARPAbet with stress marked on every vowel."""
    for p in pron:
        b = base(p)
        if b in VOWELS and p != b and p[-1] in "012": continue
        if b in CONSONANTS and p == b: continue
        raise ValueError(f"bad phone {p!r} in {' '.join(pron)}")
    return pron

@functools.lru_cache(None)
def _cmu(): return cmudict.dict()

@functools.lru_cache(None)
def _extra():
    out = {}
    for line in (ROOT / "data/src/extra_lexicon.txt").read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            w, prons = [x.strip() for x in line.split("|", 1)]
            out[w.lower()] = [check(parse(p)) for p in prons.split(";")]
    return out

def word_prons(w):
    if len(w) == 1 and w.isupper(): return [parse(LETTER[w])]
    k = w.lower()
    if k in _extra(): return _extra()[k]
    if k in _cmu(): return [tuple(p) for p in _cmu()[k]]
    raise KeyError(w)

def in_cmudict(w): return w.lower() in _cmu()

def phrase_prons(words, cap=24):
    """Every pronunciation of a word sequence, ignoring variants that differ only in stress."""
    opts = []
    for w in words:
        seen = {}
        for p in word_prons(w): seen.setdefault(tuple(map(base, p)), p)
        opts.append(list(seen.values()))
    return [tuple(itertools.chain(*c)) for c in itertools.islice(itertools.product(*opts), cap)]

def words(text):
    """Split carrier text into dictionary words. Hyphens split; apostrophes inside a word stay."""
    return [w.strip("'") for w in re.findall(r"[A-Za-z']+", text.replace("-", " ").replace("’", "'")) if w.strip("'")]

# --- other phone sets into ARPAbet (no stress) ---
E2A = {  # eSpeak-style IPA, as produced by the wav2vec2 phoneme recognizer
 "ɑ": "AA", "a": "AA", "ɒ": "AA", "æ": "AE", "ʌ": "AH", "ə": "AH", "ɐ": "AH", "ᵻ": "IH", "ɔ": "AO", "aʊ": "AW", "aɪ": "AY", "ɛ": "EH", "e": "EH",
 "ɚ": "ER", "ɜ": "ER", "eɪ": "EY", "ɪ": "IH", "i": "IY", "oʊ": "OW", "o": "OW", "əʊ": "OW", "ɔɪ": "OY", "ʊ": "UH", "u": "UW", "y": "UW",
 "b": "B", "tʃ": "CH", "d": "D", "ð": "DH", "f": "F", "ɡ": "G", "g": "G", "h": "HH", "dʒ": "JH", "k": "K", "l": "L", "m": "M", "n": "N", "ŋ": "NG",
 "p": "P", "ɹ": "R", "r": "R", "s": "S", "ʃ": "SH", "t": "T", "θ": "TH", "v": "V", "w": "W", "j": "Y", "z": "Z", "ʒ": "ZH", "ɾ": "DX", "ʔ": "Q",
 "x": "K", "ɬ": "L", "ɲ": "N Y", "ç": "HH", "ɑɹ": "AA R", "ɔɹ": "AO R", "oɹ": "AO R", "ɛɹ": "EH R", "ɪɹ": "IH R", "ʊɹ": "UH R", "aɪɚ": "AY ER",
 "aɪə": "AY AH", "oɪ": "OY", "ɨ": "IH", "ʉ": "UW", "ɕ": "SH", "ø": "ER", "kh": "K", "əl": "AH L", "n̩": "AH N", "iə": "IY AH", "eə": "EH R", "ɪə": "IH R", "ʊə": "UH R", "ts": "T S", "dz": "D Z",
}
M2A = {  # misaki, the front end Kokoro uses
 "A": "EY", "I": "AY", "O": "OW", "W": "AW", "Y": "OY", "ʤ": "JH", "ʧ": "CH", "ᵊ": "AH", "ᵻ": "IH", "ɑ": "AA", "ɔ": "AO", "ɛ": "EH", "ɪ": "IH",
 "ʊ": "UH", "ʌ": "AH", "ə": "AH", "i": "IY", "u": "UW", "æ": "AE", "a": "AA", "e": "EH", "o": "OW", "ɒ": "AA", "ɜ": "ER", "ɐ": "AH",
 "b": "B", "d": "D", "f": "F", "h": "HH", "j": "Y", "k": "K", "l": "L", "m": "M", "n": "N", "p": "P", "s": "S", "t": "T", "v": "V", "w": "W", "z": "Z",
 "ɡ": "G", "g": "G", "ŋ": "NG", "ɹ": "R", "r": "R", "ʃ": "SH", "ʒ": "ZH", "ð": "DH", "θ": "TH", "ɾ": "DX", "T": "DX", "ʔ": "Q", "x": "K", "ɲ": "N Y",
}
UNKNOWN = set()

def from_espeak(tokens, index=False):
    """Recognizer tokens to ARPAbet. With index=True, also return which token each phone came from."""
    out, idx = [], []
    for n, t in enumerate(tokens):
        k = re.sub(r"[0-9.ːˑ]", "", t)
        m = E2A.get(k)
        if m is None:
            m = " ".join(filter(None, (E2A.get(ch, "") for ch in unicodedata.normalize("NFD", k) if not unicodedata.combining(ch))))
            UNKNOWN.add(t)
        out += m.split(); idx += [n] * len(m.split())
    return (out, idx) if index else out

def from_misaki(s):
    """Kokoro front-end phonemes to ARPAbet, keeping the stress it marked (1 primary, 2 secondary, 0 none) on each vowel."""
    s = s.replace("ɜɹ", "\x01").replace("əɹ", "\x01")
    out, mark = [], "0"
    for ch in s:
        if ch == "ˈ": mark = "1"
        elif ch == "ˌ": mark = "2"
        elif ch == "\x01" or ch in M2A:
            for ph in (["ER"] if ch == "\x01" else M2A[ch].split()):
                if ph in VOWELS: out.append(ph + mark); mark = "0"
                else: out.append(ph)
        elif ch.isspace() or ch in ".,!?;:—…\"“”()-ː": continue
        else: UNKNOWN.add(ch)
    return out

A2M = {  # the inverse of from_misaki; vowels that depend on stress are handled in to_misaki
 "AA": "ɑ", "AE": "æ", "AH": "ʌ", "AO": "ɔ", "AW": "W", "AY": "I", "EH": "ɛ", "ER": "ɜɹ", "EY": "A", "IH": "ɪ", "IY": "i", "OW": "O", "OY": "Y",
 "UH": "ʊ", "UW": "u", "B": "b", "CH": "ʧ", "D": "d", "DH": "ð", "F": "f", "G": "ɡ", "HH": "h", "JH": "ʤ", "K": "k", "L": "l", "M": "m", "N": "n",
 "NG": "ŋ", "P": "p", "R": "ɹ", "S": "s", "SH": "ʃ", "T": "t", "TH": "θ", "V": "v", "W": "w", "Y": "j", "Z": "z", "ZH": "ʒ",
}

def to_misaki(form):
    """ARPAbet with stress digits to the phoneme string Kokoro's front end reads, stress marks directly before their vowel."""
    out = []
    for i, p in enumerate(form):
        b, s = base(p), A2M[base(p)]
        if p == "AH0": s = "ɐ" if i + 1 < len(form) and form[i + 1] == "R" else "ə"   # "əɹ" would read back as the single vowel ER0
        elif p == "ER0": s = "əɹ"
        out.append(("ˈ" if p.endswith("1") else "ˌ" if p.endswith("2") else "") + s)
    return "".join(out)

# --- alignment: reference phones carry stress digits, heard phones do not ---
RELAXED = False   # set per comparison by score.judge: lenient on unstressed vowels only when stress itself can be checked

def sub(ref, hyp, nxt=None):
    """Cost of hearing `hyp` where `ref` was expected. Differences that are ordinary US variation cost nothing."""
    r = base(ref)
    if r == hyp: return 0.0
    if hyp == "DX": return 0.0 if r in ("T", "D") else 1.0          # flap for t or d
    if hyp == "Q": return 0.0 if r == "T" else 1.0                   # glottal stop for t
    pair = {r, hyp}
    if pair == {"AA", "AO"}: return 0.0                              # cot and caught sound alike
    if r in VOWELS and ref.endswith("0") and hyp in {"AH", "IH", "UH"}: return 0.0   # any unstressed vowel may reduce toward schwa
    if RELAXED and ref.endswith("0") and r in VOWELS and hyp in VOWELS: return 0.5   # an unstressed vowel's quality varies
    if nxt == "R":
        if pair <= {"IH", "IY"} or pair <= {"EH", "AE", "EY"}: return 0.0   # near/merry before r
        if pair <= {"UH", "AO", "UW", "OW", "AA"}: return 0.25
    if pair == {"N", "NG"}: return 0.5
    return 1.0

GLIDE = {"W": {"UW", "OW", "AW"}, "Y": {"IY", "EY", "AY", "OY"}}

def ins(hyp, j):
    """Cost of an extra heard phone at position j. A glottal stop, or a glide after its own vowel, costs nothing."""
    h = hyp[j]
    if h == "Q" or (j and hyp[j - 1] in GLIDE.get(h, ())): return 0.0
    return 1.0

def locate(ref, hyp, t0, t1):
    """Align the whole heard sequence to the whole reference sentence.
    Returns (sentence cost, cost inside the target ref[t0:t1], start and end of the heard span facing the target).
    Extra heard phones at the target's edges count against the target, so a shorter form cannot match inside a longer one for free."""
    n, m = len(ref), len(hyp)
    D = [[0.0] * (m + 1) for _ in range(n + 1)]; B = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1): D[i][0], B[i][0] = D[i - 1][0] + 1, 1
    for j in range(1, m + 1): D[0][j], B[0][j] = D[0][j - 1] + ins(hyp, j - 1), 2
    for i in range(1, n + 1):
        nxt = base(ref[i]) if i < n else None
        for j in range(1, m + 1):
            best, b = D[i - 1][j - 1] + sub(ref[i - 1], hyp[j - 1], nxt), 0
            if D[i - 1][j] + 1 < best: best, b = D[i - 1][j] + 1, 1
            if D[i][j - 1] + ins(hyp, j - 1) < best: best, b = D[i][j - 1] + ins(hyp, j - 1), 2
            D[i][j], B[i][j] = best, b
    i, j, lo, hi, inside_cost = n, m, None, None, 0.0
    while i or j:
        b = B[i][j]; pi, pj = (i - 1, j - 1) if b == 0 else (i - 1, j) if b == 1 else (i, j - 1)
        inside = (t0 <= i - 1 < t1) if b != 2 else (t0 <= i <= t1 and 0 < i < n or t0 < i < t1)
        if inside:
            inside_cost += D[i][j] - D[pi][pj]
            if b != 1:
                if hi is None: hi = j
                lo = j - 1
        i, j = pi, pj
    if lo is None: lo = hi = 0
    return D[n][m], inside_cost, lo, hi

def fuzzy(form, hyp):
    """Best match of `form` anywhere inside `hyp`: (cost, start, end)."""
    n, m = len(form), len(hyp)
    prev, pstart = [0.0] * (m + 1), list(range(m + 1))
    for i in range(1, n + 1):
        nxt = base(form[i]) if i < n else None
        cur, cstart = [prev[0] + 1] + [0.0] * m, [pstart[0]] + [0] * m
        for j in range(1, m + 1):
            best, s = prev[j - 1] + sub(form[i - 1], hyp[j - 1], nxt), pstart[j - 1]
            if prev[j] + 1 < best: best, s = prev[j] + 1, pstart[j]
            if cur[j - 1] + ins(hyp, j - 1) < best: best, s = cur[j - 1] + ins(hyp, j - 1), cstart[j - 1]
            cur[j], cstart[j] = best, s
        prev, pstart = cur, cstart
    j = min(range(m + 1), key=lambda k: prev[k])
    return prev[j], pstart[j], j

def distance(form, hyp):
    """Whole-sequence distance between a reference form and heard phones, per reference phone."""
    return locate(tuple(form), list(hyp), 0, len(form))[0] / max(1, len(form))

ARPA_IPA = {"AA": "ɑ", "AE": "æ", "AH": "ʌ", "AO": "ɔ", "AW": "aʊ", "AY": "aɪ", "EH": "ɛ", "ER": "ɝ", "EY": "eɪ", "IH": "ɪ", "IY": "i", "OW": "oʊ",
            "OY": "ɔɪ", "UH": "ʊ", "UW": "u", "B": "b", "CH": "tʃ", "D": "d", "DH": "ð", "F": "f", "G": "ɡ", "HH": "h", "JH": "dʒ", "K": "k", "L": "l",
            "M": "m", "N": "n", "NG": "ŋ", "P": "p", "R": "ɹ", "S": "s", "SH": "ʃ", "T": "t", "TH": "θ", "V": "v", "W": "w", "Y": "j", "Z": "z",
            "ZH": "ʒ", "DX": "ɾ", "Q": "ʔ"}

def ipa(pron):
    """ARPAbet to IPA for display, with stress marks placed before the stressed vowel's syllable nucleus."""
    out = []
    for p in pron:
        b = base(p); s = ARPA_IPA.get(b, b)
        if p.endswith("0"): s = {"AH": "ə", "ER": "ɚ"}.get(b, s)
        out.append(("ˈ" if p.endswith("1") else "ˌ" if p.endswith("2") else "") + s)
    return " ".join(out)
