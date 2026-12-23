"""0.7.0, Haiku review v2: concessions never quote a cut clause or a question; interface answers never assert
how the system works."""
import re

from educhatsim.models import load_task
from educhatsim.sim import realizer as rz
from educhatsim.lang import pt_br

TASK = load_task("sci-enzyme-01", language="pt-BR")


def test_whole_only_refuses_cut_clause():
    long = "se a enzima fosse gastando tipo combustível ela ia acabar rapidinho e a digestão parava no meio"
    assert rz.reason_clause(TASK, long, {}, max_words=10, whole_only=True) == ""
    assert rz.reason_clause(TASK, long, {}, max_words=10) != ""          # the default path still truncates


def test_whole_only_keeps_short_gist():
    short = "a enzima nao se gasta"
    assert rz.reason_clause(TASK, short, {}, max_words=10, whole_only=True) == short


SYSTEM_CLAIM = re.compile(r"salva sozinh|n[aã]o salva|salvou quando|saves by itself|saved when|botão de enviar no canto|"
                          r"primeira aba|aparece depois que", re.I)


def test_interface_answers_make_no_system_claims():
    for bank in (pt_br.INTERFACE_ANSWERS, rz.INTERFACE_ANSWERS):
        for lines in bank.values():
            for line in lines:
                assert not SYSTEM_CLAIM.search(line), line
