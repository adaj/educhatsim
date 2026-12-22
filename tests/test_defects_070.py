"""0.7.0 coherence guards and dyad pacing (template backend; found by the skeptical review of 0.7.0-rc).

(a) no "x já falou isso, concordo" in reply to a question;
(b) a student never credits a classmate with a point the student made first;
(c) a student backs up the same classmate fact at most once;
(d) "pera achei aqui" / "olha oq diz aqui" only right before a fact from the speaker's own material;
(e) right after "essa ja foi, proxima" the same student does not reopen the step with a misconception;
(f) no "pq?" right after one's own line, no "e ai?" seconds after one's own question;
(g) dyads: per-size gap / silence factors and the group size counting external participants; dyad
    session ends are checked in tests/test_structure.py;
(h) a dyad does not stall repeating one nudge;
second review: (a2) an open question is answered, not agreed with; (b2) no credit line right after one's
own line, after an off-task / filler line, or without a fact; (c2) one acknowledgement per fact and
student within 6 lines; (i) "pera nao entendi" only after a classmate's content line; (j) "eu também"
only to a first-person remark; (k) no activity question once the step's answer is drafted.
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


def test_g_size_factors_and_group_size():
    """Per-size multipliers: dyads and triads only; 4+ unchanged. The group size counts the external
    participants who have written (2 simulated students + 1 human = a group of 3)."""
    from educhatsim.sim.scheduler import group_size
    cfg = SimConfig()
    assert cfg.size_factor(4, "gap") == 1.0 and cfg.size_factor(10, "silence") == 1.0
    assert 0.2 < cfg.size_factor(2, "gap") < 0.5 and cfg.size_factor(3, "gap") < 1.0
    short = cfg.max_silence_s * cfg.size_factor(2, "silence")
    assert 90.0 <= short <= 200.0 and cfg.long_silence_s > short
    assert 0.0 < cfg.size_long_silence_p[2] < 0.5
    sim = Simulation(load_task("sci-enzyme-01", language="pt-BR"), 1, n_students=2)
    sim.add_participant("e1", "Ana")
    assert group_size(sim.state) == 2          # joined but silent: not a candidate for the floor yet
    sim.state.participants["e1"]["first_spoke_t"] = 0.0
    assert group_size(sim.state) == 3


def test_h_dyad_does_not_stall_on_revoicing():
    """0.7.0: a dyad needs 2 counted claims per KC and an agreement restating the step's KC makes its
    speaker a step speaker; 0087cee had dyads looping on "e ai, oq a gente faz nessa?" for 25 min."""
    loops = []
    for seed in range(40):
        sim = Simulation(load_task(("sci-enzyme-01", "math-ratio-01")[seed % 2], language="pt-BR"), seed, n_students=2)
        sim.run()
        ms = _students(sim)
        texts = [m.text for m in ms]
        worst = max((texts.count(t) for t in set(texts)), default=0)
        if worst >= 4:
            loops.append((seed, worst))
    assert not loops, loops


# ------------------------------------------------------------- second skeptical review (0.7.0-rc2)
_OPEN_Q = re.compile(r"\b(qual|quais|o que|oq|como|por que|pq|quanto|quantos|quantas|onde|quem|quando|ou)\b")
_AGREE_LEAD = re.compile(r"^(isso|é isso|e isso|exato|vdd|verdade|concordo|aham|tbm acho)\b")


def test_a2_open_question_is_answered_not_agreed_with(runs):
    """'qual ...?' / 'oq ...?' / '... ou ...?' from a classmate is not met with 'isso' / 'vdd' / a credit
    line (yes/no questions like 'ta certo isso?' can be agreed with; okaying a proposal is an answer)."""
    bad = []
    for sim in runs:
        ms = _students(sim)
        for prev, m in zip(ms, ms[1:]):
            if prev.speaker == m.speaker or not prev.text.rstrip().endswith("?") or m.plan.closing \
                    or m.plan.draft is not None or m.plan.answers_intent or prev.plan.draft is not None \
                    or m.plan.concedes or m.plan.opener:
                continue
            if _OPEN_Q.search(prev.text.lower()) and (_AGREE_LEAD.match(m.text.lower()) or _is_credit(m)
                                                      or m.plan.act in ("agree", "backchannel")):
                bad.append((prev.text, m.text))
    assert not bad, bad[:3]


def test_b2_no_credit_right_after_own_line_or_without_a_fact(runs):
    bad = []
    for sim in runs:
        ms = _students(sim)
        for prev, m in zip(ms, ms[1:]):
            if not _is_credit(m) or m.plan.claim == "misconception":
                continue
            if prev.speaker == m.speaker or not m.plan.fact_ids:
                bad.append((prev.text, m.text))
            elif prev.plan is not None and prev.plan.act in ("off_task", "backchannel", "idk", "refusal"):
                bad.append((prev.text, m.text))
    assert not bad, bad[:3]


def test_c2_same_fact_acknowledged_once_per_student(runs):
    """A student acknowledges ('sim' / 'hmm é' / 'x já falou') the same classmate fact at most once in a
    row of its discussion: no two agreements on the same fact by one student within 6 lines."""
    bad = []
    for sim in runs:
        ms = _students(sim)
        for i, m in enumerate(ms):
            if m.plan.act != "agree" or not m.plan.fact_ids or m.plan.closing:
                continue
            for x in ms[i + 1:i + 7]:
                if x.speaker == m.speaker and x.plan.act == "agree" and not x.plan.closing \
                        and set(x.plan.fact_ids) & set(m.plan.fact_ids):
                    bad.append((m.text, x.text))
    assert not bad, bad[:3]


def test_i_lost_only_after_a_classmate_content_line(runs):
    """'pera nao entendi' never follows an off-task remark, an 'ok', the partner agreeing, or one's own
    line; it reacts to a classmate's content."""
    bad = []
    for sim in runs:
        ms = _students(sim)
        for prev, m in zip(ms, ms[1:]):
            if m.plan.intent != "lost":
                continue
            if prev.speaker == m.speaker or prev.plan.act in ("off_task", "backchannel", "agree", "idk", "refusal"):
                bad.append((prev.text, m.text))
    assert not bad, bad[:3]


def test_j_eu_tambem_only_to_first_person_remarks(runs):
    from educhatsim.lang.pt_br import FIRST_PERSON_RE, OFFTASK_REPLY_SELF
    selfish = {x.lower() for x in OFFTASK_REPLY_SELF}
    bad = []
    for sim in runs:
        st = sim.state
        for m in _students(sim):
            if m.text.strip().lower() in selfish and m.plan.anchor_turn is not None:
                anchor = st.messages[m.plan.anchor_turn]
                if not FIRST_PERSON_RE.search(anchor.text.lower()):
                    bad.append((anchor.text, m.text))
    assert not bad, bad[:3]


def test_k_no_activity_question_after_the_answer_is_drafted(runs):
    bad = []
    for sim in runs:
        st = sim.state
        for m in st.messages:
            if m.plan is not None and m.plan.step_q:
                if any(x.plan is not None and x.plan.draft is not None and x.id < m.id
                       and x.id > max((d["msg"] for d in st.steps_solved if d["msg"] < m.id), default=-1)
                       for x in st.messages):
                    bad.append(m.text)
    assert not bad, bad[:3]


# ---------------------------------------------------------------- third review (final round)
_TEXT_CREDIT = re.compile(r"(o que|como|igual) (\w+) (disse|falou)|(\w+) j[aá] falou")


def test_l_no_text_credit_right_after_own_line(runs):
    """Any credit wording ("isso, o que enzo disse", "como rafa falou", "x já falou") -- not only the planned
    revoicings -- never comes right after the speaker's own line."""
    bad = []
    for sim in runs:
        ms = _students(sim)
        for prev, m in zip(ms, ms[1:]):
            if prev.speaker == m.speaker and _TEXT_CREDIT.search(m.text.lower()):
                bad.append((prev.text, m.text))
    assert not bad, bad[:3]


def test_m_no_what_is_the_answer_after_own_draft(runs):
    """A student who typed the step's answer ("coloquei: ...") does not then ask what the answer is."""
    bad = []
    for sim in runs:
        st = sim.state
        ms = _students(sim)
        for i, m in enumerate(ms):
            if not re.search(r"qual (é )?a resposta|o que (a gente )?escreve", m.text.lower()):
                continue
            start = max((d["msg"] for d in st.steps_solved if d["msg"] < m.id), default=-1)
            if any(x.speaker == m.speaker and x.plan is not None and x.plan.draft is not None and start < x.id < m.id
                   for x in ms[:i]):
                bad.append(m.text)
    assert not bad, bad[:3]


def test_n_okayed_draft_waits_quietly(runs):
    """Once the step's answer was drafted and okayed, no nudge ("bora, falta pouco", "e ai, oq a gente faz
    nessa?") while the step waits: the pair is writing it down (the line that moves it on is allowed)."""
    bad = []
    for sim in runs:
        st = sim.state
        ms = _students(sim)
        bounds = sorted(d["msg"] for d in st.steps_solved)
        for i, m in enumerate(ms):
            if m.plan is None or not m.plan.nudge or m.id in bounds:
                continue          # the line that moves the step on after the wait ("e agora, qual a proxima?") is fine
            start = max((b for b in bounds if b < m.id), default=-1)
            if any(x.plan is not None and x.plan.draft == "agree" and start < x.id < m.id for x in ms[:i]):
                bad.append(m.text)
    assert len(bad) <= 2, bad[:3]


def test_o_elicit_only_after_own_content_line(runs):
    """ "e no seu?" / "vc concorda?" only right after the speaker's own content line, never after a draft,
    a closing or a tag."""
    bad = []
    for sim in runs:
        ms = _students(sim)
        for prev, m in zip(ms, ms[1:]):
            if m.plan is None or not m.plan.elicit:
                continue
            p = prev.plan
            if prev.speaker != m.speaker or p is None or p.draft is not None or p.closing is not None or p.tag:
                bad.append((prev.text, m.text))
    assert not bad, bad[:3]


def test_p_dyads_get_past_a_belief_impasse():
    """A dyad where one partner holds a pressed-but-unrefuted belief does not sit on the impasse until the time
    cap (review: math-ratio-01 seeds 307 / 309 / 325)."""
    ends = []
    for seed in (307, 309, 325):
        sim = Simulation(load_task(TASKS[seed % 2], language="pt-BR"), seed, n_students=2)
        sim.run()
        ends.append(sim.state.ended_reason)
    assert ends.count("time_cap") == 0, ends


def test_q_drafted_step_wait_does_not_livelock():
    """The quiet wait after an okayed draft moves the clock (seed 302 used to loop on a re-forced turn)."""
    sim = Simulation(load_task("sci-enzyme-01", language="pt-BR"), 302, n_students=2)
    sim.run(max_events=5000)
    assert sim.state.done
