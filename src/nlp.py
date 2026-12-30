import re
from dataclasses import dataclass
from typing import List, Optional

from rapidfuzz import fuzz

from models import Task

WORD_NUMS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
             "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12}

NUM = r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\b"
H = r"(?:hours?|hrs?|h)\b"

RANGE = re.compile(r"\b(?:from|between)\s+(?:hour\s+)?(\d+)\s*(?:to|and|until|till|-)\s*(?:hour\s+)?(\d+)")
BLOCK_WORDS = re.compile(r"unavailable|away|\bout\b|\boff\b|busy|blocked|outage|sick|leave|meeting"
                         r"|appointment|holiday|vacation|can't work|cannot work|power cut")
LOST = re.compile(r"\b(?:lost|lose|losing|unavailable for|away for|out for|off for|busy for"
                  r"|sick for|down for)\s+(?:about\s+|around\s+|roughly\s+)?" + NUM + r"\s*" + H)
START_AT = re.compile(r"\b(?:at|from|starting(?:\s+at|\s+from)?)\s+hour\s+(\d+)")

EXTEND = [
    re.compile(NUM + r"\s*" + H + r"\s+(?:longer|more|extra|additional)"),
    re.compile(NUM + r"\s+(?:more|extra|additional)\s+" + H),
    re.compile(r"\b(?:extra|additional|another)\s+" + NUM + r"\s*" + H),
    re.compile(r"\b(?:overran|overruns?|overshot|over)\s+by\s+" + NUM + r"\s*" + H),
    re.compile(r"\bbehind\s+(?:by\s+)?" + NUM + r"\s*" + H),
]
DELAY_AMOUNT = re.compile(r"\b(?:delayed|postponed|pushed back|pushed|held up|slipped|slips)\s+(?:by\s+|for\s+)?"
                       + NUM + r"\s*" + H)
DELAY_UNTIL = re.compile(r"\b(?:start|begin|available|ready|proceed)\b.*?\b(?:until|till|before)\s+hour\s+(\d+)")
SET_DURATION = re.compile(r"\b(?:needs?|requires?|will take|should take|takes?)\s+"
                          r"(?:a total of\s+|about\s+|around\s+|roughly\s+)?" + NUM + r"\s*" + H)


@dataclass
class Disruption:
    kind: str              # EXTEND_DURATION, SET_DURATION, DELAY_START, BLOCK_TIME, UNKNOWN
    text: str
    task_id: Optional[str] = None
    amount: Optional[int] = None   # hours
    start: Optional[int] = None
    end: Optional[int] = None
    until: Optional[int] = None
    message: str = ""


def _to_int(s):
    return int(s) if s.isdigit() else WORD_NUMS[s]

def _stem(w):
    for suf in ("ing", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[:-len(suf)]
    return w


def _words(text):
    return [_stem(w) for w in re.findall(r"[a-z0-9]+", text.lower())]


def find_task(text, tasks, threshold=85):
    """Return (task_id, note). task_id is None if no match or if ambiguous."""
    tokens = _words(text)
    scores = []
    for t in tasks:
        score = 100.0 if t.task_id.lower() in tokens else 0.0
        name_tokens = _words(t.name)
        n = len(name_tokens)
        if n:
            name = " ".join(name_tokens)
            for i in range(len(tokens) - n + 1):
                score = max(score, fuzz.ratio(" ".join(tokens[i:i + n]), name))
        if score >= threshold:
            scores.append((score, t.task_id))
    if not scores:
        return None, "No known task name found in the sentence."
    best = max(s for s, _ in scores)
    tied = [tid for s, tid in scores if best - s < 1]
    if len(tied) > 1:
        return None, f"More than one task mentioned ({', '.join(tied)}); please mention one."
    return tied[0], ""


def _task_disruption(kind, text, low, tasks, **kw):
    amount = kw.get("amount")
    if amount is not None and amount <= 0:
        return Disruption("UNKNOWN", text, message="The number of hours must be greater than 0.")
    tid, note = find_task(low, tasks)
    if tid is None:
        return Disruption("UNKNOWN", text, message=note)
    return Disruption(kind, text, task_id=tid, **kw)


def parse_sentence(text, tasks) -> Disruption:
    low = text.lower().strip()

    m = RANGE.search(low)
    if m and BLOCK_WORDS.search(low):
        s, e = int(m.group(1)), int(m.group(2))
        if e <= s:
            return Disruption("UNKNOWN", text, message="End hour must be after start hour.")
        return Disruption("BLOCK_TIME", text, start=s, end=e)

    m = LOST.search(low)
    if m:
        amount = _to_int(m.group(1))
        if amount <= 0:
            return Disruption("UNKNOWN", text, message="The number of hours must be greater than 0.")
        st = START_AT.search(low)
        start = int(st.group(1)) if st else None
        end = start + amount if start is not None else None
        return Disruption("BLOCK_TIME", text, amount=amount, start=start, end=end)

    for pattern in EXTEND:
        m = pattern.search(low)
        if m:
            return _task_disruption("EXTEND_DURATION", text, low, tasks, amount=_to_int(m.group(1)))

    m = DELAY_AMOUNT.search(low)
    if m:
        return _task_disruption("DELAY_START", text, low, tasks, amount=_to_int(m.group(1)))
    m = DELAY_UNTIL.search(low)
    if m:
        return _task_disruption("DELAY_START", text, low, tasks, until=int(m.group(1)))

    m = SET_DURATION.search(low)
    if m:
        return _task_disruption("SET_DURATION", text, low, tasks, amount=_to_int(m.group(1)))

    return Disruption("UNKNOWN", text,
                      message="Could not recognise a disruption. Try: 'Build will take 3 hours longer'.")


def parse_disruptions(text, tasks) -> List[Disruption]:
    """One disruption per sentence; sentences are split on '.', ';' or new lines."""
    parts = [p.strip() for p in re.split(r"[.;\n]+", text) if p.strip()]
    return [parse_sentence(p, tasks) for p in parts]