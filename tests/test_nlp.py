from models import load_tasks_from_csv
from nlp import parse_sentence, parse_disruptions

TASKS = load_tasks_from_csv("data/sample_project.csv")


def test_extend_duration():
    d = parse_sentence("Build will take 3 hours longer", TASKS)
    assert (d.kind, d.task_id, d.amount) == ("EXTEND_DURATION", "T2", 3)


def test_block_range():
    d = parse_sentence("I am unavailable from hour 10 to hour 14", TASKS)
    assert (d.kind, d.start, d.end) == ("BLOCK_TIME", 10, 14)


def test_delay_until():
    d = parse_sentence("Build cannot start until hour 12", TASKS)
    assert (d.kind, d.task_id, d.until) == ("DELAY_START", "T2", 12)


def test_typo_in_task_name():
    d = parse_sentence("Buid will take 3 hours longer", TASKS)
    assert d.task_id == "T2"


def test_unrelated_sentence_is_unknown():
    assert parse_sentence("Please order lunch", TASKS).kind == "UNKNOWN"


def test_unknown_task_is_unknown():
    assert parse_sentence("Deploy will take 3 hours longer", TASKS).kind == "UNKNOWN"


def test_two_tasks_in_one_sentence_is_ambiguous():
    assert parse_sentence("Build and Test will take 3 hours longer", TASKS).kind == "UNKNOWN"


def test_zero_hours_rejected():
    assert parse_sentence("Build will take 0 hours longer", TASKS).kind == "UNKNOWN"


def test_two_sentences_give_two_disruptions():
    ds = parse_disruptions("Build will take 3 hours longer. I lost 4 hours at hour 10", TASKS)
    assert [d.kind for d in ds] == ["EXTEND_DURATION", "BLOCK_TIME"]