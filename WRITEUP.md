# emmi-bukti-harness: evidence-first engineering agents

**Headline finding:** when an engineering agent stalls, it is usually not
that the model is not smart enough. It is looking at the wrong numbers.
Our harness therefore spends its effort before the model ever runs --
translating the project folder into a digest the model can actually use --
and after the model runs, verifying every number deterministically instead
of asking the model to check itself.

**Status: DRAFT.** No dev-set run has been performed yet. The score-vs-cost
figure and the failure breakdown below are preliminary: the cost curve is
an external published measurement, and the breakdown mixes published
failures with our synthetic local tests. Both will be replaced by our own
29-task dev measurements once the gated dataset and a model route are
available. Nothing in this draft claims a dev-set score we do not have.

## 1. Architecture

![Figure 1: architecture](fig1-architecture.svg)

The harness is a WebSocket server (`serve.py`, protocol v1). For each
task the evaluator sends the instruction; the harness drives the model
through the egress proxy only, and drives the task container through the
protocol's `exec` / `read_file` / `write_file` / `http` requests. The
model never touches the task container directly and never browses the
internet. Three deterministic helpers are copied into the task container
and run there with no model calls: `digest.py`, `lookup.py`, and the
verifiers in `evidence.py`. The agent loop itself is a plain tool-calling
loop (bash, read, write, lookup, MCP call), capped at 40 turns and a
25-minute hard budget, with a 4-minute wrap-up before the deadline.

Target model: `google-cloud/gemini-4-neon`, the highest published
native-harness score on ple-bench.com (0.507, ahead of Claude Opus 5.5 at
0.483 and Gemini 4 Carbon at 0.468). Local development may use any
open-weight or personal-API model; the submitted `model_api` stays a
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

Our digest therefore does four things the model will not do on its own:
small tables in full (a 15-row schedule shown as 6 rows is the same as
showing none); a DXF census with every label grouped by layer; rule lines
(sentences containing `shall`, `=`, inequalities or units); and a
conflict scan quoting every line containing superseded, differ, accepted
by RFI, erected position, record set, or supersedes, verbatim. Openings
are classified by mark prefix (D door, P penetration, L window, EY
equipment); a window run is still a pier, as a spandrel.

The second half of the failure analysis is what does NOT work. Seven
plausible improvements were tried in the same published measurement and
all failed: generic self-check (0.224, down 0.03), numeric cross-check
(flat, at three times the cost), contract check (0.210), fresh-context
critic (inside the noise), milestone enforcer (never fired -- the file
existed, the content was wrong), output compression (tokens doubled: the
model re-read the files), and forced method extraction (0.197, down
0.09). Read together there is one cause: a model cannot fix an error it
does not understand. Verification after the fact only works when the
model already knows the right answer. When it does not, asking it to
check its work replays the same faulty reasoning and doubles the bill.
The numeric audit is the clearest case: it wrote a genuine second
derivation, but the premises were still wrong, so both numbers were
wrong in the same way and agreed with each other.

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
an explicit conversion, so only identical units pass without one. Our
own tests caught exactly that looseness, and a second bug -- a CSV
recomputation first ran in the serve container, where the project files
do not live -- before the mock end-to-end run passed.

![Figure 3: failure breakdown](fig3-failure-breakdown.svg)

## 3. Engineering reasoning: one concrete task

Take the structural task from the published measurement as the worked
example, because it is the task we have real numbers for. A licensed
engineer starts from the record set, not the drawing: they read the
erection log, find the RFI-041 note, and take five piers, not seven.
They read the cost cap (¥395k) and the reference seismic weight (2,171
kip) from the schedules, then check the diaphragm shear against the
code clause the lookup returns (SDC-02 §12.11.2.2.1 for the parapet
lever arm; FEMA P-2192 Eq 12.10-1 for Fpx, with its minimum and
maximum). The agent's trajectory in the baseline run did the opposite:
it read the drawing first, assumed seven piers, computed cleanly from
the wrong premises, and produced a deliverable that looked finished
while failing all twenty-one gates. Where its reasoning held up was the
arithmetic itself; where it took shortcuts was document selection --
which file governs, which table is current, which number is a cap rather
than a result. The domain skills that separated passes from failures
were reading a drawing callout against the record set, checking a code
table instead of recalling it, and running a solver rather than
estimating. Our digest and lookup exist to force the agent onto the
engineer's path: the conflict scan puts the governing line in front of
it before it calculates, and the lookup returns the clause passage with
file and page instead of a recalled paraphrase.

The hardest task in the same measurement shows the limit honestly.
Rebuilding a 27 x 21 m data hall and routing three overhead services
with zero hard clashes, full connectivity and 80% row coverage does
not converge by feedback: show the model the clashes and coverage
falls to 0.55; show it the coverage and seven clashes appear. One
metric can be optimised; several coupled ones do not converge. Our
geometry checker (bounding boxes, 1 mm clash threshold, connected
components, per-row coverage) is therefore a measurement instrument,
not a repair loop: it records the remaining clash honestly rather than
letting the model iterate until the budget dies.

## 4. Cross-model generalizability

The dev-set comparison this section requires has not been run yet: it
needs the gated 29-task dataset and a model route, both blocked (see
§6). The design is built for it. The harness calls every model through
the same OpenAI-compatible interface, so switching models is a one-line
change of `model_api`; Claude models get explicit cache breakpoints,
Gemini models cache automatically. The planned comparison is Gemini 4
Neon (target, published native score 0.507) against Claude Opus 5.5
(0.483) on the 29 dev tasks, with digest and evidence gate identical
in both runs, so any difference is the model, not the harness. We
expect the digest and conflict scan to help every model (they fix the
input, not the reasoning); clause lookup should help only models that
recall code clauses wrongly. Cost will be reported per model, because
Stage 2 ranking is a performance-cost Pareto frontier, not a raw score
table.

## 5. Efficiency and scaling

![Figure 2: score vs cost](fig2-score-vs-cost.svg)

The published budget experiment is the clearest efficiency result we
have, and it is counter-intuitive: a twentyfold token difference moved
the score by ±0.03, inside the single-task standard deviation of ±0.05.
Uncapped, one task took 2,016 seconds, 22.75M input tokens (99.5%
cache hits) and ¥1.55 for a score of 0.257. At a 20-minute cap: 398
seconds, 2.79M tokens, ¥0.56, score 0.259. At 10 minutes: 146 seconds,
0.42M tokens, ¥0.14, score 0.227. At 25 minutes: 708 seconds, 6.0M
tokens, ¥0.78, score 0.284. The budget is not "time to think harder".
It is "no time to repeat": forcing a close makes the deliverable more
complete, because there is no budget left for a third pass over the same
drawing. Our harness therefore clamps every task to 25 minutes by
default and wraps up 4 minutes before the deadline. The remaining
headroom is not in more tokens -- it is in the input digest, which runs
before any model call and costs no tokens at all. On two synthetic
tasks our digest reproduced 25/25 table rows and surfaced 3/3 conflict
lines, and BM25 lookup returned the correct passage first in 5 of 6
queries (the miss had no matching passage, where it correctly returned
nothing). Our own dev-set score-vs-cost curve is pending the dev run.

## 6. What is still missing

Three blockers, stated plainly. First, the 29 dev tasks are a gated
Hugging Face dataset; downloading them needs an account, accepted terms
and a read token, which only the account owner can provide. Second, a
model route for local runs needs either a Google Cloud project for
`kit/model_proxy` or a personal LLM key; neither exists in this
workspace. Third, Docker, `uv` and Harbor are not installed here, so
`kit check` and `eval/run.py` cannot run in this environment at all.
Until those are cleared, the honest status is: the harness is written,
its deterministic parts are unit-tested, its full loop passes a mock
end-to-end run (fake evaluator, fake model, real `serve.py`: deliverable
written, digest before any model call, evidence 2 VERIFIED / 0 FAILED),
and no dev-set score is claimed. The next step is a real dev run with
two models, which will fill in this writeup with our own numbers -- or
show that the design does not hold, in which case that is what we will
report.
