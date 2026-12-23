# Current state — 23 December 2026

## 2026-12-23 — A 3D figure from a character sheet, and a scar trial

- **Sheet to figure.** Make → Picture to 3D builds a GLB from a front, side and back sheet with `scripts/sheet_figure.py`: outline
  from the front, depth from the side, the three views projected back as the texture. No model files, no graphics card. One
  invented character (a lighthouse keeper) went from words to a sheet to a 99,120-triangle, 3.8 MB figure, 6.3 s after the press on a
  busy PC. It imported and rendered in Blender 5.4 and Godot 4.7.2, inspected by an agent only. Limits: hands are lumps, a second
  ear shows beside the face from some angles, no rig, and one drawn side is used for both.
- **Models on another drive count as present.** Twenty-four model files (147 GB, TRELLIS.2 and Hunyuan among them) were moved to
  `H:/ComfyUI-models` on 3 December 2026. ComfyUI reads them there through `extra_model_paths.yaml`; the Studio looked only in `ComfyUI/models`
  and called them missing, and an earlier entry of this file wrongly said they were gone. The Studio now reads the same list
  (`app/extra_model_paths.py`): all 24 are listed with their path, and Install refuses to fetch a second copy.
- **One picture to 3D, run once with that lighthouse keeper.** Pressed in Make at 390 px on the RX 9070 XT, primary ComfyUI, nothing
  downloaded: job `31712a01-cfec-4604-84be-e52496ba5d99`, prompt `2337ca78-12f5-48fa-9138-6d908836a129`, 240 s (the page said about 49 s),
  947,169 triangles, 28 MB, no display driver reset. It imported and rendered in Blender 5.4. Seen by an agent only: hands, boots and coat have real
  shape, well beyond the figure built from the sheet, but the colours are streaked and speckled and small holes show. Not tried in Godot.
- **A run stopped from outside says so.** ComfyUI's `lf_spill_guard` interrupted a run while another program shared the card, and
  the Studio called it an execution error. It now says the run was stopped from outside and can be sent again.
- **Scar trial.** Twelve pictures of one invented woman, six ways, scored blind by two agents that did not know the method (24
  looks per way). Counted right when mark, face and picture each scored 2 or 3 of 3: untouched 12, face crop edited in words with
  `flux-edit` and pasted back 22, marks removed and one line drawn by code 20, new picture with a face close-up as second reference 13,
  reference crop 9, the masked repair preset 5. The close-up prompts left out the eye colour, which cost that way points.
  Face boxes and eye points were set by hand.
- **Only the part I mark.** The best way of that trial is now a choice in Make → Change a picture: drag a box, say the change, and
  `app/part_edit.py` edits the box as a close-up and puts it back. Run for real four times on three of those pictures (RX 9070 XT,
  primary ComfyUI, isolated Studio, no driver reset): 88.6, 77.6 and 69.2 s through the API, and 87 s from the page at 390 px with a reload in
  the middle (job `648d3f69-96f3-4eb1-b73f-4a0b1d1bc9ab`, prompt `bfd28a72-ba26-4c34-b7d1-3176a0c6e99c`). Comparing pixels, nothing outside the box changed in the
  first three. Two marks became one each time, but its angle and length still differ from picture to picture. The page said "About 15 s".

## Earlier: 22 December 2026

## 2026-12-22 — One character across four scenes, a sheet button, and the library save fix

Forty-one pictures were made on the RX 9070 XT (driver 32.0.32031.5009) through an isolated Studio on 8291
and primary ComfyUI on 8188. All 41 completed; Windows logged no display driver reset (event 4101) that day.

- **Character consistency, agent-inspected only, no owner judgement.** A written description alone
  (One Obsession Anima v2.0, first try per scene) moved the silver streak to the other side and the scar
  between nose, cheek and eye. The same scenes from one portrait through `flux-edit` (FLUX.2 Klein 4B,
  6 steps) kept streak, eyes, coat and belt. The after pictures were picked from three final tries each,
  after five earlier tries per scene, with fuller wording and another model, so this is not a controlled
  comparison. The scar still changes length and shape, and one of the twelve final tries put it on the
  wrong side. `combine-klein-9b-copypose` with the before pictures as pose sources carried their
  misplaced streak or scar into the quay and cafe results.
- **Runs.** Portrait: canon-3 `7b6aff9f-9c72-4ebd-a60f-57ac94f5c605` (22.3 s, `OneObsession-Anima-v20-Baseline_00035_.png`). Before: before-quay `ae660f1e-5b20-4ae8-a3e5-45139526a145` (22.1 s, `OneObsession-Anima-v20-Baseline_00036_.png`); before-cafe `e0047907-36af-446e-ac06-6025e331d02c` (22.2 s, `OneObsession-Anima-v20-Baseline_00037_.png`); before-rain `0c9ee2c9-7c4f-4f6a-a26d-dbe347394448` (22.2 s, `OneObsession-Anima-v20-Baseline_00038_.png`); before-clock `7859ff20-9ecf-46d4-9235-cf7e76a7d8ca` (22.1 s, `OneObsession-Anima-v20-Baseline_00039_.png`).
  After: v4-quay-2 `fec1de13-40d1-4ac4-b5a1-87c626fe7731` (20.1 s, `FLUX-Edit_00050_.png`); v4-cafe-3 `24cea880-60ba-407e-b172-16a2de359652` (18.1 s, `FLUX-Edit_00055_.png`); v4-rain-1 `c39a2041-935d-4257-b7e3-fb61672bc0c1` (16.2 s, `FLUX-Edit_00048_.png`); v4-clock-1 `75a95a21-01e7-4b0f-8389-9b60c13a7857` (16.1 s, `FLUX-Edit_00049_.png`).
  The times include queueing and model loading. Files stay in ComfyUI's `output/`.
- **Front, side and back in Make (#2061).** Pressed once for real: job `7e007cb3-1bd7-4e19-b48c-239019b9139a`,
  prompt `01d69886-5952-4569-8699-267e2cfef2a8`, 91 s, `Klein-9B-tripleview_00002_.png`. One request was sent, none before
  Generate. The scar is faint from the front and missing from the side.
- **Library save fix (#2062).** ComfyUI's `output/` has been a junction to `H:` since 3 December 2026, and every
  new output was refused with "Path escapes the repository". After the fix and one restart the isolated Studio
  registered all 41. The main Studio was not started or restarted.
- **Prototypes merged beside the app:** P35 comparison runner (#2047) and P36 identity gate (#2049, replaces #2046).
  Neither has been run on a real picture.

## Earlier: 5 November 2026

## 2026-11-05 — Runtime recovery, Review guidance and native follow-through (third pass)

This pass repairs protected-process classification, makes Library review scope
explicit, qualifies procedural round-part normals and native material retention,
and hardens Jobs caching, Krita bring-back and Windows Archive setup. The
[third-pass verification record](docs/verification/2026-11-05-maintenance-closeout.md)
retains the seven merged components, exact tested and merged identities,
retained failures and remaining native limits. Code PRs #2032–#2038 are merged.
Bounded issues
#1948 and #1808 are closed; #1983, #2026, #1864 and broader #2009 remain open.

- **Recovery (#2032):** failure to read the Studio's own process identity cannot
  discard a live protected candidate. Twenty-four classifier fault combinations
  and actual RuntimeRecovery ticks cover the decision; ambiguous recovery cases
  refuse with zero launches/attempts. Earlier Windows read-only observations remain separate;
  actual workstation recovery restart on the corrected code was not run.
- **Review guidance (#2033):** Review next names its current filtered-page scope
  and unreviewed count. Bulk checkboxes remain independent. The native browser
  journey reviewed exactly three filtered assets with K/W/X, preserved selection
  and left the hidden fourth unreviewed. All 31 UX cases passed; seven
  desktop/tablet/phone screenshots were inspected. Broader #2009 work stays open.
- **Smooth shading (#2034):** all eight schemas expose `smooth=0..1`, defaulting
  to the original faceted style. The actual Blender 5.4 alpha gate built
  lantern/crate/plant flat and smooth at three LODs: 18 GLBs passed normal,
  hard-cap, side-interpolation and paired-geometry invariance gates. All hashes
  and normal summaries were rechecked. #1948 is closed; #2026 still needs all
  eight generators through the configured Studio/Windows/Godot path.
- **Jobs cache (#2035):** cache entries retain actual collection identity as well
  as revision. Same-revision replacement and delayed old HTTP builders cannot
  return or republish an old collection's response. #1808 is closed following
  full-suite, concurrent HTTP and mutation qualification.
- **Krita bring-back (#2036):** bounded stable PNG reads require a complete IEND
  chunk and CRC, image verification and pixel decoding. Changed/replaced or
  incomplete files refuse without session/import writes. Saved byte hashes
  survive restart and A → B → A reuse. #1864 remains open for a safe retention
  policy and the configured native Save As/export/bring-back journey.
- **Native material retention (#2037):** the actual synthetic
  Blender seed/save/reopen/typed-repair/save/reopen gate passed exact head
  `ee1cb2c26ac6a757860b1c9368840c08fa9965a9`. All 14 output hashes were
  rechecked. Original/repaired semantic checksums and material membership agree;
  damage survives reopen and only the displaced original gains fake-user
  retention. Worker startup now leaves GPU/Cycles discovery explicitly unprobed
  after the first hosted attempt exposed a real graphics-init SIGABRT. The
  failed artifact remains retained. #1983's configured-Windows corpus rebuild
  and agent benchmark remain open; no repair rate or render result is inferred.
  Actual merge `96ab62a2a4bca43b721e68d8b8a87d8093b89c23` shares tree
  `a78258e0c3fecd8a060d1295ed304885c3a2105a` with the reviewed/native head
  and tested checkout `aa1dca1ceec48d33114f06a926ae4f7e1a552a4d`. The full
  suite passed 7,321 tests: 7,202 passed, 119 skipped, zero failures/errors,
  995.880 seconds and clean lifetime shutdown.
- **Archive setup (#2038):** the final browser lane passed all
  39 checks on both Windows and Linux at head
  `5d7b66cf3ebcab319c82eae5478606b7afe11a1f`, tree
  `b480bec71897fa24c23ce8fe07b43a3f7c8a4e05`, with no page/handler exceptions or
  unrelated mutations.
  The workflow caches the headless shell and uses a bounded six-minute setup.
  Windows still ran installation for about 171 seconds despite its cache hit;
  the earlier four-minute setup failure and passing unchanged-head retry remain
  distinct evidence. The earlier child run also hit its cache; cold-cache
  fallback is unproven. Broader user-facing issue #1306 remains open.

**Final combined code qualification:** reviewed #2038 head
`5d7b66cf3ebcab319c82eae5478606b7afe11a1f`, actual full-suite checkout
`802f7c57f098229cb953c103452472c75bbdf8d2` and actual main merge
`881185ad8825ce13c5b37299a2b255146a5c1a6d` share tree
`b480bec71897fa24c23ce8fe07b43a3f7c8a4e05`.
[Check studio 42110786216, job 127538098520](https://github.com/Chris0Jeky/local-asset-studio/actions/runs/42110786216/job/127538098520)
finished at **21:33:02.586 UTC**: **7,321 tests, 7,202 passed, 119 skipped,
zero failures/errors, 1,032.068 seconds**, with clean lifetime shutdown and all
five atexit callbacks returned. Validation at **21:33:02.767 UTC** passed
98 graphs, 194 pins, 4,929 tracked paths and 167 LoRA names. Both applicable
workflow families passed; independent and connected Codex reviews were clear.
The measurement receipts name that actual CI checkout, rather than this later
documentation branch.

The post-merge repository capture at **2026-11-05T21:34:33Z** records actual main
`881185ad8825ce13c5b37299a2b255146a5c1a6d` and no open PRs before publication of
this documentation closeout. Closed #1948 is removed from the selected queue;
the authored next-ready selection is **#2009**, for one reproduced bounded
Review/UX slice. #1983/#2026 retain configured-native work, #1864 retains safe
retention/native GUI work, #177/#393/#395/#123 remain parked, #178 stays blocked
by open #77/#89, and #313 retains its owner-run acceptance. The prior second-pass
capture and receipts below remain historical evidence.
No owner application, new generation, art acceptance or HUMAN_TODO answer is
claimed. The #1923 illustration wave stays paused; parallax usability and the
island default-switch decision remain open in [HUMAN_TODO.md](HUMAN_TODO.md).

## 2026-11-05 — Procedural tools and recovery (second pass)

This pass connects eight existing procedural generators to the Studio and repairs
native-data retention and interrupted publication. The [second-pass verification
record](docs/verification/2026-11-05-procedural-recovery-closeout.md) keeps the
component heads, hosted receipts, retained failures and native limits together.
Seven code PRs are merged: #2022, #2023, #2024, #2025, #2027, #2028 and #2030.
The bounded issues #1949, #1928, #2021, #1952, #1987 and #2029 are closed.

- **Procedural assets (#2025):** `room_kit`, `prop`, `shrine`, `lighthouse_room`,
  `pier`, `coastal_path`, `tide_pools` and `market_street` share the explicit
  **Prepare asset → Production Start → Library** flow. Preparation saves a plan;
  **Start build** uses the existing queue and heavy-work lease. Checked outputs
  reach the regular Library. Level assembly, labelled datasets and separate
  SDK/MCP wrappers remain outside this integration.
- **Recovery:** publication failures preserve known Library asset IDs and leave
  work uncertain. Reconciliation rechecks retained evidence and completes
  registration idempotently without repeating a native attempt. Failed native
  attempts remain terminal. Failed setup reads preserve typed generator settings.
  Independent review reproduced both gaps before correction; actual-SQLite and
  shipped-handler regressions now cover them.
- **Triangle reports (#2022):** reports distinguish render triangles, collision
  proxy triangles and their LOD0 GLB total. Each island box contributes 12
  triangles, including multiple boxes inside one collision object. The budget
  still applies to render meshes only; this does not qualify smooth shading.
- **Shared material maps (#2024):** every mesh using a material contributes to
  its position map, with deterministic handling of overlapping UVs. Separate
  materials remain separate even when they use one image. Offline raster tests
  ran on Linux and Windows; native Blender qualification remains open.
- **Spring settings (#2027):** the Godot binding preserves ordered per-joint
  settings, authored center space and world gravity. Existing `springs.json`
  files must be regenerated. The corrected synthetic Godot 4.5 probe passed on
  Linux and Windows, including actual center-relative simulator steps. This is
  not a new avatar render or Godot 4.7.2 visual-parity result.
- **Corpus materials (#2023):** material-mismatch seeding retains only the
  displaced original, leaving unrelated unused materials unused and preserving
  transient sentinel behavior. The native save/reopen/repair probe and a fresh
  realistic-v2 benchmark remain open under #1983; old variants and rates are
  unchanged.
- **Browser qualification (#2025/#2028):** the UX lane uses bounded Chromium setup;
  Parallax gains bounded startup/request/server diagnostics, and the Spoken Brief
  fixture corrects its worker-start and recovery-observation race. Readiness
  assertions remain intact. The recorded Windows loader failure and duplicate
  Spoken Brief failure remain evidence; #1901/#1029 are not claimed fixed.
- **Library readability (#2030):** scope counts can wrap below whole labels and
  selected toolbar filters retain their native widths. Both hosted platforms pass
  39 Archive checks at 1440, 768 and 390 pixels. All eight screenshots were
  inspected; Favorites and Active & archived are readable. Broader #2009 findings
  remain open.

**Final combined code qualification:** tested checkout
`15b0337f2f8a9d10edee688af9f55ccbc1c8adb6` and actual code merge
`f9e4187e9062553ca35f4b8eb9d099838457a604` have identical tree
`c40f63b261dec75d26d9ef17bcf0998a7d8bf63e`.
[Check studio 42092084866](https://github.com/Chris0Jeky/local-asset-studio/actions/runs/42092084866)
finished at 19:31:12 UTC: **7,270 tests, 7,152 passed, 118 skipped, zero
failures/errors**, with clean suite-lifetime shutdown. All 11 workflows on
#2030's final head passed. The generated repository capture at **19:32:51 UTC**
records that main and no open PRs before this documentation closeout; its
measurement receipts name the tested checkout rather than a later docs commit.
The first-pass 04:18:51 UTC capture below remains historical evidence.

The next ready shading slice is **#1948**, requiring exported-normal proof.
**#2009** remains ready for bounded Review-action wording work after reproducing
the remaining ambiguity. Native follow-ups **#2026** (all eight generators through
the configured Blender 5.4/Godot Studio path, including interrupted publication)
and **#1983** (material retention and regenerated corpus cases) remain open.
Browser fixture images do not establish generated-geometry quality. No owner
workstation build, new art acceptance or HUMAN_TODO answer is claimed. The #1923
illustration wave stays paused; parallax usability and the island default-switch
decision remain open as recorded in [HUMAN_TODO.md](HUMAN_TODO.md).

## 2026-11-05 — Earlier engineering delivery: navigation, editing feedback, Models and Blender evidence

Merged delivery in this pass is recorded in the [5 November integration
record](docs/verification/2026-11-05-integration-closeout.md), with the exact PR
heads, merge commits and component qualification. The observed main for that pass was
`d9eb214b03a5ef50f1558e12b5ad7f06ea9d4938` after the Models selector-scope correction.

- #2011 exposes Full editor, Comparisons and Review desk, adds finder intent
  aliases and clarifies the winner handoff. #2012 separates Saved setups metadata
  from recipe edits and keeps picture-start and source-repair feedback visible.
- #2013 puts finished comparison pictures and their decision first, preserving
  disclosure, focus and note state through refreshes. Its exact-head screenshots
  were inspected at four viewport sizes, including the two phone layouts.
- #2015 refreshes History once after verified restore/adoption and preserves the
  committed outcome when the read fails or is cancelled. Its 69 native browser
  checks and inspected 1440px/390px views accompany the passing component suite.
- #2017 keeps delayed Make save replies tied to their original card and privacy
  context, retains later edits and generation status, and gives saved tunes stable
  ordering and a qualified base-look preview. Both browser platforms pass, with
  16 screenshots and eight preview geometry receipts inspected.
- #2018 separates look-impact counts from per-file actions, preserves unlisted
  requirements, and corrects the startup owner error and phone layout exposed by
  visual review. Its final full suite and all 12 browser captures qualify the
  merged tree; the two earlier failed attempts remain in the integration record.
- #2019 labels the selector **Files on disk below** when a look's required cards
  remain visible; ordinary browsing keeps **Show**. Actual Back preserves the
  selected value and preference. All 14 final browser screenshots were inspected;
  the bounded fractional-pixel tolerance and earlier failed capture remain explicit.
- #2010 requires complete requested critic views and content-identified benchmark
  assets. Its POSIX timeout cleanup stays inside the launched process group.
- #2016 bounds the serialized Blender MCP tool result, with compatible small
  manifests and explicit summary pages for larger scenes. Request IDs, the native
  worker's canonical manifest and its full-scene checksum remain unchanged.
- #2014 keeps texture-node sampler identity and preserves imported materials for
  partial/unavailable shaders. Native Linux/Windows Godot 4.5 probes pass all 15
  material-policy cases; this is not new Godot 4.7.2 visual-parity evidence.
- #2007 adds the MIRA / FORM VII course handoff and pinned artifact identities.
  Owner-scoped downloads and retained native receipts keep their stated limits.

That pass's final combined code passed [Check studio run 41964696908](https://github.com/Chris0Jeky/local-asset-studio/actions/runs/41964696908):
7,218 tests, including 113 skips, with zero failures/errors and clean lifetime
shutdown. Actual tested checkout `5f2ff0bd4c1213cec6754be4a3cade759e9b5672` and
the main merge above share tree `939557b9d6968b5ee22987681245bb004bf0adeb`.
The first-pass measurement receipts used the tested checkout; its work capture
separately recorded main and the queue at 04:18:51 UTC. All 23 final-head workflows passed;
native browser proof is Ubuntu, with contracts on Ubuntu and Windows. Earlier
component results retain their own source identities and limits.

The owner's replacement q-7 tour was completed and closed on 2 November; its
findings remain tracked separately. The original asset wave stays paused for
#1923, parallax usability remains an open owner review, and the island default
switch remains a separate open decision. Existing art acceptances and owner
answers remain exactly as recorded in [HUMAN_TODO.md](HUMAN_TODO.md). At that earlier
closeout, the selected next #2009 slice was to reproduce
remaining ambiguity in Review action names before changing them. No new model
execution, owner acceptance or runtime deployment is claimed here.

## 2026-11-02 — R&D programme "Harbour Night" closed out (coordinator)

The two-day agent R&D programme is closed. The full record, with results, failures, incidents and resume points, is in
[docs/research/RND-2026-11-02-HARBOUR-NIGHT.md](docs/research/RND-2026-11-02-HARBOUR-NIGHT.md); the visual brief is a private artifact.

- 63 LAS PRs and 4 mira-companion PRs merged by 15:42 (`gh pr list --state merged`), with three docs and code PRs in the queue.
- Lab media and lane trackers stay outside Git under `E:/local-asset-studio-labs/rnd-20261102/`; each `TRACKER.md` opens with "Resume here".
- Unreal handoff: characters, sets, audio and UI art are staged in `E:/UnrealProjects/Lanternfall/assets/las-rnd/` with a
  sha256 manifest and per-file licences; the import guide is `docs/LAS-RND-ASSETS.md` there. Nothing has been imported into Unreal yet.
- Machine rules after two hard freezes: one heavy job at a time through the lease, at least 6 GB free RAM, and no local full suites while lanes run.

Generated and agent-inspected only. Owner taste (Versus contests), art acceptance and licence clearance stay open.

## 2026-11-02 — An original anime character from design to Godot (waifu-lab, R&D night)

An original SFW character, Suzu, went from a written design to a rigged, toon-shaded model in Blender 5.4 and Godot
4.7. Media stayed outside Git (`E:/local-asset-studio-labs/rnd-20261102/waifu-lab`).

- **2D design.** Direct ComfyUI graph runs:
  - 8 concepts from `anima-portrait` (832x1216, 30 steps; about 100 s per batch of 4). The first prompt b06c05e2 drew a navy skirt.
  - 3 front/side/back sheets from the `character-sheet-klein-9b` graph: 137 s after a model switch, then 93 s and 90 s.
  - Seven concepts and all three sheets are queued in Versus.
- **3D route.** Every image-to-3D route checked (StdGEN, CharacterGen, AniGen, TRELLIS.2, UniRig, SkinTokens) needs CUDA or Linux. The pixiv VRM1 sample (VRM 1.0 licence, modification allowed) was customised by script instead:
  - textures repainted through per-texel position maps;
  - bob cut, pleated skirt with 10 spring chains, braid and ribbon with a spring chain;
  - ahoge, strap, compass and satchel.
- **Toon.** [The toon kit](docs/ANIME-TOON-KIT.md) on the 5.4 Material Lighting nodes. An 8-angle key-light sweep compared it with Shader-to-RGB: the two look alike on cloth and hair, and the SDF face shadow is cleaner on the face.
- **Export.** The VRM 1.0 and GLB passed glTF-Validator 2.0.0-dev.3.10 with 0 errors.
- **Runtime.** Godot 4.7.2 ran a 150-frame clip: 34 spring chains, 13 colliders, 14 node constraints, a blink and a smile.
  - A 9 s talking portrait: a Kokoro 82M line (7.65 s of audio in 5.7 s on CPU) and 45 Rhubarb cues (3.9 s) drove the VRM visemes.
  - Procedural wave and walk actions.

Generated and agent-inspected for defects only. Owner taste, art acceptance and licence clearance stay open.

## 2026-11-02 — Narration observes an owned state replacement once

A retained narration read now permits one full fresh observation when its live
coordinator replaces only `state.json`. Ownership is captured before reading, so
the terminal write can still be observed after the coordinator exits. Snapshot,
root, parent, record, manifest and state checks remain; repeated replacement,
in-place edits, malformed content and unsafe identities still refuse. Create
and Start are never repeated. The targeted group ran 129 tests with 128 passes
and one existing native-Windows-junction skip. The added actual-page race awaits
hosted Chromium qualification. [Causal evidence and historical limits](docs/verification/2026-11-02-browser-lane-failures.md)
keep #1901 and its unresolved Windows script-load cause open. No owner runtime,
art or HUMAN_TODO acceptance is inferred.

## 2026-11-02 — Browser lane failures retain transport evidence

The private-creation and Spoken Brief fixtures now retain bounded failed request,
HTTP status and server route/errno evidence, without request bodies or URL secrets.
Existing page-error assertions, waits and installation behavior remain. Seven
diagnostic checks pass; exact-head native browser qualification remains pending.
[Original failures, distinct baselines and limits](docs/verification/2026-11-02-browser-lane-failures.md)
preserve the unresolved Windows script-load cause and distinguish a separately
reproduced narration state-read race from historical proof. Refs #1901;
owner runtime, art and HUMAN_TODO acceptance remain open.

## 2026-11-02 — Deliberate source comparison survives child metadata saves

Confirmed single-child detail saves now notify the existing comparison view to
revalidate its deliberately chosen pair. Images stay withheld until fresh family
and selected-ID observations confirm both identities, hashes and privacy. Newer
receipts, choices, navigation or scope changes invalidate older replies, and a
completion cannot take focus away from newer Notes typing. Workspace still owns
metadata writes, drafts and recovery. The comparison heading also reserves room
for the dialog close button.

All 55 comparison Node contracts, three family wrappers, 28 detail contracts and
the frontend handoffs pass. The expanded browser journey covers saved-pair/focus
continuity, held reads, changed source evidence and close-button spacing; its
exact-head hosted result belongs to the follow-up PR. Refs #1875. The earlier
comparison head `5e06c25` passed all 37 original browser checks with unchanged
parent bytes and no generation; that report is baseline evidence for this follow-up.

## 2026-11-02 — Repaired PNG imports bind the opened Workspace

Parented HTTP imports now require the captured Workspace identity and validate
it after body reading, before any upload or registration. The page confirms the
parent and refuses a stale Workspace/privacy/detail/hash observation before
sending the PNG. Ordinary imports and trusted internal Krita calls retain their
existing API. The focused 73-test group, five import/upload tests, five browser
installer tests and eight real HTTP checks passed; the Node wrapper runs sixteen
causal cases. [Evidence and pending hosted browser qualification](docs/verification/2026-11-02-repaired-import-workspace.md).
Refs #1837; its other stated remainder, #243, #1832 and HUMAN_TODO choices remain
open. No generation, native-app, art or licensing acceptance is inferred.

## 2026-11-02 — Imported repair sources follow displayed image orientation

Marked repair, seamless tiles and parallax now use the same displayed coordinates
for JPEG, PNG and WebP EXIF orientations. Source files and their hashes remain
unchanged. Repair preparation names an oversized composed PNG before any upload,
and editing refuses 16-bit or ambiguous-header PNGs with guidance to convert a
copy to 8-bit RGB. Both source readers enforce the strict pixel limit before decode.
Raw import remains available; this is not a colour-management or generation claim.

The focused source and route group passed 169 tests with no skips, including all
eight transforms, late PNG EXIF, private preparation, mask union/alpha behavior,
CMYK conversion and the encoded-size boundary. Pillow-free static validation
passed. [Causal evidence and limits](docs/reconciliation/2026-11-02-region-repair-sources.md)
record the exact source contract; integrated hosted qualification remains pending.
Refs #1861. Owner art acceptance and native generated-output quality remain open.

## 2026-11-02 — Contract discovery parses each runner once

The frontend-contract wiring gate now shares one parsed runner snapshot across
its class assertions and releases it at class cleanup. All ten checks, the live
Git contract inventory and the comment/docstring/workflow matching rules remain.
On the same 953-file corpus, actual parser calls fell from 2857 to 953 with an
identical parsed-corpus digest; the ten tests pass without skips. No full-suite
budget or lifetime/leak guard changed. [Evidence and timing limits](docs/verification/2026-11-02-contract-discovery-efficiency.md).
Refs #1904 and #1882; final hosted qualification remains pending.

## 2026-11-02 — Explicit patch warnings, complete migration previews and stable Spoken Brief access

The desktop launcher reports recorded ComfyUI patch drift without applying a
patch or changing runtime admission. Privacy-migration previews now name retained
picture acceptances and bind their full records through publication; a changed
acceptance invalidates the preview, and the acceptance itself remains untouched.
An actual hot SQLite journal fixture proves that planning preserves recovery
evidence while refusing unreadable project dependencies.

Spoken Brief access refreshes now update both Preview and Discover, and obsolete
capability/discovery replies cannot replace the latest state. The source-preview
symlink test now exercises distinct aliases instead of skipping an existing-path
error. Preview wording scopes its no-generation/no-save statement to that operation.

Focused source, real-SQLite/HTTP and Node regressions passed on synthetic fixtures;
the complete Spoken Brief group passed 280 tests with one Windows-junction skip.
Windows launcher and browser qualification belong to the exact-head PR checks.
[Scope, causal evidence and limits](docs/verification/2026-11-02-reliability.md).
Refs #1905, #1900, #1799, #1877, #1879 and #1880. No personal runtime was patched,
no personal media was migrated, and no generation or owner art acceptance is claimed.
The parked #1883/#1884 source-introduction work and HUMAN_TODO.md choices remain open.

## 2026-11-02 — Blender alpha compatibility

The articulated-prop adapter now uses the assigned lid datablock's F-Curve API.
Blender 5.4.0 Alpha (`67c9bdddb88b`) reproduced an `Action.fcurves` AttributeError
before the fix. The corrected adapter completed on both that build and 4.5.13 LTS:
BLEND save, animated GLB export/reimport, metadata and four inspected 128px CPU
views. Render inspection also caught white materials on 5.4; setting the Principled
shader inputs preserves the authored colours. Both regressions fail on the old code;
all ten articulated tests pass. Final local receipts are in
`C:/AI/blender-agentic/20261102/las-final-{5.4,4.5}`;
the original failed attempt remains in `.runtime/blender-alpha-20261102/articulated`.
This is compatibility evidence for the authored chest, not art acceptance.

## 2026-11-01 — Character sheets, locked repaints, measured identity, and a batch client

Two presets are generated through the Studio and agent-inspected; neither is art-accepted. `character-sheet-klein-9b`
turns one picture into a front, side and back sheet (job `842dcb86`, 104.5 s). `union-repaint-wai` repaints a picture held
to its own depth and line art (job `49c9f6f4`, 120.8 s): shapes held, eye colour did not. The Studio gained *Reference
strength* on `anima-ref-adapter`, and a Studio run at 2.0 came out pixel-identical to the direct graph.

`scripts/identity_score.py` measures CCIP identity. A 21-render sweep of `ref_guidance` and a second model are in
[the adapter's evidence](experiments/curated/anima-ref-adapter/README.md). `scripts/view_batch.py` runs one preset over a
folder of named pictures, with predictable names and a manifest. On the real Studio it completed three jobs; the fourth is the uncertain job below.
Proof receipts: [sheet and repaint](experiments/curated/sheet-and-repaint-20261101/README.md).

**Host limit found:** after several model families in a row, ComfyUI held 30 GB, free RAM reached zero and Windows sockets
failed with error 10055. Job `49323960` ended uncertain, prompt `8b0d63fa`, and was not resubmitted. `POST /free` recovered
14 GB within minutes, and the same work passed one family at a time with a free between. Nothing frees models automatically between
families yet (#1893), and the commit gate does not cover `union-repaint-wai`, whose canvas is below 1 MP.

Mesh work moved to a separate private tool, agent-sculpt, not in this repository. Engine verdict and the frontier queue:
[try-queue](docs/research/WAIFU-TECH-TRY-QUEUE-2026-11-01.md). The fresh `C:/AI/agent-tools/identity` venv reproduced a sweep score
exactly (0.2064). Anima Turbo v1.1 now has its own preset, `anima-ref-adapter-turbo`: 4.6 s against 27 s with identity level at strength 1.0
([receipts](experiments/curated/anima-ref-adapter/README.md#anima-turbo-v11)); not judged by the owner. Later that evening: the repaint gained a colour lock after the owner rejected its eye drift
([receipts](experiments/curated/sheet-and-repaint-20261101/README.md#colour-lock)), Kromoss ran its saved comparison
([results](docs/MOSS-IMAGE.md)), Anima Role Ref KV ran level with the adapter, and #1832's Library half merged. Art verdicts are pending. Restored from the archive drive by hand for these runs: Klein 9B Q6 GGUF and its text
encoder.

## 2026-10-31 — Start and recover a previewed Spoken Brief

The existing Spoken Briefs page now offers explicit **Start narration** after its
confined compiler preview. A durable run record binds source/profile/root and
producer configuration, then admits the existing CLI coordinator through the
Production Voice worker. Progress retains exact child IDs and plan/producer
provenance; completed WAVs use the existing archive verifier, player and download.

Duplicate Start returns retained state. Reload and Refresh only read; explicit
Recover observes existing children and may assemble verified completed audio,
without another Create or Start. Unknown creation, attempted Start, missing
children and stale claims remain blocked for inspection. Source changes after a
successful Create retain the acknowledged child ID before blocking further work.
The broader #638/#635 acceptance remains open, as recorded in
[`CLI-PREVIEW.md`](docs/spoken-briefs/CLI-PREVIEW.md#studio-first-narration).

Focused loopback fixtures reproduce the previously missing Start route and cover
success, duplicate admission, lost replies, partial recovery, changed source/
profile/producer, root changes and reparse refusal. They use fictional text and
synthetic PCM. Actual browser/full-gate results belong to the qualification receipt;
this source entry makes no native speech, GPU, voice-quality or owner-acceptance claim.

## 2026-10-31 — Preview a local handoff in Spoken Briefs

Spoken Briefs now has an explicit **Preview narration** action for a relative pack
or Markdown path inside `spoken_briefs.archive_root`. It uses the existing compiler
and default control profile, showing source hash, ordered narration, omission
counts and exact segment/batch counts. No duration estimate or run-readiness claim
is made. Changing selection or refreshing source access clears the snapshot and
invalidates delayed reads. The retained player and listening review remain separate.

This is a confined, read-only source preview: no preparation, queue, inference,
archive write or voice acceptance. First-generation orchestration and the broader
Spoken Briefs project remain open under #638/#635. See
[`CLI-PREVIEW.md`](docs/spoken-briefs/CLI-PREVIEW.md#studio-source-preview).

## 2026-10-31 — Compare a repaired picture with its recorded source

Library detail now offers **Compare with source**, with explicit direct-parent
choice and equally sized, contained Current version / Recorded source previews.
Off-page sources use the existing bounded selected-ID observation. Missing,
trashed, non-image, mixed-privacy and incomplete evidence stays unavailable.
The family adapter binds reads and focus to the child hash and detail, Workspace
and privacy epochs; changes and errors clear comparison media. The existing
Workspace editor remains the sole metadata, review and dirty-draft owner.

Source checkpoint: 54 focused Node contracts pass, including source selection,
media identity, late-response refusals and preserving Notes focus during delayed
comparison display. The real 125-asset SQLite fixture reopens
its repair and constructs its HTTP handler without starting a socket or browser.
Feature browser captures, hosted full-suite/all-30 journeys and final qualification
are pending at this checkpoint. Refs #1837 and #243; no broader closure. #1832
acceptance and HUMAN_TODO remain unchanged. No live generation, paid runtime,
native editor, model licensing or artistic acceptance is claimed.

2 November integration: the comparison changes reconcile cleanly with main
`84b66fba0da1b70be895caf8ec3831cb0a9055bd`. The 17 family observations,
eight repair-import checks, three family frontend wrappers, detail contract wrapper
and 29 frontend handoffs pass, as does repository validation. The disposable
125-asset fixture reopens with the parent unchanged and repair unreviewed. Local
browser execution was unavailable because Chromium installation failed before
launch; no browser assertion or capture is claimed. The existing Linux family
workflow now runs the complete comparison fixture and retains its wide, narrow,
CSS-200, failure and report artifacts. That hosted result and the integrated full
suite remain pending; the earlier partial browser evidence is not upgraded.

Hosted run `41385708468` at `a954ec3` then passed all 34 comparison interaction
assertions and retained wide, narrow and CSS-200 captures, but failed the final
page-error check. Its error details were not retained. The fixture's bare Workspace
events reproduce a TypeError in the existing Continue listener; the fixture now
uses the production identity observer for both A-B-A transitions. Failed checks
retain their errors and request log, and page-error stacks are printed. These
changes pass focused fault probes; the complete hosted result remains pending.

## 2026-10-31 — Deliberately restore an older shared setup

Workspace history now offers **Review restore** for an older revision. It checks the
exact saved record and dependencies and shows a typed comparison with the observed
head. The explicit **Save my current draft and restore revision N** action uses the
existing setup controller, Web Lock and recovery journal: checkpoint H+1, then restore
H+2. Earlier records remain unchanged and the complete current draft is retained.
The action supports Regular drafts in the Regular view; pending local Files,
uncertain requests, stale contexts and insufficient revision capacity refuse it.
Late changes preserve any committed checkpoint or restoration without replacing
the editor. Lost replies recover by GET only; no write is replayed automatically.

Focused controller and real-SQLite checks cover these contracts. The actual local
HTTP/SQLite fixture passed 59 checks with native browser locks and crypto; a
separate 15-check diagnostic verified keyboard confirmation/cancellation at CSS
200% scale. Wide, 390px, focused zoom, restored and recovered captures were
inspected. The first zoom diagnostic falsely sampled outside rounded button
corners; its corrected probes retain full header/footer clearance and record
failure measurements. No product change was needed for that diagnostic error.

The existing hosted UX workflow passed all 30 unchanged journeys and its final
aggregate checks, with zero page errors or unpermitted generation submissions
(one named synthetic fixture submission is allowed). Its exact PR source tree,
raw log, artifact digest, all 505 ZIP members and 337 screenshot references were
verified. The hosted full offline suite passed 6,673 tests with 89 skips. Two
resource-interrupted local journey runs remain preserved; the prepared third
local attempt was not needed or launched. Runtime proof and failed attempts are
retained in the Mission51 delivery bundle and session closeout.

Non-blocking post-success history snapshot feedback is tracked in #1874.
Native browser Ctrl zoom, human screen-reader acceptance, live generation,
native/provider execution, deployment, licence clearance and artistic acceptance
are not established. Refs #395; broader fork/import/retention work, #1832 and
HUMAN_TODO.md choices remain open.

## 2026-10-31 — Return to a saved scene from Continue

Make's optional **Continue** card now also links to the newest eligible saved
Scene editor project. The AV owner reads bounded metadata from the existing
Production store, anchors source IDs/hashes and the originating Workspace
identity to the intake event and current Regular Workspace, and keeps missing,
malformed and capped evidence distinct
from empty history. Created date, saved revision and recorded render revisions
remain separate; an older completed render does not imply a current preview.
Private performs no AV/Production read. The separate native export, kept picture
and Needs work destinations retain their existing owners. The exact scene link
opens a new tab, preserving the current composer. Refs #1822; broader history
and the #1832 owner-acceptance park remain unchanged.

The disposable SQLite baseline reproduced eight saved scenes being absent from
Continue while their existing GET destinations were available. The first route
regression failed because no scene result existed; controller regressions failed
because the scene link and revision presentation were absent. Focused source
checks pass: 25 Continue tests (one unavailable Windows symlink fixture skipped),
10 native-history tests, 28 frontend handoff tests, 11 controller cases, syntax
checks and the repository validator. Independent review reproduced a copied
Workspace exposing an unrelated scene through matching source IDs/hashes. New
intake now records immutable Workspace ownership; older unanchored scenes remain
unavailable in Continue without changing their existing Scene editor access.
Scoped independent verification found no remaining blockers. Actual HTTP/SQLite
browser proof passed 29 checks at 1440/390 pixels, including the exact Scene
destination, retained Make wording, independent unavailable states and late
privacy/Workspace A-B-A responses. All 30 unchanged Studio use cases passed;
neither journey reported page errors or generation submissions. Actual captures
were inspected. Two earlier fixture setup failures and the successful final
158.956-second guarded sequence are retained in the external evidence bundle.
All owned processes ended and the browser allocation was released. The PR
records exact-source hosted qualification separately.
No native media execution, live generation, deployment, artistic acceptance or
licensing is established by this discovery feature. HUMAN_TODO.md remains
authoritative.

## 2026-10-31 — Return to existing work from Make

Make has an initially collapsed **Continue** card. Explicit reads find the
newest created eligible kept picture, reuse Needs work Library navigation, and
link to the newest eligible native-export plan with its recorded state. Reads
are bounded and anchored to the Workspace and privacy view. Private does not
read native exports; All names the Regular boundary. Incomplete and unavailable
evidence stays distinct from empty history. No background polling, preference
store, execution, acceptance or last-worked-on time was added. Refs #1822;
[PR #1871](https://github.com/Chris0Jeky/local-asset-studio/pull/1871).
Non-native export histories remain outside this first slice.

Ten focused tests (including nine Node contracts), ten native-history tests and
28 frontend handoff tests passed. Independent review found a malformed-kind
false-empty case; its reproduced regression and minimal fix passed scoped
verification. At source `996c3273`, the allocated actual HTTP/SQLite browser
sequence passed 21 Continue checks and all 30 unchanged Studio fixture journeys.
Actual 1440/390 and unavailable-state captures were inspected. The 158.443-second
sequence left no owned child processes and reported no JavaScript errors or
unexpected generation submissions. The unchanged journey's explicitly allowed
`make-generate-then-keep` submission was synthetic; no live generation occurred.
The first attempt stopped on an ambiguous fixture locator, with raw evidence
preserved. The corrected fixture still refuses timing reads, asset/plan writes
and generation; only existing selected-ID observation POSTs are served.

The final-head hosted full-suite/validator remains a merge prerequisite. Native
execution, artistic acceptance and licensing are not proved. Owner choices in
HUMAN_TODO.md, including the separately parked #1832 acceptance/placement question,
remain unchanged.

## 2026-10-31 — Save named Library working views

The Library now saves, restores and removes named filter sets for the exact
Workspace and privacy view. Scope/collection, sort, media type, search, archive,
source and grouping reuse their existing owners. Restoring a view preserves
checkbox selections and asset metadata. Regular saves persist in this browser;
Private and All saves stay in the current tab. Invalid storage, duplicate names,
missing collections and stale contexts preserve existing records. Refs #1817;
[PR #1870](https://github.com/Chris0Jeky/local-asset-studio/pull/1870).

The 14 new Node contracts, existing Library/paging/privacy contracts and 28
frontend handoff tests pass. Independent review found a deleted-collection edge
case beyond the first collection page; the bounded preflight fix passed its
regression and scoped review. At source `3e5634e5`, the allocated browser sequence
passed 20 named-view assertions (including 102 collections) and all 30 unchanged
Studio fixture journeys. Actual 1440/390 captures were inspected. The sequence
finished in 160.219 seconds with no owned child process left and no browser JS
errors. Its only simulated generation was the existing explicitly named
`make-generate-then-keep` fixture; no live generation occurred. The first attempt's
fixture setup failure and inadequate narrow capture remain preserved separately.
The final-head hosted suite remains a merge prerequisite. No model, native
application, art acceptance or unanswered #1832 placement choice was exercised.

## 2026-10-31 — Find native exports from their source picture

Library picture details now offer **Exports using this picture**, a bounded,
explicit read of existing native plans and retained file receipts. Prepared,
completed, failed and interrupted attempts keep their original source identity;
opening a plan in a new tab preserves unsaved picture notes. Shared private
sources, missing evidence and changed file receipts remain excluded or unavailable.
Opening the panel starts no export and records no acceptance. Refs #1842;
[PR #1869](https://github.com/Chris0Jeky/local-asset-studio/pull/1869).

All 10 focused backend tests and 28 frontend handoff tests passed. A fresh-context
security/correctness review found no actionable finding. At source `90e160bd`,
the allocated browser sequence passed 15 discovery assertions and all 30 unchanged
fixture journeys in 161.012 seconds, with no JavaScript errors or unexpected
generation submissions. One existing journey made its explicitly allowed synthetic
submission. All four discovery wide/narrow/linked-plan captures were inspected;
no blocking visual defect was found. The owned process container closed completely.

The first browser attempt stopped on an ambiguous test locator; its raw evidence
is retained alongside the corrected proof in the external mission34 delivery.
This proves inert plans and synthetic receipts, not live native execution, art,
licensing or assistive-technology acceptance. Exact-head hosted checks remain the
merge gate recorded on the PR. Acceptance placement #1832 remains unanswered;
[HUMAN_TODO.md](HUMAN_TODO.md) is unchanged.

## 2026-10-31 — Ordinary Grid comparison qualification reconciled

[PR #1695](https://github.com/Chris0Jeky/local-asset-studio/pull/1695) merged on
30 October as `24d12fea`; its tree exactly matches tested head `d112baa8`.
All 20 checks on that PR passed, including the full supported-runner suite
(6,414 tests, 88 skips) and validator. Independent source review and the
automatic Codex review found no blocker.

The allocated native HTTP/SQLite/browser run on 29 October passed all 56 Grid
assertions and all 25 unchanged fixture journeys, with no generation submissions
or JavaScript errors. The sole console error was the expected stale-save HTTP
400. All 12 saved wide/phone Grid captures were inspected on 31 October; no
blocking visual defect was found. Frozen plan bytes, exact large seeds, Reveal,
Pair fallback, failed/multiple outputs and unsaved drafts are covered. The
131.271-second run ended with no owned processes remaining.

This supersedes the pending qualification below. Proof is scoped to `d112baa8`,
not later changes on main. Logs, source archive, images and the final receipt are
preserved outside Git in the flagship-capacity `studio-comparison-grid` delivery;
PR #1695 records the evidence. Refs #1204; remaining pair surfaces and registry
integration are separate. No live generation, art, licensing or assistive-
technology acceptance is claimed. [HUMAN_TODO.md](HUMAN_TODO.md) remains unchanged.


## 2026-11-01 - Anima Reference Adapter preset (PR #1885)

Preset `anima-ref-adapter` runs Anima base v1.0 with the Anima Reference Adapter v2 r64 LoRA through the
`ComfyUI-Anima-Ref-Adapter` custom node (pinned 99c222e), one reference picture and a scene-only prompt. Studio job
`953363be-06cc-49a2-84fb-9c7cbe3171ac` (prompt `03573334-76e7-48e0-97f0-4698fbc4ebc0`) completed in 40.0 s and its
output is pixel-identical to a direct graph run with the same seed. The agent-inspected image keeps the reference's
hair, clip, eye colour and outfit. Generated and agent-inspected only: not art acceptance, not licence clearance.
The adapter weights are CircleStone Non-Commercial v1.2; the existing `anima-base-v1-0` pin records different civitai
terms, which is left as is and listed in HUMAN_TODO for the owner. Receipts and the untested list:
[experiments/curated/anima-ref-adapter/README.md](experiments/curated/anima-ref-adapter/README.md). The preset needs the
custom node, installed in the primary ComfyUI and not part of this repository.

## 2026-10-29 — Ordinary comparisons in Review desk Grid (qualification pending)

The existing Grid now projects saved wording variants and numeric settings into
rows, and seed sweeps into columns, using only the frozen plan and requests.
Missing or conflicting evidence retains Pair. Stable anonymous aliases and the
existing Reveal, crop and assessment commands are preserved; revealed variant
wording is safe text in a Settings disclosure. Historical plans are not rewritten.

The missing wording and numeric/seed grids were reproduced before implementation.
All 13 focused Grid tests pass, covering the existing engine grid, exact large
seeds, anonymous reloads, failed/multiple outputs and ambiguous-evidence fallback.
The broader Review desk suite passes 69 tests with one skip, and all 21 frontend
handoff checks and the repository validator pass. The shipped frontend harness
passes. The extended native HTTP/SQLite/browser
journey and full supported-runner gate are prepared, not yet executed for this
head. Qualification receipts live outside Git and will be linked from the PR.
Refs #1204; other pair surfaces and use-case registry integration remain open.
No generation, live model, art, licence or assistive-technology acceptance is
claimed. [HUMAN_TODO.md](HUMAN_TODO.md) remains unchanged.

## 2026-10-29 — Two wordings at one captured seed

The comparison dialog offers **One setting / Two wordings**. The wording route
prepares exactly two positive-text variants through the existing production API,
with a shared fixed seed, recipe, references, negative text and other controls.
It shows the two-run allowance and shared reservations before preparation; Start
comparison remains explicit. Mode switches retain both drafts, and late planner
or preparation replies cannot replace the current draft.

The focused production, planner and frontend checks pass, including saved graphs
whose only differences are the positive-text bindings, maximum 64-bit seed
identity, frozen reference bytes and zero generation submissions. One independent
source review found no confirmed blocker. The full supported-runner suite at
`5fc669ee` passed 6,409 tests with 88 skips, followed by the repository validator.
Native browser/journey qualification and final-head check status are recorded on
[PR #1693](https://github.com/Chris0Jeky/local-asset-studio/pull/1693). The initial
Windows recovery-shelf pointer interception is tracked in #1694. No live model,
rendering or artistic acceptance is claimed.
See [comparison instructions](docs/PRODUCTION-WORKSPACE.md#compare-two-wordings)
and the unchanged [owner actions](HUMAN_TODO.md).

## 2026-10-29 — Review desk engine-by-seed grid

Prepared Review desk sessions can switch between Pair and Grid when every saved
stage records engine and seed metadata. Stable anonymous row/column and candidate
aliases hide provenance until the existing recorded Reveal action. The grid
retains every output and distinguishes unsuccessful, unstarted, empty and absent
positions. Selecting an image uses the existing crop and revisioned assessment;
focused K/W/X saves preserve notes and stale conflicts preserve local drafts.
Large seed identities and displayed evidence JSON retain their exact digits.

The real HTTP/SQLite browser journey passes all 30 assertions: blind projection,
recorded topology, multiple outputs, legacy fallback, reload/Reveal, scope and
media refusals, draft/focus preservation and shared crops. Inspected captures
show all three rows below the desktop toolbar and readable multi-output cards
at 390px. Its sole console error is the deliberately rejected stale save at the
exact expected review URL; there are no JavaScript errors. All 25 existing
fixture UI journeys pass with zero page errors or generation submissions.

The 156 focused Review desk/HTTP/frontend tests and 21 frontend handoff tests
pass; the final bootstrap/diagnostic regressions also pass. Independent review
found and reproduced public-session axis-order inference; ordering now includes
the existing frozen evidence digest hidden until Reveal. Scoped verification
found no remaining blocker. Repeated-run output association is tracked in #1692.
The unchanged supported-runner workflow runs the full suite and validator;
consult PR #1691's current-head results and Git for complete qualification and
merge state. `tests/review_matrix_browser.py` reproduces the synthetic journey.

This advances #1204 without closing its wider setting-axis, other-surface and
use-case registration scope. See [Review desk](docs/REVIEW-DESK.md). Art, licence,
runtime and assistive-technology acceptance remain separate;
[HUMAN_TODO.md](HUMAN_TODO.md) remains authoritative and unchanged.

## 2026-10-29 — Scene working packs (hosted qualification pending)

Saved Scene briefs now offer **Download working pack** through the existing
ZIP exporter. The manifest carries direction, role notes, explicit empty slots,
selected identities, review labels and file/recipe hashes. Duplicate bytes are
stored once. Revision, Workspace, collection, privacy, Trash, path and current
byte checks refuse stale sources; interrupted writes leave no partial ZIP.
The browser requires saved wording and discards delayed downloads after a view,
privacy or Workspace change. Packaging changes no source or review state.

Ten focused working-pack tests, all 23 scene tests, 21 frontend handoff tests
and six existing Library export tests pass, including real ZIP bytes, a Windows
junction refusal and changes during export. The shipped UI passes 27 real
HTTP/SQLite/ZIP browser assertions and all 25 existing fixture UI journeys,
with zero page errors. Exact downloaded source/recipe bytes, saved role mappings,
unchanged review state, dirty/stale refusal, context cancellation, 390px layout
and keyboard download are proved. Independent review found no blocking defect;
long filename extensions (#1687) and stale cancellation status copy (#1689) are
tracked non-blocking follow-ups. The existing picker race (#1686) is unchanged.

The local full suite ran 6,395 tests in 841.945 seconds: 127 skipped and six errors
at symlink creation in two unchanged privacy test modules. Independent file and
directory probes reproduced missing Windows privilege (`WinError 1314`) without
Studio. This local full run is not green. The validator passes (94 graphs,
189 pinned assets, 4,656 tracked paths). Supported-runner exact-head CI remains
the full qualification boundary; consult the PR checks and Git for merge state.
See [Scene briefs](docs/SCENE-BRIEFS.md) for the journey and proving commands.
No generation, render, licence, art or native creative acceptance is claimed;
[HUMAN_TODO.md](HUMAN_TODO.md) retains those owner decisions.

## 2026-10-29 — Workspace scene-brief integration (qualification pending)

The [Scene briefs route](docs/SCENE-BRIEFS.md) integrates the six-slot brief into
the real Studio shell and existing revisioned card store. Candidate selection
uses actual paged Workspace records and checks ID, hash, metadata revision,
type, privacy and collection membership. Full-editor look preparation and Scene
editor source handoff reuse existing owners; neither submits a job or render.
Unsupported sprite/audio/3D preparation remains explicit. Regular-only storage,
same-tab draft recovery, conflict retention and corrupt-data refusal are part of
the initial boundary.

Thirteen focused storage/frontend checks, 66 existing look checks, eight existing
shell checks and 24 native browser journey assertions pass. The isolated journey
uses shipped UI and real SQLite/HTTP owners with synthetic records. It proves
two-tab conflict retention, lost-response reconciliation, candidate paging,
replacement/restore, preparation/return, storage refusal, corrupt recovery,
privacy transitions, keyboard use and a 390px layout. The independent review's
new-draft discovery defect is fixed and reproduced by the browser check.
The full local run exercised 6,362 tests in 954.330 seconds: 127 skipped and six
errors, all at Windows symlink fixture creation (`WinError 1314`) in two unchanged
privacy test modules. Independent file/directory probes reproduce that missing
host privilege without Studio code; this local run is not green. The repository
validator passes (94 graphs, 189 pinned assets, 4,648 tracked paths). Independent
review and its scoped fix/visual verification are complete. Consult the current
PR's exact-head checks for supported-runner qualification and Git for merge state.
No runtime, model, generation, native render, art or licence acceptance occurred.
`HUMAN_TODO.md` remains unchanged.

## 2026-10-29 — reviewed Archive for agents (qualification pending)

Adds bounded Archive preview/apply/recover through Python, CLI and MCP, reusing
the existing Workspace HTTP/SQLite owner. Persisted review evidence binds explicit
IDs, scope, request identity and metadata revisions; apply requires the exact
inner plan hash. Missing targets and stale edits refuse the batch. Unknown replies
retain the original plan and recover without automatic writes or revision refresh.
Read mode exposes preview/recover; author/execute may apply. Original media,
privacy, Trash and unrelated metadata stay untouched. See
[agent Archive](docs/workflow-studio/AGENT-ARCHIVE.md).

Initial local evidence: 15 client and five bridge tests pass against real
HTTP/SQLite, including dropped acknowledgements, private scope, false no-op
receipt refusal and bounded current metadata. Optional SDK is absent locally;
Linux/Windows actual SDK/stdio and final-head full-suite CI remain required.
This dated entry is not merge approval; the PR records later qualification.

The independent Lantern Marsh prototype and Archive closeout below are preserved.
Physical privacy migration remains #1678; broader agent parity remains #123.
No GPU/model run, runtime change, owner media, human creative/licensing acceptance
or `HUMAN_TODO.md` completion is claimed.

## 2026-10-29 — multi-asset brief prototype (synthetic, separate preview)

The [Lantern Marsh prototype](docs/prototypes/multi-asset-brief/README.md) connects
one editable scene brief to background, sprite, icon, video, sound/voice and 3D
slots. It reuses current collection/asset observation shapes and maps to existing
preparation owners. Replacement, retained context, explicit synthetic returns,
blocked/unsupported routes and remaining review gaps are navigable. It is a
standalone static preview, not a production Studio route or a new asset store.

Fourteen model checks, production-reader fixture validation and 27 actual browser
journey checks pass. Reload, keyboard, mobile/reduced-motion, storage refusal and
zero API traffic were observed. Final wide/narrow captures include the metadata
font correction. The skip-link context bug was reproduced and fixed;
[verification](docs/prototypes/multi-asset-brief/VERIFICATION.md)
records the exact scope. No generation, native export, deployment, licensing or
owner art acceptance occurred. Production integration and #313/#772 remain open;
`HUMAN_TODO.md` is unchanged.

## 2026-10-29 — Archive delivery and documentation reconciliation

Reversible logical Library Archive is implemented in
[PR #1681](https://github.com/Chris0Jeky/local-asset-studio/pull/1681).
Its reviewed code head is `3bd671cf13285e3a5146fb4de904a899ea22816a`, tree
`5b3a24b91710534610abd86833fcfb1f36aa724e`. Final-head Archive run
40791152077 passed Linux and Windows with 28 native checks per platform,
26 Archive contracts and the two installed-SDK/stdio cases. The ordinary-open
Archive-label review finding is corrected and its causal regression is retained.
Local final-tree asset tests: 238 pass; validator: 94 graphs/bindings, 189 pinned
assets, 164 LoRA names and 4,628 tracked paths. Counts overlap.

**The PR's final qualification record owns the current full-suite and merge
status.** The dated pending entries below remain historical implementation
snapshots, not evidence that later qualification did or did not finish. This
entry does not turn a pending full-suite run into a pass.

The [private-creation guide](docs/PRIVATE-CREATIONS.md) now distinguishes Archive,
Trash and privacy and links the [Archive guide](docs/ASSET-ARCHIVE.md), removing
its superseded statement that Archive is unavailable. Archive does not move or
delete bytes or free disk space. Completed-run privacy migration remains #1678;
agent mutation parity remains #123. No model/GPU work, owner workstation restart,
creative/licensing acceptance or `HUMAN_TODO.md` decision is claimed.

## 2026-10-28 — reversible Library Archive (qualification pending)

The first #1678 slice adds logical Archive independent of privacy and Trash,
with existing atomic revision/receipt ownership, active/archived/all filtering,
retained off-page selection and unsaved editor wording. It moves no files and
preserves IDs, lineage, reviews and collections. Bounded SDK/CLI/MCP reads expose
the filter without adding mutation authority. Current recovery/conflict metadata
names Archive state separately from historical receipts.

See [Archive guide](docs/ASSET-ARCHIVE.md) and
[causal implementation record](docs/superpowers/plans/2026-10-28-logical-archive.md).
Local focused Archive tests, existing Workspace/privacy/recovery contracts and
the repository validator pass; renderer/bridged-HTTP browser checks are explicitly
not native storage acceptance. Fresh Linux/Windows and full-suite gates remain
required. Completed-run privacy migration, physical relocation, agent write parity
and owner workstation/art/licensing acceptance remain open.

### Prior continuation closeout (supersedes pending entries below)

Private-session #1677 and collection discovery #1680 are merged in main
`3392d27bf0fa8ce5305bcc2c3a88009a33d87114`, tree
`dc2c2606338d4ac29061a5d08347f80927857926`. Their final PR records contain
completed hosted qualification: private-session full suite 6,302 total / 82
skips, final collection slice 6,320 total / 82 skips, no failures, and native
Linux/Windows gates. The collection record retains an initial Windows loopback
setup failure and one successful identical-head retry. The earlier entries below
remain historical evidence, not the latest status of those merged slices.

## 2026-10-28 — bounded collection discovery follow-up (qualification pending)

Added `collection_page` to the read-only agent/MCP surface plus a strict Python
SDK/CLI over the existing collection page owner. Agents can discover stable IDs
and privacy-scoped counts before requesting members; no automatic pagination,
retry, metadata write, file move or generation. Default reads remain Regular.
Local collection suite: 68 tests pass. Workflow suite: 445 exercised, 13 optional
SDK skips, no failures. The two new real MCP tests require hosted Linux/Windows
qualification; this entry is not merge approval. See
[collection discovery](docs/workflow-studio/COLLECTION-DISCOVERY.md) and its
[implementation evidence](docs/superpowers/plans/2026-10-28-collection-discovery.md).
Archive/completed-run migration (#1678), organization writes and broad agent
parity (#123), and owner artwork/workstation acceptance remain open.

## Private creation qualification resumed — 28 October 2026

PR #1677 resumes from its published `901e9ae3` head. Two accepted disclosure
findings are corrected: mixed-ID generic job reads and absolute-form targets that
bypassed the composed private-workflow gate. Make now verifies migration storage
before retiring recovery bytes, retains a page-only draft on quota refusal, and
honors explicit finder choices without a main-page reload or regular preference
write. Windows display paths and three native-driver fixture ownership gaps are
corrected without relaxing the corresponding production guards.

Local proof: 106 privacy contracts, 27 Make Node contracts and 54 Workshop renderer
cases pass. Native loopback Chromium navigation is locally policy-blocked; fresh
hosted Linux/Windows qualification and the full-suite gate remain required before
merge. The [causal qualification note](docs/verification/2026-10-28-private-creation-qualification.md)
separates executed checks, retained failures and pending acceptance. Main's #1676
documentation and both independent October 26 ledger entries below are preserved.
No GPU generation, installed-host change or owner art acceptance was performed.

## Private creations and interruption recovery — 26 October 2026

The [private-creation slice](docs/PRIVATE-CREATIONS.md), tracked in
[#1673](https://github.com/Chris0Jeky/local-asset-studio/issues/1673), adds a tab
session default, an override for one unfinished creation, and Regular/Private/All
browsing. Private image runs, uploads, snapshots, thumbnails and exports have
separate roots. Default HTTP/SDK/MCP reads hide private work; stored classification
and read scope remain distinct. Unsupported advanced private workflows refuse
before side effects. This is local visibility and organization, not encryption or
secure deletion; the shared catalogue and external engine copies remain explicit.

Make picture drafts now retain source identities, wording, pose and style choices
across same-tab reload. Full editor import persists the adopted draft. Conversion
checks the exact saved bytes before removing this tab's regular copy, preserving
a newer draft from another tab. Library recovery is scoped by view; collection
recovery follows its classification. Private/All recovery uses bounded tab storage
and does not populate the regular persistent IndexedDB shelf.

The integrated native snapshot at `0af8d6a` passed **36 creation checks and 28
recovery checks**, with unchanged served hashes, no page/HTTP-handler faults and
one inert job acknowledgment. Subsequent causal review fixed every continuation
attachment sibling (20 JavaScript checks), private catalogue/family/worker-health
projections (16 checks), and runtime node schema filename disclosure (7 checks).
The schema projection preserves the internal execution cache and locks retained
job inspection against concurrent admission. Exact final-source full-suite and
Linux/Windows browser qualification belong to the linked PR's head checks.

The [ten measured journeys](docs/ux-qa/CREATION-JOURNEYS-2026-10-26.md) pass without
model generation. Restoring interrupted Change/Combine/Restyle drafts avoids 3–6
re-entry inputs; the normal journey input counts stay unchanged. The privacy bar
recovers about 80 desktop pixels and 53 mobile pixels while retaining visible,
keyboard-reachable choices. A [fixed adult-character owner trial](docs/ux-qa/OWNER-ANIME-TRIAL-2026-10-26.md)
now separates human effort, system waits and artistic scoring; it is proposed and
unrun. Owner artwork, licensing and configured-machine items in `HUMAN_TODO.md`
remain open. Completed-run conversion and a distinct archive state remain future
storage work; agents must not implement them by changing an asset label alone.

## Engineering integration closeout — 26 October 2026, 21:54 GMT

The reviewed continuation is merged through #1675 at
`928df102faa524958892830bc8f63819318fab92`. The [integration record](docs/verification/2026-10-26-integration-closeout.md)
maps each exact head, tested tree, actual merge and retained failure. Earlier
entries below remain evidence for their own source and date; their pending
qualification statements are superseded by this dated closeout.

- **Recovery:** #1659 merged the transactional IndexedDB shelf, explicit legacy
  migration/quarantine and close/reopen/export/import qualification. Native Linux
  and Windows each passed 54 UI and 14 transaction checks, including browser-owned
  200% zoom. Issues #392 and #825 are complete. #1664 retains historical refusal
  explanations beside the exact pending command; 32 native checks passed per OS.
- **Library:** #1660 completes #1627: atomic asset/collection observations,
  deliberate page retention, unavailable-record reporting and off-page consumers.
  Native qualification covers 205 actual temporary SQLite assets, cross-page
  selection and explicit 20/5 same-run pages; all 15 checks passed.
- **Agent readers:** #1665 adds MCP history, comparison and revision export through
  the existing typed client, with a 1 MiB raw-body bound, strict duplicate-key
  decoding and exact revision continuation. The mandatory official-SDK lane ran
  all 17 reader cases on each OS without skips. #123 and #395 retain broader work.
- **Finishing and readiness:** #1656/#1658 qualify source video-track bounds and
  decoded output coverage before successful AV receipts. #1667 completes #1661's
  missing/empty Qwen encoder investigation; #1672 closes the direct MOSS launcher
  gap. All three Qwen and four MOSS direct-launcher cases passed on Windows without
  skips. Disposable controls do not establish installed-host inference quality.
- **Evidence and CI:** #1666 supplies the missing synthetic owner fields without
  changing assertions. #1674 retains Guided navigation evidence before cleanup
  and bounds Bundle, UX and Linux Lifecycle installation. All four browser workflows (five jobs)
  passed on the hosted source. The original Guided timeout's cause remains
  unestablished; its synthetic held-image probe proves diagnostic ordering only.
  The additional #1675 correction handles Windows peer-abort response writes;
  causal controls retain unrelated errors, one read/response attempt and unchanged
  real SQLite data.

The final code qualification at `ce1cfe367277905c0e4104fbfa2d9a524bbbdf4d` passed **6,186 tests in
683.038 seconds, 81 skips, zero failures/errors**, with clean
lifetime shutdown and every recorded exit callback returning. Its tree equals
the final code merge. Validation checked **94 graphs/bindings, 189 pinned
assets, 4,568 tracked paths and 164 LoRA names**. The generated
[repository snapshot](docs/generated/REPOSITORY-STATE.md) binds these receipts to
that measurement source separately from its captured main revision. It is a
dated bounded queue, not live GitHub state.

The operating-model closeout for #315 refreshes current `STATUS.md`, preserves
the September assessment as history, applies the existing taxonomy/WIP policy to
the active queue and defines a bounded future ledger archive procedure. No archive
or automatic service was introduced. #177's measured resource qualification and
#393's remaining keyboard/focus/accessibility matrix are the next authored ready
slices. Configured-host resource work and the accepted-asset loop remain separate.

Concurrent #1668/#1670 and merged evidence closeout #1671 were preserved and
reviewed during integration. Their 42 completed image records and blind reread
of 12 existing images belong to that recorded study; this engineering continuation
submitted no GPU generation. The MOSS closeout gains a dated clarification of the
raw receipt's inherited five-job scope label; raw receipts and hashes are unchanged.
Nine follow-up renders and eight Kromoss comparisons remain unrun. #1662 retains
its external pinned-transfer dependency; `HUMAN_TODO.md` retains the first-hand UX,
art acceptance and MOSS Make-look decisions without inferring new answers.


## Owner-requested session closeout — 26 October 2026

The intake-test repair merged as [#1670](https://github.com/Chris0Jeky/local-asset-studio/pull/1670)
(`f7ed2dd0`), closing #1669; final-head hosted proof is 6,113 tests / 79 skips /
1,005.191 s, with clean lifetime shutdown. Three Tifa follow-up jobs then completed
and were inspected, giving **42 distinct completed images** across the session.
All three new images have exact recipes, output hashes and agent pre-reviews.
The owner requested finishing/saving the work and closing, so the remaining nine
follow-up jobs were never submitted. The eight Kromoss comparisons remain NOT RUN.

An independent blind reread of 12 existing images is also saved: Mikko's style
direction repeats, while the earlier Impasto penalty does not; garment adherence
and ordinal-score/rater limits remain explicit. This adds reviews, not renders.
[The closeout record](experiments/curated/moss-study-20261026/closeout/README.md)
retains raw judgments, the frozen mapping, exact source pins and remaining plan.

The standard supervised foreground Studio route succeeded after the detached
launcher refusal. No guard was bypassed. Resource pressure during the three-job
batch prompted stopping the finite controller; all three submitted jobs completed.
The owned idle MOSS PID 41400 was then stopped, releasing cached RAM; no foreign
process was touched (MCP report: zero proven orphans). After verifying all 42 jobs
terminal, Studio PID 14368 ended through its supervised session; ports 8191/8198
are free. Private full-size evidence and galleries stay on E:, original ComfyUI
outputs remain intact, and `HUMAN_TODO.md` art/Make decisions remain open.

## Reference intake test waits for admission release — 26 October 2026

From merged `5a1720bb`, the EOF/reference-command regression now waits up to five
seconds on the intake semaphore after each HTTP response, matching the bounded
client timeout. Receiving the response does not prove the handler's `finally`
release has run. Both refusal and successful-command probes retain their leak
assertions; no production handler or shared transport behavior changed.
The controlled response-before-release schedule fails before the test fix and
passes afterward (all four actions, eight bounded probes). Removing the actual
handler release in memory still fails the EOF leak assertion. The ordinary seven
reference-command tests and four composed-body transport tests pass. Proof scripts
and receipts are in `.runtime/intake-test-sync-20261026/`, copied to the private
E: study evidence before retirement; this repairs the test race tracked in #1669.
No generation or subjective `HUMAN_TODO.md` decision was performed by this slice.

## MOSS adapter and character qualification — 26 October 2026

Starting from `d89b36f3` in an owned worktree (later integrating `b4515ca7`), the
finite MOSS study completed **39 jobs / 39 unique prompt IDs / 39 distinct images**:
24 original-adult adapter comparisons and 15 Tifa/Yor/2B recognition, style, pose
and fuller-bust variants. Every image has an exact recipe, source hash and
full-image/face/hand agent inspection; six also have an independent second judgment.
[Results and next plans](experiments/curated/moss-study-20261026/RESULTS.md) contain
all IDs and limitations. Primary agent verdicts are 17 keep / 22 fixable, with
visible labels, not owner acceptance. Private full-size evidence and the complete
static gallery remain at `E:/local-asset-studio-labs/moss-20261026/evidence/`.

Mikko 0.9 gives the clearest graphic style change in this sample; the Reverse
trigger effect is subtle at 0.9 and Impasto 0.25 adds no clear brief-quality gain.
Tifa/Yor name-only recall is strong, while 2B needs explicit anchors and still
misses opaque chest coverage. All three seated variants cross knees rather than
ankles; body-wording response is uneven. This demonstrates learned associations,
not training-image membership. Three executed recipes are saved, and `moss-t2i`
is execution-qualified for the tested 30-step settings. No Make look was added.

The MOSS readiness guard now refuses a missing/empty text-encoder implementation
before stopping a healthy backend (red regression reproduced; 48 safety tests and
175 server tests pass). A missing browser-fixture family route was repaired:
three fixture tests and all 25 browser journeys pass with zero page errors, server
tracebacks or generation submissions. Final full-suite proof: **6,109 tests,
82 skipped, 1,061.452 s, exit 0**, with configured FFmpeg/ffprobe on PATH. An earlier
Windows catalog-encoding failure was corrected by preserving the original JSON
escape policy (16 focused checks pass). The integrated AV base's affected suites
pass 31 + 41 (one skip) + 3 tests. A fresh independent review found no blockers in
the code/config changes. The latest validator and publication receipt travel with
the milestone closeout; these suite counts describe the tested source snapshots.

Initial PR CI caught the shared family fixture hiding legacy lineage buttons.
The response is now opt-in for the deeper journey fixture; its new unit test failed
before the fix, then four fixture tests and 48 asset-detail checks at both 0 and
400 ms delay pass. A separate recovery-layout race was reproduced with a detached
card and corrected by atomically reading the current DOM, retaining all layout
assertions; three viewport cases pass. Scoped independent round-two review is clear.
These test-only fixes use focused proof; they are later than the full-suite snapshot.

Kromoss update 11000 source identities are pinned, with an unverified preset and
eight **NOT RUN** comparisons. DMD2 downloaded and checksum-verified, but its
checkpoint remains 2,587,306,298 / 5,413,698,958 bytes after three short transfers;
the earlier revision's partial was preserved. [#1662](https://github.com/Chris0Jeky/local-asset-studio/issues/1662)
tracks the exact resume dependency; no unverified weight was installed. A 12-job
two-seed Tifa/Yor follow-up is saved, not submitted. The Qwen parallel readiness
question and mixed roster adult-version audit are separately tracked in
[#1661](https://github.com/Chris0Jeky/local-asset-studio/issues/1661) and
[#1663](https://github.com/Chris0Jeky/local-asset-studio/issues/1663).

All 39 jobs were complete and ComfyUI's queue empty before the owned Studio PID
29932 and MOSS PID 30520 were stopped after identity checks; ports 8191/8198 are
free. Four completed Production plans remain `awaiting_review`; no subjective
selection was inferred. Original ComfyUI outputs and the copied E: evidence stay
intact, shared packages were unchanged, and no paid credits were used.
`HUMAN_TODO.md` still owns art acceptance and MOSS Make-look wording/placement.

## Library completion and recovery acceptance — 26 October 2026, 16:08 GMT

The continuation reconciled the previous source archive against authoritative main
`7a89410d34c2580c3b9d47ffd806193e006d4069`, retaining the intervening HTTP-body and
framing corrections. PR **#1656** merged as `d89b36f32407482de99ddede5515a2f21919d872`
after the 6,107-test full suite and its actual AV render gate passed. Its merged
tree matches the qualified input-duration candidate.

The separate output fault was reproduced with a short video track hidden by a
full audio/container duration. PR **#1658** adds decoded-frame and video-duration
verification. Its first full hosted suite passed **6,110 tests in 1,002.623 s,
79 skips**, with clean lifetime shutdown and repository validation. Two dedicated
AV attempts were cancelled during Ubuntu package downloads before media tests;
that installation problem remains visible and is being corrected. Those cancelled
attempts do not qualify the output-render gate.

Recovery PR **#1659**, head `5640b01463d1d27f016dc89bd4d8b2c0f1bec5c8`, fixes import
focus and stale inspection/import completions across reopened dialogs. Its native
shelf protocol passed **50 checks on both Ubuntu and Windows**, including exact
pending-command export, cleared storage, fresh-tab import and GET-only historical
recovery. Genuine browser-owned 200% zoom was read back separately from CSS zoom.
Broader hosted checks and final merge qualification remain in that PR.

The Library completion candidate addresses #1627's remaining consumers, page
preservation, one-transaction collection bundles, unavailable detail rows and
browser fixture query drift. Local verification includes **48 new frontend
contracts**, **16 backend completion tests**, the existing read/client/HTTP and
recovery contracts, and a **15-check native journey over 205 SQLite assets**.
Same-run outputs use explicit 20-record pages; Combine, family and figure consumers
resolve exact off-page identities; unavailable records retain IDs/reasons without
inventing editable metadata. Independent review reproduced and corrected queue
completion, source-picker absence, malformed-text and escaped-title boundaries.
The reviewed mobile disclosure wraps at 390 px. Its published-head hosted checks
and actual merge-tree comparison remain required before closing #1627.

Detailed executed evidence and retained failures:
[backend](docs/verification/2026-10-26-library-read-completion.md),
[frontend](docs/verification/2026-10-26-library-frontend-completion.md), and
[recovery](docs/verification/2026-10-26-recovery-import-qualification.md).
The explicit integration order is #1658, then #1659, then Library completion.
The last-refusal explanation is a separate continuation of #393; its broader
accessibility acceptance remains open. #177 still owns broader memory/query-time
budgets. `HUMAN_TODO.md` decisions and art/model/runtime acceptance are unchanged.

## AV trims use the video track's duration - 26 October 2026

Starting from clean `7a89410d` (matching origin/main), with no open PRs, a synthetic
MP4 with one second of video and three seconds of audio reproduced a false-complete
render: 72 expected frames, but only 48 video frames (two seconds) in the three-second
output. Container duration included the audio tail. The shared probe now retains
video-stream duration; validation, scene intake and adding shots use that finite,
positive track extent. Unknown or ambiguous video extent is refused. No ComfyUI
submission or GPU generation was performed; all media fixtures are synthetic CPU work.

The final regressions fail with four assertions when container-duration selection is
restored in memory. The corrected AV suite passes 43 tests (three skipped); all 25
scene tests pass, as do the rendered AV demo, workbench CLI and repository validation.
The first complete run exercised 6,107 tests with 82 skips and one unrelated failure:
the backend writer-lock fixture did not signal readiness within five seconds. Its
isolated rerun passes in 0.382 seconds; no lock-exclusion assertion failed. An earlier
broad baseline was stopped to replace it with verification of the final source.
The unchanged full-suite rerun passes all 6,107 tests in 888.387 seconds (82 skipped),
including the previously timed-out fixture. No unrelated test or deadline was changed.
Receipts are retained locally under `.runtime/engineering-17/`; `HUMAN_TODO.md` is unchanged.

## Unambiguous HTTP request framing - 26 October 2026

The shared Handler now rejects duplicate Content-Length fields (including equal values),
comma-separated or non-decimal lengths, and every Transfer-Encoding field before dispatch.
Rejections return JSON 400 with `invalid_request_framing` and close the connection, preventing
body bytes or a pipelined request from reaching core or composed routes. A single decimal length retains leading-zero
and surrounding HTTP space/tab support; bodyless GET requests still work.

The clean starting worktree matched origin/main at `14cbcde6`; the only open PR (#1654)
covered incomplete composed bodies, not framing. Baselines passed 8 HTTP security and 4
production-storage integration tests. Raw sockets then reproduced malformed requests queuing
jobs with 201 responses. Disabling only the new parser method in a separate process produced
18 failing subtests across the regression group; its valid-request control passed.

The HTTP security suite passes all 13 tests; all 14 asset-read HTTP tests pass. The server
suite passed 175 tests before the space/tab compatibility adjustment, which has its own
red/green control. Repository validation passes 93 graph bindings and 187 pinned assets.
An initial full run completed 6,090 tests in 808.229 seconds with three failures: the new
rejection omitted the asset-read error code. The shared rejection now includes a typed code,
with a regression assertion. The final full suite passed all 6,090 tests in 907.923 seconds
(82 skipped). An earlier run was intentionally interrupted for the space/tab compatibility fix.
Logs remain local-only in `.runtime/request-framing/`.

PR #1655 merge review (26 October): both evidence entries were retained while resolving
the conflict with main's composed-body work. Adversarial raw-socket probes found that
a malformed header line could hide later framing fields from Python's header parser;
two probes returned 201 and queued jobs. The admission check now also rejects header
parser defects. Four new cases failed before that fix and pass afterward. Rejection
tests keep the client's write side open and require server EOF, proving connection
closure rather than relying on the client to close first. The final focused runs passed
14 HTTP security, 175 server, 12 prompt-project and four storage integration tests;
the merged seven-test composed-body and 14-test asset-read modules also passed.
A separate fresh-context security review of the final source found no blockers.
Repository validation and both diff whitespace checks pass. Full resource-lifetime
qualification passed: shard 1/2 ran 3,087 tests in 761.991 seconds (51 skipped),
and shard 2/2 ran 3,015 tests in 526.444 seconds (31 skipped). Together they cover
6,102 tests with 82 skipped. Both report no retained non-daemon threads or active
child processes; both lifetime wrappers exited successfully. All 11 recorded code
hashes still match the tested working tree. Receipts are local-only in
`.runtime/pr1655-finish/`. Conflict markers are removed, but the index remains
unmerged because this finishing task prohibits Git writes. Hosted CI and remote
review threads were not queried because network calls are prohibited.

No installed runtime was changed or generation submitted; no Git write or PR publication was
performed. The coordinator owns review, commit and publication. `HUMAN_TODO.md` is unchanged; creative, licensing and
owner acceptance choices remain open. The storage-fixture isolation candidate remains separate.

## Remaining composed command bodies — 26 October 2026

Six remaining composed readers now use the existing complete-body helper before
decoding commands: setup drafts, control previews, workflow commands, saved-run
commands, reference analysis commands and large-job resource preparation. This
changes HTTP admission only; it does not change job-state publication or Library
paging. EOF-short requests close without applying their valid JSON prefix.

Seven real-socket regressions first produced 12 failures, including committed setup
creation/replacement in real SQLite and calls reaching inert dispatch/service
doubles. With the fix all seven pass; rejected setup commands preserve the complete
database, including heads, history and receipts. Complete requests still succeed
with the original identity, and reference intake admission is released on refusal.
The 119-test seam run passed. The initial full suite passed 6,089 tests in 860.117 s
(82 skipped). Final-source lifetime shard 1/2 passed 3,116 tests in 662.747 s
(49 skipped), with no retained non-daemon threads or active child processes.
Lifetime shard 2/2 ran 2,980 tests in 880.462 s (33 skipped), with two errors in
unchanged tests: the shutdown probe missed its one-second startup deadline, and
native-export planning hit the 2 GiB free-space guard before its injected write
failure. It reported no retained non-daemon threads or active child processes.
Both modules then passed in isolation (13 and four tests); the drive measured
50.579 GiB free. Neither root cause is established. One unchanged shard recheck
passed all 2,980 tests in 682.536 s (33 skipped), with no retained non-daemon
threads or active child processes. Its 697 independent free-space samples ranged
from 50.552 to 50.577 GiB. Both final-source shards are therefore green across
all 6,096 tests (82 skipped); the earlier errors remain evidence, not dismissed
as flaky. All ten captured code-file hashes still match the qualification receipt.
Repository validation and diff whitespace checks passed.

Base: `14cbcde61d17b391a97050a31b9614c4c0e04897`. Raw logs, the source-hash receipt
and the serial lifetime runner are local-only in `.runtime/improvement-15/`.
Concurrent edits to `studio_prompt/project_http.py` and
`tests/test_prompt_projects_http.py` were preserved, not authored by this lane;
qualification includes those bytes. No installed Studio/ComfyUI service or model
generation was used.
`HUMAN_TODO.md` is unchanged; its owner choices remain open. Git writes, review and
PR publication belong to the coordinator for this worktree.

## Composed HTTP body completeness — 26 October 2026

Prompt dispatch, figure splitting and workflow-document routes now reject EOF-short bodies
before decoding or mutation. Four raw-socket regressions first failed: incomplete requests
compiled a prompt, created a document, appended a revision and created a split-figure asset.
They now pass, including real SQLite asset/receipt preservation and complete-request retries.
The 114 related prompt, document, figure and body-drain tests also passed. Independent
read-only review found no blockers and independently reran all four regressions successfully.

Full lifetime gate: shard 1/2 passed 2,868 tests in 487.431 s (33 skipped); shard 2/2
passed 3,212 tests in 501.428 s (82 skipped). Together they cover all 6,080 tests;
both reported no retained non-daemon threads or active child processes. The earlier
unsharded run completed 6,080 tests in 1077.168 s with one WinError 32 temporary-directory
cleanup error in `test_spoken_brief_exports`. Its unchanged 36-test module passed both
normally and under lifetime diagnostics in isolation; the cleanup cause remains unproven.
The failed fixture directory was removed and its absence verified. Raw red/failed/full-shard
logs and the review receipt remain local-only in `.runtime/composed-bodies/`.

Repository validation passed. No installed runtime or generation was used. Other composed
readers and ambiguous request framing remain separate follow-ups. `HUMAN_TODO.md` is
unchanged; owner creative and licensing choices remain open. Git writes and PR publication
belong to the coordinator for this worktree.

## Review workflow and download integrity follow-ups — 26 October 2026

Quick-check edits preserve keyboard focus, compare tag sets without false dirty states, and
explicitly load unobserved comparison answers before displaying them. Create-card counts use
confirmed metadata while retaining their loaded-page scope. Look attribution survives reviewed
setup history and same-recipe reruns; Make results show the existing layout diagnostic.
Mine/Agent filtering now runs before bounded pagination, so newer agent assets cannot hide
older personal results. Source choices retain selection and remain available on empty pages;
the broader #1627 remains open.

The grid browser's two reproduced sort/read races now wait for the matching page, including a
400 ms delayed-response case. Download failures retain complete recovery paths and cleanup
instructions, direct peers are checked before TLS, and the Linux/Windows intake matrix covers
the transport and publication contracts. Full-suite scheduling avoids duplicate PR branch-push
runs while retaining the suite, leak checks, provenance and validation gates.
Qualification also reproduced an existing early-bootstrap race (#1649): startup now waits for
its companion scripts, with a deliberately delayed-script browser regression. Restyle fixture
resets use a cloned synthetic source; actual copy actions retain native HTTP and error checks.

The [dated verification record](docs/verification/2026-10-26-review-workflows.md) separates scoped
local/browser evidence from published-head CI and merge-tree qualification. The separate
[download record](docs/verification/2026-10-26-model-download-integrity.md) preserves the Windows
rename-denial limit and corrects the alleged redirect-response leak as not reproduced. Prior
failed or timed-out runs below remain historical evidence; current gate results are recorded
on the qualified PR heads. No installed runtime change, model download or generation occurred.
`HUMAN_TODO.md` and its owner decisions are unchanged; #2 and the broader #1627 remain open.

## Quick review check follow-up - 25 October 2026 (#1211)

Dedicated character/portrait and background/environment presets now author an optional `review_set`.
The shared checks and Workspace tag validation include Character (face, outfit, silhouette, hands,
style) and Background (composition, depth, palette, clean). Combine keeps its transfer checks;
unmarked and unknown routes keep plain Create. Create recipe cards reuse the shared summary and
refresh with Library repaints. Their visible `Loaded checks` label scopes counts to pictures on
the loaded Library page, excluding Trash; these are not whole-Workspace totals.

Comparison number keys were already implemented by `daee33f78` at `app/static/production.js:388`.
The existing regression passed before this change; added coverage exercises both authored sets
through that same renderer and guarded keyboard-save path.

Before the fix, the new route and recipe-card assertions failed, and the five Workspace tests
reported one failure and one error because the new names were rejected. After the fix: eight
review-check contracts, five Workspace tests, the comparison contract, all 21 frontend handoff
tests, and JS syntax checks passed. All 25 fixture browser use cases passed with zero page errors
and zero generation submissions. A separate inert fixture passed 14 assertions at 1440 and 390
pixels, including card repaint and Library click/number-key checks; both card screenshots were
inspected. The UI detector reported no findings. Repository validation passed 93 graphs/bindings
and 187 pinned assets.

Full Python suite: 6,032 tests in 2703.129 seconds, FAILED with one error and 82 skips.
`test_gpu_lease.ServerLeaseTests.test_http_contract_acquire_report_refuse_jobs_and_release`
timed out reading `/api/backends` at `tests/test_gpu_lease.py:264`. Its HTTP client has a
five-second deadline; BackendManager snapshot still performs five real backend health probes
in this fixture. This is a plausible timing cause, not a reproduced diagnosis or a green gate.
The unchanged GPU lease module passed all 16 tests in isolation (9.946 seconds), and the exact
HTTP test also passed using HEAD's original Workspace code (one test, 5.187 seconds).
The lease test and backend snapshot are outside this issue and remain unchanged. Full-suite
qualification is unresolved; rerun `python -m unittest discover -s tests` before closing #1211.
These results cover the uncommitted diff over base `1aa48338f0f2aedd545bad6fcec1c4865a862849`.
Evidence stays in `.runtime/issue-1211/`, including the full failure and isolated baseline logs.
No installed Studio/ComfyUI runtime was changed or started, and no generation was submitted.
`HUMAN_TODO.md` and its creative, licensing and runtime owner decisions remain unchanged.
Publication and PR review belong to the coordinator; this worktree has no Git writes.

## Source-art licence records — 25 October 2026

Issue #1512's [dated licence evidence](docs/adaptive-studio/assets/LICENCE-EVIDENCE-1512.md)
records OpenAI output terms, the read Krea 2 Community Licence PDF, pinned font headers and
promo/README-cover trademark inspection. Atelier receipts link the terms without inventing
model IDs. The Recover fixture's three requested hero images match Anima, SDXL/LineAni and
Krea recipes and hashes; no Qwen-Image 2.1 output was identified. These are evidence records,
not publication/commercial clearance or new owner acceptance; `HUMAN_TODO.md` choices remain open.

Proof: the three source-art evidence tests first failed against the unchanged records
(18 failures), then passed with the fix. `python -m unittest discover -s tests` passed:
6,034 tests in 2,625.099 seconds, 82 skipped. `python scripts/validate-repo.py` passed.
The full-suite log is local-only at `.runtime/issue-1512/full-suite.log`.

## HiDream comparison preparation and native loading crash — 25 October 2026

Issue #2's explicit backend switching, visual workflows and initial eight-step
reference trial were already present. The missing same-seed 8/20-step comparison
now has frozen, template-pinned recipes and a regression test through Studio's
ticket binder. Both HiDream graphs passed the isolated endpoint's live schema
check, and an active-work switch to primary was refused without starting it.

The eight-step attempt retained job `9539f3a2-f0ed-5887-8ff0-c528297f1567` and prompt
`86d4c40c-dba4-4908-8ca5-79c07552b998`. The isolated process exited with native
access violation `0xC0000005` during model loading. Studio marked the job uncertain
after three failed history reads and did not resubmit. No output was inspected;
no completed-render timing exists. Neither 20 steps nor a new reference edit was
submitted. The [curated record](experiments/curated/hidream-step-comparison/README.md)
retains the attempt and remaining acceptance; #2 remains open. No installed package
changes were made. The Torch warning, historical primary transition crash and
owner choices in `HUMAN_TODO.md` remain unresolved.

The focused comparison regression passed after failing without the frozen
recipes; repository validation passed. The full offline suite was stopped after
1,506 seconds at its 25-minute budget without a final verdict. Its result is not
claimed green; `.runtime/issue-2-full-suite*` retains the log and budget receipt.

## Backend switch and readiness follow-up — 19 October 2026

[#1599](https://github.com/Chris0Jeky/local-asset-studio/pull/1599) merged as
`988a42b6230cd37be16976bee914a781825a5d26`, bringing this maintenance pass to eight merged PRs.
Its qualified head `e9f7260c9a7b2e904936569cf98bbd7f2b50b160` passed all 28 workflow runs:
5,778 tests on the branch and 5,795 on the current-main merge preview, each with 72 expected skips.
Native Windows passed all 44 state and 10 admission tests; Windows and Linux each passed 161 server
tests. Independent and automated reviews are clear, all three review findings are resolved, and
the actual merged tree equals the qualified preview. The PR links the exact logs and scope.

The accompanying UI follow-up projects the server's full work-refusal reason into Create, Make and
Models & setup. A saved/local selection mismatch disables Generate while retaining explicit Switch
as the repair. The existing polling loop can observe the hold clearing; it keeps stale-response
guards and preserves the prompt draft and focus. Snapshot and admission share a read-only policy;
neither observation nor a clean reservation refusal adopts a saved selection or authorizes work.

The integrated UI delta passed 57 state/admission tests and 47 backend, 13 Create and 16 Make Node
contracts. Its native inert fixture passed 16 checks at 1440 and 390 pixels with no page errors;
root independently exercised the four new refusal cases and inspected Create, Make and Models &
setup at both widths. Published-head checks and the UI merge disposition belong to its own PR.

Issue #1586 is now closed. #716 remains open with its completed BackendManager and Stop/Abandon
slices separated from multi-file saves, restart normalization, RuntimeRecovery, Production and
stronger platform durability. No installed runtime/model action or generation occurred, and
`HUMAN_TODO.md` and its existing owner decisions remain unchanged.

## GitHub issue maintenance — 19 October 2026

This maintenance pass started from GitHub main `40a17994971aa736b79dfc18190b515d48231839`
and reviewed the 135 then-open issues. The uploaded source was reconciled with GitHub before
publishing changes. These seven PRs were independently reviewed, validated on their published
heads and merged with merge commits:

| PR | Delivered change | Merge commit |
| --- | --- | --- |
| [#1592](https://github.com/Chris0Jeky/local-asset-studio/pull/1592) | Parallax uncertainty without a receipt points to visible Recent runs / Problems guidance. | `2b5a1badc2bf7674d45cb9f937a1c506e0391c91` |
| [#1593](https://github.com/Chris0Jeky/local-asset-studio/pull/1593) | MOSS keeps its host-commit gate at smaller canvases and refuses missing or empty extra-model-path configuration. | `11612fa2840618a047bc309d748b356b72bc7da8` |
| [#1594](https://github.com/Chris0Jeky/local-asset-studio/pull/1594) | Explicit same-reason Stop / Abandon retries re-publish loaded dispositions after restart before acknowledgment. | `aa957fa757c934c2893fb1e1c2b44b27e355d1b1` |
| [#1595](https://github.com/Chris0Jeky/local-asset-studio/pull/1595) | Runtime recovery gains bounded alternate-health checks, switch interlocks, actionable shared-state guidance and the actual bound Studio port. | `e24f842788fbb0ff40ac14233df323b3dea4021b` |
| [#1596](https://github.com/Chris0Jeky/local-asset-studio/pull/1596) | Revision-pinned Ming metadata distinguishes the official Layer F32 files from Comfy's BF16-named repack; historical missing raw evidence stays identified as missing. | `20d26e6ec1c2bb21ba1ae4fe198622dfe2e07023` |
| [#1597](https://github.com/Chris0Jeky/local-asset-studio/pull/1597) | Invalid new review tags stay editable, uncertain retries keep their original command bytes, and failed saves do not advance the review queue. | `535f91854da22ccc26aec4abb57476830913caf4` |
| [#1598](https://github.com/Chris0Jeky/local-asset-studio/pull/1598) | The eviction guard preserves unknown external VRAM, applies a declared bounded adjustment and validates source capacity before subtraction. | `8f22ce3956f482adc596c8366addaa2728412378` |

The runtime ownership follow-up [#1599](https://github.com/Chris0Jeky/local-asset-studio/pull/1599)
adds a versioned Studio-process owner, coordinated state publication, conclusive dead-owner
reconciliation and an explicit exact-record inspection flow. Live, reused or unobservable owner
identities remain protected. An uncertain terminal publication can be settled only by the same
inactive manager holding its exact attempted digest; resolution preserves the saved outcome and
selection. Missing process-observation dependencies leave ownership unknown. This migrates the
BackendManager writer, not the historical global writer or a universal runtime-launch lease.
Its final published-head checks, review and merge disposition are recorded on that PR.

Verification includes causal fault tests, Linux and Windows hosted checks, and native inert browser
journeys. The #1598 head and merge preview each passed 5,734 tests with 72 expected skips plus the
93-graph / 187-pin validator; its actual merged tree equals the tested tree. The #1597 browser runs
passed 48 scenarios, 19 reload cases and two intentional fault probes. The runtime resolution flow
was exercised and visually inspected at 1440 and 390 pixels. Local full-suite attempts affected by
shared disk pressure are not pass evidence; the PRs link the qualifying hosted runs.

Issues #1591, #1589, #1324 and #983 are closed. Remaining work is kept concrete in #716 (other
publication owners and platform durability), #1211 (the wider review workflow), #1213 (the Krea
adapter-stack continuation), #1234 (the inline CPU finishing path) and #361 (request-level image
allocation). Existing owner answers and the waived Task Manager check are preserved.

No installed ComfyUI was modified or launched, no model weights were downloaded, and no generation
was submitted in this pass. The GPU extension's workstation activation and eviction behavior,
Ming tensor/header equivalence, model quality and owner creative acceptance remain unmeasured.
`HUMAN_TODO.md` is unchanged. The overnight runtime and art results below predate this maintenance
pass and are not new execution evidence from it.

## Overnight coordinator session - 19 October 2026 (goal-first UX, MOSS, wrap-up)

Executed: 52 PRs merged from 02:48 UTC (#1530) to 10:33 UTC (#1588) on 19 Oct, per `gh pr list --state merged`; #1578, #1582 and #1587 were approved and in the merge queue when this entry was written. Each one went through CI, one independent review or a clean Codex outcome, and a 3-minute aging floor, and was merged by the coordinator through `estate_merge.py`; none was squashed. 17 issues were closed as completed with evidence: 97, 204, 252, 282, 364, 384, 388, 552, 641, 661, 923, 1219, 1220, 1525, 1566, 1570, 1584. Sources: `gh pr list --state merged --search "merged:>=2026-10-18T22:00:00Z"` and `.runtime/closeout-20261019.md`.

- **Make (goal-first).**
  - The flagship anime journey (pick a look, switch model, add two LoRAs, Generate) went from 8 clicks plus 2 typed to 6 clicks.
  - Changing outfit, pose or style from a result is one press, down from two.
  - A 4-picture result card shows 29 buttons instead of 62.
  - Other additions: import inside Make, the Quality choice (Draft / As made / Fine, with the Anima turbo Draft), Refine 1.5x, honest estimates, and the K/X keys.
  - Measured with fixture and preview Studios. `docs/UX-USE-CASE-MATRIX.md` and `docs/ux-qa/GOAL-FIRST-REWORK-2026-10-19.md` hold the details.
  - Agent UX judgements are logged in `docs/REVIEW-BACKLOG.md` with how to reverse each one. None is owner acceptance.
- **Review vocabulary.** The words are Keep / Needs work / Not this, with keys K / W / X and a Library filter named Kept. The stored values are unchanged (#1579, #1581).
- **Runtime recovery.** A preview Studio sharing `config/local.json` relaunched the main ComfyUI four times while MOSS ran on 8198 (#1584). Since #1585, a Studio on a non-default `--port` doesn't autostart recovery, and recovery never starts a backend while another is active or a switch is in flight. Follow-ups are in #1586.
- **MOSS-Image (#1575).**
  - An isolated backend on 8198 (ComfyUI v0.42.1), the `moss-t2i` preset and pinned weights.
  - Lab evidence: 70 receipts and 70 judgement rows (66 keep, 2 fixable, 1 reject, 1 skipped).
  - Speed: the first cold job took 123.5 s; warm 1024x1536 jobs take 53-106 s.
  - A kohya sd-scripts LoRA trained on Base int8 (136 steps, 10 min 13 s) loads on SFT. The caption prefix carries most of the anime effect.
  - #1575 merged at 10:10 UTC, after a fresh-context code review with no blocking findings; #1589 tracks its one MEDIUM. See `docs/MOSS-IMAGE.md` and the MOSS section below.
  - The MOSS look for Make is parked on branch `ux2/make-moss` (pushed, no PR): merging main breaks `tests/make_followups.cjs` (it passes on the branch alone and on main alone). Whether Make gets this look is the owner decision `moss-look-1019` in `HUMAN_TODO.md`.
- **Kromoss** (`lodestones/Kromoss`, a full fine-tune of MOSS-Image-Base under Apache-2.0, released 19 Oct): **not proven.** The int8 download stopped at 3.42 of 5.41 GB (`models/diffusion_models/kromoss_int8_convrot.safetensors.part`, resumable with `python scripts/fetch-hf.py --repo lodestones/Kromoss --path diffusion_models/kromoss_int8_convrot.safetensors --dest-folder diffusion_models --name kromoss_int8_convrot.safetensors --resume`). Nothing was loaded or rendered.

Not verified this session: art acceptance of any lab or Make picture; a real MOSS switch from Make; the Kromoss A/B; licence clearance for the Civitai style adapters. Open owner items are in `HUMAN_TODO.md`; no item was ticked.

## MOSS-Image isolated backend - 19 October 2026

MOSS-Image SFT (OpenMOSS, 5B DiT, Apache-2.0) runs on the RX 9070 XT through the new isolated `moss` backend (ComfyUI v0.42.1 checkout, own comfy-kitchen 0.2.39 overlay, port 8198, models read from the main library): int8 ConvRot gave a normal picture on the first job (123.5 s cold, 1024x1536, 30 steps), not the black image feared from an open ComfyUI report. 70 jobs, all completed, 70 receipts and one judgement row each: 66 keep, 2 fixable (techwear framing; the cel LoRA without its caption prefix), 1 reject (photographic close-up against an anime brief), 1 skipped (a youthful-reading adapter). A LoRA trained on this PC (kohya sd-scripts on MOSS Base int8, 136 steps in 10 min, 34 pictures) loads and changes pictures, but its caption prefix does most of the anime work; a longer second run and the Kromoss model (download stopped at 63 %) are not verified That includes 9 of 9 keep over three adult scenes x three seeds, 9 of 10 costumes, JSON layout boxes and in-picture lettering working, the 4-step adapter rendering in 4-8 steps and seven civitai MOSS adapters tried. Close-ups drift photographic unless the brief carries anime tags. Agent verdicts, not art acceptance; adapters keep their own terms. [Guide and results](docs/MOSS-IMAGE.md). Preserve ignored `.runtime/lab-20261019/`. No change to the primary runtime; Studio must be started from this branch until merged.

## GPU Look lab Round 7 - 19 October 2026

163 Studio jobs (161 lab-runner jobs plus the Make Quality Draft and Refine 1.5x pressed on the page; all completed, none failed or uncertain; all on the primary ComfyUI 0.35.0 backend) on adult SFW characters: family survey, seed reliability, settings and adapter grids, ten costumes, Krea trigger-text tests, drawn-skeleton poses, finishing passes, Klein pose and edit routes. Verdicts 119 keep, 39 fixable, 1 reject, 4 skipped. Pearly and One Obsession Anima mixes kept 12 of 12 each; steps 20/30/40 look alike; four Anima close-up faces read youthful and were skipped; the Krea corner trigger text appeared on 2 of 6 trigger pictures and 0 of 6 without; `wai-skeleton` followed only a hand-on-hip pose while the Klein 9B skeleton route followed 5 of 5; Klein Copy Pose leaked the pose picture's background 4 of 4; `anime-refine` at 0.22 shifted a knight's eye colour while 0.15 and 0.10 kept it. Make Draft: 28.7 s, turbo LoRA 8 steps; Make Refine: 68 s. Agent verdicts, not art acceptance. [Report](docs/looks/LOOK-LAB-2026-10-19.md), [what to use for what](docs/SETTINGS-KNOWLEDGE.md). Preserve ignored `.runtime/lab-20261019/`. No preset, look or runtime default changed; HUMAN_TODO.md unchanged (superseded by the overnight section above, which adds three open owner items).

## GPU Look lab Round 6 - 16-17 October 2026

Painted game icon wording repairs (#1498): 32 serial Studio jobs / 32 images (plus 5 never-sent queue-busy refusals) over four wordings, four objects and two seeds; strict KEEP control 1/8, no-frame words 2/8, object-first 3/8, object-first without "floating" 4/8 (round shield and unframed crystal 4/4, key 0/2 KEEP), item wording 1/5. No variant reached 3/4, so `presets/looks.json` is unchanged and "Tested well" stays off. Agent verdicts, not art acceptance. [Report](docs/looks/LOOK-LAB-2026-10-16.md#round-6-wording-repairs-for-the-painted-game-icon-1498), [curated entry](experiments/curated/lab-round6-20261016/). Preserve ignored `.runtime/lab-20261016f/` (full-size PNGs and per-job JSON).

## GPU Look lab Round 5 - 16 October 2026

22 serial jobs / 23 files (one mask): 13 KEEP, 9 FIXABLE; Anima face buttons use the same WAI repaint, Petiflow loses softness, upscales are neutral, restyles retain pose with drift, new icon strict KEEP 1/6 (one item 6/6). [Report](docs/looks/LOOK-LAB-2026-10-16.md#round-5-finishing-chains-restyle-tweaks-and-game-icon-reliability).

61 Look tests passed; final validator/audit results are in the report. Preserve ignored .runtime/lab-20261016e/; receipts/journal in docs/looks. HUMAN_TODO.md unchanged; first upscale admission 64.8%, round peak recorded in receipts. No commit/push or runtime change; coordinator owns integration.

## GPU Look lab Round 4 - 16 October 2026

21 serial jobs: 15 KEEP, 4 FIXABLE, 1 REJECT, 1 skipped; Anima Copy Pose 3/3 per pair, Z-Image/Krea both-item candidates, Petiflow medium 2/2 and full body 1/2 KEEP. [Report and exact controls](docs/looks/LOOK-LAB-2026-10-16.md#round-4-pose-reliability-other-source-families-items-and-framing).

Receipts/journal are in docs/looks; preserve/copy ignored .runtime/lab-20261016d/ before removal. 61 Look tests and validator pass; HUMAN_TODO.md remains open/unchanged. No commit/push or runtime change; coordinator owns integration.

## GPU Look lab Round 2 - 16 October 2026

Round 3: 36 jobs / 42 outputs; Copy Pose and face replacement kept both Anima sources; see [the report](docs/looks/LOOK-LAB-2026-10-16.md#round-3-poses-lora-pairings-game-items).
Receipts: [round 3](docs/looks/lab-2026-10-16c.receipts.json); Petiflow adapter additions neutral or harmful on one seed; neither item recipe qualified on both objects.
Evidence: worktree `.runtime/lab-20261016c/`; copy to the primary runtime directory remains sandbox-denied; coordinator owns preservation/commit; `HUMAN_TODO.md` unchanged.

Executed 28 further serial Studio jobs: all nine deferred Krea looks twice (18 jobs), then two fixed-new-scene seeds for each of five round-1 leaders (10 jobs). All completed; no failed, uncertain or repeated submission. Round 2 agent judgements: 17 KEEP, 8 fixable, 1 reject, 2 youthful defaults skipped. Combined lab: 81 jobs / 91 image files; 36 KEEP, 28 fixable, 14 reject, 3 skipped. Studio host_commit admission, explicitly authorized by the owner, was below 60% before all Krea submissions; actual Krea elapsed times ranged 341-2,205 seconds. No CIM probe, runtime restart/stop/reconfiguration, model download, commit or push.

New-scene KEEP rates (two seeds each): Petiflow 2/2, Night Shift 1/2, One Obsession 1/2, AniFox/Ringeko 0/2 (book lettering), Pearly 0/2 (separate instruments instead of one shared astrolabe). All 23 Make thumbnail sources served images; zero missing-source JPEGs were required, with inventory documented in examples/make-looks-20261016/README.md. [The report](docs/looks/LOOK-LAB-2026-10-16.md), appended journal and 81-job receipt manifest contain timings, rubric judgements, recipes/output hashes and ranked goal guidance. Both queues were empty at handoff. The coordinator owns integration; preserve ignored .runtime/lab-20261016/ and .runtime/lab-20261016b/. HUMAN_TODO.md creative/licensing choices stay open and unchanged. Focused Look tests and repository validation pass; full app/native/browser acceptance and licence clearance were not run.

## GPU Look lab - 16 October 2026

Executed 53 serial Studio jobs, all completed, producing 63 image files: 28 baseline jobs across 14/23 shipped looks, 18 single-variable improvement jobs, four additional anime-stack auditions and three OpenPose jobs. Agent judgements: 19 keep, 20 fixable, 13 reject, one youthful-looking output skipped. Nine Krea looks remain unsubmitted because the required CIM memory-admission probe is denied in this sandbox; no alternate-probe clarification was received. No failed/uncertain lab submission, download, installation, runtime change, commit or push.

No Look met the two-scene promotion rule; presets/looks.json is unchanged and no new Look or thumbnail was added. The five-configuration AniFox/Ringeko stack test tied within 0.3. A WAI OpenPose wording change to closed fists fixed the named glove defect at seed 2026101690 while retaining arm/stance control (job 9939e137-1213-4ef2-81c2-9f8bc3285851, prompt 79216f82-23a4-45cc-a217-dc2a4d9a97af, 64.52 seconds); this is one-seed body-pose evidence, not identity transfer or human acceptance. Full methods, all-look table, exact requests, scores, 63 output hashes and resume point: [Look lab report](docs/looks/LOOK-LAB-2026-10-16.md), journal and receipt manifest alongside it. Focused Look tests passed (38); repository validation passed with a process-local Git safe.directory setting. HUMAN_TODO.md is unchanged; art and licensing choices remain open. Existing uncertain/partial jobs are untouched; both services remain running by owner instruction.

## Motion perceptual repair R2 — 13 October 2026

Chris reported the delivered LAS clip looked entirely still. R1 timing tests
were green but visual delivery failed: the export kept train_enabled=false and
the tiny rain/reflection changes were below useful card-size visibility. The
retained live/decoded diagnosis confirms clocks ran and reduced motion was off;
this was insufficient amplitude and a missing enabled effect, not a frozen export.

The separate `20261013-v2-motion-readable-r2` sibling preserves every R1 file and
the accepted v2 static SVG bytes. It adds visibly falling native preview strokes
and enables an8-second one-way train passage in the demo. The discrete train
reset is fully outside the unchanged window clip; joinery remains stationary.
Complete normal-speed live/MP4 playback at320px is retained, with immutable object
geometry, readable-region tests and genuine all-still rejection. Final illustrative
exports are24fps/192frames/8seconds with enabled effects explicitly recorded.
Controls, reduced-motion still and hidden/offscreen pause remain tested. These
checks do not record human acceptance of R2 motion. No runtime/catalogue/precache,
dependency, budget, merge or deployment change; owner choices stay separate.

## Provisionally accepted v2 source and optional motion draft — 13 October 2026

The owner provisionally accepted the immediately displayed v2 LAS workshop and
Alibi lantern renders, plus the responsive LAS card: “Yeah, I guess these are good
enough for being SVGs.” This limited answer does not accept the later failed coarse
studies, pixel variant, licensing, runtime deployment or a merge. The proposed
vector-conversion pivot is stopped. Existing source files and archives are unchanged.

`docs/adaptive-studio/assets/production/20261013-v2-motion-preview/index.html`
is a separate source-only comparison: the exact v2 SVG remains script-free; an
inline copy receives restrained rain/reflection motion and an optional train
inside a stationary window clip. Initial pixels match the unmodified master in
the same inline browser context. Play/Pause, reduced motion, real offscreen
observation and 16-second loop endpoints pass 26 browser checks at 390/1440 px.
Hidden-document behavior is a DOM-contract probe, not physical-device proof.
No Studio/ComfyUI process, application file, catalogue, dependency, precache or
budget changed. Exact-head hosted qualification belongs to the draft PR; owner
choices in HUMAN_TODO.md remain separate.

## Optional Look reference pilot - 13 October 2026

An isolated main-based draft adds a folded display-only MA reference to the unchanged shipped Night Shift Look. Its 26,460-byte whole-frame WebP loads only on explicit preview opening; opaque copy, static rendering and missing-picture/forced-color text fallback keep preparation usable. Saved wording, Z2 lineage, recipe controls and revisions stay unchanged; edited/custom or put-away Looks get no automatic reference. No generation, activation, cap change, dependency, art reacceptance or deferral change.

At implementation 7e970293, the actual frontend with production static serving/Look listing/prepare and disposable SQLite passed 65 browser checks at 320/390/430/1536. HTTP delivery bytes/hash/MIME and native PNG pixels were inspected. Independent review exposed the initial production WebP 404, proved by a causal regression; the narrow exact-file route repair passed and was rereviewed without a remaining blocker. Eight Python contracts (including real existing peer media/wrong Host rejection), 15 frontend handoffs, five static-island contracts, 25 Node Look checks, both existing Look browser suites and all 20 use cases passed. Natural-entry/max-scroll/keyboard checks confirm existing clearance: caption can initially extend under the fixed dock on 320/390, but keyboard focus/settled Arrow keys and Tab expose text/controls without a layout-specific screenshot fix. The local full lifetime gate at 3aa41f21 timed out after 600.05 s while progressing through existing parallax tests; no assertion failure was reported before timeout. Final hosted full qualification remains required; budgets are unchanged. Details: docs/adaptive-studio/assets/production/20261013-look-preview/README.md. Physical/native/runtime performance and existing HUMAN_TODO licensing/art decisions remain open. No merge or deployment.

## 14 October 2026: public import and Export collision tutorial

Actual unpatched app f5b1a6af imports two pinned public Alibi derivatives, previews a run-owned pre-existing file explicitly labelled controlled collision, refuses the existing native destination without an attempt/overwrite, then completes a fresh native atlas export and exact ZIP download. The67.79s720p/24fps source recording has eight offline captions, complete normal-speed playback and actual390/1440px UI receipts. Sources: docs/adaptive-studio/assets/production/20261014-export-fixture-tutorial/README.md. No generation or editor/backend launch. Workflow remains blocked by a genuine unavailable installed-node schema (actualHTTP400); first-run/Continue prerequisites, repair/original-loop/44deferrals/parallax and HUMAN_TODO decisions are preserved. Accepted art/motion unchanged; no merge/deploy/runtime activation.

## 14 October 2026: controlled Recover inspection tutorial

The catalogue-approved simulated uncertain-request brief is now recorded in the actual unpatched app using a visibly labelled public retained-state fixture, not a real failure/output. Actual read-only Recipe download and native JSON inspection return to the exact unchanged uncertain job; no mutation/replay/Resume/Abandon/Generate occurs. The38.5s720p/24fps clip has six editable offline captions, complete normal-speed playback and actual390px inspection receipts. Sources and curated public receipts: docs/adaptive-studio/assets/production/20261014-recover-fixture-tutorial/README.md. First-run/Continue prerequisites remain blocked; Workflow/Export, separate repair/loop gaps,44 deferrals, parallax recall path and existing HUMAN_TODO decisions remain untouched. Accepted R2 art/motion unchanged; no merge/deploy/generation.

## Asset continuation batch — 13 October 2026

Two actual source-only Compare/Pose preparation recordings were completed, with six/seven native offline captions, unchanged-draft/no-generation receipts, public original input diagrams, actual phone UI and complete normal-speed playback. Continue remains blocked by a genuine public historical output. See docs/adaptive-studio/assets/production/20261013-compare-pose-tutorials/README.md. The owner accepted R2 art/motion at 16:27 UTC; accepted bytes, 44 deferrals and existing HUMAN_TODO choices remain unchanged.

## Evening maintenance record — 13 October 2026, 22:16+01

PR #1361 merged as `265f097c517dcbe5d7a8e469c329d8a7412945d8` at 21:16:05Z. The 30 September Civitai notes now say `raw/_prior_ids.txt`, `raw/_curated_new.json`, `raw/hf_pruna_README.md`, the list snapshots, `ISSUES.md`, and `github-docs/` are not in this repository. The 382 / 304 / ~165 figures stay historical handoff claims. No cache was reconstructed. Issue #1321 closed completed at 21:16:07Z. The 23 and 24 September notes were not part of that change.

PR #1362 merged as `708ea45272af15cb85c712ad90eea5ac188535f8` at 21:16:53Z. `studio_av/project.py` `number()` now says when a value is not finite, and a finite value past the bounds still says outside. Focused local tests passed before the PR, and the hosted Check studio and Studio AV lanes succeeded on head `3c427776`. No GitHub issue was attached.

Neither merge is a generation, an art acceptance, or a licence decision. This session did not start ComfyUI or submit a job. `HUMAN_TODO.md` still holds the owner's asset, look, parallax, and WAI Vary choices.

## Later evening merges — 13 October 2026, 22:53+01

PR #1365 merged as `952be1b1348f8b3e84fc1bce5255a959d3a6f0c4` at 21:34:54Z. The reference-role control's accessible name is `Use this picture for Picture N role`. No GitHub issue was attached. A browser accessibility tree was not recorded.

PR #1363 merged as `8bb1f16dd13588bcead2b9665cecd83d2aac0758` at 21:44:41Z. After a parallax stage recall, a changed job list is drawn again. An unchanged 304 response does not redraw and does not call the estimate endpoint. Issue #1358 stays open because the held Playwright stage was not run.

PR #1368 merged as `acb80d865fc916439efcd0b8a6fa2ebf5199774d` at 21:49:07Z. A test now rejects an out-of-range studio_av edit and checks that the original project digest is unchanged. Issue #1367 stays open.

PR #1369 merged as `56bb0a891e71af8b748e9864679954cd2b565d86` at 21:51:30Z. A test now rejects an image asset whose path ends in `.jpg`. Issue #1367 stays open. The zero-byte asset pin and the still-image `source_in` pin were not merged with it.

None of these merges is a generation, an art acceptance, or a licence decision. This session did not start ComfyUI or submit a job.

## Merges after the 22:53 note — 13 October 2026, 23:58+01

The 22:53 note above was true when it was written. The zero-byte pin and the still-image `source_in` pin were not merged with #1369.

PR #1370 merged as `5b80242c39ea8b04bbcc8145252aecd18976bc78` at 22:02:22Z. A test rejects a zero-byte PNG. Issue #1367 stayed open.

PR #1371 merged as `ffcf9a3eaed489cadb52ad7d8c23167160ae86cc` at 22:06:50Z. A test rejects a still image whose `source_in` is not zero. Issue #1367 was closed completed at 22:07:28Z after the four named pins were on main. That close was an issue update.

PR #1373 merged as `dbb1171fa0de1130eb390dd74af810e298136c5f` at 22:19:43Z. The trait group and the suggested-tag group each have a legend. Issue #1366 stayed open. A browser accessibility tree was not recorded.

PR #1374 merged as `1a4c354d0ad790796bb59243c9e6d502209c9e65` at 22:36:29Z. A rejected analysis file or originals file is marked invalid and points at the status line. Issue #1366 stayed open.

PR #1375 merged as `8e72cc992bcff61b8d1991e3206f6669e3882675` at 22:50:50Z. While a clip holds Recent runs, new kept outputs on a problem job are counted. Issue #1215 stayed open.

PR #1376 merged as `c2404791294b60242002a767e994a4ed1171db2f` at 22:55:29Z. The reference source line and the change-count line are polite live regions. Issue #1366 stayed open. The 24px trait target was not measured and was not changed.

None of these merges is a generation, an art acceptance, or a licence decision. This session did not start ComfyUI or submit a job.

## Merges after the 23:58 note — 14 October 2026, 00:24+01

The 23:58 note above was true when it was written. #1377 and #1378 were not merged then.

PR #1378 merged as `3fe5cd36ed1a356bee7cb0270bd2a29c26df5bc4` at 23:14:29Z. It records the merges from #1370 through #1376. Issues #1358, #1366, and #1215 stayed open.

PR #1377 merged as `4504bb51455ee5160cf6ed4765eb65dec2e4a80c` at 23:23:37Z. While a clip holds Recent runs, a gallery card that leaves and later returns to its shown key is counted. A journey that loads `renderJobs` alone can render the empty gallery. Issue #1215 stayed open. The empty held line, the narrow column, and the trash path while held were not changed.

None of these merges is a generation, an art acceptance, or a licence decision. This session did not start ComfyUI or submit a job.

## Merges after the 00:24 note — 14 October 2026, 00:41+01

The 00:24 note above was true when it was written. #1379 and #1380 were not merged then.

PR #1379 merged as `b2471363d4eb8ed93ca00e14f686b1cfeb215dd7` at 23:33:04Z. An adapter total or an own counter past the card plus sampling headroom is unknown for admission. Issue #983 stayed open. The installed guard still returns the subtraction.

PR #1380 merged as `bb3ebb3d3419fbc1e9c66518e380c3a1c37d9287` at 23:38:55Z. It records the #1377 and #1378 merges. Issues #1358, #1366, and #1215 stayed open.

None of these merges is a generation, an art acceptance, or a licence decision. This session did not start ComfyUI or submit a job.

## Merges after the 00:41 note — 14 October 2026, 00:57+01

The 00:41 note above was true when it was written. #1381 and #1382 were not merged then.

PR #1381 merged as `e32728a6b9968397c2e95e4adf3db72377737740` at 23:53:55Z. When Klein 4B is ticked from replace, the plan shows the remembered clothes answer. Issue #1233 stayed open. Items 1, 3, 4, and 5 were not part of this merge.

PR #1382 merged as `89f829563dd806e8f585ba4a68bba4ff0870f4c5` at 23:56:10Z. It records the #1379 and #1380 merges. Issues #983, #1358, #1366, and #1215 stayed open.

None of these merges is a generation, an art acceptance, or a licence decision. This session did not start ComfyUI or submit a job.

## Merges after the 00:57 note — 14 October 2026, 01:25+01

The 00:57 note above was true when it was written. #1385 and #1383 were not merged then.

PR #1385 merged as `280c8356a3a16d43a2ebe8cde3fe591c8da7533e` at 00:24:44Z. It is the 00:57 note above. Issues #1233, #983, #1358, #1366, and #1215 stayed open.

PR #1383 merged as `1de6f6be6350dae89eaf2a0ebd4c64a86b4140f4` at 00:24:54Z. A failed Start plan keeps its error on the status line when the form changes during the request. Issue #1233 stayed open. Item 5 of that issue is this merge. Items 1, 3, and 4 remain.

None of these merges is a generation, an art acceptance, or a licence decision. This session did not start ComfyUI or submit a job.

## Renewed maintenance qualification — 13 October 2026

The finite second batch has merged through EstateGate, preserving all commits. Model-warning wording #1355 landed as `04c0091d`, closing #1350: filename-only health warnings say “Model verification needs attention”, while affected filenames and detailed mismatch/unavailable notes remain available. Immediate parallax draft persistence #1356 landed as `c15706f4`, closing #1308: the shared accepted-stage adapter saves the exact prepared recipe before further input or pagehide. Retained sibling activity context #1357 landed as `f58deaf9`, closing #1349; its confirmation and Create status retain wait/inspect-original guidance without submitting another job. Each closure was verified after merge.

Causal regressions fail against the original sources and pass after correction. Native HTTP/Chromium checks pass at 1440 and 390 px for the model warnings, immediate stage save/reload, exact restoration without replay, sibling activity and newer-edit preservation. The final combined parallax fixture passes all 14 checks on each hosted Windows/Linux platform (run38374264993), with no page errors or generation. Its recorded checkout tree `f42c7645` exactly matches qualified head `7a974853`. Current full PR gate run38374265045 passes 5,496 tests / 60 skips / 789.413s and validator; branch run38374259409 passes 5,496 / 60 / 797.747s. Both report clean resource-lifetime shutdown. Independently reviewed source and the combined-fixture conflict resolution have no confirmed HIGH/CRITICAL blocker.

The admitted local Windows lifetime gate on badge-plus-persistence head `d52e2210` passes 5,496 tests / 115 skips / 1291.927s, exit0, with no retained non-daemon thread or child process. It does not include the sibling-context addition. The local combined browser rerun was deferred before launch; the current-head hosted native packet supplies that proof. An earlier gallery fixture read too soon and one old-label test assertion genuinely failed; both bounded corrections and the earlier failed/deferred receipts remain separate from green results.

Connector MEDIUM feedback about a server-only running-to-uncertain change is tracked in #1358. The sibling note uses the latest observed browser jobs snapshot and can lag authoritative server state; the original job remains inspectable and no replay is authorized. LOW malformed-record and oracle suggestions were declined once against existing stage/controller coverage. The six renewed Muse lenses were triaged, its file-only worker was independently reproduced, and the owned lane is drained with no pending worker or live supervisor. Runtime qualification failures reported for newer Muse source were left outside this batch; the installed qualified runtime was retained.

No real GPU/model/native-export execution, installed-runtime activation, art verdict or licensing acceptance was performed in this renewed batch. Foreign Studio/ComfyUI services, five uncertain/one partial historical Studio jobs and foreign dirty worktrees remain intact; an empty physical queue does not resolve them. Primary remains clean at `11149eb7`. Finished published worktrees are removed only after merged-ancestry, ignored-survivor, reparse-point and process checks; raw reviews, logs, reports and screenshots remain outside Git in `C:/Users/jekyt/Documents/Codex/2026-10-13/ca/outputs/heavy-20261013-round2/local-asset-studio/`. HUMAN_TODO.md retains the owner’s asset wishlist, seamless/floor and Look judgments, own-scene parallax masks and separate Generate choices, WAI Vary and creative/licensing decisions.

## Overnight qualification — 13 October 2026

Eight maintenance PRs have merged through EstateGate with their original commits preserved: guide lane count #1345 (`fe1f3a1f`), early oversized-reference guard #1332 (`de2a3040`, closed #1341), reference-provenance regressions #1346 (`2083c3f3`), retained JPEG EXIF orientation #1288 (`d1a8a348`), retained parallax stage-card recovery #1289 (`bd93b0d9`), hash-time mutation warning #1348 (`fe13f61f`, closed #1317), prepared-draft recovery #1285 (`c1828f4b`, no issue closure), and failed-switch inventory #1352 (`e5c709b3`, closed #1336). The hash repair invalidates its old digest after a detected file change, keeps readiness reads passive and records an unavailable digest rather than certifying changed bytes. Its qualified-head hosted full suite passes 5,493 tests with 60 skips in 781.925s, clean shutdown. Focused causal regressions, validators and independent reviews are retained in the campaign.

Prepared-draft recovery passes 5,496 tests with 60 skips in 784.937s, clean shutdown, plus its native desktop/mobile recovery workflow and 33 native HTTP Workshop handoff checks. Independent Opus protected and Sol source/fix reviews pass; source-archive blobs match the final head. Failed-switch inventory passes both combined-base full jobs (run38339461955:5,496 tests/60 skips/811.568s, clean shutdown) and35 native HTTP handoff checks. Its eight admitted Windows backend checks passed before the base refresh; unchanged production/fixture blobs and combined-base archive checks preserve that evidence. Independent Sonnet production review passes. An earlier prepared full suite genuinely failed its page load-order contract; the native handoff fixture also carried an invalid placeholder claim. One bounded fix moves the pure core before its caller and supplies a complete fixture claim without relaxing assertions. The backend fixture now uses the shipped API seam and navigates the visible environment controls. Earlier failed, interrupted and deferred runs are preserved separately from green proof; no failed run is presented as a pass.

One deliberately submitted synthetic JPEG diagnostic completed through native ComfyUI 0.35.0 on the AMD RX 9070 XT host: prompt `ba8127bb-a015-41b0-be6b-2cad3099f459`, a two-node LoadImage → SaveImage graph with no model. Engine history reports 0.213s between execution_start and execution_success. Raw 640×512 EXIF6 JPEG bytes (`b991e1f1be3d8ce8f65c7a89422865c5158da100c37e65254bef5c168754973b`) remain unchanged; native output is 512×640 (`6f0df50aee77378f7fcdaf03a1854477b3de4e3fbb9f0309cab4c3ad046e7e5b`). The first Pillow pixel prediction failed at JPEG boundaries and remains recorded. Installed LoadImage uses PyAV first; a separate offline PyAV decode plus explicit ROTATE_270 matches every native pixel. Both images were opened for inspection. The prompt was never repeated.

Full-resolution output remains at `C:/AI/ComfyUI_windows_portable/ComfyUI/output/Studio/QA-exif-20261013/f439f5f819354a0f82c060775c40ea86/oriented_00001_.png`. Raw graph, history, queues, hashes, output and failed prediction stay outside Git in `C:/Users/jekyt/Documents/Codex/2026-10-13/ca/outputs/overnight-20261013/local-asset-studio/native-exif/`. This proves one native orientation/decoder case, not GPU inference, seven other native EXIF tags, the complete Studio submission chain, native export, artwork or model terms.

The dedicated Muse lane is drained after six bounded lenses and two file-only worker drafts; their initial claims were independently triaged and reproduced by the lead. The hash worker's initial Windows verification failure remains visible alongside the corrected atomic-replacement regression. Foreign Studio/ComfyUI services and five uncertain/one partial historical Studio jobs were preserved. No installed runtime, model, package or driver was changed. Primary checkout stays clean at its existing `11149eb7`; qualification does not activate that owner-managed runtime.

Nonblocking follow-ups are tracked as noticed #1349 (additional stage-card context) and #1350 (overview badge wording for unavailable hash). Immediate automatic stage-transition draft persistence remains the final acceptance in #1308. #1175 keeps its explicit Chris-review hold; author-owned #1342/#1343/#1344 remain untouched. HUMAN_TODO.md retains the ChatGPT asset wishlist, seamless/floor and Look judgments, own-scene parallax masks, WAI Vary and other creative/licensing choices. The retained c92fc worker's 3,692 deletion-only edits remain intact. Ignored source-worker logs and remote checkpoints were preserved before plain worktree removal.

## Night Shift quality study 02 - 13 October 2026

Continuation: the source alternatives stay experimental; no further near-identical
variants are being made. Exact accepted 3840x2160 MA bytes now hash-match the original
receipt and were decoded/inspected after the supported Library helper's Windows
metadata failure. Metadata was not persisted. The guide count repair already merged
through concurrent #1345; this branch reuses only that isolated one-line commit,
with all 16 unchanged brief contracts passing. The durable per-ID inventory is in
docs/adaptive-studio/assets/production/20261013-qualification/INVENTORY.json.

Version 1 remains unchanged as an early study below the owner's quality bar.
Separate quality-02 workshop and 384x216 pixel SVGs add material modelling,
light hierarchy and deliberate pixel clusters. Individual PNGs and an unchanged
accepted-evidence comparison are reviewable at phone/desktop widths. All 36
combined comparison/lifecycle checks pass; artistic acceptance and comparison
with the full-resolution MA master remain open. No runtime or selection changes.
The guide-count CI mismatch (46 documented versus 50 actual lanes) reproduces
on the unchanged baseline guide blob and is outside this source-only art branch.

## Native-vector Night Shift source pilot — 12 October 2026

Two editable alternatives remain separate from runtime: the detailed workshop and
320×180 pixel interpretation in docs/adaptive-studio/assets/production/20261012-vector-pilot/.
Actual Chromium pixels at phone and desktop widths were inspected; a covered
window layer and hard light edge were corrected. The source SVGs are static and
contain no raster embedding; their review page offers explicit restrained motion.
Tracked-payload validation passes (92 graphs, 176 pins, 3,844 paths before this note).
Full-resolution MA Library materialization is blocked by the supplied Windows
xattr helper; its preserved accepted comparison sheet was inspected instead.
Original selections and 44 deferrals remain unchanged. No acceptance flag, app
activation, merge or deployment. Other foundation/motion application QA remains open.

## Actual isolated adapter-edit recording — 13 October 2026

Source-only tutorial evidence at application revision `04c0091d89bb0248174d4050d60384607882c28e`
records the authored YumeFlux ILv1 adapter stack and a single real UI strength edit
1.0→0.8, with slot2 at0 and every other workbench value unchanged. Silent27.76s
H264 is652945bytes; raw capture, editable captions/source and exact state/audit
receipts are preserved in the additive deliverable. No generation, model launch,
dependency install, catalogue/precache or acceptance flag change. Actual phone UI
and manual-player checks at390/1280 pass; decoded pixels inspected. Readiness is
unavailable (`psutil` absent); this is not installed-product or adapter-effect proof.
Prior tutorial/source/art bytes and all decisions/deferrals remain intact. See
[source evidence](docs/adaptive-studio/assets/production/20261013-adapter-tutorial/README.md).
`HUMAN_TODO.md`, installed/native/performance and physical-device gates stay open.
The accompanying read-only Alibi diagnosis identifies no simple697-byte recovery;
its shell budget remains blocked, caps unchanged. Attribution correction names
the coordinating assistant's steering, without inventing an owner decision.

## Native AMD Animagine execution — 12 October 2026

Exactly one deliberately submitted `anime-animagine-quality` job completed on the installed native AMD RX 9070 XT runtime: job `dd0c1838-8b91-4a03-ac1d-57b0688ebed8`, prompt `144091d1-db6e-4db3-af34-3511b64616d8`, authored graph SHA256 `6230dc971484ec8e45fa83e1ec1d69f51678167d7343ac3d14197110eac795a0`. Fresh hashing matched the installed 6,938,350,040-byte checkpoint pin in 12.295s, with stable before/after file identity. ComfyUI 0.35.0, embedded Python 3.12.10 and Torch 2.9.1+rocm7.2.1 reported the AMD device under the runtime's `cuda:0` namespace. No model, package or driver was installed or upgraded.

One 832x1216 RGB portrait used seed 2026101201, 28 Euler ancestral steps, normal schedule and CFG 5; both optional LoRAs were disabled. Engine time was 17.42s, Studio time 18.478s and the complete activation/hash/job/shutdown packet 95.049s. The output was opened and inspected: silver-haired elf, embroidered blue robe, downcast side profile and a soft bright background; no hands visible, no obvious text/watermark observed. PNG SHA256 `d9dc8968f1ac3c796dc6e1b595929c9e40cbfca435612f73632d0f9caa520bc3`. The catalog's execution badge and stale unrendered wording now refer to this exact graph. Complete recipe, seven-node compiled graph and measurement limits are in [curated evidence](experiments/curated/amd-animagine-20261012/README.md); raw outputs and operational logs stay outside Git.

Five backend samples reported at most 6.777GiB VRAM used; 38 process-counter samples reached 11,352,096,768 dedicated bytes and 180,449,280 shared bytes, with spilled=false. Counter bases differ and sampled peaks are not exhaustive. Free RAM reached a sampled minimum 3.646GiB during cold loading from 9.957GiB admission, then recovered to 12.741GiB after shutdown; future cold packets of this shape require 12GiB free RAM at admission. The completed queue was empty before exact owned Studio/ComfyUI processes were stopped and joined. No uncertain submission was repeated, and no second GPU job is queued. Enabled adapters, other variants, owner art acceptance and licence acceptance remain unverified; `HUMAN_TODO.md` remains authoritative.

The metadata at `d6288a30` passed the complete lifetime gate: 5,472 tests, 87 skips, 808.216s worker / 811.826s guardian, clean shutdown, plus validator (92 graphs, 176 pins, 3,834 tracked paths). Independent Sol medium evidence review passed. Main then contributed only one validation-test module from PR #1335; the production and curated metadata files are unchanged by that base refresh. The automatic parallax ownership PR #1337 has actually landed as `72ad485c8dc55aa0773ab48476d06af6c1c1c934` at 03:24:46 UTC, preserving its commits; #1308 remains open for the separate persistence acceptance.

## Automatic parallax handoff ownership — 12 October 2026

After a clean-plate Generate press, the automatic isolate reply now adopts its settings only if the captured full Create stamp, recipe, plan and stage remain current. Edits made while either the job submission or stage reply is pending survive; the original queued job stays recorded once and the existing Load isolate action remains available. An unchanged editor still loads the isolate for the owner's next Generate press. Capture is limited to parallax submissions, preserving ordinary Generate's existing dependencies.

Original source overwrote newer wording in a deferred job-response fixture. Corrected source `2326a0da` passes 30 deferred parallax schedules, all 10 ordinary Generate prompt contracts and the complete 33-check native HTTP/Chromium workshop run, including desktop/phone parallax controls and unchanged positive cases. Final independent Sol medium source review passed. The full lifetime gate passed 5,472 tests with 87 skips in 812.236 seconds, clean shutdown; guardian/packet time was 815.761 seconds. Validator passed 92 preset graphs/bindings, 176 pinned assets and 3,831 tracked paths.

The initial full packet was interrupted by queue-order guidance after admission and is retained as nongreen scheduling evidence. The first complete gate at `d99fa828` failed one frontend contract because two ordinary Generate fixtures lacked a browser global; the conditional capture above corrected it. Failed and interrupted logs remain separate from the passing retry. Issue #1308 remains open for immediate applied-stage browser-draft persistence; explicit card loading is the separate held #1289 path. No model execution, owner art verdict or licensing decision was used for this repair. `HUMAN_TODO.md` remains authoritative.

The earlier inventory repair PR #1334 is actually merged as `fe244f9cc02eeb3464e8745ca6cee8f4548df0d6` (12 October, 02:01:23 UTC), closing #1307. Its connector P2 failed-switch inventory finding was reproduced, replied to and tracked in #1336; the original review thread is resolved. No further fix cascade was added to that PR.

## Backend inventory ownership and HTTP fixture lifetime — 12 October 2026

Issue #1307's overlapping backend refreshes now collect LoRA options, knowledge and recipes locally and commit them together only while both the inventory read and backend observation remain current. A same-backend successor takes over unfinished inventory work. Six deferred-response schedules failed against the original source while 23 existing checks passed; the corrected 31 Node checks pass. Native HTTP Chromium checks pass at 1440 and 390 px, preserving wording, blank settings, focus, File identity and reference lineage without submitting a generation. Independent Sol Medium source review passed after the same-backend edge was corrected.

The first full run passed 5,471 assertions with 87 skips but failed its resource-lifetime guard on eight unclosed HTTP-error response warnings. The unchanged workflow-module HTTP fixture reproduced all eight warnings in four tests. A closure regression failed for both successful error-body parsing and parse failure; closing the response wrapper made all five fixture tests pass without warnings. At source `03cc00591c87f956b6a735f8fbea7054085b9817`, the complete lifetime run passed 5,472 tests with 87 skips in 824.750 seconds, with clean shutdown and no resource warnings; repository validation passed. The first failure remains preserved in the external campaign's `gate-attempt1/` receipt.

Evidence is outside Git at `C:/Users/jekyt/Documents/Codex/2026-10-12/c/outputs/maintenance-20261012/local-asset-studio/`. The primary checkout and shared worker trees were preserved. A separate AMD recipe proof remains queued; generation, artistic acceptance and model terms are distinct. `HUMAN_TODO.md` retains the owner's creative and licensing choices.

## Overnight reconciliation — 11 October 2026

Execution bundle integrity #1315 now freshly hashes every recorded model at the existing shared admission boundaries, comparing prepared content and before/after file identity while preserving backend, schema and input guards. Five disposable-model tests against unchanged `489a79a2` produced six assertion failures in 0.500s, with no setup errors; the real Production caller reached the job-creation sentinel after a same-size rewrite with restored modification time. Corrected source passed all 63 tests across four model/admission/Production modules (one existing skip) plus validator (3,827 tracked paths), under observed exclusive leases. Same-stat replacement, cache independence, unreadable files and mutation during hashing are covered. Independent fresh Sol source review found no direct blocker; an isolated same-size mid-hash fixture expansion was declined as LOW. Complete current-head qualification remains pending. Real-model timing and changes after admission but before the engine opens a file remain unverified; no engine, art or licence acceptance was inferred.

Dialog preparation ownership PR #1327 is merged through EstateGate as `13f5e204` (11 October 2026, 03:55 UTC), preserving its commits and closing #1310 after acceptance. At head `cb508b84`, complete full runs `38109059493` and `38109062396` each passed 5,457 tests with 60 skips and clean shutdown (566.663s and 801.107s); all 22 checks passed. The retained Restyle run `38109062332` independently parses 104/104 native-HTTP checks on both Windows and Ubuntu, completed without errors or model execution. The causal seventeen-case baseline produced thirteen failing outcomes and four controls; corrected local proof also passed 74 Node tests, complete frontend handoffs and validator. Fresh Sol source review passed. Its qualification tree was removed after remote equality, no matching live process and three ignored-cache directories. No native application, generation, art or licence acceptance was inferred.

Upload rollback PR #1326 is merged through EstateGate as `489a79a2` (11 October 2026, 03:33 UTC), preserving its commits and closing #1311 after acceptance. At head `f7aba4b7`, full runs `38107792062` and `38107769709` each passed 5,457 tests with 60 skips and clean shutdown (792.800s and 691.252s); all 34 checks passed. Eleven synthetic baseline tests produced thirteen assertions without setup errors; corrected source passed 227 upload/server/preparation caller tests plus validator. Independent Sol and distinct Muse source reviews were triaged once: the cross-volume concern does not apply to per-destination staging, and the different-user permissions and fixture expansion suggestions were declined as non-blocking. Publication remains sidecar-last and no-clobber; cleanup retains changed or undeletable files with exact paths. Crash atomicity and cross-process compare-and-delete remain unverified. No engine submission, art or licence acceptance was inferred.

Native export orientation PR #1325 is merged through EstateGate as `43f83cb6` (11 October 2026, 03:12 UTC), preserving its commits and closing #1312 after acceptance. At head `cccbdb21`, full runs `38106774558` and `38106772103` each passed 5,446 tests with 60 skips and clean shutdown (803.445s and 794.353s); Windows fault-contracts also passed. Independent Sol review and 63 native/production adapter tests proved normalized derived pixels, displayed canvases, pre-decode bounds, ICC cleanup and immutable source provenance. The causal baseline had twelve orientation assertions and one mixed-canvas error; an additional absent-method fixture error was not defect evidence. Its clean qualification tree was removed after remote equality and ignored-cache inspection. No installed native application, generation, art acceptance or licence approval was exercised.

The estimate-control correction preserves Muse draft `e34b27aa` and rejects invalid bound numeric inputs instead of silently estimating the authored value. Seven coordinator tests on unchanged main produced twelve invalid-input assertion failures while four positive cases passed (0.516s). Corrected source passed all seven in 0.410s and both existing estimate tests in 0.120s, plus validator, under an observed exclusive lease. Valid numeric/filename LoRA, companion bindings, copied graph and job/queue immutability remain covered. Independent Muse review found no direct blocker; broader duplicate numeric-table tests were declined as LOW. Complete current-head qualification remains pending; recipe-specific generation validation and model/art acceptance were not inferred.

Coroutine lifetime PR #1290 is merged through EstateGate as `7f912040` (11 October 2026, 02:18 UTC), preserving the original commits. At head `a62e8184`, both complete full runs `38103363966` and `38103366187` passed 5,432 tests with 60 skips and clean shutdown; all Windows shards and isolated contracts passed. The parent warning guard and worker diagnostics passed causal focused proof and two independent source lenses. Historical signal-11 cause remains unresolved in #1270; fixture descendant cleanup is tracked in #1322. Its qualification tree was removed after ignored-cache inspection.

Lifetime self-test isolation PR #1143 is merged through EstateGate as `5bb587f4` (11 October 2026, 01:53 UTC), preserving its commits and closing #1141 after all stated acceptance passed. Two new causal regressions produced five failures on the original source; corrected focused proof passed 31 tests with one skip and validator. At head `cdbaf25e`, full runs `38102416241` and `38102418385` each passed 5,425 tests with 60 skips and clean shutdown. The older PowerShell fixture timeout's underlying cause remains unproven. Its qualification tree was removed after ignored-cache inspection.

Civitai research PR #1259 is merged through EstateGate as `d096c6e9` (11 October 2026, 01:31 UTC), preserving its original commits. At head `a93d9b50`, both full lifetime runs `38101111266` and `38101108712` passed 5,423 tests with 60 skips and clean shutdown, alongside Markdown references, validator and an independent operational review. Issues #1176, #934 and #1174 remain open. The historical scan's missing raw cache is tracked in #1321; no current licence, quality or artistic acceptance was inferred. Its qualification tree was removed after ignored-cache inspection.

PRs #1291 and #1292 are merged, verified live as `d4107a3` and `7343f52`; their stale human-action entry is completed against the existing owner answer and Agent HQ's canonical acted record in merged PR #356 (`02bb2e9`). No creative or licensing acceptance was inferred.

The preserved Muse registration draft (`fd9367a`, worker `c5de39c7-0`) is merged through EstateGate in PR #1314 as `d69b90b4` (10 October 2026, 23:36 UTC). An ignored SQLite insert now returns the durable stored asset ID, not an ID that does not resolve. The causal baseline failure, 38 focused tests (two skips), validator and independent Sol review passed. Both hosted full lifetime jobs passed at head `5d605124`: 5,410 tests, 56 skips each, clean resource shutdown (runs `38094700881` and `38094670778`). The local full run reached its 600-second budget while progressing and is not claimed green; complete hosted proof qualified the gate without a redundant local retry.

Pin-preflight PR #1282 is merged through EstateGate as `5fec2c75` (10 October 2026, 23:55 UTC), preserving its commits. All 34 checks passed at head `8a1de515`; full lifetime runs `38095697927` and `38095695629` each passed 5,414 tests with 56 skips and clean shutdown. Four causal freshness regressions, 47 focused tests (one skip), validator and independent Sol/Muse reviews passed. One read-only project digest over the installed 2.53 GB CLIP vision pin took 4.517 seconds with matching SHA-256 and stable file identity; OS cache was uncontrolled, so this is not end-to-end preflight latency. Its qualification tree was removed after ignored-cache inspection. The broader #1182 remains open; pre-existing execution pin admission and stale readiness evidence are tracked separately as #1315 and #1317.

Frontier research PR #1261 is merged through EstateGate as `d835fc78` (11 October 2026, 00:13 UTC). The direct-generation instruction and broken index were corrected, with independent Sol/Muse reviews and Markdown/validator proof. Full lifetime runs `38096820514` and `38096818765` each passed 5,414 tests with 56 skips and clean shutdown at head `e64e5626`. Provider availability, prices and quality rankings remain dated research; no execution or acceptance was inferred. Its qualification tree was removed after ignored-cache inspection.

Source-export PR #1316 is merged through EstateGate as `18cf4c5d` (11 October 2026, 00:31 UTC). Current-head full runs `38097774913` and `38097771407` each passed 5,418 tests with 60 skips and clean shutdown at `cedc225c`; the local configured-FFmpeg run passed all 21 scene tests without skips plus four fresh-pin regressions and validator. The export race and separate-connection writer-admission regressions fail against the original function and pass with the existing lock/transaction correction. Independent Sol/Muse reviews remain applicable after base-only refreshes. Failed source packs remain deliberately retained (Refs #1313); interruption reconciliation and large-pack timing are unverified. The qualification tree was removed after ignored-cache inspection. No generation, model/runtime changes, art acceptance or licensing approval were inferred.

Three completed Muse trees were removed after preserving their runtime and test receipts outside Git at `C:/Users/jekyt/Documents/Codex/2026-10-10/ar/outputs/overnight/local-asset-studio/preserved-muse/`. Original registration commit `fd9367a` is also preserved on `codex/preserved-las-registration-worker`; its qualification checkout was removed after merge with only disposable caches ignored. The deletion-only `c92fc40f-0` tree is preserved for investigation.

Two workspace refusal drafts are merged through EstateGate in PR #1320 as `1525089e` (11 October 2026, 01:12 UTC). All 28 workspace tests and validator passed after export and binding base refreshes; in-memory removal of each guard makes its new regression fail while restored source passes. Independent Sol review passed. Full lifetime runs `38100033432` and `38100031071` each passed 5,423 tests with 60 skips and clean shutdown at `570f37d2`. Original drafts are preserved remotely as `eef3c04f` on `codex/preserved-las-workspace-revision-worker` and `7d03798c` on `codex/preserved-las-workspace-scope-worker`, with binary patches/terminal receipts outside Git. Their two source trees and the qualification tree were removed plainly after ignored-cache inspection. The one-asset case does not prove ten-row truncation; no browser, generation, art or licence acceptance is inferred.

The third draft's invalid-dimension-binding correction is merged through EstateGate in PR #1319 as `82f1e6b2` (11 October 2026, 00:50 UTC). It reproduced two prepare failures and two dropped loopback HTTP responses against the baseline; its three new tests and validator pass, with independent Sol/Muse reviews. Full lifetime runs `38098783593` and `38098781535` each passed 5,421 tests with 60 skips and clean shutdown at head `a91785fa`. The original worker draft is preserved as `818b30cd` on `codex/preserved-las-bindings-worker`; its patch was unchanged, terminal receipt green and no foreign process identified before takeover. Its source and qualification trees were removed plainly after ignored-cache inspection. The broader local server module and complete local full suite are not claimed run.

Coroutine-lifetime PR #1290 is refreshed onto `1525089e` and ready for current-head hosted qualification. The old guard at `82f1e6b2` fails five of the seven causal subprocess contracts; the corrected integrated source passes all seven plus 23 existing guard/lifetime/shard/atexit tests and validator on Windows Python 3.14. Both independent Sol and Muse source lenses passed; fixture timeout cleanup is a non-blocking follow-up in #1322. The focused run does not qualify the complete suite or explain the historical #1270 signal-11 crash. That issue remains open; no runtime or artistic acceptance is implied.

## Wrap-up proofs: the wide seam band, the loosened Night Shift look, WAI Vary — 27 September 2026 (23:05-23:22 local)

These ran through the page after #1236 and #1240 merged.
- **Make seamless, wide band (#1220):** the floor with the wide 160 px band scored 13.53 → 2.17, against its own gradient of 1.22 (the narrow band gave 1.93). The plank-end row is softer but still repeats.
- **Loosened Night Shift look (#1221):** on the arcade scene with the quiet-wall box off (2 seeds), the entrance reads as glass doors under an awning, no longer a shutter. With the box on, it returns to a plain wall.
- **WAI Vary (#1202):** subtle made 2 pictures in 69.7 s; strong made 4 in 77.6 s. Both carried the parent's noirpopwave LoRA and sampler. `validate-live` passes and `wai-vary` is now verified; its strengths stay starting values.
- **Qwen-Image 2.1 FP8 downloads (#1028):** stopped unfinished, with the partial files kept. The resume commands are in the README.

Evidence: `experiments/curated/wrapup-20260927/`. The owner judges the sheets (HUMAN_TODO `seamless-tiles-1220`, `wai-vary-look-1202`); agent pre-review only.

## Qwen-Image 2.1 lanes: GGUF Q4 and the w4a8 text encoder — 27 September 2026 (21:55-22:37 local)

All runs were on the qwen21 backend (refs #1028).
- **unsloth Q4_K_M GGUF:** does not load in ComfyUI-GGUF 6ea2651e ("Unknown model architecture"). It needs the unmerged city96/ComfyUI-GGUF#483; parked.
- **realrebelai Q4 GGUF:** loads, with quality level with B0, but runs at about 1.6 s/it against 1.5 it/s, so it is about 1.4× slower. F1 fails.
- **Comfy-Org w4a8 text encoder:** the same time as B0 (73.9 against 73.7 s). Blind, 4 of 4 keep against 2 of 4: no pseudo-lettering on the prop, on 2 seeds. A lead that needs more seeds and text-heavy prompts, not a pin.
- The three downloads are SHA-verified and pinned in `models/library.json`. The FP8 downloads were stopped unfinished (see the wrap-up above).

Evidence: `experiments/curated/qi21-lanes-20260927/`. Agent-judged only.

## Live proofs through the page: Vary, multi-engine plan, review checks, Make seamless, look templates, parallax layers — 27 September 2026 (19:37-22:15 local)

All five features were driven through the real Studio page in headless Chromium.
- **Vary (#1202):** one page press prepares the round and one Generate is one job with the parent recorded. After the first sheets, the owner said "Nudge both up": SDXL is now 0.5 / 0.7 and Krea 0.45 / 0.65 (6 steps), proved once per strength and marked `owner-approved`.
- **Multi-engine plan (#1163):** Copy Pose + 9B depth + 4B on one pair. The estimate was 3.8 min (up to 5.5); the run took 303.5 s, with one `/prompt` per stage. The runs are tagged "from a plan". A plan led by a two-field recipe is refused for a third recipe's missing fill (handed to a builder).
- **Review checks (#1203):** per-engine tallies render and persist across a fresh session. The agent's test taps were cleared afterwards.
- **Make seamless (#1220):** wall seam 4.34 → 0.84 (owner: "Wall ok"); flat floor 13.53 → 1.93 (needs the wide band). `zimage-seam-repair` is now verified.
- **Look templates (#1224):** the Night Shift look carries, but the scene is drowned out (owner: "Loosen it").
- **Make parallax layers (#1231), 22:07-22:15:** run on the z2 anchor through the page with two dragged far-view boxes. Far / mid / near recomposite within 0.34/255 (lab C2: 0.36), and the strip is keep. `parallax-edit` is now verified. The first isolate was refused by the 32 GiB commit gate with nothing sent; it ran after `/free`.

Evidence: `experiments/curated/live-proofs-20260927/`. Agent pre-review plus the quoted owner answers; no other art acceptance.

## Background-technique lab: parallax, seamless tiles, backdrop variety — 27 September 2026 (18:29-19:03 local)

Everything used installed tools on the primary and the accepted Night Shift anchor z2 (refs #422).
- **Parallax:** naive Depth Anything V2 bands were rejected, because the window read as a near wall. What worked (keep): a `flux-edit` clean plate plus a `flux-edit` isolate-on-white matte, both registered to the anchor, a nearest-pixel ring behind the frame, and a colour-matched plate. Three layers recomposite to within 0.36/255. The window mask was drawn by hand.
- **Seamless tiles:** roll by half, repaint the centre cross with Z-Image `SetLatentNoiseMask`, then a circular lighting flatten. The wall keeps and the floor is fixable (a repeating row of plank ends). A perspective floor source was rejected.
- **Backdrop variety:** a z2 wording template on Z-Image carries the look (corridor keep, rooftop fixable). The Klein look-picture route leaks content and loses the night.

Evidence: `experiments/curated/background-lab-20260927/`. Agent-judged only; not art acceptance, not licence clearance.

## Qwen-Image 2.1 seed audition: Pruna F0 and the Fix LoRA parked, B0 holds — 27 September 2026 (18:07-18:22 local)

On the isolated qwen21 backend (switched explicitly through the Studio), 2 prompts × 3 seeds × 3 conditions straight to ComfyUI: B0 (25 steps), F0 (Pruna 8-step at 2.0) and Q1 (the untested 2.1 Fix LoRA at 1.0). Even with the prompt text unchanged, ComfyUI recomputed the conditioning in 15 of 18 cells and reloaded the diffusion model before every sample, so the per-image floor is about 25 s of paging. F0 runs at 0.98× of B0 on warm cells (means 33.49 against 34.28 s; the gate is ~0.55×), with quality level (blind: 3 keeps, mean 4.12 against B0's 5 keeps, 3.92), so it is parked. Q1 costs about 1.23× B0 on warm cells and flattens the finish and worsens hands (1 keep, mean 3.39), so it is parked or rejected. B0 holds. Commit peaked at 86.3 %. Evidence: `experiments/curated/qi21-pareto-20260927/` (refs #1028). Agent-judged only; not art acceptance, not licence clearance.

## Night Shift derivatives from the owner's anchor z2 — 27 September 2026 (16:56-17:26 local)

From `retro-anime-master-z2` (sha256 `c22b723c…`, verified): a 3840x2160 master by ESRGAN raw 4x plus Lanczos (the Studio `anime-esrgan` job `c057d94c` took 455 s with a 9.0 GB GPU spill); `retro-anime-quiet` from Studio `flux-edit` (FLUX.2 Klein 4B), 4 candidates plus one refinement round. The first round redrew the window, so round 1 named the frame and the rail view; pick r1-2 (job `a08efbc3`, prompt `5702bc23`, 36.9 s). Klein returned it about 0.7 % larger; a recorded affine warp brings registration to 0.5 / 0.15 px, and the same upscale puts master and quiet on one 3840x2160 grid. `-hero` (3840x1600), `-poster` (1280/640) and `-card` (1024/512/256, tight and wide) are crops and encodes of the master, all within their byte budgets. Full files stay local under ComfyUI `output/Research/nightshift-20260927/`; contact sheets, receipts and rubric pre-review are in `experiments/curated/night-shift-derivatives-20260927/`. **Owner art review (27 Sep, in chat): "Accept, try sharper 4K as well"**. Accepted: master MA, quiet r1-2, hero, poster, card tight. Not runtime-qualified; licence not cleared. `retro-anime-wall` stays the owner's ChatGPT job.

## Owner cancel (#1138) proved live on ComfyUI 0.35.0 — 27 September 2026 (16:41-16:44 local)

Four cheap SFW `wai` jobs were cancelled through the Studio's `POST /api/jobs/<id>/cancel` on the primary backend. Every job ended `cancelled`, with who and when recorded. The three jobs that had reached ComfyUI also record the prompt ID, ComfyUI's reply and the `/queue` observations.
- **Studio-queued** (`0519691a`): settled at once; nothing was sent.
- **Running** (`660e5525` / `fb0f28c0`): the targeted `POST /interrupt {"prompt_id"}` was sent after `/queue` listed exactly that prompt, and ComfyUI logged `Interrupting prompt fb0f28c0-…`. It took 25 s to settle, because ComfyUI finished a cold checkpoint load before it stopped.
- **Batch of 3** (`4cfc70ca`): interrupted on output 2. Output 1 was kept; output 3 was never submitted.
- **Pending in ComfyUI's queue** (`3ffa0b39`, output 2 `a898e17f` waiting behind the driver's own blocker prompt): dequeued 1.9 s after the request. Output 1 was kept, and the blocker ran on to `success`.

ComfyUI's `got prompt` count matched one POST per submission, with no resubmit. The queue was empty after each case. Resume on a cancelled job is refused.

At 16:51 the running card's **Cancel** button was also clicked in a headless browser (job `f9687adc`, prompt `9454cfd3`). The card showed "Stops the render in ComfyUI. Finished outputs are kept. Nothing is retried.", the confirm dialog opened, and the page sent one cancel POST. The job was `cancelled` 0.58 s after the click.

Not verified live: a lost interrupt reply, the refusal paths, and restart reconciliation (covered offline by the FakeStudio tests). Evidence: `experiments/curated/cancel-live-20260927/`. No output was judged; generated only.

## Second seeds for two single-seed studies — 27 September 2026 (07:59-08:37 local)

**Restyle denoise (#351):** seed 2026092762 at 0.75 and 0.85 on both sources (prompts `5e206d1b`, `c72f866d`, `4cb2e6f3`, `a84e184a`; 45-83 s, primary). Judged blind, this time with face, hand and prop crops recorded. Platform tied; on carto, 0.75 again kept the compass that 0.85 dropped, but its mean was only 0.17 higher (4.00 against 3.83), a tie under the rubric's 0.3 rule. Over 2 sources × 2 seeds, 0.75 is ahead on mean in 1 of 4 comparisons and ties in 3 (pooled 4.17 against 4.00, a tie); it never scored lower, and it was ahead on verdict and control on both seed-1 sources. **Qwen-Image 2.1 steps (#1028):** char and prop at seed + 100, 16 against 25 steps (`13b4878d`, `5b1ec3b1` at 08:35-08:37 against `f6ec0d2e`, `0e91964d`, which ran at 07:59 and 08:02 inside the Pruna session). Blind, 25 steps is keep on 3 of 4 cells over both seeds and 16 steps on 1 of 4, so the 25-step default holds. Evidence: the `seed2-lab2/` folders under `experiments/curated/restyle-denoise-20260927/` and `qi21-steps-20260927/`. Generated and agent-judged only; not art acceptance, not licence clearance.

## Every prompt now records its Windows commit peak (#302) — 27 September 2026 (09:13-09:18 local)

On branch `claude/lab3-commit-telemetry`, the Studio samples Windows commit every 0.5 s while each prompt runs. It keeps the peak and the minimum headroom in `job.host_commit_windows`. The finished-run line adds "Memory was tight" only when headroom fell below 16 GiB.

Proved with one job per family, each checked against an independent 0.5 s sampler: the Studio's figures agreed within 0.01 GiB.
- `wai`: prompt `e39d2c83`, peak 63.1 %, 35.32 GiB left
- `zimage-fast`: prompt `fb5ad836`, peak 75.1 %, 23.82 GiB left
- `qwen21-t2i`: prompt `858d462e`, peak 76.4 %, 22.55 GiB left

A read costs 47 µs. Receipts are in `experiments/curated/perf-20260927/telemetry/`. No quality judgement was made.

## Back-to-back Qwen-Image 2.1 jobs no longer need a manual `/free` (opt-in) — 27 September 2026 (08:46-09:05 local)

A `qwen21-rgba` job leaves the qwen21 ComfyUI holding enough host commit that the next heavy job reads 26.5-27.6 GiB of headroom, and the 32 GiB gate refused it. With current main, 7 creates were refused across three runs. Every job after the first needed a manual `POST /free`, which crossed 32 GiB after 7.0-11.0 s. A `batch_count` 3 job ended `partial` after output 1 (job `66353ab7`, prompt `b3a81b85`).

The new opt-in `commit_gate_release_seconds` (branch `claude/lab3-commit-release`, #305) keeps the gate itself unchanged. Instead of refusing a measured shortfall, the Studio queues the job and, just before `/prompt`, frees that job's own idle backend. It then admits only on a fresh passing reading. Result: 6 of 6 outputs completed with no refusal and no manual step, after releases of 7.0-11.5 s:
- three sequential jobs, prompts `f3801bb7`, `85d0f8a6`, `8d431fc8`, 66.1-71.2 s each including the release;
- one batch of 3, prompts `5872c64a`, `6e5df8d0`, `a7b637fc`.

Nothing got faster: the reload after a release is the same cold load, and the generation part was 3-10 s slower on three samples, cause not isolated. A manual `/free` measured every 0.2 s first *lowered* headroom from 27.4 to 12.7 GiB, as the weights moved into RAM, before it settled at 46.2 GiB. So the release is skipped at or below 22 GiB: a 16 GiB transient budget plus a 6 GiB margin.

The owner's `config/local.json` now has `commit_gate_release_seconds: 45`. It has no effect until the PR merges and the Studio restarts. Receipts are in `experiments/curated/perf-20260927/`. This was a scheduling benchmark only: no quality judgement, not art acceptance.

## Klein-matched LoRAs (#764): three downloaded, blind-tested, parked — 27 September 2026 (08:10-08:26 local)

Three Apache-2.0 Hugging Face LoRAs declared for FLUX.2 Klein were downloaded with SHA-256 checks and pinned in `models/library.json`: pixel art (Klein 4B, `24e938f5…`), isometric (Klein 9B, `633467a5…`) and consistency V2 (Klein 9B edits, `61db2017…`). They were tested on the primary backend in 24 serial research cells (LoRA 1.0 against none, same seed and words, 2 seeds each), judged blind. The words alone were preferred on 3 of 4 pixel-art pairs (ComfyUI also left 6 modulation keys of that LoRA unloaded) and on 3 of 4 isometric pairs. The consistency LoRA was closer to the source on 2 of 4 edits (1 against, 1 tie), lowered face drift on background changes, but raised saturation. All three are parked; no recipe was added. Evidence: `experiments/curated/klein-loras-20260927/`. Generated and agent-judged only: not art acceptance, not licence clearance (Klein 9B itself is FLUX non-commercial).

## Qwen-Image 2.1: multi-reference identity, text-heavy prompts and the Pruna 8-step LoRA — 27 September 2026 (07:30-08:06 local)

On the isolated qwen21 backend, straight to ComfyUI unless noted, with one seed per cell. **Identity edit**: the fantasy pack traveller as 1, 3 and 5 references on the `qwen21-edit` graph (prompts `be316486` 126.2 s, `bb5ecbfc` 286.1 s, `31e15e37` 470.1 s). One reference kept the face, including the unprompted earrings. Three also carried the costume (boots, trousers, satchel). Five also showed the costume picture's belt and image 5's teal lantern, but its prompt also named the costume picture and asked for image 5's lantern, so that is not an effect of the references alone. Each extra reference adds text-encoder time. **Text-heavy**: two Studio `qwen21-t2i` jobs (`4b938317` menu 81.8 s, `af4fef50` infographic 75.8 s) spelled 12 of 12 requested strings exactly (6 each); the menu drifted semi-photographic, and one icon was wrong. **Pruna 8-step v0.1** (downloaded, SHA-256 `f0865d68…`, Qwen Research License): it loads on the int8 model; blind, it is level with the 25-step base on char and prop (the scene prompt came out photographic in every condition), and it doubled the lantern on 2 of 2 character seeds. The sampler drops from 16 s to 5 s, but the whole job does not (55-56 s warm against 31-61 s), because the 8.9 GB text encoder evicts the diffusion model on every new prompt; host commit peaked at 80.1-89.5 % with the LoRA against 76.3-78.0 % without it (2.5-12.8 points above the matching no-LoRA run, from differing starting levels; the LoRA's own cost was not isolated). Parked. Evidence: `experiments/curated/qi21-lab2-20260927/`. Generated and agent-judged only; not art acceptance, not licence clearance.

## Qwen-Image 2.1: RGBA cleanup proved on three new sprites (despeckle mode added), t2i and edit re-proved as RGB — 27 September 2026 (07:14-07:26 local)

Three `qwen21-rgba` Studio jobs on the isolated backend, one seed each: knight `7179db99` / prompt `f0fb24bb` 72.6 s (832x1248), sword `0b6b83b7` / `1f902a83` 55.7 s, crystal `254d368d` / `b3e4f7fe` 63.4 s (1024²); host commit peaked at 76-77 %, and the 32 GiB headroom gate refused each follow-up job until the qwen21 cache was released (`POST /free`, asynchronous, about 15 s). Every raw output had the #878 alpha dust (bbox = whole canvas, 15-20k matte components). `rgba-cleanup` gave one component on the knight and the sword; the crystal kept 16 specks of 1-12 px at alpha exactly 8 around its glow, so `game_asset_media.py cleanup --mode rgba-despeckle` now also clears regions that never reach alpha 32 and are detached once the dust is snapped to 0 (16 regions, 36 px, each joined to the glow only through alpha 1-7 dust in the raw file; the 5 real pieces including the requested sparkles kept). All four despeckled sprites, including the 23 September proof, pack with no edge warning. Evidence: `experiments/curated/qwen21-alpha-cleanup/2026-09-27/`. The same session re-proved `qwen21-t2i` (job `c11448cc` / prompt `7e6fdf05`, 57.4 s) and `qwen21-edit` (`74597f0d` / `6bb11e5a`, 114.7 s) through the Studio after #1059: both PNGs are RGB with no alpha channel and match their briefs, so both are `verified: true` again (receipts in `.../2026-09-27/reproof/`). Pixel measurements, contact sheets and agent inspection only: not art acceptance, not licence clearance.

## Restyle (WAI) denoise sweep, blind — 27 September 2026 (06:43-07:04 local)

Eight direct-ComfyUI runs on the primary of the shipped `restyle-wai` graph: two original SFW sources × denoise 0.6/0.75/0.85/0.95, seed 2026092761, other controls at the defaults. Prompt IDs: platform-d60 `081f0317`, platform-d75 `017a3589`, platform-d85 `253fa1b5`, platform-d95 `87a2e871`, carto-d60 `b4c77d34`, carto-d75 `2f946d69`, carto-d85 `d1d7946c`, carto-d95 `e16b10e9`. Blind agent verdicts: 0.60 and 0.75 kept layout and props on both sources (keep, control 4); the 0.85 default and 0.95 dropped named props or framing (fixable, control 3). The style scored 4-5 at every level. Jobs took 107-198 s at 79.3-85.3 % peak host commit; there was no #89 crash. The judgements recorded no face or hand crops and four of eight are whole-frame only, so they fall short of the rubric's crop evidence and need a re-judge before they carry rubric weight. The catalog default is unchanged; making 0.75 the default is proposed in `experiments/curated/restyle-denoise-20260927/` (refs #351). Generated and agent-inspected only: not art acceptance and not licence clearance.

## Asset-kit candidates: four worlds and two helper states, Z-Image preferred on one seed — 27 September 2026 (05:00-06:40 local)

A one-seed comparison on the Night Shift brief (1344x768) ran Z-Image fp8, Qwen-Image 2.1, Krea GGUF + retro LoRA, the Krea GGUF atelier stack and WAI; the Krea retro run had its LoRA trigger prepended and WAI got a tag rewrite with a negative prompt, so only three routes saw identical wording. On that one seed Z-Image matched the cel-anime brief best; more seeds are needed before calling it a winner. In the master series, 11 of 12 further same-text Z-Image seeds took 9.1-14.9 s, but one (`minimal-pro-master-z4`) took 190.2 s for an unrecorded reason. Qwen-Image 2.1 followed the prompt most literally, but drew a seated person in 8 of 8 early retro/atelier candidates, until an empty-room rewording fixed it. The Krea atelier comparison hit the ComfyUI slow state (65-77 s/step, 1244 s), which the qwen21 switch-and-return cleared. In all, 45 candidates were produced: Retro Anime, Atelier, Sakura and Minimal Pro masters on both Qwen-Image 2.1 and Z-Image, plus four RGBA helper states on `qwen21-rgba` with true alpha. The Studio's 32 GiB headroom gate refused three of those RGBA jobs until the qwen21 cache was freed between jobs. Prompt IDs, Studio job IDs with each job's exact submitted recipe and graph, SHA-256 values, rubric judgements, contact sheets and an agent shortlist are in `experiments/curated/asset-kit-20260927/`. The full PNGs stay local in ComfyUI `output/Research/lab-20260927/asset-kit/`. These are candidates only, generated and agent-judged: not art acceptance, not source review and not licence clearance. Qwen-Image 2.1 is non-commercial; Z-Image Turbo is Apache-2.0. The owner still has to pick an anchor before any derivatives, and the `adaptive-pilot-world` record is unchanged.

## Z-Image fp8 with the four installed anime LoRAs, blind — 27 September 2026 (06:00-06:29 local)

Fifteen pictures were submitted straight to ComfyUI on the primary: the `zimage-fast` graph plus one LoRA at 0.8 (none, z-image-anime-v1, anime_style_v1, elusarca with its trigger, aimaginedworlds) × three original SFW prompts, one seed each. Prompt IDs: p1-none `12f30529`, p1-zanime `860a3113`, p1-animestyle `4453fc04`, p1-elusarca `aee0fe89`, p1-aimagined `6aa1f94d`, p2-none `2f603b46`, p2-zanime `934c735f`, p2-animestyle `a33a103d`, p2-elusarca `7bb49604`, p2-aimagined `37dc786e`, p3-none `7175b876`, p3-zanime `c2b691c9`, p3-animestyle `0eea3d4a`, p3-elusarca `db7fd929`, p3-aimagined `e1e0e871`. Blind agent means: zanime 4.32 (3/3 keep), none 4.03, elusarca 4.00, aimagined 3.87, animestyle 3.72. Under the rubric's 0.3 rule, zanime ties with none; its 0.32-0.60 leads over the other three rest on one seed per prompt. The base model already draws cel anime from this wording. The first LoRA after the base, with the text unchanged, took 13-18 s. Every later LoRA swap took 94-185 s even with the text unchanged; the cause was not isolated. There is no recipe change. Evidence is in `experiments/curated/zimage-anime-loras-20260927/` (refs #357). Generated and agent-inspected only: not art acceptance and not licence clearance.

## Recipe thumbnails: 31 of 35 missing recipes now have a Creative Bundles example — 27 September 2026 (03:58-04:55 local)

33 serial Studio jobs on the primary backend, one per recipe that had no showcase entry, each at the recipe's authored defaults; the nine Krea recipes ran on the GGUF twin `krea-anime-atelier-gguf` (same bindings) because the fp8 presets take about ten minutes each here. All 33 completed and every PNG was opened. 31 went into `app/static/bundle-showcase.json` as `examples/recipe-thumbs-20260927/<recipe-id>.jpg` (704 px, under 142 KB) with prompt IDs, SHA-256 values and per-job receipts in `experiments/curated/recipe-thumbs-20260927/`. Two renders stayed local: `pearly-anima-mix-v10-portrait` (read as youthful with body emphasis) and `krea-dark-scifi-comic-warrior` (a franchise-soldier lookalike). The two `adult-illustration` wildcard recipes were not run. Timing: Anima/SDXL 18-51 s per job, Krea GGUF 218-393 s (sampling ~4-5 s/step; the rest was the CPU text encode while host commit sat at 55-71 %). Generated and agent-inspected only, not art acceptance and not licence clearance; catalog `verified` flags unchanged.

## Qwen-Image 2.1 INT8 step ladder, blind — 27 September 2026 (05:23-05:34 local)

Twelve pictures and one 4-step warm-up were submitted straight to ComfyUI on the isolated `qwen21` backend (port 8196). The graph was the shipped `qwen21-t2i` at 1024x1024 with three prompts (character, scene, prop) × 10/16/25/40 steps, one seed each. Prompt IDs and whole-job `exec_s`: char-s10 `09dc76ab` 21.9 s, char-s16 `cbe98bc7` 20.8 s, char-s25 `08f24b32` 56.3 s, char-s40 `6d8986d8` 85.4 s, scene-s10 `808d9e3a` 42.4 s, scene-s16 `8af638b8` 38.5 s, scene-s25 `45d250c7` 58.4 s, scene-s40 `a0de8612` 99.3 s, prop-s10 `69b3124d` 48.5 s, prop-s16 `b11ee8f9` 19.3 s, prop-s25 `e6e0acdb` 56.0 s, prop-s40 `f22d211d` 37.0 s. The sampler ran at about 0.63 s/step when not paging, and host commit peaked at 77-82 %. Blind agent verdicts: 10 steps fixable on 2 of 3 prompts; 16 steps drew pseudo-lettering on the prop; 25 and 40 steps kept on both the character and the prop; the scene came out photographic at every step count (reject). The 25-step default holds. Evidence is in `experiments/curated/qi21-steps-20260927/` (refs #1028). These are generated and agent-inspected results only, not art acceptance. The Qwen Research License is non-commercial, and a render is not licence clearance.

## Qwen-Image 2.1 native 2K square: 2048² runs, paging-bound — 26 September 2026 (night local)

One frozen Studio `qwen21-t2i` job at 2048x2048 on the isolated backend: job `252c3ebe`, prompt `3593cd92`, seed 2026092601, 25 steps, completed in 353.0 s. The run spilled 11.9 GB into shared RAM (1.2 GB retained after), so native 2K works on this 16 GB card but 1 MP stays the everyday size. The 2048² PNG was opened and matches the brief; 11.5 % of pixels carry the same faint partial alpha as the 1MP proofs. Full receipts in `experiments/curated/qwen21-2048-20260926/`. Before the run, five `uncertain` restart leftovers blocked the backend-switch gate; their prompts were verified absent from ComfyUI history, three were stop-tracked with that reason and two were already stopped records from 14 September — recipes and prompt IDs retained, nothing resubmitted, and backend switching works for the owner again. Generated and agent-inspected only, not art acceptance and not licence clearance. #739 stays open for the 3-6 reference identity edit, text-heavy prompt, LoRA status and VRAM-arbitration note.

## SFW night lighting LoRA comparison — 25 September 2026 (04:33 local)

Five serial Studio `wai` jobs completed on the primary backend with the verified Illustrious build of Civitai model 1711037: three strengths (0, 0.6, 1.0) on seed 2026092501 and a 0/0.6 repeat on seed 2026092502. The LoRA made both scenes darker; 0.6 kept the adult subject, coat, lantern and bridge readable, while 1.0 lost much background and coat detail. All five 832 x 1216 PNGs were opened; exact Studio job and ComfyUI prompt IDs, recipes, output hashes and inspection notes are in `experiments/curated/sfw-lighting-qualification/README.md`. The weight matched the listed SHA-256 and is pinned in `models/library.json`. This is generated and agent-inspected evidence only, not owner art acceptance or licence clearance; the `wai` catalog `verified` flag was not changed. The LoRA listing flags and WAI creator terms remain separate from runtime success.

## NSFW lab closeout: p93 judged 7/7, G24 closed, all 552 cells organised and saved — 25 September 2026 (night local)

Executed through Studio on the primary. Generated and agent-inspected only, not art acceptance and not licence clearance. Catalog `verified` was not changed. q-29 and q-31 stay open.

P93 held 7/7, judged from the files (all receipts 404, job store cleared; files 20:13–20:15, no prompt ids recorded): G24 CLOSES (crawl-as-bend, portrait, seated rear, Anima/JANIMA ports x2, all intact), C1 `from below` measured on the miko pair. Session organisation: 552 judged cells (waves p10–p93) each have a contact JPEG in `examples/nsfw-lab/` (gitignored) with a tracked `MANIFEST.json` entry (670/670 `verify` ok) plus `index.html`; full PNGs hardlink-sorted under `ComfyUI/output/Studio-lab-20260923/` (`by-wave/`, `by-character/`); resume map in `experiments/curated/nsfw-lab-20260923/INDEX.md`. To resume: read INDEX.md, pick the next lever from TECHNIQUES.md, queue 6–10 cells. Still open: second LoRA adapter (Civitai 403), q-29/q-31, four source conflicts, fresh PR for this branch (PR #899 merged 24 September 2026 15:26 UTC).

The per-pass entries p92–p4 are kept as historical record in [LEDGER.md](experiments/curated/nsfw-lab-20260923/LEDGER.md); this p93 closeout stays the current summary.

## Franchise labs, fast families only — 23 September 2026 (20:25 local)

Executed through Studio on the primary. Notes are `experiments/curated/nsfw-lab-20260923/FINDINGS.md` and `experiments/curated/style-lab-20260923/FINDINGS.md`. Generated and agent-inspected only, not art acceptance and not licence clearance. Catalog `verified` was not changed. q-29 and q-31 stay open. No Creative Bundle entry. No many-minute model. Pictures stay under the ComfyUI `output/Studio` folder.

NSFW jobs, all completed with a still: Narberal `872bb18d` / `677d8652`, Luna `5bb35721` / `0ac4d893`, Priscilla `afd22199` / `2ad9ed78`, Himeno `7a0d0d76` / `b7d2516e`, Scathach `621e2e6e` / `e7de8278`, Zhu Yuan `445e7734` / `6d2e8987`, Black Swan `da6ad455` / `8a93cf18`, Tamarinne `84217db5` / `3b7042bf`, Übel `b24a6081` / `beb477e1`, Yinlin `8c5cfc8a` / `d6d0e2ce`.

Clothed jobs, LoRA strength 0: Megumin hat `b333516d` / `9ca15bc7`, Momo shoe `3152f80e` / `52c59ee8`, Zero Two background `92831cc0` / `1eb2789d`, Alya coat `d0ab2ae1` / `db711304`, Hina walk `061a5427` / `ad8424de`, Frieren meadow `8e38a9e7` / `ddf512fc`. The meadow still exists. Owner correction, 20:42 local: a youthful face on Frieren, or on another adult-in-canon character, does not move them to the clothed lab and does not change the next prompt. The library cell `ef9cf294` / `457d0611` is counted.

Receipts are under `C:/Users/jekyt/source/local-asset-studio/experiments/runs` because `experiments_root` points there. ComfyUI spilled 6.0 GB on Priscilla and 5.6 GB on Zhu Yuan; both times the queue was empty before a restart. Dead prompt ids from earlier the same day were not resubmitted.

Not run: One Obsession, Pearly, and any many-minute workflow.

By 23:19 the same lab had queued nine more technique cells and three see-through cells. The usable writeup is `experiments/curated/nsfw-lab-20260923/TECHNIQUES.md`. The rear open-skirt stack held on Shalltear, Artoria, and mostly Black Swan and Yinlin, and it left Albedo's white dress closed. Front "hands on thighs" lost to the desk, the throne, and the wall. See-through Clothes Illustrious (`see_through_clothes.safetensors`, Civitai version 1610854, strength 1, trigger `seethroughILL`) made that white dress transparent and made darker dresses glossy. Jobs `5e462af7` / `c9500679`, `d33ff53d` / `aa4133c8`, `1a1e5192` / `3f0bb896`. Not art acceptance and not licence clearance.

## `zimage-fast` Studio-proved, Krea trigger follow-up, krea-refine on GGUF — 23 September 2026 (07:14-07:36)

The overnight lab's last runs before the owner's shutdown. Evidence under `experiments/curated/overnight-20260923/` (the lab's
final PR). Generated and agent-judged only, not art acceptance; HUMAN_TODO unchanged.

- **`zimage-fast`** (`zimage-fp8/proof/`). One Studio job at the authored defaults, 07:32:45: job `4f5974cc`, prompt `9bc91aa8`,
  57 s wall, 0.75 s/step, 79 MB shared (no spill), agent-judged keep. The preset is now `verified: true`.
- **Krea trigger follow-up** (`krea-trigger/followup/`, 12 prompts, 07:17-07:36, blind). With no trigger, no picture had text
  (0/3), and the look held: a blind style tie with the triggered pictures on every seed. The trigger at the start painted text 1/3,
  and at Niji 0.7 1/3. With Niji off, the picture was plainer on all three seeds. Over both runs: untriggered 0/5, triggered at the
  start 3/5. Dropping `@NJSW33T` from the atelier prompts is recommended, not applied (the owner's call).
- **krea-refine on GGUF** (`krea-refine-foxes/gguf/`, 3 prompts, 07:14-07:17). GGUF with the CPU encoder: 84 s on first load,
  then 26-28 s, against 338-373 s on fp8. Blind pairs tied.
- **Style+Pose seed 71** was rescored under R9: two records went to control 1 and reject (a walking figure).
- **Not run:** the Klein restyle split test (colours only against foot only). The code is in `klein-restyle/klein_restyle.py`;
  the lab paused before its first job, so the foot fix stays confounded.

## Z-Image fp8 with the CPU text encoder, the painted Krea trigger, Style+Pose weights — 23 September 2026 (06:23-07:10)

Executed straight against ComfyUI 0.35.0 on the primary unless noted; evidence under `experiments/curated/overnight-20260923/`
(#893). Generated and agent-judged only, not art acceptance; HUMAN_TODO unchanged.

- **Z-Image** (`zimage-fp8/`, 13 prompts, 06:23-06:54). The installed fp8 build with `CLIPLoader` `device: cpu` sampled at 0.72-0.77 s/step
  and took 37-76 s per 1024x1024 image (29-65 s of it the CPU encode), with no spill. The same build with the encoder on the GPU took
  71 s on a fresh load, then 532-533 s (58.6-59.7 s/step; the 7.7 GB encoder stayed resident). The shipped bf16 preset took 308 s in the
  census. bf16 with the CPU encoder sampled fast, but its decode spilled (32-34 s). Blind tie on three cases (9 keeps). #893 pins the fp8
  file and adds `zimage-fast` (`verified: false` until a Studio proof). *(Proved at 07:32, see above.)*
- **Krea trigger** (`krea-trigger/`, 8 prompts, 06:54-07:08, blind). On `krea-anime-atelier-gguf` the `@NJSW33T` trigger was painted as text
  with the trigger at the start 2/2, at the end 2/2, and at the start without TextFusion 1/2; with no trigger, 0/2. This supersedes
  "a trigger-position test is the next step" in the GGUF section below. A 3-seed look comparison with and without the trigger is the
  next step. *(Done at 07:36, see the section above: no trigger 0/3 text, same look.)*
- **Style+Pose** (`stylepose-pack/`, 6 Studio jobs, 07:07-07:10). Style weight 0.45 and 0.3 removed the neon burn that all 18 runs showed at
  the default 0.7 (#890); seed 71 still misses the raised arm at every weight.

## `krea-refine` default 0.35 → 0.25 after the fox-shrine refine — 23 September 2026 (05:31-06:09)

Six Studio jobs of `krea-refine` on `Studio/krea-style-lab_00001_.png` with the shrine's own prompt (`experiments/curated/overnight-20260923/krea-refine-foxes/`): at denoise 0.25 (jobs `36e5d833`, `0cba57ec`, `0887896e`) all four foxes were kept with clearer faces on 3 of 3 seeds (agent-judged keep, keep, fixable); at 0.35 (jobs `9602e836`, `36537036`, `f5427eb8`) foxes were lost or doubled on 3 of 3 (reject, reject, fixable). Each job took 338-420 s on the fp8 build. The preset default is now 0.25 and the former `Light touch (denoise 0.25)` variant is now `Stronger (denoise 0.35, the old default)` (#886); the continuation test follows the rename. The preset stays `verified: true` on these Studio executions. Not art acceptance; HUMAN_TODO unchanged.

## Krea 2 Q5_K_M GGUF with the text encoder on the CPU: measured and proved — 23 September 2026 (03:32-05:26)

Supersedes the "Krea 2 Q5 GGUF download in progress / comparison not run" lines further down (12 September); those stay
as history. The file `diffusion_models/krea2_turbo-Q5_K_M.gguf` (vantagewithai/Krea-2-Turbo-GGUF rev `390847e2`, SHA-256
`dcba1696…061dd`) is complete and pinned as `krea-turbo-q5km-gguf` (#873). Executed straight against ComfyUI 0.35.0 on the
primary (`experiments/curated/overnight-20260923/krea-gguf/`): with `CLIPLoader` `device: cpu` the GGUF samples at
2.37-2.45 s/step and takes 77-101 s per new prompt, against 175-544 s for the fp8 build with its encoder on the GPU. It
was a blind tie with fp8 on three showcase seeds. The GGUF with the encoder on the GPU is the worst case: 112 s/step. The
atelier target-stack recipe took 173.2 s on it (prompt `976da1a8`), against 827.6 s for fp8. The new presets
`krea-portrait-gguf` (Studio job `c6049b90`, prompt `268f4be5`, 133.3 s) and `krea-anime-atelier-gguf` (job `29e468ca`,
prompt `6a856a23`, 114.6 s) were proved through the Studio on backend `primary` and are `verified: true` (#880). The atelier
proof painted a faint `@NJSW33T` watermark; a trigger-position test is the next step. *(Done at 07:08, see the section above: the trigger word is painted wherever it sits.)* Generated and agent-judged only, not
art acceptance; the Krea 2 Community License terms are recorded, not cleared. HUMAN_TODO unchanged.

## Qwen-Image 2.1 Studio proofs and the backend-switch fixes — 23 September 2026 (05:05–05:11)

The first live backend switches of the night. #863 stopped a stopped-tracking uncertain record from blocking switches
(two records from 12 September had blocked them since 14 September), and #870 made a probe timeout with no listening
socket count as offline (Windows refuses a closed loopback port only after about 2.05 s, past the 2 s probe, so every
switch had been refused as "queue state unknown"). With both merged and the Studio restarted, the switch to
*Qwen-Image 2.1 · isolated* completed in about 40 s and the switch back in about 40 s; the primary returned on 8188 at
`--reserve-vram 0.6 --disable-pinned-memory`.

Studio proofs, seed 2026092211, 25 steps, commit gate enforced (58.6 / 36.8 / 37.1 GiB free at submission):
`qwen21-t2i` job `be94bd02` 52.9 s (was 686.6 s before the 3 GiB-reserve launcher), `qwen21-rgba` job `b377572d`
28.2 s with native alpha, `qwen21-edit` job `dc8f18f8` 78.6 s. All three recipes are now `verified: true`
(`docs/QWEN-IMAGE-21.md`, *Studio proofs*). Agent-inspected only; not art acceptance; Qwen Research License,
non-commercial. #739 stays open for the 2048², multi-reference, text-heavy, LoRA and VRAM-arbitration items.

*Correction, 26 September 2026:* #1059 routed `qwen21-t2i` and `qwen21-edit` through `SplitImageWithAlpha` so they
save RGB (#878), and both went back to `verified: false` until a Studio re-proof; only `qwen21-rgba` stays verified.

## GPU memory on this card: spill measured, reserve default kept at 0.6 — 23 September 2026 (02:40)

ComfyUI's free-VRAM figure ignores what dwm and other apps hold (0.9–2.3 GB for dwm alone tonight), so a
model it logs as `loaded completely` can spill into WDDM shared memory. Measured, not inferred
(`experiments/curated/vram-spill-20260923/`, method in `docs/RUNTIME-PRECONDITIONS.md` §8):

- **Qwen-Image 2.1** (isolated v0.37.0 backend, 8 steps at 832x1248): 12.5–17.7 s/step while spilling,
  **0.68 s/step** with `--reserve-vram 3` (the text encoder is evicted and the 7B model stays resident).
- **Krea 2 fp8 on the primary** (`krea-portrait` graph, seed 2026091103, 8 steps): at reserve 0.6 with pinned
  memory on, the load **crashed** (access violation in `load_torch_file`); at reserve 0.6 with pinned memory
  off, **35.4 s/step** (prompt `e3cec74f`, 423.5 s); at the measured reserve 2.9, **95 s/step** (prompt
  `b53ee807`, 836 s) because the model loaded partially with 53 per-step LoRA patches and still spilled 4.5 GB.

So #845's measured reserve is opt-in for the primary (`"primary_reserve_vram": "auto"`) and the default is
0.6 again; what #845 keeps: pinned memory off on the desktop start path too (Start-Studio now launches the
Studio's own argv through `C:/AI/Start-ComfyUI.ps1 -ArgumentsFile`), per-job GPU memory peaks with a
"Complete, but slowly: GPU memory spilled …" message, and `gpu_memory` in `/api/health`. Krea 2 still spills
at 13.1 GB; its fix is a smaller quantization (next slice). Both renders completed; neither is inspected
as art.

## LoRA smokes on WAI, NoobAI and Pony; LoRA disk audit — 23 September 2026 (00:04-01:57)

**Executed.** Eleven SDXL-family LoRAs from the civitai shortlists were downloaded with
`scripts/civitai-fetch.py` (00:09-00:40, 2,645.8 MB). Every receipt's SHA-256 matches the listing, and all eleven
are pinned in `models/library.json`. The NoobAI builds match the installed eps checkpoint; the v-pred-only Flat
Color and MeMaXL NoobAI builds were skipped. Then 25 renders ran straight against primary ComfyUI (01:42-01:56)
under the GPU lease: one no-LoRA control plus two strengths per LoRA on WAI v17 (5 LoRAs), NoobAI-XL 1.1 (3) and
Pony V6 (3), all at seed `2026092301`. The first NoobAI and first Pony controls each failed once with the known
`CheckpointLoaderSimple` / `free_memory` IndexError before sampling. Each was retried once and succeeded. An
agent inspected every image; no LoRA collapsed.

**Smoke winners.** WAI: Masterpiece v3 at 0.4, Stabilizer illus01 at 0.5 and Velvet Colorful Lines at 0.6.
NoobAI (hobby/non-commercial): Flat Color (Illustrious build) at 0.85 and Masterpiece eps at 0.4. Pony: Gothic
Neon at 0.85 and Hands at 0.6, with Dramatic Lighting at 0.6 also kept as a lighting option. Loser: the NoobAI
Stabilizer, which went semi-real without style words and dropped the orb at 1.0. Seven of these have
`presets/settings-kb.json` entries with their prompt IDs; Dramatic Lighting and the two utilities (Micro Details,
Hands Illu) are recorded only in the curated README.
Evidence: `experiments/curated/lora-smoke-20260923/README.md`; sheets in `examples/lora-smoke/`.

**Audit (#762), no files touched.** All 85 LoRAs on disk were hashed. The 77 pinned files match their pins. Eight
files are unpinned orphans (Klein and Z-Image), seven are nsfw-flagged on civitai, and two pins carry the wrong
family. `Krea2_TextFusion_Refusal_Reduction` is recommended off the hot path; the decision is HUMAN_TODO q-32.
Details: `docs/research/LORA-DISK-AUDIT-2026-09-23.md`. A smoke pass is not art acceptance, and a civitai flag is
not licence clearance.

## SDXL drawn-skeleton route `wai-skeleton` — research 22–23 September 2026 (#761, #445)

Executed straight against ComfyUI (not the Studio), 23:35 on 22 September to 00:30 on 23 September: 63 WAI v17 /
Animagine XL 4 pictures from two skeletons drawn by the pose editor's code, prompt IDs and timings in
`experiments/curated/style-pose-matrix/2026-09-22-sdxl-skeleton/README.md`. Result: Xinsir OpenPose at strength 0.8
over all steps holds the drawn pose with the WAI look intact; the guide must be drawn in the controlnet_aux
convention (new renderer `studio.coco18-openpose-xinsir/v1`, 99.94–99.99 % pixel agreement with the installed
controlnet_aux 1.1.5 drawing), since thin Klein lines lost the bent figure on 3 of 3 seeds. Union and Animagine were
not adopted. Two Animagine prompts failed once with the known `free_memory` IndexError and succeeded on one retry.

Plan, not yet a result: the Studio proving run of `wai-skeleton` (`research-scripts/prove_wai_skeleton.py`) once the
branch is in the checkout the Studio serves; until then the catalog entry stays `verified: false`. Nothing here is
art acceptance or licence clearance; HUMAN_TODO items unchanged.

Correction, 23 September 2026: that Studio proving run has now happened, after #843 merged and the Studio restarted.
`prove_wai_skeleton.py --guide render` drew the action skeleton through `POST /api/pose/render` (byte-identical to the
committed `skeleton-action.openpose.png`) and made one `POST /api/jobs`. Job `6a342bbf-995f-466e-9e51-2bf169b11460`,
prompt `9f3bea4a-b7f4-4a68-b1e9-c766ab213816`, `created_at` 2026-09-23 02:41:36, seed 2026092201, 832x1216, 36.4 s
on the primary. An agent inspected it: the pose follows the guide and the clean WAI finish is kept. `wai-skeleton`
is now `verified: true` with that execution note (#855). This is generated and agent-inspected only, not art
acceptance or licence clearance.

## Operator disposition publication candidate — 22 September 2026

Stop tracking and local abandonment now use the existing scoped observation-state
publisher before live acknowledgement. Explicit retries preserve an exact visible
attempt's identity while repeating every required publication barrier; readback
alone never proves durability. The first eight new regression methods produced
31 assertion failures before the production fix. Native hosted qualification and
full-suite results belong to the PR evidence, not this implementation entry.
See `docs/revision-commands/703-OBSERVATION-PUBLICATION.md` for the retry contract.
Issue #716 remains open for other state writers and platform qualification.
No runtime or generation was started; HUMAN_TODO decisions remain open.

Maintenance PR #820 merged as `dea831e7` with all hosted checks green, closing
#781 and #791. The earlier note below about those unfixed local-suite failures is
historical. Its cache limitation is tracked separately in #821.

## q-29 programme stacks merged, NSFW lab landed with local-only media — 21 September 2026 (15:30)

A Fable coordinator with two Opus 5 workers drained the adult-illustration queue and finished the overnight Grok lab. Work was in isolated worktrees; the Studio and ComfyUI were not started and nothing was generated in this pass.

**Seventeen adult-illustration PRs merged** (merge commits, never squash; every head had 9/9 hosted checks green; one fresh-context adversarial review each, no CRITICAL/HIGH anywhere; oldest first, children retargeted to `main` after each base landed):

| Stack | PR → merge SHA |
| --- | --- |
| Taxonomy | #550 `a4fa2631`, #555 `ffa36515`, #562 `ec28f2d0`, #690 `68241a1a`, #733 `0c0b75fa`, #741 `8b67948b`, #745 `0071788b`, #751 `b48b2e5e` |
| Source | #579 `f83bf5b3`, #580 `9319c1c5`, #687 `330ef10f`, #693 `c74ce62a`, #732 `a0f9e9d7`, #743 `acf4804b`, #747 `023d13b6`, #750 `1c3d3da1` |
| Standalone | #584 `c956831d` |

Conflict resolutions (#550, #579, #580, #584) were union-shaped on `.github/workflows/prompt-studio.yml`, `docs/adult-illustration/README.md` and, for #584, `agent-skills/adult-illustration/SKILL.md` (`test_agent_harness` 12/12 after). Eight Codex drafts read complete and were marked ready before merge. #561 closed by #562 as intended; #403, #405, #409, #432, #433, #437–#440 stay open. All seventeen head branches were deleted from origin after each was confirmed an ancestor of `main` with no open PR on it. Follow-ups filed: #781 (five Python 3.14 / Node / i2v failures make the local full suite red on unmodified `main`; CI's pinned 3.12 is green), #782, #785, #789, #798, #800, #801 (three exit-124 `checks` timeouts at the 600 s budget, each green on rerun), #803, #804, #807, #808 (confirmed MEDIUM: a bare `?` passes the Civitai endpoint-spelling guard; the network path is inert without `--allow-network`).

**NSFW lab landed as #783 `7b504b90`** from a fresh branch with **zero image blobs in its history** (owner decision, 21 September: lab renders stay off GitHub but remain easy to inspect locally). It carries the Grok branch's recipes, `presets/nsfw-intel.json`, twelve wildcard lists, two baseline graphs, the `/api/knowledge` route and `/static/nsfw-lab.html` gallery, and the evidence docs under `experiments/curated/nsfw-lab-20260921/` and `civitai-intake-20260921/`. Media policy: `examples/nsfw-lab/` and `examples/civitai-intake/` are gitignored for images; a tracked `MANIFEST.json` in each records 148 entries (sha256, bytes, size, job id, prompt id, cell, source PNG, inspection note; 147 reproduce byte-for-byte from their job PNG at Pillow q85, the 148th was matched by hash scan); `python scripts/lab-media.py verify|restore|index` checks, rebuilds (from job PNGs or `--from-ref`) and writes a gitignored `index.html` contact sheet per folder; the gallery shows a labelled placeholder for a missing file; `validate-repo.py` requires a manifest entry for every referenced example URL and refuses tracked binaries there. In the serving checkout: 118/118 and 30/30 verified. `origin/grok/nsfw-hentai-lab` (the only ref holding the blobs) was deleted; the local unpushed tag `local/nsfw-hentai-lab-with-images` (`d7770536`) keeps them for `restore --from-ref`. **#784 `17d84b1e`** fixed a Windows `st_ctime_ns` birth-time/change-time mismatch that had every pinned model reporting `pin_status: "mismatch"` on `main` since `5e81a5fd`.

Recorded from the Grok branch's own state notes (its CURRENT_STATE/HUMAN_TODO edits were not ported): *01:15* nine safetensors copied from `Downloads/temp2` (civitai.red origin) with `scripts/intake-downloads.py`, AniFox v2 hash matches the library pin; *02:08* ten showcase jobs (Anima/SDXL 16–40 s, Krea 2 Turbo ~9–10 min each); *02:54* twenty wave-2 adapter jobs, 14–48 s (Pony photoreal, Animagine stayed in lingerie, YumeFlux added pasties, Noob soft); *03:28* waves A–C (breast-size tags distinguish at a locked seed; `hands on thighs, five fingers, neat hands` gave the first five-finger hands; WAI `nsfw`/`explicit`/none made no difference once `nude` was in the positive; WAI glossy + from below is the strongest camera; a sheer shirt can beat a full nude; `hourglass` spawned a prop; Danbooru character tags fire without LoRAs); *03:40* wave D anatomy (puckered vs spread anus is a clean pair; `small labia` does not make an innie; spread fingers still grew six digits) and wave G costume scenes. Extra fingers remain on any active hand throughout. Generated ≠ accepted ≠ licensed; catalog `verified` stays false.

Housekeeping: three stale detached review worktrees (680, 689, 692) removed after their only differences from the merged heads proved to be line endings and one older assertion; live Codex/Grok worktrees untouched.

Not verified: any browser view of the gallery or contact sheets; owner art acceptance; licence clearance; the five #781 local failures are unfixed. HUMAN_TODO: q-29's content-envelope question stays open, q-31 (franchise character tags) added; nothing ticked.

## Merge queue drain: fourteen PRs shipped — 18 September 2026 (05:14)

A Grok session reviewed and merged the independent Codex fix queue plus the Create-workshop stack. Work was in isolated worktrees; the Studio checkout on 8191 (pid 34696, identity workspace `...\local-asset-studio`) was not switched, pulled, or restarted.

Merged (merge commits, never squash):

| PR | Merge SHA | Issue | What changed |
| --- | --- | --- | --- |
| #531 | `d1a30c79` | Fixes #464 | Fixture writer poll deadline 5s→30s on slow Windows runners |
| #534 | `5d9ba9ba` | Fixes #484 | Same-tick same-length rewrite caught by content digest |
| #526 | `8661a2f8` | Fixes #463 | Control preview compares live schema identity so stale-schema diagnostics render |
| #527 | `36306e55` | Fixes #489 | Multi-contributor facet text is semantic; provenance stays on transfers/take |
| #530 | `f1d56068` | Fixes #459 | Reference analysis admits terminal partial / stop-tracked uncertain history |
| #528 | `70502117` | Fixes #457 | Programmatic reference-review load announces `studio-prompt-state` |
| #536 | `0dc9df95` | Fixes #455 | Retirement tombstones get a separate 64-record / 512 KiB budget |
| #533 | `664190ea` | Refs #490 | Observer `finished_at` is the hard sample bound; overshoot withholds comparison arithmetic |
| #535 | `eb3fc1e1` | Fixes #468; Refs #477 | Early HTTP refusals drain bounded declared bodies |
| #529 | `96607b1b` | Fixes #491 | Rejected analysis load keeps Undo/Export visible inside `#rr-review` |
| #537 | `537fa2be` | Fixes #456 | Historical prompt-project revisions open as detached drafts |
| #540 | `7fc585d2` | Refs #539 | Focus Create workshop; I2V hold note stays a full-row `#controls` child |
| #542 | `193d7f44` | Refs #446 | Deterministic 48-cell corrected-pose screening plans; CLI JSON unauthorized receipts |
| #541 | `cf25df38` | Refs #539 | Studio layout + Arcade/Sakura skins; heading art inlined because Handler refuses `.svg` |

Each merge had hosted Check studio SUCCESS at the merged head, law-2 review with no untriaged CRITICAL/HIGH, and the three-minute aging floor. Stack: #540 then retarget #541 onto main; stacked base `codex/create-workshop-focus` was not deleted.

**Correction, 18 September 2026:** Check studio was not the full hosted oracle for the Create workshop stack. #540 head `09d3448` had Production storage safety (`mixed_batch_browser`) and Preset model readiness (`control_layout_browser`) FAILURE before merge `7fc585d2`. #541 head `313938d` merged `cf25df38` while Production storage browser was still running (same mixed-batch click timeout). Follow-up **#565** `837dda30` (head `286ebfa9`): `#jobProblems` renders into `#jobProblemsHost` outside closed Recent runs; Seed is a full-width row; the Generate dock no longer intercepts control hits. Hosted Check studio, Production storage safety, and Preset model readiness were SUCCESS at that head before merge. Refs #539 (still open).

Follow-ups filed this pass: #543 (retirement-cap docs; draft #554 exists), #545 (composed-handler drains; draft #553 exists), #546 (pose_screening CLI JSON receipts; closed by #542).

Left unmerged by policy: HUMAN_TODO q-29 adult-illustration stack (#416→#417→#419→#420→#434→#436→#441 plus mid-session #550/#555/#562); parked-red #340; draft #532 closed unmerged at 04:13 (superseded by draft #558). Mid-session PRs not in the start inventory were not merged here (#547–#562).

Not verified: live click-through on 8191 (still serving the pre-session checkout); art acceptance; licence clearance. HUMAN_TODO items were not ticked.

## Easier-issue drain: eight named defects closed — 16 September 2026 (19:35)

A Grok session drained the first easier-issue queue (one named failing scenario, no owner creative/licence decision, no GPU). Work was in isolated worktrees; the Studio checkout on 8191 was not switched or restarted.

Merged (merge commits, never squash):

| PR | Merge SHA | Issue | What changed |
| --- | --- | --- | --- |
| #516 | `4dddecaa` | #513 | Paired-observation doc allows exact shared `(job_id, result_sha256, directory)` triples; partial reuse still refused |
| #518 | `9538a432` | #487 #488 | Missing plan path is `report_unavailable`, not `incomplete`; reused-prompt payload drop is named in limitations |
| #517 | `2d75f847` | #511 | Reference-assistant runbook workspace is `.runtime/reference-session` |
| #520 | `ae33f911` | #460 | `PromptProjects.list()` SQL-projects rows; one unreadable head no longer 503s the whole list |
| #519 | `6c9442b7` | #454 | Analyze release acknowledgement clears on handle change, new analysis, and successful release |
| #515 | `f4a0a484` | #512 | Deleted listed sidecar is `invalid`, not `incomplete`; incomplete is unfinished evidence, not “still writing” |
| #521 | `27eb2e25` | #493 | Pose canvas refresh before readiness; exponential coordinates accepted; `aria-invalid` per axis |

Each PR had green hosted checks at merge (one mixed-batch lifetime red on #517 reran green), law-2 review (Codex and/or one independent pass; no untriaged CRITICAL/HIGH), and the three-minute aging floor. Local proving logs are in the session scratch, not Git.

Easier items still open (parked, not silently dropped): #490 sample-window overshoot bound; #484 same-tick rewrite (content digest already in `resource_receipts._capture_file` after #471 — needs an explicit regression test before closing); prompt/reference UI #456 #457 #463 #489 #491.

**Correction, 18 September 2026:** #484 #456 #457 #463 #489 #491 and the #490 comparison-withhold half were closed by the merge table in the 05:14 section above. #490 remains open for the remaining producer-timestamp/probe-span work.

Untouched on purpose: adult-illustration stack (HUMAN_TODO q-29); q-7/q-25/q-27/q-28/q-30; parked #340/#461; #373 suite budget; Combine remaining owner-acceptance (#422/#444/#445/#446).

Not verified: live click-through on 8191 (still serving the older checkout); art acceptance; licence clearance. HUMAN_TODO items were not ticked.

## Replace pose picture no longer keeps the old pose wording — 16 September 2026 (18:40)

**Replace pose picture with drawing** still swaps Picture 1 for the rendered stick figure and selects the skeleton recipe, and who/clothes still transfer. The pose fill is now cleared and left as a bracket, so Generate stays blocked until the drawing is described (issue #492). Redrawing while already on the skeleton recipe keeps the pose wording written for that drawing. Native fixture driver: 8/8 cases, 190 assertions, zero generation submissions. Docs for the use-case matrix and Style + Pose name the Replace action and the one-way return to a pose picture. Not verified: a click-through on the live Studio at 8191; art acceptance (HUMAN_TODO q-28).

## The face route: a character into a picture that keeps its pose and scene; the idle release measured; the night's evidence — 16 September 2026 (03:20-05:15)

- **Replace character is a recipe (PR #481, built by a worker, proved through the Studio by the coordinator):** `combine-klein-9b-replace`, fourth on
  the Combine route for a 9B picture: the shipped 9B graph with the civitai `replace_character_v1_klein` LoRA at 1.0 (strength and file as Studio
  controls). The picture to keep is image 1 (board slot *Picture to put them in*, role `composition`: its pose, camera, composition, background,
  lighting and clothes stay), the character is image 2 (*Character to keep*, the picture you continue from; only its face, hair and expression are
  taken). Three fills in reading order: image 1's pose and camera, who is in image 2, image 1's outfit and its colours; the outfit fill has its own
  meaning (`outfit`) so an engine switch never carries a character's clothes into it, and the Combine guidance says so for this recipe only (two
  review MEDIUMs fixed in the PR, the same two Codex raised). Proving jobs `7051b297…` (seed 2026091301, 832x1216, 104.9 s)
  and `2752190c…` (seed 2026091302, the default 1024x1536 canvas; 624 s from submission, most of it waiting behind a
  research render): the fantasy pack's portrait face, fringe and gold earrings on its full-body scene with coat, scarf, satchel, lantern, boots and
  platform kept. Research first, straight against ComfyUI: 3 of 3 seeds on that pair (116-132 s); 3 of 3 restoring the face on the depth Combine's
  own output, so the pack's posed full body is *pose route, then face route* and identity no longer depends on the seed; 2 of 2 carrying the owner's
  anime SHARK character into the painterly station scene in image 1's clothes (one stray glyph on one seed). Sheets: `examples/fantasy-pack/full-body-keeps-face.jpg`;
  local-only since 23 September 2026 in `examples/combine-research/` (`pose-then-face.jpg`, `replace-cross-style.jpg`, `replace-through-the-studio.jpg`), recipes 7 and 8 in the pack
  folder, HUMAN_TODO q-30 (f) and (g).
- **The idle cache release works end to end (PR #470):** the Studio restarted on main at 03:47; after the last job ended at 04:04 the release fired at
  04:14:32 (`/api/health` `cache_release`: count 1, no error); ComfyUI's python went from 5.3 GB resident with the 9B models loaded to 463 MB. The
  first job after a release pays the model reload: measured after the second release (04:40:36, ComfyUI at 441 MB), one `combine-klein-9b-replace` job at
  832x1216 (`60b161cb…`, seed 2026091303) took 121.1 s against 104.9 s warm, ComfyUI back at 12984 MB. `idle_cache_release_minutes` in `config/local.json`
  (default 10, 0 = off).
- **The night audition (PR #473):** on the owner's pair `depth_cut` 80, 86 and 92 all gave bare feet (92 loses the least of the figure; the hint says
  86-92; the values between were not run); the page-rendered guide held the drawn pose on 3 of 3 seeds; Copy Pose held on 3 of 3 through the
  Studio; a stricter instruction gave the surprised look as asked, so the earlier grin was the wording's doing. The audition script now persists
  each accepted job ID before polling (a Codex P1). `.claude/rules/evidence-docs.md` gained one rule: clock times come from receipts or Git only,
  after two section headers tonight were written more than an hour late and corrected from `state.json`.
- **Flakes and follow-ups:** PR #479 merged (the trace-file test forces a later mtime; #467 closed); Codex's point that a same-tick same-length
  rewrite is invisible to the metadata signature became #484. #477 filed (a transport test erred once in a full run, green in isolation). #373 got a
  data point: two runs of one head hit the 420 s lifetime on a slow runner while seven sibling runs took 270-323 s, and the suite is about 2,800
  tests now.
- **Codex stacks landed by the merge worker:** #389, #390, #396, #398, #402, #415, #418, #421; its queue continues with the rest of the 15 September
  backlog and the seven PRs a concurrent Codex session opened tonight (#471, #472, #474, #476, #478, #475 → #480); the adult programme stack is
  untouched (HUMAN_TODO q-29).
- **Operations:** the main checkout is on main with the Studio running from it (pid in `.runtime/server.pid`); the worktrees of merged PRs are removed.
  The Studio's own guard declined one proving job while a research batch held ComfyUI (`02d7c0e4…`, never submitted, abandoned from the page, its
  recipe retained); renders under three concurrent test suites took 250-350 s instead of about 100 s, which is CPU contention, not the slow state.

- **The merge worker's final report (05:15):** fourteen Codex PRs merged tonight (#389, #396, #398, #418, #421, #390, #402, #415, #383, #428,
  #426, #442, #471, #472), each reviewed (one fresh-context pass for ten of them; the worker's own review for #383, #426, #428 and #442, with the Codex findings on #426
  and #428 verified), CI green at its head and a full local suite where the change warranted it; four defects fixed inside three PRs (#415's
  preview guard rejected every seed because it re-checked the installed schema's bounds; #428's canvas contracts had no Python wrapper so the suite
  never ran them; #442 claimed a job cancellation that does not exist and called the Combine routes qualified against this file's own evidence). #340 parked (#461, eight failures with one
  root cause); #472 merged last (`f1cbf50`) after its rerun proved the red was #373's budget again; #474, #475, #476, #478 and #480 reviewed and left open, #480 conflicting with #475 in
  `studio-workbench.js` so it waits for #475; the adult programme stack untouched (q-29). Seventeen issues filed. Three findings to act on:
  reference analysis is inert on this host as merged (#459: 185 run records, of which the two uncertain ones carry no disposition and, with one still running, block its idle check); a
  negative-path HTTP test family fails with WinError 10053 when the suite runs as a batch, reproduced on plain main (#468); the 420 s suite lifetime
  (#373) now costs a rerun every few PRs. Ledger `.runtime/merge-queue-20260916.md`. The Studio was restarted on c2cfba8 right after #485 merged, while the
  owner was working; #426, #442, #471 and #472 landed after that, so the next idle restart picks them up.

Reviews: #481 one fresh-context adversarial pass (no CRITICAL/HIGH; two MEDIUMs fixed in-PR) plus a scoped second pass on the fix diff (one stale
doc sentence fixed), and the Codex connector's two threads (the same findings, resolved); #470's three Codex P2s were already fixed in its review
commit; #473 and #479 Codex clean after a fix and a tracked decline. Not verified: the replace recipe clicked through the browser; characters beyond
the two tried; portrait-scale fidelity; art acceptance (HUMAN_TODO q-28, q-30); licence clearance (the 9B model is non-commercial, the adapter's
civitai flags are recorded, not granted).

## Combine: Copy Pose is a recipe, the ankle cut is a control, a pose editor on the page; the Codex stacks landed — 16 September 2026 (from 01:40)

Every generation below went through the Studio's own path (POST /api/jobs: prepare -> worker -> ComfyUI) on the owner's pair; receipts in the
receipts root, exact recipes committed beside the scripts, sheets in `examples/style-pose/`.

- **Copy Pose is a recipe (PR #452):** `combine-klein-9b-copypose`, second on the Combine route: the shipped 9B graph with the civitai Copy Pose LoRA
  at 1.0 (strength and file as Studio controls), the order turned round (the character is image 1 and keeps its own background and framing; the
  pose picture is image 2). Proving run job `61dd5375…` (prompt `1fbea73e…`, 58.5 s warm, seed 2026091471): the deep bend, crossed legs and look-back
  with the character's light background kept, bare feet, no tights, heels or tail; the lettering partly hidden by the bend. The three fills carry
  across recipes by meaning (who / clothes / pose) although this recipe's reading order differs; the engine switch offers it as *Klein 9B · Copy
  Pose*; the Combine guidance names what it keeps (a review finding fixed in the same PR).
- **The ankle cut is a control (PR #453, #427):** *Cut the depth map below (%)* on `combine-klein-9b-depth` paints the map black below that fraction
  of its height inside the graph (SolidMask band -> MaskComposite -> ImageCompositeMasked on the ~1 MP map, no reframe, no re-estimation); 100 keeps
  all, the variant *Cut below the ankles (86 %)* is the round-three edit. Proving run job `b57c6f3f…` (122.9 s on a fresh ComfyUI, seed 2026091441,
  cut 86): both feet bare where the uncut run of the same seed (`22ff6394…`) had a heel; the default (100) run `216239b8…` reproduced the uncut
  output byte for byte, so the added nodes change nothing until the control is set. `depth_cut` is a new 0-100 whole-number control key (server,
  validator, page, bundle key lists).
- **Pose editor (PR #466, #444 minimal slice, by a worker):** *Draw the pose* on the Combine screen: COCO-18 joints dragged with mouse, touch or
  keyboard, a per-joint unknown toggle, two starting figures (standing; the round-three bent-forward one), mirror, undo; *Use this pose* renders the
  guide on the server (`POST /api/pose/render` -> `studio_workflow.pose_raster`, stored like an upload, every joint manual with no detector
  confidence) and puts it on Picture 1 of `combine-klein-9b-skeleton` through the engine-switch path. Proved: a guide rendered by that
  endpoint from the bent-forward starting figure gave the drawn pose through the skeleton recipe (job `8b571dd4…`, 66.5 s, the same figure and
  seed as the hand-drawn run `26448d58…`; sheet `examples/combine-research/pose-editor-proving.jpg`): thin 8 px strokes carry the pose as well as the
  14 px research figure. The worker filed #467 (a Windows clock-tick dependency in a trace-stream test).
- **Failed jobs say when a retry is safe (PR #465, #350):** an IndexError whose traceback names ComfyUI's `free_memory` (the first load of a different
  model family in a session) is recorded as `model_swap_fault` with the action *run the same job again with the same seed*; nothing is retried
  automatically; a loader's own IndexError stays a plain execution error.
- **The fantasy pack's four steps exist** (separate entry below; HUMAN_TODO q-30).
- **The RAM the owner saw is ComfyUI's model cache, not a leak (measured between the 02:48 pose-editor run and the 02:57 night audition):** with an idle queue ComfyUI's process held 25.8 GB committed
  (11.4 GB working set; 1.1 GB physical free of 31.7) after a night of Klein 9B, Qwen3 8B, Anima and Klein 4B runs, the Studio server 40 MB;
  one `POST /free` (`unload_models` + `free_memory`) on the idle queue took ComfyUI to 5.7 GB committed / 0.44 GB working set and physical
  free RAM to 16.7 GB (commit 51.9 -> 32 GB of 95.7). PR #470 makes the Studio send that release once per idle stretch
  (`idle_cache_release_minutes`, default 10) and reports it in `/api/health`.
- **Operations:** a merge-queue worker reviewed and merged the Codex feature stacks that had waited since 15 September (its report lists them);
  the Codex "controlled adult illustration programme" stack (#416…#441) was left untouched for the owner (HUMAN_TODO q-29). Issue #464 records a
  5-second fixture deadline in the resource-receipt tests that fails on a slow windows-latest runner (rerun passed).

Reviews: one fresh-context adversarial pass per PR plus the Codex connector, no CRITICAL/HIGH on any; findings fixed in-PR were the guidance
text (#452), the free_memory claim gated on the traceback (#465), committed recipes and the skip-completed guard (#462). Not verified: the recipes,
the control and the editor by clicking through the page (the API runs use the page's prepare and worker path); any pose picture other than the
owner's; art acceptance (HUMAN_TODO q-28, q-30).

## Fantasy pack: the brief's four steps exist as one review batch — 16 September 2026 (02:07-02:10)

The G2 slice open since 13 September ran: look B (`anima-v1-baseline`, slot 1 at 1.0, seed 2026091301, 832x1216) through the brief's four steps as four Studio jobs on the page's own path (`experiments/curated/fantasy-pack-20260916/pack_lookb.py`): portrait with both hands on the lantern (`ca5c5082…`, 34.3 s with the model load), full body with the lantern and a satchel (`373d0b35…`, 18.2 s), the surprised-smile variation (`053f6cf5…`, 18.2 s), and Anime Detail Fix on the portrait through the repair path (`009eddad…`, 70.5 s). Inspected: the costume reads across all three renders; the seed did not carry identity (the hair changed on the expression render); the detail pass repainted the face (eyes brown to grey-blue) and left the slightly odd lantern grip. Sheet `examples/fantasy-pack/first-batch.jpg`; the four assets are unreviewed in the review queue (HUMAN_TODO q-30). **Identity follow-up (02:55-03:00):** *Change one thing* on the portrait kept the identity in full with a new (broader than asked) smile (`d0e8524e…`, 64.5 s); the depth Combine from the portrait into the batch's full-body pose carried pose and costume but lost the face and the painterly finish at full-body scale (`18a4f441…`, 107.1 s). Rule for the pack from here: variations are edits of one reference portrait; a body-pose change needs a route that keeps the face at that scale. Not verified: art acceptance; a useful hand correction; Copy Pose as the full-body route for this character.

## Combine experiment loop and local pose tools — 16 September 2026

Issue #422 now has a tested on-screen experiment loop in PR #451: switch compatible recipes in one click while retaining both pictures and the named answers; recover each recipe's hand-edited wording when switching back; see matching seed results beside their source pair; mark keeper/needs-work through the existing Workspace revision contract; and prepare the saved recipe with the same or a new seed before an explicit Generate click. Skeleton/picture mismatches and missing or excess references block switching. Historical failed or uncertain jobs sit under Problems, with their recovery controls retained.

Full suite at `415d038`: 2,622 offline unit tests in 332.494 s (72 skips). Browser proof: 13/13 Chromium fixture journeys with zero generation requests or page errors, full browser smoke, and mixed-batch keyboard/desktop/mobile recovery checks. After integrating main through #449, the same-pair/second-engine journey passed again (one click to change engine, zero generation requests or page errors), alongside 92 focused unit tests, 19 continuation policy checks, 3 route-lead checks and repository validation. These checks prove interaction and saved-recipe handling; they do not prove new inference quality or GPU timing. Timing labels use existing completed local runs where available.

Related groundwork merged: #447 documents pose-artifact boundaries, #448 adds local pose import/correction/export tools, #449 adds fixed-canvas post-depth erasure with input-format checks, and #425 restores the intended Combine route leader. The expanded #422 acceptance remains open: draggable geometry controls (#444), native guide routing (#445), artistic comparison (#446), and owner acceptance in HUMAN_TODO q-28. No model download or real generation was needed for this UI slice.

## Pose round three: the slow state is a restart, the words move the hands, a drawn skeleton carries the pose, four LoRAs measured — 15 September 2026 (03:40-05:30)

Same two pictures, seeds 2026091411-13, every render tabled with prompt IDs in
`experiments/curated/style-pose-matrix/2026-09-14-combine/README.md` (section "Pose round three"), scripts next to it
(`pose_sources.py`, `lora_pose.py`, `restart_probe.py`, `twopass.py`, `prove_skeleton.py`, `sheet_round3.py`), sheet
`examples/combine-research/combine-pose-round3.jpg`.

- **The slow state (Klein 9B at 53-63 s/step instead of 6.5) is a ComfyUI-process condition that only a restart clears.** Two of the
  night's three Qwen runs were followed by fast Klein renders, the third by slow ones that survived a 20-minute idle gap; `POST /free`
  released 11 GB of host memory and changed nothing (377 s); stopping ComfyUI (`Stop-ComfyUI.ps1`) brought the same graph back to 95 s
  on the replacement process (`restart_probe.json`), which the Studio's own backend recovery launched 15 s after the stop
  (`.runtime/backends/20260915-035844-recovery-*.log`; the launcher run afterwards exited 0 on it while its own child died on the port
  clash). Rule: a Klein render over ~3 minutes means stop ComfyUI on an idle queue and let it come back; run Qwen last.
- **Cutting the depth map below the ankles removes the heel-shaped foot (3 of 3 seeds, #427)**; painting the tail and skirt out too
  changes nothing. The depth recipe's hint now says to crop the pose picture above the ankles when a shoe shape appears; the control that
  does it in the graph is specified on #427.
- **Hand and camera words move the hands and the camera on the depth route (3 of 3):** the lollipop hand at the lips, a hand on the hip,
  a low camera from behind, with the bend kept. The depth recipe's pose fill now asks for the hands and the camera.
- **A crude PIL-drawn OpenPose stick figure as image 1 carries the pose on 3 of 3 seeds, including an arm drawn in the wrong place**;
  a PIL capsule mannequin with a ball head is drawn literally (faceless sphere, grey limbs). Thin lines carry a pose, solid crude shapes
  are copied. Shipped: **Put this character into a drawn pose skeleton (FLUX.2 Klein 9B, stick figure in, nothing else copied)**
  (`combine-klein-9b-skeleton`, the 9B graph with skeleton wording, third on the Combine route), proved through the Studio
  (`prove_skeleton.py`: POST /api/upload, POST /api/jobs; job `26448d58-c1bb-41a5-a49f-74c4db4fec89`, 68.7 s, the drawn pose with the
  raised arm; lettering garbled on that seed). A keypoint pose editor is now worth wiring.
- **Four civitai LoRAs for Klein 9B** (downloaded, SHA-256-verified, pinned in `models/library.json`): *Copy Pose* (character = image 1,
  pose picture = image 2) is a second strong route, 3 of 3 with nothing leaking and the character's own background kept, but fails with a
  depth map; *replace-character* (pose picture kept as image 1) gives the most exact pose and camera and the best identity swap, at the
  price of image 1's finish, ground, tail and sometimes outfit; *RefControl* adds nothing visible over the base model; the *Mannequin*
  LoRA turns a pose picture into a clean CGI mannequin in 68 s that works as the depth recipe's pose picture with the hand on the hip
  carried (3 of 3), heeled feet aside. 8 steps changes nothing. **The Q8_0 GGUF of Klein 9B (downloaded, verified, pinned) does not fit the 16 GB card beside the text encoder's
  5 GB residue: "loaded partially" (9.5 of 9.7 GB), 40-45 s per step, 6 minutes per render** against 75-95 s for Q6_K in the same process;
  not a lever here.
- **Two passes as one Studio journey, 136 s:** the depth Combine with the hands-and-camera fill (job `c31e7777…`, 88.8 s) then Change one
  thing (Klein 4B) on its output staged as Continue with this does (job `b92dae0c…`, 44.3 s): the heel became a bare foot, everything
  else unchanged (`twopass.json`).

Studio side: **slice A of #422 merged (PR #430)**: the two pictures side by side in the model's reading order, three named fields that
write the prepared wording (the paragraph stays editable, a hand edit is preserved until *Rebuild*), no disabled role select on fixed
boards, the recipe card cut to its first sentence plus a disclosure; the Combine journey re-measured at the same 5 clicks with 955 words
on screen (from 1082). Two Codex P2s and the fresh-context review's findings were fixed in the same PR (fills keyed on recipe and source
picture; `{source}` resolved on the plain route). Slices B, C and D remain (#422).

Not verified: the skeleton recipe by clicking through the page (the API run uses the same prepare and worker path); any pose or character
other than the owner's; the ankle crop as a Studio control (specified on #427, not built); art acceptance (HUMAN_TODO q-28).

## Combine gets its second baseline: the depth map carries the pose (FLUX.2 Klein 9B) — 15 September 2026 (02:00-03:25)

The owner's verdict on the pose-first result: "so so", a much bigger step but not the complete pose change they meant; of the round-one
renders the Qwen one most resembled the objective, at 14.5 minutes; and the Studio's workflow itself is in doubt for this kind of experimenting.
Round two, same two pictures, every render tabled with prompt IDs in `experiments/curated/style-pose-matrix/2026-09-14-combine/README.md`
(section "Pose round two"), sheet `examples/combine-research/combine-pose-round2.jpg`, scripts next to the README (`qwen_pose2.py`,
`klein_skeleton.py`, `sheet_round2.py`, `prove_depth.py`):

- **Qwen's time is the model's weight path, not the references.** The log shows 65 s of loading and 10-13 min of four Lightning steps;
  halving both references saved one minute (14:29 -> 12:52). With a depth map as picture 2 Qwen followed the pose exactly but drew every
  shape in the silhouette (heels, frill, tail) and distorted the face, in 10:40. Not a lever on this GPU.
- **Both 2D skeleton detectors fail on the pose picture** (OpenPose at 1024 and 1536, DWPose downloaded tonight): scrambled fragments,
  which also means round one's "structural" route ran on a wrong skeleton. **Depth Anything V2 Large gives the whole silhouette.**
- **A blank canvas as image 1 gives perfect identity and lettering but never the deep bend** (2 seeds): the words do not carry an extreme
  pose, the structural image does.
- **Depth map as image 1, character as image 2, on FLUX.2 Klein 9B: 3 of 4 seeds held the deep bend and crossed legs** with face, hair,
  crop top, lettering and pink shorts kept, bare feet, no tights and no tail, 90-115 s warm (seeds 11, 12, 14; seed 13 bent moderately
  and brought the source's speech bubble back). Residual: a heel in the silhouette can shape a foot.

Shipped: **Put this character into another picture's pose (FLUX.2 Klein 9B, depth map: strongest pose)** (named "…, nothing leaks" when merged in #424; renamed after the late review because a heel or skirt in the silhouette still shapes the figure, #427)
(`combine-klein-9b-depth`, graph `workflows/api/combine-klein-9b-depth-api.json`: the shipped 9B graph with a `DepthAnythingV2Preprocessor`
between the board picture and its reference latent) now leads *Continue with this -> Combine*; the pose-first 9B recipe is second, the 4B
third. Annotator checkpoints (fetched by comfyui_controlnet_aux into its own folder) are excluded from model readiness through
`ANNOTATOR_SELECTIONS` in `studio_workflow/model_contracts.py`. Proving run through the Studio's own path (POST /api/jobs, the page's
prepare/worker path): job `22ff6394-11ad-490a-bfea-6304e53f5d24`, prompt `9047dc60-a99e-4eb5-94f8-4615de1b90fe`, seed 2026091441, output
`Combine/Klein-9B-depth_00001_.png`: deep bend, crossed legs, look-back, lettering intact, bare feet, one heel-shaped foot. 448.7 s: after the
night's Qwen run every Klein render (seeds 13, 14, the proving run) sampled in 6-7 minutes instead of about one; `POST /free` with
`unload_models` did not restore it and VRAM read 15.2 GB free between jobs. Not diagnosed; a ComfyUI restart is the next thing to try.

Two copy defects found by walking the page as a first-time user and fixed: the board summary stated the 4B reference order on the 9B
recipe (`references.js` `boardSummaryLabel` now reads the order from the labels' "(image N)" parentheticals, Node test added) and the attach
message read "Picture 1 of Picture 1". What the walk found about *experimenting* on the page (sources never side by side, three facts as
bracketed spans in a paragraph, a disabled role select, a research-report recipe card, results in a flat list with old engine errors, an
engine switch that restarts the journey) is issue #422 with a four-slice proposal. Not verified: the depth recipe by clicking through the
page (the API run uses the same prepare and worker path); any pose or character other than the owner's; a 3D-mannequin render as the
pose source (proposed, untested); art acceptance (HUMAN_TODO q-28).

Late review of #424 (after the merge): no CRITICAL or HIGH; the guidance projection now honours `ANNOTATOR_SELECTIONS` too, the recipe name and board label were tightened, the shared Combine guidance sentence is recipe-aware, the round-two timing basis is stated (`round2_history.json` is the record), q-26 is narrowed to the owner's words.

Owner decisions recorded tonight (HUMAN_TODO): the Klein 9B non-commercial licence "is not an issue"; later, "disregard the licenses
issues for now, we're just experimenting and plus there is no commercial plans to begin with" (recorded as the owner's statement about
this private experimental use; the licence facts in `models/library.json` and the catalog notes stay as recorded).

## Combine gets a baseline: pose first on FLUX.2 Klein 9B — 15 September 2026 (early hours)

The owner ran the Combine route on their own pictures (the "SHARK" crop-top character, a bent-over fan picture as the
pose), called the results "incredibly bad" and asked for a baseline that proves the workflow and a Studio that can
reproduce it. Twenty-two research renders on that pair (table with every prompt ID in
`experiments/curated/style-pose-matrix/2026-09-14-combine/README.md`, sheets `examples/combine-research/combine-klein4b-matrix.jpg`,
`combine-klein9b-matrix.jpg`, `combine-klein9b-pose-first.jpg`, `combine-qwen-2ref.jpg`, `combine-openpose-ipadapter.jpg`)
showed why: the Klein models keep image 1's structure, so asking for a pose in words while the character is image 1
gives a mild pose at best on 4B and 9B alike (steps, the AniEdit LoRA and reference order changed nothing on 4B). With
the **pose picture first and the character swapped in, FLUX.2 Klein 9B (Q6_K GGUF + Qwen3 8B fp8, downloaded and
verified tonight once the owner's connection change lifted the throttle) kept the deep waist bend, face, hair, crop top
and pink shorts on 4 of 4 seeds** once the wording named the clothes and colours (without them image 1's black shorts
and heels leaked); 4B cannot do the swap. Qwen Image Edit 2511 with two references followed the pose better than
Klein-normal but not the bend, at 14.5 minutes; an OpenPose skeleton + IP-Adapter on WAI v17 followed the pose exactly
but with the checkpoint's identity and the tail copied back.

Shipped: **Put this character into another picture's pose (FLUX.2 Klein 9B, follows the pose)** (`combine-klein-9b`,
graph `workflows/api/combine-klein-9b-api.json`) leads *Continue with this → Combine*: the pose picture on Picture 1
(image 1), your character on Picture to keep (image 2), three bracketed fills (who is in image 2, image 1's pose in a
few words, the clothes and colours), 6 steps, about 100-200 s warm. Model pins for the two 9B files are in
`models/library.json` (licence recorded as non-commercial, not re-read: HUMAN_TODO q-27 (f)). Proving run through the
Studio: see below.

## Combine two pictures with FLUX.2 Klein 4B; the Edit route leads with the 20-second edit — 14 September 2026 (late night)

The owner reported the Studio "keeps not working and redirecting" and that a Flux.2 edit "regenerates the same exact
image" when the prompt changes; they wanted to use two library pictures with the throne witch. Their job records showed
what happened: *Continue with this → Restyle* on a Klein restyle output, "have the pose of the second image, the face and
expression of the third image" typed into the keep sentence of a one-picture recipe, the same seed twice (jobs
`3ad01f31…`, `35b548fd…`; mean pixel difference 2.3 between the runs). Two more defects were found by walking the page:
the Edit route greeted the user with the 11-minute Qwen recipe, and restyling a Klein output appended the previous
instruction as "The picture shows: …", compounding the wording. Fifteen research renders (tabled in
`experiments/curated/style-pose-matrix/2026-09-14-combine/README.md`, sheet
`examples/combine-research/combine-klein-research.jpg`) found that Klein 4B moves a character into another picture's pose in
30–45 s **when the wording names the subject and the pose** (abstract "the character from image 1" left her where she
was or swapped the base picture), that appending the source description undoes the pose, that a third picture leaks its
costume, and that borrowing a look from a picture trades colour drift against look strength.

Shipped: a **Combine** route (*Continue with this → Combine*) with **Put this character in another picture's pose
(FLUX.2 Klein 4B)**: source on image 1, the pose picture on Picture 1 of a two-slot board, wording with two bracketed
fills (who is in image 1; the pose) that the page and the server refuse to run unreplaced; **Restyle a picture in another
picture's look (FLUX.2 Klein 4B)** second on the Restyle route with a colour-sentence fill; **Change one thing (FLUX.2
Klein 4B, keeps the rest)** (renamed `flux-edit`) first on the Edit route with prepared wording and a fill; an empty
board slot on a reference-latent chain is bypassed rather than breaking the chain; the handoff no longer appends an
instruction-role source prompt as a description; restyling a picture with the recipe it came from says that the same
wording and seed give the same picture; the second-picture panel offers *Use its pose → Combine*. Proving run through the
page as a first-time user (library → witch → Continue with this → Combine → Prepare → Pull the owner's Santa picture into
Picture 1 → replace the two fills → Generate): job `fb0eb95d-ba3f-4025-a77e-9c62165d250f`, output
`Combine/Klein_00001_.png`, sheet `examples/combine-research/combine-klein-proving.jpg`; the use-case matrix gained
`combine-character-with-another-pose` (9 intended / 10 taken / 5 clicks / 0 dead ends, fixture mode, 12/12 cases pass).
The renamed edit recipe was proved the same way (*Continue with this → Edit*, fill replaced with "replace her witch hat
with a red Santa hat …"): job `1004f972-e1d9-489e-bbda-60182bd18216`, 35.3 s, hat replaced, the rest kept. After the
Codex review the bracketed fills are refused on every route (server and readiness list), not only a continuation.

The owner's first Combine run (job `aebf406f-ff76-414c-8500-388e02a98fe2`, 22:54: the "SHARK" crop-top picture kept,
a bent-over fan picture as the pose, four seeds, 148.5 s) worked as a route and exposed the prepared wording: its keep
sentence said "her hat" (written for the witch), so all four seeds invented a cap, and one seed drew two figures
(`examples/combine-research/combine-klein-owner-run.jpg`). Fixed: the sentence is subject-neutral and asks for one figure;
the same four seeds with the owner's fills re-rendered against ComfyUI gave four single, hatless figures from behind
(`examples/combine-research/combine-klein-owner-fix.jpg`, prompts `a20e6df1`, `39e6ce34`, `f73b9c0b`, `a27ae00d`, 21 s warm;
not re-run through the page, the graph is the catalog's with the fills replaced). Two Codex-lane pilot jobs from
12 September (`0cbaae1b…` flux-edit, `a2908800…` qwen-2ref) that every restart re-marked *uncertain* had their
tracking stopped with the reason recorded (ComfyUI lists neither prompt; no output after the restart; nothing
resubmitted).

Walking the same route again from the *Combine two pictures* card found three more faults, all fixed on PR #372: the
reference board still described itself as style pictures blended by an adapter (the catalog's `reference_board_label`
and `reference_board_hint` were never rendered; `references.js` now shows them), the image-1 hint and the handoff
guidance still listed a hat, and the plain Create route submitted the authored example picture as image 1 when nothing
was attached (`Studio.prepare()` now refuses a board or declared restyle/combine recipe without its source picture, and
the readiness list says *Add the picture you keep to Picture to keep (image 1)* with a button; the continuation route
keeps its own refusal). Stronger pose words on the owner's case honoured a look-back and hands on hips but not the deep
waist bend of the pose picture (`examples/combine-research/combine-klein-owner-bend.jpg`); the hint says so.
Not verified: art acceptance (HUMAN_TODO q-27 e), the look recipe through the page, Klein 9B and AniEdit 9B (downloads
still running through the VPN), a third board picture with explicit "take only … from image 3" wording.

## Restyle a picture with FLUX.2 Klein 4B: keeps everything, no board, 20 s — 14 September 2026 (night)

The owner asked to keep improving restyle quality, whether FLUX.2 Klein 9B is really a 24 GB model, and said the
non-commercial terms do not matter for their own experiments; they authorised downloads and pipeline changes. Facts: the
9B fits this card only as fp8 (8.8 GB) plus the 8.1 GB fp8 Qwen3-8B encoder in host RAM; the official fp8 repository is
gated (HTTP 401), the unsloth GGUF mirror is not; Z-Image Turbo has a 5.7 GB fp8 build. Those downloads (Z-Image fp8,
Qwen3-8B fp8, Klein 9B Q6_K, AniEdit 4B/9B v2, four Z-Image anime LoRAs) are running at 0.25–0.5 MB/s through the VPN
and were not finished when this entry was written (receipts land in `.runtime/downloads/`; library entries follow).
Meanwhile eleven research renders of the throne witch on the installed **Klein 4B fp8** (tabled in
`experiments/curated/style-pose-matrix/2026-09-14-restyle/README.md`) found the best restyle route on this PC so far:
the picture as the model's single reference, the finish described in words, a keep sentence, and the source's own
description, six steps at CFG 1 on a ~1.5-megapixel canvas, 16–20 s warm. It kept pose, wink, hat, robe and throne
where the SDXL boards drifted; the style picture as a second reference washed the result out and a 2-megapixel canvas
changed the hair. Shipped as **`restyle-klein` — Restyle a picture (FLUX.2 Klein 4B, keeps everything)**
(`workflows/api/restyle-klein-api.json`), listed first on the Restyle route through a new declaration
(`continuation_operation: restyle`, honoured only on a reference-edit graph): no style board, the handoff prepares the
wording (`continuation_prompt`, `{source}` = the submitted description) and fits the canvas to the source's aspect
ratio. Proving run through the page: job `db25b173-e39c-4656-96bf-b377ded6bf80`, prompt `7a205e07…`, 65.9 s with the
model load, 1040×1520 (sheet `examples/style-pose/restyle-klein-proving.jpg`). Use case
`restyle-recent-output-with-a-look` re-run: 8/8, three clicks, zero dead ends. Not verified: the Klein 9B, AniEdit and
Z-Image fp8 routes (files still downloading); art acceptance (HUMAN_TODO q-27, which now also asks which of the two
Restyle recipes should lead). Studio restarted on the branch (`.runtime/server.pid`).

## Restyle a picture: the look the owner asked for — 14 September 2026 (evening)

The owner ran *Continue with this → Restyle* on the throne witch with their own style picture and reported the result
was not good (flat cel, throne gone, crude eyes), then supplied a target render: soft, high-key, light-novel finish with
the costume and throne kept. Twenty-three research renders straight against ComfyUI (tabled with prompt IDs and hashes in
`experiments/curated/style-pose-matrix/2026-09-14-restyle/README.md`) found: an empty latent keeps only the skeleton,
img2img from the picture (denoise 0.85) keeps the throne and costume; the look came from WAI v17 + the Mishima Kurone
light-novel LoRA + soft-light prompt terms at CFG 4.5, not from the style picture, whose IP-Adapter board tinted the
costume at every weight from 0.2 to 0.6 and went neon at 1.0; a FaceDetailer pass with the styled model fixed the eyes;
`K+mean(V)` scaling adds glitter. Shipped as **`restyle-wai` — Restyle a picture (WAI v17 + light-novel look)**
(`workflows/api/restyle-wai-api.json`): ~1.5-megapixel canvas at the picture's own aspect ratio, board off by default with touch/strong variants, finish terms
appended through `StringConcatenate` so a copied source description still gets them, Momoko as a variant. The Restyle
route lists it first (`continuation_capability.keeps_picture`, new); the handoff guidance says what is kept. Proving run
through the page, every control at default: job `0c13590c-d204-4634-b045-cc03d5a3f2e3`, prompt `5b9c2049…`, 86 s,
`Restyle/WAI_00001_.png` (sheet `examples/style-pose/restyle-picture-proving.jpg`): pose, costume and throne kept, soft
finish, clean face; darker background than the target. Fixture use case `restyle-recent-output-with-a-look` re-run: PASS.
Not verified: Nova through this shape (its checkpoint swap failed twice in ComfyUI, issue #350: the first checkpoint swap of
a session dies in `free_memory`, one retry succeeds), other boards, three-picture boards, art acceptance (HUMAN_TODO q-27,
rewritten). Follow-ups in #351 (optional board, Nova twin, denoise sweep). Studio restarted on the branch (`.runtime/server.pid`).

## Continue with this → Restyle; the Studio was unstartable from main — 14 September 2026 (afternoon)

The owner tried to give a liked output a different look: *Continue with this → Refine → SDXL • stronger
variation*, then the style picture into the recipe's single slot, and got two blockers (*The source attachment
changed or is missing…*, *Attach every source input explicitly…*) whose *Review this continuation* button only
scrolled to the source panel. Three things changed, all driven through the page as the owner would:

- **Restyle is the fifth Continue route** (Home card *Borrow a look*, handoff button *Restyle*). It lists the
  five Style + Pose boards and attaches the source as the **pose picture** (`continuation_capability.source_input
  = last_reference`, operation `restyle`); the board takes one to three pictures whose look you want; empty
  board slots are pruned and the server refuses an unpruned example or an empty board. The source's submitted
  prompt is copied. `continuation.validate` checks the claim against the pose input, not slot 1.
- **Blockers name the control and carry the repair.** *Pose picture no longer holds the picture you chose to
  continue* → **Put the source back** re-attaches the same asset by hash without reopening the handoff, keeping
  the board's lineage; an empty slot → **Show the empty slot**; missing wording → **Write the description**. The
  generic *Attach every required reference* line no longer repeats a continuation condition.
- **A second picture on a one-slot recipe asks, it does not block**: *Use its look → Restyle the source* (opens
  the handoff at Restyle, prepares, and puts that picture on Picture 1), *Start from this picture instead*,
  *Keep the source, drop this picture*. The library picker takes the same path instead of a wall message. (Late the
  same night the panel gained *Use its pose → Combine* as its leading button; see the entry above.)

Executed on this PC: two Studio jobs through the new route on the throne witch with one imported picture on the
board, Nova, seed 2026091407 — `2f34fdc8-743e-4d3b-807f-6ffb2a7a3966` (style weight 0.7, 64 s, ComfyUI prompt
`486c1c75-0224-4410-b242-6c459a01f585`) and `f69c524c-eb0d-4ac0-b8f2-6b51ed2f2ac2` (*Style stronger* 0.9, 28 s warm, prompt `6b38f2fe-d79f-4718-83a8-e5b59478ae47`); the pose
held in both, the look became a flat, heavier-lined cel rendering rather than the style picture's soft one
(sheet `examples/style-pose/restyle-continue-nova.jpg`, evidence
`experiments/curated/style-pose-matrix/2026-09-14-restyle/`, creative call HUMAN_TODO q-27). The one-slot
question panel and *Put the source back* were exercised live on the same page without generating. Use case
`restyle-recent-output-with-a-look` passes in fixture mode (8/8 steps, 5 clicks, 0 dead ends). Focused suites:
`test_continuation` (15, including the shipped Nova board through prepare and dispatch recheck),
`continuation_core.cjs` (14), `test_use_case_matrix`, `test_frontend_handoffs`, `test_server`.

Found on the way: `main` could not start the Studio on this PC after #331 — `from app import character_review`
resolves to ComfyUI's own `app` package under the embedded Python (`python312._pth` puts `../ComfyUI` first, and a
regular package beats a namespace directory whatever the path order). The running Studio predated that merge.
Fixed with sibling imports in PR #341 and merged into this branch; the Studio was restarted from it (PID in
`.runtime/server.pid`).

Not verified: the other four boards or a three-picture board through Restyle; any owner judgement of the look
(q-27); the full offline suite on the final head (the run that finished during this slice predated the
`character_review` import fix and failed only that collector test, which passes alone on the merged tree).

## Review imported characters and collect their decisions — 14 September 2026

Review Desk now shows the exact canon checks saved with an imported primary
character case. An explicit selected or accepted decision binds those observations,
the chosen output hash and the original finalization revision. Every required
check must pass; acceptance requires an explicit `local-user` declaration and a
note. This local name is not authentication. Generic Keeper or finalize actions
still do not establish character acceptance.

The saved-results collector verifies the current decision against the case, job,
asset, review document and retained finalization event, including both original
output bytes and the review's source copy. View-only revisions preserve a decision;
an assessment edit or restore clears the current decision while keeping earlier
events and collected snapshots. The existing asset handoff retains the output
hash and parent asset. See [Review Desk](docs/REVIEW-DESK.md#review-an-imported-character-case)
and [collection instructions](docs/character-consistency/PRODUCTION-RESULTS.md).

Executed at source `5bc8093ce50cf780e860c55ce04cd7fb155f8c2f`: strict Windows /
Python 3.14 full suite, 2,294 total tests (2,229 passed, 65 skipped), 311.606 seconds,
without ResourceWarning or an aborted connection. After integrating Nova base
`4789e0a56c99226d5b2b2cb061ec52478ffde3eb`, source
`9df20ed8dad91647b16198e353b709db03ce5dd7` passed 137 focused tests (135 passed,
2 skipped) and the real Review Desk HTTP/browser journey at 1440px and 390px.
The inert fixture collected one declared human acceptance, then zero after an
assessment edit; the earlier snapshot remained intact. No page errors, horizontal
overflow, new generation requests, jobs or reservations occurred. Validator:
71 graphs, 129 pins, 1,359 tracked paths and 96 LoRA names. One independent review
and its bounded base-compatibility check found no findings. Logs and browser
artifacts remain outside Git under `.runtime/goal-20260913/`.

Not verified: the owner's actual assessment, a real accepted-character pack or
modification, adoption by the running Studio, model execution or licensing.
The collector rechecks stores but does not create a cross-store transaction.
Issues #65, #313, #3 and #14 retain their broader acceptance requirements.
HUMAN_TODO q-7, q-25 and q-26 remain open; no live runtime or queue was touched.

## Import character study cases from Runs & review — 14 September 2026

Runs & review now accepts an approved character study plan, its case handoff and
ordered original reference images through **Import character case**. Reading the
files stays local. Import hashes every selected reference before any upload, then
uses the existing upload and Production commands. Production retains canonical
plan/handoff, live preflight, deterministic case identity and shared-budget checks.
The original JSON values are sent intact: a direct regression showed that normal
JavaScript serialization changed `1.0` to `1` and broke Python's handoff digest.

Existing cases open without another upload/import. After an unconfirmed import,
reconciliation only reads the saved case; no request is automatically repeated.
Import leaves the case planned, with zero jobs and zero reservations. Start remains
separate; generic keeper labels still do not establish character acceptance.
The [runbook](docs/character-consistency/RUNBOOK.md#import-the-case-in-studio)
documents limits, recovery and collection of saved results.

Executed at integrated source head `ff286254bdb0300e69ae79afa5fe4b062bd65257`:
strict Windows 11 / Python 3.14.3 full suite passed 2,278 total tests (2,213 passed,
65 skipped) in 310.602 seconds, without ResourceWarning or an aborted connection.
The real frontend handlers also passed through inert Studio HTTP routes. A real
browser at 1440px and 390px imported/reopened one case by keyboard with one upload,
one project, no horizontal overflow, no page errors, zero jobs and zero reserved
attempts. Existing comparison and review journeys passed with zero generation
requests. Validator: 70 graphs, 128 pins, 1,349 paths and 94 LoRA names. One fresh
independent review found no blocking or additional findings. Logs and screenshots
remain outside Git under `.runtime/goal-20260913/`.

Not verified: adoption by the owner's running Studio, importing the owner's real
study, actual model execution or the complete accepted-character loop. These were
CPU-only synthetic fixtures with a stopped generation worker and inert preflight.
Issues #65, #313, #3 and #14 retain their broader acceptance requirements.
HUMAN_TODO q-7, q-25 and q-26 remain open; no live runtime or queue was touched.
## Style boards, the checkpoint × LoRA matrix and seven new Illustrious LoRAs — 14 September 2026 (later)

The Style + Pose recipes now take a **style board** of one to three pictures (`reference_board` on the preset: optional
slots pruned before submission, no prompt guidance, `IPAdapterEncoder` → `IPAdapterCombineEmbeds` averaged →
`IPAdapterEmbeds`), keep the pose picture as its own input, and exist for WAI v17, YumeFlux ILv1, Animagine XL 4.0 and
CSTati v3. `scripts/style-pose-matrix.py` runs a plan of recipes × LoRA settings × poses as serial Studio jobs, resumes
by job id, and builds a contact sheet.

Executed on this PC with the owner's own pictures: a 30-cell checkpoint × LoRA × pose matrix
([experiments/curated/style-pose-matrix/2026-09-14](experiments/curated/style-pose-matrix/2026-09-14/README.md)):
WAI v17 and YumeFlux best, Animagine darker, CSTati soft, **Pony V6 and NoobAI produced no figure with IP-Adapter Plus
ViT-H and their recipes were removed**. Five direct probes isolated the IP-Adapter `weight_type`: `style transfer`
260 s per run against `linear` 80 s with ControlNet on this ROCm build. A 13-cell LoRA sweep on the three-picture board
plus five combine probes ([2026-09-14-board-loras](experiments/curated/style-pose-matrix/2026-09-14-board-loras/README.md)):
concatenating three pictures at 0.8 over-drives saturation, averaging at 0.6–0.8 keeps the palette; Mishima Kurone
0.7–0.8 with Glossy 0.5–0.6 read closest to the target. Verifying jobs on the shipped defaults: WAI
`12be1c70-cd3b-456c-ae47-371e4b58f1ce` (121 s) and YumeFlux `1a07713c-a1b6-4c56-ab22-29743658e3de` (275 s), both
inspected; those two recipes are `verified: true`. Seven civitai LoRAs were installed through `scripts/civitai-fetch.py`
with SHA-verified receipts and pinned with their permission flags (`models/library.json`, `models/README.md`,
`presets/settings-kb.json`); the shortlist and the adapters not installed are in
[research/style-pose/](research/style-pose/adapters-and-loras-2026-09-14.md). Cell times ranged 62–372 s with no
relation to the graph: ComfyUI reloads models from paged host RAM between jobs; 129 orphaned MCP node processes were
reclaimed mid-run with `~/.claude/tools/mcp-hygiene.ps1 -Clean`.

Later the same day Nova Anime XL IL v19 finished downloading (SHA-verified receipt), was pinned, and got a fifth Style + Pose board recipe; four Studio jobs (three Nova cells and a WAI baseline, [2026-09-14-nova](experiments/curated/style-pose-matrix/2026-09-14-nova/README.md)) held the pose and showed a punchier, higher-contrast palette than WAI, so Nova is `verified: true` as a second choice and WAI stays the default.

Not verified: Animagine and CSTati
boards not re-run; one seed everywhere; the beach pose not run on the board; no warm, RAM-quiet timing; no licence
judgement; art acceptance stays with the owner (HUMAN_TODO q-25, q-26).

## Collect saved primary character-study results — 14 September 2026

The offline [Production result collector](docs/character-consistency/PRODUCTION-RESULTS.md)
now turns bound primary-study projects into the existing attempt records and
summary. It reads saved SQLite rows and job files, checks case/control/reference,
prompt/graph and Workspace asset ownership, and copies verified candidate bytes.
Unknown outcomes retain their pending evidence. Never-submitted reservations stay
spent and separate from the summary's record count. Generic selections produce no
character review or human acceptance; no executor or allowance is added.

Executed: all 17 focused synthetic tests pass without ResourceWarning, including
real Production/Workspace persistence and a subprocess CLI check. A retained
8-by-8-pixel fixture collection contains one completed candidate and one uncertain
submission, with two reservations used, zero human acceptances and no runtime
contact. Missing/torn evidence, wrong ownership, changed bytes, hidden generic
branches, copy-time changes and incorrect budget records are rejected. At initial
head `8b4dc83`, the strict Windows/Python 3.14 suite passed 2,264 tests (2,199 passed,
65 skipped) in 302.645 seconds without ResourceWarning. Independent review then
identified a no-prompt failure miscount. A regression reproduced it for both local
preflight failure and explicit request rejection; the collector now retains those
failures and reservations without image-attempt records. The final focused pass
and hosted integration are recorded on the change's PR; the earlier full local
result remains scoped to the initial head.

Not verified: collection of the owner's real pilot, running Studio adoption, new
generation, complete runtime/model identity, benchmark performance, art acceptance
or licensing. Character-edit campaigns and manually run legacy jobs use their
existing collectors. Issues #3, #14 and #302 retain their broader acceptance
requirements. HUMAN_TODO q-7 and q-25 remain open; no live service was changed.

## HTTP resource lifetime — 14 September 2026

The AV fixture now closes its listener and checks that the serving thread ends.
The full-suite subprocess gate rejects ResourceWarnings, including warnings at
interpreter shutdown; Windows CI also exercises two fresh mixed-batch interpreters.

The first configured Windows 11 / Python 3.14.3 gate ran 2,246 tests (65 skips)
without assertion failures or an aborted connection, but correctly failed on five
HTTPError cleanup warnings. The AV listener warning was absent. Direct regressions
then reproduced six missing-close assertions: consumed prompt errors, a proxied 416
including client disconnection, and the two no-redirect readers. Those owners now
close their error responses; the raw workflow-client contract stays readable and
its test caller explicitly closes the returned error. Prompt status, retained
submission intent, no-retry behavior and range headers are covered by the checks.

All 149 focused tests pass without ResourceWarning, and repository validation
passes (68 graphs, 121 pins, 1,317 paths, 90 LoRA names). At source head `84fafe1`,
two consecutive strict Windows 11 / Python 3.14.3 full-suite runs passed: each ran
2,248 tests (2,183 passed, 65 skipped), in 347.552 and 298.334 seconds. Neither
emitted ResourceWarning or an aborted connection. The local acceptance checks
for #227 are met; the original WinError10053 is not attributed to one exclusive
cause. Final independent review and hosted qualification are recorded on PR #320.

One hosted mixed-batch child exceeded its 45-second limit without retaining child
output. An unchanged-head comparison passed; that does not explain the timeout.
The diagnostic gap and unresolved cause are retained under #323. No running
Studio, ComfyUI, model or generation was changed; HUMAN_TODO q-7 and q-25 stay open.

The #323 follow-up now retains labeled, bounded stdout/stderr tails on a child
timeout, including attempt, unchanged 45-second limit and measured elapsed time.
It exits 124 without retrying. Five focused checks pass, including a real inert
child whose output survives timeout and whose process and pipes are closed. The
actual two-interpreter helper also passes without ResourceWarning. This fixes the
missing diagnostics; the original hosted timeout's cause remains unknown.

## Optional job resource receipts — 14 September 2026

The existing generation coordinator now has a default-disabled resource observer
([operator guide](docs/performance/JOB-OBSERVATIONS.md), first slice of #302).
It records exact expanded graph hashes after the pending save, validated response
facts and coordinator exit snapshots in bounded sidecars. One background helper
reuses the finite sampler and offline reducer; completion signals stop without
waiting for telemetry I/O. The result hashes bind context, events, raw samples and
summary to the job. Listener PID/create-time/command brackets never rebind after a
gap. Fixed exclusive slots retain at most 32 observations without deleting old work.

Executed locally: 21 CPU-only synthetic tests pass, covering coordinator success,
dropped replies, failed core/telemetry saves, batch graph identity, blocked sampling,
partial receipts, resource limits and epoch changes. Independent injected-sampler
smokes retained a complete 2/2 profile and a valid interrupted 0/3 profile; both raw
hashes matched their reducer summaries. These are fixture results, with no live
process/HTTP/GPU observation or generation. Broader integration and review evidence
are recorded on this change's PR. The full offline suite passed: 2,235 total,
2,170 passed and 65 optional skips in 267.542 seconds; the validator passed with
68 graphs, 121 pins, 1,301 paths and 90 LoRA names. The independent review found no
blocking defect. Existing fixture warnings, including an unclosed socket warning,
remain in the retained log; this does not resolve #227.

The review fix places receipts under `.runtime/job-resource-observations/`, covered
by both Git ignore and the existing operational-payload guard. All 22 focused
tests pass after that change. A synthetic disposable-index comparison confirmed
the previous directory was unignored and accepted by the validator; the protected
directory is ignored and a force-staged receipt is rejected. The real index was
unchanged. The earlier full-suite result remains scoped to the initial implementation.

Not verified: running Studio adoption, real resource overhead or performance,
complete loaded-code/model/input identity, actual geometry/precision, cold/warm
state, phase timing, finite benchmark execution and an authorised real baseline.
Those remain open under #302; #175 retains public attachment ownership. No live
configuration, process, allowance or human decision changed. HUMAN_TODO q-7 and
q-25 remain open; successful generation, art acceptance and licensing stay separate.

## Style + Pose without Qwen — 14 September 2026

Two new SDXL recipes, **Style + Pose (WAI v17)** and **Style + Pose (Animagine XL 4)**, take the look of one picture and
the body position of another in one run ([STYLE-AND-POSE.md](docs/STYLE-AND-POSE.md)): IP-Adapter Plus ViT-H in
`style transfer` mode on the style picture, an OpenPose skeleton extracted from the pose picture by `OpenposePreprocessor`
driving the Xinsir OpenPose ControlNet, two optional LoRA slots, and two new catalog-bound controls, `style_weight` and
`pose_strength` (0-2). A recipe may now label its two picture inputs (`reference_label`, `last_reference_label` and hints),
so these read "Style picture" / "Pose picture" instead of "Reference / first frame" / "Last frame". Nothing was downloaded:
every weight and custom node was already installed; `IPAdapterModelLoader.ipadapter_file` is now mapped to the `ipadapter`
folder so readiness resolves it.

Executed on this PC: `validate-repo.py` (68 graphs), `validate-live.py` (both new graphs pass the primary schema; the
three HiDream failures are the isolated backend's nodes, pre-existing), `test_server` (60), `test_preset_model_readiness`
(22), `test_frontend_handoffs` (7), and one proving job of the WAI recipe with its authored defaults: Studio job
`88026ea3-c950-48bd-9529-3d02e81bf1e4`, prompt `82d46bb9-f46f-4a70-b9e3-f72dfbb7c0d8`, 283 s with every cold load, output
inspected, the pose matched the pose picture and the neon cel-shaded style transferred without its subject
([experiments/curated/style-pose/](experiments/curated/style-pose/README.md)). The Studio was restarted twice on an idle
queue (PIDs 41932, 4316, 12684).

Not verified: the Animagine sibling was not run (`verified: false`); no warm-run timing; no sweep over the two knobs; the
Playwright use-case matrix was not re-run (no step moved); not art acceptance or licence clearance.

## UX wave from the owner's first-hand feedback — 14 September 2026

The owner's first first-hand usability statement (recorded in [UX-AUDIT-2026-09-14.md](docs/UX-AUDIT-2026-09-14.md),
umbrella #278, answers HUMAN_TODO q-6) drove seven merged PRs the same night, each with a fresh-context adversarial
review and Codex triage: #280 (audit, Qwen Atelier expectation copy), #283 (Runs & review orientation and state
legend, planner dedupe and live summary, keeper/needs-work on candidate cards), #286 (guided paths rewritten to a
copy budget, auto-checked on mount, step list, "Choose <recipe>"), #287 (builder canvas pan/zoom/fit, growing
prompt textareas with an Expand editor), #288 (Prompt Lab: reasons beside every disabled control, one-click
repairs, live rebuild, handoff that names matching recipes), #291 (Asset library review queue with K/W/X/S
shortcuts, bulk review, group-by, reason chips), #296 (`tests/studio_use_cases.py`: ten agent-driven use cases
measured through Chromium, matrix in [UX-USE-CASE-MATRIX.md](docs/UX-USE-CASE-MATRIX.md), path-filtered CI lane).

Executed on this PC: every PR's proving lanes locally plus hosted CI green at each merged head; the fixture-mode
matrix (10 of 10 journeys complete, 34 browser POSTs, 0 generation submissions); the live read-only matrix
against the real Studio on 8191 after the restart (4 of 10 complete on navigation and typing alone, 24 browser
POSTs, 0 generation submissions, and no job, plan or asset created — checked against `/api/jobs`,
`/api/production`, `/api/workspace`). The Studio (PID 10288) was stopped on an idle queue with no active job
or plan and restarted through `scripts/Start-Studio.ps1 -NoBrowser` (PID 41932); it serves the merged guide
copy and the Prompt Lab blocked path renders the plain-language reason with its one-click repair (observed in a
browser, FLUX profile plus avoid terms). Two review-time facts: a worktree removed before its reviewer finished
truncates the review (happened twice; the later reviews kept the tree), and wave workers sharing one session
scratchpad overwrote each other's PR bodies once (caught and restored).

Not verified: no generation was run; nothing here is art acceptance or a licence judgement; the owner's own
first-hand pass over the merged Studio is still owed (HUMAN_TODO q-7); the five friction points the matrix
ranked are a follow-up PR in flight (`ux/matrix-friction-fixes`).
## Actual scaled repair pixels and reconstructed packets — 14 September 2026

The offline [pixel transform command](docs/repair-studio/PIXEL-TRANSFORMS.md) now
prepares scaled RGBA context and explicit work/source masks from a checked edit
plan and normalized source packet. Apply reconstructs the packet from the external
request before compositing a supplied candidate. Effective coverage is checked
again against protection, context, contacts and non-target actors; prepared padding
cannot write source pixels. Apply requires the caller's expected effective-mask
digest, binding expanded coverage separately from the initial outline. The new schemas do not enter legacy native/bridge
adapters, and legacy edit behavior remains unchanged.

Executed locally: 27 new transform/packet tests pass; legacy character edit checks
have 229 total, 225 passed and four optional skips; source intake has 30 total,
29 passed and one optional skip. The synthetic CLI example at
`C:/AI/character-lab/scaled-repair-proof-20260914-a` changed 4,292 pixels with zero
changes outside effective write coverage and zero protected changes. Its comparison
was visually inspected: the other character is retained. This is CPU fixture
evidence, not model execution, performance proof, anatomy quality or art acceptance.
Full integration and independent review are recorded separately on the change's PR.
Issue #245's mechanical transform slice advances; #243, native/model registration
(#248), guided use (#251), repair allocation and a real accepted repair remain open.
No runtime, generation allowance, model, installed application or human decision
was changed by this implementation.

## Owner gate update — Hunyuan3D 2.1 — 14 September 2026

The owner confirmed authorised-territory use for Hunyuan3D 2.1 on 11 September 2026 in the [issue #26
owner comment](https://github.com/Chris0Jeky/local-asset-studio/issues/26#issuecomment-5637883899); this
scope was reconciled on 14 September 2026. This records the supplied authorisation for that model and
scope; it does not independently verify the licence or extend to other models. Output acceptance and
downstream rights remain separate. q-5 is closed in [HUMAN_TODO.md](HUMAN_TODO.md). The owner's q-6
UX feedback is now recorded by PR #280; follow-up improvements and owner validation remain under #278.
Historical execution, source-term and output records below remain unchanged.

## Full assessment, recovery exits and agent tooling — 13/14 September 2026

A coordinator plus 34 read-only subagents assessed the two-day burst of merged work at `main`
`28cfe3b`: a goal/route/docs map, six adversarial seam reviews and refutation votes on every high
or medium finding. Measured on this PC: 1674 tests (54 skipped, one transient `WinError 10053`
error that passes 3/3 in isolation, #227), `validate-repo.py` PASS, `validate-live.py` 66 of 66
graphs checked with 63 passing (AniFox not downloaded; two HiDream presets live on the idle 8192
backend), 94 Studio jobs with 80 completed across 39 presets, Workspace 111 assets with 108
unreviewed and none accepted. The full record is
[STUDIO-REVIEW-2026-09-13.md](docs/STUDIO-REVIEW-2026-09-13.md); the goal view is
[STATUS.md](docs/STATUS.md). No generation was submitted by the assessment.

Confirmed and fixed in PR #262: a job whose retained submissions were all terminal could never
leave `uncertain`/`partial` from the Gallery and kept refusing backend switches; resuming a prompt
that a restarted ComfyUI no longer lists occupied the single worker for 24 minutes per submission
(the two uncertain jobs on this machine, `a2908800…` and `0cbaae1b…`, were exactly that shape);
a `sqlite3.Error` while indexing outputs relabelled a finished generation uncertain; a single-axis
sweep could spend two reservations on one graph; Workflow Studio mis-read every V3 dynamic input
(`COMFY_DYNAMICCOMBO_V3`, `COMFY_AUTOGROW_V3`, `COMFY_MATCHTYPE_V3`) as a plain socket; a recipe
swapped during a reference upload could be submitted in place of the approved one. Refuted after
measurement: the Workspace identity-column "migration gap" (that schema never existed on `main`'s
first-parent chain), the authored-example fallback as a silent defect, and the stale-server skew
as a code defect.

Catalog honesty (PR #263): every verified preset now carries an execution note and the validator
enforces it; `flux`, `sdxl` and `sdxl-variation` had no recorded run anywhere and are
`verified: false`; 18 shipped visual workflows that exactly match a preset's API graph are linked;
wan22-i2v's modes no longer declare an unbound `denoise`. CLAUDE.md now carries the measured test,
skip and module counts; a proving command that always died on import was corrected in both skill
trees. New owner items: HUMAN_TODO q-5 (Hunyuan3D 2.1 territory, #26) and q-6 (three UX questions).

Agent tooling: comfy-cli 1.20.0 and comfy-mcp 0.10.0 are installed at `C:\AI\agent-tools\comfy-mcp`;
Codex already had `comfy-local` and `comfy-cloud`; Claude had no registration and now has
`comfy-local` at user scope (39 tools, read-only probes `server_info`, `which`, `system_stats`,
`search_models`, `nodes` all returned `ok`). The comfy-cli default workspace pointed at a
non-existent `Documents\comfy\ComfyUI` and now points at the portable install; one drifted skill
copy was re-synced to the packaged version. Rules: [AGENT-TOOLING.md](docs/AGENT-TOOLING.md).
The Studio's `experiments_root` is `C:/Users/jekyt/source/local-asset-studio/experiments`, inside
the checkout CLAUDE.md calls stale; the 94 run receipts live there and it must not be deleted.
The orphaned copy at `.claude/worktrees/scene-interactions` (56 MB, every file present in Git
history) was removed after archiving its runtime folder under
`.runtime/archive/scene-interactions-worktree-20260912/`.

The Studio process on 8191 (PID 38000, started 15:43 on 13 September, serving new static files
against a Python that predated #180 and #216) was stopped on an idle queue with no active job or
production stage and restarted through `scripts/Start-Studio.ps1 -NoBrowser` at 00:52 on
14 September (PID 10288). The restarted server reports online, schema available, worker alive,
recovery healthy and serves the merged code: `wan22-t2v` now carries `wan_decode_capacity` and the
catalog reflects PR #263's flags. Resume observation on the retained uncertain job `a2908800-7214-
4caa-ad23-3844527cdf5d` (prompt `f67b09af-08cb-47b6-aaa7-95a348ac57ab`, absent from ComfyUI's
history) settled in 28.2 seconds to "ComfyUI no longer lists this prompt in its queue or history";
the prompt ID is retained, nothing was resubmitted, and ComfyUI's queue stayed empty. The second
uncertain job `0cbaae1b…` was left as it was. The CI-less part of this proof is one live HTTP
observation, not a generation.

Not verified: no fresh GPU run; the isolated backends were offline and not started; native browser
behaviour beyond the existing lanes; any art or licence judgement. Follow-ups filed: #252
(addressable-figure primitive, the G3 gap), #253 (unbounded pre-submit queue wait), #254
(anime-detail-fix hand-pass denoise), #255 (pixel-lora square export).

## Reconcile a retained character Start — 14 September 2026

The character edit bridge now offers explicit `reconcile-start` for a local
`start_pending` receipt. It observes the known project using GET requests,
checks its original provenance and exact per-project reservation, and records
that Start was accepted without repeating Start or Resume. Another revision's
campaign reservation alone is insufficient. Successful comparisons waiting for
review, and already reviewed comparisons, are recognized as accepted Starts;
this does not infer successful inference or creative acceptance.

The integrated focused bridge suite passed 59 tests with one skip, and all
12 inert real-HTTP campaign integration tests passed. They cover accepted and
unaccepted lost replies, retained reservations after reopen, changed provenance,
and terminal comparison states. A fresh review identified the missing terminal
states; its regression failed before the fix and passed afterwards. The second
scoped review found that blocker resolved with no new HIGH/CRITICAL finding.

No real project was started or resumed, no allowance was added, and no runtime
was restarted. Full local and hosted qualification are recorded on the PR after
they run. Shared repair allocation and accepted neural repairs remain open under
#65 and #71. See [the bridge runbook](docs/character-consistency/STUDIO-BRIDGE.md).

## Shared allowance for character edit revisions — 13 September 2026

An offline campaign receipt and explicit Production registration now let v2
edit handoffs share one immutable cap across independent revisions. Staging
requires the registered receipt and does not create a missing campaign budget;
explicit Start uses the existing transactional root reservation. The server
checks embedded contracts and uploaded bytes without opening client workspace
paths. See [campaign allowances](docs/character-consistency/CAMPAIGN-BUDGETS.md).

The focused edit suite passed: 219 passed, four skipped (223 total). Inert real
HTTP/Production tests covered idempotent registration, cap-change refusal,
concurrent Starts sharing a cap, retained reservations on reopen, changed
bindings/uploads, duplicate identity, raw local file freshness and legacy/study
isolation. Review identified and fixed the client guard that mistook another
revision's reservation for this project's Start; an actual bridge-client
regression now covers sequential starts. A fresh scoped review confirmed that
blocker resolved with no new HIGH/CRITICAL finding. The final full suite passed:
1,653 passed, 54 skipped (1,707 total, 158.027 seconds). The validator passed
with 66 graphs, 121 pins, 1,147 tracked paths and 86 LoRA names.

No real campaign was registered or started, no pilot credit was added,
and no runtime was restarted. Global repair-slot allocation, workstation use,
neural quality and creative acceptance remain separate; #65 stays open.

## Open-document Krita revision guard — 13 September 2026

The optional native session now captures the open document and imports an
existing protected edit as a reversible proposed layer. Its revision includes
unsaved projection, ordered layers, hidden/off-canvas pixels and selection.
Typed requests reuse the existing compositor and native package; Studio still
owns model execution. See [the native session runbook](docs/character-consistency/KRITA-DOCUMENT-SESSION.md).

A real Krita 5.2.16/Python 3.10.7 API fixture preserved an unsaved 384x256 source,
rejected an invisible hidden-layer change, imported 4,032 exact patch pixels,
preserved the other 94,272 pixels, and restored source/result by layer visibility.
A later proposed-layer edit blocked comparison without hiding that edit. Both
exports were visually inspected and independently decoded against the native
buffers. Evidence: `C:/AI/character-lab/native-session-proof-20260913-c`;
proof receipt SHA-256 `33cfb99d4d0528ced93a6af02b7b2c9c6732c95fafdc1557180cd5beeb99b14b`.
The two earlier failed fixtures and native selection/identity probes remain.

The final installer package also passed that fixed native harness in
`native-session-proof-20260913-d-installed`; receipt SHA-256
`507fd841b7d269ad44016249153985a97196ed287ecf5af4678e43a6d972cf45`.
Extension registration succeeded. A separate native menu probe crashed inside
`Window.addView()` in `kritarunner` before any Studio action; both attempts and
the diagnostic stage journal remain. The GUI profile was not changed.
Independent review found no HIGH/CRITICAL blockers; the non-blocking request
dependency-manifest gap is tracked in #225.

The integrated local suite passed: 1,639 passed, 54 skipped (1,693 total,
158.260 seconds), including 30 focused Krita tests. The validator passed with
66 graphs, 121 pins, 1,142 tracked paths and 86 LoRA names.

This is native API/mechanical evidence. GUI dialogs/keyboard, general multilayer
compatibility, real neural repair quality, accepted character packs and licensing
remain unverified. No generation was submitted, the old character budgets remain
unchanged, and the Studio restart/boot Start holds were not retried. Broader
issues #71/#65/#72 remain open; HUMAN_TODO.md decisions are unchanged.

## Three image baselines and full Wan control — 13 September 2026

CSTati v3, YumeFlux ILv1 and JANIMA v1 each completed one registered Studio
base recipe at 832x1216, seed 2026091301, 30 steps and zero LoRA strengths.
Elapsed times were 28.16, 32.24 and 36.22 seconds respectively. All three PNGs
were inspected; hand detail and leg/foot overlap remain unresolved. Their
catalog execution flags now reflect these limited runs. Exact recipes, graphs,
job/prompt IDs, runtime versions and output/model hashes are retained in
[the baseline curation](experiments/curated/goal-baselines-20260913/README.md).
Five distinct required model files passed full SHA-256 and byte-size checks
against the pinned library after generation. No adapter-stack, licensing,
character-identity or finished-art acceptance is claimed.

AniFox v2 remains unavailable. The final bounded transfer stopped at a range
validation error after 13 complete 64 MiB chunks; their hashes match the retained
local receipts. Three incomplete range files and all earlier partials are
preserved. No model was assembled, published, loaded or sampled. The exception
type alone does not establish the precise cause. Further automatic transfers
are parked for this goal; the baseline remains open under issue #14.

The full canonical Wan control with a deliberately changed tiled decoder also
completed: prompt `7722bd99-5a2f-4233-b799-82b126ff278a`, 1005.258 seconds,
1280x704, 41 frames at 24 fps. **Its video failed visual inspection**, with
breakup beginning at frame 1 and later cyan/white flicker and smeared anatomy.
The full contact sheet was inspected; all frames and the video remain local.
This establishes completion for that exact run, not usable animation or general
decode capacity. No additional sampling is scheduled; see
[Wan decode capacity](docs/WAN-DECODE-CAPACITY.md).

[HUMAN_TODO.md](HUMAN_TODO.md) q-1 through q-4 remain answered. The character
pilot still has 12 attempts used, 11 completed, no selected/accepted case and no
remaining attempts. Its uncertain portrait and previously blocked boot Start
are preserved. The restart wording and the live public-repository observation
are reconciled without recording a new owner approval.
## Worker, framing and terminal recovery — source checks, 13 September 2026

The oldest-open follow-up extends the existing coordinator rather than replaying
merged #93/#94 work. Worker failure-recording errors are contained, direct queue
admission checks a dead worker before reservation, and exact prompt IDs are
encoded for history observation without changing receipts. One shared response
boundary adds framing/MIME headers to static, JSON, error and ranged-media paths.
Stopped known prompts that later finish failed or partial can be reconciled into
a failed Production project without new work or continuation consent.

Source, causal tests, operator flow and limits are recorded in
[the follow-up reconciliation](docs/reconciliation/2026-09-13-recovery-followups.md).
Full local suite and hosted head-specific results belong to that document and
the PR verification record. This entry is not a Windows/GPU, native-artwork or
licensing assertion. Local browser navigation was policy-blocked; browser CI is
separate. No workstation process/configuration or HUMAN_TODO decision changed.

## Metadata reload browser recovery evidence — 13 September 2026

[METADATA-RELOAD-RECOVERY.md](docs/ux-qa/METADATA-RELOAD-RECOVERY.md) now has
an accompanying browser driver. Its local policy-restricted run recorded 19/19
checks with actual Studio HTML, scripts and CSS, an ephemeral loopback
in-memory fixture, and 1440px/390px screenshots. It covered lost replies,
reloads with no metadata POST or receipt check, explicit receipt lookup, exact
retry, a later new command, recovered Trash typing and an unsent draft.

The local result uses explicit `--inert`: injected session storage and a fresh
document recreate the saved state, so it is not native-origin, browser-storage,
SQLite, Studio-runtime, generation, backend or artwork evidence. The dedicated
workflow runs the same driver in its default native HTTP mode and publishes its
receipt and screenshots. Raw local evidence is ignored at
`.runtime/goal-20260913/asset-journal-browser/`.

This work **Refs #204**; it does not establish workspace-identity isolation,
native browser storage behavior, real SQLite recovery or server-restart
acceptance. Those cases remain separate from this per-tab/origin fixture proof.

PR #211's native reload CI ran 19/19 checks at `fa49054` before merge
`bbd37e7`. That per-tab/origin proof still does not establish workspace identity,
real SQLite recovery, or Studio-restart acceptance for #204. The root Studio
restart remained policy-blocked locally and was not retried.

## Native protected-edit revision — 13 September 2026

The new `character_krita.py` adapter carries an existing protected edit result
into a new KRA paint layer using a configured, fixed Krita runner module. It
rechecks the source/document and pixel contracts before native execution,
persists the attempt first, refuses repeats, verifies native layer readback and
source restoration, then saves/reopens and checks the exported pixels.

The real synthetic two-actor proof at
`C:/AI/character-lab/native-edit-proof-20260913/native-revision-3` passed on
Krita 5.2.16: 4,032 changed pixels, 94,272 preserved pixels, original KRA intact,
original layer canvas-pixel/metadata checks unchanged, and exact saved/reopened
result. The before/after and reopened PNG were inspected. The prior native
package is retained after a diagnosed Python binding return-value mismatch;
no failed or uncertain attempt was repeated. See
[Krita edit revisions](docs/character-consistency/KRITA-EDIT-REVISIONS.md) for
artifact hashes, commands and supported-input limits.

This is a mechanical native-edit proof. No neural generation, anatomy repair,
costume-design acceptance, interactive GUI editing or private pilot budget
change is claimed. [HUMAN_TODO.md](HUMAN_TODO.md) remains the owner-decision
record; no new creative acceptance was supplied.

## Wan admission and isolated tiled-decode capacity — 13 September 2026

The ordinary Wan decoder is now held above the recorded 512x768/33-frame,
single-latent-batch envelope. Preparation, Production preflight and final
dispatch check the actual graph, including older queued jobs without mode
metadata. The Create workspace explains the Quality/Canonical hold and restores
Generate when the operator returns to Quick or Balanced. A synthetic browser
check exercised both 1440px desktop and 390px mobile without submitting a job.

One deliberately changed decode-only probe, prompt
`b30b19f6-3bac-4e28-9f4f-bbed8b8b8ff7`, completed in 59.65 seconds and saved 41
verified 1280x704 frames. It used spatial tile 512/overlap 64 and temporal tile
8/overlap 4 over a synthetic zero latent. One diagnostic frame was inspected.
No sampling or source encoding ran, and full-model coexistence and animation
quality remain unverified. The prior failed canonical control is unchanged.
Details and the retained evidence location are in
[WAN-DECODE-CAPACITY.md](docs/WAN-DECODE-CAPACITY.md).

## Wan 2.2 I2V forensic diagnostic and control path — 13 September 2026

The visually failed Wan recording was located without resubmission: Studio job
`9bf10278-d1be-404d-b314-3b9b741909ce`, ComfyUI prompt
`9deb42bb-55f4-4187-bd30-0a09d8323513`, output
`C:\AI\ComfyUI_windows_portable\ComfyUI\output\Studio\Wan22-i2v_00003_.mp4`.
The engine completed the job, but the asset review is `rejected`; completion is
not quality acceptance. Its exact `state.json`, `recipe.json` and `workflow.json`
remain in the external run directory. The graph used the uploaded 832x1248
source, 512x512, 81 frames, 20 steps, CFG 5, seed 2026091103, `uni_pc` /
`simple`, denoise 1 and shift 8, with the three pinned Wan model filenames.

Frames 0, 1, 4, 8, 16, 32, 48, 64 and 80 were extracted from the existing MP4.
The first frame is recognizable inside the requested square crop; visible
multi-colour/mosaic smearing appears by frame 2 and is obvious by frame 4,
with later collapse. The diagnostic contact sheet, onset samples and source
comparison are in `.runtime/i2v-diagnostics/2026-09-13-9bf10278/` and are
derived from the existing output only. The historical 512x768/33-frame job
`e33116f1-7253-451a-8d41-f20a99aca808` (Comfy prompt
`460ed2dd-1a6b-45e1-9374-ac130595517c`) retained a coherent swordswoman,
umbrella, rain and neon-street scene across sampled frames. That is sampled
coherence evidence, not an acceptance assertion.

The installed `Wan22ImageToVideoLatent` center-crops and bilinearly resamples
the input via `common_upscale` before VAE encoding. 832x1248 to 512x512 is the
center crop box `[0,208,832,1040]` (832x832), then bilinear resize to 512x512;
it is neither full-source stretch nor letterbox. The new offline report exposes
this, source/output dimensions, requested settings, exact graph diff, model
hashes and sampled artifacts at `/api/jobs/<id>/i2v-diagnostic`.

The one canonical installation control was also recorded: Studio job
`e2799ee8-db57-4e0b-b71a-59823526ac4c`, ComfyUI prompt
`314092cf-4bcc-4d5f-a1b5-8bf99b3403fd`, official source hash
`ec0cbf7d8a81eb6fbfda1309b49a644f6cf123ccf5036197e8592ba205f67d71`,
1280x704, 41 frames and 30 steps. After about 995.6 seconds it failed at
`VAEDecode` with HIP OOM while allocating 18.56 GiB on the 15.92 GiB GPU; the
history's executed nodes stop before node 10 and no video was produced. Source
inspection shows the installed 3D tiled fallback selected, by its estimator, an
11-slice temporal tile and 32x32 latent spatial tile before the final decoder
convolution still exceeded capacity. This isolates the control failure to
decode memory capacity; model identity, prompts and KSampler completion were
not the failing seam. No Run B was submitted.

The Wan preset now defaults to source-aware **Quick diagnostic** (17 frames),
with explicit **Balanced** (33), **Quality** (81, opt-in) and **Canonical
upstream** modes. The canonical mode follows ComfyUI's official Wan 2.2 5B
workflow's 1280x704/30-step/41-frame quick-test shape and uses a deliberate
Studio MP4 output adapter. Portrait/landscape authored pairs are resolved from
the source before binding; deviations are warned and execution is labeled
separately from review.

## Resource efficiency programme and first measurement — 13 September 2026

The architecture and staged plan are in [RESOURCE-EFFICIENCY.md](docs/RESOURCE-EFFICIENCY.md),
tracked by #172 and scoped issues #173–#178. PR #182 closed #173 and #174; #175–#178 and the
umbrella #172 remain open. Existing execution, recovery, Workspace and Wan
capacity owners are retained. The first implementation adds a finite read-only resource profiler
and the browser scheduling slice tracked by #174: serial read lanes, hidden-page suspension,
4-second active / 15-second idle job observation and view-specific refreshes. Existing unchanged
gallery/Workspace guards are preserved. Cache/offload policy changes, server
event sync, bounded media/history and broader stage admission remain planned work.

The profiler ran on both shell and portable Python without loading Torch or the Studio server.
Three short live samples recorded Studio at about 62 MiB working set, ComfyUI at 2.03 GiB resident
and 5.86 GiB private, and the sampler at 24.1 MiB resident. Samples took 2.55–4.77 ms and read
1,333 bytes from `/system_stats`. Physical RAM available, Windows commit headroom and reported
free VRAM were measured separately. These are observations during concurrent work, not a
generation-peak benchmark or proof of browser GPU cost. No generation, runtime restart or shared
configuration change was performed by this resource slice; raw JSONL receipts remain ignored.
Generation memory reduction, native-crash prevention and comparative offload performance remain
unverified. Human creative acceptance and licensing remain separate.

An inert Chromium fixture using the actual frontend and shortened polling intervals verified
zero automatic reads while simulated hidden, one in-flight jobs request during a slow Create
read, overview polling after leaving/reentering Home, and working refresh after browser Back.
It recorded no page errors or mutating requests; screenshots cover 1440px and 390px viewports.
That browser run did not use BFCache; persisted lifecycle events are covered by deterministic
tests only. These prove observation behavior, not a measured browser-memory reduction.

## Runtime, model and tooling reconciliation — 13 September 2026

A read-only reconciliation at Git head `52c0b497df0ca45834c836f391e835371c65c238` found both
loopback services stopped: ports 8188 and 8191 refused connections and no matching ComfyUI or Studio
process was present. The persisted recovery receipt still said `healthy` with an absent PID because it
records the last observation rather than continuously proving liveness. Runtime recovery now exposes a
restored healthy receipt as `checking` until the first current endpoint probe, and a healthy observation
clears stale startup and breaker fields. No service was restarted and no generation was submitted by
this reconciliation.

Pinned sizes and existing verified receipts confirm that CSTati v3, YumeFlux ILv1, JANIMA v1,
FLUX.2 dev Q4 with its Mistral encoder, H3 and Wan components are complete on disk. AniFox v2 remains
partial (`81,421,471` of `6,938,040,706` bytes), as does the separate Krea Q5 download. Full hashes were
not recomputed. The next baseline step is therefore available for CSTati, YumeFlux and JANIMA once the
runtime is recovered; AniFox must finish first. FLUX.2 and H3 remain separate feasibility lanes because
their unresolved failures are runtime/memory compatibility failures, not missing-download failures.

The official Comfy local agent toolchain is installed outside the shared ROCm environment under
`C:\AI\agent-tools\comfy-mcp`: `comfy-cli` 1.20.0 and `comfy-mcp` 0.10.0. Its default local workspace is
the installed `C:\AI\ComfyUI_windows_portable\ComfyUI`. Codex has local and cloud MCP registrations;
cloud OAuth completed successfully for the account-holder's selected workspace. Current official Comfy skills and
the reviewed V3-first custom-node development skills are installed for both Codex and Claude user scopes.

## Source-bound continuation guard — 13 September 2026

Studio continuation handoffs now retain a versioned source identity, destination preset, operation
intent, staged-file identity and graph-template hash. The server derives source-consuming capability
from the registered graph, rejects unsupported or source-free destinations during both preparation
and pre-submit dispatch, and rechecks the staged and Comfy input bytes before any prompt submission.
A same-family text-to-image recipe can therefore no longer silently replace a refinement route.

When a selected output has exactly one retained submission matching its `prompt_id`, its submitted
positive and negative text is available as source context. It is copied only between description
roles; edit instructions and motion briefs start blank and block execution until the operator writes
the new task. Missing or ambiguous history never falls back to a recipe example. Continuation state
survives drafts, named setups, job records and recipe exports, and the browser keeps its prior stale
handoff protections while adding source/context equality checks before applying an async attachment.

Preset shortcuts now restore the destination's complete authored sampling and adapter state before
applying the selected override, while preserving source, wording, size and seed. In particular,
Krea Refine's `Full 8-step without the distill LoRA` followed by `Light touch` restores the currently
authored 4 steps, 0.25 denoise and slot-3 distill strength 0.85 rather than retaining the disabled
adapter. *(23 September 2026: that variant is now `Stronger (denoise 0.35, the old default)`, since the authored default itself became 0.25; see the section at the top.)* Recipe examples are exact-preset only during a continuation and cannot overwrite source or
edited wording.

The full repository suite passes **1,322 tests with 51 skipped**, and repository validation passes
66 graphs/bindings, 121 pinned assets, 986 tracked paths and 86 LoRA names. The suite was run with
`C:\Python314` first on `PATH` because the Codex shell's extensionless Python shim is not resolved by
Node child processes on Windows. A synthetic Playwright run passes all 79 UI journeys with no browser
exceptions, no generation submission and desktop/mobile screenshots inspected. These checks prove
the data, server and browser contracts only: no ComfyUI inference was submitted, and static graph
reachability is not a promise of visual identity preservation, art acceptance or model licensing.

## Interactive timing estimates and failure clarity — 13 September 2026

Studio now exposes a read-only `/api/estimate` calculation beside the Create workspace. It learns
from completed local ComfyUI runs and weights workflow, model files, LoRA names and strengths,
resolution, steps, frames, references, sampler/scheduler, prompt size, graph-node complexity and
batch size. Failed, uncertain, imported and native-only records are excluded. The browser refreshes
the estimate after recipe, control, LoRA, variation, reference and seed changes; sparse history is
shown as a wide, explicitly provisional range rather than false precision.

The historical Krea failure is now classified as a memory-allocation failure when the engine reports
`KSampler: bad allocation`; the UI retains the prompt ID, engine detail and a next action. A bare
historical record may not contain the new structured `failure` field, so the client also derives a
safe explanation from the retained message without retrying the prompt. A live estimate for the
current Krea 2 Anime Atelier shape returned 812.2 seconds, a 496–1128 second typical range, medium
confidence, 35 completed local samples and 3 exact-workflow matches. This is a timing aid, not an
execution guarantee, and it excludes queue wait.

The Studio server was restarted from the current checkout as PID 7376 after confirming an empty
ComfyUI queue; ComfyUI PID 20212 was not restarted. Both endpoints are healthy, the schema is
available, and the queue remains empty. No generation was submitted by this pass. Browser smoke is
not verified because the environment lacks the optional `playwright` package. HUMAN_TODO q-4 now
records the owner-controlled Windows restart as actioned; a live read confirms `C:\pagefile.sys` at
65,536 MiB and 38,506,180,608 bytes (~35.9 GiB) of commit headroom, above the 32 GiB gate. Large
Qwen/FLUX execution and art-quality acceptance remain unproven.

Focused server tests (50), UX policy checks (34), repository validation and the full suite (1,256
tests, 1,206 passed and 50 skipped) pass. The full suite needed `C:\Python314` first on PATH so
Node's bundle test could resolve `python`; without that explicit environment the Windows Store
`python.exe` alias caused one harness-only failure.

## Session closeout — 13 September 2026

The implementation evidence in this closeout was taken at main `042f40e39d0f965b2bd8677a59a99cf7491c3571`; it is historical evidence, not the current GitHub head. The live PR/issue inventory and closure decisions are maintained in the [GitHub reconciliation](docs/reconciliation/2026-09-13-github.md). At this snapshot `origin/main` is `cf225b43e2c81cd5e0985661d13aa3aec4fcb544`, with 82 merged PRs and three open PRs: [#156](https://github.com/Chris0Jeky/local-asset-studio/pull/156), [#157](https://github.com/Chris0Jeky/local-asset-studio/pull/157) and [#158](https://github.com/Chris0Jeky/local-asset-studio/pull/158).

This pass merged
#137 (backend startup final observation, `042f40e`), #138 (preset-compatible document execution,
`1f198ca`), #139 (curated Anima evidence, `07d643f`), #141 (fresh runtime-status displays,
`c26cefc`), #142 (unknown-header intake, `ac19add`), and #145 (saved-workflow run controls,
`559347c`). A fresh current-main validation rerun passed **1,253 tests with 50 skipped**, and
repository validation passed 66 graphs/bindings, 121 pins, 962 tracked paths and 86 LoRA names.
The earlier browser check reopened `Anima - B softer cinematic shading` at revision 3, loaded 1,224 nodes,
passed connections, changed the first style strength from 1.0 to 1.25 with keyboard input and
Tab, and Undo restored 1.0; no job was queued.

The live loopback endpoints are healthy (`127.0.0.1:8191` Studio PID `28992`,
`127.0.0.1:8188` ComfyUI PID `24720`, worker and recovery healthy, schema available, queue
empty), but `/api/jobs` retains uncertain records
`a2908800-7214-4caa-ad23-3844527cdf5d` and `0cbaae1b-1134-548c-9e03-50bac00b75b9`, and
production retains one uncertain record. The closeout therefore did not stop either runtime;
the merged runtime and backend fixes are source-verified but not live-reloaded. Host commit
headroom is 11.72 GiB, below the documented 32 GiB gate at that historical snapshot; after the
owner-authorized restart, the effective page file still needed a fresh allocation/headroom recheck.
The newer opening section records the subsequent live reading.

The four large model transfers were active and incomplete at closeout: CSTati PID `7800`, JANIMA PID
`24844`, and the resumable YumeFlux/AniFox helper PID `12952` (wrapper PID `40040`). Their
`.part` files and failure receipts remain preserved; no model-install or checksum-complete claim
is made. The former PR status sentence is superseded by the live reconciliation above: #146, #149
and #150 are merged. Open #156 has five passing observed checks, open #157 has four, and the
documentation PR #158 has two hosted checks in progress; none has a recorded review decision.
At that snapshot, the HUMAN_TODO decisions were recorded; q-4's owner-controlled restart was
still pending and had to wait until downloads finished and work was saved. The newer opening
section and [HUMAN_TODO.md](HUMAN_TODO.md) record the subsequent owner action and remaining
human-only recheck.

## Modular Anima baseline execution — 13 September 2026

Three bounded Anima v1 runs completed and were visually inspected by the root agent at the same
832×1216 canvas: base with all style slots disabled (job
`058abcb0-e962-45da-8534-43443e9a3f60`, prompt
`47dd2edd-8fc1-45d2-9d99-64ccb6f587dd`, 28.098 s), first style with only slot 1 at `1.0` (job
`91b42081-f15f-46ac-9d36-a819d6e5d857`, prompt
`75f6f833-6e5f-41bf-9eac-ab8c202f117d`, 20.146 s), and the same style at seed `2026091302`
(job `a14fac06-2359-46f3-867e-feea7497118e`, prompt
`52345ff4-863b-4b79-a69b-e0f7784f7fde`, 18.078 s). A showed a clean graphic coat, trousers and
boots at the station; B supplied softer cinematic shading; C kept a similar wardrobe but changed
the face and bangs. Hands were hidden in pockets in all three, so hand quality is unproven. The
owner chose B as the starting look; A and B remain experiments and neither enters the shortlist.
Full output hashes and paths are in [the execution record](docs/ANIMA-BASELINE-EXECUTION-2026-09-13.md).

Five saved Workflow Studio baseline documents are present. At this historical checkpoint Anima v1 was
valid against the live schema while CSTati v3, YumeFlux ILv1, AniFox v2 and JANIMA v1 were blocked by
missing local model files. The opening reconciliation supersedes that download state. The source checkout is `8f471d6`; the live Studio process was PID `28992` from source
`07da7f1`, and ComfyUI is PID `24720` unchanged. The later compiler/MCP deployment is not yet
deployed. Timings are cache-confounded and carry no performance claim. Native crash prevention,
reliability, licensing and art acceptance remain unverified.

## Live reconciliation and creative baseline — 13 September 2026

The two earlier handoffs were reconciled against merged GitHub heads, checks and local receipts. The original screenshot resources are installed and pinned; PR #127 supplies separate WAI/Noirpopwave and Anima/Failleaf/sky02/BunnySlop recipes. Both produced inspected 832×1216 images, in 38.26 and 34.22 seconds respectively. Their exact job/prompt IDs and limitations are in [the reconciliation report](docs/STUDIO-REVIEW-2026-09-12.md). The owner chose **experiment only** for both; neither enters the promising shortlist. They are not a controlled cross-family comparison or proof of source-image likeness.

Live recovery initially failed because Windows refusal took about two seconds but the monitor timed out after one. PR #128 fixed that deadline. The controlled idle-stop test then observed exactly one automatic ComfyUI replacement, a healthy loopback endpoint, an idle queue and unchanged uncertain jobs. Pinned memory is disabled in the managed launcher. Two real inference runs and an idle cache release succeeded; native crash prevention remains unproven. The late protected-process ambiguity fix is merged as PR #132, separately from this successful recovery test; its live deployment remains pending.

PR #126 Guided Workflow Studio and PR #129 host-commit admission are deployed. Local memory enforcement is enabled and a non-submitting check rejected a qualifying large graph below 32 GiB without creating a job. At this historical checkpoint the page file was configured at 64 GiB but still effectively 40 GiB; the opening section and [HUMAN_TODO](HUMAN_TODO.md) record the later owner restart and successful recheck. The supplied creative choices are no longer undecided.

At this historical checkpoint the new modular baseline catalog and larger resource downloads were in progress. The opening section records their current completion state. Download source pins, local hash verification, executed generation and art acceptance are tracked separately. [The production brief](docs/FANTASY-CHARACTER-BRIEF.md) records the owner's non-sexual creative scope and preserves the separate character-study canon.

## Protected pre-listen launcher ambiguity — 13 September 2026

Recovery now inspects the cheap process name before reading full command identity. When psutil returns a blank protected name, a bounded hidden Windows `GetProcessById` lookup resolves that observed PID without any special-case PID or name exemption. A resolved non-Python process is excluded; a protected process named as the configured Python launcher, or one whose name cannot be resolved, remains ambiguous and blocks recovery rather than risking a duplicate pre-listen ComfyUI process. A process that vanishes during the scan remains absent. Offline tests cover fallback non-Python, fallback Python and unresolved cases; the prior read-only host probe saw `Secure System` at PID 284 through Windows while psutil returned blanks.

## Windows refusal classification — 12 September 2026

The recovery monitor gives its read-only `/system_stats` probe three seconds to receive a Windows connection refusal. A one-second urllib probe timed out at 1.011 seconds on this host and was conservatively classified as unreachable; three and five seconds received `ConnectionRefusedError` (errno/winerror 10061) at about 2.04 seconds. The monitor still starts only after that exact refusal and all existing process/work interlocks; ordinary timeouts remain unreachable and do not authorize launch. This records a host fault-injection observation, not a live recovery success or GPU execution.

## Bounded ComfyUI recovery — 12 September 2026

Studio now has an opt-in (`runtime_auto_recover: true`, default false) monitor for the currently selected configured backend. It persists a bounded state and event log under `.runtime/`, classifies healthy, startup, absent, live-but-unreachable and foreign/ambiguous listener states, and may start only a confirmed-dead selected profile with no fresh queued, submitting or running Studio work. It never switches backend family, scans/reassigns ports, stops a process, clears a queue or calls `/prompt`; retained uncertain jobs remain evidence and are never replayed. Startup processes are retained, repeated failures open a breaker, and a same-origin Reset recovery control only clears that breaker for a later monitor observation. A dead Studio worker is reported as degraded and blocks new jobs. Offline causal tests cover one launch across repeated polls, no prompt route, foreign/live/busy preservation, bounded restart attempts, retained startup and healthy reconnect/schema invalidation. No live process, generation, GPU or endpoint was exercised; runtime health, recovery effectiveness and creative acceptance remain unverified.

## Prompt response uncertainty — 12 September 2026

The `/prompt` submission boundary now treats malformed JSON, invalid UTF-8, truncated HTTP
responses, non-object replies and blank or non-string prompt IDs as uncertain. It keeps the
expanded pending graph and earlier batch evidence, and does not retry or alter reservations;
valid prompt ID strings remain exact and HTTP 400 rejection remains definite failure. Focused
server and production tests passed 51/51; the source full suite ran 872 tests: 837 passed and 35
skipped. Repository validation passed (61 graphs/bindings, 62 pinned assets, 808 tracked
paths). This is inert mocked HTTP proof only; no live backend, generation, GPU or art-quality
evidence was produced.

## Retained observation dispatch race (#113) — 12 September 2026

Late review of #105 exposed a duplicate-generation dispatch when Gallery Resume changed a retained
known-prompt job to queued after Production's entry check. Production now rechecks fresh tracking
authorization around stage dispatch and reconciliation, and queued jobs with submission evidence
take the observation path. Locks are released before backend I/O. Three offline causal assertions
failed on the original code; all 16 Production tests pass with the fix. Prompt IDs, graph receipts,
budgets and explicit continuation consent remain intact. No live prompt or runtime was touched;
GPU execution, creative quality and licensing acceptance were not assessed. The configured full
suite passes 875 tests run / 861 passed / 14 skipped in 85.169 seconds; repository validation passes
61 graphs/bindings, 62 pins, 808 tracked paths and 65 LoRA names. A scoped independent check confirms
the baseline's extra synthetic POST and finds no remaining duplicate path in the changed dispatch.

## Stop tracking uncertain prompts — 12 September 2026

The local Gallery can record an explicit reason for stopping observation of an
uncertain known prompt without changing its prompt IDs, submissions, recipes,
graphs, outputs, timing, lineage, or Production reservation. The retained
state records immutable stop/resume history. An explicit Gallery Resume only
queues observation of those retained prompt IDs; it never resubmits a graph or
continues Production. A prior stop event blocks stale Production work until a
later explicit Production Resume authorizes continuation after a terminal
observation record. This is local synthetic coverage only: no Studio project,
queue, ComfyUI request, generation, refund, or artistic acceptance occurred.

## Identity-plus-pose probes and runtime instability — 12 September 2026 (evening)

Two direct ComfyUI probes of an SDXL identity-plus-pose route (WAI v17 + `ip-adapter_sdxl_vit-h` on the canon
front + `xinsir-openpose-sdxl` on a skeleton extracted from the canon back, 704×1536, 30 steps) completed:
probe A with the `aqua (konosuba)` tag (prompt `550346d1…`, 111.1 s) reproduced the back-view costume closely;
probe B without the tag (prompt `932c3093…`, 82.1 s) drifted, so the tag did the work and the base adapter at
weight 0.6 on a centre-cropped torso does not carry an original design. Of four follow-up probes, one never executed, two sampled all 30 steps and died in `VAEDecode` without
writing an image, and one was never submitted: ComfyUI died six times this evening with `0xC0000005` inside host-side tensor moves (checkpoint mmap reload,
`partially_unload`, GGUF `.to()`), once on a FLUX.2 job the other agent submitted; three launch-flag sets
(`--disable-mmap`, `--cache-classic`, defaults) made no difference and the investigation is parked in #89.
Two Studio `qwen-2ref` jobs with front+back canon bound (`a2908800` uncertain, `f29937b7` failed on a host
allocation at 87 % commit under `--reserve-vram 0.6`) confirm #77's host-commit ceiling; per-process
attribution is on that issue. Seven files were downloaded with SHA-256 receipts (yolov9c hand/face detectors,
person segmenter, the fal Qwen multiple-angles LoRA, the CCIP identity model, IP-Adapter plus and plus-face).
Curated record: `experiments/curated/character-identity-pose-probes/`; nothing in it is art acceptance, and
no HUMAN_TODO item changed.

## UI handoff follow-ups — 12 September 2026

Gallery Continue now refreshes the exact output identity when it arrived after the current Workspace
snapshot. Missing, trashed and failed-refresh identities remain rejected, and an older refresh response
cannot replace a newer handoff. The dormant legacy handoff adapter keeps the active asset as its source
and uses its `data-handoff` value only as the destination. Overview activity now includes the server's
`submitting` state. Synthetic browser coverage exercises these paths with no model, Studio, project,
queue or generation activity; the policy check covers the submitting display classification.

## Runtime preconditions — 12 September 2026

Measured, not inferred. `qwen-image-edit-2511-Q4_K_M` is 12,738.98 MB resident in every log that
loads it; it loaded **partially** at 11,379.72 / 12,584.27 / 12,633.22 MB usable
(`C:/AI/logs/20260911-171055-error.log:282`, `20260912-043327-error.log:246,274`) and **completely**
at 12,751.49 MB and above (`20260911-053144-error.log:311`). At `--reserve-vram 2` the 17:31 pilot
did fully load at 12,888.02 / 12,899.61 MB usable and was then partially *unloaded* twice for the
VAE (`20260912-173147-error.log:109,127,130,137`): reserve 2 sat on the boundary rather than always
forcing a partial load. `Get-CimInstance Win32_OperatingSystem` reads a fixed 40 GiB page file
(`SizeStoredInPagingFiles` 41,943,040 KiB) and a 77,014,286,336 B commit limit; #77 failed at 97 %
committed and `/free` released 35,099,705,344 B
(`C:/AI/character-lab/pilot-20260912/cache-release-{before,after}.json`; the process also exited, so
the two are confounded). #89's four deaths were `0xC0000005` access violations during host-side
tensor moves after a partial load or unload. All four installed SDXL checkpoints are
epsilon-prediction (Animagine 4.0 and Pony v6 declare `modelspec.prediction_type = epsilon`; NoobAI
v1.1 and WAI v17 carry no v-pred key; ComfyUI logged `model_type EPS` for every SDXL load today), so
a mis-sampled v-pred NoobAI is **not** the six-finger cause. The owner's launcher
`C:/AI/Start-ComfyUI.ps1` (outside Git) went from `--reserve-vram 2` to `0.6` at ~20:55 local —
SHA-256 `526fcda5…c604c` before, `0c3fbc95…969e` after, backup `…ps1.bak-20260912-reserve2` — and
`app/backends.py` now matches. One Qwen job ran after the change and failed before the load line:
job `f29937b7-478f-4598-b756-661305d18ed9` (`qwen-2ref`, 512-wide, two refs, prompt
`0603c5be-0321-4325-ae5f-9a268b94d605`) on PID 4916 started 20:59:22 with `--reserve-vram 0.6`
(`C:/AI/logs/20260912-205922-error.log`: `13,870 / 14,250 MB usable`, unreachable at reserve 2 where
the same logs read `12,436 / 12,817`). After `Requested to load QwenImage` it raised
`DefaultCPUAllocator: not enough memory (4,377,600 bytes)` in a device→host unload at 44.93 s, with
**no** `loaded completely`/`loaded partially` line for QwenImage; the prompt worker then died with a
`TypeError` in `cleanup_models_gc` and ComfyUI was cycled (`20260912-210954`). Commit went 60 % → 87 %
(29 → 9.2 GB headroom) and `POST /free` did **not** release it (87 % → 87 %); a restart did (→ 67 %).
Per-process attribution is in #77's newest comments (idle ComfyUI 16.8 GB after `/free`, 158
`node.exe` 10.7 GB, ~15 GB non-process). **Measured:** the reserve does not move the host-commit
ceiling. **NOT verified:** the narrow exit test — no log yet shows `Requested to load QwenImage` then
`loaded completely; … full load: True` at 832×1216 with two references. Derivation, fit table and the
≥32 GiB commit gate (raised from 20 GiB: the run above started at 29 GB headroom and still failed):
`docs/RUNTIME-PRECONDITIONS.md`.

## Integrated Studio workflow UI verification — 12 September 2026

The shared workspace navigation, guided creation, saved drafts and reusable image
handoffs in PR #82 integrate main `896f948` at `0cc4970`. The configured Windows full
suite ran 864 tests: 850 passed and 14 skipped, in 206.251 seconds; repository
validation passed (60 graphs/bindings, 62 pinned assets, 805 tracked paths). The
independent review's confirmed gallery identity defect was fixed in `720b8f9`, and
its scoped recheck passed all 58 inert browser checks. Newly completed assets can
still need a library refresh (#86); a dormant legacy handoff adapter is tracked
separately on the PR. The current asset-detail and indexed gallery paths passed.
This local proof does not claim the interface is already deployed or that the
longer full-suite duration has been attributed to a cause.

PR #85 merged as `896f948`, after PR #84 (`04903e9`) and PR #83 (`06d2750`). One
guarded idle Studio reload to PID 27572 preserved all 77 job-state hashes and 17
projects and loaded the tested Voice and character-scope sources. ComfyUI had
restarted outside this task to PID 40412; the reload preserved that process and
its history. The receipt is `primary/.runtime/session-2026-09-12/scope-reload/after.json`.
The two new portrait-scope cases were then imported with shared allowance two and
zero reserved attempts. Their first Start check found external ComfyUI work and
stopped before writing intent or sending a request. Both remain planned at this
checkpoint; the old pilot and blocked boot-edit probe remain unchanged.

## Gallery handoff identity guard — 12 September 2026

The Studio UX now refuses a gallery output that has no saved `asset_id` instead of substituting the
last active Workspace asset. A fixture-browser run opened an unrelated asset detail, removed the
gallery output identity, and proved that the gallery action opened no handoff, made no reference
request and retained the prior lineage. Restoring the output identity selected its own asset, while
the asset-detail action retained its active-asset behavior. The 58-check fixture journey had no
browser exceptions and no execution/setup mutations. This is a local UI boundary proof only: no
live Studio, ComfyUI, model, project, queue or generated output was touched.

## Matched portrait prompt scope — 12 September 2026

Opt-in request/plan/handoff v2 can select existing canon descriptions and invariants
for each task; v1 plan, brief and handoff golden hashes remain identical. Full canon,
approval and required checks stay in the retained plan, with a verified selected-text
audit in each v2 handoff. Integration `77ac0af` includes main `06d2750` through PR #83.
The configured Windows full suite ran 860 tests: 846 passed and 14 skipped, in 69.301
seconds; validator passed (60 graphs/bindings, 62 pinned assets, 796 tracked paths).
The original-head independent review found no defects and ran 257 character tests:
253 passed and four skipped. Publication and final base-delta review remain on the PR.

The exact approved standard canon and portrait bytes were copied into
`C:/AI/character-lab/portrait-prompt-scope-20260912/`. The actual offline CLI compiled
plan `7208de8012ecf62fbe8587d740818ae23f08c8151ebe316f786c063e7e767656` and two
validated handoffs: identical FLUX route, reference, seed 12001, checks and bindings;
positive text is 1,217 versus 627 characters. Canon/reference preflight passed. This
is a new two-attempt, zero-repair study; the exhausted twelve-case pilot is unchanged.
No new Production project, generation or artistic acceptance is claimed here.

## Character-edit recovery on Windows — 12 September 2026

PR #83 integration `d9cd223` includes main `04903e9`. Interrupted collection retains
partial staging and recovers the same completed asset without another generation or
reservation; exact native reference roles and connected actor-contact coverage are
validated. The full configured Windows suite ran 854 tests: 840 passed and 14 skipped;
repository validation passed. A fresh independent review found no defects and its
28-test recovery run passed with one Windows symlink-privilege skip. The real local
HTTP/subprocess-death test passed with inert neural execution. See
`docs/character-consistency/EDIT-RECOVERY-VERIFICATION.md` for the evidence and limits.
No live neural repair or art acceptance is claimed; PR #71 remains open.

## Recipe inspection on the configured Windows host — 12 September 2026

The PR #80 integration at `2402763` includes main `db066ec` (the failed-job timing and readiness
fixes). The configured Windows suite ran 825 tests: 812 passed and 13 skipped; repository validation
passed (60 graphs/bindings, 62 pinned assets, 791 tracked paths). A fresh independent review found
no defects and ran 47 provenance/HTTP tests plus the real frontend behavior and syntax checks.
The procedural demo and CLI ran locally: explicit output `final` remained selected, the deliberately
conflicting sidecar retained both graph claims, and matching the image hash did not authenticate
either claim. No model or generation service was used. Reports are retained under the primary
checkout's `.runtime/session-2026-09-12/recipe-inspection-demo/`, with test logs in the review
worktree's `.runtime/recipe-inspection-review/`. Windows browser file-selection behavior was not
separately exercised; the author's Linux browser evidence and its fixture boundary remain recorded
in `docs/prompt-studio/INSPECTION-VERIFICATION.md`.

PR #81 merged as `db066ec`. The running Studio served the updated static JavaScript, and its Create
page reached ComfyUI connected with Generate enabled for the ready Anima recipe in the local
browser. The temporary verification tab was closed without submitting anything. Its 12 raw
evidence files were archived with verified hashes under
`primary/.runtime/session-2026-09-12/readiness-status/raw/` before plain worktree removal.

## Confirmed Comfy error timing — 12 September 2026

The #77 follow-up now records a confirmed ComfyUI history error as a failed Studio job before
propagating the existing exception. It persists the observed finish time and computes the Studio
wall interval only from a finite, non-boolean start that is not in the future; legacy or invalid
starts keep elapsed time unknown, and repeated observation preserves the first terminal timestamp.
PR #79 merged as `451a681`. The actual idle reload was verified at 18:10 UTC: Studio PID 1236
reloaded from 31288 while retaining the same 77 terminal jobs, raw state-file hashes and timestamps,
17 projects, ComfyUI PID 10984 and history, with an empty queue. The raw receipt is
`primary/.runtime/session-2026-09-12/timing-reload/after.json`. The full Windows suite ran 781 tests:
768 passed and 13 skipped, using the configured Studio test interpreter. Repository validation and a
fresh independent review passed. The causal test records
60 seconds from Studio start to failure observation, distinct from the fixture's 25-second Comfy
event interval; it fails on the original history-error method and passes on the fix. Transport-loss
and uncertain submissions retain unknown completion times. No historical jobs were backfilled and
no neural failure run was used for this proof.

## Readiness state wording — 12 September 2026

The Create view now keeps ComfyUI readiness neutral while its first health request is pending and
labels failed health requests as unavailable rather than offline. Generate remains disabled until a
known online, schema-ready response with the selected recipe's models present; periodic health
refreshes retain the last known result until their response arrives. The focused VM check covers
pending, online, known-offline, request-failure, recovery, missing-schema and missing-model states
without posting a job. The full configured Windows suite ran 782 tests: 769 passed and 13 skipped;
repository validation passed (60 preset graphs/bindings, 62 pinned assets and 783 tracked paths).
The real Create page was also checked in a browser against an inert loopback fixture serving the
changed static files: pending and unavailable responses disabled Generate, known online enabled it,
a healthy poll recovered from the request failure without a reload, and known offline stayed explicit
and disabled. Every write was rejected by the fixture and its request log recorded zero POSTs.
Test logs are retained under `.runtime/readiness-status/`; browser evidence is under
`primary/.runtime/session-2026-09-12/readiness-browser/`.

## Controlled edits through Studio - 12 September 2026

The local character-edit client can prepare a pinned handoff, stage one ordinary Production
comparison, explicitly request Start, collect a completed Workspace candidate and compose it through
the original write mask. Studio retains ownership of execution, reservations and prompt IDs. The
client pins both the authored catalog entry and raw workflow, independently checks native previews
against the prepared bindings, and rejects compiled instructions over Studio's 8,000-character limit.
Its journal preserves uncertain requests; there is no automatic retry or native-editor layer import.

Author fix `1c13415`, integrated with main `7264134` as `56e2c505`, passed the full Windows suite:
776 tests, 763 passed and 13 skipped. Repository validation passed. These checks include real Handler
integration with inert execution. See [the bridge guide](docs/character-consistency/STUDIO-BRIDGE.md).
The independent review and hosted checks remain recorded on PR #78 rather than inferred from these
local results.

A real boot-trim proposal was prepared and staged with the earlier local client `e409c242` at
`C:/AI/character-lab/scoped-boot-edit-20260912/`. Production project
`98f83d0d3304472f9db5dbc065357aa3` remains planned: allowance 1, reserved 0, no job or prompt ID.
Its 288x488 source context and approved front identity image were uploaded and pinned; the supplied
back view is the review canon. Automatic approval review rejected the Start command as "blocked by
policy" before execution. No candidate was generated or composited, and neural edit quality and
memory improvement remain unverified. The preserved pre-integration handoff uses a different catalog
pin schema from the final client; it is historical staging evidence, not final-client execution proof.
Retain its original journal/project and the adjacent status note; do not reset them for a new allowance.

## Controlled character edits: Windows proof - 12 September 2026

The actor-scoped offline planner and pixel bridge were integrated with main `44fc561` and exercised
on this Windows checkout. The full suite ran 693 tests: 681 passed and 12 skipped; repository validation
passed. An independent review found no remaining Critical/High defect. The known three-actor contact
relationship mismatch is a nonblocking proposal-validation gap tracked in #71.

The real CPU demo prepared and applied a supplied candidate at
`C:/AI/character-lab/actor-windows-proof-20260912/`: 4,032 permitted pixels changed, all 94,272 pixels
outside the mask remained exact in decoded RGBA, and no protected pixel changed. The resulting
384x256 image was inspected. This proves the offline pixel boundary with a synthetic fixture; it does
not prove neural edit quality or a native-app connection. Original context-transparency regressions
are included in the full gate. Native execution remains #71 and measured artistic yield remains #72.

## Character primary-case import - 12 September 2026

An explicit character plan/handoff/upload request can now prepare one primary case through the existing
Production service. Import reconstructs the canonical handoff against current raw catalog/template
bytes, checks approved reference roles and both Studio/Comfy input copies, and stores the case, canon,
handoff and resolved recipe evidence. Separate cases share the study allowance; each remains batch one.
Import queues nothing, and duplicate primary imports are refused. Canon approval is a local attestation,
not reviewer authentication or generated-art acceptance.

The opt-in v2 prompt-scope planner can prepare a matched two-case portrait-edit study using the same
approved canon, reference, FLUX edit route, seed and checks. Its selected-canon case carries only
the requested identity, bodice and style canon text in its positive control while its handoff retains
  the plan's full approved canon identity plus a hash-checked audit of the selected text. This is offline planning
coverage only: no new project, queue item, reservation, prompt ID, generation or art approval is claimed.

Inert direct integration checks proved zero-work import, shared budget, concurrent Start reservations,
restart persistence, duplicate refusal and preflight rollback. Rehashed prompt/binding drift, non-image
routes and changed Comfy input bytes were rejected before project/budget writes. The full suite ran 598
tests: 588 passed and 10 skipped; repository validation passed. One independent review plus its scoped
fix verification found no remaining Critical/High defect. This is the first import seam in #65;
repairs, warmups, review promotion, dependency invalidation and live import execution remain unverified.
The existing database-commit-before-plan-file-write recovery gap is tracked separately in #65.

After the idle Studio reload to `4cb514c`, the actual loopback HTTP importer prepared project
`01fc7329c0406172b3fd512653648d0f` from a separate one-case smoke study using the approved pilot canon
and existing pinned front upload. It remains planned with allowance 1, reserved 0 and no attempts.
The identical import returned HTTP 400 as already imported. All 77 job IDs and Comfy history IDs stayed
unchanged, with an empty queue. No Start or Resume was sent. The live smoke did not repeat a restart;
restart persistence remains covered by the integration checks above. The receipt is retained beside
the pilot ledger and raw proof under `C:/AI/character-lab/pilot-20260912/production-import-smoke-20260912/`.

## Character-consistency offline foundation - 12 September 2026

The character study, archive and media commands now have local Windows integration evidence.
The full suite ran 589 tests: 579 passed and 10 skipped; repository validation passed. The character
subset ran 68 tests: 67 passed, with symlink creation unavailable for one test. Both checks against the
real game-asset brief validator and native preset templates passed. The actual planning CLI produced
the expected 12-case draft; restored-reference preflight retained `submission_authorized: false` with
only the draft canon approval blocker. No model job or reference upload was submitted.

The owner's original ZIP was verified and restored outside Git to
`C:/AI/character-lab/windows-proof-20260912/original/`: all 71 members and 27,336,577 expanded bytes
matched their pinned hashes. All 33 newly extracted crops matched their original source rectangles
pixel-for-pixel. All three source sheets are opaque. The standard review card was composed twice with
identical bytes in this Windows runtime and inspected; crop fragments remain, and it is not a cleaned
sprite sheet. Prior CPU evidence remains attributed to its original session. Raw Windows logs and
draft reports are retained under `.runtime/session-2026-09-12/character-review/`. The live pilot, shared
execution and review/repair work remain in #64/#65/#66. The owner selected the supplied standard costume,
including its shown back view, as the private study canon; this is recorded in `HUMAN_TODO.md` and does not
accept art, clear rights or authorize production use.

The completed twelve-case pilot is curated at `experiments/curated/character-reference-pilot/`; raw
histories, receipts and original PNGs remain outside Git at `C:/AI/character-lab/pilot-20260912/`. It reserved
and recorded twelve primary attempts: eleven completed images and one Qwen `VAEDecodeTiled` CPU-allocation
failure. The failed profile's already-reserved second slot was consumed once by ordinary Studio job
`03903f6a-8e84-43b2-b953-00678167acfb`, which has no `project_id`; the collector's
`c8c05b34c6f7439ebb89aca3978433dc` grouping identifies the reservation source only. It was neither a retry
nor a new credit. Ten completed images are agent-rejected, one requires review, and there are zero agent
selections or human acceptances. The standard back was review canon while one-reference full-figure baselines
conditioned only on the front. Unequal canvas/resolution, cold/warm state and memory conditions make this
unsuitable as an equal-compute benchmark. Current routes are stopped from production promotion; preserve the
evidence and pursue any runtime/fidelity follow-up separately, without additional pilot generation.

## Voice runtime consistency and recovery - 12 September 2026

Prepare and Start now use the configured isolated Python to observe declared distribution versions through
metadata only; the plan retains those observed versions and Start rejects either a bundle-manifest or
Prepare-time drift. This is not a complete-environment hash and imports neither Torch nor a model. Controlled
voice success, failure and cancellation terminalize attempt 0. The Production API can explicitly resume only
a demonstrably unstarted interrupted plan. Both Voice and Production pages expose Resume only when
the backend reports eligibility. Queued plans and any durable request, attempt, job, artifact or voice
directory block resume; no browser action automatically retries inference.

Voice Workspace publication is now marked `published` only after every output is registered. Failed,
cancelled and still-publishing marked voice jobs retain their exact existing asset descriptors on Studio
restart and are not newly indexed; legacy unmarked voice jobs keep the historical indexing path. A stop that
arrives after complete publication is recorded as too late while retaining the published outputs. Inert
version-drift, terminal-state, resume, publication and restart regressions passed. Stop and the final
completion decision now share a lock. Startup reconciles active nested voice attempts to `interrupted`
while preserving identifiers and evidence, and submits nothing. Full integrated suite: 593 run,
583 passed and 10 skipped. Voice recovery UI, late-stop and abrupt-attempt follow-ups are implemented;
real Chromium with inert API fixtures verified explicit Start/Stop/Resume routes, hidden unsafe recovery,
one request on rapid keyboard Resume, and no horizontal overflow at 390 px. The fixture emitted no console
warnings or errors. This does not claim human listening or voice acceptance.

## Voice resume polling snapshot follow-up - 12 September 2026

The interrupted Voice resume eligibility check now snapshots `Studio.jobs` while holding the
Studio lock, then uses that same snapshot for deterministic and metadata job checks after releasing
the lock. The causal regression inserted an unrelated job from an unrelated job's metadata callback:
the baseline raised `RuntimeError: dictionary changed size during iteration` from `production.list()`;
the fixed `production.list()` and `production.get()` remain eligible and the queue stays empty. A
small lock probe also verified snapshot acquisition under lock and metadata scanning after release;
matching voice jobs under nonstandard IDs remain a resume refusal. Focused Voice and Production
discover suites passed: 15 and 13 tests. The configured full suite passed 826 tests (813 passed,
13 skipped), and repository validation passed. Raw command logs, including the baseline failure, are
retained under `.runtime/voice-polling/`; the direct `unittest tests.test_voice_baseline` form failed
at import because this repository's test module imports its sibling without the tests directory on
the module path, while the discover form is the valid proving command.

## Scene editor interaction checks - 12 September 2026

Unsaved clip notices and disabled document actions now update on input without replacing the focused
field or preview video. Commands and manual reloads are serialized; stale polls cannot overwrite a
newer command response. Completion updates the global render status, and artifact links show filenames.
An earlier polling error can still remain in the global message until a manual action (#30).
Chromium 151 with synthetic sources and real FFmpeg verified typing focus, continuing playback,
persisted edits, a held export blocking conflicting actions, download completion and a 390 px layout.
The browser recorded no JavaScript errors, external requests or ComfyUI calls. Full suite: 516 run,
507 passed and 9 skipped; repository validation passed. Raw proof is retained under
`.runtime/session-2026-09-12/scene-interactions/`. The remaining Scene work stays tracked in #30;
`HUMAN_TODO.md` retains optional creative choices, and this proof makes no art acceptance claim.

## Spoken atelier scene and manual repair option - 12 September 2026

The primary Studio explicitly generated “The lantern is ready. Follow the light.” with the isolated
Kokoro CPU baseline, then assembled it with two retained atelier images. Voice job
`5e0982574aa450dd8f8538148fdd67af` produced 2.8 seconds of dry audio (3.187 seconds measured model
load/inference). Scene job `513bd06980514be5930a9aa981caf8cd`, scene
`f14b08eba5e84375a2c604fd4e3db686` revision 2, produced a 720x1080, 156-frame/6.5-second preview with
a dialogue offset and dissolve. No ComfyUI prompt was submitted. Both shots were inspected; the square
shrine source is letterboxed. Browser playback and decoded PCM/frame checks passed. Independent
offline ASR matched all seven normalized words; no human listening or character acceptance is inferred.
Exact recipes and observations are in `experiments/curated/atelier-voice/`; raw output stays outside Git.

The existing manual `anime-masked-repair` graph is now catalogued with RGBA-alpha instructions and
`verified: false`. Upload preservation, binding and live node/file schema checks passed; no masked
repair generation was submitted. PR #67 now enforces a supplied nonempty RGBA alpha mask with dimensions
divisible by eight before any job is created; valid PNG bytes remain unchanged. This does
not imply a successful Krea hand repair: the earlier unsuccessful Gentle digit trial used the NoobAI
portrait. `HUMAN_TODO.md` retains the owner's optional creative choices and model-use decisions.

*Correction, 23 September 2026 (06:11):* this is no longer current. #881 made the graph feather its mask (GrowMask 12 + ImageBlur 24/8) and raised the default denoise to 0.6, and the Studio proof on the six-digit NoobAI hand (job `1f9b3e11`, prompt `c83c97f5`, 06:11:18, 27.1 s) gave five digits with no seam, agent-judged keep. The preset is `verified: true` via #885 (`experiments/curated/overnight-20260923/hand-inpaint/proof/`). Not art acceptance.

## Offline CPU voice baseline - 12 September 2026

The Voice baseline page now prepares pinned original-text takes and explicitly queues Kokoro CPU
inference through the existing Production worker. Each take retains its request, model/tool pins,
text/phonemes, logs, partial files and 24 kHz dry/48 kHz scene WAVs with Workspace recipes. Cancellation
owns its processes; interrupted inference is never resumed automatically. The isolated Python3.12.10
environment and model bundle are outside Git and separate from ComfyUI.

A real browser/inference fixture generated and played a 2.85-second original line: 68,400 dry samples,
136,800 scene samples, zero full-scale samples and no JS errors/external browser or ComfyUI calls.
Page load and Prepare did not generate. Six additional dry lines have an offline installation receipt.
This verifies CPU inference and the user flow, not listening quality, acting, voice design, cloning,
alignment or independent transcription. See `docs/VOICE-BASELINE.md`; raw evidence is retained under
`.runtime/session-2026-09-12/voice-baseline/` and `C:/AI/voice-lab-kokoro/metadata/`.
`HUMAN_TODO.md` retains the owner's optional creative choices.

## Shared Scene editor - 12 September 2026

The Studio header and selected Workspace assets now lead to a saved Scene editor. UI, CLI and optional
MCP use one HTTP command service over the Production database, with transactional revision checks,
source snapshots/lineage, append-only history and explicit restore. Existing cut/dissolve/overlay and
audio controls are joined by timeline order/split. Render attempts use the existing owned worker queue,
pinned revisions, configured FFmpeg paths, progress/cancellation and retained incomplete evidence.

A real Windows Chromium 151 fixture exercised a shared UI/CLI/MCP edit sequence, stale rejection with
retained fields, explicit reload, queued rendering, decoded playback, source ZIP download and mobile
layout. It completed a six-second 144-frame/288000-sample procedural preview with zero ComfyUI calls,
external browser requests or JS errors. A later real Chromium draft proof at
`.runtime/browser-proof-1789222397/receipt.json` exercised dirty render, New Scene and current-scene
guards without an extra POST, then stale rejection, reload and a saved edit; its isolated fixture made
zero ComfyUI requests. The disposable-port fixtures adapt only Host/Origin to an ephemeral port; separate
HTTP tests exercise the unchanged product 8191 guards. Full source and runtime evidence is preserved at
`.runtime/session-2026-09-12/shared-scenes/`.

Independent review found no critical/high product defects. Draft fields now visibly identify the saved
revision and block document and scene-navigation actions until each clip is saved or the local draft is
explicitly discarded. A full native scene recipe and receipt are durably written before Workspace
publication (PR #54), so a publication failure retains its provenance and diagnostics. Nonblocking #30
follow-ups remain: draft notice/action-state refresh after the first input, UI response serialization
after reload/export/cancel, cancellation/publication arbitration, and concurrent-export orphan accounting.
Cached waveforms/thumbnails and proxy renders remain future work. See `docs/SCENE-EDITOR.md` for limits
and recovery. No neural audio, native editor parity, licensing or creative acceptance is claimed;
`HUMAN_TODO.md` remains unchanged.

## Model download redirect policy - 12 September 2026

Curated automatic installs now check the original HTTPS source and every redirect before opening
the next URL: provider-specific delivery hosts, port 443, no URL credentials, public DNS answers and
a five-hop limit. Cross-host requests retain only transfer headers; pinned sizes/hashes, exact Range
resume, complete offline partial validation and no-clobber publication remain in place. DNS is
checked before connection, not pinned to the connected peer. The current production opener has no
cookie processor; this is not a guarantee about arbitrary future urllib handlers.

Independent review found no confirmed critical/high blockers. Inert transport fixtures exercise
allowed delivery hops, rejected targets before contact, loops, header stripping, resume and retained
failure receipts. A read-only live HEAD followed a Hugging Face file to `us.aws.cdn.hf.co` with 200;
Civitai returned 403 before redirect, so its current delivery path is not live-verified. No model
bytes, authenticated transfer or model quality were tested by this change. `HUMAN_TODO.md` remains
the source for optional creative choices.

## AV renderer, local utilities and live Prompt Lab - 12 September 2026

The AV workbench slice now runs with a checksum-verified portable FFmpeg 9.0.1 installation outside
Git. A real 640x360/24 FPS procedural preview contains 144 frames and a six-second, 288000-sample
stereo PCM mix. Measured sample peaks are -16.68 dBFS; no full-scale samples were counted. These are
codec/timing checks, not neural voice/music, perceptual loudness or creative acceptance.

Chromium 151 decoded the preview and exercised keyboard gain changes, mute/apply, stale-preview
indication, actual project export, CLI media validation of that export, Web Audio decode/start/stop,
undo and 390 px layout. Source hashes stayed unchanged; no JS errors, external requests or model jobs.
Raw render plans, source snapshots, outputs, browser exports and receipts are preserved under
`.runtime/session-2026-09-12/av-workbench/`. FFmpeg archive/hash/license records are in the adjacent
`ffmpeg-install/` folder; explicit ffmpeg/ffprobe paths are recorded in local config, without global PATH
or ComfyUI package changes. CLI sessions still need that portable bin directory on their own PATH.

Input demuxers are constrained to declared PNG/MP4/WAV formats, with image patterns and MOV external
references disabled. The initial review HIGH was withdrawn: FFmpeg 9.0.1 rejected the proposed HLS
filename mismatch. An inert ffconcat probe did read an undeclared relative segment; the constrained
MOV probe rejected it, but render exfiltration was not demonstrated. This is input-contract hardening,
not a claim of proving the original HIGH. Three nonblocking workbench limitations remain tracked in
#30: source-range edits need media validation, embedded audio needs an aggregate cap, and Python/JS
half-sample rounding differs at some fractional rates.

Against main `4796a87`, the full dependency-equipped suite discovered 473 tests: 464 passed and nine
skipped (five native opt-ins and four Windows directory-symlink cases). FFmpeg and actual MCP SDK tests
ran. The first full run exposed an inherited HTTP redirect test fixture closing with an unread POST
body; draining it and declaring a zero-length response fixed the Windows reset. The rerun and validator
passed. No production helper behavior changed for that fixture correction.

PR #33 is merged as `4796a87`. The primary Studio was reloaded through the supported launcher after
verifying terminal jobs, idle production and an empty ComfyUI queue. Live Chromium navigated from the
main header, loaded all nine profiles and compiled a brief with unchanged job IDs. ComfyUI PID 2600
was preserved. No art or rights choices were inferred; `HUMAN_TODO.md` remains the creative backlog.

## Prompt Lab normal startup and browser proof - 12 September 2026

Prompt Lab now uses the normal Studio launcher and its existing port. Startup binds before
constructing a Studio worker, and the compatibility script delegates to that same entry point.
The header links to Prompt Lab. A broken profile-response callback was also repaired; its real-script
regression fails on the old page and passes on the fixed page.

On current main `83b77ac`, the dependency-equipped Windows suite discovered 441 tests: 433 passed,
eight skipped (five explicit native opt-ins and three directory-symlink privilege cases). The repository
validator passed. Independent Terra review found no remaining HIGH/CRITICAL defect after the callback
fix. The LOW proposal-separator encoding defect is tracked for later polish, not a generation blocker.

Chromium 151 loaded all nine profiles and exercised custom brief compilation, actual compilation and
brief downloads, stale-export invalidation/recompile, keyboard edits and 390 px layout with no JavaScript
errors, external requests or generation submissions. The fixture used the actual server factory and
HTTP handler with an inert Studio; only the accepted loopback port was adjusted for an ephemeral test
port. Separate HTTP tests verify the unchanged production Host/Origin guards. Raw evidence is preserved
under `.runtime/session-2026-09-12/prompt-lab/`. Live primary launch is checked separately after merge.

PR #44 is merged as `83b77ac`. The primary local config now names the bundled Node executable and
has the locked Khronos npm dependency installed. The native evidence worktree was removed after its
receipts were preserved. Art, model licensing and q-3 creative choices in `HUMAN_TODO.md` remain open.

## Runtime safeguards and local native-engine proof — 12 September 2026

Runtime/install safeguards PR #41 merged as `e279509` after current-base CI and a fresh independent
review with no blocking defects. The Windows dependency-equipped suite discovered 328 tests: 325
passed, three directory-symlink privilege skips. Read-only runtime checks identified the actual primary
listener and idle queue, and found all required primary/HiDream/H3 files. No backend switch or model
download was performed for that verification. Redirect transport policy remains tracked in issue #48.
Receipts: `.runtime/session-2026-09-12/runtime-safety/`.

The native-engine adapter ran **all five opt-in tests on this PC's configured Godot 4.7.2**, Node
24.19.0 and locked Khronos glTF validator 2.0.0-dev.3.10, with no skips. Actual loops and one-shot
completion retained the four ordered frames and completed at 479.1667 ms of simulation time against
480 ms authored timing. Animated GLB pose/material checks, skin inventory and tamper rejection passed;
an invalid accessor was rejected by Khronos before Godot startup. Headless tests do not establish
rendering performance, visual quality, collision/root-motion correctness or gameplay acceptance.
The GLB tamper test deliberately leaves its packaged copy modified; that fixture is not an approved
export. Local reports, logs, runtime executable hash and source fixtures are preserved under
`.runtime/session-2026-09-12/native-evidence/`. Primary runtime configuration is a separate setup step.

Repair actions and the Gentle trial landed in PR #47 (`fb0d38d`). Its code/CI checks passed, but the
merge happened 160 seconds after the final push, **20 seconds short of the required 180-second age**.
That waiting gate was unmet and is recorded on the PR; subsequent merges check a persisted push time.
No human creative choice or rights clearance is implied by these changes; see `HUMAN_TODO.md`.

## Review desk and direct correction handoffs — 12 September 2026

PR #43 is merged as `4b6b94e`: completed image comparisons can open a revisioned Review desk with
stable blind aliases, matched crops, reversible assessments and checksummed evidence packs retaining
rejected candidates. The integration against `23f08718` passed 269 discovered tests (267 passed, two
Windows directory-symlink privilege skips), catalog validation and hosted Ubuntu/Windows checks.
An independent review found no blocking defects. Actual Windows Chromium 151 exercised direct localhost
fixture transport, stale-edit rejection, draft/download preservation, ZIP hashes, restore, keyboard and
390 px layout; no generation occurred. Six separate real-Handler HTTP tests passed. This is review
infrastructure proof, not art acceptance. Evidence is retained under `.runtime/session-2026-09-12/review-desk/`.

Gallery images and Workspace image details now expose **Fix hands & face** (`anime-detail-fix`) and
**Refine image** (`krea-refine`). Both use the existing reference-copy/lineage path and await an explicit
Generate action. Node behavior checks exercised both entries through save/submission and kept repair
actions off video assets. Windows browser checks used the running Studio APIs with the exact changed
static files: all four handoffs retained source identity and reference filenames through saved-setup
readback; the temporary QA setups were removed. Desktop and 390 px mobile views were captured, mobile
inspected, with no JavaScript errors or generation calls. Receipts: `.runtime/session-2026-09-12/repair-actions/`.

The browser driver needed two corrections (its route callback signature and waiting for the exact
reference-copy response); the corrected run passed. These were QA-driver failures, not Studio failures.
The separate **Gentle (denoise 0.3)** trial then completed on the authored 832×1216 NoobAI example
in 42.280 s: job `e4e49006-fb1b-419c-8045-fe54d1ddeb12`, prompt
`a31964f3-3ba7-47f5-a6bd-e6fbd22ce9ea`. Both passes ran at 0.3 with seed 2026091201.
The inspected result sharpened the face but retained an extra digit: completed execution, failed
hand-repair objective, no human art approval. Exact recipe, hashes and the unaltered PNG are linked
from `experiments/curated/anime-fantasy-atelier/README.md`. The catalog defaults are unchanged.
The optional creative choices, including the Anima look selection q-3, remain in `HUMAN_TODO.md`.

## Civitai access, Anima baselines and the correction pass — executed (12 September 2026, second pass)

**Runtime (outside Git, recorded here and in `runtime-patches/README.md`).** The owner's civitai API key is stored as
the user-scope environment variable `CIVITAI_API_TOKEN` (never in the repo). ComfyUI now starts with
`--enable-manager` (`comfyui_manager` 4.2.2 installed into the embedded Python, only new packages added;
`GET /v2/manager/version` → `V4.2.2`) and loads `custom_nodes/civitai-comfy-nodes` (223 Civitai nodes; the pack reads
the same environment variable, so no key is typed into its panel). ComfyUI PID in `C:/AI/comfyui.pid`.

**Installed with SHA-256 receipts** (`.runtime/downloads/receipts.json`, pinned in `models/library.json`): the Krea 2
koukouya adapter (HUMAN_TODO q-1 closed), Anima adapters xilmo, huashijw, koukouya, NEWANIMASTYLE, and the official
Anima turbo LoRA. ke-ta, kieed (LyCORIS) and, after a 105-minute throttled Hugging Face download, the 4 GB `anima-base-v1.0` checkpoint all
landed with verified receipts (the checkpoint's hash matches the civitai listing), so every file the Anima presets name is installed.
Background download logs: `.runtime/downloads/civitai-retry2-2026-09-12.log`, `anima-base-retry-2026-09-12.log`.

**Executed and inspected** (`experiments/curated/anime-fantasy-atelier/`, JPEG copies in `examples/anime-fantasy-atelier/`):

| Run | Result |
|---|---|
| `krea-anime-atelier`, full target stack TextFusion + Niji Sweet Spot + koukouya, 15 steps, 832×1248 (job `7d589f47`) | 827.6 s; the closest match yet to the owner's target image; koukouya's brushwork dominates |
| `anime-detail-fix` on the NoobAI portrait with the six-finger hand (job `14caa4fb`) | 36.2 s; hand repainted to five clean digits, eye opened and sharpened; only the two crops changed *(correction, 23 September 2026: at full resolution six digits remain after this job; see `docs/quality/QUALITY-BACKLOG.md`)* |
| `krea-refine` on the style-lab fox shrine (job `21e4a629`) | 233.2 s; fox faces are fox faces again, composition kept; the third fox merged into the pair at denoise 0.35 *(correction, 23 September 2026: the run used the preset's example prompt, which halved the fox count and added snow specks; see `docs/quality/QUALITY-BACKLOG.md`)* |
| `anima-artist-stack` graph as ComfyUI probes on anima-aesthetic-v1.1: four adapters, then all six (kieed is LyCORIS) | 35.0 s and 25.0 s; clean witch portraits, no LoRA key warnings; proves the six-slot chain, the LyCORIS load and the loader path, not the base v1.0 look |
| `anima-artist-stack` on Anima base v1.0 as authored, the artist-tag variant and the 1328×1776 reference variant (jobs `8a593206`, `8eb5bc19`, `6ae066d8`) | 24.3 s, 20.1 s, 66.4 s; all clean, no anatomy errors; the artist-tag runs hallucinate a small signature glyph bottom-right |

**Contract change.** `CONTROL_KEYS` and `LORA_SLOTS` now run to six slots (`lora5`, `lora6` and their `_name` twins) in
the server, planner, validator and UI; the six-slot rows were confirmed in the running UI's DOM (Slot 1–6).

**New presets.** `anima-artist-stack` (Anima base v1.0, six `LoraLoaderModelOnly` slots at the reference strengths,
variants for the 1328×1776 reference, the adapter-free artist-tag look, the turbo audition), `anime-detail-fix`
(Impact Pack FaceDetailer face pass then hand pass with the installed `face_yolov8s` / `hand_yolov8n` detectors, WAI v17
repaint), `krea-refine` (Qwen-VAE img2img polish with the 4-step distill LoRA). Recipes: the six-adapter reference,
the painterly artist tags, the dark sci-fi comic warrior (Krea 2, no adapter), and the target stack now names koukouya.

**NOT verified.** `anima-artist-stack`'s turbo and half-strength variants; the `krea-dark-scifi-comic-warrior` recipe; the
detail-fix/refine variants beyond the authored defaults; the Civitai panel sign-in and downloads; the Manager UI beyond its
version endpoint; the Krea 2 Q5 GGUF (partial download left in place).

**Owner's creative review** of the first atelier pass is recorded in `HUMAN_TODO.md` (q-2 closed) and the guide.

## Anime & fantasy atelier — executed (12 September 2026)

The Studio now has four LoRA slots per preset (a slot at strength 0 is pruned from the submitted graph),
an installed-LoRA and sampler options endpoint, a sourced settings knowledge base with a grid/remix planner,
named recipes, prompt wildcards, two new Krea 2 Turbo presets (`krea-anime-atelier`, `krea-style-lab`),
corrected SDXL anime grammars with clip-skip for Pony, download/intake scripts and the
[atelier guide](docs/ANIME-FANTASY-ATELIER.md). 31 Krea 2 adapters were installed from Hugging Face
with SHA-256 receipts (official Comfy-Org styles, 21 fal styles, the 4-step distill LoRA, TextFusion
refusal-reduction and Niji Sweet Spot mirrors) and pinned in `models/library.json`.

Executed and inspected, all on 12 September (details, hashes and recipes in
[experiments/curated/anime-fantasy-atelier](experiments/curated/anime-fantasy-atelier/README.md)):
Krea 2 Turbo + NIJISIS at the reference image's settings (768×1152, 15 steps, euler_ancestral/simple,
prompt `09dadd6e-3e60-4c37-80d1-9244bb8e848d`, 986.6 s); the reference's TextFusion + Niji Sweet Spot
stack (`412b3c9f-162b-434b-a2a6-e57635f82da1`, 941.2 s) and the same stack with the 4-step distill LoRA
(`d7bd3104-f348-46e6-811e-3b1d918c75c3`, 270.9 s, comparable quality); `krea-anime-atelier` through a
Studio job (`db02f6b1-8346-4361-a432-7734fc72d2c2`, prompt `150cde70-459e-4beb-b2a3-cb6f6631eb17`, 197 s
at 4 steps, NIJISIS slot pruned); and the `wai`, `noob`, `anime` and `pony` fantasy-portrait variants
through Studio jobs (26–30 s each at 832×1216, both LoRA slots pruned). Those five presets are
`verified: true` for exactly those graphs. One probe (`af39c7de-8bad-47d5-a9ba-8e3333ef8573`) failed with
a HIP out-of-memory at 768×1152 after several Krea runs in one ComfyUI process, and the secondary
exception killed ComfyUI's prompt worker; ComfyUI was restarted and the failure is recorded, not repeated.

Not executed: the koukouya LoRA from the reference image (civitai login required; HUMAN_TODO q-1),
`krea-style-lab`, the recipes marked `unverified`, the planner-driven comparisons (the plan route was
exercised without reserving budget), the Krea 2 Q5 GGUF speed comparison (download in progress), and any
art acceptance — [HUMAN_TODO.md](HUMAN_TODO.md) keeps the creative choices open.

**Correction, 12 September 2026 (the paragraph above stands as written; these two entries were already
overtaken when it was written).** `krea-style-lab` *was* executed: Studio job
`f373ba3b-3f88-4cdb-8bc2-bc4afa36d67e`, prompt `cc0ede07-97b9-4549-ba46-6b02e6ec18bb`, 207.119 s at
1024×1024 / 4 steps with `fal-krea2-airy-anime-watercolor` + the 4-step distill LoRA at 0.85; output
`f66874e6…`, inspected, and the preset is `verified: true`. The owner reviewed that image the same day
(HUMAN_TODO q-2: "nice from afar but the foxes lose detail and their faces morph"), which is what
`krea-refine` job `21e4a629` was then run against. The koukouya LoRA was likewise installed and executed
later that day — HUMAN_TODO q-1 is closed, `models/library.json` carries the pin, and job
`7d589f47-7172-44fb-9541-4ab0602eafce` (827.6 s, 832×1248) is the full target stack including it.
Both records are in
[experiments/curated/anime-fantasy-atelier/execution-evidence.json](experiments/curated/anime-fantasy-atelier/execution-evidence.json).
Still not executed from that list: the recipes marked `unverified`, the planner-driven comparisons, the
Krea 2 Q5 GGUF speed comparison, and any art acceptance beyond the owner's recorded q-2 remarks.

## Creative production milestone

Studio now has **54 recipes**, a persistent asset Workspace, role-guided Qwen
references, bounded comparisons, native exports, and explicit model-environment
switching. Models and operational outputs remain outside Git. HiDream concept
and reference-restyle recipes both produced 2048-square PNGs through Studio:
184.697 seconds and 76.260 seconds respectively, at eight steps. Their distinct
loading/cache conditions are not a model benchmark. See [HiDream](docs/HIDREAM.md).

The comparison `fbb384c70a5e48b39a9eba6c227374eb` completed both Anima seed stages
and awaits creative review. Imported originals can now join collections and
native exports without generation. Browser-selected sprite frames produced
Godot project `d62777fdd019462b99d28357e61393b8`: actual import/playback retained
120/80/120/160 ms, 64-square canvases and anchor [32,32]. An earlier export
`df007b4d33d8465695615535e004be4d` exposed a form-serialization bug (100 ms values);
that bug is fixed and the corrected plan and engine evidence were checked.

The authored chest UI built project `db662bb6e60f42c781e001bd681b9743`, retaining
BLEND, animated GLB and four CPU inspection renders. The first GLB exposed a
hidden collision helper as visible geometry; the exporter now excludes it from
GLB while retaining it in BLEND. Fresh project `44cfa4a0b29a43098d6c7c7609ca6831`
completed with the four intended parts and named hinge animation; its renders and
browser preview were inspected. Native jobs persist before Blender. Recovery
requires a successful exit log and refuses recorded failure evidence, without
repeating a build; focused fault tests pass.

Krita is now an option in the native-export dialog. Browser project
`e563585717324f54aa57e6fc9bd9f773` selected two existing 64-square frames, retained
both requested layer names in KRA, reopened to PNG and produced a complete source
pack. The isolated offscreen crash and successful hidden Windows batch proofs
are preserved. This proves flat native layers, not automatic part segmentation.

H3's opt-in stdlib mmap loader constructed all 2,054 encoder tensors and the
MiniMax encoder model in 6.65 seconds (process peak working set 4.14 GiB). CUDA
was initialized by the runtime; this was construction, not inference proof. The
first video attempt with copy-on-write mapping passed encoder loading, then
failed in UNETLoader with Windows error 1455 (commit/pagefile exhaustion), prompt
`cce6da2a-0978-4c98-95d7-1c7ba8274a7c`. The machine has a 40 GiB paging file.
A read-only encoder attempt also reached the same diffusion-file error, prompt
`af49ef6a-433e-47eb-95d1-0efe7cb9ef52`. Extending the exact-file read-only loader
to the FL2VA diffusion file then constructed MiniMaxH3/legacy ModelPatcher in
5.603 seconds, with 4.30 GiB peak process working set. The subsequent short video
prompt `49873807-fda1-4fe0-afdd-62b13f5329d8` completed in 398.096 seconds:
39 H.264 frames at 512×320 and 32 kHz stereo AAC, both 1.625 seconds. All frames
and audio decoded; first/middle/last frames were inspected. The tested defaults
now match the executed graph. No system paging settings changed. The normal
native loader remains incompatible; use the [isolated H3 route](docs/H3-WINDOWS.md).

The broader research backlog is still open: Seed Hunter dependencies/execution,
shot-continuation/control comparisons, interactive Krita diffusion, automatic 3D
part/rig experiments and the full accepted character-pack vertical slice. The
completed native exports are scoped engine checks, not art or gameplay acceptance.
[HUMAN_TODO.md](HUMAN_TODO.md) still holds the optional subjective choices.

**149 tests pass**, with one existing Windows symlink skip; the 54-preset catalog
validator and changed JavaScript syntax checks pass. Independent reviews caught
and resolved recovery/provenance defects. Gallery handoffs now retain the source
asset identity and populate Qwen's first reference slot. The browser saved
`Ember chest → Qwen reference` with the correct parent and hashed input metadata;
no extra generation was submitted. Comparison planning also rejects numerically
equivalent values before reserving runs, so `1`, `1.0` and `1e0` cannot consume
duplicate candidates. The branch is pushed as PR #39; this is a scoped
milestone, not completion of every research issue. See the [usable routes, execution
records and issue-by-issue remainder](docs/PRODUCTION-WORKSPACE.md). The completed
worker worktree was removed after preserving its ignored runtime receipts.

## Earlier checkpoints during this implementation pass

The user requested an ambitious implementation pass across merged PRs **#20**
(game-asset planner, reference graphs, atlas/ORA tools) and **#8** (frontier research).
They are now the branch base `f6e046b`; work continues on
`codex/creative-production-workspace` with incremental commits and one writer.
The original Workflow Lab evidence below remains scoped to its recorded runs.

First implemented slice: a persistent Workspace view with collections, search,
media filters, favorites, tags, review notes, multi-select, recoverable Trash/Restore,
image-to-workflow handoffs and ZIP exports containing snapshots, recipes and metadata.
SQLite and immutable hashed media live under the configured shared experiments
directory, outside Git. Original ComfyUI outputs are preserved. Saved setups now
live on the server, with browser-local migration. Read [the workspace guide](docs/WORKSPACE.md).

Startup identity is independent of ComfyUI; the launcher reuses an existing Studio
even when its backend is unavailable. Full node discovery is cached for 120 seconds
with an explicit refresh. Uploads are decoded/verified, capped at 40 megapixels,
and retain original dimensions and SHA-256 metadata.

Verified at this slice: 106 tests pass (one existing Windows symlink availability
skip), catalog validator passes, both JavaScript files parse, and launcher syntax
parses. Actual browser actions created a collection, assigned an existing Anima
render, saved tags/notes, moved it to Trash and restored it. The new store indexed
46 existing outputs; no generation was submitted. Wider browser checks and
independent review are in progress. Review states remain unreviewed unless the
user explicitly changes them; the optional choices in [HUMAN_TODO.md](HUMAN_TODO.md)
remain open.

Outstanding work in the active goal: role-specific Qwen references (#21), bounded
experiments and trusted stage execution (#10/#22), isolated HiDream integration
(#2), H3 loader compatibility (#18/#11), shot/control experiments (#12/#13),
native editing and engine exports (#14–#16/#23–#25), and accurate source/terms
metadata (#9/#26). Research entries are not automatically executable or accepted.
The secondary workspace request has an implemented foundation; it is not a claim
that the broader production goal is complete.

The next increment adds three Qwen Atelier API/visual pairs (52 presets total),
with one/two/three role-specific references, preserved aspect, byte hashes, a
resolved-graph preview, and saved-reference recovery. See
[Reference atelier](docs/REFERENCE-ATELIER.md). All three pass live node/file
validation without submission. Browser upload and preview succeeded with
identity, pose and manga-style references; controlled generation
`c8b752b5-cb25-4438-8c66-f0e5fafcae04` is being observed, not yet accepted.
The saved Anima-to-ESRGAN handoff survived a fresh page and generated successfully
as `60949ec3-2ec2-471f-88cb-73fa78a5491c`, retaining its parent asset.

**Correction to the three Qwen Atelier pairs (2026-09-12, issue #21).** Those graphs
shipped with node 5 as `ImageScale(width=512, height=0)` and node 10 as a `VAEEncode`
of that shrunken primary reference used as the sampler latent, and only slot 1 was
scaled at all. Reference detail was therefore discarded before encoding, and the
canvas followed each reference's aspect instead of being chosen. The graphs now give
every slot its own `ImageScaleToTotalPixels` at 1.0 MP and take the latent from an
explicit `EmptySD3LatentImage(832x1248)`; prompts say "Picture N" because
`TextEncodeQwenImageEditPlus` injects exactly those tokens. All three presets are back
to `verified: false`. Prompt `c8b752b5-cb25-4438-8c66-f0e5fafcae04` stays recorded, but
it is evidence for the superseded geometry only and now lives in the preset's `history`
field. **No generation has been run against the new graphs.**

Godot adapter commit `af4ccb5` adds actual headless import/playback. Its fixed
120/80/120/160 ms QA sequence played in 480.000003 ms with anchor [24,60] and no
anchor error. The existing Ember GLB loaded with 12 nodes, 9 meshes, 3 materials
and `Lantern bob rigAction`. This is scoped engine evidence, not rig, collision,
root-motion or art acceptance. Evidence is retained locally under
`.runtime/godot-adapter-evidence/qa-480ms-godot-4.7.2/`.

The production runner now prepares pinned one-axis comparisons, uses the existing
Studio worker, reserves generation budgets across branches, and persists stage
identities and known prompt IDs. Fault-injection tests cover lost responses,
restart observation without duplicate submission, shared caps and changed plans.
Workspace can prepare timed atlas, flat ORA and Godot exports with native source
ZIPs. Actual engine verification is an explicit export option. Read
[Experiments](docs/EXPERIMENTS.md) and [Native exports](docs/NATIVE-EXPORTS.md).
At this increment, 126 tests pass (one existing skip); browser preflight and Start
created comparison `fbb384c70a5e48b39a9eba6c227374eb`, currently being observed.
Native export UI round-trip remains pending.

The three-reference Qwen run above completed: **1334.646 seconds**, 512×768,
four steps. It produced a manga portrait with the requested extended hand and
compass; design fidelity and subjective acceptance remain open. Only the
three-reference recipe's execution badge was updated. One- and two-reference
variants have schema/preview proof, not fresh inference proof.

## Changed

Workflow Lab expands the Studio to **49 presets, 49 visual ComfyUI workflows and
50 API graphs**. The 20 additions cover manga line art, screentone, cinematic
lighting, Anima Aesthetic 1.1, free Krea 2 retro anime, MiniMax H3, Wan 2.2,
Hunyuan3D 2.1 and TRELLIS.2. Portrait/environment, preview/quality,
reference-image and seed-audition variants expose the relevant controls.

The three UI views are Create, Models & folders, and Workflow lab. Model paths,
dependency inspection, pinned downloads, named setups, exact recipe import,
image comparison, image-to-video/3D handoff, MP4 playback and an interactive GLB
viewer are available. Selection, import and page load never submit a generation.
A separate Generate action queues work serially.

All **22 curated expansion assets** finished installation with matching SHA-256
receipts. The 20 new native graphs pass the running ComfyUI node schemas with no
missing file selections. Weights remain outside Git. The existing H3 diffusion
download is hard-linked into `models/diffusion_models`, avoiding a second 20 GB copy.
Its companion encoder, video/audio VAEs and Turbo LoRA are installed as well.

The desktop shortcut now launches this checkout. Local config points at the
original `C:/Users/jekyt/source/local-asset-studio/experiments` so its 18 existing
jobs and uploads remain available. Source files in that checkout were preserved.
The launcher detects another Studio workspace on its port before reusing it.
Services remain loopback-only: Studio 8191, ComfyUI 8188.

The user chose **free alternatives** to the 1,000-Buzz NIJISIS LoRA; no Buzz was
spent. Krea Turbo FP8 plus the official retro-anime adapter is a different recipe
from the linked Krea Raw INT8 / NIJISIS example. The user confirmed eligible
territory use for H3. Subjective choices remain open in [HUMAN_TODO.md](HUMAN_TODO.md).

## Verified

Runtime: RX 9070 XT 16 GB, 32 GB system RAM, Windows ROCm 7.2.1 / Torch 2.9.1,
ComfyUI 0.35.0 at `40c4fcdf513a4523e39d54a9d391908af8df8171`.
These are single observations at the listed controls, including different amounts
of model loading and caching; they are not comparative speed rankings.

| New route | Observed execution | ComfyUI prompt ID |
|---|---|---|
| Manga Line Art portrait | PNG, 512×768, 20 steps, CFG 5, adapter 0.8; 34.15s | `6e37e90d-ef45-4e07-af31-045b4938fe53` |
| Anima Aesthetic portrait | PNG, 512×768, 24 steps, CFG 4; 20.01s | `6d136e16-132f-4964-a07b-988a2a34b5ac` |
| Free Krea retro-anime portrait | PNG, 512×768, 8 steps, CFG 1; 188.67s | `144048d4-d6ea-4142-87f5-bdf11d87031c` |
| Hunyuan3D Draft | GLB, octree 128, 20 steps; 36.88s | `ba5ce9da-f6e5-4322-8f73-d56980ef61d6` |
| Wan Animate Image | MP4, 512×768, 33 frames at 24fps, 20 steps; 141.77s | `460ed2dd-1a6b-45e1-9374-ac130595517c` |
| TRELLIS automatic cutout | GLB with UVs, base color and metallic/roughness textures; 74.89s | `5f53db1c-574b-4754-94d5-51d5428729a3` |
| TRELLIS transparent reference | Same PBR stages, actual alpha matte, padding 1.1; 83.48s | `79e4362c-8bcb-4695-9222-e48eb6eecee3` |

The seed was 2026091103, except the transparent-reference trial used 2026091104.
The three images were visually inspected. The Hunyuan
GLB has one mesh, 80,924 triangles and no textures; it rendered in the embedded
viewer. Wan's MP4 decodes to 33 frames, reports 1.375s in the browser, and its
media endpoint returned the requested 1,024-byte range with HTTP 206. ComfyUI
automatically fell back to tiled VAE decoding after ordinary decoding ran out of
VRAM. A sampled video frame was inspected; long-shot consistency is not established.

TRELLIS first failed in the native GPU FP64 UV solver. A local two-line
[CPU UV compatibility patch](runtime-patches/README.md) selects ComfyUI's existing
NumPy solve for small charts while retaining GPU segmentation and PBR baking.
The original runtime source is backed up; patch reversal passes `git apply -R --check`.
Both subsequent PBR trials completed, but both invented a large ground plane.
A separate mask/crop probe confirmed correct foreground isolation. The real
transparent starter is now `examples/references/studio-lantern-cutout.png`;
the old RGBA PNG had an opaque alpha channel and is not used as the matte example.

The explicit Blender finishing script trimmed 3.5% from the bottom of the second
mesh and reduced it from 939,564 to **80,335 triangles**. The resulting 9,944,176-byte
GLB retains UVs and both PBR textures and was inspected in the Workflow Lab viewer.
The cut can leave an open base; this is a useful draft, not game-engine acceptance.
Original 24+ MB generated GLBs remain in ComfyUI output. Exact source/output hashes
and finishing settings accompany the small curated export.

Small selected outputs and exact recipes are in
[the curated execution record](experiments/curated/workflow-lab/README.md).
Only the individual new presets that completed have the Executed badge.

Browser interactions inspected an H3 visual workflow (15 nodes, five weights,
no missing dependencies), imported an exact manga recipe, saved/restored a
three-seed setup, attached a generated image through Animate, and submitted the
known video/3D jobs. Reload and inspection did not create extra jobs. Create and
Models views fit a 390px viewport without horizontal overflow. Final browser checks
played the Wan clip through to its end, exercised keyboard orbit on the trimmed
3D preview, and reported no browser warnings or errors.

Twenty-two regression tests and the catalog/payload validator passed before final
closeout. Twenty native expansion graphs passed live node/link/enum validation.
Independent adversarial review found recipe-import drift and unbounded media
buffering; both were fixed and the follow-up review found no remaining blocker.
Recipe imports verify the embedded graph and guard against a changed template
before submission. Media streams in bounded chunks and preserves Range responses.

Earlier evidence remains valid at its original scope: the original 20 simple
presets were exercised, the Lanternkeeper example includes 96 frames and three
animated GLBs, and isolated HiDream O1 FP8 produced 2048×2048 in an eight-step run.
The five anime finishing graphs were schema-checked and CPU detector/upscaler
probes passed; this expansion does not turn them into new art acceptance.

## NOT verified

Hunyuan Detail, new environment variants, screentone/cinematic adapters,
Wan text-to-video and longer shots have not received
separate execution or quality comparisons. Presence and schema validation alone
do not prove GPU compatibility.

MiniMax H3 produced **no video**. Two accepted tiny trials crashed the ComfyUI
process with Windows access violation `0xC0000005` in text-encoder loading:
`c36094f8-04bd-4673-8020-07e3940e4df6` and
`239417ce-136a-49d7-aa44-98950646df85`. The second used a fresh process with
`--disable-mmap`; it still failed. A CPU safetensors-header/tensor-access probe
completed but does not prove full inference compatibility. The flag was reverted,
the failures were reconciled from logs, and neither uncertain job was repeated.
Local `runtime_blocks` disables H3 submission while retaining its visual graphs.
The compatibility follow-up is tracked in
[issue 18](https://github.com/Chris0Jeky/local-asset-studio/issues/18).
Logs: `C:/AI/logs/20260911-154507-error.log` and
`C:/AI/logs/20260911-162226-error.log`.

The exact Seed Hunter 1.6 JSON was recovered through Civitai's public no-credit
endpoint and its SHA-256 matched official metadata. It is saved in
`workflows/community` and ComfyUI's `Studio Workflow Lab/Community` folder.
Static inspection found 154 nodes, 24 missing node classes and three additional
missing weights. Its custom-node code was not installed and the graph was not
executed. Native H3 variants do not establish its continuation, latent-upscale or
interpolation behavior. Provenance and the full dependency report are beside it.

Qwen's 40-step preset, FLUX.2 dev 32B Q4 inference, higher-step/reference-edit
HiDream comparisons, character-LoRA training, faithful animation in-betweens,
Krita integration and game-engine imports remain outside this completed expansion.
The FLUX.2 weights and Mistral encoder are already installed and checksum-verified.
Fresh-machine setup and broad browser coverage are not claimed.

## Residual risk

Heavy model switches can exhaust RAM/VRAM or crash Windows ROCm. H3 is blocked
locally after direct failures; untested settings remain experiments. The curated
installer preserves 20 GiB headroom, verifies before exposing the final filename,
and leaves interrupted partial downloads for an explicit resume.

Successful outputs are drafts: image anatomy, identity consistency, mesh topology,
UVs, materials, rigging and commercial suitability still need review. Anima weight
terms are non-commercial; Krea/H3 and third-party adapters have their own terms.
NoobAI remains hobby-only, and WAI mirror provenance is not creator authentication.

[Workflow Lab guide](docs/WORKFLOW-LAB.md) explains folder placement, the free
alternative, pipeline controls, sources and recovery. The implementation branch is
`codex/studio-workflow-lab`, based on `6bd4e5b`; final Git/CI status is reported with
the handoff. [HUMAN_TODO.md](HUMAN_TODO.md) contains the optional creative choices.


## 18 October 2026: tutorial fixture workspace guards

Recover now creates a missing .runtime parent while refusing an existing fixture. Export checks the read-only served Studio app/protocol/workspace identity against --repo-root before output creation or Git checks, and retains that identity in its recording receipt. Six disposable regression tests pass; the unchanged scripts fail the causal run. The repository validator passes. No recording, generation, native editor, shared service, accepted artwork or retained lab output was changed. Full application tests, independent review and exact-head CI remain separate gates. HUMAN_TODO.md creative, licensing and physical/native acceptance items remain open.
