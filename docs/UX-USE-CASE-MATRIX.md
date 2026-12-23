# UX use-case matrix

## Review action scope and guide wording — 5 November 2026 (#2009)

Reproduction on the current UI confirmed that **Pick a winner** already opens the
plan’s Review desk and **Choose here** already discloses its explicit winner button.
The remaining ambiguity was Library **Review next**: only its unreviewed count
explained the queue before opening it, despite adjacent bulk checkbox controls.
The guide also still named the removed **Review** and **Quick pick** actions.

Visible Library help now states the per-asset marks and current filtered-page scope,
and is associated with Review next through `aria-describedby`. The queue names its
Library purpose. The guide describes the two existing comparison actions by their
current names and jobs; action behavior and destinations are unchanged.

| Existing journey / contract | Added qualification | Evidence and limits |
| --- | --- | --- |
| `library-review-next-by-keyboard` | Four unreviewed assets, one checkbox selected, then a search leaves three. Enter opens all three filtered assets without saving; K/W/X save those marks while the hidden fourth stays unreviewed and selection stays intact. Existing unscrolled keyboard checks remain. | Hosted UX lane captures help at 1440×900, 768×1024 and 390×844; queue at the existing 1366×768/1920×1080 and new tablet/phone sizes. Local native Chromium unavailable; hosted run and visual review required. |
| `asset_library_contracts.cjs` | Shipped Library projection queues two filtered assets despite a one-asset checkbox selection, preserving that selection and sending no save. | Focused Node contract; supplements browser qualification. |
| `studio_guide_state.cjs` | Awaiting comparison instructions name Pick a winner → Review desk and Choose here → explicit winner button → record choice. Once the desk owns the choice, only its existing return action is offered. | Regression fails on the old shipped guide message. Existing comparison state and decision assertions remain. |

Broader #2009 workflow, naming, accessibility and shell findings remain open.
This slice does not qualify owner art, workstation behavior or generated geometry.


## Full editor: usable without scrolling, 3 November 2026 (QA pass, branch `claude/qa-editor`)

The owner: "when we click on editor, the user shouldn't scroll down to use the editor." The page title (screen-reader
only now) and the five-step strip (#1920, deleted) left the first screen; the draft notice, Fine-tune, Recipe details,
Readiness, Saved setups and Plan comparison sit in one Settings disclosure; recipes that take a picture ask for it above
the words; from 1280 px Recent runs is an open, sticky column beside the inputs; New seed sits beside the seed; the dock
holds Generate, Variations, the estimate and one readiness line with its repairs. At 1920x1080 the prompt moved from
y=670 to y=280. Fixture tour, before (origin/main 2f83d6a2) and after:

| Journey | Before | After |
| --- | --- | --- |
| `first-image-from-brief` | 10 steps, 5 clicks, 390 words | 10 steps, 5 clicks, 374 words (the strip's sentence is gone) |
| `compare-settings-from-recipe` | 9 steps, 5 clicks, 203 words | 10 steps, 6 clicks (open Settings, then Plan comparison), 187 words |
| `combine-same-pair-second-engine` | 31 steps, 16 clicks, 254 words | 30 steps, 15 clicks (Recent runs is already open), 445 words (the open results column is read) |
| `combine-several-engines-one-plan` | 25 steps, 11 clicks, 254 words | 24 steps, 10 clicks, 434 words |
| `combine-runs-grid` | 23 steps, 11 clicks, 254 words | 22 steps, 10 clicks, 445 words |
| `draw-a-pose-for-combine` | 13 steps, 9 clicks, 236 words | 12 steps, 8 clicks, 468 words |
| `vary-a-keeper` | 12 steps, 5 clicks, 415 words | 11 steps, 4 clicks, 357 words |

All 31 fixture journeys pass, 0 generation submissions beyond the named allowance. The word count rises where a journey
now reads the open results column; no instruction was added.

## Compact privacy control, 3 November 2026 (QA privacy slice)

The session's `Private` toggle now sits in the header, with its status in a tooltip and the existing
explanation behind `About`. Narrow screens use a 32 px row. The history filter appears below the
Library and Compare headings only; changing views preserves its saved scope. The global creation
override select is removed; its public API and storage semantics remain available.

The final synthetic fixture tour passed **31/31 journeys**, with zero page errors. Step, click, key,
wait, page-switch and dead-end counts matched the earlier run. For
`guided-edit-or-preserve-character`, the final visible instruction-word count fell from **571 to 527**.
The test still visits all six stages and submits no generation. The tour's one synthetic job remains
confined to `make-generate-then-keep`; no live Studio or model was used.

The privacy layout checks also passed at 320, 390, 900, 1100 and 1440 px, including keyboard access to
the disclosure and retained filter scope after reload. These are browser checks, not human acceptance.

## Review desk Grid: three engines by two seeds at a glance, 2 November 2026 (#1204)

The Grid itself shipped in #1691, #1695 and #1700, and Combine's Grid in #1720. This adds the journey #1204 asked for, run
against the real Review desk store over synthetic retained images (no generation).

| Journey | Held fixed | Measured result |
| --- | --- | --- |
| `review-desk-grid` (new) | Three recorded engines by two recorded seeds, blind | 5 clicks, 1 key (K), 10 steps, 0 dead ends; PASS. The column headers and all six cells share one 1440x900 screen below the fixed bar; no engine name or seed appears in the Grid text, alt, title or aria labels before Reveal; K on a cell saves a `keep` in the desk; at 390x844 every cell fits the width and the page scrolls down with no sideways overflow |

## Compare & review: a comparison names its stage and what each button does, 2 November 2026 (#1921)

The owner reached three candidates from a guided workflow but "didn't know what was happening at any stage". A
comparison plan now shows four stages (Plan, Make the candidates, Compare, Decide) with the current one marked, and one
plain sentence for its state: planned and waiting for Start; making the candidates, N of M done; all made, compare
them (Review opens the desk, or Quick pick); decided, with the winner or "none was right yet". One line under the
blind toggle says Keep / Needs work only mark the picture in the Library, and that the chips are the owner's own yes/no
notes ("style 1/1" = 1 yes of 1 answered). Needs another pass now says it ends the comparison without a winner and
makes nothing new.

| Journey | Before | After | Proof |
| --- | --- | --- | --- |
| `review-and-keep-winner` | stages and button meanings not shown | same clicks; reads *3 · Compare* with "candidates are made … Review opens the side-by-side desk" before the choice and *4 · Decide*, "Decided: Candidate …" after it | `tests/studio_use_cases.py --case review-and-keep-winner`; fails on main's `production.js` |

Not changed: the guide coach panel (it still does not advance by itself when a plan starts), the review desk, the plan
list.
## Full editor: a step strip that says where you are and what comes next, 2 November 2026 (#1920)

**Superseded 5 November 2026:** #2006 (`866e39e`) removed the step strip and `editor-steps.js`. The historical measurements below describe that earlier implementation; #1938 was closed as superseded, not as a verified privacy-signal fix. #1920 remains open for owner validation.

The owner got a good first picture in the Full editor but felt lost beyond it. The editor card now opens with five
short steps (Recipe, Describe, Your picture, Generate, Next) with the current one marked and done ones ticked, and one
sentence saying what to do now. After a run started in this tab finishes with a picture, Next becomes current and the
sentence names the moves: keep it with K, Continue with this to edit or restyle, change the words and generate again,
Plan comparison. Each step only scrolls to or opens what is already on the page.

| Journey | Before | After | Proof |
| --- | --- | --- | --- |
| `first-image-from-brief` | 5 clicks, 10 steps taken, 349 instruction words | 5 clicks, 10 steps taken (unchanged), 368 words (+19, the strip); the strip reads *2 Describe* before the brief and *4 Generate* with "Now: press Generate image" after it | `tests/studio_use_cases.py --case first-image-from-brief`; fails without `editor-steps.js` |

Not changed: the recipe picker, the run dock, the folds (Fine-tune the recipe, Recipe details, Readiness) and Recent runs.
## Workspace: Review next keys on the first screen, 2 November 2026 (#1919)

The owner had to scroll to find what the review buttons do. In a Review next queue the panel (Keep K, Needs work W,
Not this X, Skip S, Previous, Next, Leave queue, and the key legend) now leads the details column instead of sitting
under the next-step tools and the sticky Save bar. The single-picture verdict row (#1725) keeps its place.

| Journey | Before | After | Proof |
| --- | --- | --- | --- |
| `library-review-next-by-keyboard` | 1 click, 3 keys, 6 steps; keys below the fold at 1366x768 | 1 click, 3 keys, 7 steps (one added read: keys visible unscrolled at 1366x768 and 1920x1080), 0 dead ends; PASS | `tests/studio_use_cases.py --case library-review-next-by-keyboard`; fails with the panel in its old place |

## Make: a look on another model environment (MOSS-Image), 1 November 2026 (`moss-look-1019`)

MOSS-Image runs on its own ComfyUI (#1575, port 8198). Before this, a MOSS recipe was reachable only through the Full editor,
after switching in Models & setup. Now its look sits third in Make's Anime character goal, says where it runs, and offers the
switch beside the disabled Generate. Nothing switches until that press, and a switch never starts a generation.

| Journey | Before | After | Proof |
| --- | --- | --- | --- |
| A MOSS-Image anime picture from Make, Main library running | not in Make (Models & setup: open the Model environment fold, choose MOSS, Switch environment; then Full editor: find the recipe, write the prompt, Generate) | 3 clicks + words (the look, Switch to MOSS-Image · isolated, Generate) | `tests/make_goals_browser.py` MOSS segment: choosing the look sends no switch; one `/api/backends/switch`, no job until Generate |

Fixture screens only; no MOSS picture was generated for this change.

## Repair a marked region — 30 October 2026 (#1857, first slice)

Choosing a masked-repair recipe (`anime-masked-repair`, `sdxl-inpaint-fix`) in *Continue with this* no longer dead-ends on
*This recipe needs a mask*. The handoff shows the picture under **Mark the region to repair**: drag a box over each part to
redraw, or type `x0,y0,x1,y1` and press **Add box**; each box is listed with **Remove**. Prepare stays disabled with its
reason until a box is marked (and for a picture whose sides are not multiples of 8). One press asks the Studio
(`/api/repair/prepare`) to compose the RGBA input, the picture in RGB with the boxes transparent and the rest opaque, and
attaches it to the recipe's picture slot with the picture as the recorded parent and its own wording. Generate stays your
press. The server refuses empty, out-of-bounds, under-8-px, more-than-16-box and 60 %-or-more marks with the reason.

`python tests/studio_use_cases.py` passed **30/30** journeys with **zero generation submissions** beyond the one allowed to
`make-generate-then-keep`. The new `repair-a-hand-region` journey opens a library picture, continues with it, chooses Refine
and the masked repair recipe, reads the disabled Prepare's reason, drags one box, prepares and reads the attached input
and an enabled Generate: 9 steps, 5 clicks, 0 dead ends, 237 instruction words. Live mode stops before Prepare, which
stores an upload. These are fixture screens; no model ran and no repair has been rendered through this route yet.

## Review desk: choosing the winner in one press — 30 October 2026 (#1752)

After **Reveal**, the decision panel gains **Meets the stated constraints — choose as winner** (named for the candidate
in *Selected result*). Pressing it is the human declaration: it saves that kept candidate's stated-constraints check as
Pass through the existing `rate` command (the saved verdict, other checks, notes, cleanup, preference and character
checks unchanged, at the current revision), then records the decision with the same `finalize` command and notes as
**Record decision**, which is unchanged. Nothing else sets the check, and nothing reveals settings: Reveal stays its own
press. It refuses, sends nothing and says why when settings are hidden, a candidate is unreviewed or not kept, the
execution is incomplete, or crop or assessment drafts are unsaved. If the mark saves and the decision then fails, the
status says the mark was saved and gives the reason. An already passed candidate is finalized without a second rating.

`review-desk-by-keyboard`, same three-candidate fixture study, K, W and X in Pair view, then the winner:

| Winner path | Clicks | Keys | Steps taken |
| --- | --- | --- | --- |
| Constraints declared after the verdicts (open the kept candidate, set Pass, Save, Reveal, select, Record decision) | 13 | 3 | 19 |
| Constraints folded into the first candidate's K save (the journey as shipped by #1760) | 11 | 3 | 17 |
| One press (Reveal, select, **Choose as winner**) | 10 | 3 | 16 |

The first row is the cost the issue measured, repeated on today's Pair-view code by temporarily moving the check to
after the three verdicts; the second is the journey before this change, where the check only costs a click because it
rides along with a K the person was pressing anyway. The one-press path removes the check-and-save detour and the
separate Record decision press (3 clicks fewer than the issue's path, 1 fewer than the folded one) and still needs the
winner picked in *Selected result* and the note written. The journey asserts the winner's check read `not_assessed`
before the press and `pass` after, and a recorded decision in the real desk store.

## Generate and keyboard review journeys — 30 October 2026 (#1729)

Three fixture journeys measure what the earlier ones could not: pressing Generate, and deciding by keyboard.
The runner now also counts **keys** (a key pressed with no control named: K, W, X, an arrow, or a press on a
focused control) and **waits** (the person's own wait, with its seconds) beside clicks. Fixture mode used to treat
any generation submission as red; exactly one case, `make-generate-then-keep`, may now submit, once, to `/api/jobs`
on the synthetic server (the named `FIXTURE_GENERATE` allowance). Any other case, a second press, another route and
every live-mode submission is still red; the report carries the allowed ones beside `generation_submissions`.
Nothing reaches ComfyUI: the fixture fakes the job (queued, running on the first poll, completed on the second) and
the Review desk journey runs the shipped `Production.review` over synthetic retained images.

| Journey | Held fixed | Measured result |
| --- | --- | --- |
| `make-generate-then-keep` (new) | Anime character, the WAI look, one sentence, one fake job with one picture | 3 clicks + 1 typed sentence + 1 key (K), 1 wait of 4.8 s (two 2.5 s polls), 7 steps, 0 dead ends; PASS |
| `review-desk-by-keyboard` (new) | Study of three candidates (three recorded engines, one seed), real desk store | 11 clicks, 5 keys (K, down, W, down, X), 0 waits, 19 steps, 0 dead ends; PASS |
| `library-review-next-by-keyboard` (new) | Three unreviewed pictures | 1 click (Review next), 3 keys (K, W, X), 6 steps, 0 dead ends; PASS |

What the numbers say. Make reaches a kept picture in three presses and a sentence, with the 4.8 s wait being the
poll interval (the fake job is instant). The Library queue is the cheapest keyboard review: one click, then one key
per picture. The Review desk is not: K, W and X only work on its Grid tiles (so **Grid** is one more click), and K
saves the verdict alone while the desk refuses a winner until the stated-constraints check passes, so choosing the
winner takes three more clicks (open it, set the check to pass, save) after the last key, plus Reveal and Finalize.
Those are measured costs, not changed behavior. In live mode all three stop before their first write (Generate,
Prepare review, the first K), checked against the fixture server served as a loopback "live" origin.

`python tests/studio_use_cases.py`: 29/29 PASS with zero unexpected generation submissions, one allowed (the named
case) and zero page errors. Two earlier sweeps on this branch failed `prompt-lab-to-create` ("brief field holds 0
characters", the same Prompt Lab flake the 30 October Combine note records) and a third sweep passed it. These runs
establish structure and cost on synthetic data, not rendered quality or owner acceptance.

## Word counts no longer charge text behind a closed disclosure — 30 October 2026

The runner counted every `p`, `small`, `label` and similar node whose `offsetParent` was set. Chromium keeps
`offsetParent` for text inside a closed `<details>`, so prose moved behind a Why or More disclosure still counted
toward `instruction_words` and `instruction_words_peak`, and a copy-terseness change could not show a drop
(#1740). The probe now skips a node inside a closed `<details>` unless it belongs to that details' own
`<summary>`; a details that is open, or sits in an open one, is counted as before. The check covers every closed
ancestor, not just the nearest (#1754): the summary of a closed details nested in another closed one is off screen
too. `tests/test_use_case_matrix.py` (`ProbeClosedDisclosures`) pins both on a static page in Chromium and skips
where Chromium cannot launch.

**Every word baseline in this file from before this date overstates what a reader sees; compare new runs with the
column below, not with the older tables.** Both columns are one full fixture sweep each of the same 29 journeys on
the same code, differing only in the probe (`python tests/studio_use_cases.py`: 29/29 PASS both times, zero
unexpected generation submissions, one allowed to `make-generate-then-keep`, zero page errors). Steps taken, clicks,
page switches and dead ends are identical in every journey. Words are one run each and a few journeys move by tens
of words between runs on the same code (`prompt-lab-to-create` read 434, 389 and 1040 in different sweeps), so
read a change of that size as noise.

| Journey | words before | words after | peak before | peak after |
| --- | --- | --- | --- | --- |
| `first-image-from-brief` | 731 | 330 | 441 | 212 |
| `reference-edit-one-source` | 537 | 136 | 447 | 116 |
| `three-reference-identity-pose-style` | 594 | 174 | 473 | 132 |
| `compare-settings-from-recipe` | 667 | 239 | 416 | 121 |
| `review-and-keep-winner` | 313 | 240 | 193 | 151 |
| `reuse-keeper-as-reference` | 270 | 189 | 501 | 161 |
| `reference-analysis-review-and-apply` | 645 | 333 | 760 | 414 |
| `prompt-lab-to-create` | 1040 | 394 | 645 | 339 |
| `guided-edit-or-preserve-character` | 884 | 508 | 492 | 393 |
| `build-and-prepare-node-workflow` | 428 | 393 | 444 | 398 |
| `frames-to-native-export` | 132 | 122 | 123 | 87 |
| `restyle-recent-output-with-a-look` | 137 | 137 | 146 | 137 |
| `combine-character-with-another-pose` | 136 | 136 | 262 | 245 |
| `combine-same-pair-second-engine` | 589 | 235 | 1246 | 766 |
| `combine-several-engines-one-plan` | 589 | 235 | 818 | 444 |
| `draw-a-pose-for-combine` | 571 | 217 | 888 | 432 |
| `vary-a-keeper` | 679 | 370 | 642 | 273 |
| `new-scene-in-an-accepted-look` | 416 | 103 | 497 | 195 |
| `make-a-texture-tile` | 270 | 189 | 506 | 186 |
| `split-a-scene-into-parallax-layers` | 235 | 159 | 459 | 181 |
| `make-an-anime-character` | 644 | 298 | 702 | 212 |
| `make-tune-a-look` | 609 | 263 | 970 | 284 |
| `specific-lora-in-full-editor` | 541 | 116 | 440 | 132 |
| `make-anime-look-chosen-model-and-lora` | 682 | 298 | 587 | 309 |
| `make-compare-looks` | 212 | 212 | 262 | 262 |
| `combine-runs-grid` | 589 | 235 | 1094 | 626 |
| `make-generate-then-keep` | 212 | 212 | 799 | 213 |
| `review-desk-by-keyboard` | 265 | 218 | 290 | 272 |
| `library-review-next-by-keyboard` | 240 | 193 | 205 | 157 |

This measures the probe, not the interface: it says how many words are on screen at once, not whether a person
can find the text behind a disclosure.

## Combine: runs as a Grid — 30 October 2026

**Runs for these pictures** gains a **Grid** switch. Rows are recipes and columns are seeds, every cell one
size; the list stays the default. A cell shows the newest picture for that recipe and seed (with "Newest of N
pictures" when it was made more than once), its saved review, and the same **Keep** and **Needs work** writes
the list already had. A failed, uncertain, queued or missing cell names its state and offers no rerun; the
list's **Prepare same/new seed** buttons are not in the Grid. Arrow keys move between cells (one tab stop);
**K** and **W** press the focused cell's Keep and Needs work. There is no X key: this strip has no "Not this"
write and none was added.

Per the owner's 27 Sep decision on #1204, recipe names are hidden only for runs that came from a plan (the
job's `project_id`, shown as "from a plan" in the list): they read **Candidate A, B, ...** in a fixed order that
is not the plan's own, with a **Reveal recipes** button. Ordinary runs show their names. Reveal belongs to this
view only; it is not recorded, and leaving Grid hides the names again. The Review desk keeps the recorded
blind review. The list view always names its runs, as before.

| Journey | Held fixed | Measured result |
| --- | --- | --- |
| `combine-runs-grid` (new) | Same two-picture pair, four synthetic runs (two recipes x seeds 42 and 43, one failed), no generation | 11 clicks, 23 steps taken / 8 intended, 4 view switches, 0 dead ends, 0 unexplained disabled controls; PASS |

`python tests/studio_use_cases.py`: 25/26 PASS with zero generation submissions and zero page errors.
`prompt-lab-to-create` failed that sweep ("brief field holds 0 characters", a Prompt Lab seam this change does
not touch) and passed on its own immediately after. The unmoved journeys' counts above are unchanged; the registry
is now 26 cases. The Node harness (`tests/library_offpage_frontend.cjs`) pins the row, column, rerun-absence,
blind-until-Reveal, reorder-free Reveal and single-tab-stop contracts. These checks establish structure and
behavior on synthetic jobs, not rendered quality or owner acceptance of the layout.

## Review desk: settings and wordings in Grid — 29 October 2026

The existing Review desk **Pair / Grid** switch also projects ordinary saved
comparisons. Two wordings use two rows at their fixed seed; numeric settings use
rows and seed sweeps use columns. Reveal names the saved values and exposes
variant wording through each row's Settings disclosure. Ambiguous saved evidence
retains Pair. No plan, job or budget is changed by this presentation.

`tests/review_matrix_browser.py` covers these shapes through production HTTP,
SQLite and synthetic retained images. This remains separate from the existing
25-case `studio_use_cases.py` registry; neither registry coverage nor execution
is inferred from a test definition. Current qualification records which source,
wide/phone captures and unchanged journeys actually ran. Refs #1204; other pair
surfaces and registry integration remain open.

## Plan comparison: two wordings — 29 October 2026

The existing `compare-settings-from-recipe` journey retains its One setting route.
The same dialog also offers **Two wordings**, with labelled A/B text fields, the
shared seed and two-run budget visible before Prepare plan. Mode changes preserve
both drafts. Prepare saves the candidates; Start comparison remains separate.

| Route | Held fixed | Verification boundary |
| --- | --- | --- |
| Plan comparison → Two wordings | Captured seed, negative text, references, dimensions and every other recipe control | Saved synthetic graphs differ only at positive-text bindings; frozen reference bytes and maximum seed digits match; preparation creates no jobs or reservations |

The production and shipped-handler regressions cover validation, shared allowance,
mode retention and late replies. Wide/narrow native-dialog evidence, saved plans
and the unchanged 25-journey run are recorded with
[PR #1693](https://github.com/Chris0Jeky/local-asset-studio/pull/1693)'s qualification
status. These checks establish planning behavior, not rendered quality or owner
acceptance. No new engine matrix, ranking or use-case registry schema is added.

## Full editor: one readiness fold — 19 October 2026 (Brief K)

The recipe header no longer has a Review readiness button. The dock offers **What’s missing?**
only while Generate is blocked; it opens **Readiness & run details · needs attention**. When ready,
the fold summary is **Readiness & run details**, and the dock retains the readiness line and time.
The ONE NEXT ACTION guidance is unchanged. A dock or blocker action that disappears when readiness
clears returns keyboard focus to the readiness line, which has `tabIndex=-1`.

| Journey | Click change | Measured result |
| --- | --- | --- |
| `compare-settings-from-recipe` | Removed one supplementary “open run details” click before Plan comparison; the ready-state dock button is hidden | 5 clicks, 9 steps taken / 8 intended, 3 view switches, 0 dead ends, 0 unexplained disabled controls; PASS |

`python tests/studio_use_cases.py --out .runtime/brief-k-use-cases.json`: **25/25 PASS**, zero
generation submissions and zero page errors. Fixture HTTP request threads logged errors on other
routes during the sweep; the journey results above are browser-observed outcomes, not a claim that
those fixture routes are error-free. The historical tables below retain their original measurements.

## Make: character sheet, 22 December 2026

*Front, side and back* is the third Pose mode of *Character in a new pose*; the preset `character-sheet-klein-9b` was only a catalog recipe before.

| Journey | Before | After | Proof |
| --- | --- | --- | --- |
| A saved character's front, side and back sheet | not in Make (Full editor: find the recipe, attach the picture, write the sentence, Generate) | 3 clicks, no words typed (goal, Front, side and back, Generate; the picture is already chosen) | `make_goals_browser.py` sheet segment: one POST, claim intent `edit`, parent asset recorded; at 1280 and 390 px the three modes fit and the page does not scroll sideways |
| New pose from a finished result | the character's words come back empty | who and clothes of that run come back, nothing sent | `make_goals_browser.py` |

## Make: import a picture where you pick it (pass 2), 19 October 2026

A brand-new user's first picture goal (*Change a picture*, *Fix or upscale*, *Restyle*, *New pose*, *Animate*, *Picture to 3D*) opened an empty grid
that said "import one in the library", which meant leaving Make. Now **Import a picture…** sits beside the search box (and in the pose slot), and the
imported file is chosen at once.

| Journey | Before | After | Proof |
| --- | --- | --- | --- |
| Change a picture you have on disk, not yet in the Studio | 5 clicks + file (Library, Import images, file, Make, goal, the picture) | 2 clicks + file (goal, Import a picture…, file; chosen) | `make_goals_browser.py` import segment |

## Make: goal-first rework — 19 October 2026

Design and findings: `docs/ux-qa/GOAL-FIRST-REWORK-2026-10-19.md`. Measured on preview Studios (127.0.0.1:8291-8293, own empty workspace,
real catalog) and in fixture mode; nothing was submitted. PRs #1533 (model and LoRAs in view, full-width composer), #1534 (result next
steps), #1537 (LoRA list), #1540 (one write per target, chosen badge), #1543 (look cards name their model), #1546 (Quality), #1548
(the fold is named Model, LoRAs and settings), #1549 (Use in Make from Models & setup), #1552 ("the recipe’s own LoRA"), #1558 (one
picture's next steps at a time), #1559 (Anima turbo Draft), #1562 (Anima merges fit Anima LoRAs), #1564 (picker fixes), #1569 (Refine 1.5×),
#1571 (plan retries), #1572 (round-7 look order). Refs #278.

Flagship journey: a high-end anime picture with a chosen model and two LoRAs, then tweaks.

| Step | Before (16 Oct, audit v3) | After (19 Oct) |
| --- | --- | --- |
| See which model a look uses | open the look, open Tune (2) | read it on the card ("Anima model · 1 LoRA"), 0 |
| See the look's model and LoRAs once chosen | open Tune (1) | the fold's line reads "As made: Anima · anima-base-v1.0 · pearly_petiflow2 1.00 · 25 steps", 0 |
| Find the fold for model and LoRAs | "Tune this look" (name gives no hint) | "Model, LoRAs and settings" |
| Add a LoRA you have not memorised | type part of its name, pick from the datalist, Add (2 clicks + typing) | Add on its card in the list (1 click); role, fit, trigger and starting strength shown |
| Add two LoRAs | 4 clicks + 2 typed | 2 clicks |
| Choose quality | Draft tick, or Tune → Steps for Fine (1-2) | Quality: Draft / As made / Fine beside Generate (1); the estimate follows |
| Total before Generate (look, open fold, switch model, 2 LoRAs, Generate) | 8 clicks + 2 typed + the scene | 6 clicks + the scene |
| From a result: change outfit / new pose / restyle | More, then the item (2 each) | 1 each |
| From Models & setup to that look in Make | Make, goal, find the card (3) | Use in Make (1) |
| LoRA fit on an Anima merge (One Obsession, Pearly) | every Anima LoRA "may not suit" | Anima LoRAs "made for this model" |
| Read a 4-picture result card | 62 visible buttons | 29 (one picture's next steps at a time; Next steps… moves them) |
| Quick draft on an Anima look | half the steps (13-15) | turbo LoRA at 8 steps, cfg 1, euler/simple (one press) |
| Sharpen eyes and detail | Continue with this in the full editor | Refine 1.5× on the result (1) |
| First anime look offered | Petiflow (Anima base) | One Obsession, then Pearly mix (round 7: 12 of 12 each) |

Unchanged: Generate is the only press that submits; no finishing pass runs on its own (gpu-lab, 19 Oct: detail-fix only for a named
face or hand defect, refine only for softness, ESRGAN last).

## Make: Compare one setting — 16 October 2026

Audit v3 N7, issue #1496. One look with its Tune, one setting varied over two or three values, the words, shape, tune and
seed held: **Compare one setting** folds open under *Tune this look*. The setting is **Steps**, one adapter's strength
(0 is off; added adapters included) or **Model** (Tune's compatible models); an axis this look cannot vary stays listed,
disabled, with its reason. Values 1 and 2 are prefilled (as made, then the draft count / off / the other model). While it
is open, *How many* is disabled and says why, the Generate label states the count (*Generate 3 pictures*), the estimate
sums `/api/estimate` per value, and a refusal (*give different values*, out of range, a model needing files) names itself
under Generate. One press: one `/api/looks/prepare`, then one `/api/jobs` per value (batch 1, one seed), into one
*Compare a setting* card labelled per value; leaving Make stops the unsent ones (#1514's watch, now shared).

Judgement: a client-side group like *Compare looks*, not `app/production.py`'s planned comparison: the owner wants to see
the values named (Blind until Reveal is for planned comparisons only, 27 Sep), the jobs are ordinary Make runs, and a
plan would add a budget and review step this quick look does not need. *Plan comparison* stays the budgeted, blind route.

| Journey | Before | After | Proof |
| --- | --- | --- | --- |
| Compare one setting (`make_goals_browser.py`) | not possible in Make (a Runs & review plan, or one Generate per value by hand) | 4 clicks + 1 scene (look, Compare one setting, setting, Generate; values prefilled) | payload diff: the jobs differ only in `steps` / `lora` / preset (+ an unoffered sampler) |

## Make wave 7: your pictures first, partial adapter names, Make from the Library — 16 October 2026

Third live audit (PR #1484, `docs/ux-qa/JOURNEY-AUDIT-2026-10-16-v3.md`), N1-N6 and N8, plus the wave 6 pose-route ask.

- **Pickers show your pictures** (N1): Make's picture and pose grids leave out agent runs the way the Library's Mine does
  (`assetIsAgentRun`; Make runs count as yours). *Show all pictures (including agent runs)* brings them back, search
  included; a search that only matches agent pictures says they are hidden. The grids read the newest 60 at a time
  (`/api/assets/page`, #1766) and **Show more** adds the next 60; the search runs on the server over all of them.
- **Add an adapter by part of its name** (N2): any case, file name or label. One match is added; several are offered as
  buttons; Enter in the field presses Add. `make-anime-look-chosen-model-and-lora` now types `koukouya` and presses Enter:
  **8 → 7 clicks**, the same 12 steps.
- **Library dialog opens Make first** (N3): *In Make: Change it / Fix or upscale / Restyle / New pose* open that goal with
  the picture chosen; *Full editor: Continue with this / Find recipes* stay as the second row. The dialog's unsaved-changes
  question still applies. *Same recipe, new seed* is unchanged.
- **Compare looks** (N4): from the second chosen look the scene box scrolls into view (instant with reduced motion) and
  takes the keyboard. Clicks unchanged.
- **Picture cards** (N5): a second line with the look or recipe, how long ago and the seed; the full prompt is the tooltip.
- **Your pictures on a new browser** (N6): an empty list starts from the library's six newest `Make · ` runs (Keep, fixes and
  More work; *Edit and re-run* needs the words, which the library does not keep).
- **Edit and re-run on picture goals** (wave 6): a goal run keeps its picture, answers, pose and route (Copy Pose, Replace or depth);
  the button puts them back without sending.
- **Models & setup** (N8): the looks panel holds its place while files are checked (a placeholder, then a *Checking* row per
  look); missing files a look needs lead, and missing files nothing uses fold under *Optional*.
- Compare one setting (N7) shipped later the same day; see the section above.

## Make: picture goals stay in Make, and Compare looks — 16 October 2026

Owner ask (16 October 2026): "the user should be able to do it without much confusion". Live journey audit items #5, #6,
#7 and #16. Refs #278.

- **Picture goals no longer leave Make.** Before, a goal tile led to a picture grid, then the *Where should it go next?*
  dialog asked the task again, then *Prepare in Create* opened the full editor, with other words, the prompt below the
  fold and Generate renamed. Now each goal goes: pick the picture (a search box over your pictures, 60 at a time with **Show more**; masks stay
  hidden), fill a short composer for that goal, then press Make's own **Generate**.
  - **Restyle**: choose the new look by its picture from Make's looks; that picture becomes the look board
    (`restyle-klein-picture`). *Describe the look in words instead* switches to `restyle-klein`, with the finish sentence
    ready to edit.
  - **Character in a new pose**: two labelled slots. **Character picture** is the one you picked. **Pose** is either a
    picture from your library or a drawn figure, Standing or Bent forward, with a mirror option
    (`combine-klein-9b-skeleton`, drawn by `/api/pose/render`; a hint says hands and gaze follow the words weakly). A
    picture offers three choices when their recipes are available (owner, 16 October 2026): **Keep my character as it is**
    (`combine-klein-9b-copypose`, the default) or **Put my character into this picture's scene**
    (`combine-klein-9b-replace`), or **Follow the pose picture’s outline (depth)** (`combine-klein-9b-depth`). Depth's note
    reports round 3's simplified face/curls and blank grey face; its pose caption warns that clothing shapes can carry over.
    Depth is explicit, never a default or automatic fallback; plain 9B stays hidden. Missing optional routes use the default/fallback
    path; with Copy Pose not ready Make uses the next picture
    route and says why. The recipe's bracketed fills are plain named fields (Who is in the character picture / What they
    wear, with colours / The pose, in a few words, with the lab's tested wording as placeholder). No bracket and no recipe
    example that names a person reaches the page.
  - **Make this my character…**: every finished picture with an asset id offers it regardless of review, including Compare
    pictures. Saving changes no review and submits nothing. A canon still says **Canon of** its character; **Line-up** remains
    canon first, then kept descendants.
  - **Change one thing** (`flux-edit`): one field. **Only the part I mark** adds a box dragged on the picture (or typed): `app/part_edit.py` edits it
    as a 1024 px close-up and puts it back, so nothing outside the box changes; the card shows the finished picture; after a stop in between, the page asks for it once (`/api/part/finish`) and then offers Try again. **Fix or upscale**: Fix face, Fix hands and details or Upscale 2×. These
    are the existing one-press polish routes (Anima pictures send Fix face and Fix hands to the same repaint, so they show as one **Fix face and hands** button with a keep-the-original warning; round 5, #1492), and a route that does not fit the picture gives its reason. **Animate**
    (`wan22-i2v`): a motion field and a length (Short, 17 frames, about 0.7 s; Longer, 33 frames, about 1.4 s; held modes are
    not offered). **Picture to 3D**: one choice. A front, side and back sheet is built by the Studio itself (`app/sheet_figures.py`,
    `POST /api/figures`, no ComfyUI job); a sheet made here starts on that choice. One picture runs `trellis-auto-cutout`.
  - Every goal keeps *Open in the full editor instead*, which opens the old dialog. A result's **Change one thing**, **New pose** and
    **Restyle** buttons (one press each since 19 Oct, #1533 follow-up; before, *More* then the item, two presses) and its *More* menu
    (Animate, Make it 3D) open that goal in Make with the picture already chosen.
- **The same submission rules.** Generate is the only press that submits. It sends the request the dialog would have
  prepared: the source is copied through `/api/assets/reference` and checked against its `/context`, the claim comes from
  `StudioContinuation.initial`, a look picture is staged through `/api/assets/reference` (or `/api/upload` for an example
  image), and the server re-checks the claim, graph hash, files and fills. No server route or input was added.
- **Compare looks** (#16): a toggle on the look gallery. Choose two or three looks and type one scene; before Generate the
  page shows the count and the total estimate. One press sends one picture per look, as made, at its own shape, all with
  the same seed where the recipe takes one. The results sit side by side in one card, with Keep / Not this on each picture.

Clicks to Generate, Generate included (fixture mode; the journeys read Generate and never press it):

| Journey | Before | After | Measured by |
| --- | --- | --- | --- |
| Restyle with a look (`restyle-recent-output-with-a-look`) | 4 clicks + Generate, 2 view switches, 566 words read, look in words only (Create: recent output, dialog, Restyle, Prepare). With a look *picture*, about 7 clicks: change the destination, Prepare, picker, slot, picture, fill the colour bracket. | 3 clicks + Generate, 0 switches, 135 words; the look is chosen by its picture | use-case journey |
| Character in a new pose (`combine-character-with-another-pose`) | 6 clicks + 3 bracket fills + Generate, 4 switches, 584 words | 3 clicks + 3 plain fields + Generate, 0 switches, 134 words | use-case journey |
| Compare looks (`make-compare-looks`, new) | not possible in Make (a Runs & review comparison varies one setting of one recipe) | 5 clicks + 1 scene + Generate (goal, Compare looks, 3 looks) | use-case journey |
| Animate a picture | 3 clicks (tile, picture, Prepare in Create) + motion typed in Create + Generate | 2 clicks + motion + Generate | `tests/make_goals_browser.py` |
| Picture to 3D | 3 clicks + Generate | 2 clicks + Generate | `tests/make_goals_browser.py` |
| Change one thing | 3 clicks + fill the bracket in the prompt + Generate | 2 clicks + one field + Generate | `tests/make_goals_browser.py` |
| Change only a marked part | not possible in Make | 3 clicks + a dragged box + one field + Generate | `tests/make_goals_browser.py` |
| Fix or upscale | 3 clicks + Generate in Create (or the result card's one-press buttons) | 3 clicks (tile, picture, fix) + Generate | `tests/make_goals_browser.py` |

The use-case suite holds its cap of 24. Restyle and Combine were rewritten to the Make flow, and `make-compare-looks` is
the 24th case. Animate, 3D, edit and repair are measured by `tests/make_goals_browser.py`, which presses Generate against
a fixture `/api/jobs`. For every goal it asserts the exact recipe, continuation claim, source input, board reference,
parent assets and wording. It also asserts that the handoff dialog never opens, and it saves 1440×900 and 390×844
screenshots to `.runtime/make-goals/`.

## Make: Tune this look, and tweak a result in place — 16 October 2026

Owner ask (16 October 2026): a high-end anime picture needs specific models and adapters, then tweaking, without confusion.
Refs #278.

- **Tune this look** sits folded under the description box; a newcomer never needs it. Opened, it shows:
  - **Model** in plain words, with a switch to another model of the same type. Same type means the same loader node and text
    encoders on the same backend; the candidate must also bind every setting and adapter slot the look uses. The catalog now
    names each recipe's base model (`model`: loader, file, encoders). A model that needs a download says so and links to
    Models & setup.
  - **Adapters (LoRAs)** as rows: on/off, strength 0–2, the trigger word, and Remove. **Add a LoRA** lists them (19 Oct): one card per
    installed file that the settings knowledge base places in the same model type, with its role, fit, trigger word and starting
    strength, and an Add button (one press, was type a name and press Add). Other families fold under "may not suit"; typing narrows the list. An added adapter's trigger word is written
    into the wording, at the start or end as its card says.
  - **Quality and speed**: steps as made, draft or finer, and the sampler when the recipe binds it. **Leave out**: the negative
    prompt. **Seed**: locked when *Different pictures each time* is off.
- Tuning only changes the controls Generate sends; the server still checks every value against the recipe's allow-list. A switched
  model gets an explicit 0 on every slot the tune does not use, so it never keeps an authored adapter of its own.
- Each run card names what was tuned in one line. **Edit and re-run** brings back the run's own settings: tune, shape, count,
  style strength, optional lines and the seed it used, now locked. Change one thing and press Generate.
- Generate and its estimate sit in a sticky bar. The goal tiles fold to one scrolling row once a look is chosen. Slow looks
  start at one picture, and an estimate over ten minutes is shown in the warning colour.
- *What this look uses* shows the model, the adapters with their strengths and trigger words, and the example. The evidence
  notes sit behind *Details for maintainers*.

The new `make-anime-look-chosen-model-and-lora` journey picks the Anima Pearly Petiflow look, switches to Pearly Anima Mix, adds
koukouya, asks for finer steps, locks seed 4242 and opens the full editor. There it asserts the chosen recipe, the added adapter
in slot 2, its trigger in the words, more than 25 steps and the seed. `tests/make_tune_browser.py` presses Generate against a
fixture `/api/jobs`. It asserts the exact controls sent, the run card summary and the restore on Edit and re-run, including the
seed lock after a run with new seeds.

## Full editor adapters and a scannable recipe picker — 16 October 2026

Refs #278 (16 October 2026 live journey audit, J1 and item 24).

- **Adapter slots** (Fine-tune the recipe): the hint reads the trigger's placement in plain words (*put it anywhere in the
  prompt*; it said *place it at the anywhere of the prompt*). Choosing an adapter file sets its recorded recommended strength
  (settings-kb `default`; a recorded 0 falls back to the slot's authored strength, else 1.0), shows the recorded range beside
  Strength, and adds its trigger to the prompt once, saying so in the status line. Changing the file, or turning the slot to 0,
  removes only the exact trigger the page added. *Add trigger to prompt* and *Use 0.8* cover the manual path.
- **Change recipe**: search and results come first (the list starts at y≈360 of 900, was ≈680), with the task, kind and
  collection filters on one row. Cards are grouped by what they make, show one plain sentence, a committed recipe-default
  picture where one exists, a speed badge (fastest recorded run, else the recipe's own stated timing) and *Needs download*.
  The bundle launcher now uses the dark theme.

`python tests/studio_use_cases.py` passed **23/23** journeys with **zero generation submissions and zero page errors**. The new
`specific-lora-in-full-editor` journey finds WAI in the picker, chooses the manga ink adapter and asserts strength 0.8, range
0.6–1, the trigger added once and removed again when the slot switches to an adapter without a trigger.

## Make: a goal-first way in — 15 October 2026

Owner ask (15 October 2026): the Studio was too clunky; someone who wants, say, a high-end anime picture should get there
without knowing models, adapters or quality tags. **Make** is now the first screen (`#make`; the sidebar's first entry).
Overview has left the navigation: `#home` and `#overview` open Make (#18).

- **Goals by outcome**: Anime character, Scene or background, Painted illustration, Photo, Game item or icon; and, from a
  picture you have: Change a picture, Fix or upscale, Restyle, Character in a new pose, Animate, Picture to 3D.
- **Looks by picture**: each goal lists curated looks (`presets/looks.json`, 23 shipped) as their example pictures, with a plain
  name, how fast they are and whether they have run on this PC. A look carries the recipe, its adapters, sampler settings and
  the model's own quality wording around a `{scene}` slot.
- **One sentence, one press**: the user types the scene (or borrows the look's example), picks a shape and how many, and presses
  **Generate** (the only press that submits: `/api/looks/prepare`, then `/api/jobs`). *Open in the full editor instead* loads the
  same prepared request into Create without running it.
- **Next steps on each result**: Vary subtle / strong, Fix details or upscale, Review and keep, and under *More*: change one
  thing, restyle, put in a new pose, animate. All reuse the existing Vary and continuation handoffs. Since #1497 (16 Oct 2026)
  Vary on a Make card runs like Fix and Upscale: one press sends the round Vary prepares (one `/api/jobs`), without the full editor.
- Picture goals list your newest pictures; choosing one opens the existing handoff on that task.

`python tests/studio_use_cases.py` passed **21/21** journeys with **zero generation submissions and zero page errors**. The new
`make-an-anime-character` journey takes 3 clicks: goal, look, *Open in the full editor instead*, and asserts that the WAI look's
recipe, size and exact wording (template + sentence) are prepared. A live run on this PC (15 October 2026, WAI look, 4 pictures,
job `0e926110`) finished in about 2 minutes; agent-inspected only, not art acceptance.

## Seam band choice and a looser Night Shift — 27 September 2026

Refs #1220 and #1221 (owner answers, 27 September 2026, after the live renders).

- **Make seamless** now offers **Seam band: narrow (112 px) / wide (160 px)**. The owner found the wall result OK, but a wider
  band can hide the floor's repeating plank ends. These are the lab's two measured widths. A band wider than half the texture
  side stays listed, disabled, with its reason (*A 160 px band needs a side of at least 320 px; …*). The band is in the
  plan, the status, the finished tile's summary and its receipt.
- **Night Shift (retro anime)** no longer forces a quiet dark wall into every scene. The owner had asked to loosen it after
  *a rain-soaked arcade entrance* rendered as a shutter. The quiet-wall sentence is now an optional line, **Keep the quiet
  wall for UI backgrounds**, off by default. Ticked, the wording is exactly the template #1224 shipped. A Workspace that
  holds the untouched #1224 copy takes the new version on the next Studio start; a copy the owner edited is kept.

`python tests/studio_use_cases.py` passed **19/19** journeys with **zero generation submissions and zero page errors**.
`make-a-texture-tile` now chooses the wide band before *Make seamless* and asserts that 160 px was sent and recorded.
`new-scene-in-an-accepted-look` asserts four things:
- the first prepare has no wall sentence;
- the quiet-wall box starts unticked;
- ticking it and preparing again writes the #1224 wording;
- the status names the line.

These are fixture screens; no model ran. Neither the loosened wording nor a Studio wide-band repaint has been rendered (the lab used 160 px for floor v2 outside the Studio).

## Split a scene into parallax layers — 27 September 2026

Refs #1219 (owner decision, 27 September 2026). A picture's asset panel now has a **Make parallax layers** control. It is
disabled, with its reason beside it, for a picture outside 512-1536 px a side, off the 16 px grid or above 1.6 megapixels
(*this picture is 128 × 128.*), and until the foreground is named (*Name the foreground to lift out first*). The far view is
optional and yours: type boxes as `x0,y0,x1,y1`, or open *Mark the far view on the picture* and drag them inside the window
glass or sky; no box gives two layers (mid and near). One press attaches the picture unchanged and opens *Parallax layers •
Klein clean plate and isolate* at the picture's own size with the clean-plate words (*Remove <foreground>, leaving the space
behind them empty…*) and the picture as the recorded parent. Generate stays your press. After it, Create loads the isolate
words (*Replace everything except <foreground> with a plain pure white background…*); that is a second Generate. When both
edits are in, the Studio registers them to the picture, splits the layers and records **far / mid / near** RGBA assets and a
**3-frame parallax strip**, each with the recomposite error in its details. A completed edit whose other stage is missing
shows **Load the isolate edit** (or the clean plate) on its card; both in but not split shows **Split layers**.

`python tests/studio_use_cases.py` passed **20/20** journeys with **zero generation submissions and zero page errors**. The
new `split-a-scene-into-parallax-layers` journey opens a 128 px picture and reads the disabled control and its size, opens a
1344 × 768 scene, reads the name-the-foreground reason, types the foreground, drags one far view box on the picture and
presses *Make parallax layers*: the parallax recipe is loaded with the picture attached at 1344 × 768, the plate words, the
scene as source and parent, and a status that names Generate as the next press. It takes 5 clicks (one drag) and 161
instruction words. Live mode stops before the press, which stores an upload. These are fixture screens; no model ran.

## Make seamless from a library texture — 27 September 2026

Refs #1220 (owner decision, 27 September 2026). A picture's asset panel now has a **Make seamless** control, flagged
*Flat textures only* (top-down or front-on, no perspective). It is disabled, with its reason beside it, for a picture
that is not square (*Needs a square texture: this picture is 1344 × 768.*), smaller than 256 px, larger than 1536 px or
not on a 16 px grid. One press rolls the texture by half, stores it with its seam cross transparent and opens
*Seamless tile • Z-Image seam repaint* with that picture attached, the texture as the recorded parent and the texture's
own submitted words. Generate stays your press. When the repaint completes, the Studio composites the cross, flattens
the lighting and records a **Seamless tile** asset and a **3×3 repeat** asset, both with the seam score in their details.
A completed repaint without a tile (a failed or interrupted finish) shows **Finish tile** on its card.

`python tests/studio_use_cases.py` passed **19/19** journeys (with #1163's several-recipe plan and #1221's saved look) with **zero
generation submissions and zero page errors**. The new `make-a-texture-tile` journey opens a wide picture and reads the disabled control and its reason. It then opens
a square texture and presses *Make seamless*: the seam-repair recipe is loaded with the rolled cross attached, the texture
as source and parent, and a status that names Generate as the next press. It takes 4 clicks and 140 instruction words.
Live mode stops before the press, which stores an upload. These are fixture screens; no model ran.

## A new scene in a saved look — 27 September 2026

Refs #1221 and #1205 (owner decision, 27 September 2026: build look templates as a Studio route). Create has a **Use a saved
look** block above the wording. A look is a Workspace record (`app/workspace.py` `cards`, kind `look`, revisioned, with
reversible put-away), not browser storage. It holds a wording template with one `{scene}` slot, its recipe and settings, a
negative prompt where the recipe has one, and its anchor picture by sha256. The Studio ships one look, **Night Shift
(retro anime)**, built from the accepted `retro-anime-master-z2` recipe on Z-Image Turbo fast (seed 2026092752,
1344x768). The owner picks a look, types only the scene and presses **Prepare with this look**. The server composes the
wording (`POST /api/looks/prepare`, which creates no job). The page then loads the look's recipe and settings and says
that nothing was generated. Generate stays a separate press. **Save this wording as a look** stores the current wording
(with `{scene}` written in it) and the recipe's settings; **Put away** / **Restore** are revision-guarded.

The new journey `new-scene-in-an-accepted-look` starts on another recipe (Anima portrait) and takes 2 clicks: choose the
look, then Prepare. It asserts four things:
- the option names the look's recipe;
- Prepare is off with the reason *Type the scene in a few words.* until a scene is typed;
- the prepared recipe is `zimage-fast`, with the wording exactly the shipped template plus the scene, seed 2026092752 and 1344x768;
- the status says the recipe switched and that nothing was generated.

`python tests/studio_use_cases.py` passed **18/18** with zero generation submissions and zero page errors (fixture
screens; no model ran). The look's one-slot wording has not been rendered: the lab carried the look with z2's full
sentence structure, and this form is the next GPU check.

## One Combine pair on several recipes as one plan — 27 September 2026

Refs #1163 (owner decision 27 September 2026: "Yes, build it"). Under the engine buttons, **Run several recipes on this
pair** is folded by default. It has a tick box per Combine recipe that fits the pair: the open recipe starts ticked, and
a recipe for another input (the skeleton recipe on a pose picture) is disabled with its reason. Each box shows that
recipe's time per picture. Below them are a seeds field (the open recipe's seed to start with), a line counting
*recipes × seeds = pictures* with the time the page knows, **Prepare plan** and, once prepared, **Start plan**. Prepare
sends the pair once. The server derives each recipe's image order and wording from the catalog, pins one comparison
plan and returns its checked total. Start runs that plan on the one worker, and each picture then lands under **Runs for
these pictures**, tagged *from a plan*. Any change to the pair, recipes, seeds or wording after preparing withdraws
Start until the plan is prepared again.

The new journey `combine-several-engines-one-plan` takes 10 clicks after the shared Combine setup: open the fold, tick
two recipes, type two seeds, Prepare, read Start, change a seed. It asserts the posted intent (all three recipes, seeds
[11, 12], the pair's claim and board picture, the answers), the prepared total, and that Start is withdrawn after the
change. It also asserts that no `/api/jobs` or `/start` request was made. `python tests/studio_use_cases.py` passed
**16/16** at the time (17/17 after the merge with Vary, 27 Sep) with zero generation submissions and zero page errors. These are fixture screens; no model ran.

**Every fill is shown (live defect and owner decision, 27 September 2026).** With Klein 4B open (its wording asks who and
the pose), ticking Copy Pose or depth used to be refused at Prepare for the clothes fill, a field the page never showed.
The plan now shows each fill a ticked recipe reads and the open recipe lacks, once per meaning (e.g. *Clothes and colours
for Klein 9B · Copy Pose, Klein 9B · depth*), filled from this character's remembered answer, and sends it in the answers.
The server still refuses any recipe whose wording keeps a bracket. The form also belongs to one pair (#1198): switching
engines keeps it, another pair starts from its own recipe and seed; the seeds field can be emptied; the stale notice
clears when the page matches the prepared plan again; and a failed refresh after Start no longer offers Start again.
The journey now leads with Klein 4B, ticks Copy Pose and depth and answers the clothes field (12 intents, 11 clicks).
`python tests/studio_use_cases.py` passed **19/19** with zero generation submissions and zero page errors (fixture screens).

## Quick checks on results — 27 September 2026

Refs #1203 (owner decision, 27 September 2026). Keep / Needs work / Reject stay as they are. Each image result now also
has one-tap yes/no **quick checks** that fit its recipe route:

- Combine: *pose · face · outfit · style · clean*.
- Every other image: *style · anatomy · composition · clean*.

A press cycles one check: not checked → ✓ yes → ✗ no → not checked. Absent always means *not checked*, never *no*.
Answers are `check:<name>=yes|no` tags. They are saved through the ordinary revision-guarded `/api/assets/update`, and
`app/workspace.py` refuses unknown names, malformed answers and two answers for one check. Keep never waits on a check.
Where the answers appear, and how they save:

| Where | Checks | Count shown | Saves |
| --- | --- | --- | --- |
| **Runs for these pictures** seed tiles | Combine set; keys 1-5 on the focused tile | Each run head, e.g. "pose 1/1 · face 0/1" | One press, one write |
| **Try this pair with another recipe** engine chips | none | This PC's answers for that recipe, or "Not checked yet" | none |
| Comparison candidates (Runs & review) | Route set | Each candidate | One press, one write |
| Library asset dialog and review queue | Route set; keys 1-5 whenever the dialog is open and no field has focus | none | With Save details or a K / W / X decision |

`python tests/studio_use_cases.py` passed **16/16** journeys (with #1202's `vary-a-keeper`) with **zero generation
submissions and zero page errors**. `combine-same-pair-second-engine` now takes 16 clicks: the earlier 14, plus *pose* and *face* on the keeper's tile. It
then presses key 2 on the focused tile, which turns *face* to *no*. It asserts the three saved tag lists, that Keep
stayed enabled and the review stayed *Keeper*, and that the engine chip and the run head both read
`pose 1/1 · face 0/1`. A run that finishes after the page last read the Workspace still shows its chips: they come
from the run's own output and recipe, and a press re-reads the Workspace before it saves (Codex review on #1212).
These are fixture screens; no model ran and no picture was judged.

## Vary subtle / Vary strong from a picture — 27 September 2026

Refs #1202, research gap 1 (pattern P2). Every picture in **Recent runs** and in the asset panel now has a Vary control.
One press prepares a round of close variations. It never submits: Generate is still your press.

- **Vary subtle** and **Vary strong** appear when the picture's recipe has an img2img route. The route attaches a
  copy of the picture through the same continuation as *Continue with this*: the picture is the source and the
  recorded parent. The round keeps the picture's submitted words and sets the route's recorded denoise and new seeds.
  Today Krea 2 pictures vary on *Krea 2 Refine Pass*, and plain SDXL base pictures on *SDXL gentle reference variation*.
  WAI v17 pictures vary on *WAI v17 · vary* with their own adapters (see below).
- **Vary · new seeds, same recipe** appears when the picture came from words alone and no route is recorded. It reloads
  the run's own recipe with new seeds and records the picture as the parent. Each picture starts afresh.
- A disabled **Vary** with its reason beside it covers the rest. Examples: a picture made from other pictures (use
  *Prepare new seed* on its run), no recipe recorded, a recipe that cannot run here (missing model or wrong
  environment), or a picture in the bin. Videos, sounds and models show no Vary.
- A round is **4 pictures** when this PC's median time per picture for that recipe is under a minute, else **2**.
  This is the owner's rule of 27 September 2026, using the same median as the Combine engine chips. A recipe with no
  timing here yet counts as slow.
- The status line names the recipe, the denoise (marked *a starting value, not yet judged*), the seeds and the time
  per picture.

The strengths are catalog data, not code: a `vary` block on the route recipe lists its `sources`, a `status` and
`subtle` / `strong` control sets, each with a `basis` saying where the number comes from. `scripts/validate-repo.py`
refuses a route that does not resample the picture, strengths outside 0-1 or in the wrong order, and a source that
draws with another model. It also refuses a source claimed by two routes.

`python tests/studio_use_cases.py` passed **16/16** journeys with **zero generation submissions and zero page errors**.
The new `vary-a-keeper` journey presses *Vary subtle* on a Krea picture: it lands on Krea 2 Refine Pass with the
picture as source and parent, denoise 0.25, a new seed and a round of 2 (one 240 s receipt). It then presses the
fallback on an Anima picture: the same recipe, a new seed, a round of 4 (one 30 s receipt) and the picture as parent.
Last, it reads the disabled Vary and its reason in the asset panel. These are fixture screens; no model ran, and
nobody has judged the strengths yet.

### WAI pictures keep their adapters — 27 September 2026

Owner decision in chat, 27 September 2026: "Yes, WAI img2img". Pictures from *WAI v17 · illustration* and *Anime WAI
Portrait* (and from the new route itself) now get **Vary subtle** and **Vary strong** on *WAI v17 · vary*. Before this,
they got only new seeds on the same recipe. The route is one img2img graph on the same WAI v17 checkpoint with both LoRA
slots bound. Its `vary` block adds `carry`: the controls the page copies from the picture's own run, falling back to the
recipe's authored default. Those are both LoRA strengths and files, sampler, scheduler, CFG and steps. So a picture made
with an adapter varies with that adapter at the same strength. The status line says *same checkpoint and adapters as
this picture (file at strength)*, or *no adapters (it used none)*. Vary stays disabled, with its reason beside it, in
four cases: no run is recorded, the run's recipe changed, a carried setting is unknown, or a carried LoRA file is not
installed. An off slot's file counts too, because the server checks every named file. The route's own missing adapters
still disable it as before. `scripts/validate-repo.py` (through `continuation.vary_problems`) proves each carrying route
three ways:

- It holds each source to the **exact same checkpoint**, never a family label.
- Every LoRA loader in the source graph must be bound by a carried slot, and every loader in the route graph must be
  carried, so no adapter is dropped or added.
- Each carried key must be bound on both sides, with the same clip fan-out, and within the route's choices.

Animagine, NoobAI, Pony, CSTati, YumeFlux and AniFox draw on other checkpoints. They keep the new-seeds fallback until a
route takes the checkpoint too; Pony also needs its clip skip. The strengths start at the owner's SDXL values
(0.5 / 0.7, status `starting-value`) until a GPU proof and the owner's look.

`vary-a-keeper` now also presses *Vary strong* on a WAI fixture picture made with `noirpopwave.safetensors` at 0.85.
It asserts WAI v17 · vary with the picture as source and parent, denoise 0.7 and a new seed. It also asserts the recorded
stack and settings on the page, including a LoRA file the offline adapter list did not offer, and the status wording.
Outside the measured steps it presses Vary on a run whose recorded strength the page cannot hold. Generate must then
stay blocked with the reason, not half-applied, until Vary is pressed again or the continuation changes (review on #1240).
`python tests/studio_use_cases.py` passed **20/20** with zero generation submissions and zero page errors (9 intents,
4 clicks for this journey). These are fixture screens; no model ran.

### Vary asks before replacing Create — 16 October 2026

Refs #1213 (item 2). Vary replaces the Create setup, as Use this look and Start from this picture do, so it now asks first when Create
holds your own wording (different from the recipe default) or a staged picture, and otherwise prepares at once with no extra step.
Declining says "Nothing changed" and touches nothing. The journey `vary-a-keeper` agrees to the question on its later presses;
its click count is unchanged (9 intents, 4 clicks). Reverse it by deleting the `window.confirm` guard in `prepareVary`.
Items 3 to 5 of #1213 were already fixed on main (`6d60d6b8`, `ac2efb9f`, `tests/vary_prepare_latch.cjs`).

## Combine runs beside their pictures — 27 September 2026

Refs #422, design handoff J4/D7. Before this change, at 1440×900 the pair sat at y≈854 and the result strip at y≈3499, with
the pose editor, engine buttons, fills, wording and reference board in between. **Runs for these pictures** now follows
the two pictures directly. Runs are grouped newest first, and each run heads its seeds with its engine, time, seed
count and start time, plus one **Recipe** button. Queued or running work stays in view. A failed, uncertain, stopped
or unknown-status run for this pair folds into one "needs attention" line with **Open in Problems**. It offers no seed
action at all, so nothing there can run it again. **Draw the pose** is folded on picture routes and opens by itself on
a recipe whose picture is the drawing.

`python tests/studio_use_cases.py` passed **15/15** journeys with **zero generation submissions and zero page errors**.
`combine-same-pair-second-engine` now adds a newer Klein 4B run and asserts three run groups with that run first. It
checks that the uncertain run is folded with no seed control. It also checks that both pictures and the newest seed are
unobscured on one 1440×900 screen once the pair is scrolled into view (measured with `elementFromPoint`, so the fixed
dock counts as covering). The journey takes 14 clicks: the earlier 12, plus unfolding the attention line and pressing **Open in Problems**,
which opens Problems at that run. `tests/pose_editor_handoff_browser.py` opens the fold
before drawing on picture routes and passed 291 assertions. These are fixture screens; no model ran.

### Engine chips: what each is for, and its time per picture here

Each **Try this pair with another recipe** chip now carries the recipe's own purpose, taken from its catalog name
(*Strongest pose*, *Keeps its own framing*, *Follows the pose*, …). It also shows a time per picture, found in this order:

1. The median of this PC's completed runs of that recipe, with the run count.
2. Otherwise, the read-only `POST /api/estimate` figure with its confidence. It is asked once per engine and canvas size.
3. Otherwise, "No timing on this PC yet" (K13).

The old line showed only the single most recent run's total. The driver now asserts that the Klein 4B chip reads
"1.4 min per picture here · 1 run", that every chip carries a time or says it has none, and that the depth chip says
*Strongest pose*. The use-case run passed **15/15** with zero generation submissions.

## Reference analysis review and Apply — 18 September 2026

`reference-analysis-review-and-apply` now registers the Prompt Lab reference-review pipeline as an
owner-shaped journey. In fixture mode it loads deterministic exported analysis, supplies the same
original image bytes under renamed files, edits an approved style facet, prepares the real before/after
diff through the production reference-review HTTP extension, applies explicitly, and verifies that the
applied references and diff remain visible. The journey records every step and the global use-case
harness still rejects any generation-capable request.

This is interface and data-contract evidence, not evidence that a vision model described a real owner
image well. `tests/reference_review_browser.py` remains the deeper two-viewport proof for undo,
stale-response handling, receipt export, exact-original refusal and text-zoom layout. The focused CI
lane runs both that proof and this measured matrix case.

## Draw the pose — 16 September 2026

The Combine screen now draws its own pose skeleton (#444, #475, #480). A **Draw the pose** panel appears for any
Combine continuation: the 18 COCO-18 joints drag with a mouse or a finger, the joint list picks one for
the arrow keys (1 % of the canvas, 5 % with Shift), a joint can be marked unknown so it and its limbs
leave the drawing, *Start from* loads a standing figure, the bent-forward research figure or a mirror,
and Undo steps back one change. On the skeleton recipe **Use this pose** renders the guide through
`POST /api/pose/render` and attaches it to Picture 1. On a picture-based Combine (depth, Copy Pose, pose-first)
the same control reads **Replace pose picture with drawing**: it still renders through that endpoint, then
replaces Picture 1 and selects the skeleton recipe. The character, seed, canvas and who/clothes answers stay;
the pose answer is cleared so Generate waits for wording that matches the drawing (#492). Ordinary engine
buttons still refuse picture/skeleton reinterpretation — getting back to depth or Copy Pose needs a pose
picture re-pulled from the library. Drawing and rendering submit nothing; Generate stays a separate press.

`python tests/studio_use_cases.py` passed **14/14** journeys in 65.3 s on Windows/Python 3.14, with
**zero generation submissions and zero page errors**. The new `draw-a-pose-for-combine` journey takes
8 clicks: four to reach a prepared Combine on the drawn-skeleton recipe, then a starting figure, a
picked joint, an unknown joint and **Use this pose**; the keyboard nudge is measured by comparing the
canvas bitmap before and after three arrow presses. The guide route is named in `DRAWING_ROUTES` so it
is not miscounted as engine work — `tests/test_pose_guide.py` proves it reaches no model and creates no
job. **This is interface evidence only:** no picture was generated from a guide drawn in this panel,
and the renderer (`studio.coco18-lines/v1`) draws thinner strokes than the hand-drawn figure the
research proved. See [Draw the pose](STYLE-AND-POSE.md#draw-the-pose-16-september-2026).

## Combine experiment loop — 16 September 2026

The same source pair now has a result strip with seed tiles, Workspace keeper/needs-work decisions,
and explicit **Prepare same seed** / **Prepare new seed** actions. Both actions load a checked saved
recipe; Generate still requires a separate click. Failed and uncertain history sits under **Problems**;
its observation and recovery controls remain available when expanded.

The compatible Combine recipes switch on the same screen in **one click**, retaining the character,
pose picture and named answers. Image numbers and graph identity follow the destination recipe.
Edited wording stays with its original recipe and returns when switching back. Skeleton and RGB
picture routes are not interchangeable; excess board pictures and missing references block a switch.
Each choice shows its last completed local timing when available, or says there is no timing yet.

`python tests/studio_use_cases.py --out .runtime/combine-all-use-cases.json` passed **13/13** journeys
in 69.2 s on Windows/Python 3.14, with **zero generation submissions and zero page errors**. The new
`combine-same-pair-second-engine` journey checks source/graph identity, cross-recipe results, preserved
hand edits, two independent review decisions and both seed preparations. It takes 11 clicks in total:
five to prepare the pair, two recipe switches, two reviews and two seed preparations. These are
synthetic browser fixtures, not model-quality or owner-acceptance evidence. Geometry editing and
native guide routing remain separate work under #444/#445; broader #422 stays open.

Ten owner-shaped journeys through the Studio, driven by an agent in a real Chromium and measured
step by step. The intents live in `research/ux/use-cases.json` (selector-free, in the owner's words);
the selectors live in `tests/studio_use_cases.py`, one driver per case. Refs #278.

**Measured 14 Sep 2026 on DESKTOP-IHKOOJS**, Python 3.14, Playwright + Chromium, viewport 1536×1060,
fixture mode, 38.5 s for the whole run. Command: `python tests/studio_use_cases.py`.
Raw record: `research/ux/use-case-matrix.json`; per-step screenshots under `.runtime/ux-use-cases/<case>/NN.png`
(gitignored evidence). **Zero generation requests were sent and zero page exceptions were raised.**

## What "fixture mode" is and is not

The run serves the real frontend files with synthetic API data from `tests/studio_browser_smoke.py`
(imported, not copied), plus the extra read routes these deeper journeys touch — guided paths, the
node catalog, and one additional finished comparison so that reviewing a study is reachable at all.
**No ComfyUI is contacted and no model runs.** So the matrix measures *the interface*: which controls
exist, whether they can be seen and pressed, what the screen says when they cannot, and how many
steps the pipeline costs. It does not measure render quality, timing, or whether a recipe actually
produces a good picture — those need a real run and the owner's eye.

Two consequences worth stating plainly:

- **"Prepare" steps are honest; "start" steps are out of scope by design.** Preparing a comparison
  or a native export is measured end to end. Starting one, and everything downstream of a real job,
  is not exercised anywhere in this suite.
- **The review case runs against a synthetic finished comparison.** The decision path (reveal the
  settings, open a candidate, write a note, keep a winner) is real and measured; the pictures behind
  it are fixture assets, so nothing here is creative acceptance.

## The matrix

**This table is the first measurement, taken before the fixes.** The five friction points it ranks
were fixed in `ux/matrix-friction-fixes` and the suite re-run; the before/after numbers are in
[Re-measured after fixes](#re-measured-after-fixes) below, and every note in this section describes
the interface as it was on 14 Sep 2026.

`int` = steps intended, `took` = steps taken, `clk` = clicks actually performed, `sw` = page/view
switches, `dead` = dead ends, `unexp` = controls disabled with no adjacent reason, `words` =
instruction words encountered (each panel charged once, when it first comes up), `peak` = the most
words on screen at any one step.

| Case | int | took | clk | sw | dead | unexp | words | peak | Result |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `first-image-from-brief` | 7 | 7 | 2 | 1 | 1 | 0 | 451 | 378 | PASS |
| `reference-edit-one-source` (wrong turn) | 8 | 8 | 3 | 2 | 2 | 0 | 380 | 467 | PASS |
| `three-reference-identity-pose-style` | 10 | 10 | 7 | 6 | 0 | 0 | 501 | 483 | PASS |
| `compare-settings-from-recipe` | 8 | 8 | 4 | 2 | 0 | 0 | 429 | 362 | PASS |
| `review-and-keep-winner` | 7 | 7 | 4 | 2 | 0 | 0 | 110 | 105 | PASS |
| `reuse-keeper-as-reference` | 8 | 8 | 4 | 2 | 0 | 0 | 85 | 566 | PASS |
| `prompt-lab-to-create` | 8 | 8 | 4 | 1 | 0 | 0 | 521 | 378 | PASS |
| `guided-edit-or-preserve-character` | 9 | 9 | 6 | 1 | 0 | 0 | 1002 | 589 | PASS |
| `build-and-prepare-node-workflow` | 9 | 9 | 3 | 0 | 1 | 1 | 589 | 604 | PASS |
| `frames-to-native-export` | 9 | 9 | 6 | 2 | 0 | 0 | 99 | 64 | PASS |

Every case reached its success condition, and every case took exactly the number of steps it intended.
PASS means the journey completed in the interface — not that the result would be worth keeping.

### Per-case notes against the success condition

- **`first-image-from-brief`** — recipe chosen, brief typed, run control enabled, nothing submitted.
  Starts on Make (`#make`). Before 16 Oct 2026 its driver began on Overview (`#home`), which is retired (#18).
  One dead end: the "what to avoid" field could not be typed into (below).
- **`reference-edit-one-source`** — the deliberate wrong turn happened first: a text-only recipe was
  chosen, and the attempt to bring in a source found nothing to press. Recovery worked: search,
  choose a one-reference recipe, pull a picture from the library, describe the change, ready.
- **`three-reference-identity-pose-style`** — all three slots filled with distinct roles (identity,
  pose, style) and the run control enabled. Highest click and switch count in the suite.
- **`compare-settings-from-recipe`** — a study was prepared on guidance with explicit candidate
  values and an allowance sized to them, and a *new* study appeared in Runs & review as `planned`.
  Not started. The allowance has to be raised by hand to match the planner's own proposal (below).
- **`review-and-keep-winner`** — settings revealed, a candidate opened, a note written, winner kept,
  the study recorded as `reviewed`. Among the lowest reading loads of the suite (110 words).
- **`reuse-keeper-as-reference`** — a library picture was prepared as the source of a one-reference
  recipe with its lineage (`parentAssets[0] == asset-1`) intact.
- **`prompt-lab-to-create`** — compiled wording reached the recipe's brief field only after an
  explicit review and an explicit apply.
- **`guided-edit-or-preserve-character`** — all six stages reached in order (`mechanism → sources →
  wording → readiness → output → review`), each landing on a real control, no generation submitted.
- **`build-and-prepare-node-workflow`** — the catalog loaded, a graph was imported and checked, and
  the export became available. The prepare-a-run control was reached but is disabled with no reason
  given (below). A real run from a saved revision is **not** exercised and cannot be in fixture mode.
- **`frames-to-native-export`** — two frames selected, atlas chosen, frame timing set, export prepared
  and listed. Starting the export is out of scope.

## Top friction points

Ranked by dead ends, then clicks.

1. **The wrong turn says nothing at all.** `reference-edit-one-source`, step 2, Create.
   On a text-only recipe the whole "02 · Bring in your sources" section — heading, explanation and
   the *Pull from library* button — is `display: none`. A person who wants to edit a picture sees no
   reference affordance and no sentence telling them why. Measured as two dead ends in a row
   (the control, then the explanation that is not there).
   *Fix:* keep the section visible on text-only recipes with the controls disabled and one line —
   "This recipe writes from words only. Choose a Qwen Atelier or reference-edit recipe to bring a
   picture in" — plus a link that runs the recipe search for reference-capable recipes.

   **Fixed 14 Sep 2026.** The section stays on screen for every recipe. On a text-only one it opens no
   picker and carries the line "This recipe takes no reference image. Choose a reference recipe (Qwen
   Atelier 1–3 references, Krea refine) to keep a source." — which is also `#uxPullAsset`'s
   `aria-describedby` reason, so anything that reads the control finds it — plus a *Show reference
   recipes* button that runs the existing `edit` intent filter (which selects the first reference recipe and
   resets the prompt, so a typed brief is asked about first). Pressing *Pull from library* on such a
   recipe answers with that same line rather than doing nothing; it is deliberately not `disabled`,
   because a disabled button dispatches no click and so can never explain itself to the person pressing
   it. Dead ends 2 → 0, clicks 3 → 4: the wrong-turn click now lands.

2. **"Prepare saved revision" is disabled with no reason.** `build-and-prepare-node-workflow`,
   step 8, Workflow Studio builder. The only `unexplained-disabled` in the suite: the button is
   present, greyed, and nothing adjacent (title, `aria-describedby`, sibling, or status line) says
   what is missing — a saved revision, a registered recipe, or a runtime.
   *Fix:* give the button an `aria-describedby` status line that names the specific precondition that
   is unmet, in the same sentence shape the readiness panel already uses in Create.

   **Fixed 14 Sep 2026.** `#prepareSavedRun` gained an `aria-describedby` status line
   (`#prepareSavedRunState`) fed from the same `WorkflowProject.snapshot()` its disabled logic reads.
   It names exactly one unmet precondition — no saved document, unresolved save, conflicting revision,
   unsaved edits, no chosen recipe, or a request already in flight — and when the control is live it
   says what pressing it will do. `unexplained-disabled` 1 → 0.

3. **"What to avoid" is behind a closed disclosure.** `first-image-from-brief`, step 6, Create.
   The recipe does bind a negative prompt; the field simply lives inside a collapsed
   `<details>` labelled "Negative prompt · What to avoid", so it cannot be typed into and is easy to
   miss. The owner's brief explicitly asks for what the picture must avoid.
   *Fix:* open the disclosure by default when the recipe binds a negative prompt, or promote it to a
   second always-visible field under "01 · Describe the result".

   **Fixed 14 Sep 2026.** `#negativeWrap` opens whenever the recipe binds a negative prompt. It stays a
   `<details>`, and a manual collapse is remembered in `sessionStorage` for that tab only (wrapped in
   try/catch, so a browser that refuses storage simply gets the default). The step still recorded no
   dead end on current `main` — the probe's own `shown` heuristic gives a closed `<details>`' textarea
   a layout box — but the `fill` timed out before and succeeds now.

4. **Attaching three references costs three modal round trips.** `three-reference-identity-pose-style`,
   Create — 7 clicks and 6 view switches, the most of any case, because *Pull from library* opens a
   modal picker that must be reopened once per slot, each time re-choosing the target slot.
   *Fix:* let the picker stay open and fill the next empty slot after each pick (or allow multi-select
   mapped to slots in order), so three references cost one trip instead of three.

   **Fixed 14 Sep 2026.** The picker advances to the next unfilled slot and stays open after each pick,
   closing itself only when every required slot holds an image. The explicit close button is unchanged,
   and changing the recipe closes it, because its slots no longer apply. Clicks 7 → 5, view switches
   6 → 2.

5. **Create carries the heaviest reading load in the product.** Peak 483 words on screen in the
   three-reference case and 604 in the Workflow Studio builder, versus 64–105 in the Asset library
   and Runs & review. The wordiest single panel is the builder's standing explanation.
   *Fix:* move the standing explanations behind "Why?" disclosures next to the control they explain,
   keeping only the one line a person needs to act on visible by default. Runs & review is the model
   to copy — it is the lightest screen in the suite and the one with no dead ends.

   **Not fixed.** This one was left alone, and the four fixes above made it slightly worse: see the
   word column below.

## Re-measured after fixes

**Measured 14 Sep 2026 on DESKTOP-IHKOOJS** against `main` at `c3df645`, same machine, same command,
same fixture, Python 3.14, Playwright 1.62 + Chromium 1234, viewport 1536×1060. `before` is that
`main` re-measured on this machine minutes earlier, not the 14 Sep table above — `main` has taken
PRs #288 and #291 since, which moved the word counts. Both runs: **10/10 PASS, zero generation
requests, zero page exceptions** (38.0 s before, 41.6 s after).

| Case | clk | sw | dead | unexp | words | peak |
| --- | --- | --- | --- | --- | --- | --- |
| `first-image-from-brief` | 2 | 1 | 0 | 0 | 451 → 472 | 378 → 399 |
| `reference-edit-one-source` | 3 → 4 | 2 | **2 → 0** | 0 | 380 → 401 | 533 → 554 |
| `three-reference-identity-pose-style` | **7 → 5** | **6 → 2** | 0 | 0 | 577 | 559 |
| `compare-settings-from-recipe` | 4 | 2 | 0 | 0 | 498 → 529 | 362 → 383 |
| `review-and-keep-winner` | 4 | 2 | 0 | 0 | 154 | 154 |
| `reuse-keeper-as-reference` | 4 | 2 | 0 | 0 | 80 | 632 |
| `prompt-lab-to-create` | 4 | 1 | 0 | 0 | 694 → 715 | 378 → 399 |
| `guided-edit-or-preserve-character` | 6 | 1 | 0 | 0 | 1001 → 1038 | 608 → 624 |
| `build-and-prepare-node-workflow` | 3 | 0 | **1 → 0** | **1 → 0** | 608 → 624 | 626 → 642 |
| `frames-to-native-export` | 6 | 2 | 0 | 0 | 99 | 86 |

**Suite totals: dead ends 3 → 0, clicks 43 → 42, view switches 19 → 15.** No case regressed on dead
ends or switches, and no case lost its success condition.

Three numbers moved in a direction that needs saying out loud:

- **`reference-edit-one-source` clicks 3 → 4.** The wrong-turn press of *Pull from library* used to hit
  a `display:none` control and was never performed. It is performed now and produces a sentence, so it
  is counted. Two dead ends became one answered click.
- **`three-reference-identity-pose-style` clicks 7 → 5 for a reason worth knowing.** The driver still
  presses *Pull from library* once per slot. The second and third presses now fail — the picker is
  already open and modal, so nothing outside it can be clicked — and the driver's own fallback picks
  the next slot inside the open picker. That is the saving being measured: the button a person would
  have had to press again is unreachable because it is no longer needed. The case still ends with 3/3
  slots attached and the run control enabled.
- **Instruction words rose by 21 on every Create case and 16 on the two Workflow Studio ones.** That is
  exactly the new explanatory text: 21 words for the no-source-slot line that is now always present in
  Create, 16 for the prepare precondition line, 10 for the allowance total in the comparison planner.
  Friction point 5 — Create's reading load — was not in scope, and these fixes push against it: four
  dead ends were traded for 47 words. Fixing 5 properly (standing explanations behind "Why?"
  disclosures next to the control) would pay all of it back and more.

The allowance fix is not visible in this table, because the driver still performs the step that sets
the total by hand: the planner opens at its default of 4, choosing three values keeps 4 (the sizing only
ever raises), and the driver then types 3, which the planner accepts because 3 candidates fit.
`tests/production_clarity_frontend.cjs` proves it directly: choosing an axis sizes the allowance to the
proposal, never lowers a total the operator raised, and leaves a branch that shares its parent's budget
alone; the note states the required total before any refusal.

## The eleventh journey: restyle a recent output — 14 Sep 2026 (later)

The owner's own report the same afternoon: a liked output, a second picture with the look they wanted, and no
idea which recipe does that. *Continue with this → Refine → SDXL • stronger variation* was the closest offer;
attaching the style picture into its single slot produced two blockers whose button only scrolled back up.
`restyle-recent-output-with-a-look` (`research/ux/use-cases.json`, driver in `tests/studio_use_cases.py`) is
that journey after the fix: the fifth Continue route, **Restyle**, plus the one-slot question panel.

| Case | int | took | clk | sw | dead | unexp | words | Result |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `restyle-recent-output-with-a-look` | 8 | 8 | 3 | 1 | 0 | 0 | 863 | PASS |

Fixture mode, `python tests/studio_use_cases.py --case restyle-recent-output-with-a-look`, zero generation
requests, zero page errors. The source lands on the pose picture, the readiness list carries exactly one
condition (*Add at least 1 picture whose look you want to the style board (Picture 1)* with *Show the empty
slot*), the picker opens on Picture 1 and closes itself when the board minimum is met, and the run control
enables. The five clicks are Continue, Restyle, Prepare, Pull from library, the picture. The word count is the
Create view's standing load (friction point 5 above), not new text: the route added one sentence to the
handoff and removed the two unactionable blockers. The same journey on the live Studio produced two real
runs, recorded in `docs/STYLE-AND-POSE.md` and `experiments/curated/style-pose-matrix/2026-09-14-restyle/`.

Re-run the same evening after *Restyle a picture (WAI v17 + light-novel look)* became the route's first destination:
8/8, same five clicks, zero dead ends, zero generation requests; words 1147 (the new recipe's guidance and stages are
longer; trimming is listed in #351).

Re-run later the same night after *Restyle a picture (FLUX.2 Klein 4B, keeps everything)* became the first destination:
8/8, **three clicks** (Continue, Restyle, Prepare), one view switch, zero dead ends, zero generation requests; words 863.
The board steps are gone because the recipe has no style board: the handoff shows the prepared wording (finish, keep
clause, the source's submitted description, 77 words) before preparing, the source panel reports nothing missing, and
the run control enables at once. The case definition and driver were rewritten for that flow (`research/ux/use-cases.json`,
`tests/studio_use_cases.py`); a board recipe chosen as the destination still walks the old Pull-from-library steps.

## Live mode, and what it refuses

`--base-url http://127.0.0.1:8191` drives a running Studio instead of the fixture. It is read-only
by default: **navigation and typing only**, and every click is checked against an explicit deny list
first. Denied by id (Generate, Plan comparison, Prepare comparison/export/articulated, Switch backend,
Save to Workspace, Prepare saved revision, Export graph, imports, downloads, Move to Trash, …), by
label (`generate`, `start comparison`, `render`, `save to workspace`, `move to trash`, `switch backend`,
`download`, `install`, `delete`, `prepare`, `submit`, `run`, `resume`, `stop`, `choose <letter>`),
by attribute (`data-project-action`, `data-choose-candidate`, `data-bulk`, `download`) and for any
button that would submit a form. Reading a control is never blocked — only doing is. Fixture mode never contacts ComfyUI; live mode
reaches only the loopback Studio (whose own health probe reads ComfyUI system stats), and the base URL
must be loopback. Generation submissions are counted from the POSTs the browser itself sent, in both
modes, against every route that can start or resume engine work.

Proven 14 Sep 2026 by pointing live mode at a standalone copy of the fixture server:
**43 actions were refused, 3 of the 10 cases still completed on navigation and typing alone, and zero
generation requests were sent.** The deny list is deliberately over-broad — one guided-path link was
refused because its card text contains "Run a recipe without a browser" — which is the correct way
for a safety list to fail.

### What live mode reaches, and how it ends (#486)

Until #486 ten live journeys died at a `missing-control` dead end before any click, because their
drivers named fixture ids (`asset-1`, the fixture study `cccc…`) or waited for a dialog the guard had
refused to open. Now a live journey ends in one of four named results:

| Result | Meaning |
| --- | --- |
| **PASS** | The success condition was reached on navigation, typing and read-only checks alone. |
| **STOP** | The journey got to a control that would write server state — shown, enabled, with no control missing on the way and every step it depends on performed (Native export needs both pictures selected) — and it was measured, refused and never pressed. The reason names the control. A refused control that was hidden or disabled is not a STOP: the journey carries on and reports its dead end. |
| **SKIP** | The live Studio holds nothing the journey needs — no image in the Asset library, no finished comparison awaiting review, no Recent-runs output whose picture is still in the Workspace, a recipe it does not carry. The reason names what is missing. |
| **FAIL** | A real dead end or a broken step on real data. |

Where a driver used a fixture id, live mode takes the fixture id if the page lists it, else the first
matching item in the page's own order (newest first: the Asset library's default sort, the Recent-runs
gallery, the Runs & review list): an image asset for Continue with this and the export selection, a
finished comparison with candidate pictures for review, the first saved image in the picker for a
reference slot. Fixture mode keeps its own ids and never skips — a skip there is a failure.

Two guard changes make those steps reachable without widening what may be written. A button with no
form owner is no longer read as a form submit (a `<button>` without a `type` reports `submit` even
outside any form, which refused every card and gallery button). And `LOCAL_CONTROLS` in
`tests/studio_use_cases.py` lists, with a reason each, the controls whose press only changes the page,
reads, or validates without storing anything — the recipe picker and recipe cards, Continue with
this, its route and destination choices, the saved-picture picker, asset details and selection
checkboxes, a study's details and candidates, and the Workflow builder's recipe import and
connection check. A listed control skips the label heuristic (a recipe card's description says "one
run of this recipe"); the id and attribute deny lists still bind first, and `data-ux-pull` (attaching
a saved picture) joined the attribute list.

Live run, 22 Sep 2026, finished 23:49 after 83 s (receipt: the run's matrix JSON), driver as merged here, against the Studio on main 12307176 (452 Workspace images, 381 jobs, six
comparisons awaiting review): **15 cases, 5 PASS, 10 STOP, 0 SKIP, 0 FAIL — all 15 reached; 0 generation
submissions of 34 browser POSTs (`/api/estimate`, `/api/prompt/compile`, `/api/workflow-studio/compile`,
none of which stores anything), 0 page errors.** The same driver before #486: 5 PASS, 10 FAIL.

| Journey | Live result | Where it ends |
| --- | --- | --- |
| first-image-from-brief, reference-analysis-review-and-apply, prompt-lab-to-create, guided-edit-or-preserve-character | PASS | success condition |
| build-and-prepare-node-workflow | PASS | the checked graph is exportable; Export, Save and Prepare are read, never pressed |
| reference-edit-one-source, three-reference-identity-pose-style | STOP | attaching a saved picture to a slot (`data-ux-pull`) |
| compare-settings-from-recipe | STOP | Plan comparison (`planComparison`) |
| review-and-keep-winner | STOP | recording the winner (`data-choose-candidate`) |
| reuse-keeper-as-reference, restyle-recent-output-with-a-look, the two Combine cases, draw-a-pose-for-combine | STOP | Prepare in Create (`uxPrepareHandoff`: it attaches a copy) |
| frames-to-native-export | STOP | Native export (`nativeExport`) |

reference-edit-one-source used to PASS live without ever loading its recipe (the recipe clicks were
refused and the default recipe's readiness was scored); it now loads the recipe and stops honestly at
the attachment.

## Re-running this

```bash
python -m unittest discover -s tests -p "test_use_case_matrix.py"   # offline gate, no browser, ~0.1 s
python tests/studio_use_cases.py                                     # full fixture run, ~40 s
python tests/studio_use_cases.py --case reference-edit-one-source    # one case
python tests/studio_use_cases.py --base-url http://127.0.0.1:8191    # live, read-only
```

The runner exits non-zero when any journey missed its success condition, the page raised an error, a
generation was submitted, or nothing ran at all (an unknown `--case` id is refused rather than filtered
away). **Live mode is the carve-out**: with `--base-url` most journeys stop short because the deny list
refuses their deciding click by design — each such row reads STOP or SKIP with its reason (see above) — so live journey results
are advisory and only a submitted generation, a page exception or an empty run turn a live run red. The
report is written either way, so a red run still leaves its evidence; `verdict()` holds the whole rule and
`tests/test_use_case_matrix.py` pins it without a browser. Until #611 the runner returned 0 whatever it
measured, and each lane carried its own hand-copied gate step to compensate.

Needs Playwright and Chromium (`python -m pip install playwright && python -m playwright install chromium`);
the normal unittest suite needs neither. `.github/workflows/ux-use-cases.yml` runs the offline gate and
the fixture measurement on every PR that touches `app/static/**`, `presets/catalog.json`,
`studio_workflow/guides.py`, the case file or the runner. The matrix JSON and the per-step screenshots
are uploaded as a CI artifact.

Two lessons from this suite's own first hosted-CI runs, worth keeping if you add a case:

- **Wait for the interface, never sleep.** Preparing a study posts, switches view and refreshes, which
  took longer than the 700 ms the runner first slept for. Use `wait_for_new_study()` / `wait_for_studies()`
  rather than `wait_for_timeout`.
- **Assert on something new, not on something present.** The first version of the comparison case
  checked that Runs & review listed *any* study, and passed locally on plans earlier cases had left
  behind, while the prepare it was supposed to measure was being refused. It now requires a study id
  that was not listed before the prepare. CI caught this; the local run did not.

Adding a case: add its intents to `research/ux/use-cases.json` and register a driver of the same id in
`tests/studio_use_cases.py`. The driver must take exactly one recorded action per intent —
`tests/test_use_case_matrix.py` checks that every case has a driver, and a mismatch shows up in the
matrix as `steps taken ≠ steps intended`.

## Combine two pictures — the owner's second report, 14 September 2026 (late night)

The owner took a Klein restyle output, opened *Continue with this → Restyle* again and typed "have the pose of the
second image, the face and expression of the third image" into the keep sentence (jobs `3ad01f31…`, `35b548fd…`, same
seed). That recipe carries one picture and its wording says to keep everything, so the renders were the input again,
read as "the prompt makes no difference". `combine-character-with-another-pose` (`research/ux/use-cases.json`, driver in
`tests/studio_use_cases.py`) is that journey after the fix: a sixth Continue route, **Combine**. Since 15 September the route leads with a FLUX.2
Klein 9B recipe that keeps the board picture as image 1 (Picture 1) and swaps the source in as image 2, and refuses to run
until its three bracketed fills (who is in image 2; image 1's pose; the clothes and colours) are replaced: first the depth-map
variant (`combine-klein-9b-depth`, later that day), then the Copy Pose LoRA recipe (`combine-klein-9b-copypose`, 16 September: character
as image 1, pose picture as image 2), then the pose-first one, then the replace-character recipe
(`combine-klein-9b-replace`, 16 September: the picture to keep as image 1, the character whose face goes in as image 2, and no pose
change), then the 4B recipe (source on image 1, two fills). Since 23 September 2026 (owner decision q-28) the order is Copy Pose,
drawn skeleton, depth map, replace, pose-first 9B, 4B. The
row below was measured with the pose-first 9B recipe leading; the depth variant has the same slots and fills, and the driver
matches the fills by their wording, so the journey is the same length (not re-measured by hand; the `ux-use-cases` lane re-runs it).

| Case | int | took | clk | sw | dead | unexp | words | peak | Result |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `combine-character-with-another-pose` | 9 | 10 | 5 | 3 | 0 | 0 | 997 | 824 | PASS |
| `combine-character-with-another-pose` (15 Sep, slice A of #422) | 9 | 13 | 5 | 3 | 0 | 0 | 955 | 782 | PASS |

**Slice A of #422 (15 September 2026, second row):** the Combine workbench now shows the two pictures side by side above the
recipe card, in the order the model reads them and with the recipe's own labels (an empty tile offers *Pull it from the
library* / *Choose your picture*); the three bracketed fills are three short named fields (*Who is in image 2*, *Image 1's
pose in a few words*, *Image 2's clothes and colours*) that write the prepared wording, which stays visible and editable
underneath (a hand edit stops the fields from rewriting it until *Rebuild it from the fields*); the disabled *Role for
Picture 1* select is gone from fixed boards; and a long recipe description shows its first sentence and *You fill in: …*,
the measurements and licence paragraph behind *More about this recipe*. Same five clicks. The three extra steps are the three
short fields typed in place of one 630-character paragraph edit, and one read of the side-by-side pictures; the wording on screen
fell from 997 to 955 words. Measured in fixture mode (12/12 cases pass) before and after the change in the same session.

Fixture mode, `python tests/studio_use_cases.py` (12/12 cases), zero generation requests, zero page errors. The five
clicks are Continue, Combine, Prepare, Pull from library, the picture; the tenth step is the typed wording. The readiness
list after preparing carries exactly two conditions, both actionable: *Add the picture whose pose you want to Picture 1 (image 1)*
(with *Show the empty slot*) and *Fill in the wording: replace "[who is in image 2 …]", "[image 1's pose …]" and "[image 2's clothes …]"
in the prompt* (with *Write the description*); filling the two brackets clears the second, the pull clears the first,
and the run control reads *Combine pictures →*. The same journey on the live Studio produced the proving run recorded in
`CURRENT_STATE.md` (job `fb0eb95d…`, 37.6 s). In the same change the Edit route now leads with the 20-second Klein edit
instead of the 11-minute Qwen recipe, and its prepared wording carries one bracketed fill; the `reference-edit-one-source`
case still passes with its wrong turn.
