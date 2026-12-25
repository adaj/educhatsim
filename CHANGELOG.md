# Changelog

## 0.7.0 (2026-12-21): recalibrated on 4 of the 7 pilot groups

The structural targets are recomputed from 4 of the 7 pilot (WoZ) groups, so that the other 3 can serve
as an out-of-sample descriptive check (CCA-Bench). This is the version to freeze before the validation
collection.

- **Targets**: `pilot_targets.json` now holds the pooled statistics of groups g1, g4, g6, g7, drawn with
  `random.Random(20261221).sample(g1..g7, 4)`, and a tolerance `band` (key renamed from
  `leave_2_out_range`; `band_method` says how it was built). With 4 groups the band is leave-1-group-out:
  leaving 2 of 4 out keeps 2 groups per subset and makes the bands far wider than with 7.
  `pilot_stats.compute_targets` picks k = 2 with 6+ groups and k = 1 with 5 or fewer.
- **Held-out check**: `tests/support/data/check_targets.json` holds the pooled statistics of g2, g3, g5.
  It is never used to tune the simulator.
- **Parameter changes** (`SimConfig`): `gap_median_s` 50 -> 65, `gap_sigma` 1.3 -> 0.95,
  `burst_gap_median_s` 12 -> 10, `max_silence_s` 150 -> 330 (the 4-group per-student rate needs the
  long-silence tail), `p_one_word` 0.2 -> 0.14, `p_opener_one_word` 0.8 -> 0.6, `lurk_cap_minutes`
  10 -> 5 (also the `Simulator` default), `addressed_boost` 3 -> 4 (presses at a holder stay answered
  with the longer gaps).
- **Coherence fixes**: a student never sends a filler (idk, refusal, backchannel, agree, hedge) right
  after their own message unless it answers someone else's turn; the turn is skipped instead (the
  0.5.0 rule had rare planner paths left). The closing headroom before a turn cap is at least 3 turns
  (propose, adjust, confirm).
- **Dyads** (the validation study's unit; the pilot pools groups of 2–4). Before, a dyad had between-speaker
  gaps about 2x the pilot's (median 40 s, p90 160 s, 112 silences over 240 s in 60 dyads) and half its
  sessions hit the time cap. Group-size awareness, with the size counting the simulated students plus the
  external participants who have written (`scheduler.group_size`):
  - per-size multipliers (`size_gap_factor` {2: 0.3, 3: 0.8}; sizes not listed: 1.0);
  - dyad silences: the cap is `max_silence_s` x `size_silence_factor` (0.35, ~115 s), broken anywhere in
    [0.5, 1] x cap (`size_silence_break_lo`), but with P = `size_long_silence_p` (0.18) a silence may run to
    `long_silence_s` (450 s), ending anywhere between the short cap and 450 s. This gives the pilot's long tail (gap p99 / max inside the band) without a
    wall at the short cap (a single ~120 s cap made p99 = max = 120 s; a single 240 s cap gave p90 176 s);
  - a skipped turn never eats the clock: the floor is re-drawn from the previous moment and kept even when
    it lands after the skipped time (`keep_redraw_from_skip`; 0.6.0 drew a fresh gap from the skipped
    time, which stacked into 2–4 min dyad silences), for up to `skip_redraw_max` (3) x group size
    consecutive skips (then the 0.6.0 rule, which guarantees progress);
  - a step needs at most 2 counted claims per KC in a dyad (`min(min_correct_claims_per_kc, max(2, n))`),
    and an agreement on the step's KC makes its speaker a step speaker (not a counted claim). Before, a
    dyad whose second student could only revoice the first one's fact (vetoed as a near-duplicate) never
    reached 2 speakers and looped on "e ai, oq a gente faz nessa?" for up to 25 min (`test_h`);
  - dyad nudges have their own singular bank (`NUDGE_LINES_DYAD`), so a stalled dyad does not repeat one
    nudge verbatim;
  - a dyad's backchannel share is capped at `dyad_backchannel_share_cap` = .07.
  Dyad tests in `tests/test_structure.py`: gap median / p90 / p95 / p99 / max and messages per session
  inside the band, one-word share and words median in the widened band, filler shares, sessions of
  25–37 min with at most 15% ending by the time cap (now ~10%), no silence beyond `long_silence_s`.
  Reported only for dyads, because a band pooled over 2–4 students does not compare: messages per student
  (a dyad covers the same content with two people: ~23 each), Gini (its maximum is .5 with two students),
  top-speaker and lurker share, P(same speaker) (~.25: the planner's same-speaker vetoes bound it, a dyad
  burst factor up to 2.8 did not move it).
- **More coherence guards** (`tests/test_defects_070.py`): (a) no "x já falou isso, concordo" in reply to
  a question; (b) never crediting a classmate with a point the speaker made first; (c) a classmate's fact
  is backed up once per student; (d) "pera achei aqui" / "olha oq diz aqui" (`MATERIAL_OPENERS`) only right
  before a fact from the speaker's own material; (e) no misconception right after one's own "essa ja foi,
  proxima"; (f) no "pq?" right after one's own line and no "e ai?" less than `own_follow_up_min_s` (60 s)
  after one's own question. A skipped turn never eats the clock: the floor is re-drawn from the previous
  moment, so in a dyad it passes to the partner. Also: a disagreement states a fact plainly (no "nada a
  ver, é como rafa falou ..."); a thought is not split when its short head would echo a classmate's line;
  the final filler gate counts content-free plans (off-task replies included) as well as wordings, and
  allows at most 3 content-free lines in any 6, off-task lines and lone openers included. Also: an open
  question (qual / oq / como / ... ou ...?) is answered, never just agreed with ("isso", "vdd", a credit
  line); a credit line ("x já falou isso, concordo") never follows one's own line, an off-task or filler
  line, or a point made more than 6 messages ago, and always backs a fact; "eu também" answers only a
  first-person off-task remark; "pera nao entendi" reacts only to a classmate's content line; once a step's
  answer was proposed or typed nobody re-posts its activity question or asks what the task is about.
  `p_one_word` 0.14 -> 0.22 (the guards drop one-word fillers). The 3-in-6 filler gate also stops a
  filler when 4 of the last 5 lines are content-free counting off-task lines and lone openers; a new
  off-task thread or a lone opener waits while 3 of the last 5 are (a reply to a classmate's off-task
  remark stays). A typo correction "*gente" is not sent in a dyad, and "a gnte" (a typo of "a gente", we)
  is no plural address. Okaying a proposed answer is never read as agreeing with an open question.
- **Test changes**: `test_2_low_and_high_conflict` averages 30 seeds instead of 6 (with 6 the low/high
  means tied after the random paths moved; with 30: low 1.30, high 1.53 voiced-and-discussed beliefs,
  0.6.0 had 1.13 / 1.83, so the high-conflict effect is smaller than before);
  `test_1_max_gap_never_exceeds_the_cap` allows `long_silence_s` for dyads.
- **Frugality**: when the final realism check replaces a dropped line with a content plan, that plan is
  worded by the realizer (content is never templated) and its record becomes the turn's record; with no
  passing wording the student stays quiet.
- **Numbers** (60 sessions per size, seeds 0..59, mock realizer): dyads gap median 19.2 s, p90 85, p95 105,
  p99 353, max 437 (all in band), 47 messages per session, 28.3 min median, 1 of 60 time caps; n = 3 gap
  p90 108 (band edge 108); n = 4 inside the band except P(same speaker) .33, lurker share .21, session
  33.9 min and answered-question rate .94. Test suite: 389 passed, 2 skipped.
- **Known gap**: P(same speaker) in the 4 calibration groups has a band .398–.406, narrower than the
  simulator's own seed-to-seed noise; reaching it would need longer same-speaker content runs, which the
  coherence rules forbid. The simulator stays at about .32–.34 (the 7-group band was .33–.40), and the test
  holds this one statistic to the widened band (`WIDENED_ONLY` in `tests/test_structure.py`).

### Final round (2026-12-22), before the Haiku dyad check

- **"e no seu?" / "vc concorda?"** (`ContentPlan.elicit`): right after one's own content line a student may
  ask the others for theirs, always from the phrase bank (`ELICIT_LINES`, `ELICIT_LINES_GROUP`). At most
  `elicit_per_student_max` (5) per student in a dyad; with 3+ people only the seeded half of the students do
  it, once each (`elicit_per_student_max_group`), which keeps the 3/4-group per-student rate in band.
- **No credit for oneself**: no "como x disse" right after one's own line; no "qual é a resposta?" or "o que
  a gente escreve?" after one's own draft; an okayed draft waits quietly until the dwell ends (off-task side
  talk allowed), and the clock jumps to the end of the wait instead of re-planning at the same instant.
- **Press cap**: at most 2 "mas pq?" per belief since its last voicing. After that the challenger restates
  their refuting point once (`restate`, `pushback`; a fact said before the voicing comes back as "como eu
  disse"), and that restatement counts as a direct challenge. In a long stall, a student challenges a
  classmate's open belief with content instead of pressing again. A holder's stance change whose
  alternative still refutes the belief becomes a hedge, never a silent flip.
- **Livelocks**: two skip-chain guards (the floor is re-drawn at most 40 x group size times at one
  instant, then the clock moves 5 s); seeds 302 (dyad) and the EN math dyad no longer loop.
- **Pooling rule** for an agreed answer uses `group_size` for every size (the dyad-only rule is gone).
- **Off-task**: with `offtask_rate` >= .25 the wide window allows 4 content-free lines in 5 (the setting
  steers the share again: .3 gives .18 against .05 at .05, 4-student groups); `p_offtask_reply` 0.55 -> 0.6.
- **Numbers** (seeds 300..359 for dyads, 0..59 for n = 3/4, template backend; suite 399 passed, 2 skipped): dyads gap median 20.1 s,
  p90 84, p99 264, max 435, P(same speaker) .325, run p95 3.0, 45.5 messages, 26.1 min, 0 of 60
  incomplete, answered-question rate .92; n = 3 P(same) .325, 32.9 min, 13 of 60 incomplete; n = 4 P(same)
  .336, 35.0 min, 14 of 60 incomplete. Pooled 3/4 test (100 sessions): per-student rate 3.87 per 10 min,
  gap p90 104, P(same) .336. Leak counts (regex): own-credit 0, "qual é a resposta" after own draft 0,
  content-free tails 4 / 1 / 1 of 60.
- **Still open**: dyad P(same speaker) .325 and run p95 3.0 (pilot .40 and 3.35+): a longer burst factor
  or more split thoughts did not move them, because the content-run cap (2) binds. The answered-question
  rate (.92-.96) stays above the pilot (.75-.80). Both are to be checked on the Haiku dyads.

### Haiku dyad review (2026-12-22): guards for the LLM path

58 Haiku dyads were reviewed (US$0.51). The fixes below are offline; each has a test in
`tests/test_defects_070_haiku.py` that uses the quoted Haiku lines.

- **Instruction leaks** ("Pedro deve responder curto (2 palavras), sem repetir mensagens anteriores."): the
  prompt-leak guard catches "<nome> deve/precisa/tem que <responder…>", "responder curto", "mensagens
  anteriores", "(N palavras)", "em N palavras" (pt and en). A hit falls back to the template line. The style
  guide says never to write about how someone should reply. "a gente deve colocar 37" stays clean.
- **Wording must carry the plan** (`coherence.content_issue`, run in `_finalize`): a fact or correct-claim line
  that asserts a same-KC misconception without its refutation ("a enzima se gasta tipo bateria", "quanto
  mais quente melhor") or drops the planned fact ("tipo é isso ai mesmo") is replaced by the template
  wording of the same plan (`content_guard`).
- **No self-address**: `strip_self_vocative` removes the speaker's own first name as an address
  ("verdade, assim caio, …" said by Caio). The concession quote drops every roster name.
- **Parrot concessions**: the concession quotes at most 7 words (was 16), and uses the plain bank when the
  quote shares more than 60% of the classmate's tokens.
- **Canned sources**: the random-exclamation off-task topic is gone; the m_enzyme_used_up counterexample
  names the amylase ("se a amilase acabasse, o biscoito ia parar de ficar mais doce").
- **Typing time**: a line of 30+ characters is not sent sooner than `len / typing_cps` (7 chars/s) after
  the previous message (`typing_min_chars`, `typing_cps`).
- **Closing**: the synthesis is one few-word gist per activity (`KC.gist` in the task files; median 26
  words with the lead, was 33). The LLM prompt asks for at most 20 words, and an LLM synthesis over 30 words
  falls back to the template one. On the last activity, once its answer is okayed, a chat that only trades
  empty lines (or outstays the dwell) goes to the closing (`planner.final_answer_idle`).
- **Small ones**: a leading "julia:" label of any roster name is stripped; a one-letter message becomes the
  template line (`one_letter_guard`); agreement leads now include exatamente, uhum, ss, faz sentido and
  com certeza.
- **Numbers** (template, same seeds): dyads gap median 20.9 s, p90 84, p99 248, 26.0 min, P(same) .322,
  0 of 60 incomplete, content-free tails 2 of 60 (was 4); n = 3 and n = 4 unchanged within noise (tails
  0 and 1). Suite: 436 passed, 2 skipped (the ping-reply test samples seeds 1-8, was 1-5, because
  fewer pings happen before the earlier closing).
- **Open**: m_hotter_faster is never assigned in a dyad. Both merged cards refute it (A has f_optimum, B has
  f_denature), and even the relaxed n = 2 rule excludes a misconception refuted by the holder's own card.
  Every one of 50 dyad seeds still gets a misconception (m_swallow_only or m_enzyme_used_up).

### Population: undergraduates (2026-12-22)

The pilot (WoZ) participants and the validation study's participants are undergraduates, so the simulated
students are too. The pt-BR and English style guides now describe an undergraduate in a casual online chat
(same register: abbreviations, "kkkk", lowercase, terse, unsure) instead of a middle/high-school teen; the
taskspec guidance says "how an undergraduate would say the fact". Off-task lines with school-age content
(mother picking them up, math homework, recess/canteen, uniform day, teacher taking a phone) were replaced by
undergraduate ones (RU/dining hall, campus bus, another course's problem set or exam, an all-nighter); topic
keys are unchanged. The prompt-leak guard also catches "como universitário" / "as a college student would".
`tests/test_population_070.py` asserts no school-age markers in the style guides and topic banks. Template
structural stats per size are unchanged within noise (n=2 gap median 20.1 s, p90 83 s; n=3/4 in band as before).
Phrase matching (`coherence.phrase_hits`) reads chat negation shorthand ("n", "nn", "ñ") as "nao", so
"a enzima n se gasta" counts as the refutation it states.

### Haiku review v3 (2026-12-25): last wording fixes before the freeze

17 real-Haiku dyads (seeds 3001–3016, 3018; US$ 0.16) on f66cef0: truncated concessions 0/18, invented
interface claims 0/18. Remaining defects fixed here, offline:
- **Interface answers** only while the interface question is open: a later classmate line that asks something
  ("?"), proposes, or addresses someone blocks the answer ("70%, e vc?" -> "a tela n rola pra mim"). Interface
  answers are own-screen reports or tries, with no "sei la" (which counted as idk text).
- **Proposals (draft / closing propose)** never assert a misconception without its refutation
  (`content_issue` reason `draft_asserts_misconception`); the template proposal replaces the wording.
- **Concession quotes**: the question check reads the original line (trailing "?" included) and a line opening
  like a question ("pq ...", "como ...") counts as one; a hypothetical quote ("se ...") keeps its refuting tail
  ("... e nao para") or is not quoted; fact paraphrases only from facts already said in the chat.
- **Forced wrap-up**: a better proposer who has gone quiet (none of the last 6 student lines) no longer blocks
  the closing until the time cap.
- Shorter closing leads (pt-BR). `test_6_presses_get_answered` press-count floor 20 -> 15 (sample count, not
  the rate under test).

### Haiku review v2 (2026-12-23): truncated concessions, interface claims

A confirmation run (30 dyads, Haiku, seeds 2001-2030, US$ 0.28) cleared the earlier defects (instruction leaks,
self-vocatives, fact-vs-label contradictions, fast typing, school-age markers) but showed one regression and one
risk, both fixed offline:

- **Truncated concessions.** The 7-word quote cap cut the classmate's refuting clause mid-way ("ah, se a amilase
  acabasse o biscoito ia, faz sentido"), which reads as confirming the belief. A concession now quotes only a
  whole clause of at most 12 words (`reason_clause(whole_only=True)`), never a question; otherwise it names the
  reason with the shortest chat paraphrase of a fact that refutes the conceded belief (the one sharing most words
  with the refuting line), and the plain bank only when there is none. `CONCEDE_MAX_OVERLAP` 0.6 -> 0.85, so a
  whole short clause may be quoted but (nearly) the whole line may not.
- **Interface claims.** Students invented, mutually contradicting claims about how the system works ("a barrinha n
  salva sozinha" / "acho q salva sozinho"), which could mislead a real participant. Interface answers (pt-BR and
  English banks and the LLM instruction) are now unsure answers or own-screen reports, never system claims.
- Dyad `size_long_silence_p` 0.18 -> 0.2 (the dyad gap p99 had slipped to 242 s, band 244-378).
- Tests: `tests/test_defects_070_haiku_v2.py`; `test_r3_concession_follows_a_refuting_move_and_quotes_the_reason`
  now expects the whole clause.

## 0.6.0 (2026-12-05): renamed to EduChatSim

The package formerly called `collabsim` is now `educhatsim` (import `educhatsim`, CLI
`python -m educhatsim`). The new name avoids a clash with an unrelated project of the same old name.
Behaviour is unchanged from 0.5.3.

- Environment variables are now `EDUCHATSIM_*`; the old `COLLABSIM_*` names are still read as a
  fallback until 0.7.
- `CollabSimError` is now `EduChatSimError`.

## 0.5.3 (2026-10-20): first public release

EduChatSim simulates small-group student chats (2–10 students) working on a jigsaw task, as a Python
package a UI imports directly. Code decides every epistemic event (turn-taking, what each student knows or
believes, what each turn says, when a misconception changes); Claude Haiku (`claude-haiku-5-5`) only words
the turns.

### Features
- **State-based simulation**: jigsaw cards, KC mastery, misconceptions and affect per student; content
  plans per turn; learning rules for when a held belief is given up (a refuting fact, claim or
  counterexample, with the reason quoted in the concession).
- **Pilot-calibrated structure**: turn-taking, message lengths, gaps, same-speaker runs, lurking and
  filler shares are calibrated against aggregate statistics of a private pilot corpus of pt-BR student
  chats (groups of 2–4); only aggregates ship (`tests/support/data/pilot_targets.json`).
- **Guards**: an evidence-required leak guard (students never say what they do not know), plus
  repetition, prompt-label, framing, belief, attribution and coherence guards, all logged in `record()`.
- **Realism controls**: off-task threads, typos and corrections, split messages at clause boundaries,
  questions and answers, name addressing, dyad-aware address, silences capped at 150 s, minimum time per
  activity, a closing write-up the group okays.
- **External participants**: people or bots relayed by a UI join the chat; their messages are
  interpreted into content plans and reach the students only through what they say.
- **Backends**: `llm` (Anthropic API, Haiku only), `mock` (the full LLM pipeline against a deterministic
  offline stand-in; free), `template` (no LLM at all). Optional persistent response cache.
- **Languages**: pt-BR (default, the calibration language) and English. Two library tasks
  (`sci-enzyme-01`, `math-ratio-01`); custom tasks as TaskSpec dicts, with validation and Haiku drafting.
- **CLI**: `python -m educhatsim check | try | batch` (a batch prints a cost estimate from a free dry run
  before it starts).

### API
- `Simulator(api_key=None, backend="llm", cache_dir=None, ...)`: `options()`, `list_tasks()`,
  `get_task()`, `validate_task()`, `draft_task()`, `new_session(**SessionConfig)`, `check_connection()`,
  `sessions()` / `get_session()` / `reap()` / `close()`.
- `SessionConfig`: `n_students`, `task`, `language`, `seed`, `participants`, `pacing` (`realtime` /
  `manual`), `speed`, `traits`, `offtask_rate`, `time_of_day`, `pace` (`pilot` / `brisk`),
  `target_minutes`, `conflict` (`low` / `normal` / `high`), `max_minutes`, `end_on_complete`,
  `max_student_turns`. Unknown fields raise `ValueError`.
- `Session`: `roster`, `participants`, `start()`, non-blocking `poll(after)`, `say(text, sender)`,
  `add_participant()`, `pause()` / `resume()` / `set_speed()` / `stop()` / `close()`, `step()` /
  `run_to_end()`, `record()` (full research record), `usage()` (calls, tokens, `usd` billed, `est_usd`
  priced at Haiku rates), `events()`.
- `SimEvent` (frozen pydantic model), `TaskSpec`, `ParticipantSpec`; errors `EduChatSimError`,
  `BackendUnavailable`, `CapacityError`. Background failures (billing, auth, rate limit, connection)
  end the session with `status == "error"` and a readable message instead of raising.

Earlier versions were internal pre-releases.
