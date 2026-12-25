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


# ---------------------------------------------------------------- Haiku review v3
from educhatsim.models.message import ContentPlan
from educhatsim.sim import coherence


def test_v3_question_start_counts_as_question():
    assert rz._QUESTION_START_RE.match("pq o acucar refinado dissolve mais rapido que o cubo")
    assert not rz._QUESTION_START_RE.match("as enzimas nao se gastam")


def test_v3_draft_asserting_a_misconception_is_flagged():
    plan = ContentPlan(act="on_task_claim", claim="correct", kc="kc_enzyme", is_correct=True,
                       draft="a amilase quebra o amido e nao se gasta")
    ci = coherence.content_issue(TASK, plan, "a amilase vai sendo gasta enquanto quebra o amido, tipo combustível")
    assert ci is not None and ci["reason"] == "draft_asserts_misconception"
    assert coherence.content_issue(TASK, plan, "a amilase quebra o amido e nao se gasta") is None


def test_v3_no_interface_answer_after_an_unrelated_line():
    """3011: "confiança eu tô uns 70% nessa, e vc manu?" -> "a tela n rola pra mim": an interface question older
    than a classmate's later, unrelated line is no longer answered."""
    from educhatsim.sim import Simulation
    from tests.conftest import add_student
    sim = Simulation(load_task("sci-enzyme-01", language="pt-BR"), 1, n_students=3)
    st = sim.state
    a, b, c = st.students
    q = add_student(st, a.id, ContentPlan(act="interface", intent="scroll"))
    conf = add_student(st, b.id, ContentPlan(act="on_task_claim", claim="correct", kc="kc_enzyme", is_correct=True,
                                             addressee=a.id))
    conf.text = "confiança eu tô uns 70% nessa, e vc manu?"
    sim.planner.cfg.p_answer_interface = 1.0
    assert sim.planner._answer_interface(st, c, sim.rngs["sched"]) is None
    # still the latest classmate line: answered
    add_student(st, a.id, ContentPlan(act="interface", intent="scroll"))
    p = sim.planner._answer_interface(st, c, sim.rngs["sched"])
    assert p is not None and p.answers_intent
