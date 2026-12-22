"""0.7.0 guards from the review of 58 Haiku dyads (offline: the guard functions are tested with the quoted
Haiku lines; whole-session rules on template / mock sessions).

1 instruction leak ("Pedro deve responder curto (2 palavras), sem repetir mensagens anteriores.");
2 a fact / correct-claim line that states the opposite of its plan or drops the fact;
3 a student addressing themselves by name ("verdade, assim caio, ..." said by Caio);
4 parrot concessions (the classmate's whole sentence + "faz sentido entao");
5 the random-exclamation off-task topic and the "se ela acabasse o biscoito" counterexample;
6 typing time for long lines; 7 closing length and the empty tail before it;
8 "julia:" speaker labels, one-letter messages, agreement leads.
"""
from types import SimpleNamespace

import pytest

from educhatsim.lang import pt_br
from educhatsim.llm.realizer import CLOSING_MAX_WORDS
from educhatsim.models import load_task
from educhatsim.models.message import ContentPlan
from educhatsim.models.rng import RNG
from educhatsim.sim import Simulation, offtask, promptleak
from educhatsim.sim.coherence import content_issue
from educhatsim.sim.config import SimConfig
from educhatsim.sim.content import strip_self_vocative
from educhatsim.sim.realizer import CONCEDE_QUOTE_MAX_WORDS, concede_line, established_lines

ENZ = "sci-enzyme-01"
NAMES = {"s1": "Pedro", "s2": "Julia"}


@pytest.fixture(scope="module")
def task():
    return load_task(ENZ, language="pt-BR")


# 1 ------------------------------------------------------------------ instruction leak
@pytest.mark.parametrize("line", [
    "Pedro deve responder curto (2 palavras), sem repetir mensagens anteriores.",
    "responder curto, sem repetir mensagens anteriores",
    "ok (3 palavras)",
    "Julia precisa responder curto",
])
def test_instruction_lines_are_flagged(line):
    assert promptleak.hits(line, NAMES), line


@pytest.mark.parametrize("line", [
    "a gente deve colocar 37", "deve ser 37 graus", "acho que deve ser isso",
    "pedro vc leu o card?", "a amilase funciona melhor perto de 37",
])
def test_ordinary_chat_is_not_flagged(line):
    assert not promptleak.hits(line, NAMES), line


def test_style_guide_forbids_writing_about_how_to_reply():
    assert "isso é instrução" in pt_br.STYLE_GUIDE


# 8 ------------------------------------------------------------------ speaker labels
def test_speaker_label_of_any_roster_name_is_flagged_and_stripped():
    assert "speaker_label" in promptleak.hits("julia: acho que é 37", NAMES, speaker="s1")
    assert promptleak.strip("julia: acho que é 37", NAMES, speaker="s1") == "acho que é 37"


# 2 ------------------------------------------------------------------ fact presence / polarity
def _fact_plan(fid, kc):
    return ContentPlan(act="on_task_claim", kc=kc, claim="fact", fact_ids=[fid])


@pytest.mark.parametrize("fid,kc,line", [
    ("f_reuse", "kc_reuse", "acho que a enzima se gasta tipo bateria"),
    ("f_optimum", "kc_temp", "tipo, quanto mais quente melhor, né? ou nao"),
])
def test_fact_line_asserting_the_misconception_is_rejected(task, fid, kc, line):
    kc = task.fact(fid).kc
    ci = content_issue(task, _fact_plan(fid, kc), line)
    assert ci and ci["reason"] == "claim_asserts_misconception", (line, ci)


def test_fact_line_without_the_fact_is_rejected(task):
    ci = content_issue(task, _fact_plan("f_optimum", task.fact("f_optimum").kc), "tipo é isso ai mesmo")
    assert ci and ci["reason"] == "fact_missing"


@pytest.mark.parametrize("fid,line", [
    ("f_reuse", "a enzima nao se gasta, faz milhares"),
    ("f_optimum", "a amilase funciona melhor perto de 37"),
])
def test_correct_fact_lines_pass(task, fid, line):
    assert content_issue(task, _fact_plan(fid, task.fact(fid).kc), line) is None


def test_every_card_chat_phrasing_passes_its_own_check(task):
    for f in task.facts:
        for line in f.chat:
            assert content_issue(task, _fact_plan(f.id, f.kc), line) is None, (f.id, line)


# 3 ------------------------------------------------------------------ self vocative
@pytest.mark.parametrize("line,own,expected", [
    ("verdade, assim caio, se a amilase acabasse parava", "Caio", "verdade, assim, se a amilase acabasse parava"),
    ("Caio, vc viu?", "Caio", "vc viu?"),
    ("caiozinho falou", "Caio", "caiozinho falou"),
    ("verdade julia", "Caio", "verdade julia"),
])
def test_own_name_is_removed_as_an_address(line, own, expected):
    assert strip_self_vocative(line, own)[0] == expected


# 4 ------------------------------------------------------------------ parrot concession
def _msg(speaker, text, **plan):
    return SimpleNamespace(speaker=speaker, text=text, plan=ContentPlan(act="on_task_claim", **plan), t=0.0)


def test_concession_quotes_at_most_a_short_gist_and_never_the_whole_line(task):
    peer = "mas se a amilase acabasse o biscoito ia parar de ficar mais doce na boca e nao para"
    st = SimpleNamespace(messages=[_msg("s2", peer)])
    plan = ContentPlan(act="agree", concedes="m_enzyme_used_up", reason_turn=0, anchor_turn=0)
    for seed in range(30):
        line = concede_line(task, plan, RNG(seed), NAMES, st=st)
        assert peer not in line
        quoted = set(line.split()) & set(peer.split())
        assert len(quoted) <= CONCEDE_QUOTE_MAX_WORDS, line


def test_concession_drops_the_speakers_own_name_from_the_quote(task):
    st = SimpleNamespace(messages=[_msg("s2", "pedro, se ela acabasse o biscoito ia parar")])
    plan = ContentPlan(act="agree", concedes="m_enzyme_used_up", reason_turn=0, anchor_turn=0)
    for seed in range(20):
        assert "pedro" not in concede_line(task, plan, RNG(seed), NAMES, st=st).lower()


# 5 ------------------------------------------------------------------ canned sources
def test_no_random_exclamation_topic():
    assert "random_omg" not in offtask.TOPIC_IDS
    assert not any("exclama" in str(v) for v in getattr(pt_br, "TOPICS", {}).values()) \
        if isinstance(getattr(pt_br, "TOPICS", None), dict) else True


def test_counterexample_names_the_amylase_not_a_dangling_pronoun(task):
    m = next(m for m in task.misconceptions if m.id == "m_enzyme_used_up")
    assert all("se ela acabasse" not in c and "acabasse o biscoito" not in c for c in m.counterexample)


# 6 / 7 --------------------------------------------------------------- whole sessions
@pytest.fixture(scope="module")
def dyads(task):
    out = []
    for seed in range(300, 316):
        sim = Simulation(task, seed, n_students=2)
        sim.run()
        out.append(sim)
    return out


def test_long_lines_are_not_typed_faster_than_typing_cps(dyads):
    cfg = SimConfig()
    for sim in dyads:
        msgs = sim.state.messages
        for prev, m in zip(msgs, msgs[1:]):
            if m.kind != "student" or len(m.text) < cfg.typing_min_chars:
                continue
            if m.t >= sim.stop_t - 1e-6:
                continue
            assert m.t - prev.t >= len(m.text) / cfg.typing_cps - 1e-6, (sim.state.seed, m.id, m.text)


def test_template_closing_proposal_is_short(task, dyads):
    """One few-word gist per activity (KC.gist): ~20 words of content plus a short lead ("pra fechar: ")."""
    import statistics
    n = [len(m.text.split()) for sim in dyads for m in sim.state.messages
         if m.plan is not None and m.plan.closing == "propose"]
    assert n and statistics.median(n) <= 27 and max(n) <= CLOSING_MAX_WORDS + 4, n


def test_every_kc_has_a_short_gist():
    for tid in ("sci-enzyme-01", "math-ratio-01"):
        for lang in ("pt-BR", "en"):
            for k in load_task(tid, language=lang).kcs:
                assert k.gist and all(len(g.split()) <= 8 for g in k.gist), (tid, lang, k.id)


def test_short_established_lines_keep_one_point_per_kc(task):
    ideas = [k.id for g in task.gold for k in g.key_ideas]
    for seed in range(20):
        full = established_lines(task, ideas, RNG(seed))
        short = established_lines(task, ideas, RNG(seed), short=True)
        assert sum(len(s.split()) for s in short) <= sum(len(s.split()) for s in full)
        assert len(short) <= len({k.kc for g in task.gold for k in g.key_ideas})


def test_no_tail_of_four_content_free_lines_before_the_closing(dyads):
    from educhatsim.sim.planner import is_content_free
    for sim in dyads:
        msgs = [m for m in sim.state.messages if m.kind == "student" and m.plan is not None]
        idx = next((i for i, m in enumerate(msgs) if m.plan.closing == "propose"), None)
        if idx is None:
            continue
        tail = 0
        for m in reversed(msgs[:idx]):
            if not is_content_free(m.plan):
                break
            tail += 1
        assert tail < 4, (sim.state.seed, [m.text for m in msgs[idx - tail:idx]])


# 8 ------------------------------------------------------------------ one letter, agreement leads
def test_no_one_letter_messages(dyads):
    import re
    for sim in dyads:
        for m in sim.state.messages:
            core = re.sub(r"[\W_]", "", m.text)
            assert len(core) > 1 or core.isdigit(), (sim.state.seed, m.text)


@pytest.mark.parametrize("lead", ["exatamente", "uhum", "ss", "faz sentido", "com certeza", "isso"])
def test_agreement_leads_are_recognised(lead):
    assert pt_br.AGREE_LEAD_RE.match(lead + " acho que sim")
