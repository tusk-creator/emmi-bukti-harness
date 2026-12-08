# emmi-bukti-harness: evidence-first engineering agents

**Headline finding:** when an engineering agent stalls, it is usually not
that the model is not smart enough. It is looking at the wrong numbers.
Our harness therefore spends its effort before the model ever runs --
translating the project folder into a digest the model can actually use --
and after the model runs, verifying every number deterministically instead
of asking the model to check itself.

**Status: revised 8 Dec 2026 with verified dev measurements and Phase 3 hill-climbing.** Stage 1 was submitted 29 Nov 2026 (1,882 words). This revision replaces the preliminary figures with our own measured dev runs: three tasks, scored with each task's own grader code on the dev split. These are **simulated scores, not official Harbor scores** -- the official eval needs Docker and Harbor, which cannot run on our VM (see §6). Code: https://github.com/tusk-creator/emmi-bukti-harness, commit 064ec58. The dev set is complete: 29 of 29 tasks, 4,856 files, 537 MB, verified against the Hugging Face repo file list.

## 1. Architecture

![Figure 1: architecture](fig1-architecture.svg)

The harness is a WebSocket server (`serve.py`, protocol v1). For each task the evaluator sends the instruction; the harness drives the model through the egress proxy only, and the task container through the protocol's `exec` / `read_file` / `write_file` / `http` requests. The model never touches the task container directly and never browses the internet. Three deterministic helpers run inside the task container with no model calls: `digest.py`, `lookup.py`, and the verifiers in `evidence.py`. The agent loop is a plain tool-calling loop (bash, read, write, lookup, MCP call), capped at 40 turns and 25 minutes, with a 4-minute wrap-up.

Two loop features matter below: a persistent working-notes list (one compact line per tool call) fixes the trimmed-history amnesia that made small models re-read the same files for 10-30 turns, and a wrap-up guard refuses to end a run while a build script the model wrote has never run, or while a deliverable is older than a source written after it.

Target model: `google-cloud/gemini-4-neon`, the highest published
native-harness score on ple-bench.com (0.507, ahead of Claude Opus 5.5 at
0.483 and Gemini 4 Carbon at 0.468). Local development used the free
Gemini tier instead (see §4); the submitted `model_api` stays a
`google-cloud/<id>`.

## 2. Insight and failure analysis

The failure pattern that shaped this design is documented in a published
independent measurement (Norwin Yu, November 2026, one structural task,
DeepSeek Flash off-peak). The first run scored 0.223: a partial score of
0.559 that looks reasonable, but all twenty-one hard gates failed at
once -- any one failing erases sixty percent of the score, because the
reward is 0.4 x partial + 0.6 x [all gates pass] x objective. The cause
was not arithmetic. The design scheduled seven wall piers where the
as-built log recorded five; the cost came out at ¥429k against a ¥395k
cap; the seismic weight was 3,449 kip against a reference of 2,171. The
model could calculate. It had simply not read those numbers, and had
assumed a typical value instead.

That is the non-obvious lesson: **the score lives in the input, not in
the prompt.** The same measurement shows the fix. Adding an input digest
moved the partial score from 0.559 to 0.618; adding a conflict scan moved
it to 0.706 and failing gates from 11 to 6; adding clause lookup moved it
to 0.706 with 5 failing gates, total 0.284. The largest single jump was
the conflict scan: the erection log said, in a surveyor's note, "erected
positions differ from PC-101 Rev 2, accepted by RFI-041". The drawing is
not where the wall is; the record set is. No model will compare seven
files looking for the sentence that says "I am out of date".

Our digest therefore does four things the model will not do on its own: small tables in full; a DXF census with every label grouped by layer; rule lines (sentences containing `shall`, `=`, inequalities or units); and a conflict scan quoting every line containing superseded, differ, accepted by RFI, erected position, record set, or supersedes.

The second half is what does NOT work. Seven plausible improvements were tried in the same measurement and all failed: generic self-check (0.224), numeric cross-check (flat, at three times the cost), contract check (0.210), fresh-context critic (inside the noise), milestone enforcer (never fired), output compression (tokens doubled), forced method extraction (0.197). One cause: a model cannot fix an error it does not understand, so asking it to check its work replays the same faulty reasoning and doubles the bill.

At scale the same pattern holds: across 86 published model/harness pairs, 23.2% of runs score 0%; of those, 25.3% end with no gradable deliverable, 4.3% hit the time budget or an agent error, and 70.4% deliver files graded 0%.

Our evidence gate is built around that finding. It never asks the model
to check itself. Every number in a deliverable must have a row in
`claims.json` with a source, and the harness verifies each claim by
quoting the source file and line, or by deterministic recomputation
(re-adding a CSV column, evaluating a formula, checking units, or
running a geometry check) inside the task container. A claim that fails
is sent back for one repair round, at most two; anything still
unverified is labelled UNVERIFIED in `EVIDENCE.md`, never hidden. A
unit check that only compares unit families is not enough: kip and kN
are both force, but a value in kip against a source in kN still needs
an explicit conversion, so only identical units pass without one.

![Figure 3: failure breakdown](fig3-failure-breakdown.svg)

Figure 3 is now our own failure breakdown from the December dev runs,
not the preliminary mix: the mv task fails 12 hard families and all 34
soft-family checks across its two graded items, the frame task still
fails 7 families, and two runs produced no usable claims at all.

## 3. Engineering reasoning: one concrete task

Take the structural task as the worked example, because it is the task we have real numbers for. A licensed engineer starts from the record set, not the drawing: they read the erection log, find the RFI-041 note, and take five piers, not seven. They read the cost cap (¥395k) and the reference seismic weight (2,171 kip) from the schedules, then check the diaphragm shear against the code clause the lookup returns (SDC-02 §12.11.2.2.1; FEMA P-2192 Eq 12.10-1). The baseline agent did the opposite: it read the drawing first, assumed seven piers, computed cleanly from the wrong premises, and produced a deliverable that looked finished while failing all twenty-one gates. Its arithmetic held up; its document selection did not. Our digest and lookup force the agent onto the engineer's path: the conflict scan puts the governing line in front of it before it calculates.

The hardest task shows the limit honestly: rebuilding a 27 x 21 m data hall with zero clashes, full connectivity and 80% row coverage does not converge by feedback -- fixing clashes drops coverage to 0.55, fixing coverage brings seven clashes back. Our geometry checker is therefore a measurement instrument, not a repair loop.

## 4. Cross-model generalizability

The planned comparison -- Gemini 4 Neon against Claude Opus 5.5 on all
29 dev tasks -- has not run: both target models need paid access we do
not have. What we did run is a comparison of the routes we could
actually use, on the same three tasks, with digest and evidence gate
identical, so the differences are the model and the loop, not the
harness.

Groq free tier (29 Nov, gpt-oss-120b/20b, qwen3.8-27b) scored **0 on all three tasks**: no deliverable was ever produced, because ~1 call per minute and an 8,000-token request cap left the agent re-reading files until its budget died. Gemini free tier
(30 Nov, `gemini-3-flash-preview` with 3.5-flash fallbacks) finished
all three: fire-test-validation-memo **0.298**, frame-extension-method
**0.0381**, mv-conveyance-study **0.0169**, mean **0.118**. A second
Gemini round (2 Dec) added the wrap-up guard and a per-task technical
focus: frame rose to **0.1258** (partial score 0.3887 to 0.7085; the
strength-gain, shoring, reshoring, crane, yard and workspace families
all flipped from failing to passing), while mv fell to **0.0055** --
the new workbook covered all seven items but used one generic design instead of computing per-item values, losing hard families the earlier draft had passed. The fire score is unchanged from 30 Nov. Mean of the three
latest simulated scores: **0.1431**, above the 0.138 frontier bar on
this 3-task sample, carried by fire alone; two of the three tasks
still score G=0, so no objective credit anywhere yet.

A third round (7 Dec, Phase 3) tested the harness itself with a Propose-Probe-Compose cycle on frame: a rule pack for the hard families plus an 80% wrap-up warning, each probed alone and composed. Reference 0.1003, rule pack 0.1075, warning 0.0385, composed **0.1611** (23 of 29 families passing, our best frame score); the pack is now default-on, the warning stays opt-in because it never fired. Identical reference runs scored 0.1003 and 0.0385, so single-run deltas are noise and only per-family behaviour counts; the pack also has a side effect, family F01 dropping to 0. mv still scores 0.0000, though a slimmer pack filled 43 register rows and found 5 of 7 findings before the model fabricated the hard sheets. Fire fell to 0.0192 and 0.0096 on two rechecks that ran entirely on the lite model after the strong-model quota was exhausted, so a retest on the strong model is still pending; the latest three-task mean is 0.057, or 0.153 keeping the round-2 fire score.

Two honest caveats: the mv dev split grades only C03 and C07, and the same grader code shows G=0 on the heldout items too; and the fire score carries judge noise, a rubric judged by a lite model in one call.

## 5. Efficiency and scaling

![Figure 2: score vs cost](fig2-score-vs-cost.svg)

Figure 2 is now our own measurement: simulated dev scores at **$0
cash cost** on the free Gemini tier. The December runs cost nothing
but time: frame took 12 model calls and 532 seconds; mv took 40 calls
and 1,321 seconds; the 30 Nov fire run took 39 calls and 909 seconds.
Total Gemini usage for 2 Dec was about 2.2M input tokens, almost all
cache reads. For scale, the best published configuration averages 27M tokens, 63 minutes, and $17.18 per task; our runs cost $0 cash. The published budget experiment still frames the result:
a twentyfold token difference moved the score by ±0.03, inside the
single-task standard deviation of ±0.05, and a 25-minute cap scored
0.284 against 0.257 uncapped at a third of the cost. Our harness therefore clamps every task to 25 minutes by default and wraps up 4 minutes before the deadline: the budget is not "time to think harder" but "no time to repeat".


## 6. What is still missing

Three things, stated plainly. First, the official eval still cannot run here: Docker is installed and its daemon runs, but no container will start (session keyring and mount permissions; same failure with Podman and runc directly), so `kit check` and `eval/run.py` cannot run here, and no Harbor score is claimed. Second, the model route for Stage 2 is
unresolved: the free tier carried these runs, but it is rate-limited
and unpredictable (429s mid-run, one mv run killed by a runtime
restart), and the target model `gemini-4-neon` has no free tier at
all. Third, the mv correctness gap: the model writes values, never
live formulas, leaves the takeoff empty, and never records findings --
all seventeen soft families fail -- so the next work is a
deterministic admissibility check on the template values before the
model writes, or a repair pass driven by the grader's own family
notes, not more turns.

What is done: the harness is written and unit-tested (41/41 local
tests, including the wrap-up guard), its loop passes a mock
end-to-end run, and three dev tasks have verified simulated scores
with per-family breakdowns in `EXPERIMENTS.md` (§7–§9).
