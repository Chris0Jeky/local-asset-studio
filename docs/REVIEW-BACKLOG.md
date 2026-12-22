# Review backlog (retroactive owner review)

Owner, 16 Oct 2026: "don't wait for me to approve stuff, looks, etc — judge things yourself and add everything to a
backlog of changes for me to review retroactively." Every agent judgment call that would otherwise wait for the owner
lands here: what was decided, the evidence, and how to reverse it. These are agent judgments, never owner answers;
HUMAN_TODO items stay open until the owner speaks, and link here when an agent verdict exists.

Newest first. Tick a line when you have reviewed it; write "reverse" next to it to have an agent undo it.

## 2026-12-22: Character sheet in Make, and New pose keeps the words

An agent judgement, not an owner answer. The owner said "Sheets good" (HUMAN_TODO `character-sheet-art-1101`), but the sheet recipe was reachable only as a catalog recipe.

- [ ] **Front, side and back is a third Pose mode of Character in a new pose** (not a new goal tile: the goal row already holds 11 chips). It routes to `character-sheet-klein-9b`, shows no who, clothes or pose fields, and sends the recipe's own sentence, now stored as that preset's `continuation_prompt`. The server still sees an instruction edit (claim intent `edit`), so no server check changed. The sheet is excluded from the Change a picture route so a missing flux-edit never falls back to it. Reverse: remove the `sheet` mode, `SHEET` and `POSE_MODES` in `app/static/make.js` and the preset's `continuation_prompt`.
- [ ] **New pose on a finished result puts back the run's who and clothes** when that picture has no remembered words of its own. The chosen picture is still the result, never the canon, and fields already typed are kept. Reverse: delete the `run.fills` line in the `[data-make-from]` handler.

## 2026-11-02: Kromoss + DMD2 + Mikko in Make

The owner chose "Yes, make the look" after Versus contest 2 (Kromoss vs MOSS) put Kromoss in every top place and DMD2+Mikko beat no adapter (98%); recorded in PR #1926. The recipe is read from the winners' PNG metadata, not chosen here; the placement and wording below are agent judgements.

- [ ] **"Crisp cel anime, quick (Kromoss)" is third under Anime character**, before the MOSS look and after the two round-7 Anima mixes. Recipe of `kromoss-t2i_00004_`/`_00008_`: Kromoss u11000 int8, DMD2 adapter 1.0, mikkoani 0.9, 8 steps, CFG 1, euler / simple, 1024×1536, seed 2026102601, empty negative; the template is the winners' fixed prefix and tail around the scene, so it reproduces `_00008_` exactly. Badge "Tested well" (2 of 2 study pictures coherent, agent check); Best for "Adult characters in fashion; name what the clothing covers, as the winners did" (the live proof's plate armour came out with bare chest and thighs the brief did not ask for; both winning briefs named opaque layers); speed ~12 s (both study pictures, warm). Its "fashion illustration" tail may pull other scenes toward fashion: only two adult fashion briefs were run. No Draft while it measures Fast (Make offers one only to looks of 10+ steps or a Slow median) and no Fine (MOSS family). Make's default "Different pictures each time" replaces the seed, as for every look. Reverse: the entry in `presets/looks.json`, its id in the GOALS lists of `make.js` and `studio-shell.js`, and its TESTED / BEST_FOR / LAB_OTHER lines.

## 2026-11-02: five-minute tour fixes (#1919, #1920, #1921)

- [ ] **Review next keys lead the details column during a queue** (#1919, PR #1930). The single-picture verdict row keeps its place under the next-step tools. Reverse: drop the `anchor.after(panel)` line in `renderAssetQueue()`.
- [ ] **Full editor opens with a five-step strip and a "Now:" sentence** (#1920). *Reversed 3 Nov (QA pass, branch claude/qa-editor): the owner wants the editor usable without scrolling, the strip ticked a blocked recipe and said "press Generate" while Generate was off; `editor-steps.js` is deleted.* Recipe · Describe · Your picture (optional / not needed) · Generate · Next; after a picture the sentence names keep with K, Continue with this, generate again and Plan comparison. Cost judged acceptable: about 83 px at 1366x768 pushes the prompt box down by that much (step 2 jumps to it). Reverse: remove the `editor-steps.js` script tag; shorten the sentences if they read as too much.
- [ ] **Compare & review shows each comparison's stage** (#1921, PR #1940). Plan · Make the candidates · Compare · Decide, with one sentence per state. A line says Keep / Needs work only mark the picture in the Library, and that the chips are your own yes/no notes. Needs another pass says it ends the comparison without a winner. Reverse: remove `planStageLine(p)` and the two copy lines in `app/static/production.js`.
- [ ] **The compare guide reads the plan on screen but does not advance by itself** (#1939, PR #1944). Budget, inspect and decision now say *Observed* / *Needs attention* from the rendered comparison; moving to the next step stays your press, per the guide's rule "Next records navigation only". Reverse: ask for auto-advance on *Observed*.
- [ ] **#1204 settled by a journey, reading "scrollable at 390x844" as "no sideways overflow"** (PR #1965). At 390 px the Review desk Grid reflows to the width and the page scrolls down; the journey proves no cell is clipped by the screen or the Grid box. Reverse: reopen #1204 if you want an in-box horizontal scroll at phone width.
- [ ] **"Check this export" copy** (PR #1971, blender-worker; copy reviewed here). The hint says what is compared; a failed check says "A new check needs a new build."; the pass-but-unchecked case reads "Passed, but the delivered GLB was not the one checked" instead of an error-sounding heading; the report link says it opens JSON. Reverse: reword `exportCheckCard` in `app/static/production.js`.

## 2026-11-01: MOSS-Image in Make (`moss-look-1019`)

Rebuilt fresh on current main after the owner chose "Rebuild it fresh" (the 19 Oct draft on `ux2/make-moss` was not merged). HUMAN_TODO `moss-look-1019` stays open until the owner ticks it.

- [ ] **A MOSS-Image look, "Detailed painted anime, rich costumes", is third under Anime character** (after the two round-7 Anima mixes). Wording is the 19 Oct lab tail plus its close-up fix ("2D anime illustration with cel shading and clean lineart"); empty negative (model card); 1024×1536, 30 steps, CFG 3, euler / sgm_uniform. Badge "Tested well" (18 of 19 lab pictures kept: 9 of 9 scenes, 9 of 10 costumes); Best for "Rich costumes and props, full body, lettering; close-ups may turn photographic"; speed ~75 s (lab median on a shared PC; the 26 Oct study's 39 jobs ran 49-87 s) and its tooltip says the first picture after a switch takes about 2 min. The whole template was not rendered as one string. Reverse: the entry in `presets/looks.json`, its id in the GOALS lists of `make.js` and `studio-shell.js`, and its TESTED / BEST_FOR / LAB_OTHER lines.
- [ ] **A look on another model environment says "Runs in MOSS-Image · isolated, not the running Main library." and offers "Switch to MOSS-Image · isolated" as one press** (on its card and beside the disabled Generate; "Stops Main library. About a minute. Nothing is generated."). The press is the explicit switch, the same click as Models & setup's Switch environment, so its idle and shared-state refusals apply unchanged. Make then waits and says "<name> is running. Press Generate when ready."; Main library looks offer the way back the same way. Nothing switches on load or on choosing the look. Compare looks cannot mix environments (it names the look that needs the switch). Reverse: `switchMarkup()`/`switchEnvironment()` and the `data-make-switch` click in `app/static/make.js`.
- [ ] **MOSS looks offer no Fine** (20/30/50 steps tied in the lab); Tune's Steps still can. Note Draft is half the steps (15), a count the lab did not test (it tried 20). Reverse: `NO_FINE`.
- [ ] **Not carried over from the draft:** the six MOSS style LoRAs in the knowledge base (`presets/settings-kb.json`; the look itself ships with both LoRA slots off), because the 26 Oct study updated the author guidance (Reverse 1999 trigger `reversesty`, strength 1.0-1.4) and that needs its own pass.

## 2026-10-30 (Claude flagship builder)

- [ ] **No "Vary from the card" control** (#1205). Vary in Make is a button on each finished picture and always varies that picture with its own recipe; there is no "latest picture" default to replace, and the canon may be an imported picture with no recipe. Character-led variation goes through Change / New pose with the card chosen. Reverse: describe the Vary-from-card control you want on #1205.
- [ ] **Canon swap keeps one previous canon** (#1718, PR #1750). "Use as canon" records the replaced canon once (not a history chain); the Line-up offers it back with its own "Use as canon". A re-imported copy of the same bytes is not a previous canon. Reverse: ask for a multi-step history or an Undo toast instead.
- [ ] **Combine Grid hides recipe names only for runs from a plan** (#1204, PR #1720). Runs with a `project_id` read Candidate A, B… behind Reveal; ordinary runs show their names; Reveal covers only the plans on screen and leaving Grid hides them again (local view, not the Review desk's recorded reveal). Reverse: blind every Grid, or record the reveal.
- [ ] **Make Tune copy is terse; the lab note and licence prose sit behind Why** (#1731, PR #1741). Visible line: "Draft ≈ half the time; in one lab test extra steps barely changed an Anima picture." The licence shows as the existing Non-commercial chip only when the recipe records it. Reverse: say which sentence should be visible again.
- [ ] **Prompt Lab handoff names the recipe it fills; matching recipes are chips** (#1728, PR #1739). Button "Apply to <recipe>"; chips switch recipe and submit nothing; the compiler/executor sentences are gone. Reverse: restore the old note.
- [ ] **Library skip link "Skip to Review next"** (#1746, PR #1749). Second tab stop from a fresh load, shown only while the Library is open and Review next is enabled. Reverse: remove the link.
- [ ] **Blank-picture wording** (#1704, research session's #1715 shipped; this builder's softer wording in closed #1723 was not adopted). Reverse/adjust on #1704 if the merged wording reads too strong for deliberately flat assets.

## 2026-10-19 pass 2 (Brief K)

- [ ] **Full editor readiness lives in "Readiness & run details"** (ux-lead-2 decision). Removed the recipe-header Review readiness button; the dock offers "What’s missing?" only while blocked. Ready shows the readiness line and time, and lost focus returns to that line when the button disappears. The ONE NEXT ACTION guidance is unchanged. Reverse: restore the two buttons.

## 2026-10-19 pass 2 (ux-lead-2): Make says LoRA, not adapter

- [ ] **Every visible "adapter" in Make now reads "LoRA"** (the heading line, the LoRA group in Model, LoRAs and settings, All LoRAs ×, Style strength's hint, Compare one setting's "LoRA strength", What this look uses, the add-by-name messages). The fold was already "Model, LoRAs and settings" and the owner says LoRA; one page said both. Tune's Steps choice "Finer · N" is now "Fine · N", the Quality word. The Full editor keeps "adapters" for now. Reverse: the strings in `app/static/make.js`.

## 2026-10-19 pass 2 (Brief I)

- **Empty comparison desk:** replaced the right-panel dead end with the decided "No plans yet" explanation, a **Plan a comparison** button that clicks the existing `#newExperiment`, and **Compare looks in Make** linking to `/#make`. Applies when no plan is selected and the filtered list is empty; visible plans retain today's no-selection guidance. Reverse: restore the original `#productionDetail` placeholder in `index.html`, remove the empty/no-selection render branch and button dispatch in `production.js`, and remove the matching assertions in `production_clarity_frontend.cjs`.
- **Status filter:** shortened "In progress or needs attention (older folded)" to **Active**; retained the decided explanation in `#planSummary` alongside existing counts. Reverse: restore the old option label and the prior summary assignment, then remove the corresponding assertions.
- **Direct Review desk:** changed **Not opened** to **No comparison open** and linked **Compare & review** to `/#production` in the guidance. The no-project JS path preserves the authored linked sentence. Reverse: restore the old badge/loading text in `review.html` and the original `message(...)` call in `review.js`, then remove the matching assertions.
- **Verified:** syntax checks for both touched app JS files and the touched CJS test; both production frontend tests; review browser smoke (0 generation calls); use cases (25/25, 0 submissions, 0 page errors); frontend handoffs (19/19); repository validator. An additional Chromium probe at 1440px verified the empty-state button opens the existing planner and the direct Review desk link returns to Compare & review (0 POSTs). Browser checks used inert fixtures on isolated ports. The smoke runner needed repository-root `PYTHONPATH`; validation needed a process-local Git safe-directory override for the sandbox identity.
- **NOT verified:** full unit-suite completion: the additional run encountered sandbox Git ownership errors and an untriaged failure marker, and was stopped after the requested proving checks passed. Its incomplete log remains at `.runtime/brief-i-20261019-unittest.log`; no baseline or full-suite green is claimed. Live Studios, real generation, creative acceptance or licensing were not tested. `make.js` and `make.css` remain untouched; no commit. Existing `HUMAN_TODO.md` decisions remain open and unchanged. Broader design-detector notices concern incumbent styling/copy outside this brief and were skipped to preserve scope.

## 2026-10-19 pass 2 (Brief L): Recent runs cards clamp the prompt

- [ ] **Recent runs show two lines of submitted prompt, with Show prompt / Hide prompt to expand it; unavailable Vary reasons also clamp to two lines.** Full text stays in each title; Vary stays disabled and its shared wording is unchanged. Decision: ux-lead-2, pass 2. Reverse: drop the `run-prompt` / `run-why` classes and prompt toggle from `app.js` / `studio-workbench.js`, and remove their clamp rules from `workshop.css`.

## 2026-10-19 pass 2 (Brief J): one review vocabulary

- [ ] Review actions use Keep / Needs work / Not this with K / W / X; saved selections and the Library filter say Kept. Stored review values stay unchanged, including the Review desk's keep value. Reverse: the label maps.

## 2026-10-19 pass 2 (Brief H)

- [ ] **Failed look thumbnails become the blank decorative .look-thumb tile** in Models & setup, replacing broken-image icons for local-only examples. Reverse: remove the capture-phase error listener on #modelLooks in app/static/app.js.
- [ ] **File groups read "On disk, not verified" and "On disk, verified"**, with the hint "Present on disk; its pinned SHA-256 is not confirmed. Verify reads the file and compares it; nothing changes on disk." Button labels stay unchanged. Reverse: restore the group names "Needs a check" and "Installed" and the previous hint in renderCuratedModels() in app/static/app.js.

## 2026-10-19 pass 2 (ux-lead-2): import a picture inside Make

- [ ] **Make's picture pickers (all six picture goals, and the pose slot) have "Import a picture…"**: one file (PNG, JPEG or WebP, up to 20 MiB) goes through the library's own import and becomes the chosen picture; Make is never left. The old "Import a picture first" link to the Library is gone, and the empty grid says "No pictures yet. Import one, or make one first." Reverse: the `data-make-import` button in `pictureFinder()` and `importPicture()` in `app/static/make.js`.

## 2026-10-19 pass 2 (ux-lead-2): one review vocabulary (decision; Make part here, the rest in Brief J)

- [ ] **Review words across the Studio: Keep / Needs work / Not this, keys K / W / X; the library filter says "Kept"; stored values are unchanged** (selected / needs_work / rejected). Before, Make said Keep / Not this, the Full editor Keep / Needs work / Reject, the Library Keeper(s) / Rejected, and the Review desk "Keep for consideration". Make keeps its two buttons (no Needs work button: #1558 cut card buttons) and gains K and X on a focused picture; its Keep message says "Kept pictures are in the library under Kept." Reverse: the keydown listener before the radio-group one and the `aria-keyshortcuts` in `marks()` in `app/static/make.js`; the label maps named in Brief J.

## 2026-10-19 pass 2 (ux-lead-2): honest time estimates in Make

- [ ] **When nothing comparable has run on this PC, Make's estimate uses the look's lab median per picture** ("About 2 min for 4 pictures, ~31 s each. Median of two test pictures in the 16 Oct look lab on this PC.") instead of the server's generic guess worded as "from earlier runs on this PC" (a new install showed "About 4 min" beside a card saying ~31 s). With no lab number either, it says "a rough guess: nothing like it has run on this PC yet". Picture goals, Compare looks and Compare one setting say the same. Reverse: `rough`/`basis` and the `lab` branch in `estimate()` in `app/static/make.js`.

## 2026-10-19: Workflow builder first screen

- [ ] Workflow builder: storage and file tools folded (All tools, Saved workflows). Reverse: remove the two details wrappers in workflow-studio.html and the fold-open lines in workflow-projects.js.

## 2026-10-19 (Brief G): recipe picker

- [ ] Recipe picker descriptions clamp to one line (full text on hover and for screen readers). Reverse: the clamp rule.

## 2026-10-19 overnight (ux-lead): Make robustness

- [ ] **The chosen look carries a "✓ Chosen" badge** on its card, beside the accent border (colour alone did not say which look was chosen). Reverse: delete the `.make-look.active::after` rule at the end of `app/static/make.css`.
- [ ] **A second press of Keep / Not this, Resume / Stop tracking, Save character or Put away / Restore is ignored while the first save is in flight** (Muse lens). Reverse: drop the `once(...)` wrappers in `app/static/make.js`.

## 2026-10-19 overnight (ux-lead): look cards and sidebar

- [ ] **Each look card names its model and LoRA count** ("Anima model · 1 LoRA"), on the gallery and on the chosen-look strip. Reverse: drop `recipeLine()` in `app/static/make.js`.
- [ ] **Sidebar icons are glyphs, not numerals** (Library ▦, Full editor ⚙, Compare & review ⇄, Overview ⌂; "03" beside Library read as a count, audit v3 N9). Reverse: the icon fields in `links` in `app/static/studio-shell.js`.

## 2026-10-19 overnight (ux-lead): LoRA list in Tune

- [ ] **Tune shows every installed LoRA that fits as a card with Add** (role, made for this model or not, trigger word, starting strength and range). Other families fold under "may not suit"; typing filters. Reverse: in `renderTune()` in `app/static/make.js`, render `#makeLoraChoices` empty again and drop `loraCards()`.
- [ ] **An added LoRA whose recorded default is 0 starts at 1, kept in its range** (the full editor already did this; Make added it at 0, which did nothing). Reverse: `startOf()` back to `default??1`.

## 2026-10-19 overnight (ux-lead): run-card next steps

- [ ] **Make run cards show Change one thing, New pose and Restyle beside Vary and the fixes** (were under More; "Put in a new pose" is now "New pose", the Library dialog's word). More keeps Open full size, Other fixes, Animate and Make it 3D. Reverse: move the three `from(...)` calls in `actions()` in `app/static/make.js` back into the More `<details>`.

## 2026-10-19 overnight (ux-lead, goal-first rework; design in docs/ux-qa/GOAL-FIRST-REWORK-2026-10-19.md)

- [ ] **Make shows the look's model and LoRAs while Tune is shut.** The Tune line reads "As made: Anima · anima-base-v1.0 · pearly_petiflow2 1.00 · 25 steps" (the model file is named when a family has two) instead of "Model, adapters, steps, seed"; a tuned look still reads "Tuned: ...". Reverse: `asMade()` in `app/static/make.js` back to the fixed text.
- [ ] **Make's composer uses the full width until the first picture exists.** "Your pictures" moves beside the words only once there is a run card; before that it sits below. Reverse: drop `&&state.runs.length>0` in `layout()` in `app/static/make.js`.

## 2026-10-19 overnight (ux-lead): wording

- [ ] **A LoRA whose file is fixed in the recipe's graph reads "the recipe’s own LoRA"**, not "built-in adapter" (audit v3 N13), in the As made line, Tune and What this look uses. Reverse: the three strings in `app/static/make.js`.

## 2026-10-19 overnight (ux-lead): Quality choice

- [ ] **"Draft first" (a tick) became Quality: Draft / As made / Fine** (radio group beside Generate; the same step counts as Tune's Steps; the estimate follows). Same looks as before (10+ steps or slow). No finishing pass runs automatically: gpu-lab's 19 Oct advice is "nothing runs automatically", so Fix face and Upscale stay one press each on the result. Reverse: `draftMarkup()` in `app/static/make.js` back to the checkbox.

## 2026-10-19 overnight (ux-lead): Models & setup to Make

- [ ] **Models & setup → What you can make: each ready look in a Make goal has "Use in Make"**, which opens Make with that goal and look chosen and says "<look> is chosen. Describe your picture, then press Generate." Nothing is sent. Reverse: drop the button in `modelLooksMarkup()` (`app/static/app.js`) and the `#modelLooks [data-make-use-look]` listener in `app/static/make.js`.

## 2026-10-19 overnight (ux-lead): name the fold for what is in it

- [ ] **"Tune this look" is now "Model, LoRAs and settings"** (Make's fold, the Ctrl+K hints, START-HERE, the anime guide, README): someone looking for "model" or "LoRA" finds it by its name. Code keeps the word "tune" internally. Reverse: the `<summary>` text in `renderComposer()` and the three finder strings in `app/static/studio-shell.js`.

## 2026-10-19 overnight (ux-lead): proposal, not done

- [ ] **Proposal: fold the Workflow builder's storage and file rows.** It opens with Saved workflows (6 buttons, 2 selects), revision history (2 buttons, 1 select) and a toolbar of 11 buttons before any node or step is visible (1,201 words on the page at 1440x900). Proposal: Saved workflows and revision history in one shut fold "Saved workflows and history", the file buttons (Import recipe graph, Open JSON, Export…) in a "Files" menu, so the first screen is "Start from a recipe" plus the Nodes/Steps view. Decided by the coordinator under the review mandate and built as brief E (#1560); reverse there.

## 2026-10-19 overnight (ux-lead): Anima turbo draft

- [ ] **On Anima looks, Quality is Draft (turbo LoRA, 8 steps, cfg 1, euler/simple) or As made; no Fine.** From gpu-lab's round 7 (agent verdicts): turbo at 8 steps was a near-tie at about 13 s, and 20/30/40 steps looked alike. The turbo LoRA goes in a free slot; the look's own LoRAs stay. Applies wherever the knowledge base says the turbo file fits and the recipe binds steps and cfg. Reverse: delete `TURBO`/`turboFits` and the `if(turbo)` branch of `draftMarkup()` in `app/static/make.js`.

## 2026-10-19 overnight (ux-lead): one picture's next steps at a time

- [ ] **On a Make run card, one picture shows its next steps** (Make this my character, Vary, Fix, Upscale, Change one thing, New pose, Restyle, More); the others show Keep, Not this and **Next steps…**, which moves the steps to that picture. The first saved picture starts selected. A 4-picture card went from 62 visible buttons to 29. Reverse: in `app/static/make.js` drop the Next steps… button and the `.make-next` wrapper from `actions()`, `selectedOf()`, the `make-selected` class on figures, the `[data-make-select]` click branch and `state.selected`; then delete the `.make-next…` rules at the end of `app/static/make.css`.

## 2026-10-19 overnight (ux-lead): Refine 1.5×

- [ ] **Anime pictures get a one-press "Refine 1.5×"** (anime-refine at its own denoise 0.22) between the fixes and Upscale, on result cards and in Fix or upscale. Evidence: gpu-lab #1563, one Pearly picture (kept the face, added eye and lash detail) and one WAI picture (kept the picture); 0.35 drifted the eyes. Reverse: remove `refine` from `POLISH` in `app/static/make.js` and `app/static/continuation-core.js`.
- [ ] **Accepted trade-off from #1554:** a chosen picture whose thumbnail is genuinely broken shows the browser's broken image, not the blank mark (the fallback is for look pictures only, so a slow thumbnail never removes yours).

## 2026-10-19 overnight (ux-lead): Anima merges and their LoRAs

- [ ] **One Obsession Anima v2.0 and Pearly Anima Mix v1.0 count as Anima for LoRA fit** (`presets/settings-kb.json` family_aliases; the catalog records both as Anima-family merges). Before, every Anima LoRA on those looks said "may not suit". JANIMA LoRAs still say it. The full editor's guidance (bundle-core.js) reads the same aliases, so it now shows Anima guidance for them. Reverse: drop the two alias lines.

## 2026-10-19 overnight (ux-lead): picture pickers

- [ ] **Character in a new pose: the pose grid leaves out the chosen character picture**; when it was your only picture it says "The character is your only picture. Import a pose picture in the library, or choose Draw the pose." Imported pictures no longer show their file name twice on picker cards. Reverse: `others` in `renderGrid()` and the `pictureMeta()` condition in `app/static/make.js`.

## 2026-10-19 overnight (ux-lead): Anime character order from round 7

- [ ] **Anime character now starts with One Obsession, then Pearly mix, then Petiflow**, and the two mixes carry "Tested well" (12 of 12 each, 3 scenes x 4 seeds of adult characters, round 7, `docs/looks/LOOK-LAB-2026-10-19.md`). Petiflow (Anima base) moves to third because Anima-base close-up faces read youthful in that lab. Agent verdicts, not art acceptance. Reverse: the `character` looks order and the two TESTED entries in `app/static/make.js` and `app/static/studio-shell.js`.

## 2026-10-17 session (agent judgment calls)

- [ ] **#1524 saved pictures from partial runs may be varied and polished.** Agent judgment: a saved asset is usable even when other pictures in its run were not recovered. Queued, running, uncertain and failed runs remain refused; source identity and bytes are still checked when pressed. Synthetic status contracts cover both paths. Reverse by removing `partial` from the two source-status allow-lists in `app/static/studio-workbench.js`.
- [ ] **Phone run dock, #1495 / #1515:** below 600 px, the batch size and the run tools fold into a "Run tools" panel. The
  status, Cancel and the outcome stay visible. The readiness line folds away when Generate is enabled. While you type,
  the dock may take up to 120 px, and Review checks stay visible (the rule that hid them was removed).
  Reverse: in `app/static/workshop.js` `phoneDock()`, move items back out of `#workshopRunTools`.
- [ ] **Compare one setting, #1496 / #1518:** this is a client-side group of ordinary Make runs. It does not use the
  budgeted, blind plan comparison: the values stay visible, and Keep and Make this my character work on every
  picture. Use Plan comparison for blind comparisons. Reverse: route the sweep through `app/production.py` plans.
- [ ] **One action at a time across Create and Make, #1520:** while Generate, a plan, a Polish or a Vary is being sent,
  every other send waits. That includes Polish or Vary on a *different* picture, about a second each. Create's unsent
  draft state (a typed pose position, an upload in progress) blocks only Create, never Make or the library. Vary and
  Polish also refuse a source whose run has not completed. Reverse: drop `polishBusy` and `makeVaryBusy` from
  `sendBusy()` in `studio-workbench.js`.
- [ ] **Character with a put-away or broken look, #1509 / #1521:** the character stays usable. In Restyle, the
  note shows and Make falls back to its first usable look. Assumption: that first look is "the goal's default". Polish ideas are in #1522.
- [ ] **Character from any finished picture, plus a third pose option, #1508:** this follows your "Keep, allow any
  picture" and "Keep, show depth too" answers. "Make this my character…" appears on any completed picture, and the
  depth route is a clearly labelled third option in Make.

## 2026-10-16 overnight session

### Owner review, 16 October 2026 evening (walkthrough in the next session)

The owner answered these in the session's question picker; their chosen option is quoted.

- #1 Make as home: "Keep". #2 the "Tested well" badge rule: "Keep rule". #7 durable submission saves: "Keep".
  #9 Fix face + Fix hands merged: "Keep". #6 lab pictures behind "Show all pictures": "Keep".
- #3 Copy Pose default: "Keep, show depth too" (also offer the depth route in Make as a third, clearly labelled
  option). Follow-up being built.
- #4 Character cards: "Keep, allow any picture" (offer "Make this my character…" on any finished picture, not only
  kept ones). Follow-up being built.
- #8 unoffered sampler: "Auto-fix instead" (built in #1506: swap to the recipe's default and say so; #1521 does the
  same after a Tune model switch). #10 Petiflow Tune strengths: "Use adapter defaults" (built in #1514). #5 is part of
  #1, kept.
- Six-card cap on Your pictures: "Keep running ones" (running cards stay past six, #1514). Compare when you leave Make:
  "Stop on navigate" (#1514). Every other walkthrough group: "Keep all three".

### Review these first (biggest effect on how the Studio feels)

1. **Make is the home and does the whole anime flow** (waves 1-7, #1427-#1486): goal → look → describe → Tune →
   Generate in 6 clicks + 2 typed, with Generate in view for a single look (Compare's composer is scrolled into view
   since wave 7); the third audit (#1484) found 17 of the first audit's 27 problems fixed and 10 partly, none regressed. Look at it in the browser before anything else.
2. **Looks ordered and badged by the lab** (#1447, #1494): Petiflow first for anime characters; since lab round 2,
   "Tested well" only where the lab kept ≥3/4 or 2/2 (the game icon lost its badge after round 5).
3. **Character in a new pose defaults to Copy Pose** (#1482): measured 3/3 per Anima pair; depth and plain Klein 9B are
   hidden from Make.
4. **Character cards** (#1466, #1472): "Make this my character…", "Your characters", Line-up.
5. **The old Overview is retired** (#1487): `#home` opens Make.
6. **Lab pictures no longer flood your pickers** (#1486): agent-run pictures behind "Show all pictures" (tested on
   fixtures, not yet against the live library of ~1,500 pictures).
7. **Durable submission saves** (#1477): the marker and prompt receipt are fsynced (~25-40 ms per image).
8. **A sampler/scheduler a recipe does not offer is refused at save** (#1456); stored ones show as unusable.
9. **Fix face and Fix hands merge into one button** where they run the same WAI repaint (#1494), with a warning.
10. **Petiflow Tune starting strengths from the lab** (#1482): Xilmo/Ke-ta 0.35, NEWANIMASTYLE 0.5.

### Plan and orchestration (session eb59d5)

- Lanes: **UX** (journey audit by a Sonnet 5.5 high tester, then a rework wave implemented by Opus 5.5 medium and the
  driver), **bugs** (GPT-6.1 Sol medium, at most two at a time, each in its own worktree; the driver commits), **lab**
  (one agent owns the GPU queue: qualify and improve the shipped looks, learn model/LoRA/pose combinations, write the
  findings into agent and user docs), **Muse swarms** (review, bug-hunt, accessibility and test-gap lenses on every
  merged wave), **Haiku 5.5** for mechanical chores. Every PR gets one fresh-context review; merges go through
  `estate_merge.py` at the exact reviewed head.
- GPU: one generation at a time, owned by the lab lane; the UX audit never submits jobs.

### Decisions

- [ ] **#1405 repeat trash/restore is a no-op** (not a 409): re-trashing keeps the original `trashed_at` and burns no
  revision; a stale revision still conflicts. Reason: idempotent retries from agents and API clients should not fail.
  Reverse: make the repeat raise a 409 in `app/workspace.py` `update()`.
- [ ] **#1423 a non-dict job output is refused before the copy** (as well as a missing index), with a WorkspaceError.
  Reverse: narrow the check in `AssetWorkspace.register()` to the index only.
- [ ] **Merged #1175 (Ming-Image research docs) without the owner review its body asked for.** A fresh Muse review
  found nothing that authorizes an install or a promotion; the docs stay dated research. Reverse: revert the merge commit.
- [ ] **Make pictures count as yours** (#1421): run labels starting `Make · ` no longer mark an asset as an agent run, so
  Make output shows in Mine, Keepers and the Overview numbers. Reverse: drop the prefix exemption in `assetIsAgentRun`.
- [ ] **UX audit priorities** (docs/ux-qa/JOURNEY-AUDIT-2026-10-16.md): the agent ranked 27 problems and proposed a
  target layout (Make as home with a Customize drawer, picture goals inline, Pictures = library + runs, Looks & models
  browsed by goal, Advanced folded). Tonight's wave builds from the top of that list. Say if the direction is wrong.
- [ ] **#1403 workshop field borders**: a dedicated field-border token per skin, at least 3:1 against field and panel.
  Look at the arcade and sakura skins once it lands. Reverse: revert the token.
- [ ] **#1402 pose canvas** keeps keyboard nudging and announces itself as a "pose editor" application, not a picture
  (instead of dropping keyboard support). Reverse: drop tabindex and keep the joint list as the keyboard path.
- [ ] **#1407 legacy parallax click path deleted**; if the recovery controller fails to mount, the button is disabled
  with "reload the page". Reverse: restore the legacy branch in app.js.
- [ ] **#1410** the pwsh launcher test timeout went from 20 s to 90 s, with one warm-up per class (it guards hangs, not speed).
- [ ] **Asset dialog keeps its confirm before "Same recipe, new seed"** (#1429): the press replaces the Full editor's
  setup, unsaved text included, so it still asks; declining now says so instead of doing nothing. Reverse: drop the
  `confirm()` in `asset-family.js` recall.
- [ ] **Models shows looks first and folds the file table** (#1426): "What you can make" (ready vs needs a download), a
  "Used by" line per file, a quiet Verify per card, and no bulk "Verify all" (the install lock would make it mostly fail).
- [ ] **Ctrl+Enter in a look's scene box prepares first** (#1226): the first press prepares the look, a second press
  generates, so it never runs with the Full editor's old words. Reverse: make Ctrl+Enter generate straight away.
- [ ] **The Full editor opens with an empty prompt** (#1433), and adult-content notes appear only on adult recipes.
  Ctrl+K and the mobile header now lead to Make. Reverse: restore the authored default prompt on first open.
- [ ] **Tune this look** (#1424) treats every SDXL checkpoint as one model type, so an Illustrious look can switch to
  Pony V6 (each choice is labelled with its family). LoRAs that settings-kb.json does not know (about 30 of 100
  installed) are not offered. Edit and re-run fixes the run's seed by default. Trigger words are auto-added only for
  LoRAs you add. "Good for / Not for" was not invented because looks carry no such data.
- [ ] **Looks Prepare refuses to half-apply** (#1434): if a saved LoRA, sampler or scheduler is no longer offered,
  Prepare stops, names it and restores the Full editor as it was.
- [ ] **Full editor LoRA slots** (#1437): picking a LoRA file resets its strength to the recommended value and adds
  its trigger once (start or end per the knowledge base); strength 0 counts as "removed" and takes the auto-added
  trigger back out. Make looks never inject triggers.
- [ ] **Recipe picker** (#1437): grouped by what it makes, one plain sentence per card, pictures only from committed
  recipe renders (15 of 92; adult-tagged recipes excluded), speed badges only where a run or the author states one,
  the "Untested" chip dropped as noise.
- [ ] **Large-job preparation journal rotates** (#1435) with tombstones for action receipts, instead of locking up
  after 32 requests.
- [ ] **A stale seamless plan no longer blocks loading a setup** (#1441): it is dropped with a message and the rest
  loads. Before, the whole setup was refused.
- [ ] **Picture goals stay in Make; Compare looks** (#1442): "Draw the pose" offers the editor's two built-in figures
  plus mirror (single-joint editing still needs the full editor). Compare runs each look as made (no Tune). Restyle's
  "Colours to keep" defaults to "keep them exactly as they are". The chosen picture stays chosen across picture goals.
- [ ] **The UX use-case suite cap rose from 24 to 26** (#1437): tonight added Make tune, compare looks and the Full
  editor adapter journeys. It runs in about a minute. Reverse: merge journeys and restore the cap.
- [ ] **Make orders looks by the lab's evidence** (#1447): a "Tested well" badge on four looks with two keep verdicts;
  painterly and Krea painting looks moved to "Painted illustration"; per-goal default shapes (character portrait,
  scene landscape, game square); "Fast general picture, you describe it all" renamed "Quick picture, any subject";
  an optional "Draft first" for slow looks, then "Make the final" at full steps with the same seed and words.
- [ ] **Library save/refresh race fixed in product code** (#1449): a background refresh that started before a save
  could overwrite the record with an older revision and cause a false "changed elsewhere" conflict on the next save.
- [ ] **Browser tests move to free ports** (#1450): a test-only allowed host instead of 8191, never a weaker product
  Host check.
- [ ] **Second UX audit after the wave** (docs/ux-qa/JOURNEY-AUDIT-2026-10-16-v2.md): of the first audit's 27 problems,
  about 16 fixed, 8 partly, 3 not; nothing regressed. The flagship (anime look, chosen model and LoRA, tweak) is
  4 clicks and 2 typed inside Make, down from 6 clicks and 3 typed in the Full editor. Remaining: status and Generate
  position, two strength controls that disagree, LoRA list without family grouping (Make wave 4 in progress).
- [ ] **"Tested well" badge rule** (#1447 after lab round 2): kept in at least 3 of 4 test pictures, or 2 of 2 where
  only two were made: Petiflow (4/4), painterly artist tags, Night Shift (3/4) and five Krea looks. AniFox lost its
  badge (0 of 2 new seeds) and moved below Petiflow and One Obsession. Lab best per goal: Petiflow (anime character,
  ~24 s), Night Shift (fast scene), Krea Watercolor (airy scene, ~6 min), Inkwork / Oil (painting), Lenovo (photo);
  no game-item look qualified.

- [ ] **Ctrl+K finds looks by model, family and recipe words** (#1454); "lora", "adapter" or "tune" offers *Tune a look*;
  a model name with no look leads to Models & setup (declined narrowing that: every model file lives there). The Full
  editor heading "Follow the idea." became "Full editor — every setting for one recipe"; "saved look" became "look".
  Reverse: revert #1454.
- [ ] **Full editor triggers match whole words** (#1456): `pixel art` is no longer "present" in `pixel artwork`; removal
  is case-insensitive and keeps ownership until it really removes; strengths clamp to the knowledge-base range.
  **A look whose sampler/scheduler its recipe does not offer is now refused at save** and listed as unusable with the
  reason (it already failed every Generate). Reverse: restore `not choices or` in `app/looks.py` `control_problem`.
- [ ] **User guide for the flagship journey** (#1455, docs/guides/MAKE-A-HIGH-END-ANIME-PICTURE.md): written from the
  code and lab evidence, not clicked through. It includes a licences section (Anima non-commercial, NoobAI excludes
  commercial use) — record-only, not clearance. Its writer's 11 UX findings fed Make wave 5.
- [ ] **Lab round 3 queued** (poses through "Character in a new pose", LoRA pairings on Petiflow, game-item recipes):
  findings will land in docs/looks/LOOK-LAB-2026-10-16.md; settings-kb.json changes only as proposals.
- [ ] **Make wave 5** (#1462): an uncertain or partial run card offers *Resume observation* and *Stop tracking…* (reason
  required, same routes and conditions as the Full editor; nothing is resent). Restored runs survive a failed first
  read ("Lost contact", checked again with back-off; only a 404 drops one). Picture goals snapshot the pose, style look
  and clip at the press (a real race: a mid-flight pick sent the wrong picture).
- [ ] **Speed labels from measurements** (#1462, #1448): this PC's finished runs of the look as made, else the lab
  median, else "Speed not measured yet". Fast < 45 s, Medium < 3 min, Slow otherwise. Night Shift now reads
  "Medium · ~163 s". Reverse in `speed()`.
- [ ] **"Stay with <look>"** replaces "Keep <look>" in the look gallery (and "Keep <picture>" in the picture grid), so
  "Keep" means only "keep this picture". Reverse: two strings in make.js.
- [ ] **Draft first** offered when a look has 10+ steps or is Slow (Night Shift has none: its time is encoding).
- [ ] **"Best for" lines** on 9 lab-tested looks live in make.js (the looks schema refuses unknown fields); a
  **non-commercial** tag shows only where a recipe's `commercial_note` records it (Petiflow's records nothing, so no tag).
- [ ] **Fix buttons that cannot run stay visible, disabled, with the reason**; Make card/choice borders 3.2:1.
- [ ] **Resume keeps a failed receipt failed** (#1460): after a ComfyUI restart, Resume used to turn a known execution
  failure into "outcome unknown". (A reported "wedged mid-batch" case, #1458, was a false positive: app/mixed_batch.py already offers it a recovery.)
- [ ] **Character cards v1 in progress** (#1205): "Make this my character…" on any finished picture saved in the library; pickers show "Your
  characters" first and fill who/clothes. Canon = one chosen picture, regardless of review (owner, 16 Oct: "Keep, allow any picture").
- [ ] **Character cards v1** (#1466): all finished pictures with an asset id offer "Make this my character…" (owner, 16 Oct); the form prefills from a
  new-pose run's who/clothes answers (else the scene) and a look run's look becomes the preferred look; a canon
  picture shows "Canon of <name>"; "Your characters" shows only in Change, Fix or upscale, Restyle and New pose, only
  while picking; choosing one overwrites who/clothes and clears the other pose answers (as picking any picture does);
  avoid words are stored but not yet shown. Remaining for #1205: Line-up view, localStorage migration, card as
  reference/Vary source, edit/put away from the UI. Reverse each in make.js (`characterMarkup`, `chooseCharacter`).
- [ ] **Library a11y** (#1463): decorative glyphs hidden from screen readers, the audio player is named, the
  attach-source scroll respects reduced motion. Two audit findings were declined as not real (status was already a
  live region; there is no per-field validation to associate).
- [ ] **Library and model-inventory hardening** (#1465): collection no-ops burn no revision, blank tags are refused, a
  missing output file is marked on the job instead of silently skipped, one malformed model pin no longer blanks the
  whole Models inventory (that row shows "invalid pin").
- [ ] **Vary asks before replacing your setup** (#1471): only when the Full editor holds your own positive or negative
  wording (different from the recipe default) or a staged picture; otherwise it prepares at once. Declining changes
  nothing. A loaded setup counts as your work (it asks). Reverse: drop the `window.confirm` guard in `prepareVary`.
- [ ] **Models & setup: an unknown adapter is never Ready once an inventory is reported** (#1468); before the disk
  inventory loads, an adapter the curated library does not list is "unknown", not "needs a download" (otherwise 12
  looks falsely asked for downloads). Failed recipe inspections retry after two minutes.
- [ ] **Full editor Vary block survives "Put the source back"** (#1467): three other draft "bugs" from a Muse hunt
  were checked and found not real (cross-tab autosave already pauses; the server refuses a stale graph; a failed
  availability check keeps lineage on purpose).
- [ ] **Looks tests** (#1469) pin eight behaviours of app/looks.py; no product bug was found.
- [ ] **Managing characters** (#1472): Edit and Put away under each character (no confirm on put away: it is
  reversible; "Put away (n)" restores); a stale edit is dropped on a 409 and the card reloads. **Line-up** shows the
  canon then up to 24 kept descendants, newest first (walks lineage through the loaded library; the family route
  only returns direct children). A one-time, dismissible note offers old Combine answers as a character. Avoid words
  join the negative only where the request already has one (no Make picture goal has one today, so no live effect yet).
- [ ] **Blind comparisons hide recipes and the plan file until Reveal** (#1475): each candidate's Recipe download and
  the "Full plan" link are hidden while blind (the plan file names which variant is which); the plan-level axis stays
  visible on purpose. Double Keeper presses say "Still saving…"; overlapping plan actions say so. Reverse: drop the
  `blindComparison` checks around the recipe/plan links in production.js.
- [ ] **Issue hygiene**: a read-only sweep closed 5 open issues that were already done on main (#387, #401, #1202,
  #1206, #805) and closed #1358 (done by #1363); #1458 was a false positive. #639/#640/#1270/#825 are left for you
  (one unconfirmed bullet each, or "not reproduced").
- [ ] **Submission marker and prompt receipt are now fsynced** (#1477, my call on #1459 option a): ~25-40 ms per
  image; a failed durable marker sends nothing; a failed receipt save leaves the job uncertain and never resubmits.
  Two independent reviews found no defect. Records written later in a run are still not durable (#1480).
- [ ] **Lab round 3** (#1481): Copy Pose and Replace character each kept 2/2 on Anima sources; plain Klein 9B and the
  depth route lost identity; Petiflow + extra style LoRAs was neutral at low strength and harmful at defaults; no
  game-item recipe qualified. Make wave 6 (in progress) defaults "Character in a new pose" to Copy Pose and shows the
  lab's LoRA notes in Tune. Lab round 4 queued: Copy Pose over 3 seeds, WAI/Z-Image sources, game items on other
  models, Petiflow beyond close-ups.
- [ ] **Live Studio restarted** at 13:52 on main d2973fa0 (no Studio work active) so tonight's Python changes load
  (character routes, resume fix, durable saves, workspace/model-library hardening).
- [ ] **Make wave 6: pose routes from the lab** (#1482): "Character in a new pose" from a picture now asks "What to
  keep": *Keep my character as it is* (Copy Pose, default), *Put my character into this picture's scene* (Replace
  character), or *Follow the pose picture’s outline (depth)* (owner, 16 Oct: "Keep, show depth too"). Depth carries the
  round-3 identity warning and is never an automatic fallback; plain Klein 9B stays hidden. A missing Copy Pose falls
  back to Klein 4B with the reason. The drawn figure warns that hands and gaze follow words weakly. Tune starts Xilmo
  and Ke-ta at 0.35 and NEWANIMASTYLE at 0.5 *only on Petiflow's own model*, with the lab note; Kieed shows a warning.
  Reverse: `POSE_ROUTE`/`POSE_OFF`/`LAB` in make.js.
- [ ] **Third UX audit** (#1484): of the first audit's 27 problems, 17 fixed, 10 partly, none regressed; the
  flagship takes 6 clicks + 2 typed, all in Make. New top problems (lab pictures flooding the pickers, adapter search
  needing the exact file name, Library tweaks still ending in the Full editor) are Make wave 7, in progress.
- [ ] **Every sampler must carry the source's LoRAs** (#1483): a Vary route with a second sampler outside the adapter
  branch is refused (none ship today).
- [ ] **The old Overview is retired** (#1487): `#home` and `#overview` open Make; the Overview's Ctrl+K entry and its
  smoke checks are gone. Ctrl+K also lists installed adapters ("Use <adapter> in Tune"). The Full editor eyebrow reads
  "FULL EDITOR"; on phones its run dock no longer sticks over a quarter of the screen. Reverse: drop the `home`/`overview`
  mapping in `studio-core.js` `normalizeView`.
- [ ] **Lab round 4** (#1488): Copy Pose 3/3 on each Anima pair; Z-Image sources also work with Copy Pose and Replace,
  WAI needs hand repair; Petiflow holds at medium (2/2) and full body (1/2). Host commit peaked at 94.2% on a heavy job.
- [ ] **First tested game-item look** (#1489): "Painted game icon" (Z-Image quick, 1024², 8 steps, no LoRA) is first in
  Game item or icon with a "2 of 2" badge — one seed per object, near-white (not transparent) background. Krea's
  watercolour route also qualified but takes ~8 min, so it was not shipped. Reverse: remove the look id from the game goal.
- [ ] **Issue hygiene**: #1226 closed (every item was already on main); #1180 item 1 confirmed done earlier.
- [ ] **Make wave 7** (#1486): picture pickers show *your* pictures first ("Show all pictures (N more from agent
  runs)" brings the lab's back); typing part of an adapter name works and Enter adds it (several matches → buttons);
  the Library dialog leads with "In Make: Change it / Fix or upscale / Restyle / New pose" (Full editor routes kept as
  a second row; "Same recipe, new seed" still asks first); choosing a second look in Compare scrolls to the scene box;
  picture cards show look, time ago and seed; an empty "Your pictures" fills from the library's newest Make runs;
  picture-goal runs remember their route for "Edit and re-run"; Models & setup reserves space and folds unused missing
  files under "Optional" (only after every file check succeeded). Skipped: comparing models/strengths/steps.
- [ ] **Phone Full editor run dock kept fixed** (#1487): making it static pushed Generate off screen; audit #26 stays
  "partly" until a compact phone dock is designed.
- [ ] **Review hygiene**: a sweep found 20 Codex review threads on tonight's merged PRs that nobody had answered (my
  merge script checked CI only). Six were already fixed or out of date and got replies; the real ones are in one
  follow-up PR; the merge script now holds a PR while a bot thread is unanswered.
- [ ] **Codex review follow-ups** (#1491): Compare runs now get Resume/Stop tracking; Compare outputs offer "Make this
  my character…"; a failed characters load keeps the list and says so; Line-up survives a put-away canon with a live
  copy; an unreadable run record has no Recipe button; a malformed model pin offers no copy-path actions; the
  Skip-to-workspace focus ring stays on screen; three doc corrections.
- [ ] **GPU admission** (#1490): a VRAM counter above the card (+128 MiB) now reads as unknown (admission waits)
  instead of being subtracted as if measured.
- [ ] **Lab round 5** (#1492): on Anima looks Make's Fix face and Fix hands are one WAI repaint that harmed Petiflow's
  face finish (neutral elsewhere); Upscale 2× smooths fine texture; Restyle keeps identity recognisably (watercolour
  transferred better than ink). The new game-icon look drew one item 6/6 but kept only 1/6 strictly (shape drift,
  added frames). The agent rule now treats ESRGAN upscales as heavy (admitted only below 60% host commit).
- [ ] **Lab round 6, game-icon wording** (#1498): object-first wording ("{scene}, the object's own outline is the whole icon shape, ...") drew a round shield and an unframed crystal in 4 of 4 pictures where the shipped wording drew a heraldic shield and a rounded-square tile; "no frame, no border, no badge" did not remove the tile; the iron key stayed unsolved (flat or line-art, two teeth). Nothing shipped, the badge stays off. Look at `experiments/curated/lab-round6-20261016/contact-sheet.jpg` and say whether the C row's flat outlined style is acceptable for icons.
- [ ] **Make shows what the lab measured** (#1494): the game-icon look lost its "Tested well" badge (still first in
  Game items, Best-for "One item on white; check shape details"); where Fix face and Fix hands run the same recipe
  they become one "Fix face and hands" button with "Repaints with a WAI model and can change this look's face finish —
  keep the original and compare"; Upscale says "Smooths fine texture; upscale the version you chose."
- [ ] **User guide updated with rounds 3-5** (#1493): pose routes, Petiflow adapter strengths and framing, finishing
  steps, game icons.
