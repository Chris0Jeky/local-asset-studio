# Operating the studio

For measured look, model/LoRA and pose findings, see the [16 October look lab](looks/LOOK-LAB-2026-10-16.md).

## Local installation

The launcher reuses the installed AMD ComfyUI runtime and weights. It checks whether ComfyUI is running and consults the retained Studio GPU lease before starting an offline backend. A held lease skips ComfyUI but still starts the studio for lease status/release; unreadable or malformed lease state stops the launcher for inspection. Without a live lease it starts ComfyUI if needed, starts the studio, and opens the page. Running it again should open the same service. The studio serves only `127.0.0.1:8191`; it is not a network deployment.

`config/local.json` holds this PC's paths and is ignored by Git. `config/example.json` is a starting template, not an exhaustive list of defaults. Omitted keys use the defaults in `app/server.py` and `app/backends.py`; selected runtime defaults are described below. The current embedded Python/ROCm installation must not be upgraded casually: install experimental dependencies separately and preserve the working runtime.

`primary_reserve_vram` is `0.6` (GiB) by default; `"auto"` measures what other processes hold on the GPU at each launch and reserves that plus 0.7 GiB (`app/gpu_memory.py`). It helps when evicting a text encoder lets the diffusion model fit, and made Krea 2 2.7x slower by forcing a partial load (`docs/RUNTIME-PRECONDITIONS.md` §8). `primary_vram_guard` is true by default: the Studio's primary launch loads `runtime-patches/comfy-extensions/studio_vram_guard` through `--extra-model-paths-config`, so ComfyUI's model evictions count what other processes (dwm, browsers) hold on the GPU. Load decisions are unchanged, so Krea 2 still loads completely. It turns itself off, and says so in `/api/health` (`vram_guard`) and the ComfyUI log, if ComfyUI's `free_memory`/`get_free_memory` source changes (`docs/RUNTIME-PRECONDITIONS.md` §10). Set it false to launch without it. `primary_disable_pinned_memory` is false by default. Set it true only for an explicitly measured primary-runtime experiment; it adds ComfyUI's existing `--disable-pinned-memory` launcher flag and does not alter packages, models or any other backend family. `primary_gpu_resource_cache_size` is true by default: a primary launch (backend switch or recovery relaunch) passes `GPU_RESOURCE_CACHE_SIZE=1` in the ComfyUI child's environment, on a copy of Studio's environment, so the HIP runtime does not retain about 2 GB of freed VRAM after jobs; Studio's own environment is unchanged and isolated backends launch as before. Set it false to launch the primary without that variable.

This PC's `experiments_root` points to the original source checkout's `experiments`
directory, preserving its existing jobs and uploads. Back up that configured path,
not an empty `experiments/runs` in a second checkout. The desktop shortcut launches
this repository; its previous target is preserved in `.runtime`. If another
workspace occupies port 8191, the launcher reports its path. Finish and reconcile
its jobs before stopping the owned process and starting the intended workspace.

`runtime_blocks` in local config maps model families to an observed incompatibility
message. The primary H3 loader remains incompatible, while the isolated
`H3 loader experiment` environment completed a short video using exact-file
read-only mappings. The local opt-in flag permits H3 only in that selected
environment. See [H3 on Windows](H3-WINDOWS.md); file presence alone never proved
runtime compatibility.

The studio submits jobs serially and waits for the ComfyUI queue. Avoid simultaneously pressing Generate in both interfaces. A user can still independently submit work in ComfyUI; the studio is not a global GPU lock. The GPU lease below only pauses Studio-owned ComfyUI for one other local GPU tenant.

### GPU lease: lending the GPU to another local tenant (#805)

An idle ComfyUI keeps about 2-2.6 GiB of dedicated VRAM, enough to push the local Qwen model (local-llm-ops, LM Studio) into WDDM shared memory. Stopping ComfyUI by hand does not hold: with `runtime_auto_recover: true`, runtime recovery starts it again on its next pass, about 40 s later (measured by local-llm-ops on 24 September 2026, its docs/LOADER-STATE.md). The GPU lease is how another local tenant asks the Studio to stop its own idle ComfyUI and keep it stopped for a bounded time.

| Route | Body | Result |
| --- | --- | --- |
| `GET /api/gpu-lease` | none | `200` with `held`, `holder`, `acquired_at`, `renewed_at`, `expires_at` (epoch seconds), `expires_at_utc`, `ttl_seconds`, `remaining_seconds`, `stopped_processes`, `last_release` (`released` or `expired`), `limits` and `relaunch_on_release` (`automatic` when runtime recovery is enabled, otherwise `manual`). `GET /api/backends` carries the same object as `gpu_lease`. |
| `POST /api/gpu-lease` | `{"holder": "local-qwen", "ttl_seconds": 7200}` | `200` with the state plus `granted: true`, `renewed`, `stopped_now` and `ignored_stale_uncertain` (the job ids the stale-uncertain rule below let through; always `[]` on a renewal). The same holder calling again renews the lease with a new TTL counted from now. |
| `POST /api/gpu-lease/release` | `{"holder": "local-qwen"}` | `200` with the state plus `released` (`false` when nothing was held; release is idempotent). |

Rules:

- `holder` is 1-64 characters of `a-z`, `0-9`, `.`, `_`, `-`, starting with a letter or digit. `ttl_seconds` is mandatory and must be a whole number from 60 to 14400 (4 hours), so a crashed holder cannot keep ComfyUI down for longer than that. Unknown fields are refused. Any of these gives `400 invalid_lease_request`.
- A grant needs the same checks a backend switch makes before it stops anything. No backend switch can be running (`409 backend_switch_active`). No Studio job can be queued, submitting, running or uncertain, and no experiment can be active (`409 studio_work_active`; its body also carries `ignored_stale_uncertain`). Every managed endpoint must report an empty `queue_running` and `queue_pending`, with every listener and startup process verified as a Studio-configured launch (`409 backend_not_idle`: the reason names a busy queue, an unknown queue state, or a foreign or ambiguous listener). A preflight refusal stops nothing. Strict queue and process-identity checks finish for every selected listener before the first stop; immediate per-stop rechecks remain. A later external queue change can still refuse after an earlier idle listener was stopped, so always inspect `stopped_processes`. Only verified Studio-owned listeners are stopped. A process that does not exit within 15 s gives `500 stop_unconfirmed` and no lease; check `stopped_processes` in the body before retrying.
- Stale uncertain jobs age out for the lease only (owner decision 25 September 2026, #979). A job still in `uncertain` whose latest recorded activity is at least 24 hours old (`STALE_UNCERTAIN_SECONDS` in `app/gpu_lease.py`, also reported as `limits.stale_uncertain_seconds`) no longer blocks a grant. Activity means the latest finite `created_at`, `started_at`, `finished_at`, pending-submission `marked_at`, or tracking stop/resume `recorded_at`; a put-away acknowledgement does not count. A job with no readable time, or a time in the future, still blocks. A younger uncertain job still blocks, and queued, waiting, submitting and running jobs block at any age. The grant does not change the job: it is not resubmitted, resolved, abandoned or stopped, and it stays resumable. Its prompt IDs still get the in-memory history check: if a running ComfyUI still holds a result for one, the grant refuses with `409 backend_not_idle` and nothing is stopped; resume its observation first. That check needs a known prompt ID: a stale uncertain job whose submission never returned one (`pending_submission` with no `prompt_ids`) has nothing to look up, so a grant can stop a ComfyUI whose in-memory history still holds that result; its recipe and workflow stay in `experiments/runs/<job-id>/`. The granted response and the `granted` line in `.runtime/studio-gpu-lease.log` list the ignored ids in `ignored_stale_uncertain`. Backend switches, job admission and experiments are unchanged: an uncertain job of any age still blocks a switch.
- Only one holder at a time: another holder gets `409 lease_held`, with `holder` and `expires_at`. A release names the holder, and a different name also gets `409 lease_held`.
- While the lease is held, runtime recovery reports `leased` and starts nothing. `POST /api/jobs` and experiment start/resume return `409 gpu_leased`, naming the holder and the expiry, and create nothing. A backend switch returns `409 gpu_leased`. New registered workflow/MCP ticket dispatch is refused before durable dispatch intent or job creation. Both `POST /api/workflow-studio/run` and `POST /api/workflow-studio/document-runs/<request_id>/run` return `409 gpu_leased` with `dispatch_attempted: false`, holder and expiry; there is no new job to find. Keep the original ticket or saved run and its approval hashes, then explicitly retry that same identity after release or expiry. Existing job receipts and orphaned intents remain recoverable during a lease without a second dispatch. A different caller's job that reaches the worker despite the admission guards can still end `not_submitted`; that worker fallback is not the result of a pre-intent ticket refusal.
- On release or expiry the Studio does not launch anything itself. With `runtime_auto_recover: true`, recovery starts the selected backend with its configured arguments on its next pass (poll interval plus startup, about 40 s). Otherwise start it with `Start Studio.cmd` or an explicit backend switch.
- The lease is saved in `.runtime/studio-gpu-lease.json` and its grants, renewals, releases and expiries are appended to `.runtime/studio-gpu-lease.log`. It survives a Studio restart until it expires, so a restarted monitor cannot relaunch ComfyUI under a live holder.
- There is no authentication. The Studio binds only `127.0.0.1:8191`, requires a loopback `Host` (`127.0.0.1:8191` or `localhost:8191`), and requires `Origin: http://127.0.0.1:8191` (or `localhost`) on every POST. A non-browser client sets that header explicitly.
- The desktop launcher reads `.runtime/studio-gpu-lease.json` before either startup and rechecks immediately before invoking the external ComfyUI launcher. It never creates, renews, releases, clamps, or repairs a lease. A malformed, oversized, linked, or unreadable record fails closed; inspect the retained file rather than deleting it to bypass the guard. A valid held lease leaves Studio startup available for status/release.
- Not covered: a ComfyUI started by hand or by another launcher during a lease is not stopped by renewal. Same-holder renewal only updates the deadline. The desktop guard is a read-only observation, not a cross-process reservation: another process can change lease state after the final check. Work outside ComfyUI (native Krita, Blender or Godot jobs, helper probes) is not paused. See [GPU lease failure semantics](GPU-LEASE-FAILURE-SEMANTICS.md).

From Windows PowerShell 5.1, which throws on a 409 (the JSON reason is in the error details):

```powershell
$studio = 'http://127.0.0.1:8191'; $origin = @{ Origin = $studio }
Invoke-RestMethod -Method Post -Uri "$studio/api/gpu-lease" -Headers $origin -ContentType 'application/json' -Body '{"holder":"local-qwen","ttl_seconds":7200}'
Invoke-RestMethod -Uri "$studio/api/gpu-lease"
Invoke-RestMethod -Method Post -Uri "$studio/api/gpu-lease/release" -Headers $origin -ContentType 'application/json' -Body '{"holder":"local-qwen"}'
```

## When something goes wrong

- **Idle model-cache release (on by default):** ComfyUI keeps every model family it loaded in host RAM after the VRAM is freed, so a session that touched Klein 9B, its text encoder, Anima and Klein 4B held 25.8 GB committed on an idle queue (measured 16 September 2026, recorded in `CURRENT_STATE.md`; one `POST /free` brought it to 5.7 GB and freed 15 GB of physical RAM; the earlier note in `RUNTIME-PRECONDITIONS.md` that `/free` "is not reliable on its own" was about commit headroom after a native allocation failure, a different state). The Studio's worker therefore asks ComfyUI to release that cache (`POST /free` with `unload_models` and `free_memory`) once per idle stretch: after `idle_cache_release_minutes` (default 10) without any Studio job, only when ComfyUI's own queue is empty, and never again until the next job. It also checks Windows commit headroom first: `/free` moves the GPU-resident weights into host RAM before it drops them (27.4 to 12.7 GiB of headroom on qwen21, 27 September 2026, #1167), so at or below the same 22 GiB floor as the commit gate's release, or with an unreadable counter, it posts nothing, records why in `cache_release.last_error`, and checks again on the next tick. The next job reloads its models from disk (about 30 s for Klein 9B), which is the price of the freed RAM. `/api/health` reports it under `cache_release` (count, last time, last error, idle seconds, whether a release is pending); set the key to `0` in `config/local.json` to keep the cache resident. Only the primary backend is released; the other backends (8192, 8194, 8196) are not touched. ComfyUI answers `/free` with an empty 200, which the Studio reads as success.
- **Unload before a model change (on by default):** when the next graph no longer uses a model file the previous Studio graph loaded on the same ComfyUI process (a checkpoint, UNet, text encoder, VAE or other model switch; a LoRA change alone re-patches the loaded model and does not count), or when that idle process already has 512 MB or more in WDDM shared memory (not repeated once an unload has failed to clear it, because the cause is then outside ComfyUI), the worker posts `/free` with `unload_models` only, waits up to 30 s for ComfyUI's `torch_vram_total` to fall, and then submits. Without it ComfyUI leaves part of the previous checkpoint on the GPU, because its free-VRAM figure ignores the desktop's ~3 GB, and each new checkpoint spills further into system RAM (0, 3.7 and 6.0 GB on three SDXL jobs in one process, 23 September 2026; `docs/RUNTIME-PRECONDITIONS.md` §8). The node cache stays warm, so the unloaded model reloads from RAM rather than disk. Each run records what happened under `model_evictions` in its `state.json` (reason, dropped models, shared and reserved bytes before and after, outcome; `nothing resident` when PyTorch held 1 GiB or less, and no `/free` is sent); a busy ComfyUI queue or an unreachable ComfyUI is recorded and the prompt is submitted as before. Primary backend only. Set `"unload_models_on_change": false` in `config/local.json` to turn it off.
- **Runtime recovery (opt-in):** set `runtime_auto_recover: true` in local config only if you want Studio to monitor the selected configured backend. It observes the fixed loopback endpoint at a bounded three-second probe deadline and records `.runtime/runtime-recovery.json` plus `.runtime/runtime-recovery.log`. The page refreshes this status with routine health polling; a disabled monitor never presents a saved enabled/startup state, and **Reset recovery** appears only while the enabled breaker is open. It may start that selected profile only after connection refusal, an exact launcher scan finds no retained process, and no fresh Studio work is queued, submitting or running. For blank protected psutil names, the scan asks Windows for that observed PID's process name with a bounded hidden read-only lookup. A resolved non-Python name is excluded; an unresolved name or protected configured-Python identity remains ambiguous and blocks recovery. It never changes backend family, scans or rewires ports, stops a process, clears a queue, or submits/replays a prompt. While a GPU lease is held it reports `leased` and starts nothing. An uncertain job is retained as evidence and does not trigger replay; a truly dead backend can still be started while it is retained. A live-but-unhealthy or foreign/ambiguous listener is preserved and reported for inspection. Startup is retained through its timeout and failed starts open the bounded breaker; use **Reset recovery** after inspection to clear the breaker for the next monitor pass. The monitor autostarts only for the Studio on port 8191 (a preview on another `--port` needs `runtime_recovery_autostart: true`); `create_server` passes the actual bound port into Studio and its subclasses before the monitor is constructed. Recovery reports `other-backend-active` while shared state selects another backend, records any switch still running, or another configured backend is online, has a retained process, or cannot be proven absent. Alternate health probes use the same three-second deadline; a timeout or incomplete response is unknown, never proof of absence. Immediately before launch, recovery rechecks shared state and configured processes under the Studio lock; network probes stay outside that lock (#1584, #1586).
- **A stale shared selection or unresolved switch blocks recovery:** the refusal names the saved selection or switch. For a stopped saved selection, select the intended environment explicitly in **Models & setup**, or restart Studio to follow that selection. A new Studio reconciles a recorded switch only after proving its Studio owner absent; an uncertain runtime launch still requires inspection. A legacy switch has no recorded Studio owner and uses the explicit **Resolve saved switch** action described below. **Reset recovery** resets this recovery owner's retry limit and publication hold: it never changes backend family or clears an unresolved switch.
- **Recovery records and restart holds:** recovery publishes and charges one attempt before calling its launcher. A failed launch or unconfirmed state publication holds further automatic attempts, retaining the latest attempt and any observed PID. After Studio restarts with earlier recovery-attempt evidence, an offline backend also remains held until inspection and a successfully published **Reset recovery**; a fresh successfully published healthy observation clears the hold. Both retain the last attempt as evidence, including the original recorded fields from older records without an attempt identity. Unreadable or invalid saved state is preserved and requires the file-inspection remedy shown in the recovery message. With automatic recovery disabled, **Reset recovery** refuses and preserves saved bytes; the disabled status remains unchanged. Log errors remain diagnostic and do not repeat a launch. See the [recovery publication and inspection contract](revision-commands/716-RUNTIME-RECOVERY-PUBLICATION.md) for exact barriers, retained-state behavior and Windows limitations.
- **Studio worker unavailable:** health reports this separately and generation is refused. Restart Studio; recovery only covers the selected ComfyUI runtime and never starts a second Studio worker.
- **Offline:** use the desktop shortcut again; inspect `.runtime/` and the ComfyUI launcher logs if startup fails.
- **Missing model/reference:** confirm the configured ComfyUI root, model filename and supplied reference. The presets use exact filenames. Model weights are not bundled in Git.
- **Long job:** Qwen and other large models can take minutes. Do not repeatedly submit. The gallery tracks the existing prompt ID.
- **Put away a settled plan (#940):** `POST /api/production/<id>/put-away` with `{"put_away": true}` or `false`, or **Put away** / **Bring back** in the plan's detail in Runs & review. It records `state.put_away = {at, status, revision}` and changes nothing else. `revision` is a fingerprint of the state, excluding the keys a restart or the desk view rewrites (`put_away`, `storage_issue`, `time_budget`, `time_budget_error`); it is compared with the stored state, not the desk's display copy. Status, stages, attempts, reservations, files and review stay as recorded, and nothing is started, stopped or deleted. A queued, running or observing plan is refused. A put-away plan leaves the Overview desk (which counts it) and the in-progress list, and Status: All statuses still lists it, tagged. It counts as put away only while the plan's state is unchanged since it was put away. A later resume, review or failure brings it back on its own, even if the status label ends up the same (interrupted, resumed, interrupted again). The Overview desk counts every put-away plan, whatever its status.
- **One Combine pair on several engines (#1163):** `POST /api/production` with `{"name", "combine_plan": {"base", "engines", "seeds", "answers", "wording"}, "max_seconds"?}` prepares one comparison plan. `base` is the recipe the Combine screen would Generate (preset, controls, continuation claim, lineage, board pictures); `engines` are one to six Combine recipes of the same input kind (pose picture or skeleton) on one backend environment; `seeds` are one to four whole numbers; at most 16 pictures. Every stage's image order, wording and continuation claim is derived on the server from the catalog (`app/combine_plan.py`), not copied from the client: the open recipe keeps its own wording and settings, the others get the answers (`who`, `pose`, `clothes`, `outfit`) written into their own wording unless `wording` carries an edited text for them. Like Generate, the open recipe is refused when its graph changed since the page opened it (#1186). Stages run engine by engine, all seeds of one engine before the next. The plan records a read-only time estimate per engine and in total (`combine.estimate`); without `max_seconds` the time allowance is that estimate's upper range plus a quarter, at least 30 minutes and at most 4 hours. On the Combine screen this is **Run several recipes on this pair** under the engine buttons: tick the recipes, type the seeds, **Prepare plan** (shows the checked total), then **Start plan**; any change after preparing withdraws Start until the plan is prepared again. A Combine plan has no **Branch this study** in Runs & review. Preparing submits and reserves nothing; Start is a separate press, and an uncertain stage stops the plan without a resubmission, as for every comparison.
- **Uncertain submission:** if the POST response was lost, inspect ComfyUI history before trying again. The job record deliberately prevents an automatic duplicate.
- **Cancel a Create job (#1138):** `POST /api/jobs/<id>/cancel` with `{}` answers `202` with the job. It never resubmits, and it targets only this job's own prompt ID. The job gets the terminal status `cancelled`, and its `cancellation` record keeps who asked, when, the job status at the time, every action sent with its reply, and what `/queue` and `/history` showed.
  - **Queued, not started:** the job is removed from the Studio queue at once ("Not started: cancelled by you"). Nothing was sent to ComfyUI.
  - **Everything else:** the request is recorded in `experiments/runs/<id>/cancel-request.json`, and the single worker acts on it at its next checkpoint (about 2 s).
    - Waiting for a busy queue, or before the next batch member: nothing more is submitted.
    - Waiting in ComfyUI's queue: `POST /queue {"delete": [prompt_id]}`. It counts as cancelled only when a later `/queue` read no longer lists the prompt and a `/history` read after that has no entry for it.
    - Running: `POST /interrupt {"prompt_id": ...}` is sent only when `/queue` lists exactly this prompt as running. ComfyUI 0.35.0, the version installed for the primary and HiDream backends, also checks that ID itself before interrupting. The outcome comes only from `/history`: `execution_interrupted` means `cancelled`, and success means the job stays `completed` with the cancel marked `too_late`.
  - **Refused:** when the queue cannot be read, when ComfyUI does not list the prompt, or when more than one prompt is running, the cancel is `refused` with the reason and nothing is sent to that prompt. The owner can ask again. A refused cancel still stops a batch at the next boundary, because not submitting needs nothing from ComfyUI: the job ends `cancelled` with the refusal kept in `cancellation.refusal`. When a delete was already sent but its read-back was lost, the next pass does not refuse: `/history` decides, as it does after any delete.
  - **Unresolved:** a lost reply or a lost observation leaves the job `uncertain` and the cancel `unresolved`, and the existing Resume observation and Stop tracking rules apply. On restart, an open cancellation request has three outcomes: a never-submitted job becomes `cancelled`; a job that already settled keeps its terminal status and the cancellation becomes `too_late`; a still-live or uncertain job gets an `unresolved` cancellation. An already-resolved record for the same request is left unchanged. A later Resume observation that sees a definitive outcome settles an `unresolved` cancel as `cancelled` or `too_late`, keeping the earlier note in `unresolved_note`.
  - **Batches:** finished outputs stay recorded and indexed, and the remaining members are not submitted.
  - **Not cancellable here:** comparison stages (stop the comparison instead), native exports, mixed batches with an unknown submission, and jobs that are already settled. Each case carries `cancel_blocked_reason`.
  - A cancelled job cannot be resumed. Reopen its recipe as a new draft instead.
- **After a Qwen-to-SDXL crash:** wait for/inspect the queue, then restart ComfyUI with the existing controls under `C:\AI`. Never kill another application's process or clear an unknown job to make a test pass.
- **Bad art:** execution success only means the graph completed. Compare the result to the brief; use the scorecard and refine one variable.

### Shared backend switch ownership and explicit resolution (#1586)

Each new switch records its Studio owner's PID, process creation time and a unique manager instance ID
under `operation.owner` version 1. The backend child's PID remains separate. All `BackendManager` writes,
including reservation, progress, completion, failure, startup reconciliation and explicit resolution, use
the permanent `.runtime/backend-state.json.lock` file and an OS-held lock. Before replacing the state file,
the writer compares the complete observed record and file identity again. A stale writer cannot publish
over another cooperating writer's progress. A lost publication acknowledgement is preserved as uncertainty,
without replaying the write or launching a worker. Ordinary conflicts before reservation can be retried
explicitly against the current record after the other operation finishes.

State loading performs no runtime start, stop, queue request or generation. It only reads the state and
observes process identity before a bounded, serialized reconciliation:

| Saved switch evidence | Result |
| --- | --- |
| Recorded Studio owner is still live | Keep the running record and refuse replacement, including an inspection acknowledgement from another Studio. |
| Fresh process lookup proves the owner absent; phase is `checking` or `stopping` | Publish `interrupted`, preserving the active selection and original operation evidence. Later recovery still has to pass its usual runtime, queue and work checks. |
| Owner is absent; phase is `launch-intent`, `launched` or unknown | Publish `interrupted` with `inspection_required: true`. Recovery and another switch remain blocked until explicit inspection. |
| Legacy running record has no `owner` field | Preserve it unchanged. Offer explicit resolution after the operator closes other Studios and inspects runtimes and startup logs. |
| Owner metadata is malformed or unsupported, access is denied, PID creation time differs, or this Studio cannot establish its own process identity | Treat ownership as unknown. Preserve the record; no automatic reconciliation or acknowledgement of a recorded foreign owner is allowed. |
| Existing state file is malformed, unreadable, changing, linked, oversized or has no valid selection | Keep the error visible and block admission. An absent file alone means first run. |

Age never proves that a switch was abandoned. A reused PID or changed creation time remains unknown;
the code does not guess that the old owner exited. Without the process-observation dependency (`psutil`),
read-only imports remain available, but owner identity is unknown and a switch cannot be reserved.
`launch-intent` is flushed before process creation,
so a crash between creating a runtime and recording its PID cannot be mistaken for a prelaunch interruption.
Reconciliation preserves the target, original times, process identities, stopped-process records and logs,
and records when and why it reconciled the operation.

**Explicit resolution:** open **Models & setup**. Where offered, **Resolve saved switch** requires both
acknowledgements: every other Studio using the project is closed, and the runtimes and saved startup logs
were inspected. A poll does not acknowledge anything. If the record changes, both checks reset; review the
current operation again. The action records those acknowledgements against the exact observed file digest
and preserves the old evidence. It does not start or stop a runtime or submit a job. Resolving a legacy,
failed or interrupted switch keeps this Studio's selected environment. Resolving this exact Studio's
uncertain completed switch restores its already-saved selected environment as described below.
**Runtime recovery, if already enabled, can resume on its next pass after resolution** and may start
the currently selected backend only if all its normal checks pass. To choose an environment other than
the saved completed target, use the separate environment switch action.

The same resolution is available for this exact Studio manager's uncertain publication once its switch
worker is inactive. If a completion, failure or resolution landed but its acknowledgement was lost, this exception
requires the exact attempted file digest retained privately by that manager. Resolution preserves the
recorded `completed`, `failed` or `interrupted` outcome, original message, times and saved selection, and adds
the inspection receipt. Normal terminal records and ordinary observation errors do not enable this exception.
A lost completion acknowledgement can leave this Studio's in-memory selection behind the saved selection.
For that exact-owned completed record, resolution first verifies that the saved active environment is a
known profile matching the completed target. If restoring it changes the local selection, finish or
reconcile queued, running, reference and production work, then resolve again. The existing local-work check
and routing update share the job-admission lock. Studio prepares the model-library object before publishing
the receipt and applies the saved selection only after confirmation, before clearing the uncertainty hold.
The next job therefore captures the restored runtime URL and model root. A preparation error or unconfirmed
publication leaves the previous routing intact; observe the record again before an explicit retry.
Ordinary switch completion uses the same prepare-before-publication ordering. This restoration changes
only local routing and catalogue selection; it performs no runtime lifecycle action. A restart after
inspection also follows the saved selection.
Resolution is refused while that worker is active. A new manager has a different instance ID,
even in the same PID, so it cannot use that local-worker exception for another manager's record. A live or
unverified recorded foreign owner is never overridden by the checkboxes. Unknown owner formats or unreadable
state have no resolution button; retain the record and logs for inspection instead of editing away a gate.

For a same-origin API client, `GET /api/backends` exposes the authoritative `shared_state.blocker`,
`shared_state.resolvable` and `shared_state.sha256`. `POST /api/backends/resolve-switch` accepts an object
with that exact `expected_sha256`, `acknowledge_studios_closed: true` and
`acknowledge_runtimes_inspected: true`. Both acknowledgements must be JSON booleans. A changed record or
ineligible owner is refused without overwriting it. An uncertain reply must be observed through a new GET;
the client must not replay the acknowledgement automatically. If state publication remains unconfirmed
and no resolution is offered, inspect the saved record and logs before restarting Studio.

**Deployment boundary:** close older Studio instances once their work is idle, then update and restart
every Studio that writes this project's state. Mixed-version concurrent writers are unsupported: older
processes do not honor the lock or owner fields. Never delete the lock file to force progress; process exit
releases its OS-held ownership. This protocol serializes switch-state publication between cooperating
Studios; it is not a cross-process lease covering every recovery launch, generation worker or external
launcher. The existing GPU lease and runtime checks still apply. All validation for this change uses fake
backends, inert lock contenders and browser fixtures; no installed runtime or model was exercised.

## Backup and source control

This private repository stores code, recipes, guides, manifests and curated small samples. Models, Python environments, caches, live jobs, logs, ZIPs and input uploads stay out of Git. Back up `experiments/runs/`, ComfyUI `input/` and `output/`, and local config separately if you need every run. Small `.blend`/`.glb` examples are included; keep future very large scenes outside Git or in explicitly configured large-file storage.

**Local-only example media.** Most of `examples/` is committed, but the pictures in four folders are not: `examples/nsfw-lab/` and `examples/civitai-intake/` hold the 21 September 2026 adult-lab contact JPEGs, `examples/combine-research/` holds combine research sheets built on fan pictures, and `examples/local-only/` holds committed pictures later found to contain nude or near-nude renders (both local-only since 23 September 2026); the owner decided those pictures stay on this PC rather than going to GitHub. `.gitignore` refuses `*.jpg`, `*.jpeg`, `*.png`, `*.webp` and the generated `index.html` in all four folders (the list is `LOCAL_MEDIA` in `scripts/validate-repo.py` and `FOLDERS` in `scripts/lab-media.py`); the tracked record is `examples/<folder>/MANIFEST.json`, one entry per picture with its id, file name, sha256, byte count, pixel size, and, where known, job id, prompt id, source PNG under the ComfyUI output folder, and the one-line inspection note. The Studio still shows them, because `/api/examples/<path>` is served from disk and does not care what Git tracks. Use `python scripts/lab-media.py verify` to check every listed picture is present and unchanged, `restore` to rebuild missing ones from their job PNGs (Pillow at quality 85 with `optimize`, which reproduces the recorded sha256 byte for byte) or from a git ref with `--from-ref` (the only path for an entry with no `source_png`: every `combine-research` picture and part of `local-only`, whose manifest `restore` field gives the exact command), and `index` to write a gitignored `index.html` contact sheet you can open straight in a browser. `scripts/validate-repo.py` fails if an `/api/examples/` reference has no manifest entry or if an image binary is ever tracked in any of them; it deliberately does not require the files to be present, so CI and a fresh clone stay green with no pictures at all.

The migration copied the original artifacts; it did not move or delete them. `docs/migration-manifest.json` records original copies. Files modified for portability after copying naturally have newer hashes. Old absolute paths in `docs/research/` are historical evidence; current instructions start in this directory.

## Add another preset

Dedicated character and background presets may author `review_set: "character"` or `review_set: "background"`
in the catalog. Combine keeps its transfer checks; absent or unknown values use the plain Create checks.
Create card counts summarize owner answers from pictures on the loaded Library page, excluding Trash.

1. Save a working API graph in `workflows/api/` and its visual counterpart in `workflows/comfyui/`.
2. Add a catalog entry mapping controls to `[node-id, input-name]`. Use `bindings_extra` when one visible control must update multiple inputs, such as FLUX scheduler dimensions.
3. Set `verified` false until a real generation succeeds. Add an honest commercial note and useful defaults.
4. Run `python scripts/validate-repo.py` and the tests. The server rereads `presets/catalog.json` on every request, so reloading the page shows the new preset; no restart is needed.
5. Try one image, inspect it, and record the outcome in `experiments/curated/`.

Do not change one checkpoint dropdown to a different architecture and assume compatibility. SDXL checkpoints, FLUX, Qwen, ControlNets and LoRAs require matching graphs.

`scripts/build-expansion.py` regenerates the 20 Workflow Lab graphs from the native
node schema and the two source graphs in `workflows/sources`. It resets the new
presets' execution badges conservatively. Reconcile changed graphs with curated
recipes before recording fresh execution evidence. Validate installed native nodes
without submitting work with `python scripts/validate-live.py`.

Portable result recipes now contain the actual submitted graphs. Import rejects
older recipes without an embedded workflow and recipes that differ from the
current preset. Preserve the original JSON; use its controls deliberately in a
new setup or open the embedded graph in ComfyUI. Reference images and weights are
separate dependencies and must also be present on the destination machine.

## Batch generation and finishing

```console
python scripts/run-batch.py --graph workflows/api/realvis-api.json --out experiments/runs/manual-product-test --count 3 --seed 4200
python scripts/run-batch.py --graph workflows/api/realvis-api.json --out experiments/runs/manual-product-test --count 3 --seed 4200
```

The second command resumes/skips completed work; changing inputs requires a new output directory. This CLI records ComfyUI output descriptors but does not populate the studio gallery. It currently targets port 8188. Keep CLI and studio batches separate.

Asset finishing uses the existing Pillow/rembg environment, configured as `asset_python`. Run `scripts/assets.py --help` with that interpreter for slicing, atlas, GIF, WebP, compositing and background removal. Those operations are not all exposed in the first studio UI.

## Installing another model

The readiness panel and health response now share [exact-path model requirements](MODEL-REQUIREMENTS.md),
including declared inpaint heads/patches. Unknown folders are reported rather than guessed. Install
appears only when the existing installer explicitly supports that pin and the selected backend root;
pin-only or unsourced dependencies explain the manual/source-review path instead. File presence is
not a content-hash, model-compatibility or creative-acceptance claim.

A model may also live on another drive. ComfyUI reads the folders listed in `extra_model_paths.yaml` beside its `main.py`, and
the Studio looks there too (`app/extra_model_paths.py`): the file counts as present, Models & setup shows its full path, and the
Studio never installs, copies or deletes there. The main folder's copy wins. A list that cannot be read is named on the page.

`scripts/model_shelf.py` keeps the models in use on the fast drive and the rest on such a folder, with one copy of each:

```console
python scripts/model_shelf.py setup --shelf D:/ComfyUI-shelf
python scripts/model_shelf.py list
python scripts/model_shelf.py park checkpoints/a.safetensors
python scripts/model_shelf.py bring checkpoints/a.safetensors
python scripts/model_shelf.py doubles
```

- `setup` adds the shelf to `extra_model_paths.yaml` and keeps the old file beside it. ComfyUI reads that list only when it starts.
- `park` and `bring` copy, compare SHA-256, then remove the source. The fast copy stays while a running ComfyUI does not read the
  shelf yet: restart ComfyUI and run `park` again.
- A parked model still works in the main ComfyUI and the Studio; it only loads more slowly. Files that the H3, Qwen-Image 2.1 or MOSS
  backend opens directly are refused, and so are folder kinds a custom node adds, such as `ultralytics`. MOSS reads its own folder list: before you use it, `bring` back any style LoRA of its preset.
- Two different files under one name are never touched, in any folder ComfyUI reads.
- `list` finds last use in the workflows saved in ComfyUI's pictures, films and 3D files. A model another program loads leaves no
  trace there, so check before you park it.

Three standard-library scripts put a weight into the configured ComfyUI folders. None starts ComfyUI or the
studio. The HF/Civitai acquisition scripts download named resources, retain failed `.part` transfers, and
append their receipts to `.runtime/downloads/receipts.json`. Browser intake instead creates an independent
copy and a per-operation journal under `.runtime/downloads/intake/`, preserving its original. It shares the
pinned installer's exclusive lease and no-clobber publication; the other acquisition scripts are not made
lease-aware here, so do not run competing writers. See [intake and recovery](MODEL-INTAKE.md).

```console
python scripts/fetch-hf.py --repo Comfy-Org/Krea-2 --path loras/krea2_darkbrush.safetensors --dry-run
python scripts/fetch-hf.py --repo ilkerzgi/fal-Krea-2-Style-LoRAs --path comfy/dark-fantasy-film.safetensors --name fal-krea2-dark-fantasy-film.safetensors
python scripts/civitai-fetch.py --version-id 3211621 --dry-run
python scripts/intake-downloads.py --dry-run
```

- **`fetch-hf.py`** asks the repository tree API for the file's LFS oid and byte count first, then streams the
  download while hashing it. A mismatch preserves the `.part` file and installs nothing. If the tree advertises
  no oid, the metadata-only `--dry-run` still reports that fact, but a real download is refused unless the operator
  explicitly passes `--allow-unverified`; a refused transfer remains as `.part` and is not installed.
- **`civitai-fetch.py`** resolves the filename and SHA-256 from `https://civitai.com/api/v1/model-versions/<id>`.
  The metadata is public, so `--dry-run` works with no credentials; the download endpoint is not. The API token
  is read **only** from the `CIVITAI_API_TOKEN` environment variable — never from the command line, never from
  `config/local.json`, never printed, and never forwarded when civitai redirects the download to its CDN host.
  A 401, a 403 (including region blocks) and a 429 each produce a specific message; nothing is installed. A version
  with no advertised SHA-256 is likewise refused unless the operator explicitly passes `--allow-unverified`;
  metadata-only `--dry-run` remains available without that opt-in.
  Pass `--resume` only when the named `.part` file already exists. The script verifies a complete partial
  against the pinned size and SHA-256 and publishes it with a receipt without requesting another body; a
  missing or corrupted partial is refused and retained. An incomplete partial resumes only after strict
  HTTP range and identity-encoding checks.
- **`intake-downloads.py`** inspects `.safetensors` files already sitting in `~/Downloads` (or `--from <dir>`).
  LoRA key/training-metadata hints take precedence, followed by checkpoint, VAE and text-encoder signatures.
  The supported diffusion-backbone hint requires all three key groups: `blocks.*`, `img_in.*` and
  `final_layer.*`, optionally under `diffusion_model.` or `model.diffusion_model.`. Unrecognised or incomplete
  signatures produce **SKIP / Unknown model role**, preserving the candidate before hashing, copying or writing
  a receipt; a familiar filename is not evidence. Mixed batches still process recognised candidates.
  `--dest-folder` explicitly selects a folder for the **whole batch** and bypasses header inspection; use an
  isolated directory of reviewed candidates, preferably with `--dry-run` first. The CLI and receipt label
  `folder_basis` as `header-hint` or `operator-selected`, neither of which proves model identity, lineage or
  compatibility. Browser receipts retain `verified: false`, `expected_sha256: null` and
  `runtime_compatible: null`; record actual provenance separately. Recognised candidates are **copied, not
  moved**, with source identity rechecks and staged byte verification before publication. Browser originals
  remain in place; full copy space plus the existing 20 GiB reserve is required. Per-operation receipts retain
  interrupted evidence. See [the publication contract and recovery steps](MODEL-INTAKE.md), extending the
  earlier [role-classification checkpoint](reconciliation/2026-09-13-oldest-open-issues.md).

After an install, restart ComfyUI (or refresh its model lists) so the new file appears in the node dropdowns,
then add the pinned entry to `models/library.json` and run `python scripts/validate-repo.py`. The entry needs a
lowercase-kebab id, the relative `.safetensors` path, byte count, 64-hex SHA-256 and a huggingface or civitai
URL. Licence and territory facts belong in `models/README.md` next to the pin: record them, never infer them.

## ComfyUI Manager and the Civitai node pack (installed 12 September 2026)

- **Manager.** ComfyUI 0.35 ships the Manager as the `comfyui_manager` pip package (`manager_requirements.txt`
  pins 4.2.2) and only loads it with `--enable-manager`. The owner's launcher `C:/AI/Start-ComfyUI.ps1` now
  passes that flag; the package was installed into the embedded Python with the additions listed in
  [runtime-patches/README.md](../runtime-patches/README.md). Proof it is alive: `GET /v2/manager/version`
  on port 8188 answers `V4.2.2`; the Manager button appears in the ComfyUI sidebar.
- **Civitai node pack.** `custom_nodes/civitai-comfy-nodes` is a plain `git clone` of
  github.com/civitai/civitai-comfy-nodes (its `requirements.txt` needs `requests` and `python-socketio[client]`).
  It reads the API key from the `CIVITAI_API_TOKEN` environment variable first (then `~/.civitai/...`, then a
  browser sign-in), so no key is typed into the panel. The Studio never touches these nodes; they exist for
  the owner's own browsing, cloud generation and model downloads inside ComfyUI.
- **The token lives in the user environment.** `CIVITAI_API_TOKEN` is set at Windows user scope
  (`setx`), so every new process started from Explorer or a fresh shell inherits it, including
  `Start Studio.cmd` and the ComfyUI launcher. `scripts/civitai-fetch.py` reads the same variable. A shell
  that was open before the value was set does not see it until reopened. Rotate it at
  `civitai.com/user/account`; never write it into `config/local.json`, the repository, or a command line.
- **Undo.** Remove `--enable-manager` from the launcher and delete the `custom_nodes/civitai-comfy-nodes`
  folder; the added pip packages are inert without them.
