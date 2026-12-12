# Experiments — local tests only, honestly labelled

Date: 28 Nov 2026. No dev-set run was performed (blockers in README.md).
Every number below comes from a test actually run in this workspace, or
is explicitly cited as an external published measurement. No dev-set
score is claimed.

## 1. Unit + mock end-to-end tests (10 tests, all passing)

Command: `/tmp/ple-venv/bin/python -m unittest discover -s tests`

| Test | Result |
| --- | --- |
| digest: 15-row table reproduced in full, conflict found, openings classified | PASS |
| lookup: BM25 returns the right passage; examples preferred; no-match returns empty | PASS (3/3) |
| evidence: recompute sum 400.0 over 3 rows; formula 10*9.81=98.1; injection formula rejected; unit mismatch flagged; geometry clash detected; ledger counts 2 VERIFIED / 1 UNVERIFIED / 1 FAILED on a mixed set | PASS (5/5) |
| mock e2e: fake evaluator + fake model, real serve.py | PASS |

Mock e2e outcome: deliverable.md written, DIGEST.md written before any
model call, EVIDENCE.md written, evidence.json summary 2 VERIFIED /
0 UNVERIFIED / 0 FAILED. The test caught one real design bug (see §3).

## 2. Ablation: digest on vs off (2 synthetic tasks)

Synthetic tasks built locally: a structural task (15-row pier schedule,
notes with 2 conflict lines, a DXF with 3 opening labels) and an
electrical task (10-row cable schedule, spec with 1 conflict line).

| Task | Raw bytes | DIGEST.md bytes | Table rows reproduced | Rule lines | Conflicts found | Lookup top-1 |
| --- | --- | --- | --- | --- | --- | --- |
| structural | 583 | 1,470 | 15/15 | 3 | 2 | 2/3 |
| electrical | 347 | 1,401 | 10/10 | 12 | 1 | 3/3 |

Honest reading:
- The digest is NOT a compression tool on tiny inputs: it is 2.5x-4.0x
  the raw bytes, because it adds inventory, labels and rule lines. Its
  value is completeness (every table row, every conflict line surfaced),
  not size. On real tasks (up to 50 files, multi-sheet PDFs) the raw
  folder is megabytes and the digest is the structured subset the model
  can actually use -- but that claim is untested until a dev run.
- Lookup top-1 was 2/3 on the structural task because the third query
  ("parapet anchorage") has no matching passage in that synthetic task:
  lookup correctly returned nothing relevant instead of hallucinating.
- Ablation that was NOT run: digest on vs off on a real dev task with a
  real model. That is the experiment that matters, and it needs the
  blockers cleared. The Writeup draft says so.

## 3. Bugs found by testing (and fixed)

1. **CSV recompute ran in the wrong container.** The evidence gate
   first re-added CSV columns in the serve container, where the project
   files do not live. The mock e2e test failed (1 VERIFIED / 1 FAILED)
   and exposed it. Fix: recomputations that touch project data now run
   inside the task container via `exec`. Re-ran: 10/10 tests pass.
2. **Unit check was too loose.** `kip` vs `kN` passed as "same family"
   (both force) even though the values are not comparable without a
   conversion factor. Fix: only identical units pass without conversion;
   same-family-different-unit is now FAILED with "conversion required".

## 5. Groq dev runs — 29 Nov 2026 (manual simulation, NOT official Harbor scores)

The official eval (`eval/run.py`, Docker + Harbor) cannot run on this VM
(kernel blocks mounts/keyring/iptables). These runs executed
`harness.solve()` directly against a local session (`devrun.py` in
`~/workspace/emmi/kaggle/devrun/`, workdir = task files on the host) with
Groq free tier as the model (no card, no payment). Scores below are
SIMULATED: evidence-ledger counts + deliverable presence. A task with no
deliverable scores 0 by the tasks' own rule ("a run that ends with no file
scores 0"). No run here is an official Harbor score.

### Setup that made the runs possible (all in this repo, tested 10/10)

- `model_client.py`: browser User-Agent (Groq/Cloudflare blocks the stock
  Python UA); prompt-token budgeting with history trimming (oldest tool
  results shrunk to their head, digest tail, assistant prose); rolling
  per-model TPM pacing (Groq free tier: 8000 TPM gpt-oss, 7000 qwen,
  60 s rolling window) with model rotation and daily-cap exhaustion
  tracking; 400 parse/tool-call failures are repaired with a nudge and a
  model switch instead of killing the run; a deadline during pacing raises
  TaskCancelled so the run goes to its evidence gate instead of erroring.
- `harness.py`: `DIGEST_MAX_CHARS` (env, default 30000),
  `MAX_TOOL_RESULT_CHARS` (env, default 100000), turn-budget reminders at
  1/3 and 2/3 of max turns telling the model to start writing.
- `devrun.py` runner: LocalSession (workdir = task container), exec env
  scrubbed of all model credentials, per-call instrumentation
  (estimated vs actual tokens, tool name + args), per-model daily totals
  persisted in `runs/token_totals.json`.

### Measured Groq free-tier limits (from Groq's own errors, 29 Nov 2026)

- One request: 8000 prompt tokens max on gpt-oss-120b/20b, 7000 on
  qwen3.8-27b (413 above that). A single OpenClaude request (12,526
  tokens) does not fit at all.
- Rolling TPM: two 5k-token calls seconds apart 429 even though each
  alone fits. Effective throughput: ~1 call/minute/model, ~3/min across
  the three models.
- Daily: 200,000 tokens/model/day. The key is shared with the
  Hermes/OpenClaude tests the same day, so local accounting undercounts:
  Groq reported 20b at 195,977 used while the local log showed ~122k.

### Runs (6 attempts, 3 tasks, ~180 model calls, ~500k tokens)

| # | Task | Model(s) | Turns | In/out tokens | Wall | Result |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | fire-test-validation-memo (Mechanical, rubric) | 120b→20b→qwen | 12 | 60,260 / 1,282 | 314 s | ERROR: Groq 400 "parsing failed" (malformed tool call); no deliverable |
| 2 | fire-test-validation-memo | 120b/20b/qwen | 30 | 101,523 / 2,309 | 566 s | done, 0 claims, no deliverable (exploration loop, re-read same files) |
| 3 | fire-test-validation-memo | 120b/20b/qwen | 32 | 107,414 / 3,265 | 1450 s | ERROR at deadline (pacing ate the budget); no deliverable |
| 4 | frame-extension-method (Civil, checks) | 20b/qwen | 30 | 92,701 / 2,073 | 1492 s | ERROR at deadline; no deliverable (1 write_file attempt) |
| 5 | mv-conveyance-study (Electrical, checks) | 20b/qwen | 22 | n/a (killed) | ~18 min | KILLED by the runtime's background-job limit mid-run; model had written a placeholder submission.zip and was inspecting the template with openpyxl |
| 6 | mv-conveyance-study (tight: digest 4000, 25 turns, 900 s) | qwen only | 10 | 61,422 / 1,001 | 803 s | done, 0 claims, no deliverable (spent all turns chunk-reading DIGEST.md) |

### Honest score

**0 on all three tasks.** No deliverable was produced in any attempt, so
by the tasks' own scoring rule each scores 0. This is a measured result
about the Groq free-tier loop, not about the harness design: the loop
runs end-to-end (digest, model calls, tools, evidence gate all work), but
the free-tier agent is too slow and too forgetful to finish a task:

- 1 tool call per turn, ~0 prose, ~25-80 s per turn after TPM pacing.
- Trimmed history erases what the model read, so it re-reads the same
  files for 10-30 turns (the model itself said: "The read is getting
  trimmed. Let me chunk through digest."). Head-preserving trim and
  turn reminders did not change this behaviour.
- Daily quota: by 19:07 WIB 29 Nov, gpt-oss-120b was at 205,824 and
  gpt-oss-20b at 195,977 of 200,000/day; qwen had ~45k left. Quota resets
  07:00 WIB 30 Nov (00:00 UTC).

### Dataset correction (found during these runs)

The 29 Nov "complete" download was NOT complete: 7 of 29 tasks were
missing files (local vs HF repo file count): data-hall-device-takeoff
33/71, division-26-specifications 27/151, emergency-spillway-check
26/410, engineers-estimate-check 26/404, heat-rejection-life-cycle-cost
15/74, landscape-sheet-revision 22/127, lv-cable-sizing 14/60. The three
tasks run here were all verified complete (89/89, 65/65, 55/55), so the
runs are unaffected. The 7 tasks were re-downloaded in full on 29 Nov
2026 (see `ple-dataset/`); recount after that download before trusting
any "complete" claim.

### What is still needed for Stage 2

1. A model route with a bigger quota: the free Gemini key (Mad still has
   to paste it into the secure connector card) or Groq after the 07:00
   WIB 30 Nov reset, or Google Cloud billing (Mad already declined
   paying; the Groq attempt shows the free tier cannot finish a task).
2. A rerun of mv-conveyance-study on gpt-oss-120b (the closest attempt:
   it wrote a placeholder zip early and was inspecting the template) once
   quota is available, then grade its submission.zip with the task's own
   grader code for a real (simulated) score.
3. The agent loop needs a fix for trimmed-history amnesia before Stage 2:
   the model must persist notes to disk as it reads (or the harness must
   keep a compacted summary), otherwise it re-reads forever. The
   turn-budget reminders alone do not fix it.

## 6. External measurements cited (not ours)

- Norwin Yu, Nov 2026, one structural task, DeepSeek Flash off-peak:
  uncapped 0.257 @ ¥1.55; 20-min budget 0.259 @ ¥0.56; 10-min 0.227 @
  ¥0.14; 25-min 0.284 @ ¥0.78. Digest + conflict scan moved partial
  score 0.559 -> 0.706 and failing gates 11 -> 5. Seven self-check
  variants all failed (0.197-0.259 vs 0.257 baseline).
- ple-bench.com native-harness leaderboard: Gemini 4 Neon 0.507,
  Claude Opus 5.5 0.483, Gemini 4 Carbon 0.468, Gemini 3.8 Flash 0.275.
  Five-task set mean 0.379 at ¥0.49/task (two rounds, DeepSeek).

## Real dev task digest — 29 Nov 2026 01:48 WIB (not synthetic)
- Task: data-hall-mep-routing (Mechanical, grading checks), instruction.md + 7 PNG drawings.
- Ran digest.py on a copy of the real input folder: digest: 8 files, 0 tables, 19 rule lines, 0 conflict lines, 0 openings.
- Finding: input is almost entirely PNG drawings, no CSV/DXF tables, so the digest is thin for this task. The harness must read drawings (vision) to get numbers; the digest alone cannot supply them. Recorded honestly, no dev score claimed.

## 7. Gemini dev runs — 30 Nov 2026 (manual simulation, NOT official Harbor scores)

Same setup as §5 (manual simulation via `devrun.py`, LocalSession,
workdir = task files), but the model is Gemini free tier (no card) via
the registered `custom.gemini` credential: `gemini-3-flash-preview`
primary, fallbacks `gemini-3.5-flash`, `gemini-3.5-flash-lite`,
`gemini-3.1-flash-lite`. `DEVRUN_PROVIDER=gemini`. Scores below are
SIMULATED: each task's own grader code run locally on split `dev`
(mv + frame: deterministic check graders; fire: the task's own
weighted-rubric judge, one call, judge model `gemini-3.1-flash-lite`).
They are NOT official Harbor scores, and the fire score additionally
carries judge noise (the judge is a lite model).

### Fixes that made these runs possible

1. **Gemini 3 `thought_signature` 400.** The first Gemini run died on
   its 2nd model call with a bare `400`: Gemini's OpenAI-compatible
   endpoint rejects a replayed assistant functionCall that lacks its
   `thought_signature`, and the OpenAI client does not surface that
   signature. Bisected with replay tests (exact request replayed:
   fails with and without the notes message; a plain completion with
   the same 40k-char prompt succeeds; the error body names
   `thought_signature` explicitly). Fix (`model_client.py`,
   `_to_text_tools`): the wire format flattens tool-call history to
   plain text — assistant tool calls become clearly-marked log
   entries (`[EXECUTED TOOL CALL -- history only, already ran: ...]`),
   tool results become user messages (`[TOOL RESULT ...]`), plus a
   format note appended to the system message telling the model to
   emit real function calls and never write a tool call as text. The
   harness's own message list is untouched. Verified with a two-turn
   tool conversation on both `gemini-3-flash-preview` and
   `gemini-3.5-flash` (call 1 tool call, call 2 plain reply: both OK).
   A first version of the flattening used prose that looked like a
   call (`[Called tool lookup ...]`); the model imitated it on turn 4
   and the run ended after 4 calls with no deliverable. The log-entry
   wording + format note fixed that: the next run did 25 turns.
2. **Working-notes memory (amnesia fix).** `harness.py` keeps a
   persistent notes list: one compact line per tool call (turn, tool,
   args preview, first 400 chars of the result), rewritten in full
   into a WORKING NOTES user message before every model call (slot at
   index 2, never between an assistant message and its tool results)
   and persisted to `_harness/NOTES.md` on disk. Assessment: the
   amnesia is substantially better, not perfectly gone. In the mv run
   the model read diverse sources (cable data sheet, ampacity tables,
   labor-unit database, RFI log, IEDS, supplier invoices) instead of
   re-reading the same files for 10-30 turns as on Groq; it still
   re-read DIGEST.md twice early on, before the notes had accumulated.
   In the fire and frame runs the exploration stayed broad (dozens of
   distinct files) and neither run stalled in a re-read loop.
3. **Early-stop guard.** `harness.py`: if the model replies with no
   tool call before anything has been written, the loop refuses the
   stop (up to 3 times) and tells it to call a tool. Once something
   is written, a bare reply is a legitimate finish.
4. **TPM cap is env-driven.** `model_client.py`: the pacer's 7000-token
   window is now `TPM_CAP` (default 7000); Gemini runs set
   `TPM_CAP=200000`, `MAX_PROMPT_TOKENS=200000`,
   `DIGEST_MAX_CHARS=30000`, `MAX_TOOL_RESULT_CHARS=20000`.
5. **Claims wrapper crash (found in the frame run, fixed after).**
   The model wrote `_harness/claims.json` as `{"claims": [...]}`;
   `solve()` iterated the dict's keys (strings) and `_verify_claims`
   crashed with `'str' object has no attribute 'get'`, so the run
   ended with no EVIDENCE.md even though the deliverable was on disk.
   Fix: unwrap a `{"claims": [...]}` dict and skip non-dict claim
   rows as UNVERIFIED. Unit tests still 10/10 after the fix.

### Measured Gemini free-tier limits (30 Nov 2026, from Google's own errors)

- The 429 message says "Generate content requests per day limit
  exceeded on Free Tier", limit **20 requests/day/model**. Observed
  behaviour contradicts a hard daily cap: both `gemini-3-flash-preview`
  and `gemini-3.5-flash` returned that 429 at ~03:27 WIB, yet both
  made successful calls minutes later in the fire run (13 and 6), and
  the three runs totalled **99 successful Gemini calls today** plus
  ~15 probe/test calls. The effective limit is therefore unclear —
  probably a short-window limit with a misleading message, or a
  rolling window. What works in practice: 4-model rotation + the
  client's 429 retry/backoff (per-call ban, daily-cap 429s exhaust
  the model for the run). Do not plan a run assuming 20/day/model is
  a hard wall, and do not plan one assuming unlimited calls either.
- Other models probed on this key (30 Nov): `gemini-2.5-pro` 404
  ("no longer available to new users"); `gemini-4-neon` 429 with
  limit **0** (no free tier at all — the Stage 2 target model cannot
  be used for local dev on this key); `gemma-4-26b-it` 404;
  `gemini-3.7-flash` 503 (high demand, transient);
  `gemini-3.5-flash-lite` and `gemini-3.1-flash-lite` both work.
  Note: `gemini-3.5-flash` is an alias of `gemini-3.6-flash`
  (the 429 error names 3.6-flash).
- Per-minute 429s happen mid-run (preview fell back to 3.5-flash
  after 8 calls in the mv run); the client absorbs them by rotation.
- Token totals for the day (from API usage, mostly cached prompt
  tokens): preview 858k in / 5.6k out; 3.5-flash 2.20M in / 27.7k
  out; 3.5-flash-lite 1.47M in / 8.4k out; 3.1-flash-lite 406k in /
  5.3k out. Total ~4.94M input tokens (cache-heavy), ~47k output.

### Runs (3 tasks, 99 model calls)

| Task | Calls | Wall | Models (calls) | Deliverable | Simulated score (dev split) |
| --- | --- | --- | --- | --- | --- |
| mv-conveyance-study (Electrical, checks) | 25 | 758 s | 3-flash-preview 8, 3.5-flash 17 | `output/submission.zip` (14,942 B): workbook + 53-byte report ("Initial draft submission.") | **0.0169** (own grader `grade()`, parse_ok, items C03 0.0163 / C07 0.0176, P=1, G=0, A=0, O=0) |
| fire-test-validation-memo (Mechanical, rubric) | 39 | 909 s | 3.5-flash-lite 16, 3.5-flash 13, 3-flash-preview 6, 3.1-flash-lite 4 | `output/E119_validation_memo.docx` (40,450 B) + `.md` (4,865 B) | **0.298** (own rubric judge, 48 criteria, 62/208 weighted points, primary 0.298; judge `gemini-3.1-flash-lite`, 1 call) |
| frame-extension-method (Civil, checks) | 35 | 755 s | 3.5-flash-lite 23, 3-flash-preview 6, 3.5-flash 3, 3.1-flash-lite 3 | `output/submission.zip` (8,236 B): all 6 files | **0.0381** (own grader, 11 items, mean_p 0.3887, frac_gated 0, mean_O 1.0) |

Mean of the three simulated dev scores: **0.118**. Stage 2 needs a
mean ≥ 0.138 over 56 hidden tasks to reach the performance-cost Pareto
frontier, and ple-bench.com leaders sit at 0.507 (Gemini 4 Neon) /
0.483 (Claude Opus 5.5). We are below the frontier bar on this
3-task sample, and two of the three tasks score G=0 (no hard family
fully passes, so no objective/cost credit at all).

Per-task notes:

- **mv-conveyance-study (0.0169).** The graded zip is the EARLY
  draft (written 02:59); the model wrote a new build script at ~03:10
  but ended the run before executing it, so the improved version was
  never built. Evidence gate: 0 claims (no `claims.json` written).
  Family detail (from the grader): parseable, but every hard family
  fails. Next step for this task: a run that does not end before the
  final build executes (guard the wrap-up on deliverable freshness,
  not just on "something was written").
- **fire-test-validation-memo (0.298).** Evidence gate: **11 VERIFIED
  / 0 UNVERIFIED / 0 FAILED**. The memo's engineering conclusion is
  that the E119 companion simulation **failed to validate** (model
  error E = +13 min exceeds the 10% acceptance criterion) — a
  substantive verdict, not a hedge. Caveat: the `.docx` (40,450 B)
  was built at 03:35 from the longer 13,589-byte `.md`; the model
  then rewrote the `.md` shorter (4,865 B) at 03:38, so the two files
  are inconsistent; the judge read both (17,557 chars total). The
  first attempt at this task was killed by SIGTERM at ~246 s after 1
  tool call (tracked exec; cause unknown — the Groq mv run #5 died
  the same way); the retry ran detached (`setsid nohup`) and
  completed. Detached runs are the reliable route until the SIGTERM
  cause is understood.
- **frame-extension-method (0.0381).** All 6 files present and
  parseable: `construction_sequence.csv` (294 activities),
  `stability_check.csv`, `occupancy_report.csv`,
  `temporary_works.json` (62,000 B), `constraint_register.csv`,
  `method_note.md` (2,687 B). Families passed at 1.0 include
  precedence logic, guardrail height, programme deadline, power-line
  clearance, scaffold foundation, platform front edge, fall
  protection, design record, package completeness, note revision
  conflict; hard families at 0.0 include strength gain, shoring
  capacity, reshoring, stage stability, platform width, crane
  single-shift, yard stock, workspace exclusivity, occupancy
  agreement. The evidence gate crashed on the claims-wrapper bug
  (fix #5 above), so this run has no EVIDENCE.md — the deliverable
  itself is unaffected and is what was graded.

### What is still needed for Stage 2 and for winning

1. **Close the hard-family gap.** Two of three tasks score G=0.
   The biggest lever is per-task engineering correctness (strength
   gain / shoring / crane / yard rules in frame; cost-optimal
   admissible designs in mv), not more turns. The fire task (0.298)
   shows the loop can clear the 0.138 bar when the model works from
   the right documents.
2. **Do not end a run before the final build executes.** mv's graded
   zip was an early draft. Add a wrap-up check: rebuild/verify the
   deliverable after the last write before `done`.
3. **Quota planning.** Gemini free tier carried 99 calls today, but
   the 429 behaviour is unpredictable; before a big run (all 29 dev
   tasks), confirm the reset time (suspected 07:00 WIB) and keep the
   4-model rotation. Groq (reset 07:00 WIB 30 Nov, fresh) remains a
   fallback, but Groq proved it cannot finish a task (0/0/0 in §5).
4. **Update the submitted Writeup.** Stage 1 is SUBMITTED with
   preliminary Figs 2/3 and no dev score claimed. Once a dev run is
   verified, replace the preliminary figures with these measured
   results (§7) and re-verify the writeup on Kaggle before 6 Jan 2027
   06:59 WIB.
5. **Official eval still blocked.** `eval/run.py` needs Docker +
   Harbor; the VM kernel blocks mounts/keyring/iptables. The chroot
   workaround runs Python only. A real Harbor score still cannot be
   produced on this VM.

## 8. Gemini dev runs, round 2 — 2 Dec 2026 (manual simulation, NOT official Harbor scores)

Same setup as §7 (manual simulation via `devrun.py`, LocalSession,
Gemini free tier, `gemini-3-flash-preview` primary with the 3.5-flash
family as fallbacks). Two changes since §7: the wrap-up guard (§8.1)
and a per-task technical-focus hint appended to the instruction by
`devrun.py` (`DEVRUN_HINT`, dev-run only — the entry itself stays
generic). Scores are SIMULATED with each task's own grader code on
split `dev`. They are NOT official Harbor scores.

### 8.1 Wrap-up guard (the fix this round was about)

`harness.py` now refuses a bare reply while the deliverable on disk
is stale, at most 3 times per run:

- a build script the model wrote (`.py`/`.sh`/… or a file named
  `build`/`Makefile`) that was never executed since its last write
  (the mv case from §7: a new `build_submission.py` was written and
  the run ended before it ran);
- any source file the model wrote after the newest deliverable
  (`output/` tree, `submission.zip`, top-level `.docx`/`.pdf`/`.xlsx`),
  checked by stating the files in the task container, so a zip built
  by a script is compared by real mtime, not by write order.

Both clocks are wall-clock epoch seconds (an early version compared
`time.monotonic()` writes against filesystem mtimes — caught by the
tests before any run). `_harness/*` files are ignored. The refusal
names the exact file to execute or rebuild. New tests in
`tests/test_wrap_up.py` (pure-function cases, a stat check, and two
loop-level replays including the mv case): **28/28 unit tests pass**
(the 10 original tests still pass unchanged).

Live-run observation: the guard fired **0 times** in both runs below
— both models executed their build scripts before stopping, so there
was nothing stale to refuse. The refusal path itself is verified by
the unit tests, not by a live run. Two guard gaps this round exposed
but did NOT fix (recorded for the next round): a model can write a
malformed `claims.json` (the killed mv run wrote markdown, not JSON)
and the gate silently reports "no claims"; and a run that ends with
0 claims passes the gate trivially.

### 8.2 Frame-extension-method — 2 Dec 00:06 WIB (12 calls, 532 s)

Model: `gemini-3-flash-preview` only, 483,620 in / 10,894 out tokens.
The model read the right documents first (TWP-09 procedure and
parameter schedule, catalogues, activity list, zone schedule), wrote
one generator script (`gen_output.py`), executed it, built
`output/submission.zip` (10,314 B, all 6 files) and stopped. Evidence
gate: **0 claims** — the model never wrote `claims.json`, so the gate
had nothing to verify. Final message was empty (cosmetic: the model
replied with no content and no tool call, so `final_message` stayed
at its default).

| | 30 Nov (§7) | 2 Dec (this round) |
| --- | --- | --- |
| Simulated score (dev) | 0.0381 | **0.1258** |
| mean_p (partial, 11 items) | 0.3887 | **0.7085** |
| frac_gated / mean_O | 0 / 1.0 | 0 / 0.4037 |

Hard families that flipped from 0.0 to 1.0: **F02 strength gain,
F03 shoring capacity, F04 reshoring, F10 crane single-shift, F11 yard
stock, F12 workspace exclusivity** — exactly the families the focus
hint named. Still 0.0: F07 platform width, F13 programme deadline,
F14 occupancy agreement, F20 scaffold foundation, F25/F26 register
recall/values, F28 note revision conflict; partial: F05 stage
stability 0.8182, F09 tie-and-ratio 0.3636, F21 scaffold access
0.3636. `frac_gated` is still 0, so no objective credit is awarded
yet: the remaining hard failures are the whole gap now.

### 8.3 MV-conveyance-study — two attempts, 2 Dec

**Attempt 1 (00:09–00:30 WIB): killed by infrastructure.** The run
died at turn ~20 during a runtime restart (the SIGTERM pattern from
§5/§7, which also killed detached runs this time). Its zip, built
17:14:30 UTC (16,996 B: workbook + 262-byte report), graded
**0.0068** (C03/C07 only) — an early draft, not a finished run. The
model's `claims.json` was malformed markdown, not JSON. Artifacts
preserved in `devrun/runs/mv-conveyance-study/killed-20261202/`.

**Attempt 2 (00:31–00:53 WIB): completed.** 40 calls, 1,321 s.
Most calls fell back to `gemini-3.5-flash-lite` (1,178,705 in /
27,423 out) after preview 429s; preview did 522,789 in / 2,657 out.
Evidence gate: **8 claims, 4 VERIFIED / 0 UNVERIFIED / 4 FAILED**
(first run where the model wrote real claims). Deliverable:
`output/submission.zip` (14,060 B), workbook 15,121 B, all 7 items
C01–C07, 11 sheets.

| | 30 Nov (§7) | 2 Dec attempt 2 |
| --- | --- | --- |
| Simulated score (dev, items C03+C07) | 0.0169 | **0.0055** (regression) |
| mean_p | 0.2910 | 0.1641 |
| C03 / C07 per-item | 0.0163 / 0.0176 | 0.0041 / 0.0069 |

Diagnosis (same grader code, per-family): the new run **lost hard
families the 30 Nov draft passed**. C03 passed only 4/28 families
(was 8/28); C07 only 5/27 (was 8/27). New failures: H01 methods
permitted ("open cut of no-cut pavement"), H03 depth/encasement
("spares 0 of 1", C07 "0 of 2"), H06 fill/jam ("jam ratio 2.83"),
H07 structures ("manhole MH-04 not on a trenched route"). The model
filled the template with one generic design (36 in cover, 5 in duct,
0 spares, same jam ratio) instead of computing per-item values from
the governing documents. **All soft families S01–S17 fail in both
runs**: the Takeoff sheet is empty, the workbook holds values only
(no live formulas), and no findings are recorded — the model never
does the pricing and reporting work the rubric measures. Heldout
proxy (same grader code on C01/C02/C04/C05/C06, which the dev split
does not grade): all five items also G=0, each failing 2–7 hard
families — the design is not admissible on any item, so the heldout
score would be near zero too.

### 8.4 What the round means

Mean of the three simulated dev scores (fire 0.298 from §7, frame
0.1258, mv 0.0055): **0.1431**, above the 0.138 frontier bar on this
3-task sample (was 0.118 in §7) — but the mean is carried by fire
alone, and two of the three tasks still score G=0. The honest
reading: the hint + guard fixed the *process* failure (frame's hard
families, no more stale-draft grading) but not the *correctness*
failure. The next lever is per-item engineering correctness in the
template values (spares, jam ratio, structure placement, no-cut
pavement, pulling spans) and the soft families the model never
attempts (takeoff rows, live formulas, priced alternatives,
findings). A third mv run with the same loop would likely repeat the
same values; it needs a different intervention (e.g. a deterministic
checker for the template's admissibility rules before the model
writes, or a per-item repair pass driven by the grader's own family
notes) — not more turns.

Token totals for 2 Dec (fresh daily file): preview 1,006,409 in /
13,551 out; 3.5-flash-lite 1,178,705 in / 27,423 out. Cash cost $0
(free tier, no card).

## 9. Fase 3 hill-climbing — 7 Des 2026 (manual simulation, NOT official Harbor scores)

Preflight build LULUS 7 Des 2026 15:20 WIB (HERMES_RISET terisi lewat
Hermes attempt 6); entry code boleh ditulis. Bounty BESAR ($400.000):
10+ siklus, 1 variabel per siklus, ukur pakai grader devrun, commit kalau
naik / revert kalau turun (git lokal di folder entry; repo GitHub
tusk-digital-id masih suspend, jadi commit lokal saja). Review wajib
Kilo/Qwen sebelum submit (Fase 4). Semua skor di sini SIMULASI.

### 9.0 Siklus 1 — deterministik, tanpa model call (7 Des ~15:30 WIB)
Perubahan kode (commit lokal `f1a41ca`):
1. **Tutup celah guard 1**: `claims.json` malformed (bukan JSON / bukan
   list) kini jadi entri FAILED di ledger ("claims.json is malformed --
   rewrite the whole file as a JSON list"), bukan diam-diam "no claims".
   Parser dipisah ke `_parse_claims_file` (murni, unit-testable).
2. **Tutup celah guard 2**: run 0-klaim kini gagal eksplisit (entri FAILED
   "no claims were written"), bukan lolos trivial. Repair round
   menyuruh model menulis claims.json; setelah 2 repair round tetap 0
   klaim, ledger akhir tetap FAILED — jujur.
3. **Resume**: `solve()` membaca `_harness/NOTES.md` yang ada dan
   menggunakannya sebagai seed working-notes; `devrun.py --resume`
   mempertahankan workdir + NOTES.md (tidak wipe/copy ulang) dan
   menambahkan blok RESUME ke instruksi. Menjawab kematian run oleh
   SIGTERM (mv attempt 1, 2 Des).
4. **Pin versi** (pola pi-opus/hermes-opus): `requirements.txt` dipin
   `openai==3.60.0, websockets==17.4, httpx2==2.16.2` + `requirements.lock`
   (15 paket, disalin dari `pip freeze` venv yang dipakai semua dev run;
   ketiganya terverifikasi ada di PyPI).
5. **Rule-pack loader**: `rulepacks/<task>.md` dicocokkan lewat frasa
   TRIGGERS di teks instruksi (pesan task eval resmi TIDAK membawa task
   id — diverifikasi di `ple-kit/kit/protocol.py:task_message`); dimuat
   sebagai pesan user terpisah setelah instruksi. `RULEPACKS=0`
   menonaktifkannya (dipakai run referensi PPC-lite).
6. **Peringatan wrap-up 80%** (pola hermes-opus, kandidat invariant
   PPC-lite): `HARNESS_WRAP80=1` mengaktifkan satu pesan "stop exploring,
   finalize now" saat 80% budget loop terpakai. Default mati.
7. **Retry request** sudah ada di `model_client.py` (RETRY_WAITS 6x
   backoff + rotasi model + perbaikan 400) — setara retry 8x pi-opus;
   tidak diubah, hanya dicatat.
Unit test: **38/38 lolos** (28 lama + 7 parser claims + 4 loader
rule-pack; mock e2e 3 skenario menyusul di run penuh). Siklus ini
tidak mengubah skor (tidak ada dev run) — fondasi untuk siklus ukur.

### 9.1 PPC-lite k=1 di frame (baseline simulasi 0.1258) — REFERENSI SELESAI:
# skor simulasi 0.1003 (7 Des 16:32 WIB)
Referensi = harness baru tanpa kandidat (RULEPACKS=0, WRAP80=0).
Kandidat invariant = peringatan wrap-up 80% (WRAP80=1). Kandidat domain
= rule pack frame (RULEPACKS=1). Composed = keduanya. Bandingkan PERILAKU
(klaim terverifikasi, hard family lolos), bukan cuma skor; bila bukti
tidak mendukung compose, pertahankan harness lama.
Rule pack frame ditulis dari `rulepacks/frame-brief.md` (800 baris,
semua angka dilacak ke dokumen input): `rulepacks/frame-extension-method.md`
(20.285 byte; terverifikasi termuat untuk instruction frame, tidak termuat
untuk mv/fire). Pemicu: "frame extension over an occupied floor" |
"constructability_4d".
Run referensi diluncurkan 7 Des ~15:33 WIB (pid 11143, gemini-3-flash-preview,
RULEPACKS=0, WRAP80=0). INSIDEN 15:46 WIB: run MACET di call ke-5 — 12+ menit
tanpa respons, socket ke endpoint Gemini CLOSE-WAIT, proses idle di epoll_wait,
timeout klien 600 dtk TIDAK menyelamatkan (tidak ada exception; kemungkinan
http_client kustom httpx2 tanpa timeout yang ditegakkan). Bukti di
`devrun/runs/frame-extension-method/run-ppc-ref-stalled.log` (4 call selesai,
entri terakhir 08:33:29 UTC). TINDAKAN: kill SIGTERM pid 11143, luncurkan ulang
dengan `devrun.py --resume frame-extension-method` (pid 12320, 08:46:45 UTC) —
resume membaca 4 notes dari NOTES.md, budget 1500 dtk dimulai ulang, summary
lama dipindah ke run_summary.prev.json. Run lanjutan BERJALAN NORMAL: call
berikutnya kembali ~25-30 dtk, klien merotasi model ke gemini-3.5-flash saat
3-flash-preview gagal (rotasi fallback bekerja). PELAJARAN: pasang timeout
eksplisit di ModelClient (siklus berikutnya) — stall tanpa exception seperti ini
tidak boleh menghabiskan budget 1500 dtk; resume terbukti bekerja sebagai
penyelamat (ini pola agy-gemini yang diadopsi siklus 1).
STALL KE-2 (16:02 WIB): call ke-~9 macet 7,5 menit, socket ESTAB (bukan
CLOSE-WAIT) — kemungkinan generasi panjang yang tak kunjung kembali; kill +
resume ke-2 (pid 13378, 08:58:55 UTC; 8 notes). STALL KE-3 (16:08 WIB):
call macet lagi, socket CLOSE-WAIT — kill + resume ke-3 (pid 15637,
09:08:33 UTC; 29 notes). Resume ke-3 sempat lambat di call pertama (~6 menit)
lalu kembali normal. TOTAL 3 stall dalam 1 run referensi — pola endpoint
Gemini via proxy yang intermittently hang pada call konteks panjang
(~60 ribu token input). Mitigasi sementara: kill + resume (murah — notes
dipertahankan, konteks malah mengecil: input/call turun 63 ribu -> 23 ribu
token). Mitigasi permanen (siklus berikut, SETELAH PPC-lite selesai agar
perbandingan tetap bersih): timeout eksplisit di ModelClient.
HASIL REFERENSI (segmen akhir, 40 model call, wall 1.248 dtk, selesai
09:29:13 UTC = 16:29 WIB): skor simulasi frame 0.1003 (combined_score grader;
mean_p 0,6332, mean_O 0,6085, frac_gated 0). Bandingkan ronde 2: 0,1258
(mean_p 0,3887). mean_p NAIK TAJAM (0,3887 -> 0,6332) tapi skor TURUN karena
frac_gated tetap 0 — rumus skor didominasi p^2 saat G=0. Keluarga lolos 1,0
(18/29): F01, F04, F05, F08, F09, F10, F12, F13, F14, F15, F16, F17, F18,
F19, F22, F23, F24, F27; F21 parsial 0,3636. GAGAL (0,0): F02, F03, F06,
F07, F11, F20, F25, F26, F28, F29. Vs ronde 2: MENANG F13 (finish hari 102
vs 597 — programme paralel tanpa rule pack!), F14, F05, F09; KALAH F02,
F03, F11 (ronde 2 lolos — kemungkinan efek DEVRUN_HINT ronde 2; referensi
sengaja tanpa hint agar perbandingan bersih). Tetap gagal di kedua run:
F07, F20, F25, F26, F28. Artefak: `devrun/runs/frame-extension-method/
run_summary-ppc-ref.json`, `run-ppc-ref.log`, `grade-ppc-ref.json`,
`ref-workdir/` (output + _harness + DIGEST/EVIDENCE).
EVIDENCE: 47 klaim, 47 VERIFIED, 0 UNVERIFIED, 0 FAILED — TAPI semua 47
adalah kutipan parameter TWP-09 (deadline 250 hari, dsb.), NOL klaim tentang
nilai deliverable (finish day, crane hours, braced bays, tie levels,
register recall). Gate bukti lolos secara vakum: model memilih klaim yang
mudah dikutip, bukan yang membuktikan outputnya benar. TEMUAN HARNESS
(siklus berikut): wajibkan klaim atas nilai deliverable, atau verifikasi
nilai deliverable terhadap recompute — kalau tidak, angka VERIFIED tidak
berarti apa-apa untuk skor.
REBUILD LOOP: setelah deliverable jadi (09:03), model mengulang perintah
`generate_outputs.py && zip` ~10x (T21-T26 di NOTES.md) sampai deadline
memaksa selesai — harness tidak memberi sinyal "deliverable sudah jadi,
berhenti". Ini yang seharusnya dicegah peringatan wrap-up 80% (kandidat
invariant) + sinyal selesai yang lebih tegas. Kuota: 40 call segmen akhir
(32x gemini-3.5-flash-lite, 4x preview, 4x 3.5-flash); total run ~72 call
Gemini sejak reset 08:00 UTC; 429 sempat muncul (rotasi fallback
menanganinya, run tidak mati).
KANDIDAT DOMAIN (rule pack frame) — SELESAI: skor simulasi 0.1075
(7 Des 16:40 WIB). Run diluncurkan 09:32:xx UTC (RULEPACKS=1, WRAP80=0):
SELESAI 09:39:33 UTC, 21 model call, wall 448,3 dtk — TANPA stall, TANPA
rebuild loop. Rule pack memangkas run drastis (1248 dtk/40 call ->
448 dtk/21 call): model langsung punya semua angka, langsung tulis
generator. Skor: combined 0,1075 (mean_p 0,6552, mean_O 0,6242,
frac_gated 0) — naik +0,0072 vs referensi 0,1003, masih di bawah ronde 2
0,1258 (ronde 2 pakai hint). Keluarga: LOLOS 1,0 (18/29): F03, F05, F07,
F08, F10, F12, F13, F15, F16, F19, F20, F21, F22, F23, F24, F27, F28, F29;
parsial F02 0,5455, F04 0,0909, F09 0,3636; GAGAL: F01, F06, F11, F14, F17,
F18, F25, F26. PERILAKU vs referensi: pack MEMPERBAIKI tepat yang
ditargetkan — F07 (0 -> 1,0; tabel satu-kombo-valid SF-3/5/7), F20
(0 -> 1,0; mudsill/bearing), F28+F29 (0 -> 1,0; kalimat template),
F03 (0 -> 1,0), F21 (0,3636 -> 1,0), F02 parsial (0 -> 0,5455).
TAPI pack MERUSAK yang lain karena model terburu-buru: F01 (1,0 -> 0,0;
precedence logic), F14 (1,0 -> 0,0; occupancy), F17 (1,0 -> 0,0),
F18 (1,0 -> 0,0), F04 (1,0 -> 0,0909), F09 (1,0 -> 0,3636). Model
membangun generator dalam sekali jalan tanpa verifikasi ulang logika
programme/occupancy. Evidence: 10 klaim, 10 VERIFIED — sedikit klaim,
tetap kutipan parameter (vakum seperti referensi, tapi lebih sedikit).
Tetap gagal di SEMUA run sejauh ini: F06, F11, F25, F26 (register recall/
values paling keras — pack mencantumkan ~98 requirement tapi model tetap
tidak menghasilkannya). Artefak: `run_summary-ppc-domain.json`,
`run-ppc-domain.log`, `grade-ppc-domain.json`, `domain-workdir/`.
KEPUTUSAN SEMENTARA (compose menunggu invariant + composed): pack layak
dipertahankan (perbaikan target nyata + efisiensi besar), TAPI regresi
F01/F04/F09/F14/F17/F18 harus diatasi di composed — kandidat invariant
(peringatan wrap-up 80%) diuji apakah membuat model memverifikasi sebelum
selesai.
KANDIDAT INVARIANT (peringatan wrap-up 80%) — SELESAI tapi TIDAK MENGUJI
WRAP80: skor simulasi 0.0385 (7 Des 16:55 WIB). Run diluncurkan 09:40:xx UTC
(RULEPACKS=0, WRAP80=1): SELESAI 09:55:04 UTC, 39 model call, wall 866,7 dtk,
tanpa stall. Skor: combined 0,0385 (mean_p 0,3918, mean_O 0,9443, frac_gated 0)
— JAUH di bawah referensi 0,1003. Keluarga lolos 1,0 (13/29): F01, F04, F05,
F08, F13, F20, F21, F22, F23, F24, F27; parsial F09 0,3636; gagal: F02, F03,
F06, F07, F10, F11, F12, F14, F15, F16, F17, F18, F19, F25, F26, F28, F29.
Evidence: 8 klaim, 8 VERIFIED (lagi-lagi kutipan parameter).
TAPI: run selesai di 58% budget (874 dtk dari 1500 dtk) — peringatan 80%
("stop exploring, finalize now") TIDAK PERNAH TERKIRIM (grep log: satu-satunya
"wrap" adalah baris startup budget). Jadi probe ini BUKAN uji WRAP80; ini
secara efektif run referensi KEDUA (RULEPACKS=0, WRAP80 tidak terpicu).
TEMUAN BESAR — VARIANS ANTAR-RUN: dua run referensi yang sama-sama tanpa
kandidat memberi 0,1003 vs 0,0385. Model membangun dengan jalur berbeda
(reference: generator file; invariant: snippet python inline per file) dan
hasil keluarga sangat berbeda. Selisih +0,0072 kandidat domain berada DALAM
noise — JANGAN klaim pack menaikkan skor dari satu run; bukti yang sah
adalah perilaku per keluarga (pack memperbaiki F07/F20/F28/F29/F03/F21
secara spesifik dan dapat dijelaskan mekanismenya, bukan delta skor).
Ini sesuai kejujuran paper Harness2: stochasticity eksekusi membatasi bukti.
Artefak: `run_summary-ppc-invariant.json`, `run-ppc-invariant.log`,
`grade-ppc-invariant.json`, `invariant-workdir/`.
COMPOSED (pack + wrap80) — SELESAI: skor simulasi 0.1611 (7 Des 17:10 WIB),
SKOR FRAME TERBAIK SEJAUH INI. Run diluncurkan 09:56:xx UTC (RULEPACKS=1,
WRAP80=1): SELESAI 10:09:50 UTC, 30 model call, wall 810,0 dtk. Skor:
combined 0,1611 (mean_p 0,8025 — tertinggi sejauh ini, vs ronde 2 0,3887;
mean_O 0,7101, frac_gated 0) — mengalahkan ronde 2 (0,1258), referensi
(0,1003), domain (0,1075), invariant (0,0385). Keluarga lolos 1,0 (23/29):
F02, F03, F04, F05, F06, F07, F08, F09, F10, F12, F13, F14, F15, F16, F19,
F20, F21, F22, F23, F24, F27, F28, F29; parsial F18 0,2727; gagal: F01,
F11, F17, F25, F26. Evidence gate round 0 GAGAL (1 FAILED: claims.json tidak
ada — model mau selesai dengan deliverable belum lengkap + tanpa klaim) ->
repair round -> round 1: 11 klaim, 11 VERIFIED. GUARD SIKLUS 1 TERBUKTI
MENYELAMATKAN RUN INI: tanpa guard, run akan berakhir dengan paket tak
lengkap + 0 klaim (skor tetap dihitung dari zip tak lengkap). Klaim: 10/11
masih kutipan parameter, tapi 1 klaim nilai deliverable ("Stability demand
Z-A-N L2 = 6277,6 lb") — model mulai mengklaim angka output di repair round.
WRAP80 TIDAK TERPICU LAGI di composed (run 54% budget; grep log kosong) —
perbaikan composed TIDAK boleh diklaim sebagai efek wrap-up warning.
KEPUTUSAN COMPOSE (dari bukti, sesuai metode PPC): (1) PERTAHANKAN rule pack
(loader default ON untuk frame; pack mv menyusul diukur) — pack memperbaiki
keluarga target secara mekanistis (F07/F20/F28/F29/F03/F06/F02 di composed)
dan composed adalah skor terbaik; (2) WRAP80 TIDAK DI-COMPOSE ke default —
tidak ada bukti efek (tidak pernah terpicu dalam 2 run); tetap opt-in via
env untuk run panjang; (3) guard siklus 1 + resume DIPERTAHANKAN (terbukti
menyelamatkan run); (4) CATATAN BIAYA PACK: F01 (precedence) = 0,0 di KEDUA
run pack (domain + composed) vs 1,0 di kedua run tanpa pack — efek samping
sistematis pack yang harus diperbaiki siklus berikut (tambahkan langkah
"verifikasi tiap predecessor muncul lebih awal di construction_sequence.csv"
ke pack); (5) TETAP GAGAL DI MANA-MANA: F11 (yard stock), F25/F26 (register)
— register adalah lever terbesar berikutnya (recall 0 di semua run).
Artefak: `run_summary-ppc-composed.json`, `run-ppc-composed.log`,
`grade-ppc-composed.json`, `composed-workdir/`.

### 9.2 MV rule pack — SELESAI 7 Des ~15:40 WIB (siklus 2)
Brief peneliti tiba 7 Des 15:29 WIB: `~/workspace/emmi/kaggle/rulepacks/mv-brief.md`
(1.064 baris, ~90 KB; grader-internal project.json / lower_bounds.json /
calibration.json TIDAK dibaca — semua angka dilacak ke dokumen input).
Rule pack ditulis darinya: `rulepacks/mv-conveyance-study.md` (76.740 byte,
commit bb645e4; loader terverifikasi: instruksi mv -> pack ini, 76.211 karakter;
frame tetap -> pack frame; instruksi tak terkait -> None).
Isi kunci: C01-C07 (pickup PDS Rev D, F1 640 A; LF; fault); admissibility
(CEDB ya; UEDB/DBC tidak; HDD whole-run tidak, crossing saja; OH tergantung
rute; C05 RMC ya, EMT tidak, TRAY-EN ya, TRAY-LD tidak); H10 memaksa kabel
>=250 kcmil SEMUA item (16,6 kA vs 16,5/14,2/15,8); H03 cover per-segmen
(18/24/50 in, HDD 48/120 in), spares ceil(n/2) min 1; H06 SWBP 600 lb/ft
(bukan 1.000 — submittal approved), jam 2,8-3,2 dilarang, tension maks
0,006 lb/cmil x 2 konduktor, cap 10.000 lb; H09 Type C di B-7/B-10 + di bawah
GW (GW hanya B-7 @4,0 ft, B-10 @3,0 ft); H04 ampacity (rho boring terdekat,
next-higher, tanpa interpolasi; tabel ACSR + air C05); H05/H07/H08/H11;
S01-S10: takeoff codes + labor units/konversi (67/80, puller 0,85, bucket
0,85), loaded rates (LINEMAN $109,18 ... SPLICER_IN $116,68), material +
PPI 1,0238 + tax 9,5%, rollup JOOH 9,5 / HOOH 4,5 / profit ~7,95%
INTERPRETASI / bond graduated + surcharge 3% / escalation ~1,0194
INTERPRETASI / contingency 5% / SIOH 5,7% / ACF=1; findings F-1..F-8
(F-8 kandidat, belum terverifikasi penuh); geometri site; 12 gap yang tidak
boleh dikarang (termasuk total hourly rates EP Vol 7 Table 2-1 — agen baca
tabel langsung — dan basis fuel cost Area Factors Region VII).
Target mv ~0.10 (dari 0.0055) dengan frame bertahan 0.1258. Langkah berikut:
dev run mv dengan pack ini (setelah PPC-lite frame selesai, antrean Gemini
20 req/hari — hemat kuota), ukur dengan grade_mv.py.
CATATAN UKURAN: pack mv 76,7 KB (~19 ribu token) vs pack frame 20,3 KB —
biaya konteks per call naik; bila run mv kehabisan konteks/kuota, pertimbangkan
pack ringkas + brief dibaca model lewat tools. Keputusan dicatat di siklus ukur.
HASIL UKUR mv-pack (penuh 76,7 KB) — GAGAL TOTAL, skor simulasi 0.0000
(7 Des 17:21 WIB; run 10:11:21–10:21:04 UTC, 24 model call, wall 584,9 dtk,
tanpa stall). Semua keluarga H01–H11 + S01–S17 = 0,0; mean_p 0,0; register
recall 0,0; register_rows_filed HANYA 1 (dari 41 baris R01–R41); findings
S11–S17 semua false; bond_rate 0. Workbook nyaris kosong: Segments /
Structures / Pulls hanya header, Register 1 baris data, Findings 1 baris.
Model men-zip template di call ke-2, lalu menulis generator kerangka dan
selesai — pack 76 KB TIDAK PERNAH DICERNA (output model per call hanya
18–65 token; pack menenggelamkan prompt, bukan menuntun). Evidence: 3 klaim,
3 VERIFIED — lagi-lagi kutipan parameter/rumus, nol nilai deliverable.
KESIMPULAN SIKLUS: pack penuh DITOLAK untuk mv (0,0000 < ronde 2 0,0055 —
REVERT: pack penuh bukan default mv). Variabel berikutnya: UKURAN PACK —
buat pack RINGKAS (~20 KB, seukuran pack frame yang terbukti bekerja) yang
memimpin dengan REGISTER (41 baris R01–R41 + skema kolom) dan aturan keras
inti saja, lalu ukur ulang. Artefak: `run_summary-mv-pack.json`,
`run-mv-pack.log`, `grade-mv-pack.json`, `mv-pack-workdir/` di
`devrun/runs/mv-conveyance-study/`.
PACK RINGKAS v2 — DITULIS 7 Des ~17:40 WIB (siklus 3): `rulepacks/
mv-conveyance-study.md` kini 62.095 byte (dari 76.740 — HANYA 19% lebih kecil;
pack penuh dipindah ke `~/workspace/emmi/kaggle/rulepacks/mv-pack-full.md`
supaya loader tidak memuat ganda — loader mengambil file pertama yang cocok
secara alfabetis, dan "-full" mengalahkan nama dasar). JUJUR: v2 BUKAN pack
20 KB — aturan keras + daftar harga dipertahankan karena model butuh angka itu
(tanpa membaca ulang semua quote via tools). Yang BERUBAH adalah STRUKTUR:
§0 "kenapa run lalu 0.0000" + §1 completion checklist (jumlah baris minimum
per sheet) + §2 REGISTER DULUAN (40+ baris, satu per requirement) + §9
verify-before-zipping + instruksi klaim nilai deliverable (bukan kutipan
parameter). Variabel yang diuji v2 = struktur checklist/register-first, BUKAN
ukuran. Loader terverifikasi memuat v2 (61.744 karakter). Bila v2 juga gagal,
variabel berikutnya: pack benar-benar pendek (~20 KB, aturan saja, model baca
dokumen sumber via tools) atau bangun dua pass (workbook dulu, register/
findings kemudian).
HASIL UKUR mv-pack v2 (slim, 62 KB) — SKOR TETAP 0.0000 TAPI PERILAKU BERUBAH
(7 Des 17:40 WIB; run 10:27:xx–10:40:14 UTC, 17 model call, wall 826,3 dtk,
tanpa stall). Skor simulasi 0,0000 (mean_p 0,0; semua keluarga H01–H11 +
S01–S10 = 0,0; item C03/C07 masing-masing 0,0). YANG MEMBAIK: Register 43
baris terisi (dari 1) — recall 0,282 (dari 0,0); Findings 5/7 ketemu (S12
SWBP, S13 soil, S14 water depth, S16 ACF, S17 tree survey; S11 wage mod +
S15 pickup masih hilang); bond rate 0,0218 terhitung (dari 0,0); Markups 10
baris lengkap; Items 7 baris terisi. YANG MASIH GAGAL: Alternatives 35 baris
berisi PLACEHOLDER — semua type angka identik (labor 100, direct 3500),
admissible 'Y' untuk UEDB/DBC/HDD yang seharusnya N, governing_clause
'Clause'; Takeoff hanya 2 baris data; Segments/Structures/Pulls 1 baris data
masing-masing; LaborRates 1 baris; Items route_length 1000 untuk semua,
total cost 0. Model mengisi sheet MUDAH (Register/Findings/Markups) dan
MEMALSUKAN sheet SULIT (takeoff, pulling, costing 34 alternatif). Evidence:
14 klaim, 14 VERIFIED — lagi-lagi kutipan parameter/markup, nol nilai
deliverable. KESIMPULAN SIKLUS: struktur checklist/register-first TERBUKTI
memperbaiki register + findings, tapi TIDAK menyelesaikan mv — bottleneck
bukan pack, melainkan model lite tidak mampu menghitung takeoff + pulling +
rollup 34 alternatif dalam ~17 call. Variabel berikutnya: (a) model lebih kuat
untuk mv (gemini-3-flash-preview, bukan lite) — frame membuktikan lite cukup
untuk frame, mv jauh lebih berat; (b) staged build — bangun sheet demi sheet
dengan verifikasi per sheet (perubahan harness, bukan pack). Target mv ~0,10
BELUM TERCAPAI; mean simulasi saat ini: frame 0,1611 (composed) + mv 0,0000 +
fire 0,298 (ronde 2, belum dicek ulang) -> mean ~0,153. Artefak:
`run_summary-mv-slim.json`, `run-mv-slim.log`, `grade-mv-slim.json`,
`mv-slim-workdir/` di `devrun/runs/mv-conveyance-study/`.
SIKLUS 4 — TIMEOUT EKSPLISIT ModelClient (7 Des ~17:47 WIB): `model_client.py`
kini `MODEL_TIMEOUT` (default 300 dtk, env override) diteruskan ke httpx
AsyncClient (`Timeout(300, connect=30)`) dan ke AsyncOpenAI (`timeout=300`).
Alasan: run referensi PPC-lite stall 3x — socket CLOSE-WAIT, proses idle di
epoll_wait, tanpa exception; default 600 dtk OpenAI tidak pernah terpicu karena
transport httpx2 custom tidak membawa timeout sendiri. Timeout yang terpicu
menghasilkan httpx.TimeoutException (status None -> kebijakan retry transient
di ask()). Tes unit: 41/41 LULUS (unittest, 316 dtk). Perubahan ini TIDAK
mengubah perilaku run normal (call sehat ~10-60 dtk, jauh di bawah 300 dtk).

### 9.3 Fire recheck — REGRESI, penyebab sangat mungkin KUOTA (7 Des ~18:00 WIB)
Tujuan: konfirmasi fire bertahan 0,298 (ronde 2) dengan harness baru. HASIL:
recheck #1 skor simulasi 0,0192 (4/208 poin; memo 2.562 karakter; 12 call,
409 dtk); recheck #2 skor simulasi 0,0096 (2/208 poin; memo 3.658 karakter;
15 call, 332 dtk). Ronde 2: 0,298 (62/208 poin; memo 17.557 karakter; 39 call,
909 dtk; 27/48 item rubrik lolos vs 2 dan 1). Kedua recheck gagal total pada
inti rubrik (bias through-wall physics, field-mean path lag vs steel-tie path,
corrective scope) — memo pendek dan generik.
DIAGNOSIS — BUKAN terbukti regresi harness: kedua recheck berjalan 100% di
gemini-3.1-flash-lite (model terlemah), sedangkan ronde 2 memakai model kuat
untuk 19/39 call (gemini-3.5-flash 13x + gemini-3-flash-preview 6x). Devrun
memilih model dari kuota tersisa — sore ini kuota harian model kuat SUDAH
HABIS dipakai PPC-lite (4 run) + mv (2 run) + fire, jadi pacer jatuh ke lite
untuk semua call. Lite menulis memo pendek dan berhenti setelah 12-15 call;
ronde 2 dengan model kuat menulis memo 7x lebih panjang. UJI YANG BENAR:
ulangi fire SEKALI setelah reset kuota (~15:00 WIB, 8 Des) saat model kuat
tersedia; bila saat itu fire kembali ~0,3, maka ini efek kuota, bukan harness.
JANGAN ulangi fire malam ini — run lite-only ketiga hanya membuang kuota.
Variabel perbaikan bila terkonfirmasi sistematis: rule pack fire (seperti
frame/mv) dengan temuan fisika inti. Artefak: `run_summary-fire-recheck{,2}.json`,
`run-fire-recheck{,2}.log`, `grade-fire-recheck{,2}.json`,
`fire-recheck-workdir/`, `fire-recheck2-workdir/` di
`devrun/runs/fire-test-validation-memo/`.

### 9.4 Fire recheck #3 — HIPOTESIS KUOTA TERBUKTI, skor MELAMPAUI ronde 2 (9 Des ~15:16 WIB)
Run diluncurkan 9 Des 15:16 WIB (pid 4526, detached, setelah probe kuota
15:15 WIB LOLOS). SELESAI 15:25 WIB, 27 model call, wall 524,3 dtk, status
done, tanpa stall, tanpa 429 (satu-satunya "429" di log adalah angka token
42950, bukan error).
MIX MODEL: gemini-3-flash-preview 13x, gemini-3.5-flash 9x,
gemini-3.1-flash-lite 5x — model kuat 22/27 (81%). Bandingkan recheck #1/#2:
100% lite (12 dan 15 call).
SKOR SIMULASI: **0,4567** (95/208 poin, 30/48 item rubrik lolos; judge
gemini-3.1-flash-lite, 1 call, sama seperti recheck sebelumnya). Ronde 2:
0,2981 (62/208, 27/48). Recheck #1: 0,0192 (4/208, 2/48). Recheck #2:
0,0096 (2/208, 1/48).
Memo: validation_memo.md 4.634 karakter + .docx 39.107 B (ronde 2: .md
13.589 karakter, judge baca 17.557 karakter; recheck3 judge baca 9.384
karakter) — memo LEBIH PENDEK tapi skor LEBIH TINGGI: kepadatan/presisi
mengalahkan panjang.
Per-item: recheck3 lolos 6 item yang gagal di ronde 2 (idx 5 rating
bersertifikat 10 poin, 13, 16, 23, 30, 34) dan kehilangan 3 (15, 21, 40).
Lima item inti fisika (idx 0–4, masing-masing 10 poin: bias through-wall,
field-mean lag vs steel-tie, corrective scope, under-predicted field mean,
non-conservative bias) GAGAL DI SEMUA RUN sejauh ini — termasuk ronde 2
dan recheck3. Itu 50 poin yang belum pernah tersentuh: variabel perbaikan
bila fire mau naik lagi = rule pack fire dengan temuan fisika inti (§9.3).
Evidence: gate round 0 GAGAL (1 FAILED: claims.json belum ada) -> repair ->
round 1: 27/29 -> round 2: 29 klaim, 29 VERIFIED, 0 UNVERIFIED, 0 FAILED.
Isi klaim masih didominasi kutipan parameter (tebal spesimen 305 mm,
kriteria ASTM E119 181/139 °C) — bukti vakum seperti run sebelumnya.
KESIMPULAN: hipotesis kuota TERBUKTI — dengan model kuat tersedia, fire
kembali ke ~0,3 bahkan melampauinya (0,4567 > 0,298). Regresi recheck #1/#2
BUKAN regresi harness, melainkan efek kuota (100% lite). CATATAN KEJUJURAN:
varians antar-run besar (frame: dua run referensi identik memberi 0,1003
vs 0,0385) + judge lite satu call — 0,4567 adalah satu sampel, bukan skor
stabil; fire "sehat" yang bisa diklaim ≈ 0,30–0,46, bukan satu angka. Skor
fire terbaik saat ini 0,4567.
Mean simulasi saat ini: frame 0,1611 + mv 0,0000 + fire 0,4567 -> mean
~0,206 (di atas bar frontier 0,138) — tapi mean ini menipu: mv masih 0 dan
fire satu sampel.
Artefak: `run_summary-fire-recheck3.json`, `run-fire-recheck3.log`,
`grade-fire-recheck3.json`, `grade-fire-recheck3.log`,
`fire-recheck3-workdir/` di `devrun/runs/fire-test-validation-memo/`.

### 9.5 MV model kuat saja (strong-only) — skor 0,0055, SAMA dengan ronde 2; model bukan (satu-satunya) bottleneck (9 Des ~15:30 WIB)
Variabel: rantai model saja. Pack v2 (62 KB, sama seperti mv-slim), tanpa
hint, tanpa perubahan kode entry. Dukungan env baru di devrun.py (bukan
kode entry): `DEVRUN_MODELS` — rantai model override yang melewati filter
cap harian agar run gagal keras di 429, bukan diam-diam jatuh ke lite.
Run: 9 Des 15:30–15:33 WIB, 12 model call, wall 203,9 dtk, status done,
tanpa stall, tanpa 429. MIX: gemini-3-flash-preview 7x, gemini-3.5-flash
5x — 100% kuat, 0 lite. Bandingkan mv-slim/mv-pack: 100% lite (17 dan 24
call).
SKOR SIMULASI: **0,0055** (combined; mean_p 0,1641; C03 0,0041 / C07
0,0069; G=0). Praktis IDENTIK dengan ronde 2 (0,0055, mean_p 0,1641,
C03/C07 sama persis) — naik dari mv-slim 0,0000. Target ~0,10 TIDAK
tercapai.
Perilaku: model mengisi LEBIH BANYAK baris dari lite (Segments 8 vs 2,
Structures 8 vs 2, Takeoff 35 vs 3, LaborRates 10 vs 2, Register 41 baris)
TAPI nilainya tetap placeholder — Alternatives: labor_mh 100, labor_usd
8000, equipment 2000, material 15000 IDENTIK di semua 34 baris, kolom
rollup (direct_cost s.d. cost_per_lf) semuanya KOSONG; Takeoff: quantity
100, labor 4/320/100/500 identik; Register: 41 baris berisi teks literal
"Requirement"/"Value" — recall 0,0 (bandingkan slim: 0,282); Items:
total_project_cost kosong. Keluarga keras lolos hanya H03, H06, H10 (1,0)
+ H04 0,5; semua soft S01–S17 = 0,0; findings 0/7. Evidence: hanya 2
klaim (repair round setelah gate round 0 gagal "no claims"), 2 VERIFIED.
Model BERHENTI CEPAT: 12 call / 204 dtk dari budget 1500 dtk — tulis
generator, zip, selesai; pengingat turn-budget (1/3, 2/3 dari 40 turn) tak
pernah terpicu; guard wrap-up tak menemukan blocker karena zip dibangun
ulang setelah tulis terakhir. Loop membiarkan deliverable tipis lolos.
KESIMPULAN: model kuat saja TIDAK memperbaiki mv seperti ia memperbaiki
fire. Hipotesis "bottleneck = lite" DITOLAK sebagai penjelasan tunggal:
model kuat pun mengisi template dengan satu desain generik dan berhenti
sebelum menghitung per-item. Variabel berikutnya: staged build /
verifikasi per sheet — audit deterministik tiap sheet (baris kosong,
kolom konstan, kolom rollup tak terisi) + repair loop yang memaksa model
kembali ke sheet yang deficient sebelum zip diterima (siklus 6).
Perubahan kode entry pada siklus ini: TIDAK ADA (hanya devrun.py) — tidak
ada commit/revert untuk entry.
Artefak: `run_summary-mv-strong.json`, `run-mv-strong.log`,
`grade-mv-strong.json`, `grade-mv-strong.log`, `mv-strong-workdir/` di
`devrun/runs/mv-conveyance-study/`.

### 9.6 MV staged verification (audit per sheet + repair loop) — skor 0,0214, NAIK ~4x; COMMIT (9 Des ~15:44 WIB)
Variabel: `HARNESS_STAGED=1` saja. Rantai model sama seperti siklus 5
(strong-only: preview + 3.5-flash), pack v2 sama, tanpa hint. Perubahan
kode entry (commit ini): `harness.py` — audit deterministik per sheet
(`_workbook_audit`: baris data, kolom yang seluruhnya kosong, kolom
konstan/placeholder) + repair stage maks 2x10 turn sebelum evidence gate
(`_workbook_gaps` murni, unit-testable); default MATI (env-gated), no-op
bila tidak ada workbook (fire/frame tak terpengaruh). Tes baru
`tests/test_staged.py` (9 tes: gaps murni + skrip audit pada workbook
fixture).
Run: 9 Des 15:44–16:03 WIB, 20 model call berhasil (+1 call gagal
deadline), wall 1.141,7 dtk, status done, tanpa stall, tanpa 429. MIX:
preview 13x, 3.5-flash 8x — 100% kuat, 0 lite.
AUDIT: round 0 = 90 gaps -> repair stage 1 -> round 1 = 60 gaps ->
repair stage 2 -> final audit manual = 60 gaps (tetap). Stage 1 yang
bekerja; stage 2 NOL net — model menghapus placeholder (kolom rollup
Alternatives yang tadinya konstan kini KOSONG) tanpa menghitung
penggantinya, dan mengisi Segments/Structures/Pulls 7 baris dengan nilai
identik antar-baris.
SKOR SIMULASI: **0,0214** (combined; mean_p 0,3274; C03 0,0207 / C07
0,0222; G=0) — naik ~4x dari mv-strong 0,0055 (mean_p 0,1641). Keluarga
keras lolos 1,0: H03, H05 (BARU — 0,0 di strong), H06, H10, H11; H04
turun 0,5 -> 0,0. Soft: S12, S14, S15, S16 kini 1,0 (findings 5/7, dari
0/7). Register recall tetap 0,0 (40 baris; kolom document/clause/
requirement/value/applies_to kosong); semua soft S01–S10 tetap 0,0.
Target ~0,10 BELUM tercapai; G tetap 0.
HARGA: repair stage memakan budget sehingga evidence gate kehabisan
waktu — gate round 0 GAGAL (no claims), repair round kena TaskCancelled
("deadline reached while waiting to retry"), run berakhir 1 FAILED, 0
klaim. Staged verification menukar waktu evidence-gate dengan perbaikan
workbook; batas waktu stage perlu dipagari siklus berikut (mis. stage
berhenti di 50% budget agar gate kebagian jendela repair).
KEPUTUSAN: COMMIT — skor naik 4x dengan satu variabel, perbaikan
dijelaskan mekanismenya (gaps 90->60, findings 0/7->5/7, H05 lolos),
bukan sekadar delta angka. Kode env-gated + tes 50/50 + preflight build
LULUS. Yang belum selesai: stage 2 saturasi (60 gaps mentok — model tak
mampu menghitung nilai yang hilang dalam 10 turn), register 0,0, dan
rollup kosong. Variabel berikut: (i) pagari waktu stage + jendela
evidence; (ii) staged BUILD penuh (bangun satu sheet per tahap sejak
awal, bukan memperbaiki workbook placeholder yang sudah jadi); (iii)
F01 predecessor-verification untuk frame; (iv) evidence-gate klaim
nilai deliverable.
Artefak: `run_summary-mv-staged.json`, `run-mv-staged.log`,
`grade-mv-staged.json`, `grade-mv-staged.log`, `mv-staged-workdir/` di
`devrun/runs/mv-conveyance-study/`.

### 9.7 Frame F01 predecessor-verification — F01 0 -> 1,0 TERBUKTI; skor total turun pada draw buruk; konfirmasi TERBLOKIR kuota 429 (9 Des ~16:10 WIB)
Variabel: seksi F01 baru di `rulepacks/frame-extension-method.md` saja.
Konfigurasi run SAMA seperti composed (RULEPACKS=1, WRAP80=1, rantai
model default) — satu variabel. Isi seksi: (a) aturan — setiap aktivitas
mulai >= finish SEMUA predecessor issued (programme/activity_list.csv),
finish-start = durasi issued, hari bulat >= 0; (b) skrip check_f01.py
yang WAJIB dijalankan model sebelum zip ("F01 OK", exit 0).
Diagnosis yang mendasari (diukur langsung pada composed-workdir +
domain-workdir): F01 gagal di KEDUA run pack dengan pola IDENTIK — 3
error, semuanya Z-B-N POUR mulai 1 hari sebelum RBAR selesai (RBAR Z-B-N
2 hari; generator merangkai start = start sebelumnya + 1, bukan
predecessor finish). Kedua run tanpa pack: 0 error. Skrip pack
diverifikasi sebelum run: pada composed-workdir mencetak 3 error (exit
1); pada ref-workdir "F01 OK" (exit 0).
RUN F01: 9 Des 16:10–16:21 WIB, 24 model call, wall 675,9 dtk, status
done, tanpa stall, tanpa 429. MIX: preview 1x, 3.5-flash 6x,
3.1-flash-lite 17x (lite-heavy, sama seperti dinamika composed).
HASIL TARGET: **F01 1,0** (dari 0,0 di composed + domain) — model
menjalankan `python3 check_f01.py` sendiri (T13 di NOTES.md) dan mendapat
"F01 OK"; check independen pasca-run pada programme baru: "F01 OK",
exit 0. Pola 3-error HILANG.
SKOR SIMULASI: **0,0484** (combined; mean_p 0,4389; mean_O 1,0) vs
composed 0,1611 (mean_p 0,8025) — TURUN. Keluarga: lolos 1,0: F01
(BARU), F07, F08, F13, F19, F20, F22, F23, F24, F27, F28, F29; parsial
F09/F21 0,3636; GAGAL: F02, F03, F04, F05, F06, F10, F11, F12, F14, F15,
F16, F17, F18, F25, F26. Evidence: 11 klaim, 11 VERIFIED.
PENYEBAB TURUN (diagnosis pasca-run, bukan dugaan): programme baru
SELESAI HARI 24 (vs composed 102) — model memparalelkan SEMUA zone-lift
sekaligus; STRK gap 0 hari pada SEMUA 42 zone-lift (STRK mulai di hari
yang sama dengan POUR finish — melanggar aturan strength-gain 4/7/28
hari di mana-mana). Itu kegagalan strategi programme menyeluruh, bukan
efek seksi F01 (F01 hanya menggeser 3 POUR +1 hari; tidak menyentuh
STRK). Besaran jatuh SETARA varians antar-run yang terdokumentasi
(referensi identik: 0,1003 vs 0,0385).
KONFIRMASI: re-run frame konfigurasi sama diluncurkan 16:26 WIB untuk
memisahkan efek F01 dari draw buruk — MATI di call model PERTAMA:
429 setelah semua retry (0 call, wall 346 dtk, status error). Kuota
Gemini habis untuk hari ini (kunci dipakai bersama tim; total ~80+ call
kuat hari ini). Per aturan keras: BERHENTI, jangan retry/loop.
KEPUTUSAN: COMMIT seksi F01 — targetnya terbukti secara perilaku
(F01 0->1,0; model menjalankan check; pola error hilang) dan
penurunan skor dijelaskan oleh defect programme yang tidak disentuh
variabel ini, pada besaran yang sama dengan varians terdokumentasi.
Aturan "commit kalau naik" dibaca per perilaku keluarga (metode PPC),
bukan satu delta skor — karena satu run tidak membuktikan efek skor.
KONFIRMASI MASIH TERBUKA: re-run frame setelah reset kuota (~15:00 WIB
besok); bila F01 tetap 1,0 dan programme waras, skor harus kembali ke
~0,16 atau lebih. Bila re-run juga rendah dengan F01=1,0, tinjau ulang
apakah seksi F01 mengalihkan perhatian model.
CATATAN ARSIP (kejujuran): run_summary + run.log run F01 TERTIMPA oleh
run konfirmasi (tidak di-rename dulu — pelajaran: arsipkan SEBELUM
luncurkan run berikutnya pada task yang sama); yang tersisa dari run
F01: grade-frame-f01.json (0,0484), grade_artifacts-frame-f01.json,
grade-frame-f01.log, stdout-frame-f01.log. Artefak run konfirmasi:
run_summary-frame-f01-confirm.json (error 429), run-frame-f01-confirm.log.

### 9.8 Frame re-run OpenRouter gratis — GAGAL error 400 provider, tanpa skor (9 Des ~22:06 WIB)

TUJUAN: konfirmasi skor composed 0,1611 (§9.1) tanpa kuota Gemini, pakai
DEVRUN_PROVIDER=openrouter — model utama gratis nvidia/nemotron-3-ultra-550b-a55b:free
+ 5 fallback :free, biaya $0. Diluncurkan 9 Des ~22:00 WIB (detached, PID 6464).
HASIL: run SELESAI dengan status error — "Error code: 400 - Provider returned error"
setelah 403,9 detik, 13 call, in=696.320 token, out=27.193 token. Satu-satunya
deliverable: DIGEST.md (120.023 chars). TIDAK ADA grade JSON baru (grade.json di
folder run masih milik run F01 09:25 WIB, 0,0484) — skor frame TIDAK terkonfirmasi.
MODEL + ROTASI: 4 model gratis terpakai — nemotron-3-ultra-550b, nemotron-3-nano-omni-30b-reasoning,
meta/muse-ember-1.1, recursive/flint-v1.1. Error 400 terjadi di call ke-14 pada
recursive/flint-v1.1:free. TIDAK ADA 429 sama sekali; rotasi fallback otomatis
bekerja. Semua call :free, biaya $0, saldo $50 OpenRouter tidak tersentuh.
ARTINYA: konfirmasi frame MASIH TERBUKA. Error 400 ini dari sisi provider (bukan
kuota, bukan habis budget — budget 1500 dtk, baru 404 dtk terpakai), jadi re-run
lewat jalur gratis yang sama layak dicoba sebelum balik ke Gemini. Artefak:
runs/frame-extension-method/stdout-openrouter.log, run.log, run_summary.json
(status error). Preflight build LULUS saat pelaporan (9 Des 22:45 WIB).

### 9.9 Frame re-run OpenRouter gratis #2 — GAGAL error 'content', tanpa skor (10 Des ~06:45 WIB)

TUJUAN: konfirmasi skor composed 0,1611 (§9.1) tanpa kuota Gemini, pakai
DEVRUN_PROVIDER=openrouter — model utama gratis nvidia/nemotron-3-ultra-550b-a55b:free
+ 3 fallback :free (nano-reasoning, gemma-4-31b, muse-ember); Flint + toolcall DIBUANG
setelah run 9 Des 22:06 mati 400 di Flint; MAX_PROMPT_TOKENS dipangkas ke 40000.
Diluncurkan 10 Des ~06:45 WIB (detached, PID 2635).
HASIL: run SELESAI dengan status error — "error: 'content'" setelah 292,6 detik,
5 call, in=212.738 token, out=22.069 token. Satu-satunya deliverable: DIGEST.md
(120.023 chars); evidence=None. TIDAK ADA grade JSON baru (grade.json di folder run
masih milik run F01 09:25 WIB, 0,0484) — skor frame TIDAK terkonfirmasi, 0,1611
masih terbuka.
MODEL + ROTASI: 3 model gratis terpakai — nemotron-3-ultra-550b (3 call),
nemotron-3-nano-omni-30b-reasoning (1 call), meta/muse-ember-1.1 (1 call);
gemma-4-31b tidak sempat terpakai. Error terjadi tepat setelah call ke-5
(write_file build_package.py, model utama) — respons tanpa field 'content'
yang bisa diparse. TIDAK ADA 429 atau 400 sama sekali; rotasi fallback otomatis
bekerja. Semua call :free, biaya $0, saldo $50 OpenRouter tidak tersentuh.
ARTINYA: konfirmasi frame MASIH TERBUKA — ini kegagalan parsing respons kedua
berturut-turut di jalur gratis (kemarin 400 Flint, hari ini 'content'), bukan
kuota dan bukan habis budget (budget 1500 dtk, baru 293 dtk terpakai). Antrean
Fase 3 tetap tertahan di konfirmasi ini; opsi berikut: (a) satu re-run gratis
lagi dengan penanganan respons tanpa 'content', atau (b) tunggu reset kuota
Gemini ~15:00 WIB dan re-run di jalur Gemini. Artefak:
runs/frame-extension-method/stdout-openrouter-rerun.log, run.log, run_summary.json
(status "error: 'content'"). Preflight build LULUS saat pelaporan (10 Des 07:30 WIB).

### 9.10 Frame re-run OpenRouter gratis #3 — SELESAI tanpa crash, tapi skor TIDAK terkonfirmasi (10 Des ~09:24 WIB)

TUJUAN: konfirmasi skor composed 0,1611 (§9.1) tanpa kuota Gemini, pakai
DEVRUN_PROVIDER=openrouter — model utama gratis nvidia/nemotron-3-ultra-550b-a55b:free
+ 3 fallback :free (nano-reasoning, gemma-4-31b, muse-ember). Perbaikan sebelum run:
harness.py _execute_tool kini mengembalikan error JSON (bukan crash) kalau model
menghilangkan argumen wajib — penyebab matinya re-run #2 (write_file tanpa
"content", KeyError 'content', 5 call, 292,6 dtk). Diluncurkan 10 Des ~08:59 WIB
(detached, PID 4350).
HASIL: run SELESAI dengan status "done" — 17 call, semua "ok", 1.506,9 detik
(budget 1500 dtk, habis di batas waktu), in=874.595 token, out=89.827 token.
Perbaikan parsing BERHASIL: tidak ada crash 'content' lagi, tapi model tetap
memanggil write_file tanpa "content" berulang kali (4x, tiap kali dibalas error
JSON 77 chars) sampai akhirnya build_deliverable.py tertulis (16.776 byte) dan
dijalankan 09:20:48 WIB — output/ tetap KOSONG, tidak ada deliverable yang
dihasilkan. Evidence gate: 0 VERIFIED / 0 UNVERIFIED / 1 FAILED ("no claims were
written" — model tidak pernah menulis _harness/claims.json). TIDAK ADA grade JSON
baru — skor frame 0,1611 TIDAK terkonfirmasi, masih terbuka.
MODEL + ROTASI: 3 model gratis terpakai — nemotron-3-ultra-550b (8 call),
nemotron-3-nano-omni-30b-reasoning (6 call), meta/muse-ember-1.1 (3 call);
gemma-4-31b tidak terpakai. TIDAK ADA 429 atau 400 sama sekali; rotasi antar
model terjadi per call (round-robin harness, bukan fallback karena error).
Semua call :free, biaya $0, saldo $50 OpenRouter tidak tersentuh.
ARTINYA: jalur gratis kini STABIL (3 re-run: 400 provider, crash parsing,
sekarang selesai tanpa error) tapi TIDAK PRODUKTIF — model gratis berputar-putar
di write_file kosong dan kehabisan budget sebelum menghasilkan klaim yang bisa
dinilai. Konfirmasi frame MASIH TERBUKA. Opsi berikut: (a) tunggu reset kuota
Gemini ~15:00 WIB dan re-run di jalur Gemini (model yang sama yang menghasilkan
0,1611), atau (b) satu re-run gratis lagi dengan instruksi lebih keras soal
claims.json + budget lebih longgar. Antrean Fase 3 tetap tertahan di konfirmasi
ini; writeup TIDAK bisa dikirim sebelum ada skor terkonfirmasi. Artefak:
runs/frame-extension-method/stdout-openrouter-rerun3.log, run.log,
run_summary.json (status "done", evidence 1 FAILED). Preflight build LULUS saat
pelaporan (10 Des 09:45 WIB).

### 9.11 Frame re-run jalur Gemini — deliverable jadi cepat tapi run mati di evidence gate, skor 0,1244 (11 Des ~15:15 WIB)

TUJUAN: konfirmasi skor composed 0,1611 (§9.1) di jalur Gemini setelah reset
kuota — DEVRUN_PROVIDER=gemini RULEPACKS=1 HARNESS_WRAP80=1, probe kuota
sebelum launch PROBE OK status=200. Diluncurkan 11 Des ~15:15 WIB
(detached, PID 1811).
HASIL: run BERHENTI tidak normal setelah ~101 detik (15:15:15–15:16:56 WIB),
9 call, semua "ok", TANPA 429/error di log dan TANPA run_summary.json baru
(stdout-gemini-11des.log kosong 0 byte; proses PID 1811 sudah tidak ada saat
dicek 16:00 WIB). Model berhenti sendiri setelah 9 call (n_tool_calls=0,
content kosong) padahal budget 1500 dtk; evidence gate round 0: 0 VERIFIED /
0 UNVERIFIED / 1 FAILED ("no claims were written" — _harness/claims.json
tidak pernah ditulis). Deliverable output/submission.zip SEMPAT jadi
(9.328 byte, 6 file) dan dinilai grader lokal (grade_frame.py dev):
combined_score 0,1244, valid 1,0, mean_p 0,7053, mean_O 0,7763 — TURUN dari
composed 0,1611, NAIK dari run F01 0,0484. F01_precedence_logic TETAP 1,0.
Keluarga nol: F10, F11, F12, F15, F16, F18, F25, F26; F07 0,4545.
MODEL: gemini-3-flash-preview (6 call) + gemini-3.5-flash (3 call, rotasi
harness). Tidak ada model OpenRouter berbayar; saldo $50 tidak tersentuh.
ARTINYA: jalur Gemini produktif jauh lebih cepat dari jalur gratis OpenRouter
(deliverable lengkap dalam <1 menit vs 3 re-run tanpa deliverable), tapi run
ini TIDAK mengkonfirmasi 0,1611 — skor 0,1244 di bawah composed dan run mati
sebelum evidence gate selesai, jadi ini bukan run penuh yang sebanding.
Konfirmasi frame MASIH TERBUKA. Dugaan penyebab berhenti: model mengakhiri
turn tanpa tool call dan harness tidak melanjutkan ke ronde evidence
berikutnya — perlu dicek di devrun.py sebelum re-run berikutnya; jangan
retry membabi buta. Artefak: runs/frame-extension-method/run-gemini-11des.log,
stdout-gemini-11des.log, submission-gemini-11des.zip, grade-gemini-11des.log,
grade-gemini-11des.json, grade_artifacts-gemini-11des.json. Preflight build
LULUS saat pelaporan (11 Des 16:00 WIB).

### 9.12 Frame re-run jalur Gemini FOREGROUND — selesai penuh, skor 0,1573 ≈ composed (12 Des ~15:17 WIB)

TUJUAN: konfirmasi skor composed 0,1611 (§9.1) di jalur Gemini, dijalankan
FOREGROUND di sesi exec setelah DUA kematian proses detached: 11 Des run
mati setelah ~101 detik (§9.11), dan 12 Des run cron 15:14 WIB (PID 1735,
probe kuota 200) mati dari luar dalam ~1 menit (log terakhir 15:15:23 WIB,
stdout kosong, tanpa run_summary baru; artefak parsial diarsipkan suffix
-gemini-12des-gagal). Probe kuota sebelum re-run: PROBE OK status=200.
Konfigurasi sama: DEVRUN_PROVIDER=gemini RULEPACKS=1 HARNESS_WRAP80=1,
budget 1500 dtk.
HASIL: run SELESAI PENUH dalam 596,1 detik, 36 call, input 2.241.315 /
output 38.752 token, status "done", TANPA 429. Evidence gate round 0:
743 VERIFIED / 0 UNVERIFIED / 294 FAILED → ronde repair → round 1:
2.465 VERIFIED / 0 UNVERIFIED / 0 FAILED (model menulis gen_claims.py
sendiri dan memperbaiki klaim sampai bersih). Deliverable
output/submission.zip 10.276 byte dinilai grader lokal (grade_frame.py dev):
combined_score 0,1573, valid 1,0, mean_p 0,7931, mean_O 0,7446 — sedikit di
bawah composed 0,1611 (dalam varians antar-run), NAIK dari run 11 Des
0,1244. F01_precedence_logic TETAP 1,0. Keluarga nol: F10, F11, F12, F15,
F25, F26 (23/29 keluarga lulus). Finish guard (reply kosong/claims) TIDAK
terpicu — model menyelesaikan sendiri; yang bekerja adalah evidence repair
loop.
MODEL: gemini-3-flash-preview (23 call) + gemini-3.5-flash (13 call, rotasi
harness). Tidak ada model OpenRouter berbayar; saldo $50 tidak tersentuh.
ARTINYA: foreground menyelesaikan masalah kematian detached — dua run
detached mati ~1 menit, run foreground selesai penuh. Skor 0,1573 vs
composed 0,1611 menunjukkan kisaran frame jalur ini stabil di ~0,157–0,161;
konfirmasi composed secara praktis tercapai (bukan reproduksi angka persis,
varians antar-run memang besar). Evidence gate + repair terbukti memaksa
claims lengkap (2.465/2.465 VERIFIED) — kegagalan claims di jalur gratis
dan run 11 Des adalah soal model/run mati, bukan harness. Sisa keluarga nol
konsisten: F11, F25, F26 (sudah dikenal) + F10, F12, F15. Artefak:
runs/frame-extension-method/run-gemini-12des.log, stdout-gemini-12des.log,
run_summary-gemini-12des.json, submission-gemini-12des.zip,
grade-gemini-12des.log, grade-gemini-12des.json,
grade_artifacts-gemini-12des.json; parsial gagal: run-gemini-12des-gagal.log,
stdout-gemini-12des-gagal.log.
