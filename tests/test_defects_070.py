"""0.7.0 coherence guards and dyad pacing (template backend; found by the skeptical review of 0.7.0-rc).

(a) no "x já falou isso, concordo" in reply to a question;
(b) a student never credits a classmate with a point the student made first;
(c) a student backs up the same classmate fact at most once;
(d) "pera achei aqui" / "olha oq diz aqui" only right before a fact from the speaker's own material;
(e) right after "essa ja foi, proxima" the same student does not reopen the step with a misconception;
(f) no "pq?" right after one's own line, no "e ai?" seconds after one's own question;
(g) dyads: the size-aware gap / silence cap (unchanged for 3+ students); dyad session ends are checked in
    tests/test_structure.py.
"""
import re
from collections import Counter

import pytest

from educhatsim.lang.pt_br import MATERIAL_OPENERS
from educhatsim.models import load_task
from educhatsim.sim import Simulation
from educhatsim.sim.config import SimConfig
from educhatsim.sim.content import message_facts

TASKS = ("sci-enzyme-01", "math-ratio-01")
SEEDS = range(40)


def _sessions(n):
    out = []
    for seed in SEEDS:
        sim = Simulation(load_task(TASKS[seed % 2], language="pt-BR"), seed, n_students=n)
        sim.run()
        out.append(sim)
    return out


@pytest.fixture(scope="module", params=[2, 4], ids=["dyad", "four"])
def runs(request):
    return _sessions(request.param)


def _students(sim):
    st = sim.state
    return [m for m in st.messages if st.is_student(m.speaker)]


def _is_credit(m):
    return m.plan is not None and m.plan.revoice and re.search(r"falou|disse|igual|certo nessa", m.text.lower())


def test_a_no_agreeing_with_a_question(runs):
    bad = []
    for sim in runs:
        ms = _students(sim)
        for prev, m in zip(ms, ms[1:]):
            if _is_credit(m) and prev.speaker != m.speaker and prev.text.rstrip().endswith("?"):
                bad.append((prev.text, m.text))
    assert not bad, bad[:3]


def test_b_never_credits_a_peer_with_own_point(runs):
    bad = []
    for sim in runs:
        st, task = sim.state, sim.task
        for m in _students(sim):
            if not _is_credit(m):
                continue
            facts = set(m.plan.fact_ids)
            first = next((x for x in st.messages if x.id < m.id and facts & message_facts(task, x)), None)
            if first is not None and first.speaker == m.speaker:
                bad.append(m.text)
    assert not bad, bad[:3]


def test_c_one_back_up_per_fact(runs):
    bad = []
    for sim in runs:
        for sid in sim.state.roster:
            c = Counter(f for m in _students(sim) if m.speaker == sid and (m.plan.reference or m.plan.revoice)
                        for f in m.plan.fact_ids if f not in sim.state.student(sid).shared_facts)
            bad += [(sid, f, k) for f, k in c.items() if k > 1]
    assert not bad, bad[:3]


def test_d_material_opener_precedes_own_fact(runs):
    mat = set(MATERIAL_OPENERS)
    bad, seen = [], 0
    for sim in runs:
        ms = _students(sim)
        for m, nxt in zip(ms, ms[1:]):
            if m.text.strip().lower() in mat:
                seen += 1
                own = sim.state.student(m.speaker).known_facts
                if not (nxt.speaker == m.speaker and nxt.plan.claim == "fact" and set(nxt.plan.fact_ids) & set(own)):
                    bad.append((m.text, nxt.text))
    assert not bad, bad[:3]


def test_e_no_misconception_right_after_own_step_move(runs):
    bad = []
    for sim in runs:
        ms = _students(sim)
        for i, m in enumerate(ms):
            if m.plan.step_move:
                nxt = next((x for x in ms[i + 1:] if x.speaker == m.speaker), None)
                if nxt is not None and nxt.plan.claim == "misconception" and not nxt.plan.pushback:
                    bad.append((m.text, nxt.text))
    assert not bad, bad[:3]


def test_f_no_self_press_or_instant_follow_up(runs):
    cfg = SimConfig()
    bad = []
    for sim in runs:
        ms = _students(sim)
        for prev, m in zip(ms, ms[1:]):
            if prev.speaker != m.speaker or m.plan.nudge or m.plan.closing:
                continue
            if m.plan.act == "press" or (m.plan.follow_up and m.t - prev.t < cfg.own_follow_up_min_s):
                bad.append((prev.text, m.text))
    assert not bad, bad[:3]


def test_g_size_factor_only_below_size_ref():
    cfg = SimConfig()
    assert cfg.size_factor(3, cfg.size_gap_exponent) == 1.0 and cfg.size_factor(10, cfg.size_gap_exponent) == 1.0
    assert 0.2 < cfg.size_factor(2, cfg.size_gap_exponent) < 0.5
    cap = cfg.max_silence_s * cfg.size_factor(2, cfg.size_silence_exponent)
    assert 100.0 <= cap <= 200.0          # a dyad's silence cap sits between the pilot's gap p95 and p99
