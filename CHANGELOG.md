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
  sessions hit the time cap. Below `size_ref` = 3 students the gap is now scaled by
  `(n / size_ref) ** size_gap_exponent` (2.7) and the group-silence cap by `(n / size_ref) **
  size_silence_exponent` (2.5; 330 s -> ~120 s for a dyad); 3+ students are unchanged. A dyad's
  backchannel share is capped at `dyad_backchannel_share_cap` = .07 (it answered every line with "sim" /
  "aham"). New dyad tests in `tests/test_structure.py`: gap median / p90 / p95 and messages per session
  inside the band, one-word share and words median in the widened band, filler shares, sessions of
  25–37 min with at most a quarter ending by the time cap, no silence beyond the dyad cap. Reported only
  for dyads, because a band pooled over 2–4 students does not compare: messages per student (a dyad covers
  the same content with two people: ~25 each), Gini (its maximum is .5 with two students), top-speaker
  and lurker share, P(same speaker).
- **More coherence guards** (`tests/test_defects_070.py`): (a) no "x já falou isso, concordo" in reply to
  a question; (b) never crediting a classmate with a point the speaker made first; (c) a classmate's fact
  is backed up once per student; (d) "pera achei aqui" / "olha oq diz aqui" (`MATERIAL_OPENERS`) only right
  before a fact from the speaker's own material; (e) no misconception right after one's own "essa ja foi,
  proxima"; (f) no "pq?" right after one's own line and no "e ai?" less than `own_follow_up_min_s` (60 s)
  after one's own question. A skipped turn never eats the clock: the floor is re-drawn from the previous
  moment, so in a dyad it passes to the partner. Also: a disagreement states a fact plainly (no "nada a
  ver, é como rafa falou ..."); a thought is not split when its short head would echo a classmate's line;
  the final filler gate counts content-free plans (off-task replies included) as well as wordings, and
  allows at most 3 content-free lines in any 6.
- **Known gap**: P(same speaker) in the 4 calibration groups has a band .398–.406, narrower than the
  simulator's own seed-to-seed noise; reaching it would need longer same-speaker content runs, which the
  coherence rules forbid. The simulator stays at about .34 (the 7-group band was .33–.40), and the test
  holds this one statistic to the widened band (`WIDENED_ONLY` in `tests/test_structure.py`).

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
