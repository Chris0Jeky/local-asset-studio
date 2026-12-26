"""Local-only Asset Studio.  Run: python app/server.py --repo-root PATH"""
from __future__ import annotations

import argparse
import copy
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
import hashlib
from http.client import HTTPException
import io
import json
import math
import mimetypes
import os
import random
import re
import shutil
import socket
import sqlite3
import sys
import tempfile
import threading
import time
import uuid
import zipfile
from decimal import Decimal, InvalidOperation
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from queue import Empty, Queue
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, quote, unquote, urlencode, urlparse
from urllib.request import Request, urlopen

# The portable Python includes ComfyUI's own `app` package in its search path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model_library import ModelLibrary
from workspace import AssetWorkspace, WorkspaceError, clean_run_label, digest_file, prompt_excerpt
from references import compile_references, image_record
from production import Production, fingerprint
import mixed_batch
from backends import BackendManager
import backend_state
import host_memory
import gpu_memory
import wan_capacity
from runtime_recovery import RuntimeRecovery
from gpu_lease import GpuLease, GpuLeaseError
from large_job_prep_common import PreparationError
from studio_workflow.http_body import drain_for_reset
import prompting
import build_info
import recipe_provenance
import submission_evidence
import job_cancel
import observation_state
import recipe_drift
import file_replace
import asset_thumbs
import job_resources
import continuation
import pose_guide
import sheet_figures
import tiles
import parallax
import part_edit
import extra_model_paths
import region_repair
import looks
import review_media
import characters
import run_migration
import krita_edit
import creation_privacy as privacy_scope
from studio_prompt.http_extension import extend_handler as extend_prompt_handler
from i2v_diagnostics import artifact_path as i2v_artifact_path
from i2v_diagnostics import build_report as build_i2v_report
from i2v_diagnostics import centered_crop_plan, image_metadata, locate_source

HOST, PORT = "127.0.0.1", 8191

def extend_handler(base):
    return privacy_scope.extend_handler(extend_prompt_handler(base))
IMAGE_TYPES = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp"}
MEDIA_OUTPUT_NODES = continuation.OUTPUTS | {"PreviewImage", "SaveAudio"}
CONTROL_KEYS = ("positive", "negative", "width", "height", "seed", "steps", "cfg", "denoise", "lora", "reference", "last_reference", "frames", "fps", "style_weight", "pose_strength", "ref_guidance", "depth_cut", "sampler", "scheduler", "lora_name", "lora2", "lora2_name", "lora3", "lora3_name", "lora4", "lora4_name", "lora5", "lora5_name", "lora6", "lora6_name")
METADATA_CONTROL_KEYS = ("mode",)
LORA_SLOTS = ("lora", "lora2", "lora3", "lora4", "lora5", "lora6")
PRE_SUBMIT_QUEUE_WAIT_SECONDS = 60     # yield the single worker; never submit into an unobserved/busy queue
HISTORY_OBSERVATION_SECONDS = 4 * 3600  # ceiling while ComfyUI still lists the prompt; Stop tracking ends observation sooner
HISTORY_QUEUE_CHECK_EVERY = 5            # empty history polls (2 s apart) between /queue liveness reads
HISTORY_UNLISTED_STRIKES = 3             # consecutive unlisted queue reads before the prompt is declared gone
HISTORY_READ_STRIKES = 3                 # consecutive failed /history reads before observation ends uncertain (#1113); only reads are retried
HISTORY_SLOW_STRIKES = 20                # the same limit when every one of those reads timed out: ComfyUI is there but busy, so wait about 7 minutes
TERMINAL_RECEIPTS = ("completed", "failed", "cancelled")  # receipt statuses Resume reconciles from the record, never re-reads
MAX_JOB_RECORD_BYTES = 8 * 1024**2       # per state/workflow file; recovery never reads an unbounded run record
MAX_JOB_RECORD_DEPTH = 100              # reject recursive payloads before normalization can rewrite any evidence
_RECORD_ERRORS = (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError, OverflowError)
_THREAD_START = threading.Thread.start  # a stubbed Thread.start (tests) leaves pool workers unstarted, so the loader then runs inline
HISTORY_READ_BACKOFF_SECONDS = 2         # wait after the n-th consecutive failed read: n times this (2 s, then 4 s)
HISTORY_READ_ERRORS_KEPT = 20            # failed reads recorded per submission; history_read_error_count keeps the total
GPU_SAMPLE_EVERY = 5                    # empty history polls between merges of the sampler thread's GPU memory peaks (app/gpu_memory.py)
GPU_SAMPLE_SECONDS = 0.5                 # sampler thread cadence: a VAE decode's overflow into shared memory lasts about 3 s
GPU_SETTLE_SECONDS = 3                   # after a prompt that spilled, how long shared memory may take to drain before it counts as lingering
EVICT_WAIT_SECONDS = 30                  # ceiling for ComfyUI to act on /free before the next prompt is posted anyway
MODEL_FILE_SUFFIXES = (".safetensors", ".gguf", ".pt", ".pth", ".onnx", ".ckpt", ".sft", ".bin")
HOST_COMMIT_MINIMUM = 32 * 1024**3
HOST_COMMIT_WINDOWS = 16                 # per-job bound on host-commit telemetry windows (4 batch members plus resumed observations)
COMMIT_RELEASE_SAMPLE_SECONDS = 0.5      # commit re-read cadence while ComfyUI releases its cache
COMMIT_RELEASE_MAX_SECONDS = 300
# A release first moves the GPU-resident weights into host RAM: qwen21's /free took headroom from 27.4 to 12.7 GiB (14.7 GiB used)
# before it settled at 46.2 GiB (27 Sep 2026, experiments/curated/perf-20260927). Budget the whole 16 GiB card for that transient,
# since at most the VRAM-resident weights can move, and keep a margin above it: this host dies near 97 % commit (about 2.9 GiB
# left of its 95.7 GiB limit). At or below the floor the release is skipped, so its lowest point stays above the margin.
COMMIT_RELEASE_TRANSIENT_BYTES = 16 * 1024**3
COMMIT_RELEASE_MARGIN_BYTES = 6 * 1024**3
COMMIT_RELEASE_FLOOR_BYTES = COMMIT_RELEASE_TRANSIENT_BYTES + COMMIT_RELEASE_MARGIN_BYTES
COMMIT_RELEASE_FLOOR_NOTE = f'a release first moves GPU weights into RAM and needs more than {COMMIT_RELEASE_FLOOR_BYTES // 1024**3} GiB of headroom to do it safely'

def commit_release_blocked(available):
    """The one floor rule for every /free the Studio sends on its own (gate, idle and pre-submit release); an unknown reading blocks."""
    return not isinstance(available, int) or isinstance(available, bool) or available <= COMMIT_RELEASE_FLOOR_BYTES
LORA_NAME_KEYS = tuple(k + "_name" for k in LORA_SLOTS)
# Plain numeric controls and their accepted range; app/looks.py keeps the same table for saved looks (parity test).
NUMBER_RANGES = (("seed", 0, 2**63-1, True), ("steps", 1, 150, True), ("cfg", 0, 30, False), ("denoise", 0, 1, False), ("style_weight", 0, 2, False), ("pose_strength", 0, 2, False), ("ref_guidance", 0, 10, False), ("depth_cut", 0, 100, True))

def _post_failure_detail(exc):
    code = getattr(exc, 'code', None); reason = getattr(exc, 'reason', None) or exc
    return (f'HTTP {code}' if isinstance(code, int) else type(reason).__name__ + ': ' + str(reason))[:200]

class StudioError(ValueError):
    code = None

    def __init__(self, message, *, code=None, **details):
        super().__init__(message)
        if code is not None:
            self.code = code
        self.details = details

    def response(self):
        body = {"error": str(self)}
        if getattr(self, "code", None):
            body["code"] = self.code
            body.update(self.details)
        return body

class UploadStorageError(StudioError):
    status = 503

class StaleWildcardsError(StudioError):
    status = 409

class QueueWaitUnavailable(StudioError): pass

class HostCommitShortfall(StudioError):
    """The commit gate measured too little headroom (never raised for an unknown reading); ``details['reading']`` is that reading."""

def combo_options(descriptor):
    """Both ComfyUI combo encodings: legacy [[...], {}] and V3 ['COMBO', {options}]."""
    if not isinstance(descriptor, list) or not descriptor: return []
    if isinstance(descriptor[0], list): return [v for v in descriptor[0] if isinstance(v, str)]
    if descriptor[0] == "COMBO" and len(descriptor) > 1 and isinstance(descriptor[1], dict):
        return [v for v in (descriptor[1].get("options") or []) if isinstance(v, str)]
    return []

def is_off(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and float(value) == 0

def read_json(path: Path, fallback=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return fallback

def inside(root: Path, candidate: Path) -> Path:
    candidate = candidate.resolve()
    if root != candidate and root not in candidate.parents: raise StudioError("Path escapes the repository")
    return candidate

def number(value, name, lo, hi, integer=False):
    if isinstance(value, bool): raise StudioError(f"{name} must be a number")
    try: raw = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError): raise StudioError(f"{name} must be a number")
    if not raw.is_finite() or (integer and raw != raw.to_integral_value()): raise StudioError(f"{name} must be a finite {'integer' if integer else 'number'}")
    # int(1.9) silently truncates, and float accepts nan/inf.  Neither makes a
    # safe workflow value.
    if raw < lo or raw > hi: raise StudioError(f"{name} must be between {lo} and {hi}")
    result = int(raw) if integer else float(raw)
    return result

def editor_note(raw):
    """#1837: the percent-decoded X-Editor-Note header; bytes that are not UTF-8 are refused, never replaced."""
    try: return unquote(raw,errors='strict')
    except UnicodeDecodeError as exc: raise StudioError('Send the editor note as plain UTF-8 text') from exc


def run_label(value):
    """An optional caller label for a run (#939): None, or trimmed printable text of 1-80 characters."""
    try: return clean_run_label(value)
    except ValueError as error: raise StudioError(str(error)) from None

JOBS_VIEW_MAX_AGE = 30.0   # seconds a cached /api/jobs answer may serve, so a job mutation that bumps nothing still heals (#1767)

_JOBS_REV_GUARD = threading.Lock()

def _bumping(name):
    method = getattr(dict, name)
    def wrapper(self, *args, **kwargs):
        try: return method(self, *args, **kwargs)
        finally: self.bump()
    wrapper.__name__ = name; return wrapper

def _bump_jobs(owner):
    getattr(getattr(owner, 'jobs', None), 'bump', bool)()   # any Studio-like owner (tests borrow Studio methods onto fakes); a plain dict needs nothing (#1767)

class JobsView(dict):
    """`Studio.jobs`: every insert or removal bumps `rev`, the key of the cached GET /api/jobs answer (#1767). In-place edits of a job
    bump through Studio._save or Studio.bump_jobs_view."""
    rev = 0
    def bump(self):
        with _JOBS_REV_GUARD: self.rev += 1   # one module lock, so a deep copy of the dict (tests do) never meets a lock
    __setitem__ = _bumping('__setitem__'); __delitem__ = _bumping('__delitem__'); __ior__ = _bumping('__ior__'); pop = _bumping('pop')
    popitem = _bumping('popitem'); clear = _bumping('clear'); update = _bumping('update'); setdefault = _bumping('setdefault')

class Studio:
    def __init__(self, repo_root: Path, port=None):
        self.root = repo_root.resolve(); self.port = PORT if port is None else port   # RuntimeRecovery autostarts only on the default port (#1584)
        self.catalog_path = inside(self.root, self.root / "presets/catalog.json")
        self.config = read_json(self.root / "config/local.json", {}) or {}
        self.experiments = Path(self.config.get("experiments_root", self.root / "experiments")).resolve()
        self.runs = self.experiments / "runs"; self.runs.mkdir(parents=True, exist_ok=True)
        self.private_runs = self._private_directory('runs'); self.private_runs.mkdir(parents=True, exist_ok=True)
        self.comfy_url = str(self.config.get("comfy_url", "http://127.0.0.1:8188")).rstrip("/")
        self.comfy_root = Path(self.config.get("comfy_root", "C:/AI/ComfyUI_windows_portable/ComfyUI")).resolve()
        self.library = ModelLibrary(self.root, self.comfy_root)
        self.assets = AssetWorkspace(self.experiments)
        self._schema_lock = threading.Lock()
        self._schema = None; self._schema_at = 0
        self._options = None; self._options_at = 0
        self._host_commit = None; self._host_commit_at = 0
        self.build = build_info.build_info(self.root)   # read once at start; /api/health shows it so a console can spot a Studio running old code
        self._gpu_memory = None; self._gpu_memory_at = 0
        self.jobs = JobsView(); self._jobs_views = {}; self.queue = Queue(); self.lock = threading.RLock(); self.worker_failure = None; self._worker_busy = False
        self._loaded_operator_dispositions = {}  # Readable terminal state still needs an explicit publication acknowledgment.
        self.cancel_requests = {}   # job id -> open owner cancel request; the worker that owns the job resolves it (app/job_cancel.py)
        # ComfyUI keeps every model family it loaded in host RAM after the VRAM is freed (measured 16 Sep 2026: 25.8 GB committed on an
        # idle queue; one POST /free brought it to 5.7 GB). After this many idle minutes the worker asks it to release that cache once.
        self.config_warnings = []
        raw_minutes = self.config.get("idle_cache_release_minutes", 10)
        self.idle_release_minutes = self._config_number("idle_cache_release_minutes", raw_minutes, default=10.0)   # 0 or a negative value switches it off
        self._last_activity = time.monotonic(); self._released_since_activity = False; self.cache_release = {"count": 0, "last_at": None, "last_error": None}
        # ComfyUI keeps part of the previous checkpoint on the GPU when the next one loads, because its free-VRAM figure ignores what the
        # desktop holds; three SDXL checkpoints in one process spilled 0, 3.7 and 6.0 GB into shared memory (23 Sep 2026). Unload first.
        self.evict_on_model_change = self.config.get("unload_models_on_change", True) is not False
        # A Qwen-Image 2.1 job leaves its 7B model and 9.35 GB encoder in host commit, so the next heavy job read 26.5 GiB of headroom
        # and was refused (27 Sep 2026) until someone posted /free by hand. Opt-in: before refusing a measured shortfall, free the job's
        # own idle backend and re-measure for up to this many seconds; only a fresh reading that passes the unchanged gate admits.
        raw_release = self.config.get("commit_gate_release_seconds", 0)
        self.history_read_backoff_seconds = HISTORY_READ_BACKOFF_SECONDS   # per instance so a scripted ComfyUI double need not wait
        self.commit_release_seconds = self._config_number("commit_gate_release_seconds", raw_release, default=0.0, maximum=float(COMMIT_RELEASE_MAX_SECONDS))
        self._resident = None   # {'url', 'pid', 'models'} of the last graph this Studio posted
        self._spill_unload_ineffective = None   # PID whose last spill-triggered unload left the spill in place (an outside cause)
        self._fingerprint_lock = threading.Lock()
        # #1678: finish or undo an interrupted Regular->Private move before any run folder is read, so no reader sees half of one.
        self.migrating = set(); self.migration_recovery = run_migration.recover(self)
        self._load_jobs()
        # One query for the restart loop; a missing or differently classified output still goes through register(). A busy database
        # falls back to the per-output path rather than aborting startup (#1770 review).
        try: known = self.assets.registered_ids()
        except (OSError, sqlite3.Error): known = None
        for job in self.jobs.values():
            # Failed or still-publishing native AV/voice attempts retain their
            # recipe and exact prior asset set for inspection; only completed
            # publication may be indexed on restart. Legacy jobs without a
            # publication marker keep the historical recovery path.
            if job.get("operation") in ("native.av-preview.v1","native.voice-baseline.v1","native.procedural-asset.v1") and "publication_status" in job and job["publication_status"] != "published": continue
            self.index_outputs(job, advise=False, known=known)  # Restart re-registers known outputs only; the empty-picture decode is never backfilled.
        self.parallax_finisher = parallax.Finisher(self)
        self.production = Production(self)
        self.backends = BackendManager(self)
        self.backends.activate(self.backends.active)
        # Before the worker and the recovery monitor start: both consult a lease that may have survived a Studio restart.
        self.gpu_lease = GpuLease(self)
        from studio_prompt.reference_jobs import ReferenceJobs
        self.reference_jobs = ReferenceJobs(self)
        from studio_prompt.projects import PromptProjects
        self.prompt_projects = PromptProjects(self.assets)
        self.resource_observations = job_resources.from_config(self)
        self.worker = threading.Thread(target=self._work, daemon=True, name="asset-studio-worker"); self.worker.start()
        self.runtime_recovery = RuntimeRecovery(self)

    def catalog(self):
        data = read_json(self.catalog_path)
        if not isinstance(data, dict) or not isinstance(data.get("presets"), list): raise StudioError("Invalid presets/catalog.json")
        # Expose the workflow's authored values as editable defaults.  This keeps
        # the catalog compact while never inventing a prompt in the browser.
        result = copy.deepcopy(data)
        loras = self.options().get("loras") or []
        for preset in result["presets"]:
            preset["runtime_block"] = self.config.get("runtime_blocks", {}).get(preset.get("family"))
            if preset.get('family')=='MiniMax H3' and self.config.get('enable_h3_loader_experiment') and getattr(getattr(self,'backends',None),'active',None)=='h3':preset['runtime_block']=None
            backend = preset.get('backend_id', 'primary')
            if hasattr(self, 'backends') and backend != self.backends.active:
                preset['runtime_block'] = 'Switch to ' + self.backends.profiles[backend]['name'] + ' to use this recipe.'
            try:
                graph, template_path = self.graph_for(preset); defaults = {}
                for key in CONTROL_KEYS:
                    binding = preset.get(key)
                    if binding: defaults[key] = graph[str(binding[0])]["inputs"].get(str(binding[1]), "")
                preset["defaults"] = defaults; preset["model"] = looks.model_of(graph)
                capacity = wan_capacity.projection(preset, graph)
                if capacity is not None: preset["wan_decode_capacity"] = capacity
                preset["continuation_capability"] = dict(continuation.capability(preset, graph), template_sha256=hashlib.sha256(template_path.read_bytes()).hexdigest())
                authored = {v for node in graph.values() for field, v in (node.get("inputs") or {}).items() if field == "lora_name" and isinstance(v, str)}
            except (StudioError, KeyError, TypeError, IndexError, AttributeError):
                preset["defaults"] = {}; authored = set()
            # The installed inventory is the allow-list the browser gets; when
            # ComfyUI is offline it is unknown, never "everything is missing".
            preset["missing_loras"] = sorted(name for name in authored if name not in loras) if loras else []
            for key in LORA_NAME_KEYS:
                if preset.get(key) or (preset.get("bindings_extra") or {}).get(key): preset.setdefault("choices", {})[key] = list(loras)
        result["wildcards"] = self.wildcards()
        return result

    def wildcards(self):
        """Insertable __name__ lists from presets/wildcards; count is the live option count."""
        return [{"name": name, "count": len(prompting.options(self.root, name))} for name in prompting.names(self.root)]

    def options(self, refresh=False, discover=False):
        """Installed LoRA files and sampler/scheduler names from the node schema.

        Only the endpoint discovers; every internal caller reads the schema
        already cached by health polling, so binding a control never adds a
        ComfyUI round trip.  Unknown inventory is empty, never "all missing".
        """
        cached = getattr(self, "_options", None)
        if not refresh and cached is not None and time.monotonic() - getattr(self, "_options_at", 0) < 120: return copy.deepcopy(cached)
        info = None
        if discover:
            try: info = self.node_info(refresh)
            except (URLError, TimeoutError, OSError, ValueError): info = None
        else: info = getattr(self, "_schema", None)
        def field(class_type, name):
            node = info.get(class_type) if isinstance(info, dict) else None
            if not isinstance(node, dict): return []
            groups = (node.get("input", {}).get("required", {}) or {}) | (node.get("input", {}).get("optional", {}) or {})
            return combo_options(groups.get(name))
        result = {"loras": field("LoraLoaderModelOnly", "lora_name") or field("LoraLoader", "lora_name"),
                  "samplers": field("KSampler", "sampler_name"), "schedulers": field("KSampler", "scheduler"),
                  "source": "comfyui" if isinstance(info, dict) else "unavailable"}
        # Never memoise "unknown": a later schema discovery must fill it in.
        if isinstance(info, dict): self._options = result; self._options_at = time.monotonic()
        return copy.deepcopy(result)

    def knowledge(self):
        """The settings knowledge base, verbatim.  Absent file is not an error."""
        path = self.root / "presets/settings-kb.json"
        if not path.is_file(): return {"available": False, "version": 0, "families": {}, "loras": {}, "sha256": None}
        data = read_json(path)
        if not isinstance(data, dict): raise StudioError("Invalid presets/settings-kb.json")
        result = dict(data, available=True, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        intel = self.root / "presets/nsfw-intel.json"
        if intel.is_file():
            extra = read_json(intel)
            if not isinstance(extra, dict): raise StudioError("Invalid presets/nsfw-intel.json")
            result["nsfw_lab"] = extra
        return result

    def recipes(self):
        """Authored recipes annotated against the installed LoRA inventory."""
        path = self.root / "presets/recipes.json"
        data = read_json(path) if path.is_file() else None
        if path.is_file() and (not isinstance(data, dict) or not isinstance(data.get("recipes"), list)): raise StudioError("Invalid presets/recipes.json")
        inventory = self.options(); installed = inventory.get("loras") or []
        entries = []
        for recipe in (data or {}).get("recipes", []):
            if not isinstance(recipe, dict): continue
            names = [v for key, v in (recipe.get("controls") or {}).items() if key in LORA_NAME_KEYS and isinstance(v, str)]
            missing = sorted({name for name in names if name not in installed}) if installed else []
            entries.append(dict(recipe, available=(not missing) if installed else None, missing=missing))
        return {"version": (data or {}).get("version", 1), "available": path.is_file(), "source": inventory.get("source"), "recipes": entries}

    def preset(self, preset_id):
        for p in self.catalog()["presets"]:
            if p.get("id") == preset_id: return p
        raise StudioError("Unknown preset")

    def graph_for(self, preset):
        graph = inside(self.root, self.root / str(preset.get("graph", "")))
        if graph.suffix != ".json" or not graph.is_file(): raise StudioError("Workflow graph is unavailable")
        data = read_json(graph)
        if not isinstance(data, dict): raise StudioError("Workflow graph is invalid")
        return data, graph

    def _bind(self, graph, binding, value):
        if not binding: return
        try: node, field = str(binding[0]), str(binding[1]); graph[node]["inputs"][field] = value
        except (IndexError, KeyError, TypeError): raise StudioError("Preset has an invalid workflow binding")

    def _bind_control(self, graph, preset, key, value):
        """Apply the primary binding plus catalogued companion bindings.

        The catalog is deliberately the allow-list: fixed scaler/export fields can
        never be changed merely because they happen to have the same field name.
        """
        self._bind(graph, preset.get(key), value)
        extras = (preset.get("bindings_extra") or {}).get(key, [])
        if not isinstance(extras, list): raise StudioError("Preset has invalid companion bindings")
        for binding in extras: self._bind(graph, binding, value)

    def _validate_rgba_mask_reference(self, preset, upload):
        """Require the alpha source that a `requires_rgba_mask` graph actually uses.

        Every such preset drives its noise mask and final composite from the core
        `LoadImage` MASK output, which is 1 - alpha, directly or through a grow and
        feather: a fully opaque upload is still an empty mask and would repaint
        nothing, and nothing here pads or crops.
        """
        from PIL import Image, UnidentifiedImageError
        who = preset.get("name") or preset.get("id") or "This recipe"
        try:
            with Image.open(upload) as decoded:
                if decoded.format != "PNG" or decoded.mode != "RGBA": raise StudioError(who + " requires a real RGBA PNG upload")
                width, height = decoded.size
                if width % 8 or height % 8: raise StudioError(who + " requires width and height divisible by 8; no padding or cropping is applied")
                if decoded.getchannel("A").getextrema()[0] == 255: raise StudioError(who + " requires a transparent repair region in the alpha channel")
        except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError) as exc:
            raise StudioError(who + " requires a valid RGBA PNG upload") from exc

    @staticmethod
    def _i2v_mode(preset, name):
        modes = preset.get("i2v_modes") or []
        for mode in modes:
            if isinstance(mode, dict) and mode.get("id") == name:
                return mode
        raise StudioError("Unsupported I2V mode")

    def _validate_i2v_mode_source(self, preset, mode, graph, controls, staged=True):
        """Fail closed when a mode promises one exact reference image."""
        required = (mode or {}).get("required_reference")
        if required is None:
            return
        if not isinstance(required, dict) or not re.fullmatch(r"[0-9a-f]{64}", str(required.get("sha256", ""))):
            raise StudioError("I2V mode has an invalid required reference declaration")
        who = mode.get("name") or mode.get("id") or "This I2V mode"
        label = required.get("label") if isinstance(required.get("label"), str) else "declared canonical source"
        name = controls.get("reference")
        if not name:
            raise StudioError(f"{who} requires the {label} upload; the authored example cannot be queued")
        binding = preset.get("reference")
        try:
            bound = graph[str(binding[0])]["inputs"][str(binding[1])]
        except (KeyError, TypeError, IndexError):
            raise StudioError("Preset has an invalid canonical source binding")
        if bound != name:
            raise StudioError(f"{who} did not bind the selected source")
        expected = required["sha256"]
        uploads = self.experiments / "uploads"
        upload = inside(uploads.resolve(), uploads / name)
        comfy_input = inside((self.comfy_root / "input").resolve(), self.comfy_root / "input" / name)
        # A read-only preview stages nothing, so only the upload can be checked; execution checks the staged copy too.
        for source in ((upload, comfy_input) if staged else (upload,)):
            if not source.is_file() or hashlib.sha256(source.read_bytes()).hexdigest() != expected:
                raise StudioError(f"{who} requires the {label}; the selected source does not match")

    def _prepare_i2v(self, preset, graph, controls):
        """Resolve source orientation before dimension bindings are applied.

        Wan's node has an explicit center-crop contract.  The Studio therefore
        chooses the opposite orientation for a known authored resolution pair,
        while retaining an explicit warning for any remaining aspect mismatch.
        """
        if not preset.get("source_orientation") or not controls.get("reference"):
            return
        source = locate_source(self, controls.get("reference"))
        source_path = source.get("path")
        preparation = {"policy": preset.get("source_orientation"), "source": source}
        if not source_path:
            preparation["warning"] = "Source dimensions unavailable; orientation was not changed."
            preset["_prepared_source"] = preparation
            return
        try:
            metadata = image_metadata(Path(source_path))
            preparation["source"].update(metadata)
            width_value = controls.get("width")
            height_value = controls.get("height")
            if width_value is None and preset.get("width"):
                width_value = graph[str(preset["width"][0])]["inputs"][str(preset["width"][1])]
            if height_value is None and preset.get("height"):
                height_value = graph[str(preset["height"][0])]["inputs"][str(preset["height"][1])]
            target_width = number(width_value, "width", preset.get("dimension_limits", [64, 1536])[0], preset.get("dimension_limits", [64, 1536])[1], True)
            target_height = number(height_value, "height", preset.get("dimension_limits", [64, 1536])[0], preset.get("dimension_limits", [64, 1536])[1], True)
        except (StudioError, KeyError, TypeError, IndexError, OSError, ValueError) as exc:
            preparation["warning"] = "Source-aware orientation could not be resolved: " + str(exc)[:200]
            preset["_prepared_source"] = preparation
            return
        source_orientation = metadata["orientation"]
        target_orientation = "square" if target_width == target_height else "landscape" if target_width > target_height else "portrait"
        swapped = False
        pairs = {tuple(pair) for pair in preset.get("orientation_pairs", []) if isinstance(pair, list) and len(pair) == 2}
        if source_orientation in {"portrait", "landscape"} and target_orientation in {"portrait", "landscape"} and source_orientation != target_orientation and (target_width, target_height) in pairs:
            controls["width"], controls["height"] = target_height, target_width
            target_width, target_height = target_height, target_width
            target_orientation = "landscape" if target_width > target_height else "portrait"
            swapped = True
        plan = centered_crop_plan(metadata["width"], metadata["height"], target_width, target_height)
        preparation.update({
            "source_orientation": source_orientation,
            "requested_dimensions_before_orientation": [number(width_value, "width", 1, 16384, True), number(height_value, "height", 1, 16384, True)],
            "dimensions_after_orientation": [target_width, target_height],
            "orientation_action": "swapped to match source" if swapped else "preserved requested orientation",
            "target_orientation": target_orientation,
            "preprocessing": plan,
        })
        if plan["crop"] != "none":
            preparation["warning"] = "Wan22ImageToVideoLatent will center-crop the source before bilinear resampling; no letterbox is used."
        preset["_prepared_source"] = preparation

    def _lora_file(self, key, name):
        """An adapter filename from a request: a bare .safetensors name, and an installed one while the inventory is known."""
        if not isinstance(name, str) or not name or len(name) > 200 or name != Path(name).name or "/" in name or "\\" in name or ".." in name or not name.endswith(".safetensors"):
            raise StudioError(f"{key} must be an installed .safetensors filename")
        # ComfyUI rejects an uninstalled combo value with HTTP 400 even at strength 0, so refuse it here while the inventory is known.
        installed = self.options().get("loras")
        if installed and name not in installed: raise StudioError("Unknown LoRA file: " + name)
        return name

    def prepare(self, payload, *, _defer_host_commit_preflight=False, _stage_reference_inputs=True):
        if hasattr(self,'backends') and self.backends.busy:
            raise StudioError('A backend switch is running. Wait for it to finish.')
        self.require_worker()
        if not isinstance(payload, dict): raise StudioError("JSON object required")
        classification = privacy_scope.normalize(payload.get('privacy','regular'))
        if classification == 'private' and any(payload.get(key) is not None for key in ('tile','parallax','part_edit','project_id')):
            raise StudioError('This project workflow does not yet support private creations. Use an ordinary image recipe.')
        preset = self.preset(payload.get("preset_id")); graph, graph_path = self.graph_for(preset)
        if classification == 'private' and preset.get('modality','image') != 'image':
            raise StudioError('Private creation currently supports image recipes. This workflow has not been qualified for private storage.')
        if preset.get("runtime_block"): raise StudioError(preset["runtime_block"])
        expected = payload.get("expected_template_sha256")
        if expected and expected != hashlib.sha256(graph_path.read_bytes()).hexdigest():
            raise StudioError("The preset changed since this recipe was imported. Re-import it or deliberately select the current preset.")
        controls = payload.get("controls", {})
        if not isinstance(controls, dict): raise StudioError("controls must be an object")
        controls = dict(controls)
        supported = {k for k in CONTROL_KEYS if preset.get(k) or (preset.get("bindings_extra") or {}).get(k)} | set(preset.get("metadata_controls", []))
        unknown = set(controls) - supported
        if unknown: raise StudioError("Unsupported controls: " + ", ".join(sorted(unknown)))
        mode = None
        if "mode" in controls:
            mode = self._i2v_mode(preset, controls["mode"])
            for key, value in (mode.get("controls") or {}).items():
                if key not in controls:
                    controls[key] = value
        self._prepare_i2v(preset, graph, controls)
        for key in ("positive", "negative"):
            if key in controls:
                if not isinstance(controls[key], str) or len(controls[key]) > 8000: raise StudioError(f"{key} must be text up to 8000 characters")
                self._bind_control(graph, preset, key, controls[key])
        # A recipe whose wording carries bracketed fills refuses to run with one left in place on every route, not only a
        # continuation: the authored example would otherwise be submitted literally from the plain Create route (#367).
        authored = graph.get(str(preset["positive"][0]), {}).get("inputs", {}).get(str(preset["positive"][1])) if preset.get("positive") else None
        left = continuation.unfilled(preset, controls.get("positive", authored))
        if left: raise StudioError("Fill in the wording: replace %s before running." % " and ".join("“%s”" % item for item in left))
        for key in LORA_SLOTS:
            if key not in controls: continue
            binding = preset.get(key) or ((preset.get("bindings_extra") or {}).get(key) or [None])[0]
            try: existing = graph[str(binding[0])]["inputs"].get(str(binding[1]))
            except (KeyError, TypeError, IndexError): raise StudioError("Preset has an invalid workflow binding")
            # `lora` stays polymorphic: older presets bind it to a filename input, which takes the filename checks below;
            # every other binding (a strength, or an input the graph leaves unset) is a 0-2 number, never raw text.
            self._bind_control(graph, preset, key, self._lora_file(key, controls[key]) if isinstance(existing, str) else number(controls[key], key, 0, 2))
        for key in LORA_NAME_KEYS:
            if key in controls: self._bind_control(graph, preset, key, self._lora_file(key, controls[key]))
        for key, lo, hi, integer in NUMBER_RANGES:
            if key in controls: self._bind_control(graph, preset, key, number(controls[key], key, lo, hi, integer))
        for key, lo, hi in (("frames", 5, 365), ("fps", 1, 60)):
            if key in controls:
                value = number(controls[key], key, lo, hi, True)
                grid = preset.get("frame_grid", 1)
                offset = preset.get("frame_offset", 0)
                if key == "frames" and (value - offset) % grid:
                    raise StudioError(f"frames must follow {grid}k + {offset}; use the suggested durations")
                self._bind_control(graph, preset, key, value)
        for key in ("sampler", "scheduler"):
            if key in controls:
                if controls[key] not in preset.get("choices", {}).get(key, []): raise StudioError(f"Unsupported {key}")
                self._bind_control(graph, preset, key, controls[key])
        dims = {}
        for key in ("width", "height"):
            if key in controls:
                limits = preset.get('dimension_limits', [64, 1536])
                dims[key] = number(controls[key], key, limits[0], limits[1], True)
                multiple = preset.get("dimension_multiple", 8)
                if dims[key] % multiple: raise StudioError(f"{key} must be a multiple of {multiple}")
                self._bind_control(graph, preset, key, dims[key])
        for key in ("reference", "last_reference"):
            if key not in controls: continue
            name = controls[key]
            if not isinstance(name, str) or name != Path(name).name or not re.fullmatch(r"[0-9a-f]{32}_[A-Za-z0-9._-]+\.(?:png|jpg|webp)", name): raise StudioError("Reference upload is invalid")
            upload = self._upload_path(name,classification,allow_regular=True)
            if not upload.is_file(): raise StudioError("Reference upload is unavailable")
            if preset.get("requires_rgba_mask") and key == "reference": self._validate_rgba_mask_reference(preset, upload)
            self._bind_control(graph, preset, key, upload.name)
        if preset.get("requires_rgba_mask") and "reference" not in controls:
            raise StudioError((preset.get("name") or preset.get("id") or "This recipe") + " requires a real RGBA PNG upload; the authored example cannot be queued")
        # A recipe that transforms a picture (a board with a picture to keep, or a declared restyle/combine) needs that
        # picture on every route: the plain Create route would otherwise submit the authored example picture literally.
        source_key = "last_reference" if preset.get("last_reference") else "reference" if preset.get("reference") else None
        if source_key and payload.get("continuation") is None and (preset.get("reference_board") and preset.get("last_reference") or preset.get("continuation_operation")) and source_key not in controls:
            label = preset.get(source_key + "_label") or ("Picture to keep (image 1)" if source_key == "last_reference" else "the picture")
            raise StudioError((preset.get("name") or preset.get("id") or "This recipe") + " needs your picture on " + label + "; the authored example picture cannot be queued")
        if preset.get("max_pixels"):
            try: actual = {key: graph[str(preset[key][0])]["inputs"][str(preset[key][1])] for key in ("width", "height")}
            except (KeyError, TypeError, IndexError): raise StudioError("Preset has an invalid workflow binding")
            if actual["width"] * actual["height"] > preset["max_pixels"]: raise StudioError("Resolution exceeds this workflow's pixel budget")
        if preset.get('resolution_choices'):
            try: actual = [graph[str(preset[k][0])]['inputs'][str(preset[k][1])] for k in ('width', 'height')]
            except (KeyError, TypeError, IndexError): raise StudioError("Preset has an invalid workflow binding")
            if actual not in preset['resolution_choices']: raise StudioError('Choose an authored resolution pair from this recipe')
        if preset.get("reference_slots"):
            preset["_prepared_references"] = compile_references(preset, graph, payload.get("references"), self.experiments / "uploads",
                resolve_upload=lambda name:self._upload_path(name,classification,allow_regular=True))
        elif payload.get("references"):
            raise StudioError("This recipe has no role-assigned reference slots; choose a Qwen Atelier recipe")
        batch = number(payload.get("batch_count", 1), "batch_count", 1, 4, True)
        # Batch member i runs at seed+i (_batch_graph): refuse here, not after earlier members were already submitted.
        seeds = ([preset["seed"]] if preset.get("seed") else []) + preset.get("bindings_extra", {}).get("seed", [])
        if batch > 1 and seeds:
            try: base = graph[str(seeds[0][0])]["inputs"][str(seeds[0][1])]
            except (KeyError, TypeError, IndexError): base = None
            if type(base) is int and base + batch - 1 > 2**63 - 1: raise StudioError("seed plus batch count exceeds supported range; lower the seed or the batch count")
        self.prune_disabled_loras(graph)
        continuation.validate(self, payload, preset, graph)
        tiles.validate(self, payload, preset, graph, batch)
        parallax.validate(self, payload, preset, graph, batch)
        part_edit.validate(self, payload, preset, graph, batch)
        if _stage_reference_inputs: self.ensure_reference_inputs(graph,classification)
        if classification == 'private':
            for node in graph.values():
                if node.get('class_type') == 'SaveImage': node.setdefault('inputs',{})['filename_prefix']='local-asset-studio/private'
        self._validate_i2v_mode_source(preset, mode, graph, controls, staged=_stage_reference_inputs)
        wan_capacity.enforce(graph)
        if not _defer_host_commit_preflight:
            self.host_commit_preflight(preset, graph)
        return preset, graph, graph_path, controls, batch

    def prepare_for_large_job_preparation(self, payload):
        """Bind the exact workflow/profile for measured preparation without the host-commit gate.

        Internal to large-job preparation only: every graph/control/model check in
        ``prepare`` still runs. Real submission (``_create_job``/pre-submit) and
        production preflight keep calling ``prepare``/``host_commit_preflight`` with
        enforcement on. Never exposed as a request field.
        """
        try:
            return self.prepare(payload, _defer_host_commit_preflight=True)
        except StudioError as exc:
            raise PreparationError(str(exc) or type(exc).__name__) from exc

    def gpu_memory_reading(self, refresh=False):
        """The active ComfyUI process's dedicated and shared GPU memory (app/gpu_memory.py); never raises."""
        if refresh or self._gpu_memory is None or time.monotonic() - self._gpu_memory_at > 5:
            pid = None
            try:
                backends = getattr(self, 'backends', None)
                process = backends.process(backends.profiles[backends.active]) if backends else None
                pid = process.pid if process else None
            except (ValueError, KeyError, AttributeError, OSError): pid = None
            self._gpu_memory = gpu_memory.spill(pid); self._gpu_memory_at = time.monotonic()
        return dict(self._gpu_memory)

    def _sample_gpu_memory(self, job, submission, sampler=None):
        """Keep the peak shared (WDDM-paged) GPU memory seen while a prompt runs; spilling makes every step page weights.

        `sampler` (gpu_memory.Sampler) carries what its thread saw since the last call; only this thread writes the job."""
        try: reading = self.gpu_memory_reading(refresh=True)
        except Exception: reading = {}
        batch = sampler.take() if sampler is not None else None
        if reading.get('shared_bytes') is None and not batch: return
        peak = submission.setdefault('gpu_memory', {'peak_shared_bytes': 0, 'peak_dedicated_bytes': 0, 'samples': 0, 'spilled': False})
        if reading.get('shared_bytes') is not None:
            peak['samples'] += 1; peak['peak_shared_bytes'] = max(peak['peak_shared_bytes'], reading['shared_bytes'])
            peak['peak_dedicated_bytes'] = max(peak['peak_dedicated_bytes'], reading['dedicated_bytes'] or 0)
        if batch:
            peak['samples'] += batch['samples']; peak['peak_dedicated_bytes'] = max(peak['peak_dedicated_bytes'], batch['peak_dedicated_bytes'])
            if batch['peak_shared_bytes'] > peak['peak_shared_bytes']:
                peak['peak_shared_bytes'] = batch['peak_shared_bytes']
                if batch.get('holders'): peak['top_holders'] = batch['holders']
        if peak['peak_shared_bytes'] >= gpu_memory.SPILL_BYTES and not peak['spilled']:
            peak['spilled'] = True; job['gpu_spill'] = True

    def vram_guard_status(self):
        """Whether the running primary ComfyUI loaded the Studio VRAM guard, from the report it writes at start. Never raises."""
        try: report = json.loads((self.root / '.runtime/vram-guard.json').read_text(encoding='utf-8'))
        except (OSError, ValueError): report = None
        if not isinstance(report, dict): return {'installed': None, 'reason': 'No report: ComfyUI was started without the guard or before it existed'}
        try: pid = self.gpu_memory_reading().get('pid')
        except Exception: pid = None
        if pid is not None and report.get('pid') != pid: return {'installed': None, 'reason': 'The report belongs to an earlier ComfyUI process; this one was started without the guard'}
        return {'installed': report.get('installed') is True, 'reason': report.get('reason'), 'pid': report.get('pid')}

    def _start_gpu_sampler(self):
        """A gpu_memory.Sampler on the active ComfyUI process, or None when its PID is unknown. Never raises."""
        try:
            pid = self.gpu_memory_reading(refresh=True).get('pid')
            return gpu_memory.Sampler(pid, GPU_SAMPLE_SECONDS).start() if pid is not None and sys.platform == 'win32' else None
        except Exception: return None

    def _settle_gpu_memory(self, submission):
        """After a prompt that spilled: did shared memory drain (an overflow while it ran) or linger (the next prompt pages too)?"""
        peak = submission.get('gpu_memory') or {}
        if not peak.get('spilled'): return
        deadline = time.monotonic() + GPU_SETTLE_SECONDS; shared = None
        while True:
            try: shared = self.gpu_memory_reading(refresh=True).get('shared_bytes')
            except Exception: shared = None
            if shared is None or shared < gpu_memory.SPILL_BYTES or time.monotonic() >= deadline: break
            time.sleep(0.25)
        peak['settled_shared_bytes'] = shared; peak['lingering'] = shared is not None and shared >= gpu_memory.SPILL_BYTES

    @staticmethod
    def spill_message(job):
        """The completion message for a job whose prompts spilled, naming the largest other GPU holder when it is known."""
        peaks = [s.get('gpu_memory') or {} for s in job.get('submissions', [])]
        worst = max(peaks, key=lambda p: p.get('peak_shared_bytes', 0), default={})
        holders = worst.get('top_holders') or []; others = ''
        label = lambda row: 'dwm.exe (the Windows desktop)' if (row.get('name') or '').lower() == 'dwm.exe' else row.get('name') or 'PID ' + str(row.get('pid'))
        # A holder the adapter-level figure rules out (plausible: False, #983) is a counter anomaly, never named as a user.
        credible = [row for row in holders if row.get('plausible') is not False]
        if credible:
            others = f" The largest other GPU user was {label(credible[0])} with {credible[0].get('dedicated_bytes', 0) / 2**30:.1f} GB."
        elif holders:
            others = (f" The largest other GPU user is unknown: Windows reported an impossible {holders[0].get('dedicated_bytes', 0) / 2**30:.1f} GB"
                      f" for {label(holders[0])}, more than the whole card reported in use.")
        gib = worst.get('peak_shared_bytes', 0) / 2**30
        if any(p.get('lingering') for p in peaks):
            left = max((p.get('settled_shared_bytes') or 0) for p in peaks) / 2**30
            return (f"Complete, but slowly: GPU memory spilled {gib:.1f} GB into system RAM and {left:.1f} GB was still there after the job, "
                    f"so the next job will page too.{others} The Studio unloads ComfyUI's models before the next job; if the spill stays, "
                    "close GPU-heavy apps or restart ComfyUI.")
        return f"Complete. GPU memory overflowed {gib:.1f} GB into system RAM while it ran, which slows the steps it touches; it drained afterwards.{others}"

    @staticmethod
    def graph_model_files(graph, skip_loras=False):
        """Model filenames an API graph loads (string inputs with a model suffix); links and numbers are ignored.

        `skip_loras` leaves out LoRA loader nodes: a LoRA change re-patches the resident model in place and needs no unload."""
        return frozenset(v.replace("\\", "/") for node in (graph or {}).values() if isinstance(node, dict)
                         and not (skip_loras and 'lora' in str(node.get("class_type", "")).lower())
                         for v in (node.get("inputs") or {}).values() if isinstance(v, str) and v.lower().endswith(MODEL_FILE_SUFFIXES))

    def _evict_before_submit(self, job, graph, index):
        """Unload ComfyUI's resident models before a graph that would leave them half-loaded, or when the idle process already spills.

        Returns the evidence dict it appended to the job, or None when nothing was needed. Never raises: an eviction that cannot
        happen leaves the submission exactly as it was before this step existed."""
        url = (job.get('comfy_url') or self.comfy_url).rstrip('/'); models = self.graph_model_files(graph, skip_loras=True)
        backends = getattr(self, 'backends', None)
        if not self.evict_on_model_change or url != self.comfy_url or (backends is not None and getattr(backends, 'active', 'primary') != 'primary'): return None
        try: reading = self.gpu_memory_reading(refresh=True)
        except Exception: reading = {}
        pid, last = reading.get('pid'), self._resident
        dropped = sorted(last['models'] - models) if last and last['url'] == url and last['pid'] == pid and models else []
        spilling = bool(reading.get('spilled'))
        self._resident = {'url': url, 'pid': pid, 'models': models}
        if dropped or not spilling: self._spill_unload_ineffective = None
        # An unload that already left this process spilling says the cause is outside ComfyUI; repeating it only costs reloads.
        if not dropped and (not spilling or self._spill_unload_ineffective == pid): return None
        record = {'index': index, 'reason': 'model change' if dropped else 'spill', 'dropped_models': dropped[:8], 'shared_before': reading.get('shared_bytes'),
                  'dedicated_before': reading.get('dedicated_bytes'), 'requested_at': time.time()}
        def torch_reserved():
            stats = self._request("/system_stats", timeout=5)
            devices = stats.get("devices") if isinstance(stats, dict) else None
            first = devices[0] if isinstance(devices, list) and devices and isinstance(devices[0], dict) else {}
            value = first.get("torch_vram_total"); return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None
        try:
            queue = self._request("/queue", timeout=5)
            before = None
            if not isinstance(queue, dict) or queue.get("queue_running") or queue.get("queue_pending"): record['outcome'] = 'skipped: ComfyUI queue busy'
            elif (before := torch_reserved()) is not None and before <= 1024 ** 3:
                record['torch_reserved_before'] = before; record['outcome'] = 'nothing resident'
            elif commit_release_blocked((commit := self.host_commit_reading(refresh=True)).get('available_bytes')):
                record['before_available_bytes'] = commit.get('available_bytes'); record['outcome'] = 'skipped: ' + COMMIT_RELEASE_FLOOR_NOTE
            else:
                record['before_available_bytes'] = commit.get('available_bytes')
                record['torch_reserved_before'] = before
                self._request("/free", method="POST", data={"unload_models": True}, timeout=30, allow_empty=True)
                # The flag is read between prompts: a prompt posted before the worker wakes would run with the old models still loaded.
                released = lambda value: value is not None and (value <= 1024 ** 3 or (before is not None and value <= before * 0.5))
                deadline = time.monotonic() + EVICT_WAIT_SECONDS; after = before
                while time.monotonic() < deadline and not released(after):
                    time.sleep(0.5); after = torch_reserved()
                    if after is None: time.sleep(3); break   # unobservable: give the idle worker a moment, then submit
                record['torch_reserved_after'] = after
                record['outcome'] = 'unloaded' if released(after) else 'requested; release not observed' if after is None else 'release not observed within ' + str(EVICT_WAIT_SECONDS) + ' s'
        except Exception as exc:   # a malformed or failing ComfyUI answer is evidence, never a reason to fail the job
            record['outcome'] = 'failed: ' + (str(exc) or type(exc).__name__)[:200]
        try: after_reading = self.gpu_memory_reading(refresh=True); record['shared_after'] = after_reading.get('shared_bytes')
        except Exception: pass
        # Only an unload that actually happened (or found nothing to unload) proves the cause is outside ComfyUI; a skipped or failed one proves nothing.
        attempted = record.get('outcome') in ('unloaded', 'nothing resident') or str(record.get('outcome', '')).startswith('release not observed')
        if record['reason'] == 'spill' and attempted and isinstance(record.get('shared_after'), int) and record['shared_after'] >= gpu_memory.SPILL_BYTES:
            self._spill_unload_ineffective = pid
        record['waited_seconds'] = round(time.time() - record['requested_at'], 1)
        job.setdefault('model_evictions', []).append(record)
        return record

    def host_commit_reading(self, refresh=False):
        if refresh or self._host_commit is None or time.monotonic() - self._host_commit_at > 3:
            self._host_commit = host_memory.read(); self._host_commit_at = time.monotonic()
        return dict(self._host_commit)

    @staticmethod
    def host_commit_required(preset, graph):
        explicit = preset.get('host_commit_heavy') is True
        # Qwen-Image 2.1 and MOSS load their large model/text-encoder packs whatever the canvas; their 832x1248
        # choices must not bypass the gate. Qwen's edit graph also has no width/height (docs/QWEN-IMAGE-21.md).
        size_independent = preset.get('backend_id') in ('qwen21', 'moss')
        model_bound = False; megapixels = 0.0
        for node in graph.values():
            inputs = node.get('inputs', {})
            for field in ('unet_name', 'model_name', 'diffusion_model', 'checkpoint_name'):
                value = inputs.get(field)
                if isinstance(value, str):
                    value = value.lower()
                    if 'qwen-image-edit-2511' in value or 'flux-2' in value or 'flux2-' in value: model_bound = True
                    if 'qwen_image_2.1' in value or 'qwen-image-2.1' in value: size_independent = True
            width,height=inputs.get('width'),inputs.get('height')
            if isinstance(width,(int,float)) and not isinstance(width,bool) and isinstance(height,(int,float)) and not isinstance(height,bool): megapixels=max(megapixels,float(width)*float(height)/(1024**2))
            scaled=inputs.get('megapixels')
            if node.get('class_type')=='ImageScaleToTotalPixels' and isinstance(scaled,(int,float)) and not isinstance(scaled,bool): megapixels=max(megapixels,float(scaled))
        return size_independent or ((explicit or model_bound) and megapixels >= 1.0)

    def host_commit_preflight(self, preset, graph, refresh=False):
        minimum = self.required_host_commit_bytes(preset, graph)
        if minimum is None: return None
        reading=self.host_commit_reading(refresh)
        reason=reading.get('unknown_reason');available=reading.get('available_bytes')
        if reason: raise StudioError('Host commit headroom is unavailable: '+str(reason))
        if not isinstance(available,int) or available < minimum:
            actual='unknown' if not isinstance(available,int) else f'{available / 1024**3:.1f} GiB'
            if isinstance(available, int): raise HostCommitShortfall(f'Host commit headroom {actual} is below the required 32 GiB for this model submission', reading=dict(reading))
            raise StudioError(f'Host commit headroom {actual} is below the required 32 GiB for this model submission')
        return reading

    def _pre_submit_commit_check(self, job, preset, graph, index):
        """The unchanged commit gate on a fresh reading, with one opt-in release of the job's own idle backend before a refusal."""
        freed = " even after the Studio freed ComfyUI's cached models"
        try: return self.host_commit_preflight(preset, graph, refresh=True)
        except HostCommitShortfall as shortfall:
            if self.commit_release_seconds <= 0: raise
            if not self._release_for_commit_gate(job, preset, graph, index, shortfall):
                outcome = job['commit_releases'][-1]['outcome']
                note = freed if outcome.startswith(('insufficient', 'unknown after')) else "; ComfyUI's cached models were not freed (" + outcome + ")"
                raise HostCommitShortfall(str(shortfall) + note, **shortfall.details) from shortfall
        # The release wait can outlast the earlier idle proof. An owner cancel (#1159) ends this wait; the gate below still runs,
        # and the caller's checkpoint settles the cancel before any POST.
        self._wait_for_queue(job.get('comfy_url'), stop=lambda: job.get('id') in (getattr(self, 'cancel_requests', None) or {}))
        try: return self.host_commit_preflight(preset, graph, refresh=True)
        except HostCommitShortfall as exc: raise HostCommitShortfall(str(exc) + freed, **exc.details) from exc

    def _release_for_commit_gate(self, job, preset, graph, index, shortfall):
        """POST /free {unload_models, free_memory} to the job's idle backend and re-read commit until the gate would pass or time runs out.

        Returns True only when a sampled reading reached the requirement; the caller still runs the gate itself on a fresh reading.
        Every attempt, skipped or not, leaves a receipt in job['commit_releases']. Never retries, never submits."""
        required = self.required_host_commit_bytes(preset, graph); url = job.get('comfy_url') or self.comfy_url
        before = shortfall.details.get('reading') or {}
        record = {'index': index, 'url': url, 'required_bytes': required, 'before_available_bytes': before.get('available_bytes'),
                  'before_committed_bytes': before.get('committed_bytes'), 'limit_bytes': before.get('limit_bytes'), 'requested_at': time.time()}
        def finish(outcome, ok=False):
            record['outcome'] = outcome; record['waited_seconds'] = round(time.time() - record['requested_at'], 1)
            job.setdefault('commit_releases', []).append(record); return ok
        if commit_release_blocked(record['before_available_bytes']): return finish('skipped: ' + COMMIT_RELEASE_FLOOR_NOTE)
        backends = getattr(self, 'backends', None)
        if backends is not None and getattr(backends, 'busy', False): return finish('skipped: a backend switch is running')
        with self.lock: others = [other for other in self.jobs.values() if other is not job and other.get('status') in ('submitting', 'running')]
        if others: return finish('skipped: other Studio work is running')
        try:
            queue = self._request("/queue", timeout=5, base_url=url)
            if not isinstance(queue, dict) or any(type(queue.get(key)) is not list or queue.get(key) for key in ("queue_running", "queue_pending")):
                return finish('skipped: ComfyUI queue busy or unreadable')
            job['message'] = f"Freeing ComfyUI's cached models: memory headroom {before.get('available_bytes', 0) / 1024**3:.1f} GiB, this job needs {required / 1024**3:.0f} GiB"; self._save(job)
            self._request("/free", method="POST", data={"unload_models": True, "free_memory": True}, timeout=60, allow_empty=True, base_url=url)
        except Exception as exc:   # a failing ComfyUI answer is evidence; the job then fails on the unchanged gate with nothing sent
            return finish('failed: ' + (str(exc) or type(exc).__name__)[:200])
        self._resident = None
        deadline = time.monotonic() + self.commit_release_seconds; samples = 0; after = {}
        while True:
            # /free was posted: the models are gone whatever happens next, so a failing reading is still recorded honestly.
            try: after = self.host_commit_reading(refresh=True)
            except Exception as exc:
                record['samples'] = samples
                return finish('failed: commit could not be read after release: ' + (str(exc) or type(exc).__name__)[:200])
            samples += 1; available = after.get('available_bytes')
            if isinstance(available, int) and available >= required: break
            if time.monotonic() >= deadline: break
            time.sleep(COMMIT_RELEASE_SAMPLE_SECONDS)
        record.update(after_available_bytes=after.get('available_bytes'), after_committed_bytes=after.get('committed_bytes'), samples=samples)
        if isinstance(after.get('available_bytes'), int) and after['available_bytes'] >= required: return finish('released', True)
        return finish(f'insufficient after {self.commit_release_seconds:g} s' if after.get('unknown_reason') is None else 'unknown after release: ' + str(after['unknown_reason'])[:200])

    def required_host_commit_bytes(self, preset, graph):
        if self.config.get('enforce_host_commit_headroom') and self.host_commit_required(preset, graph):
            return HOST_COMMIT_MINIMUM
        return None

    def prune_disabled_loras(self, graph):
        """Drop LoRA loaders left at strength 0 and rewire whatever consumed them.

        A zero-strength loader is a no-op for the sampler but still forces
        ComfyUI to validate (and reject) its filename, so an off slot must leave
        the graph entirely.  Output slot 0 is MODEL, slot 1 is CLIP.
        """
        for _ in range(len(graph) + 1):
            victim = None
            for key, node in graph.items():
                kind = node.get("class_type"); inputs = node.get("inputs") or {}
                if kind == "LoraLoaderModelOnly" and is_off(inputs.get("strength_model")): victim = key; break
                if kind == "LoraLoader" and is_off(inputs.get("strength_model")) and is_off(inputs.get("strength_clip")): victim = key; break
            if victim is None: return graph
            sources = {0: (graph[victim].get("inputs") or {}).get("model"), 1: (graph[victim].get("inputs") or {}).get("clip")}
            del graph[victim]
            for node in graph.values():
                for field, value in list((node.get("inputs") or {}).items()):
                    if not (isinstance(value, list) and len(value) == 2 and str(value[0]) == str(victim)): continue
                    replacement = sources.get(value[1])
                    if replacement is None: raise StudioError("A disabled LoRA slot cannot be bypassed in this workflow; keep its strength above zero")
                    node["inputs"][field] = replacement
        raise StudioError("Workflow LoRA chain could not be resolved")

    def ensure_reference_inputs(self, graph, classification='regular'):
        for node in graph.values():
            if node.get('class_type') != 'LoadImage': continue
            name = node['inputs'].get('image')
            if not isinstance(name, str) or Path(name).name != name: continue
            target = self.comfy_root/'input'/name
            if target.is_file(): continue
            sources=[self.experiments/'uploads'/name,self.root/'examples/references'/name]
            if classification == 'private': sources.insert(0,self._private_directory('uploads')/name)
            for source in sources:
                if source.is_file():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source, target); break

    def create_job(self, payload, enqueue=True, job_id=None):
        with self.lock:
            return self._create_job(payload, enqueue, job_id)

    def _create_job(self, payload, enqueue=True, job_id=None):
        classification = privacy_scope.normalize(payload.get('privacy','regular')) if isinstance(payload,dict) else 'regular'
        # Validate lineage before preparing/staging anything. Private destination
        # may deliberately use regular sources; the inverse is never implicit.
        parents = payload.get('parent_assets',[]) if isinstance(payload,dict) else []
        if not isinstance(parents,list) or len(parents)>8: raise StudioError('Use up to eight parent assets')
        for parent in parents: self.assets.get(parent,privacy='all' if classification=='private' else 'regular')
        if getattr(self, "reference_jobs", None): self.reference_jobs.require_available()
        label = run_label(payload.get("label")) if isinstance(payload, dict) else None
        self.require_fresh_wildcards(payload)
        preset, graph, graph_path, controls, batch = self.prepare(payload, _defer_host_commit_preflight=True)
        look = looks.run_look(self, payload.get('look'))
        deferred = None
        # A fresh reading: whether to defer (and so later free the backend) is decided on current counters, not a cached one.
        try: reading = self.host_commit_preflight(preset, graph, refresh=True)
        except HostCommitShortfall as exc:
            # The worker's fresh pre-submit check stays the only admission; a shortfall here is queued for release-then-remeasure.
            if self.commit_release_seconds <= 0: raise
            reading = exc.details.get('reading'); deferred = exc
        job_id = job_id or str(uuid.uuid4())
        if job_id in self.jobs: raise StudioError('A job with this identity already exists; inspect it instead of resubmitting')
        directory = self._job_directory(job_id,classification); directory.mkdir(exist_ok=not enqueue)
        job = {"id": job_id, "status": "queued", "created_at": time.time(), "preset_id": preset["id"], "preset_name": preset.get("name", preset["id"]), "controls": controls, "batch_count": batch, "prompt_ids": [], "submissions": [], "outputs": [], "message": "Waiting for the local generation queue", "graph_path": str(graph_path.relative_to(self.root)), "graph": graph}
        if classification == 'private': job['privacy']='private'
        if preset.get("_prepared_source"): job["preparation"] = preset["_prepared_source"]
        job["seed_bindings"] = ([preset["seed"]] if preset.get("seed") else []) + preset.get("bindings_extra", {}).get("seed", [])
        job["prompt_bindings"] = {key: ([preset[key]] if preset.get(key) else []) + preset.get("bindings_extra", {}).get(key, []) for key in ("positive", "negative")}
        job["parent_assets"] = parents
        if label: job["label"] = label
        if look is not None: job['look'] = look
        if payload.get("continuation") is not None: job["continuation"] = copy.deepcopy(payload["continuation"])
        if payload.get("tile") is not None: job["tile"] = copy.deepcopy(payload["tile"])
        if payload.get("parallax") is not None: job["parallax"] = copy.deepcopy(payload["parallax"])
        if payload.get("part_edit") is not None: job["part_edit"] = copy.deepcopy(payload["part_edit"])
        job["references"] = preset.get("_prepared_references", [])
        job["provenance"] = Studio._provenance(self, preset, graph, job["references"])
        job["comfy_root"] = str(self.comfy_root); job["comfy_url"] = self.comfy_url
        if reading: job['host_commit_readings']=[dict(reading, phase='prepared', recorded_at=time.time(), **({'deferred': True} if deferred else {}))]
        if deferred:
            available = reading.get('available_bytes') if isinstance(reading, dict) else None
            head = f"Queued. Memory headroom is {available / 1024**3:.1f} GiB and this job needs {self.required_host_commit_bytes(preset, graph) / 1024**3:.0f} GiB; the Studio measures again just before sending it"
            # Promise only what _release_for_commit_gate can do: at or below its floor the release is always skipped.
            if isinstance(available, int) and available > COMMIT_RELEASE_FLOOR_BYTES: job["message"] = head + " and, if headroom is still short and nothing else is running, frees ComfyUI's cached models and measures once more"
            else: job["message"] = head + f". Freeing ComfyUI's cached models needs more than {COMMIT_RELEASE_FLOOR_BYTES // 1024**3} GiB of headroom, so unless memory is released before then the job fails with nothing sent"
        self._save(job); self.jobs[job_id] = job
        if enqueue: self.queue.put(("generate", job_id))
        return self.public(job)

    def workspace_snapshot(self, privacy='regular'):
        """The Workspace snapshot; assets registered before excerpts were stored take one from their loaded job (a dict lookup each).

        Called unbound by the handler, so a studio that carries only a Workspace (the HTTP tests) still serves it."""
        data = self.assets.snapshot(privacy=privacy); jobs = getattr(self, "jobs", None) or {}
        for asset in data["assets"]:
            job = jobs.get(asset.get("job_id")) if asset.get("prompt_excerpt") is None else None
            if job and job.get('privacy','regular') == asset.get('privacy','regular'):
                asset["prompt_excerpt"] = prompt_excerpt(job)
        return data

    def public(self, job):
        allowed = ("id", "status", "created_at", "preset_id", "preset_name", "controls", "batch_count", "prompt_ids", "submissions", "outputs", "message", "failure", "parent_assets", "references", "project_id", "started_at", "finished_at", "elapsed_seconds", "tracking_disposition", "preparation", "continuation", "abandonment", "label", "cancellation", "commit_releases", "host_commit_windows", "tile", "tile_finish", "parallax", "parallax_finish", "part_edit", "part_finish")
        result = {k: job.get(k) for k in allowed}
        if job.get('privacy') == 'private': result['privacy']='private'
        if job.get('look') is not None: result['look'] = job['look']
        if job.get('status') == 'queued':
            # Count every FIFO entry (#1707), exposing no private content. Never take self.lock: Production.public() holds its own lock (#1742).
            pending = getattr(self, 'queue', None); queued = []
            if pending is not None:
                with pending.mutex: queued = list(pending.queue)
            # A cancelled or failed run still in the FIFO is skipped instantly by the worker, so it is not counted (#1759 review).
            live = lambda entry: not (isinstance(entry, tuple) and entry[:1] == ('generate',) and (getattr(self, 'jobs', {}).get(entry[1]) or {}).get('status') not in Studio.ACTIVE_JOB_STATUSES)
            try: result['queue_ahead'] = sum(1 for entry in queued[:queued.index(('generate', job.get('id')))] if live(entry)) + int(getattr(self, '_worker_busy', False))
            except ValueError:
                result['queue_ahead'] = sum(1 for other in list(getattr(self, 'jobs', {}).values()) if other is not job and other.get('status') in Studio.ACTIVE_JOB_STATUSES and (other.get('created_at') or 0) < (job.get('created_at') or 0))
        if "record_error" in job: result.update(record_error=job["record_error"], run_path=job["run_path"])
        # Polling the gallery should not transfer every full graph every four seconds.
        result["submissions"] = [{k: v for k, v in s.items() if k != "graph"} for s in job.get("submissions", [])]
        result["can_stop_tracking"] = Studio._stop_tracking_error(self, job) is None
        result["can_resume_tracking"] = Studio._tracking_stopped(job) and Studio._observation_error(job) is None
        result["has_pending_submission"] = "pending_submission" in job
        result["never_submitted"] = submission_evidence.never_submitted(job)
        result["mixed_batch"] = mixed_batch.snapshot(job)
        result["can_abandon"] = submission_evidence.abandonable(job)
        result["abandon_requires_acknowledgement"] = result["can_abandon"] and not result["never_submitted"]
        # Put away (#940) is presentation state: an owner put-away counts only while the job stays
        # settled, and a stopped-tracking uncertain job already left the desk by the owner's own act.
        owner = "put_away_at" in job and Studio._put_away_error(job) is None
        stopped = Studio._tracking_stopped(job) and job.get("status") == "uncertain"
        result["put_away_at"] = job.get("put_away_at")
        result["put_away"] = owner or stopped
        result["put_away_basis"] = "owner" if owner else "tracking_stopped" if stopped else None
        result["can_put_away"] = not result["put_away"] and Studio._put_away_error(job) is None
        result["can_bring_back"] = "put_away_at" in job and job.get("status") not in Studio.ACTIVE_JOB_STATUSES
        # Cancel (#1138): an open request shows at once, before the worker adopts it into the record.
        request = (getattr(self, "cancel_requests", None) or {}).get(job.get("id"))
        if request is not None and (job.get("cancellation") or {}).get("event_id") != request.get("event_id"): result["cancellation"] = copy.deepcopy(request)
        blocked = job_cancel.blocked(self, job)
        result["can_cancel"] = blocked is None; result["cancel_blocked_reason"] = blocked
        result["cancel_needs_confirm"] = blocked is None and job_cancel.confirm_needed(job)
        return result

    @staticmethod
    def _estimate_float(value, fallback=0.0):
        try: result = float(value)
        except (TypeError, ValueError): return fallback
        return result if math.isfinite(result) else fallback

    @staticmethod
    def _estimate_name(value):
        if not isinstance(value, str): return ""
        return value.replace("\\", "/").rsplit("/", 1)[-1].strip()

    @staticmethod
    def _estimate_weighted_median(values):
        ordered = []
        for value, weight in values:
            value = Studio._estimate_float(value, None); weight = Studio._estimate_float(weight, None)
            if value is not None and weight is not None and weight > 0: ordered.append((value, weight))
        ordered.sort()
        if not ordered: return 0.0
        halfway = sum(weight for _, weight in ordered) / 2
        total = 0.0
        for value, weight in ordered:
            total += weight
            if total >= halfway: return value
        return ordered[-1][0]

    def _estimate_file_stamp(self, path):
        try:
            path = inside(self.root, path); stat = path.stat()
            return str(path), stat.st_mtime_ns, stat.st_size, stat.st_ctime_ns, stat.st_ino   # inode: an atomic-replace save is always seen
        except (OSError, StudioError): return None

    def _estimate_presets(self, cache):
        stamp = self._estimate_file_stamp(self.catalog_path)
        if cache.get("catalog_stamp") == stamp and "presets" in cache and all(self._estimate_file_stamp(path) == version for path, version in cache["templates"]): return cache["presets"]
        # Estimates need authored bindings/metadata, not catalog()'s inventory and UI projections.
        data = read_json(self.catalog_path)
        if not isinstance(data, dict) or not isinstance(data.get("presets"), list): raise StudioError("Invalid presets/catalog.json")
        presets = {}
        for preset in data["presets"]: presets.setdefault(preset.get("id"), preset)
        paths = {self.root / str(preset.get("graph", "")) for preset in data["presets"]}
        cache.update(catalog_stamp=stamp, presets=presets, templates=[(path, self._estimate_file_stamp(path)) for path in paths], graphs={})
        return presets

    def _estimate_cached_features(self, cache, key, preset, graph, controls, batch_count, reference_count, version=()):
        controls = controls if isinstance(controls, dict) else {}
        signature = (tuple(preset.get(field) for field in ("id", "name", "family", "modality")), len(preset.get("stages") or []),
                     tuple(graph), graph, tuple(controls.get(field) for field in ("positive", "negative")), batch_count, reference_count, version)
        cached = cache.get(key)
        if cached is None or cached[0] != signature:
            features = self._estimate_features(preset, graph, controls, batch_count, reference_count)
            # Snapshot mutable inputs only on a miss, so in-place graph/control edits invalidate too.
            cached = cache[key] = (copy.deepcopy(signature), features)
        return cached[1]

    def _estimate_graph(self, preset, controls, template=None):
        if template is None: graph, _ = self.graph_for(preset)
        else: graph = copy.deepcopy(template)
        controls = controls if isinstance(controls, dict) else {}
        numeric = {"seed", "steps", "cfg", "width", "height", "denoise", "frames", "fps", "style_weight", "pose_strength", "ref_guidance", "depth_cut", *LORA_SLOTS}
        extras = preset.get("bindings_extra") or {}
        limits = {"seed": (0, 2**63 - 1, True), "steps": (1, 150, True), "cfg": (0, 30, False), "denoise": (0, 1, False),
                  "style_weight": (0, 2, False), "pose_strength": (0, 2, False), "ref_guidance": (0, 10, False), "depth_cut": (0, 100, True),
                  "frames": (5, 365, True), "fps": (1, 60, True)}
        for key, raw in controls.items():
            if key not in CONTROL_KEYS or not (preset.get(key) or extras.get(key)): continue
            value = raw
            binding = preset.get(key) or (extras.get(key) or [None])[0]
            try: existing = graph[str(binding[0])]["inputs"].get(str(binding[1]))
            except (KeyError, TypeError, IndexError): existing = None
            if key in numeric and (key not in LORA_SLOTS or isinstance(existing, (int, float)) and not isinstance(existing, bool)):
                try:
                    if key in ("width", "height"):
                        bounds = preset.get("dimension_limits", [64, 1536])
                        lo, hi = (bounds[0], bounds[1]) if isinstance(bounds, (list, tuple)) and len(bounds) == 2 else (64, 1536)
                        value = number(raw, key, lo, hi, True)
                    elif key in limits:
                        lo, hi, integer = limits[key]
                        value = number(raw, key, lo, hi, integer)
                    else:
                        value = number(raw, key, 0, 2)
                except StudioError as exc:
                    raise StudioError(str(exc), code="invalid_control", control=key) from None
            try: self._bind_control(graph, preset, key, value)
            except StudioError as exc:
                raise StudioError(f"{key}: {exc}", code="invalid_control", control=key) from None
        try: self.prune_disabled_loras(graph)
        except (StudioError, KeyError, TypeError): pass
        return graph

    def _estimate_features(self, preset, graph, controls=None, batch_count=1, reference_count=0):
        controls = controls if isinstance(controls, dict) else {}
        nodes = [node for node in (graph or {}).values() if isinstance(node, dict)]
        model_names, lora_names, lora_strengths, node_types = [], [], [], []
        widths, heights, step_values, frame_values = [], [], [], []
        samplers, schedulers = [], []
        prompt_chars = sum(len(controls.get(key, "")) for key in ("positive", "negative") if isinstance(controls.get(key), str))
        for node in nodes:
            kind = str(node.get("class_type") or "")
            node_types.append(kind)
            inputs = node.get("inputs") or {}
            for field in ("unet_name", "ckpt_name", "checkpoint_name", "model_name", "diffusion_model"):
                name = self._estimate_name(inputs.get(field))
                if name: model_names.append(name)
            for field in ("width", "height"):
                value = self._estimate_float(inputs.get(field), 0)
                if value > 0: (widths if field == "width" else heights).append(value)
            value = self._estimate_float(inputs.get("steps"), 0)
            if value > 0: step_values.append(value)
            for field in ("frames", "length", "num_frames", "video_length"):
                value = self._estimate_float(inputs.get(field), 0)
                if value > 0: frame_values.append(value)
            if isinstance(inputs.get("sampler_name"), str): samplers.append(inputs["sampler_name"])
            if isinstance(inputs.get("scheduler"), str): schedulers.append(inputs["scheduler"])
            for field in ("text", "prompt", "positive", "negative"):
                if isinstance(inputs.get(field), str): prompt_chars = max(prompt_chars, len(inputs[field]))
            name = self._estimate_name(inputs.get("lora_name"))
            if name:
                strength = self._estimate_float(inputs.get("strength_model", inputs.get("strength", 1)), 1)
                if abs(strength) > 0:
                    lora_names.append(name); lora_strengths.append(abs(strength))
        width = max(widths or [512]); height = max(heights or [512]); frames = max(frame_values or [1]); steps = max(step_values or [1])
        lora_names = sorted(set(lora_names)); lora_strength = sum(lora_strengths)
        references = max(int(self._estimate_float(reference_count, 0)), sum(1 for kind in node_types if "LoadImage" in kind))
        complexity = max(1.0, float(len(nodes))) + 0.75 * len(lora_names) + 0.35 * references + 0.25 * len(preset.get("stages") or [])
        complexity += sum(1.5 if any(tag in kind.lower() for tag in ("controlnet", "detailer", "upscale", "tiled")) else 0.5 if "ksampler" in kind.lower() else 0 for kind in node_types)
        complexity += min(2.5, prompt_chars / 1200)
        batch = max(1, min(4, int(self._estimate_float(batch_count, 1))))
        model_names = sorted(set(model_names)); model_key = "|".join(model_names) or str(preset.get("family") or preset.get("id") or "unknown")
        return {"workflow": str(preset.get("id") or ""), "workflow_name": str(preset.get("name") or preset.get("id") or "workflow"),
                "family": str(preset.get("family") or ""), "modality": str(preset.get("modality") or "image"), "model": model_key,
                "model_names": model_names, "lora_key": tuple(lora_names), "lora_names": lora_names, "lora_count": len(lora_names),
                "lora_strength": lora_strength, "pixels": max(0.01, width * height / (1024 ** 2)), "width": width, "height": height,
                "steps": steps, "frames": frames, "references": references, "prompt_chars": prompt_chars, "complexity": complexity,
                "node_count": len(nodes), "sampler": samplers[0] if samplers else "", "scheduler": schedulers[0] if schedulers else "", "batch": batch}

    ESTIMATE_IDLE = 1800   # seconds after which ComfyUI is assumed to have been restarted, or its memory taken by another program

    @staticmethod
    def _estimate_loading(candidates, target, usual):
        """How long the next run takes when its model has to load first, or None when it is loaded, or loading was never measured or is short.

        A run loaded its model when the run before it used another one or ended long before."""
        order = sorted((c for c in candidates if c[2]["started"] and c[2]["finished"]), key=lambda c: c[2]["started"])
        loads = lambda before, model, at: before["model"] != model or at - before["finished"] > Studio.ESTIMATE_IDLE
        if not order or not loads(order[-1][2], target["model"], time.time()): return None
        # Loading is paid once, whatever the size and count: it is what such a run took beyond the usual time for a run like it.
        first = [sample["seconds"] * (1 - usual / value) for before, (value, _, sample) in zip([None] + order, order) if sample["workflow"] == target["workflow"] and (before is None or loads(before[2], sample["model"], sample["started"]))]
        if len(first) < 2: return None
        extra = sorted(first)[(len(first) - 1) // 2]   # the lower middle one: a single run slowed by something else must not set it
        return round(usual + extra, 1) if extra >= max(10, usual * 0.5) else None

    def estimate(self, payload):
        """Estimate end-to-end time from completed local ComfyUI runs without mutating state."""
        if not isinstance(payload, dict): return {"available": False, "reason": "Estimate input must be an object."}
        classification=privacy_scope.normalize(payload.get('privacy','regular'))
        cache = self.__dict__.setdefault("_estimate_cache", {"lock": threading.Lock()})
        with cache["lock"]:
            try:
                presets = self._estimate_presets(cache)
                preset = presets[payload.get("preset_id")]
                controls = payload.get("controls") if isinstance(payload.get("controls"), dict) else {}
            except (StopIteration, StudioError, KeyError, TypeError, OSError):
                return {"available": False, "reason": "Choose a supported recipe before estimating."}
            try:
                path = self.root / str(preset.get("graph", ""))
                if path not in cache["graphs"]: cache["graphs"][path] = self.graph_for(preset)[0]
                graph = self._estimate_graph(preset, controls, cache["graphs"][path])
            except StudioError as exc:
                if exc.code == "invalid_control":
                    return {"available": False, "reason": str(exc) or "Invalid estimate control."}
                return {"available": False, "reason": "Choose a supported recipe before estimating."}
            except (KeyError, TypeError, OSError):
                return {"available": False, "reason": "Choose a supported recipe before estimating."}
            references = payload.get("reference_count", 0)
            features = cache.setdefault("features", {})
            jobs = dict(self.jobs)
            for key in list(features):
                if key != ("target",) and key[1] not in jobs: del features[key]
            target = copy.deepcopy(self._estimate_cached_features(features, ("target",), preset, graph, controls, payload.get("batch_count", 1), references))
            samples = []
            for identifier, job in jobs.items():
                if not privacy_scope.matches(job.get('privacy','regular'),classification): continue
                if job.get("status") != "completed" or job.get("operation") or job.get("native_recipe") or not job.get("prompt_ids") or not isinstance(job.get("graph"), dict): continue
                elapsed = self._estimate_float(job.get("elapsed_seconds"), 0)
                if elapsed <= 0: continue
                sample_preset = presets.get(job.get("preset_id")) if isinstance(job.get("preset_id"), str) else None   # a corrupt record is skipped, never a 500
                if not sample_preset: continue
                sample = self._estimate_cached_features(features, ("job", identifier), sample_preset, job["graph"], job.get("controls"), job.get("batch_count", 1), sum(1 for r in (job.get("references") or []) if not isinstance(r, dict) or r.get("file")),
                                                        (job.get("status"), job.get("finished_at"), elapsed))
                samples.append(dict(sample, seconds=elapsed, started=self._estimate_float(job.get("started_at"), 0), finished=self._estimate_float(job.get("finished_at"), 0)))

        if samples:
            candidates = []
            for sample in samples:
                weight = 1.0
                if sample["workflow"] == target["workflow"]: weight *= 12
                elif sample["family"] and sample["family"] == target["family"]: weight *= 4
                if sample["model"] == target["model"]: weight *= 4
                elif sample["modality"] != target["modality"]: weight *= 0.2
                else: weight *= 0.7
                if sample["lora_key"] == target["lora_key"]: weight *= 3
                elif sample["lora_key"] or target["lora_key"]:
                    overlap = len(set(sample["lora_key"]) & set(target["lora_key"])) / max(1, len(set(sample["lora_key"]) | set(target["lora_key"])))
                    weight *= 1 + 2 * overlap if overlap else 0.65
                if sample["lora_strength"] > 0 and target["lora_strength"] > 0:
                    weight *= max(0.35, math.exp(-0.25 * abs(math.log(target["lora_strength"] / sample["lora_strength"]))))
                elif sample["lora_strength"] != target["lora_strength"]:
                    weight *= 0.75
                for key, coefficient in (("pixels", 1.2), ("steps", 0.8), ("frames", 0.9), ("complexity", 0.6), ("references", 0.35), ("prompt_chars", 0.12)):
                    if sample[key] > 0 and target[key] > 0: weight *= max(0.15, math.exp(-coefficient * abs(math.log(target[key] / sample[key]))))
                if sample["sampler"] == target["sampler"] and target["sampler"]: weight *= 1.15
                if sample["scheduler"] == target["scheduler"] and target["scheduler"]: weight *= 1.1
                scales = []
                for key, exponent in (("pixels", 0.8), ("steps", 0.9), ("frames", 0.75), ("complexity", 0.25)):
                    ratio = max(0.2, min(4.0, target[key] / max(sample[key], 0.01))); scales.append(ratio ** exponent)
                unit_scale = math.prod(scales)
                adjusted = sample["seconds"] / max(1, sample["batch"]) * target["batch"] * (0.3 + 0.7 * unit_scale)
                adjusted *= 1 + max(0, target["lora_count"] - sample["lora_count"]) * 0.04
                candidates.append((max(1.0, adjusted), max(0.001, weight), sample))
            median = self._estimate_weighted_median([(value, weight) for value, weight, _ in candidates]); loading = self._estimate_loading(candidates, target, median)
            mad = self._estimate_weighted_median([(abs(value - median), weight) for value, weight, _ in candidates])
            exact = sum(1 for _, _, sample in candidates if sample["workflow"] == target["workflow"]); model_matches = sum(1 for _, _, sample in candidates if sample["model"] == target["model"])
            confidence = "high" if exact >= 5 else "medium" if exact >= 2 or model_matches >= 4 else "low"
            spread = max(2.0, median * (0.18 if confidence == "high" else 0.3 if confidence == "medium" else 0.45), mad * 1.8)
            matched = exact or model_matches or min(3, len(candidates))
            basis = ([f"{exact} completed run{'s' if exact != 1 else ''} of this workflow"] if exact else [f"{model_matches} completed run{'s' if model_matches != 1 else ''} with this model"] if model_matches else [f"{len(samples)} completed local runs across the library"])
        else:
            base = {"image": 45.0, "video": 240.0, "3d": 180.0, "audio": 30.0}.get(target["modality"], 60.0); loading = None
            median = base * max(0.5, target["pixels"] ** 0.8) * max(0.5, target["steps"] / 20) * (1 + target["lora_count"] * 0.08) * target["batch"]
            spread = max(10.0, median * 0.6); confidence = "none"; matched = 0; basis = ["No completed local run is comparable yet", "Generic modality fallback; expect a wide range"]
        basis.append(f"scaled for {target['width']:.0f}×{target['height']:.0f}, {target['steps']:.0f} steps, {target['lora_count']} active LoRA{'s' if target['lora_count'] != 1 else ''}, {target['batch']} output{'s' if target['batch'] != 1 else ''}")
        if target["frames"] > 1: basis.append(f"{target['frames']:.0f} frames at workflow complexity {target['node_count']} nodes")
        return {"available": True, **({"loading_seconds": loading} if loading else {}), "estimate_seconds": round(max(1.0, median), 1), "range_seconds": [round(max(1.0, median - spread)), round(max(median + spread, median + 1))],
                "confidence": confidence, "sample_count": len(samples), "matched_samples": matched, "basis": basis,
                "features": {"workflow": target["workflow_name"], "model": target["model_names"] or [target["model"]], "loras": target["lora_names"],
                             "resolution": [round(target["width"]), round(target["height"])], "steps": round(target["steps"]), "frames": round(target["frames"]),
                             "node_count": target["node_count"], "references": target["references"], "modality": target["modality"]}}

    def _provenance(self, preset, graph, references):
        """#1765: model/environment identity from existing evidence only (pins, cached digests, build); computed once here, never at export, so a recipe's hash stays stable."""
        # Advisory evidence: no fault here may block job creation, so anything unexpected becomes an explicit unavailable marker.
        try:
            assets = self.library.manifest().get('assets', []); rows = self.preset_requirements(preset, graph, assets=assets, fingerprints=self.model_fingerprints())
            return recipe_provenance.build((self.build or {}).get('sha'), preset.get('backend_id', 'primary'), rows, assets, [self.library.models, *extra_model_paths.roots(self.library.extra())], references)
        except Exception as exc: return {'unavailable': 'model identity unavailable: ' + (type(exc).__name__ + ': ' + str(exc))[:200]}

    def export_recipe(self, job):
        if "record_error" in job: raise StudioError("An unreadable run record has no recipe to export; inspect its folder first")
        return {"version": 2, "preset_id": job["preset_id"], "controls": job["controls"],
                **({'privacy':'private'} if job.get('privacy')=='private' else {}),
                **({'look': job['look']} if job.get('look') is not None else {}),
                "batch_count": job["batch_count"], "created_at": job["created_at"],
                "workflow": job["graph"], "submissions": job.get("submissions", []),
                "outputs": job.get("outputs", []), "parent_assets": job.get("parent_assets", []), "references": job.get("references", []),
                "preparation": job.get("preparation"), "native_recipe": job.get('native_recipe'), "continuation": job.get("continuation"), "tile": job.get("tile"), "tile_receipt": job.get("tile_receipt"), "parallax": job.get("parallax"), "parallax_receipt": job.get("parallax_receipt"), "part_edit": job.get("part_edit"), "part_receipt": job.get("part_receipt"),
                **({'provenance': job['provenance']} if job.get('provenance') else {})}

    def i2v_diagnostic(self, job_id):
        job = self.jobs.get(job_id)
        if not job: raise StudioError("Unknown job")
        if job.get('privacy','regular')!='regular':raise StudioError('Video diagnostics are unavailable for private runs')
        try:
            return build_i2v_report(self, job_id)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise StudioError("I2V diagnostic unavailable: " + str(exc)[:300]) from exc

    def i2v_diagnostic_file(self, job_id, filename):
        if job_id not in self.jobs: raise StudioError("Unknown job")
        if self.jobs[job_id].get('privacy','regular')!='regular':raise StudioError('Video diagnostics are unavailable for private runs')
        try:
            return i2v_artifact_path(self, job_id, filename)
        except (OSError, ValueError) as exc:
            raise StudioError(str(exc)) from exc

    def output_path(self, output, job=None):
        if (job or {}).get('operation') in ('native.articulated-prop.v1','native.av-preview.v1','native.voice-baseline.v1','native.procedural-asset.v1'):
            identifier=job.get('project_id','')
            if not re.fullmatch('[0-9a-f]{32}',identifier):raise StudioError('Invalid native project identity')
            base=(self.experiments/'projects'/identifier).resolve()
            return inside(base,base/output['native_path'])
        if (job or {}).get('operation') in (tiles.OPERATION,parallax.OPERATION,sheet_figures.OPERATION,part_edit.OPERATION):
            base=(self._job_directory(job['id'])).resolve()
            return inside(base,base/output['run_file'])
        if (job or {}).get('operation')=='asset.import':
            return self._upload_path(output['uploaded_file'],job.get('privacy','regular'))
        if (job or {}).get('operation'): raise StudioError('Unsupported local output operation')
        root = Path((job or {}).get("comfy_root", self.comfy_root)).resolve()
        kind = output.get("type", "output")
        if kind not in ("output", "temp"): raise StudioError("Unsupported output location")
        base = (root / kind).resolve()   # ComfyUI's output folder may itself be a link to another drive; only leaving its target is an escape
        return inside(base, base / str(output.get("subfolder") or "") / str(output.get("filename") or ""))

    def _verified_output_bytes(self, asset_id, privacy):
        path, asset = self.assets.file_entry(asset_id, privacy=privacy)
        return review_media.checked_bytes(path, asset['sha256'])

    def index_outputs(self, job, advise=True, known=None):
        for index, output in enumerate(job.get("outputs", [])):
            # Only share verified bytes within this output. Never cache between
            # jobs, privacy scopes or subsequent indexing calls.
            verified = None
            try:
                source = self.output_path(output, job)
                asset_id = self.assets.asset_id(job, index)   # register() returns this id untouched for a known output of the same privacy
                if known is None or asset_id not in known or known[asset_id] != job.get('privacy', 'regular'): asset_id = self.assets.register(job, index, source)
                if asset_id: output["asset_id"] = asset_id
            except (OSError, ValueError, sqlite3.Error) as exc:
                # A storage fault while indexing a known output never changes the remote outcome.
                output["snapshot_error"] = str(exc)[:200]
            if (output.get('asset_id') and output.get('media_type', 'image') == 'image'
                    and (job.get('look') or {}).get('options', {}).get('quiet_wall') is True and 'text_safe' not in output):
                try:
                    verified = self._verified_output_bytes(output['asset_id'], job.get('privacy', 'regular'))
                    output['text_safe'] = review_media.text_safe_metrics(verified)
                except (OSError, ValueError, sqlite3.Error) as exc:
                    output['text_safe'] = {'error': str(exc)[:200]}
            if advise and output.get('asset_id') and output.get('media_type', 'image') == 'image' and 'empty_picture' not in output:
                try:
                    if verified is None:
                        verified = self._verified_output_bytes(output['asset_id'], job.get('privacy', 'regular'))
                    output['empty_picture'] = review_media.empty_picture(verified)
                except Exception: output['empty_picture'] = ''  # Advisory only: an unreadable picture keeps its outcome and is not retried.

    def asset_reference(self, asset_id, *, privacy='regular', creation_privacy='regular'):
        classification=privacy_scope.normalize(creation_privacy)
        asset = self.assets.get(asset_id,privacy=privacy)
        if asset.get('privacy','regular')=='private' and classification!='private':
            raise StudioError('Keep this private source private when continuing with it')
        if asset["media_type"] != "image": raise StudioError("Choose an image as the reference")
        source = self.assets.file(asset_id,privacy=privacy)
        if source.stat().st_size > 20 * 1024 * 1024: raise StudioError("Source exceeds the 20 MiB reference limit.")
        context = continuation.source_context(self, asset_id,privacy=privacy)
        raw = source.read_bytes()
        if hashlib.sha256(raw).hexdigest() != context["sha256"]: raise StudioError("Source changed during attachment; reopen the handoff.")
        # Supported references must not depend on host MIME registration (notably WebP on Windows).
        mime = {'.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.webp':'image/webp'}.get(source.suffix.lower(), '')
        result = self.upload(asset["filename"], mime, raw,privacy=classification)
        result["parent_asset"] = asset_id
        result["context"] = context
        return result

    def repair_parent(self, parent, content_type, *, privacy, scope):
        """#1837: the picture an externally repaired import continues. Refused, before anything is written, unless it is a live image of the same privacy; the repair itself must be a PNG."""
        if type(parent) is not str: raise StudioError('Choose the picture this repairs')
        if content_type.split(';',1)[0].lower()!='image/png': raise StudioError('Import the repaired version as a PNG')
        try: asset=self.assets.get(parent,privacy=scope)
        except (ValueError,sqlite3.Error) as exc: raise StudioError('The picture to repair is not in this Library') from exc
        if asset['media_type']!='image': raise StudioError('Only a picture can have a repaired version')
        if asset.get('trashed_at'): raise StudioError('That picture is in the Bin; restore it before importing its repair')
        if asset.get('privacy','regular')!=privacy: raise StudioError('A private picture and a regular one are never linked; import the repair under the same privacy')
        return asset['id']

    def import_image(self, filename, content_type, body, *, privacy='regular', parent=None, note=None, scope=None, expected_workspace_id=None):
        classification=privacy_scope.normalize(privacy)
        if expected_workspace_id is not None:
            # HTTP repairs bind the opened picture's Workspace after the body is read,
            # before upload() can copy bytes. Trusted internal imports remain unscoped.
            with self.assets.connection() as db: self.assets._check_scope(db,expected_workspace_id)
        parents=[self.repair_parent(parent,content_type,privacy=classification,scope=scope or classification)] if parent is not None else []
        note=' '.join(note.split()) if parents and isinstance(note,str) else ''  # a note belongs to a repair; a plain import records none
        if len(note)>280 or not note.isprintable(): raise StudioError('Keep the editor note to 280 plain characters')
        uploaded=self.upload(filename,content_type,body,privacy=classification)
        identifier=str(uuid.uuid4())
        job={'id':identifier,'operation':'asset.import','status':'completed','created_at':time.time(),
             'preset_id':'imported-image','preset_name':uploaded['original_name'],'controls':{},'batch_count':1,
             'prompt_ids':[],'submissions':[],'parent_assets':parents,'references':[uploaded],
             'message':'Imported a repaired version. No generation submitted.' if parents else 'Imported original image. No generation submitted.','graph_path':'','graph':{},
             'outputs':[{'filename':uploaded['original_name'],'uploaded_file':uploaded['file'],'type':'output','media_type':'image',**({'editor_note':note} if note else {})}]}
        if classification=='private':job['privacy']='private'
        self.index_outputs(job)
        if not job['outputs'][0].get('asset_id'):
            job['status']='failed'
            job['message']='Asset storage could not confirm this request. Check its receipt before retrying the exact command.'
            self._job_directory(identifier,classification).mkdir()
            self._save(job)
            with self.lock:
                self.jobs[identifier]=job
            raise sqlite3.Error(job['outputs'][0].get('snapshot_error') or 'Asset storage could not confirm this request')
        self._job_directory(identifier,classification).mkdir()
        self._save(job)
        with self.lock:
            self.jobs[identifier] = job
        return {'asset':self.assets.get(job['outputs'][0]['asset_id'],privacy=classification),'job':self.public(job)}

    def export_assets(self, payload, *, privacy='regular', brief=None):
        privacy_scope.normalize(privacy,allow_all=True)
        if brief is not None:
            import scene_briefs
            scene_briefs.regular(privacy)
            with self.assets.connection() as db: assets = scene_briefs.pack_sources(self.assets, brief, db)
        else:
            ids = payload.get("ids")
            if not isinstance(ids, list) or not 1 <= len(ids) <= 200 or not all(isinstance(i, str) for i in ids): raise StudioError("Select 1–200 assets to export")
            assets = [self.assets.get(i,privacy=privacy) for i in dict.fromkeys(ids)]
        for asset in assets:
            job=self.jobs.get(asset['job_id'])
            if job and job.get('privacy','regular') != asset.get('privacy','regular'):
                raise StudioError('An asset recipe is unavailable. Inspect its retained record before exporting.')
        trashed = [a["id"] for a in assets if a["trashed_at"]]
        if trashed:
            rest = len(assets) - len(trashed)
            message = ((f"All {len(trashed)} selected assets are in Trash. Restore them to export." if len(trashed) != 1 else "The selected asset is in Trash. Restore it to export.") if not rest else
                       f"{len(trashed)} selected asset{'s are' if len(trashed) != 1 else ' is'} in Trash. Restore {'them' if len(trashed) != 1 else 'it'}, or export the other {rest}.")
            raise StudioError(message, code="export_has_trashed", trashed_ids=trashed[:200])
        total = sum(a["bytes"] for a in assets)
        if shutil.disk_usage(self.experiments).free - total < 2 * 1024**3: raise StudioError("Export needs more free disk space")
        classification='private' if any(a.get('privacy')=='private' for a in assets) else 'regular'
        storage=self.assets.storage_root(classification)
        directory = storage / 'exports'
        if directory.is_symlink() or directory.resolve().parent != storage.resolve():
            raise StudioError('Export storage must remain in its own workspace directory')
        directory.mkdir(parents=True,exist_ok=True)
        identifier = uuid.uuid4().hex
        target = directory / (identifier + ".zip")
        temporary = target.with_suffix(".part")
        try:
            written = []; files = {}; packed = []
            with zipfile.ZipFile(temporary, "x", compression=zipfile.ZIP_STORED) as archive:
                for index, asset in enumerate(assets, 1):
                    source = self.assets.file(asset["id"],privacy=privacy)
                    if digest_file(source) != asset["sha256"]: raise StudioError("An asset changed; export stopped")
                    name = re.sub(r'[^A-Za-z0-9._-]+', '-', asset['filename']).strip('.-') or 'asset'
                    if len(name) > 100: suffix = Path(name).suffix if len(Path(name).suffix) <= 16 else ''; name = (name[:100 - len(suffix)].rstrip('.-') or 'asset') + suffix
                    member = files.get(asset['sha256']) if brief is not None else None
                    if member is None:
                        member = f'assets/{index:02d}-{name}' if brief is not None else "assets/" + asset["id"] + source.suffix
                        archive.write(source, member); written.append((member, asset["sha256"]))
                        files[asset['sha256']] = member
                    record = dict(asset, file=member, recipe=None)
                    job = self.jobs.get(asset["job_id"])
                    if job:
                        recipe = json.dumps(self.export_recipe(job), indent=2).encode('utf-8')
                        recipe_member = f'recipes/{index:02d}-{name}.json' if brief is not None else "recipes/" + asset["id"] + ".json"
                        archive.writestr(recipe_member, recipe)
                        record['recipe'] = {'file': recipe_member, 'sha256': hashlib.sha256(recipe).hexdigest()}
                        if brief is not None: written.append((recipe_member, record['recipe']['sha256']))
                    packed.append(record)
                manifest = {"version": 1, "assets": packed if brief is not None else assets, "created_at": time.time(), "note": "Review states are creative selections, not model-license or engine acceptance."}
                if brief is not None:
                    body = brief['body']
                    manifest['brief'] = {**{key:brief[key] for key in ('id','name','revision')},
                        **{key:body[key] for key in ('workspace_id','collection_id','direction')},
                        'slots': {key:{field:slot[field] for field in ('intent','criteria','selected')} for key,slot in body['slots'].items()}}
                archive.writestr("manifest.json", json.dumps(manifest, indent=2))
            with zipfile.ZipFile(temporary) as archive:
                for member, expected in written:
                    hashed = hashlib.sha256()
                    with archive.open(member) as stream:
                        for chunk in iter(lambda: stream.read(1024**2), b""): hashed.update(chunk)
                    if hashed.hexdigest() != expected: raise StudioError("An asset changed while the archive was written; export stopped")
            if brief is not None:
                for asset in packed:
                    if digest_file(self.assets.file(asset['id'], privacy='regular')) != asset['sha256']:
                        raise StudioError('A selected source changed while the working pack was written; export stopped')
                    job = self.jobs.get(asset['job_id'])
                    recipe_hash = hashlib.sha256(json.dumps(self.export_recipe(job), indent=2).encode('utf-8')).hexdigest() if job else None
                    expected = asset['recipe']['sha256'] if asset['recipe'] else None
                    if recipe_hash != expected or (job and job.get('privacy', 'regular') != 'regular'):
                        raise StudioError('A selected recipe changed while the working pack was written; export stopped')
                with self.assets.connection() as db:
                    db.execute('BEGIN IMMEDIATE')
                    scene_briefs.pack_sources(self.assets, brief, db)
                    temporary.replace(target)
            else: temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)
        result = {"id": identifier, "url": privacy_scope.scoped_url('/api/exports/'+identifier,classification), "count": len(assets)}
        if brief is not None:
            result['url'] += '?workspace_id=' + brief['body']['workspace_id']
            result['filename'] = (re.sub(r'[^A-Za-z0-9_-]+', '-', brief['name']).strip('-')[:80] or 'scene') + '-working-pack.zip'
        return result

    def check_recipe(self, recipe):
        if not isinstance(recipe, dict) or not isinstance(recipe.get("workflow"), dict):
            raise StudioError("This older recipe has no embedded workflow. Load its settings as a saved setup, or open its original workflow in ComfyUI.")
        if recipe.get("part_edit") is not None: raise StudioError("This recipe changes one marked part, and only Make puts the part back. Use Make, Change a picture, Only the part I mark. Nothing was loaded or queued.")
        _, graph, path, _, _ = self.prepare(recipe)
        if graph != recipe["workflow"]:
            drift=recipe_drift.summary(recipe["workflow"],graph)
            raise StudioError("The exported workflow differs from the current preset" + (": "+drift if drift else "") + ". Nothing was loaded or queued. Open the embedded workflow in ComfyUI, or select the current preset to start a new experiment.")
        return {"matches": True, "template_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

    def preview(self, payload):
        preset, graph, graph_path, controls, batch = self.prepare(payload)
        return {"preset_id":preset["id"], "workflow":graph, "references":preset.get("_prepared_references", []),
                "batch_count":batch, "preparation":preset.get("_prepared_source"), "template_sha256":hashlib.sha256(graph_path.read_bytes()).hexdigest(),
                "submitted":False}

    def require_fresh_wildcards(self, payload):
        """Generate carries the digests a shown preview recorded; any changed or missing file refuses the run. No digests, no check."""
        seen = payload.get("wildcard_digests") if isinstance(payload, dict) else None
        if seen is None: return
        if not isinstance(seen, dict) or len(seen) > 64: raise StudioError("wildcard_digests must be an object of up to 64 wildcard files")
        for name, digest in seen.items():
            if not isinstance(name, str) or not prompting.NAME.fullmatch(name) or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest): raise StudioError("wildcard_digests must map wildcard names to sha256 digests")
        changed = sorted(name for name, digest in seen.items() if prompting.digest(self.root, name) != digest)
        if changed: raise StaleWildcardsError("The wildcard files changed since your preview. Preview again.", code="wildcards_changed", files=changed)

    def wildcard_preview(self, payload):
        preset, graph, _, _, batch = self.prepare(payload, _stage_reference_inputs=False)
        bindings = {key: ([preset[key]] if preset.get(key) else []) + (preset.get("bindings_extra") or {}).get(key, []) for key in ("positive", "negative")}
        result = {"members":[], "wildcard_files":{}}
        preview_bindings = {key: [b for b in group if prompting.has_wildcards(graph.get(str(b[0]), {}).get("inputs", {}).get(str(b[1])))] for key, group in bindings.items()}
        if not any(preview_bindings.values()): return result
        job = {"graph":graph, "prompt_bindings":bindings, "seed_bindings":([preset["seed"]] if preset.get("seed") else []) + (preset.get("bindings_extra") or {}).get("seed", [])}
        for index in range(min(batch, 16)):
            resolved, seed = self._batch_graph(job, index, wildcard_files=result["wildcard_files"])
            texts = {key: "\n— ".join(dict.fromkeys(str(resolved.get(str(b[0]), {}).get("inputs", {}).get(str(b[1]), "")) for b in group)) for key, group in preview_bindings.items()}
            member = {"index":index, "seed":seed, **{key: text[:2000] for key, text in texts.items()}}
            if any(len(text) > 2000 for text in texts.values()): member["truncated"] = True
            if seed is None: member["seed_unknown"] = True
            elif seed > 2**53 - 1: member["seed_text"] = str(seed)  # JSON numbers lose these digits in JavaScript.
            result["members"].append(member)
        return result

    def reference_status(self, payload, *, privacy='regular'):
        names=payload.get("files", [])
        if not isinstance(names,list) or len(names)>8: raise StudioError("Use up to eight reference files")
        records=[]
        for name in names:
            if not isinstance(name,str) or name!=Path(name).name: raise StudioError("Invalid reference filename")
            try: records.append(dict(image_record(self._upload_path(name,privacy,allow_regular=True).parent,name), available=True))
            except (ValueError,OSError): records.append({"file":name,"available":False})
        return records

    def validate_graph(self, graph):
        scripts=str(Path(__file__).parents[1]/'scripts')
        if scripts not in sys.path: sys.path.append(scripts)
        from game_asset_pipeline import graph_check
        return graph_check(graph,self.node_info())

    def production_preflight(self, preset, graph):
        wan_capacity.enforce(graph)
        self.host_commit_preflight(preset, graph, refresh=True)
        self.node_info(refresh=True)
        self.validate_graph(graph)
        if shutil.disk_usage(self.experiments).free<2*1024**3:raise StudioError('At least 2 GiB free workspace storage is required')
        inspection=self.inspect_preset(preset['id'],graph)
        from model_requirements import path_key, pin_mismatch, valid_fingerprint
        pins={a['id']:a for a in self.library.manifest().get('assets',[]) if isinstance(a,dict) and isinstance(a.get('id'),str)}
        cache_path=self.root/'.runtime/model-fingerprints.json';models=[];mismatches=[]
        with self._fingerprint_lock:
            cache=self.model_fingerprints()
            for requirement in inspection['requirements']:
                if requirement.get('pin_conflict'): raise StudioError(requirement['file'] + ': ' + requirement['note'])
                if requirement.get('path') is None:
                    raise StudioError('Cannot resolve required model: ' + requirement['file'] + ' — ' + requirement.get('note', 'Inspect the declared location'))
                if requirement.get('present') is not True: raise StudioError('Required model is unavailable: ' + requirement['file'])
                path=Path(requirement['path']).resolve()
                if not (path.is_relative_to(self.library.models) or extra_model_paths.within(self.library.extra(),path)) or not path.is_file():raise StudioError('Required model is unavailable: '+requirement['file'])
                stat=path.stat();key=str(path);record=cache.get(key,{})
                pin=pins.get(requirement.get('asset_id'))
                if pin and path_key(pin.get('file', ''))!=path_key(requirement['file']): pin=None
                # Stat caches are a performance hint, not content evidence for pinned production inputs.
                if pin or not valid_fingerprint(record, stat.st_size, stat.st_mtime_ns):
                    digest=digest_file(path);after=path.stat()
                    identity=lambda info:(info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns)
                    if identity(stat)!=identity(after):
                        cache[key]={'path':key,'bytes':after.st_size,'mtime_ns':after.st_mtime_ns,'digest_unavailable':True}
                        cache_path.parent.mkdir(exist_ok=True);self._write_json_atomic(cache_path,cache)
                        raise StudioError('Required model changed while hashing: '+requirement['file'])
                    record={'path':key,'bytes':stat.st_size,'mtime_ns':stat.st_mtime_ns,'sha256':digest};cache[key]=record
                models.append(dict(record,file=requirement['file']))
                # #1112: an exact-path pin binds production; an unpinned file stays allowed.
                mismatch=pin and pin_mismatch(pin,record['bytes'],record['sha256'])
                if mismatch:mismatches.append('Required model does not match its library pin: '+requirement['file']+' — '+mismatch['note'])
            cache_path.parent.mkdir(exist_ok=True);self._write_json_atomic(cache_path,cache)
        # The digests are cached first, so readiness can show the same mismatch without rehashing.
        if mismatches:raise StudioError(' '.join(mismatches))
        inputs=[]
        for node in graph.values():
            if node['class_type']=='LoadImage':
                name=node['inputs']['image']
                path=inside((self.comfy_root/'input').resolve(),self.comfy_root/'input'/name)
                if not path.is_file():raise StudioError('Reference input is unavailable: '+name)
                inputs.append({'path':str(path),'sha256':digest_file(path),'bytes':path.stat().st_size})
        stats=self._request('/system_stats')
        classes=sorted({node['class_type'] for node in graph.values()})
        schema=self.node_contract(classes)
        return {'comfy_root':str(self.comfy_root),'comfy_url':self.comfy_url,'models':models,'inputs':inputs,
                'schema_sha256':fingerprint(schema),'node_classes':classes,'system':stats.get('system',{}),
                'devices':stats.get('devices',[]),'measured_at':time.time(),'terms_note':preset.get('commercial_note'),
                'verification':'Pinned model bytes freshly hashed when preparing the plan; recorded model and input hashes checked afresh at execution admission. Schema hash excludes changing file-choice inventories.'}

    def node_contract(self, classes):
        schema={name:copy.deepcopy(self.node_info().get(name)) for name in classes}
        for node in schema.values():
            if not node:continue
            for group in ('required','optional'):
                for descriptor in node.get('input',{}).get(group,{}).values():
                    if not isinstance(descriptor,list) or not descriptor:continue
                    if isinstance(descriptor[0],list):descriptor[0]=['<runtime choices>']
                    elif descriptor[0]=='COMBO' and len(descriptor)>1 and isinstance(descriptor[1],dict):descriptor[1]['options']=['<runtime choices>']
        return schema

    def check_production_bundle(self, bundle):
        if bundle['comfy_url']!=self.comfy_url or bundle['comfy_root']!=str(self.comfy_root):raise StudioError('The active backend changed; switch back before resuming this experiment')
        schema=self.node_contract(bundle['node_classes'])
        if fingerprint(schema)!=bundle['schema_sha256']:raise StudioError('The runtime node schema changed; create a new experiment branch')
        for record in bundle['models']:
            path=Path(record['path'])
            try:
                before=path.stat()
                if not path.is_file() or before.st_size!=record['bytes'] or before.st_mtime_ns!=record['mtime_ns']:
                    raise StudioError('A pinned model changed; prepare a new branch before executing')
                digest=digest_file(path);after=path.stat()
            except OSError as exc:
                raise StudioError('A pinned model changed or became unavailable; prepare a new branch before executing') from exc
            identity=lambda info:(info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns)
            if digest!=record['sha256'] or identity(before)!=identity(after):
                raise StudioError('A pinned model changed; prepare a new branch before executing')
        # shortcut: admission does not freeze engine-open bytes; snapshot if the runtime requires atomic identity.
        for record in bundle['inputs']:
            path=Path(record['path'])
            if not path.is_file() or digest_file(path)!=record['sha256']:raise StudioError('A pinned input changed; original plan preserved')

    def _write_json_atomic(self, path, value):
        temp = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
        try:
            temp.write_text(json.dumps(value, indent=2), encoding="utf-8")
            file_replace.replace(temp, path)   # a reader holding the target open on Windows refuses briefly
        except BaseException:
            try: temp.unlink(missing_ok=True)   # a lasting refusal leaves no stray .tmp in the run folder (#1776); the error still propagates
            except OSError: pass
            raise

    _sync_parent_directory = staticmethod(observation_state.sync_parent_directory)

    def _write_observation_state(self, path, value):
        return observation_state.publish(path, value, self._sync_parent_directory)

    @staticmethod
    def _finite_state(value):
        """Non-finite floats become null in a durable copy: ComfyUI JSON may carry NaN into optional readings (#1459)."""
        if isinstance(value, float) and not math.isfinite(value): return None
        if isinstance(value, dict): return {k: Studio._finite_state(v) for k, v in value.items()}
        if isinstance(value, (list, tuple)): return [Studio._finite_state(v) for v in value]
        return value

    def _private_directory(self, name):
        root=self.experiments/'private'
        path=root/name
        if root.is_symlink() or path.is_symlink() or root.resolve().parent!=self.experiments.resolve():
            raise StudioError('Private storage must remain inside its dedicated experiments folder')
        return path

    def _upload_path(self, name, classification='regular', *, allow_regular=False):
        privacy_scope.normalize(classification,allow_all=True)
        if not isinstance(name,str) or not name or name!=Path(name).name or re.search(r'[/\\:\x00-\x1f]',name):
            raise StudioError('Invalid reference filename')
        roots=[]
        if classification in ('private','all'): roots.append(self._private_directory('uploads'))
        if classification in ('regular','all') or allow_regular: roots.append(self.experiments/'uploads')
        for root in roots:
            path=inside(root.resolve(),root/name)
            if path.is_file() and not (root/name).is_symlink(): return path
        raise StudioError('Reference upload is unavailable')

    def _job_directory(self, job_id, classification=None, roots=None):
        if not isinstance(job_id, str) or not job_id or '..' in job_id or re.search(r'[/\\:\x00-\x1f]', job_id) or job_id.endswith(('.', ' ')):
            raise StudioError("Invalid job ID: expected a safe single path component")
        if classification is None: classification=(getattr(self,'jobs',{}).get(job_id) or {}).get('privacy','regular')
        privacy_scope.normalize(classification)
        root=self._private_directory('runs') if classification=='private' else self.runs
        directory = root / job_id
        # roots: a caller-held {root: resolved root} for one pass (#1801), so a load of N runs resolves each root once, not N times.
        real = root.resolve() if roots is None else roots[root] if root in roots else roots.setdefault(root, root.resolve())
        if directory.is_symlink() or directory.resolve().parent != real: raise StudioError("Job directory escapes the runs folder")
        return directory

    def bump_jobs_view(self): _bump_jobs(self)

    def jobs_view_lookup(self, scope):
        """(token, cached) for GET /api/jobs. The token keys `jobs_view_store`; it is None, with nothing served, while the answer can
        change without a bump: a queued, running or observed job (worker edits), a busy worker, an open cancel request or a plain jobs dict."""
        with self.lock:
            jobs = self.jobs
            if (not isinstance(jobs, JobsView) or self._worker_busy or self.cancel_requests or not self.queue.empty()
                    or any(j.get("status") in self.ACTIVE_JOB_STATUSES for j in list(jobs.values()))): return None, None
            now = time.monotonic(); key = (jobs.rev, scope); hit = self._jobs_views.get(key)
            return (key, now, jobs), (hit if hit and hit[3] is jobs and now - hit[2] < JOBS_VIEW_MAX_AGE else None)

    def jobs_view_store(self, token, raw, etag):
        """Keep bytes under their pre-build collection and revision: a mutation or replacement leaves them unreachable."""
        if token is None: return
        key, started, jobs = token
        with self.lock:
            if jobs is not self.jobs or key[0] != jobs.rev: return   # a slow builder must not evict newer entries, even after replacement at the same revision
            for old in [k for k, entry in self._jobs_views.items() if k[0] != key[0] or entry[3] is not jobs]: del self._jobs_views[old]
            self._jobs_views[key] = (raw, etag, started, jobs)   # retain identity, avoiding recycled id() values and copied JobsView attributes

    def _save(self, job, durable=False):
        _bump_jobs(self)   # before too: several callers (voice_baseline, production, tiles) edit a settled job without studio.lock, then save
        try:
            if "record_error" in job: raise StudioError("An unreadable run record cannot be saved; inspect its folder first")
            directory = self._job_directory(job.get("id"),job.get('privacy','regular'))
            if job["id"] in getattr(self, "migrating", ()): raise StudioError("This run is moving between Regular and Private; nothing was saved. Try again when the move finishes", code="migration_in_progress")
            recipe = {"preset_id": job["preset_id"], "controls": job["controls"], "batch_count": job["batch_count"], "graph_path": job["graph_path"], "created_at": job["created_at"]}
            recipe.update(references=job.get("references", []), parent_assets=job.get("parent_assets", []))
            if job.get('privacy')=='private':recipe['privacy']='private'
            if job.get('look') is not None: recipe['look'] = job['look']
            if job.get("continuation") is not None: recipe["continuation"] = job["continuation"]
            if job.get("tile") is not None: recipe["tile"] = job["tile"]
            if job.get("parallax") is not None: recipe["parallax"] = job["parallax"]
            if job.get("part_edit") is not None: recipe["part_edit"] = job["part_edit"]
            self._write_json_atomic(directory / "recipe.json", recipe)
            state = {k:v for k,v in job.items() if k != "graph"}
            if durable:   # #1459: restart (_load_jobs) reads workflow.json and state.json; both must survive an OS crash at the marker and receipt
                self._write_observation_state(directory / "workflow.json", job["graph"]); self._write_observation_state(directory / "state.json", self._finite_state(state)); return
            self._write_json_atomic(directory / "workflow.json", job["graph"]); self._write_json_atomic(directory / "state.json", state)
        finally: _bump_jobs(self)   # and after the write, raise included: nothing cached while the files changed stays servable (#1808)

    def _save_outcome(self, job):
        """#1763: observed outputs and terminal states publish like the receipt (#1459). If that fails: uncertain, never resubmitted,
        prompt IDs and in-memory outputs kept; the durable receipt already on disk restarts as uncertain. False stops the batch."""
        try: self._save(job, durable=True); return True
        except (OSError, ValueError) as exc:
            job["status"] = "uncertain"; job["message"] = "ComfyUI finished a known prompt, but its outcome could not be saved durably (" + (str(exc) or type(exc).__name__)[:200] + "). It was not resubmitted and its prompt IDs are kept; use Resume observation."
            try: self._save(job)
            except (OSError, ValueError): pass   # the durable receipt on disk still restarts as uncertain, never not_submitted
            return False

    @staticmethod
    def _tracking_stopped(job):
        disposition = job.get("tracking_disposition")
        return isinstance(disposition, dict) and disposition.get("status") == "stopped"

    @staticmethod
    def _tracking_history(job):
        disposition = job.get("tracking_disposition")
        if not isinstance(disposition, dict): return []
        history = disposition.get("history")
        if isinstance(history, list) and all(isinstance(event, dict) for event in history): return [dict(event) for event in history]
        return [{k: v for k, v in disposition.items() if k != "history"}]

    def tracking_stop_tokens(self, job):
        tokens = []
        for event in self._tracking_history(job):
            if event.get("status") == "stopped":
                tokens.append(event.get("event_id") or f"legacy:{job.get('id')}:{event.get('recorded_at')}")
        return tokens

    @staticmethod
    def _known_prompt_error(job, *, allow_terminal=False):
        if job.get("pending_submission"): return "A submission outcome is still unknown"
        prompt_ids = job.get("prompt_ids")
        submissions = job.get("submissions")
        if not isinstance(prompt_ids, list) or not prompt_ids or any(type(prompt_id) is not str or not prompt_id.strip() for prompt_id in prompt_ids):
            return "No known prompt IDs are available to observe"
        if len(set(prompt_ids)) != len(prompt_ids) or not isinstance(submissions, list) or not submissions:
            return "Known prompt IDs are inconsistent"
        submission_ids = []
        for submission in submissions:
            prompt_id = submission.get("prompt_id") if isinstance(submission, dict) else None
            if type(prompt_id) is not str or not prompt_id.strip() or prompt_id not in prompt_ids:
                return "Known prompt IDs are inconsistent"
            submission_ids.append(prompt_id)
        if set(submission_ids) != set(prompt_ids) or len(set(submission_ids)) != len(submission_ids):
            return "Known prompt IDs are inconsistent"
        if not allow_terminal and not any(submission.get("status") not in ("completed", "failed") for submission in submissions):
            return "No unresolved known prompt IDs are available to observe"
        return None

    @staticmethod
    def _observation_error(job):
        """One admission/capability rule; terminal reconciliation is ordinary-only."""
        if not isinstance(job, dict) or not job: return "Unknown job"
        if job.get('status') == 'abandoned' or 'pending_submission' in job:
            return 'An abandoned or unknown submission cannot be resumed as a known prompt'
        if job.get('status') == 'cancelled': return 'A cancelled job is closed; reopen its recipe as a new draft instead'
        stopped = Studio._tracking_stopped(job)
        if stopped and job.get("status") != "uncertain": return "Only an uncertain job can resume observation"
        if job.get("status") in ("queued", "waiting", "submitting", "running"):
            return "This job is already queued or being observed; wait for it to settle"
        error = Studio._known_prompt_error(job, allow_terminal=not stopped)
        if error: return error
        if not stopped and all(s.get("status") == "completed" for s in job["submissions"]) and job.get("status") not in ("uncertain", "partial"):
            return "No known prompt IDs are available to resume"
        return None

    def _stop_tracking_error(self, job):
        if Studio._tracking_stopped(job): return "Tracking was already stopped"
        if job.get("status") != "uncertain": return "Only an uncertain job can stop tracking"
        return Studio._known_prompt_error(job)

    def _read_operator_state(self, job):
        """Read bounded, strict retained state; this does not acknowledge publication."""
        def unique(pairs):
            result = {}
            for key, value in pairs:
                if key in result: raise ValueError('Duplicate state field')
                result[key] = value
            return result

        def finite_constant(value):
            raise ValueError('Non-finite state value')

        path = self._job_directory(job['id']) / 'state.json'
        with path.open('rb') as stream:
            raw = stream.read(observation_state.MAX_BYTES + 1)
        if len(raw) > observation_state.MAX_BYTES:
            raise StudioError('Retained disposition state exceeds byte budget')
        try:
            retained = json.loads(raw.decode('utf-8'), object_pairs_hook=unique,
                                  parse_constant=finite_constant)
            if not isinstance(retained, dict) or retained.get('id') != job['id']:
                raise ValueError('Wrong retained job identity')
            observation_state._bytes(retained)  # Reject overflowed floats and non-encodable retained values.
            return retained
        except (ValueError, TypeError, RecursionError, UnicodeError, OverflowError) as exc:
            raise StudioError('Retained disposition state is invalid; restart to inspect it') from exc

    def _retained_operator_disposition(self, job, prospective, field):
        """Reuse only an exact visible attempt; the caller must still publish it again.

        Readback never proves a failed synchronization barrier. This only keeps an
        explicit retry from replacing the event identity of an uncertain attempt.
        The existing per-Studio lock owns these state-only operator commands.
        """
        retained = self._read_operator_state(job)
        try:
            old = retained.get(field)
            terminal = (self._tracking_stopped(retained) if field == 'tracking_disposition'
                        else retained.get('status') == 'abandoned')
            if not terminal or old == job.get(field): return prospective
            if not isinstance(old, dict): raise ValueError('Invalid retained disposition')
            if old.get('reason') != prospective[field]['reason']:
                raise StudioError('A retained disposition has a different reason; restart to inspect it')
            event, recorded_at = old.get('event_id'), old.get('recorded_at')
            if (type(event) is not str or re.fullmatch(r'[0-9a-f]{32}', event) is None
                    or type(recorded_at) not in (int, float) or not math.isfinite(recorded_at)):
                raise ValueError('Invalid retained event identity')
            disposition = copy.deepcopy(prospective[field])
            disposition.update(event_id=event, recorded_at=recorded_at)
            if 'history' in disposition:
                disposition['history'][-1] = {k: v for k, v in disposition.items() if k != 'history'}
            candidate = dict(prospective, **{field: disposition})
            expected = {k: v for k, v in candidate.items() if k != 'graph'}
            # Compare JSON types as well as values (True must not equal 1).
            if json.dumps(retained, sort_keys=True, allow_nan=False) != json.dumps(expected, sort_keys=True, allow_nan=False):
                raise StudioError('Retained disposition state changed; restart to inspect it')
            return candidate
        except (ValueError, TypeError, RecursionError, UnicodeError, OverflowError) as exc:
            if isinstance(exc, StudioError): raise
            raise StudioError('Retained disposition state is invalid; restart to inspect it') from exc

    def _acknowledge_loaded_operator_disposition(self, job, field):
        """An explicit same-reason retry after restart must cross the barriers once.

        Preserve loaded event/history identity, including legacy entries. The
        existing command lock serializes acknowledgment; a failed publication
        leaves the marker for another explicit retry, even after replacement.
        """
        key = (job['id'], field)
        if key not in self._loaded_operator_dispositions: return
        retained = self._read_operator_state(job)
        state = self._loaded_operator_dispositions[key]
        if (json.dumps(retained, sort_keys=True, allow_nan=False) != json.dumps(state, sort_keys=True, allow_nan=False)
                or json.dumps(job.get(field), sort_keys=True, allow_nan=False) != json.dumps(state.get(field), sort_keys=True, allow_nan=False)):
            raise StudioError('Retained disposition state changed; restart to inspect it')
        # Startup output indexing and legacy backend defaults belong to the live
        # view, not the retained disposition receipt this explicit call confirms.
        self._write_observation_state(self._job_directory(job['id']) / 'state.json', state)
        self._loaded_operator_dispositions.pop(key)

    def stop_tracking(self, job_id, reason):
        if type(reason) is not str: raise StudioError("Stop-tracking reason must be text")
        reason = reason.strip()
        if not reason: raise StudioError("Stop-tracking reason is required")
        if len(reason) > 1000: raise StudioError("Stop-tracking reason must be at most 1000 characters")
        with self.lock:
            job = self.jobs.get(job_id)
            if not job: raise StudioError("Unknown job")
            disposition = job.get("tracking_disposition")
            if self._tracking_stopped(job):
                if disposition.get("reason") != reason: raise StudioError("Tracking was already stopped with a different reason")
                self._acknowledge_loaded_operator_disposition(job, 'tracking_disposition')
                return self.public(job)
            error = self._stop_tracking_error(job)
            if error: raise StudioError(error)
            recorded = {"status": "stopped", "reason": reason, "recorded_at": time.time(), "event_id": uuid.uuid4().hex}
            history = self._tracking_history(job) if isinstance(job.get("tracking_disposition"), dict) else []
            disposition = dict(recorded)
            if history: disposition["history"] = history + [dict(recorded)]
            prospective = dict(job); prospective["tracking_disposition"] = disposition
            prospective = self._retained_operator_disposition(job, prospective, 'tracking_disposition')
            self._write_observation_state(self._job_directory(job_id) / "state.json", {k: v for k, v in prospective.items() if k != "graph"})
            job["tracking_disposition"] = prospective['tracking_disposition']; _bump_jobs(self)
            self._loaded_operator_dispositions.pop((job_id, 'tracking_disposition'), None)
            return self.public(job)

    @staticmethod
    def _reconcile_landed_marker_removal(state_path, state, job):
        """Drop a stale owner marker from live memory when a failed Resume demonstrably replaced state (#940).

        A parent-directory failure after replacement leaves the markerless
        prospective state on disk while live memory still hides the job. When
        the parsed on-disk state equals the prospective state, only the
        acknowledgement bit converges to disk truth; status, disposition and
        queueing still await an explicit retry, and the caller re-raises.
        A failure while reading back is swallowed so the caller re-raises the original publication error.
        """
        if "put_away_at" not in job: return False
        try: landed = read_json(state_path, None) == state
        except Exception: return False
        if not landed: return False
        job.pop("put_away_at", None)
        return True

    def _resume_tracking(self, job):
        self.require_worker_observation()
        error = Studio._observation_error(job)
        if error: raise StudioError(error)
        history = self._tracking_history(job)
        resumed = dict(job["tracking_disposition"])
        resumed.update(status="resumed")
        resumed["history"] = history + [{"status": "resumed", "recorded_at": time.time()}]
        prospective = dict(job)
        prospective.update(status="queued", message="Queued to resume observation of retained prompt IDs; no image will be resubmitted.", tracking_disposition=resumed)
        # A successful explicit Resume re-opens the problem: drop the owner
        # put-away marker from the prospective state so a later failed,
        # partial or uncertain outcome surfaces unacknowledged again.
        prospective.pop("put_away_at", None)
        # Keep the live stop disposition until the supported publication barriers pass.
        state_path = self._job_directory(job["id"]) / "state.json"
        state = {k: v for k, v in prospective.items() if k != "graph"}
        try:
            self._write_observation_state(state_path, state)
        except Exception:
            self._reconcile_landed_marker_removal(state_path, state, job)
            raise
        job.update(status=prospective["status"], message=prospective["message"], tracking_disposition=resumed)
        job.pop("put_away_at", None); _bump_jobs(self)
        self.queue.put(("observe", job["id"]))
        return self.public(job)

    def abandon_job(self, job_id, reason, acknowledge_unknown=False):
        """Record a terminal local disposition, not remote cancellation or success."""
        if not isinstance(reason, str) or not reason.strip() or len(reason) > 1000:
            raise StudioError("Give an abandonment reason of 1 to 1000 characters")
        reason = reason.strip()
        with self.lock:
            job = self.jobs.get(job_id)
            if not job: raise StudioError("Unknown job")
            recorded = job.get("abandonment")
            if job.get("status") == "abandoned" and isinstance(recorded, dict):
                if recorded.get("reason") != reason: raise StudioError("This job already has a retained abandonment reason")
                self._acknowledge_loaded_operator_disposition(job, 'abandonment')
                return self.public(job)
            if not submission_evidence.abandonable(job):
                raise StudioError("Only inactive jobs without prompt IDs can be abandoned; known prompts use Stop tracking")
            never_sent = submission_evidence.never_submitted(job)
            if not never_sent and acknowledge_unknown is not True:
                raise StudioError("Acknowledge that the remote outcome is unknown and no remote work will be cancelled")
            disposition = {"basis": "never_submitted" if never_sent else "outcome_unknown", "reason": reason,
                           "recorded_at": time.time(), "event_id": uuid.uuid4().hex,
                           "acknowledged_unknown": not never_sent, "remote_cancelled": False}
            message = ("Abandoned locally before submission. Recipe and reservations are retained." if never_sent else
                       "Abandoned locally; the remote outcome remains unknown. No remote work was cancelled. Receipts and reservations are retained.")
            prospective = dict(job, status="abandoned", message=message, abandonment=disposition)
            # Commit one complete disposition before mutating memory. Keep the exact
            # recipe, workflow and pending marker; failure leaves the job recoverable.
            prospective = self._retained_operator_disposition(job, prospective, 'abandonment')
            self._write_observation_state(self._job_directory(job_id) / "state.json", {k: v for k, v in prospective.items() if k != "graph"})
            job.update(status="abandoned", message=message, abandonment=prospective['abandonment']); _bump_jobs(self)
            self._loaded_operator_dispositions.pop((job_id, 'abandonment'), None)
            return self.public(job)

    def cancel_job(self, job_id):
        """Owner cancel (#1138). Settles a job the worker has not started; otherwise records a request the worker resolves.

        Double requests return the open record. The worker, not this thread, talks to ComfyUI for a started job, so
        a cancel cannot race its submission or observation; nothing is ever resubmitted."""
        with self.lock:
            job = self.jobs.get(job_id)
            if not job: raise StudioError("Unknown job")
            if job.get("status") == "cancelled" or job_cancel.pending(self, job): return self.public(job)
            error = job_cancel.blocked(self, job)
            if error: raise StudioError(error)
            now = time.time(); record = job_cancel.new_record(job, now)
            if job_cancel.not_started(job):
                record.update(state="cancelled", resolved_at=now, note="Removed from the Studio queue before submission; nothing was sent to ComfyUI.")
                prospective = dict(job, status="cancelled", message=job_cancel.not_started_message(), cancellation=record, finished_at=now)
                self._write_observation_state(self._job_directory(job_id) / "state.json", {k: v for k, v in prospective.items() if k != "graph"})
                job.update(status=prospective["status"], message=prospective["message"], cancellation=record, finished_at=now); _bump_jobs(self)
                return self.public(job)
            # The worker owns this job's state file; the request gets its own durable receipt.
            self._write_json_atomic(self._job_directory(job_id) / job_cancel.REQUEST_FILE, record)
            self.cancel_requests[job_id] = record; _bump_jobs(self)
            return self.public(job)

    ACTIVE_JOB_STATUSES = ("queued", "waiting", "submitting", "running")
    PUT_AWAY_STATUSES = ("failed", "partial", "uncertain", "abandoned")

    @staticmethod
    def _put_away_error(job):
        status = job.get("status")
        if status not in Studio.PUT_AWAY_STATUSES: return "Only a failed, partial, uncertain or abandoned job can be put away"
        if "pending_submission" in job and status != "abandoned": return "A submission outcome is still unknown; resolve or abandon it before putting it away"
        if status == "uncertain" and not Studio._tracking_stopped(job): return "Stop tracking this uncertain job before putting it away; its resume path stays open until then"
        return None

    def put_away_job(self, job_id, put_away):
        """Hide or restore a settled problem record (#940).

        Only `put_away_at` changes: status, message, reservations, prompt IDs, outputs and
        tracking stay exactly as recorded, and nothing is queued, submitted or resumed.
        """
        if type(put_away) is not bool: raise StudioError("put_away must be true or false")
        with self.lock:
            job = self.jobs.get(job_id)
            if not job: raise StudioError("Unknown job")
            if put_away == ("put_away_at" in job): return self.public(job)
            if put_away:
                error = self._put_away_error(job)
                if error: raise StudioError(error)
                prospective = dict(job, put_away_at=time.time())
            else:
                # An active job's record belongs to the worker until it settles again.
                if job.get("status") in self.ACTIVE_JOB_STATUSES: raise StudioError("This job is queued or being observed; wait for it to settle")
                prospective = {k: v for k, v in job.items() if k != "put_away_at"}
            self._write_observation_state(self._job_directory(job_id) / "state.json", {k: v for k, v in prospective.items() if k != "graph"})
            if put_away: job["put_away_at"] = prospective["put_away_at"]
            else: job.pop("put_away_at", None)
            _bump_jobs(self)
            # This successful state publication also includes any loaded disposition.
            self._loaded_operator_dispositions.pop((job_id, 'tracking_disposition'), None)
            self._loaded_operator_dispositions.pop((job_id, 'abandonment'), None)
            return self.public(job)

    @staticmethod
    def _read_job_record(path):
        if path.stat().st_size > MAX_JOB_RECORD_BYTES: raise ValueError("Run record exceeds the size limit")
        with path.open('rb') as stream: raw = stream.read(MAX_JOB_RECORD_BYTES + 1)
        if len(raw) > MAX_JOB_RECORD_BYTES: raise ValueError("Run record exceeds the size limit")
        record = json.loads(raw.decode('utf-8'))
        if not isinstance(record, dict): raise ValueError("Expected a JSON object")
        # Iterator stack bounds auxiliary memory by depth, even for wide workflow graphs.
        stack = [iter((record,))]
        while stack:
            try: value = next(stack[-1])
            except StopIteration: stack.pop(); continue
            if isinstance(value, (dict, list)):
                if len(stack) > MAX_JOB_RECORD_DEPTH: raise ValueError("Run record exceeds the nesting limit")
                stack.append(iter(value.values() if isinstance(value, dict) else value))
        return record

    @staticmethod
    def _validate_job_record(data):
        for key, kind in (('status', str), ('preset_id', str), ('controls', dict), ('batch_count', int), ('graph_path', str), ('created_at', (int, float))):
            if key not in data or isinstance(data[key], bool) or not isinstance(data[key], kind): raise ValueError(f"Invalid or missing {key}")
        if not data['status'] or not data['preset_id'] or data['batch_count'] < 0 or not math.isfinite(data['created_at']): raise ValueError("Invalid job status, recipe or creation time")
        for key, kind in (('prompt_ids', str), ('submissions', dict), ('outputs', dict), ('references', dict), ('parent_assets', str)):
            if key in data and (not isinstance(data[key], list) or any(not isinstance(item, kind) for item in data[key])): raise ValueError(f"Invalid {key}")
        for key in ('tracking_disposition', 'abandonment', 'pending_submission', 'cancellation'):
            if key in data and not isinstance(data[key], dict): raise ValueError(f"Invalid {key}")
        for key in ('comfy_root', 'comfy_url', 'operation', 'project_id', 'preset_name'):
            if key in data and not isinstance(data[key], str): raise ValueError(f"Invalid {key}")
        output_key = {'asset.import': 'uploaded_file', tiles.OPERATION: 'run_file', parallax.OPERATION: 'run_file', sheet_figures.OPERATION: 'run_file', part_edit.OPERATION: 'run_file',
                      'native.articulated-prop.v1': 'native_path', 'native.av-preview.v1': 'native_path', 'native.voice-baseline.v1': 'native_path',
                      'native.procedural-asset.v1': 'native_path'}.get(data.get('operation'))
        if output_key and any(not isinstance(output.get(output_key), str) for output in data.get('outputs', [])): raise ValueError(f"Invalid output {output_key}")

    @classmethod
    def _read_run_records(cls, state_path):
        # Pure and thread-safe (no self, no writes): [(path, record, error, aliased)] for state.json then workflow.json, stopping at the first failure.
        parent = state_path.parent; real = None; out = []
        for path in (state_path, parent / "workflow.json"):
            try:
                if parent.is_symlink() or path.is_symlink() or path.resolve().parent != (real := real or parent.resolve()):
                    out.append((path, None, ValueError('Retained run records must not redirect through filesystem aliases'), True)); break
                out.append((path, cls._read_job_record(path), None, False))
            except _RECORD_ERRORS as exc: out.append((path, None, exc, False)); break
        return out

    LOAD_WORKERS = 8

    def _load_jobs(self):
        private_runs=self._private_directory('runs')
        paths=[*self.runs.glob('*/state.json'),*private_runs.glob('*/state.json')]
        duplicates={name for name,count in Counter(p.parent.name for p in paths).items() if count>1}
        read = lambda p: [] if p.parent.name in duplicates else self._read_run_records(p); roots = {}
        parallel = self.LOAD_WORKERS > 1 and len(paths) > 1 and threading.Thread.start is _THREAD_START
        # Phase A reads every run's records on a bounded pool; phase B applies them here in path order, so duplicates, placeholders and restart rewrites match the serial loader.
        with ThreadPoolExecutor(self.LOAD_WORKERS) if parallel else nullcontext() as pool:
          for state_path, results in zip(paths, pool.map(read, paths) if parallel else map(read, paths)):
            classification='private' if state_path.parent.parent==private_runs or state_path.parent.name in duplicates else 'regular'
            data = {}; path = state_path
            try:
                if state_path.parent.name in duplicates:raise ValueError('Duplicate job ID in regular and private storage; inspect both retained folders')
                for path, record, error, aliased in results:
                    if aliased: classification='private'
                    if error: raise error
                    if path == state_path:
                        data = record
                        if privacy_scope.normalize(data.get('privacy','regular'))!=classification:raise ValueError('Job privacy does not match its run folder')
                        directory = self._job_directory(data.get("id"),classification,roots)
                        if data['id'] != state_path.parent.name or directory != state_path.parent: raise ValueError("Job ID does not match its run folder")
                        if data['id'] in self.jobs: raise ValueError("Duplicate job ID")
                    else: graph = record
                path = state_path
                self._validate_job_record(data)
            except _RECORD_ERRORS as exc:
                # An explicit private or malformed classification never becomes a
                # public placeholder, even if somebody moved its retained folder.
                if data.get('privacy','regular') != 'regular': classification='private'
                reason = f"{path.name}: {exc}"; known = data.get("prompt_ids")
                ids = [i for i in known if isinstance(i, str)] if isinstance(known, list) else []
                # Missing evidence collections cannot prove non-submission or authorize a disposition.
                self.jobs[state_path.parent.name] = {"id": state_path.parent.name, "status": "uncertain", "created_at": 0,
                    **({'privacy':'private'} if classification=='private' else {}),
                    "preset_name": "Unreadable run record", "controls": {}, "outputs": [], "run_path": str(state_path.parent),
                    "record_error": reason, "message": f"The run record could not be read ({reason}). Nothing was resubmitted." + (f" Known ComfyUI prompt IDs: {', '.join(ids[:8])}." if ids else "") + f" Inspect experiments/{state_path.parent.relative_to(self.experiments).as_posix()}/ before deleting it."}
                continue
            defaults = {key: value for key, value in (('comfy_root', str(self.comfy_root)), ('comfy_url', self.comfy_url)) if key not in data}
            state_written = False
            data["graph"] = graph
            data.setdefault('comfy_root', str(self.comfy_root))
            data.setdefault('comfy_url', self.comfy_url)
            if data.get("status") in ("queued", "waiting", "submitting", "running", "uncertain"):
                if submission_evidence.never_submitted(data):
                    data["status"] = "not_submitted"
                    data["message"] = "Restarted before submission. Resume the owning experiment explicitly, or retain the recipe and abandon this local job. Nothing was submitted on restart."
                else:
                    data["status"] = "uncertain"
                    data["message"] = "Restarted while remote job state was unknown; use Resume observation for known prompt IDs. It was not resubmitted."
                if "pending_submission" in data and data.get("prompt_ids"):
                    # Restarting a mixed observation must not normalize or
                    # reconstruct its retained recipe/workflow source files.
                    data["message"] = "Restarted with a mixed batch; check known batch receipts or explicitly record a local disposition. The unknown submission was not repeated."
                    self._write_json_atomic(state_path, {k: v for k, v in data.items() if k != "graph"})
                else:
                    self._save(data)
                state_written = True
            if job_cancel.reconcile_restart(data, state_path.parent):
                self._write_json_atomic(state_path, {k: v for k, v in data.items() if k != "graph"})
                state_written = True
            fields = (['tracking_disposition'] if self._tracking_stopped(data) else [])
            if data.get('status') == 'abandoned' and isinstance(data.get('abandonment'), dict): fields.append('abandonment')
            if fields:
                retained = {k: v for k, v in data.items() if k != 'graph'}
                if not state_written:
                    for name in defaults: retained.pop(name, None)
                for field in fields: self._loaded_operator_dispositions[(data['id'], field)] = copy.deepcopy(retained)
            self.jobs[data["id"]] = data

    def _request(self, path, method="GET", data=None, timeout=15, base_url=None, allow_empty=False):
        body = json.dumps(data).encode() if data is not None else None
        req = Request((base_url or self.comfy_url) + path, data=body, method=method, headers={"Content-Type": "application/json"} if body else {})
        with urlopen(req, timeout=timeout) as response:
            raw = response.read()
            if allow_empty and not raw.strip(): return None
            return json.loads(raw.decode())

    def identity(self):
        return {"app": "local-asset-studio", "workspace": str(self.root), "version": "production-workspace-1"}

    def node_info(self, refresh=False):
        with self._schema_lock:
            if refresh or self._schema is None or time.monotonic() - self._schema_at > 120:
                info = self._request("/object_info", timeout=8)
                if not isinstance(info, dict): raise StudioError("Invalid ComfyUI node schema")
                self._schema = info; self._schema_at = time.monotonic()
            return self._schema

    def worker_available(self):
        worker = getattr(self, 'worker', None)
        return worker is None or worker.ident is None or worker.is_alive()

    def require_worker_observation(self):
        # Known-prompt observation uses the shared worker without requesting
        # admission for a new reservation, submission or inference call.
        if not Studio.worker_available(self):
            raise StudioError('Studio worker is unavailable. Restart Studio; no work was queued or reserved.')

    def require_worker(self):
        if getattr(self, "reference_jobs", None): self.reference_jobs.require_available()
        # Preserve pre-start/offline fixture behavior; new work never replaces a
        # dead worker or silently replays its queue.
        self.require_worker_observation()
        if getattr(self, 'backends', None) is not None:
            # Job and reservation callers retain this lock through registration.
            # The shared-state check reads a bounded local file, never an endpoint.
            with self.lock:
                try:self.backends.require_work_admission()
                except backend_state.StateError as exc:raise StudioError(str(exc)) from exc

    def public_worker_failure(self):
        failure = copy.deepcopy(self.worker_failure)
        if not isinstance(failure, dict): return failure
        job = self.jobs.get(failure.get('id'))
        if failure.get('privacy','regular') != 'regular' or isinstance(job,dict) and job.get('privacy','regular') != 'regular':
            return {'private':True, 'action':'private-work', 'durable':False,
                    'message':'A private work failure could not be saved. Open Private history to inspect it before restarting the Studio.'}
        return failure

    def health(self, refresh=False):
        worker_alive = self.worker_available()
        worker_failure = self.public_worker_failure()
        try:
            stats = self._request("/system_stats", timeout=3)
            try: info = self.node_info(refresh); info_available = isinstance(info, dict)
            except (URLError, HTTPError, TimeoutError, OSError, json.JSONDecodeError, UnicodeError): info, info_available = {}, False
            missing = {}; observations = {}; pin_warnings = {}; fingerprints = self.model_fingerprints()
            assets = self.library.manifest().get('assets', [])
            from model_requirements import model_selection
            for preset in self.catalog()["presets"]:
                try:
                    graph, _ = self.graph_for(preset)
                    for requirement in self.preset_requirements(preset, graph, assets=assets, observations=observations, fingerprints=fingerprints):
                        if requirement.get('pin_mismatch'): pin_warnings.setdefault(preset.get('id'), []).append(requirement['file'])
                        if requirement['present'] is not True or requirement.get('pin_conflict'):
                            label = requirement['file'] if requirement['present'] is False else 'Unresolved dependency: ' + requirement['file'] + ' — ' + requirement['note']
                            missing.setdefault(preset.get('id'), []).append(label)
                    # One endpoint's schema cannot speak for another backend family.
                    if hasattr(self, 'backends') and preset.get('backend_id', 'primary') != self.backends.active: continue
                    for node in graph.values():
                        class_info = info.get(node.get("class_type"), {})
                        if info_available and node.get("class_type") not in info:
                            missing.setdefault(preset.get("id"), []).append(f"node class {node.get('class_type')}")
                            continue
                        options = (class_info.get("input", {}).get("required", {}) | class_info.get("input", {}).get("optional", {}))
                        for field, value in node.get("inputs", {}).items():
                            choice = options.get(field)
                            enum = choice[0] if isinstance(choice, list) and choice and isinstance(choice[0], list) else choice[1].get("options") if isinstance(choice, list) and len(choice) > 1 and isinstance(choice[1], dict) and choice[0] == "COMBO" else None
                            if (field.endswith("_name") or model_selection(node.get("class_type"), field, value)) and isinstance(value, str) and isinstance(enum, list) and value not in enum:
                                missing.setdefault(preset.get("id"), []).append(value)
                except (ValueError, OSError, AttributeError, TypeError) as exc:
                    missing.setdefault(preset.get('id'), []).append('Dependency inspection unavailable: ' + str(exc)[:250])
            missing = {key: list(dict.fromkeys(values)) for key, values in missing.items()}
            return {"app": "local-asset-studio", "workspace": str(self.root), "online": True, "schema_available": info_available, "missing_models": missing, "pin_mismatch": pin_warnings, "system": stats.get("system", {}), "devices": stats.get("devices", []), "comfy_url": self.comfy_url, "worker_alive": worker_alive, "degraded": not worker_alive or worker_failure is not None, "worker_failure": worker_failure, "recovery": self.runtime_recovery.snapshot(), "build": self.build, "host_commit": self.host_commit_reading(),"gpu_memory": self.gpu_memory_reading(), "vram_guard": self.vram_guard_status(), "cache_release": self.cache_release_status(), "config_warnings": list(self.config_warnings)}
        except (URLError, HTTPError, TimeoutError, OSError, json.JSONDecodeError, UnicodeError): return {"app": "local-asset-studio", "workspace": str(self.root), "online": False, "missing_models": {}, "pin_mismatch": {}, "worker_alive": worker_alive, "degraded": not worker_alive or worker_failure is not None, "worker_failure": worker_failure, "recovery": self.runtime_recovery.snapshot(), "build": self.build, "host_commit": self.host_commit_reading(),"gpu_memory": self.gpu_memory_reading(), "cache_release": self.cache_release_status(), "config_warnings": list(self.config_warnings)}

    def model_fingerprints(self):
        # Read-only view of production preflight's digest cache; readiness never hashes.
        try: cache = read_json(self.root/'.runtime/model-fingerprints.json', {})
        except ValueError: cache = {}
        return cache if isinstance(cache, dict) else {}

    def inspect_preset(self, preset_id, graph=None):
        preset = self.preset(preset_id)
        if graph is None: graph, _ = self.graph_for(preset)
        return {"id": preset_id, "requirements": self.preset_requirements(preset, graph, fingerprints=self.model_fingerprints()),
                "nodes": [{"id": key, "type": node.get("class_type")} for key, node in graph.items()], "graph": graph}

    def preset_requirements(self, preset, graph, *, assets=None, observations=None, fingerprints=None):
        from model_requirements import requirements
        model_root = self.library.models; comfy = self.library.comfy
        if hasattr(self, 'backends'):
            profile = self.backends.profiles[preset.get('backend_id', 'primary')]; model_root = self.backends.models_root(profile); comfy = profile['root']
        return requirements(self.library, preset, graph, model_root, assets=assets, observations=observations, fingerprints=fingerprints, extra=extra_model_paths.folders(comfy))

    def inspect_workflow(self, payload):
        data = payload.get("workflow") if isinstance(payload, dict) else None
        if not isinstance(data, dict): raise StudioError("A ComfyUI JSON object is required")
        classes, models, aliases = [], set(), set()
        visual = isinstance(data.get("nodes"), list)
        groups = [data]
        if visual:
            definitions = data.get("definitions", {}); subgraphs = definitions.get("subgraphs", []) if isinstance(definitions, dict) else None
            if not isinstance(subgraphs, list): raise StudioError("Invalid workflow subgraph")
            groups += subgraphs
            # A subgraph id becomes a node type alias; an unhashable id once escaped do_POST as TypeError.
            if any(isinstance(g, dict) and g.get("id") is not None and not isinstance(g.get("id"), (str, int)) for g in groups): raise StudioError("Invalid workflow subgraph")
            aliases = {g.get("id") for g in groups if isinstance(g, dict)}
        def filenames(value, depth=0):
            if depth > 25: raise StudioError("Workflow nesting is too deep")
            if isinstance(value, str) and value.lower().endswith((".safetensors", ".gguf", ".pt", ".pth", ".onnx")):
                models.add(value.replace("\\", "/"))
            elif isinstance(value, list):
                for item in value: filenames(item, depth + 1)
            elif isinstance(value, dict):
                for item in value.values(): filenames(item, depth + 1)
        for group in groups:
            if not isinstance(group, dict): raise StudioError("Invalid workflow subgraph")
            nodes = group.get("nodes", []) if visual else group.values()
            if visual and not isinstance(nodes, list): raise StudioError("Invalid workflow subgraph")
            for item in nodes:
                if not isinstance(item, dict): continue
                kind = item.get("type") if visual else item.get("class_type")
                if not isinstance(kind, str): continue
                classes.append(kind)
                if len(classes) > 2000: raise StudioError("Workflow exceeds 2000 nodes")
                filenames(item.get("widgets_values", []) if visual else item.get("inputs", {}))
        if not classes: raise StudioError("No ComfyUI nodes found")
        try: info = self.node_info(); available = True
        except (URLError, OSError, ValueError): info = {}; available = False
        ui_only = {"Note", "MarkdownNote", "Reroute", "PrimitiveNode", "PrimitiveBoolean", "PrimitiveFloat", "PrimitiveInt"}
        missing_nodes = sorted(set(classes) - set(info) - aliases - ui_only) if available else []
        inventory = self.library.snapshot()["inventory"]
        names = {m["file"].split("/", 1)[-1] for m in inventory} | {Path(m["file"]).name for m in inventory}
        return {"format": "Visual workflow" if visual else "API graph", "node_count": len(classes), "missing_nodes": missing_nodes,
                "models": sorted(models), "missing_models": sorted(m for m in models if m not in names), "schema_available": available,
                "note": "Static dependency inspection only. No graph was run or code installed. Bypassed nodes are included; filenames selected dynamically may be absent." if available else "ComfyUI is offline: missing node status is unknown. Model filenames were inspected locally; nothing was run."}

    def _wait_for_queue(self, base_url=None, stop=None):
        # The single pre-submit gate for every generation path: a job that raced a GPU lease is never posted.
        lease = getattr(self, "gpu_lease", None)
        refusal = lease.refusal() if lease else None
        if refusal: raise QueueWaitUnavailable(refusal)
        deadline = time.monotonic() + PRE_SUBMIT_QUEUE_WAIT_SECONDS
        while True:
            if stop is not None and stop(): return False   # an owner cancel ends the wait; the caller settles it
            remaining = deadline - time.monotonic()
            if remaining <= 0: raise QueueWaitUnavailable("ComfyUI's queue is still busy or its idle check expired")
            try: data = self._request("/queue", timeout=min(10, remaining), base_url=base_url)
            except (URLError, HTTPError, TimeoutError, OSError, ValueError, UnicodeError, HTTPException) as exc:
                raise QueueWaitUnavailable("Could not inspect ComfyUI's queue: " + str(exc)[:250]) from exc
            # Missing/invalid collections are not evidence that the queue is idle.
            if not isinstance(data, dict) or any(type(data.get(key)) is not list for key in ("queue_running", "queue_pending")):
                raise QueueWaitUnavailable("Could not inspect ComfyUI's queue: invalid queue response")
            remaining = deadline - time.monotonic()
            if remaining <= 0: raise QueueWaitUnavailable("ComfyUI's queue idle check expired")
            if not data["queue_running"] and not data["queue_pending"]: return
            time.sleep(min(2, remaining))

    def record_job_failure(self, job, exc):
        """Unexpected local failure cannot certify an unobserved remote outcome."""
        with self.lock:
            # A failed persistence of the pre-submit queue timeout still proves no POST.
            if job.get('status') == 'not_submitted' and submission_evidence.never_submitted(job):
                self._save(job); return
            if job.get('status') not in ('abandoned', 'completed', 'partial', 'failed', 'cancelled'):
                uncertain = 'pending_submission' in job or bool(job.get('prompt_ids')) or bool(job.get('submissions'))
                locked = not uncertain and submission_evidence.never_submitted(job) and self._run_folder_lock(job, exc)
                job['status'] = 'uncertain' if uncertain else 'failed'
                # Keep the 'could not be saved durably' explanation: it tells the owner the record on disk is behind (#1774 review).
                if not (uncertain and 'could not be saved durably' in str(job.get('message', ''))):
                    job['message'] = ('Local processing failed; remote outcome requires inspection. Nothing was resubmitted: ' if uncertain else 'Generation failed before submission: ') + str(exc)[:300]
                if locked: job['failure'] = {'kind': 'record_write_locked', 'title': "The Studio could not write this job's record", 'summary': "Another program had the run folder's file open. Nothing was sent to ComfyUI.", 'action': 'Safe to generate again with the same settings.', 'detail': str(exc)[:300]}
            self._save(job)
        job_cancel.finish(self, job)

    def _run_folder_lock(self, job, exc):
        """A transient Windows refusal on a file inside this job's own run folder (another program held it open)."""
        if not file_replace.transient(exc) or not isinstance(job.get('id'), str): return False
        folder = self._job_directory(job['id'])
        return any(isinstance(name, (str, Path)) and Path(name).parent == folder for name in (exc.filename, getattr(exc, 'filename2', None)))

    def cache_release_status(self):
        idle = time.monotonic() - self._last_activity
        return {**self.cache_release, "idle_minutes": self.idle_release_minutes, "idle_seconds": round(idle, 1), "pending": self.idle_release_minutes > 0 and not self._released_since_activity}

    def _idle_tick(self):
        """Release ComfyUI's model cache once per idle stretch: only after the configured idle time, only on an idle ComfyUI queue."""
        if self.idle_release_minutes <= 0 or self._released_since_activity: return False
        if time.monotonic() - self._last_activity < self.idle_release_minutes * 60: return False
        backends = getattr(self, 'backends', None)
        if backends is not None and (getattr(backends, 'busy', False) or getattr(backends, 'active', 'primary') != 'primary'): return False
        # The release's own transient (-14.7 GiB measured on qwen21, #1167) must not be what exhausts commit: check headroom first,
        # post nothing at or below the floor, and look again on the next tick. An unreadable counter is not evidence of room.
        reading = self.host_commit_reading(refresh=True); available = reading.get('available_bytes')
        if commit_release_blocked(available):
            measured = f'{available / 1024**3:.1f} GiB of commit headroom' if isinstance(available, int) else 'commit headroom unknown (' + str(reading.get('unknown_reason') or 'no reading')[:120] + ')'
            self.cache_release["last_error"] = 'skipped with ' + measured + ': ' + COMMIT_RELEASE_FLOOR_NOTE; return False
        # Pin both calls to the endpoint checked here: a switch that activates another backend mid-tick retargets comfy_url.
        url = self.comfy_url
        try:
            queue = self._request("/queue", timeout=5, base_url=url)
            if not isinstance(queue, dict) or any(type(queue.get(key)) is not list or queue.get(key) for key in ("queue_running", "queue_pending")): return False
            self._request("/free", method="POST", data={"unload_models": True, "free_memory": True}, timeout=60, allow_empty=True, base_url=url)
        except (URLError, HTTPError, TimeoutError, OSError, ValueError, json.JSONDecodeError) as exc:
            self.cache_release["last_error"] = str(exc)[:200]; self._released_since_activity = True; return False
        self._released_since_activity = True; self._resident = None
        self.cache_release.update(count=self.cache_release["count"] + 1, last_at=time.time(), last_error=None)
        return True

    def _work(self):
        while True:
            try: action, job_id = self.queue.get(timeout=30); self._worker_busy = True
            except Empty:
                try: self._idle_tick()
                except Exception: pass
                continue
            self._last_activity = time.monotonic(); self._released_since_activity = False
            mixed_request = None
            job = None
            try:
                if action == "observe-mixed": job_id, mixed_request = job_id
                if action == "reference-analysis": self.reference_jobs.run(job_id)
                elif action == 'production':
                    if getattr(self, "reference_jobs", None): self.reference_jobs.require_available()
                    self.production.run(job_id)
                else:
                    job = self.jobs.get(job_id)
                    if job:
                        if action == "observe-mixed": mixed_batch.run(self, job_id, mixed_request)
                        elif action == "observe": self._resume(job)
                        else: self._run(job)
            except Exception as exc:
                try:
                    if action == 'reference-analysis': self.reference_jobs.record_failure(job_id, exc)
                    elif action == 'production':
                        # Escaping here can be a failed job-state write after a POST.
                        # Only normal stage reconciliation can certify a terminal outcome.
                        self.production._mutate(job_id, status='uncertain', message='Coordinator processing or recording failed; inspect retained job evidence before new work: ' + str(exc)[:400])
                    elif job is not None:
                        if action == "observe-mixed": mixed_batch.record_failure(self, job, exc)
                        else: self.record_job_failure(job, exc)
                except Exception as recording_error:
                    # A disk/SQLite/diagnostic error must not end the only queue
                    # consumer. Keep one bounded, explicitly non-durable alert.
                    self.worker_failure = {'action': action, 'id': job_id, 'error': type(exc).__name__,
                                           'recording_error': str(recording_error)[:500], 'durable': False}
                    # Keep full internal evidence but never copy private identities,
                    # paths or exception text to shared health or stderr output.
                    if job is not None and job.get('privacy','regular') != 'regular':
                        self.worker_failure['privacy'] = job.get('privacy')
                    try: print('Studio worker could not persist failure:', self.public_worker_failure(), file=sys.stderr, flush=True)
                    except Exception: pass
            finally: self._worker_busy = False; self._last_activity = time.monotonic()   # the idle clock starts when the action ends, not when it was dequeued

    def _batch_graph(self, job, index, *, wildcard_files=None):
        graph = copy.deepcopy(job["graph"])
        bindings = job.get("seed_bindings")
        if bindings is None:
            preset = self.preset(job["preset_id"])
            bindings = ([preset["seed"]] if preset.get("seed") else []) + preset.get("bindings_extra", {}).get("seed", [])
        binding = bindings[0] if bindings else None
        seed = None
        if binding:
            try: base = graph[str(binding[0])]["inputs"][str(binding[1])]
            except (KeyError, TypeError, IndexError): raise StudioError("Preset has an invalid seed binding")
            seed = number(base, "seed", 0, 2**63 - 1, True) + index
            if seed > 2**63 - 1: raise StudioError("seed plus batch count exceeds supported range")
            for bound in bindings: self._bind(graph, bound, seed)
        self._expand_prompts(job, graph, seed, index, wildcard_files=wildcard_files)
        return graph, seed

    def _expand_prompts(self, job, graph, seed, index, *, wildcard_files=None):
        """Resolve prompt wildcards per batch member; controls keep the template."""
        bindings = job.get("prompt_bindings")
        if bindings is None:
            try: preset = self.preset(job["preset_id"])
            except StudioError: return
            bindings = {key: ([preset[key]] if preset.get(key) else []) + (preset.get("bindings_extra") or {}).get(key, []) for key in ("positive", "negative")}
        self._resolve_prompts(graph, bindings, seed, index, wildcard_files=wildcard_files)

    def _resolve_prompts(self, graph, bindings, seed, index, *, wildcard_files=None):
        rng = random.Random(f"{seed}:{index}")
        try: self._expand_bound_prompts(graph, bindings, rng, wildcard_files=wildcard_files)
        except ValueError as exc: raise StudioError(str(exc))

    def _expand_bound_prompts(self, graph, bindings, rng, *, wildcard_files=None):
        for key in ("positive", "negative"):
            for binding in bindings.get(key) or []:
                try: node, field = str(binding[0]), str(binding[1]); text = graph[node]["inputs"][field]
                except (KeyError, TypeError, IndexError): continue
                if not prompting.has_wildcards(text): continue
                graph[node]["inputs"][field] = prompting.expand(text, rng, self.root, wildcard_files=wildcard_files)

    def _config_number(self, key, raw, *, default, maximum=None):
        """A config number, including a numeric string. A bad value keeps the fail-safe default and is named on /api/health. Zero and below stay the documented off switch; above maximum clamps with no warning."""
        try: parsed = number(raw, key, -sys.float_info.max, sys.float_info.max)
        except StudioError as error:
            warning = f"{error}; keeping {default}"
            self.config_warnings.append(warning); print(warning, file=sys.stderr)
            return float(default)
        if parsed <= 0: return 0.0
        if maximum is not None and parsed > maximum: return float(maximum)
        return float(parsed)

    @staticmethod
    def _finite_number(value):
        return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)

    @staticmethod
    def _stopped_failure(card_full):
        """A prompt ComfyUI was told to interrupt, when the Studio did not ask for it. Nothing in the recipe failed."""
        return {"kind": "stopped_outside", "title": "Stopped: the graphics card was short of room" if card_full else "Stopped before it finished",
                "summary": "The graphics card was short of room while this was running, and something outside the Studio stopped the run." if card_full
                    else "Something outside the Studio told ComfyUI to stop this run.",
                "action": ("Your recipe did not cause an error. Close other programs that use the graphics card (games, 3D tools, other AI tools), then run it again."
                    if card_full else "Your recipe did not cause an error. You can run it again."),
                "detail": "ComfyUI reported execution_interrupted. The Studio has no record of asking it to stop, and it was not sent again."}

    @staticmethod
    def _execution_failure(detail):
        """Turn a ComfyUI execution error into a cautious, user-facing diagnosis."""
        detail = detail if isinstance(detail, dict) else {}

        def text(name, limit):
            value = detail.get(name)
            return value.strip()[:limit] if isinstance(value, str) and value.strip() else ""

        node_type = text("node_type", 120)
        node_id = text("node_id", 80)
        exception_type = text("exception_type", 160)
        exception_message = text("exception_message", 450)
        combined = " ".join(value for value in (exception_type, exception_message) if value).lower()
        allocation = bool(re.search(r"bad allocation|out of memory|not enough memory|memory allocation|alloc(?:ation)?_failed|alloc_cpu|paging file|os error 1455", combined))
        # ComfyUI's own model cache can trip on the first load of a different model family in a session (IndexError in
        # free_memory before any sampling, #350: observed twice on 14 September 2026, the identical graph succeeded on retry).
        trace = detail.get("traceback")
        has_trace = isinstance(trace, list) and any(isinstance(line, str) and line.strip() for line in trace)
        trace_text = " ".join(line for line in trace if isinstance(line, str))[:6000].lower() if has_trace else ""
        # Only the distinctive signature counts: an IndexError whose traceback names free_memory. A loader's own IndexError (a
        # corrupt or incompatible file) stays a plain execution error, whatever the node is called.
        swap = "indexerror" in combined and "free_memory" in trace_text

        if swap:
            kind = "model_swap_fault"
            title = "ComfyUI model-swap fault"
            summary = f"ComfyUI failed inside its own model cache (free_memory is in the traceback) while running {node_type or 'a model node'}: the first load of a different model family in a session can trip this, and the recipe and the prompt are not the cause."
            action = "Run the same job again with the same seed: measured 14 September 2026, the identical graph succeeded on the retry. The original prompt was not retried automatically."
        elif allocation:
            kind = "memory_allocation"
            title = "Memory allocation failed"
            if re.search(r"defaultcpuallocator|alloc_cpu|paging file|os error 1455|commit", combined):
                summary = "ComfyUI could not allocate system memory while running the workflow. This is usually host-memory or commit pressure, not an invalid prompt."
                action = "Close other memory-heavy apps and retry only after host memory has recovered; if it repeats, lower the resolution or batch size. The original prompt was not retried automatically."
            elif re.search(r"cuda|hip|device|gpu|vram", combined):
                summary = "ComfyUI could not allocate GPU memory while running the workflow. This is usually VRAM or backend pressure, not an invalid prompt."
                action = "Release or restart ComfyUI memory, then retry with a smaller resolution, batch, or fewer active LoRAs. The original prompt was not retried automatically."
            else:
                summary = "ComfyUI could not allocate memory while running the workflow. This usually indicates GPU/VRAM pressure or a backend allocation problem, not an invalid prompt."
                action = "Release or restart ComfyUI memory, then retry with a smaller resolution, batch, or fewer active LoRAs. The original prompt was not retried automatically."
        else:
            kind = "execution_error"
            title = "ComfyUI execution failed"
            target = node_type or "the workflow"
            summary = f"ComfyUI reported an execution error in {target}. The recipe and prompt ID were retained so the engine detail can be investigated without resubmitting it."
            action = "Check the engine detail below and retry only after correcting the reported workflow or runtime issue. The original prompt was not retried automatically."

        result = {"kind": kind, "title": title, "summary": summary, "action": action,
                  "detail": exception_message or "No engine exception detail was returned."}
        if node_type: result["node_type"] = node_type
        if node_id: result["node_id"] = node_id
        if exception_type: result["exception_type"] = exception_type
        return result

    def _record_history_failure(self, job, submission, message):
        submission["status"] = "failed"
        # Same rule as pre-submit refusals and ComfyUI 400 rejections: earlier
        # completed members make the job partial, not failed. The failing
        # submission already reads "failed", so any "completed" receipt is an
        # earlier member; engine detail (job["failure"]) and finished outputs
        # are left untouched.
        submissions = job.get("submissions")
        completed = any(isinstance(s, dict) and s.get("status") == "completed" for s in submissions) if isinstance(submissions, list) else False
        job["status"] = "partial" if completed else "failed"; job["message"] = message
        self._stamp_finished(job); self._save_outcome(job)

    def _stamp_finished(self, job):
        """Terminal bookkeeping shared by engine errors, ComfyUI 400 rejections and pre-submit refusals."""
        started = job.get("started_at")
        finished = job.get("finished_at")
        if not self._finite_number(finished):
            finished = time.time()
            if self._finite_number(finished): job["finished_at"] = finished
        if self._finite_number(started) and self._finite_number(finished) and finished >= started and not self._finite_number(job.get("elapsed_seconds")):
            job["elapsed_seconds"] = finished - started

    def _run(self, job):
        if getattr(self, "reference_jobs", None): self.reference_jobs.require_available()
        with self.lock:
            if job.get('status') == 'cancelled': return   # the owner cancelled it before the worker reached it: nothing to send
            if job.get('status') not in ('queued', 'not_submitted') or not submission_evidence.never_submitted(job):
                raise StudioError('This job is not proven never submitted; reconcile retained evidence without replaying it')
            if self._cancel_checkpoint(job) or not self._backend_submission_ready(job):return
            job['started_at']=time.time()
            job["status"] = "waiting"; job["message"] = "Waiting for existing ComfyUI work"; self._save(job)
        try: return self._run_generation(job)
        finally:
            self._resource_observation_event('finish', job)
            job_cancel.finish(self, job)

    def _resource_observation_event(self, kind, job, **details):
        if job.get('privacy')=='private': return  # Optional shared telemetry does not publish private run identities.
        observer = getattr(self, 'resource_observations', None)
        if observer is None: return
        # Optional evidence cannot mutate the job or become submission/save authority.
        try: getattr(observer, kind)(job_resources.event_snapshot(kind, job, **details))
        except Exception: pass

    def _cancel_checkpoint(self, job):
        """Worker, before any new submission: an open owner cancel settles the job here (caller holds the lock)."""
        if job.get('status') == 'cancelled': return True
        if job_cancel.pickup(self, job) is None and not job_cancel.stop_pending(job): return False
        job_cancel.settle(self, job); return True

    def _backend_submission_ready(self, job, index=0):
        """Caller holds the lock; a newly blocked unsubmitted member leaves no local work hold."""
        try:self.backends.require_work_admission()
        except ValueError as exc:
            job['status']='partial' if job.get('prompt_ids') else 'failed'
            job['message']=str(exc)+'. No prompt was submitted for output '+str(index+1)+'.'
            self._stamp_finished(job);self._save(job);return False
        return True

    def _run_generation(self, job):
        try: self._wait_for_queue(job.get('comfy_url'), stop=lambda: job.get('id') in self.cancel_requests)
        except QueueWaitUnavailable as exc:
            with self.lock:
                if self._cancel_checkpoint(job): return
                job['status'] = 'not_submitted'
                recovery = 'Resume the owning experiment explicitly after checking the queue, or abandon this local job.' if job.get('project_id') else 'You can abandon this local job; its recipe is retained.'
                job['message'] = str(exc) + '. Nothing was submitted. No retry was queued. ' + recovery
                self._save(job)
            return
        for i in range(job["batch_count"]):
            with self.lock:
                if self._cancel_checkpoint(job): return
                if not self._backend_submission_ready(job,i):return
            try:
                # Building this member's graph is pre-submit too: a failure here sent nothing for it.
                graph, seed = self._batch_graph(job, i)
                try:preset=self.preset(job['preset_id'])
                except StudioError:preset={}
                continuation.validate(self, job, preset, graph, check_runtime=True)
                tiles.validate(self, job, preset, graph, job["batch_count"], check_runtime=True)
                parallax.validate(self, job, preset, graph, job["batch_count"], check_runtime=True)
                part_edit.validate(self, job, preset, graph, job["batch_count"], check_runtime=True)
                wan_capacity.enforce(graph)
                reading=self._pre_submit_commit_check(job, preset, graph, i)
            except (StudioError, ValueError, OSError) as exc:
                job['status']='partial' if job.get('prompt_ids') else 'failed';job['message']=str(exc)+'. No prompt was submitted for output '+str(i+1)+'.';self._stamp_finished(job);self._save(job);return
            if reading:
                job.setdefault('host_commit_readings',[]).append(dict(reading, phase='pre-submit', index=i, recorded_at=time.time()))
            self._evict_before_submit(job, graph, i)
            with self.lock:
                # Last point before the POST: a cancel that arrived during the wait or the eviction sends nothing.
                if self._cancel_checkpoint(job): return
                if not self._backend_submission_ready(job,i):return
                job["status"] = "submitting"; job["message"] = f"Submitting output {i + 1} of {job['batch_count']}"; job["pending_submission"] = {"index": i, "seed": seed, "graph": graph, "marked_at": time.time()}
                try: self._save(job, durable=True)
                except (OSError, ValueError) as exc:
                    # Fail safe (#1459): without a durable marker the POST is never sent.
                    job.pop("pending_submission", None); job["status"] = "partial" if job.get("prompt_ids") else "failed"
                    job["message"] = "The submission marker could not be saved durably (" + (str(exc) or type(exc).__name__)[:200] + "). No prompt was submitted for output " + str(i + 1) + "."
                    self._stamp_finished(job); self._save(job); return
            self._resource_observation_event('intent', job, index=i, graph=graph)
            try: response = self._request("/prompt", "POST", {"prompt": graph, "client_id": "asset-studio"}, timeout=30, base_url=job.get('comfy_url'))
            except HTTPError as exc:
                with exc:
                    if exc.code == 400:
                        try: details = json.loads(exc.read(65536))
                        except (ValueError, OSError): details = {}
                        if not isinstance(details, dict): details = {}  # a 400 is still a proven rejection whatever its body
                        job.pop("pending_submission", None)
                        # Earlier members completed (the loop only continues past a completed one): partial, as for a pre-submit refusal.
                        job["status"] = "partial" if job.get("prompt_ids") else "failed"
                        job["validation_errors"] = details.get("node_errors", {})
                        error = details.get("error", {})
                        detail = error.get("message", "Invalid workflow") if isinstance(error, dict) else str(error)
                        job["message"] = "ComfyUI rejected the workflow before queuing: " + detail[:400] + (". No prompt was submitted for output " + str(i + 1) + "." if job["status"] == "partial" else "")
                        self._stamp_finished(job); self._save(job); return
                    job["status"] = "uncertain"; job["message"] = "Submission outcome is uncertain and will not be retried automatically. ComfyUI said: " + _post_failure_detail(exc) + "."; self._save(job); return
            except (URLError, TimeoutError, OSError, json.JSONDecodeError, UnicodeDecodeError, HTTPException) as exc:
                job["status"] = "uncertain"; job["message"] = "Submission outcome is uncertain and will not be retried automatically. ComfyUI said: " + _post_failure_detail(exc) + "."; self._save(job); return
            prompt_id = response.get("prompt_id") if isinstance(response, dict) else None
            if not isinstance(response, dict) or not isinstance(prompt_id, str) or not prompt_id.strip():
                job['status']='uncertain';job['message']='No prompt ID was returned. Submission intent is retained and will not be retried. Response: '+(json.dumps(response, default=str)[:200] if isinstance(response, dict) else type(response).__name__);self._save(job);return
            self._resource_observation_event('accepted', job, index=i, prompt_id=prompt_id)
            submission = {"index": i, "prompt_id": prompt_id, "seed": seed, "graph": graph, "status": "observing"}
            job["prompt_ids"].append(prompt_id); job.setdefault("submissions", []).append(submission); job.pop("pending_submission", None); job["status"] = "running"; job["message"] = f"Generating output {i + 1} of {job['batch_count']}"
            try: self._save(job, durable=True)
            except (OSError, ValueError) as exc:
                # The prompt is queued: keep its receipt in memory, never treat the job as unsubmitted, never send another member (#1459).
                job["status"] = "uncertain"; job["message"] = "Prompt " + prompt_id[:80] + " was accepted, but its receipt could not be saved durably (" + (str(exc) or type(exc).__name__)[:200] + "). It will not be resubmitted; use Resume observation."
                try: self._save(job)
                except (OSError, ValueError): pass   # the durable marker on disk still restarts as uncertain, never not_submitted
                return
            if not self._wait_history(job, submission): return
        job["status"] = "completed"; job["message"] = "Complete"
        if job.get('gpu_spill'): job["message"] = self.spill_message(job)
        job['finished_at']=time.time();job['elapsed_seconds']=job['finished_at']-job['started_at'];self._save_outcome(job)
        part_edit.finish_after_run(self, job)
        tiles.finish_after_run(self, job)   # deterministic Pillow steps on a completed seam repaint; never a generation
        parallax.finish_after_run(self, job)   # bounded CPU handoff; the next generation does not wait for layer splitting

    def _prompt_listed(self, job, prompt_id):
        """True unless ComfyUI's queue proves the prompt is neither running nor pending; unreadable means listed."""
        try: data = self._request("/queue", timeout=10, base_url=job.get('comfy_url'))
        except (URLError, HTTPError, TimeoutError, OSError, ValueError, UnicodeError, HTTPException): return True
        if not isinstance(data, dict): return True
        for key in ("queue_running", "queue_pending"):
            entries = data.get(key)
            if not isinstance(entries, list): return True
            for entry in entries:
                if not isinstance(entry, (list, tuple)) or len(entry) < 2: return True  # unrecognized shape: assume listed
                if entry[1] == prompt_id: return True
        return False

    def _wait_history(self, job, submission):
        sampler = self._start_gpu_sampler(); commit = self._start_commit_sampler()
        try: return self._observe_history(job, submission, sampler)
        finally:
            if sampler is not None: sampler.stop()
            if commit is not None: self._record_host_commit(job, submission, commit)

    def _start_commit_sampler(self):
        """A host_memory.Sampler for this prompt's window (#302), or None. Never raises."""
        try: return host_memory.Sampler(GPU_SAMPLE_SECONDS).start()
        except Exception: return None

    def _record_host_commit(self, job, submission, sampler):
        """Keep the prompt window's commit peak and minimum headroom in job['host_commit_windows'] (#302), one entry per observed
        window, at most HOST_COMMIT_WINDOWS. Submission receipts stay untouched. Optional evidence: never raises."""
        try:
            sampler.stop(); window = sampler.take()
            if not window: return
            windows = job.setdefault('host_commit_windows', [])
            if len(windows) >= HOST_COMMIT_WINDOWS: return
            windows.append(dict(window, index=submission.get('index'), prompt_id=submission.get('prompt_id'), interval_seconds=GPU_SAMPLE_SECONDS))
            self._save(job)
        except Exception: pass

    def _observe_history(self, job, submission, sampler=None):
        prompt_id = submission["prompt_id"]
        deadline = time.monotonic() + HISTORY_OBSERVATION_SECONDS; empty_polls = 0; unlisted = 0; read_failures = 0; only_slow = True
        while time.monotonic() < deadline:
            with self.lock:
                if self._tracking_stopped(job): return False
                cancel = job_cancel.pickup(self, job) is not None and not job_cancel.interrupt_sent(job, prompt_id)
            # The owner's cancel is acted on here, by the thread that owns this prompt's observation.
            if cancel and job_cancel.act(self, job, submission): return False
            try:
                response = self._request("/history/" + quote(prompt_id, safe=''), timeout=15, base_url=job.get('comfy_url'))
                if not isinstance(response, dict): raise ValueError('Invalid history response')
                history = response.get(prompt_id)
                if history is not None and not isinstance(history, dict): raise ValueError('Invalid prompt history')
                if isinstance(history, dict) and (not isinstance(history.get('status', {}), dict) or not isinstance(history.get('outputs', {}), dict)): raise ValueError('Invalid prompt history')
            except (URLError, HTTPError, TimeoutError, OSError, ValueError, UnicodeError, HTTPException) as exc:
                # A read is safe to repeat (the prompt is never posted again), so one dropped poll does not end the batch; a ComfyUI
                # that stays unreadable still ends observation after a bounded number of reads, with the rest of the batch unsent.
                read_failures += 1; error = (str(exc) or type(exc).__name__)[:200]
                # A timeout means something accepted the connection and is busy (a model load, a scan of its output folder); a dead ComfyUI refuses at once.
                only_slow = only_slow and (isinstance(exc, TimeoutError) or isinstance(getattr(exc, "reason", None), TimeoutError))
                # Failures reset after any good read, so a flaky ComfyUI over the 4-hour window would grow this without bound.
                # Under the lock: HTTP handlers serialize this submission while the worker adds these keys (the backoff sleep stays outside).
                with self.lock:
                    kept = submission.setdefault("history_read_errors", [])
                    # A submission resumed from before the cap has a list but no count: seed from it, then trim it.
                    submission["history_read_error_count"] = submission.get("history_read_error_count", len(kept)) + 1
                    del kept[HISTORY_READ_ERRORS_KEPT:]
                    if len(kept) < HISTORY_READ_ERRORS_KEPT: kept.append({"at": time.time(), "error": error})
                if read_failures >= (HISTORY_SLOW_STRIKES if only_slow else HISTORY_READ_STRIKES):
                    with self.lock:
                        if self._tracking_stopped(job): return False
                        job["status"] = "uncertain"; job["message"] = f"Could not observe a known ComfyUI prompt: {read_failures} history reads in a row failed (last: {error}). It was not resubmitted. Use Resume observation when ComfyUI is available."; self._save(job)
                    return False
                with self.lock:
                    if self._tracking_stopped(job): return False # the owner stopped tracking: no backoff wait before letting go
                time.sleep(self.history_read_backoff_seconds * min(read_failures, HISTORY_READ_STRIKES)); continue
            read_failures = 0; only_slow = True
            if history:
                # A prompt that finishes between samples (or before the first) still gets one reading at completion.
                self._sample_gpu_memory(job, submission, sampler); self._settle_gpu_memory(submission)
                status = history.get("status", {})
                if job_cancel.interrupted(history) and job_cancel.interrupt_sent(job, prompt_id):
                    self._collect_outputs(job, submission, history); self.index_outputs(job)
                    job_cancel.record_interrupted(self, job, submission); return False
                if status.get("status_str") == "error":
                    errors = [m[1] for m in status.get("messages", []) if isinstance(m, list) and len(m) > 1 and m[0] == "execution_error" and isinstance(m[1], dict)]
                    detail = errors[-1] if errors else {}
                    submission["status"] = "failed"
                    if not errors and job_cancel.interrupted(history):
                        # Interrupted, but not by this Studio's cancel: a memory guard in ComfyUI or another program did it.
                        self._collect_outputs(job, submission, history); self.index_outputs(job)   # a picture saved before the stop is kept, as after a cancel
                        gpu = submission.get("gpu_memory")
                        job["failure"] = self._stopped_failure(isinstance(gpu, dict) and gpu.get("spilled") is True)
                        message = f"{job['failure']['summary']} {job['failure']['action']}"
                        self._record_history_failure(job, submission, message)
                        raise StudioError(message)
                    job["failure"] = self._execution_failure(detail)
                    detail_text = f"{detail.get('node_type', '')}: {detail.get('exception_message', '')}".strip(': ')
                    label = "ComfyUI model-swap fault; running the same job again is safe" if job["failure"].get("kind") == "model_swap_fault" else "ComfyUI reported an execution error"
                    message = label + (": " + detail_text[:450] if detail_text else "")
                    self._record_history_failure(job, submission, message)
                    raise StudioError(message)
                self._collect_outputs(job, submission, history)
                graph = submission.get("graph")
                if not isinstance(graph, dict): graph = job.get("graph")
                expects_outputs = isinstance(graph, dict) and any(isinstance(node, dict) and isinstance(node.get("class_type"), str) and node["class_type"] in MEDIA_OUTPUT_NODES for node in graph.values())
                output_count = sum(1 for output in job["outputs"] if output.get("prompt_id") == prompt_id)
                if expects_outputs and not output_count:
                    message = "ComfyUI finished this prompt but returned no output files; it was not resubmitted."
                    self._record_history_failure(job, submission, message)
                    raise StudioError(message)
                submission["status"] = "completed"; self.index_outputs(job); return self._save_outcome(job)
            empty_polls += 1
            if empty_polls % GPU_SAMPLE_EVERY == 1: self._sample_gpu_memory(job, submission, sampler)
            if empty_polls % HISTORY_QUEUE_CHECK_EVERY == 0:
                # A prompt in neither the queue nor the history is gone (restart, cleared queue); do not wait out the ceiling.
                unlisted = 0 if self._prompt_listed(job, prompt_id) else unlisted + 1
                if unlisted >= HISTORY_UNLISTED_STRIKES:
                    with self.lock:
                        if self._tracking_stopped(job): return False
                        job["status"] = "uncertain"; job["message"] = "ComfyUI no longer lists this prompt in its queue or history (a restart or a cleared queue); it was not resubmitted. Inspect the runtime, then use Resume observation or Stop tracking."; self._save(job)
                    return False
            time.sleep(2)
        with self.lock:
            if self._tracking_stopped(job): return False
            job["status"] = "uncertain"; job["message"] = "Timed out while observing ComfyUI; it was not resubmitted."; self._save(job)
        return False

    @staticmethod
    def _collect_outputs(job, submission, history):
        prompt_id = submission["prompt_id"]
        outputs = history.get("outputs", {})
        for node in outputs.values():
            for collection in ("images", "gifs", "videos", "audio", "3d"):
                for output in node.get(collection, []):
                    if not isinstance(output, dict): continue
                    descriptor = {k: output.get(k) for k in ("filename", "subfolder", "type")}
                    if descriptor["filename"]:
                        ext = Path(descriptor["filename"]).suffix.lower()
                        descriptor.update(seed=submission.get("seed"), prompt_id=prompt_id,
                                          media_type="video" if ext in (".mp4", ".webm", ".mov") else "3d" if ext in (".glb", ".gltf", ".obj", ".ply", ".stl") else "audio" if ext in (".mp3", ".wav", ".flac") else "image")
                        if not any(o.get("filename") == descriptor["filename"] and o.get("subfolder") == descriptor["subfolder"] and o.get("prompt_id") == prompt_id for o in job["outputs"]): job["outputs"].append(descriptor)

    def resume_job(self, job_id):
        with self.lock:
            if self.backends.busy: raise StudioError('Wait for the backend switch to finish')
            return self._queue_observation(job_id)

    def _queue_observation(self, job_id):
        job = self.jobs.get(job_id)
        # Reads of retained prompt IDs and terminal receipt reconciliation do not
        # request new-work admission. Invalid/unknown state never earns a bypass.
        error = Studio._observation_error(job)
        if error is None: self.require_worker_observation()
        else:
            self.require_worker()
            raise StudioError(error)
        if self._tracking_stopped(job): return self._resume_tracking(job)
        pending = [s for s in job["submissions"] if s.get("status") not in TERMINAL_RECEIPTS]
        prospective = dict(job)
        if not pending:
            prospective["reconciliation"] = {"status": job.get("status"), "message": job.get("message")}
        prospective.update(status="queued", message="Queued to resume observation; no image will be resubmitted.")
        # A successful explicit Resume re-opens the problem: drop the owner
        # put-away marker from the prospective state so a later failed,
        # partial or uncertain outcome surfaces unacknowledged again.
        prospective.pop("put_away_at", None)
        state = {key: value for key, value in prospective.items() if key != "graph"}
        state_path = self._job_directory(job_id) / "state.json"
        # Readable replacement bytes cannot certify a failed synchronization.
        # Every failure preserves live/queue state until a later explicit retry,
        # except a demonstrably landed marker removal, which re-surfaces the job.
        try:
            self._write_observation_state(state_path, state)
        except Exception:
            self._reconcile_landed_marker_removal(state_path, state, job)
            raise
        job.update(prospective)
        job.pop("put_away_at", None)
        self.queue.put(("observe", job_id))
        return self.public(job)

    def _resume(self, job):
        try: return self._resume_observation(job)
        finally: job_cancel.finish(self, job)

    def _resume_observation(self, job):
        with self.lock:
            if self._tracking_stopped(job) or job.get('status') == 'cancelled': return
            if job.get('status') == 'abandoned' or 'pending_submission' in job:
                raise StudioError('An abandoned or unknown submission cannot be resumed as a known prompt')
            prior = job.pop("reconciliation", None) or {}
            prior_status, prior_message = prior.get("status", job.get("status")), prior.get("message", job.get("message"))
            unresolved = any(s.get("status") not in TERMINAL_RECEIPTS for s in job.get("submissions", []))
            job["status"] = "running"; job["message"] = "Resuming observation of known ComfyUI prompt IDs"; self._save(job)
        for submission in job.get("submissions", []):
            if submission.get("status") not in TERMINAL_RECEIPTS and not self._wait_history(job, submission): return
        observed = len(job.get("submissions", []))
        # A failed receipt is ComfyUI's own verdict: re-reading it after a restart would only find no history and call it uncertain.
        if any(s.get("status") == "failed" for s in job.get("submissions", [])):
            status = "partial" if any(s.get("status") == "completed" for s in job["submissions"]) else "failed"
            message = "ComfyUI reported a failure for a submitted prompt; it was not resubmitted."
        elif observed < job["batch_count"]:
            status = "partial"; message = f"Observed {observed} of {job['batch_count']} requested images. Remaining images were not submitted; start a new job for those."
        else:
            status = "completed"; message = "Complete"
        if not unresolved:
            # Pure reconciliation of terminal receipts: index what was never indexed and keep the
            # recorded reason when the status does not change (a gate refusal explains a partial).
            self.index_outputs(job)
            message = prior_message if status == prior_status and prior_message else "Reconciled from retained receipts: " + message
        job["status"] = status; job["message"] = message
        self._save_outcome(job)
        part_edit.finish_after_run(self, job)
        tiles.finish_after_run(self, job)
        parallax.finish_after_run(self, job)

    def upload(self, filename, content_type, body, privacy='regular'):
        classification = privacy_scope.normalize(privacy)
        mime = content_type.split(";", 1)[0].lower()
        magic = {"image/png": b"\x89PNG\r\n\x1a\n", "image/jpeg": b"\xff\xd8\xff", "image/webp": b"RIFF"}
        if mime not in IMAGE_TYPES or len(body) > 20 * 1024 * 1024 or not body or not body.startswith(magic[mime]): raise StudioError("Upload must be a PNG, JPG, or WebP under 20 MiB")
        from PIL import Image, UnidentifiedImageError
        try:
            with Image.open(io.BytesIO(body)) as decoded:
                width, height = decoded.size
                if width * height > 40_000_000 or width < 1 or height < 1: raise StudioError("Reference must be at most 40 megapixels")
                if Image.MIME.get(decoded.format) != mime: raise StudioError("The image format does not match its content type")
                decoded.verify()
            with Image.open(io.BytesIO(body)) as decoded: decoded.load()
        except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError) as exc:
            raise StudioError("Reference image is damaged or incomplete; choose a valid PNG, JPG or WebP") from exc
        safe = re.sub(r"[^A-Za-z0-9._-]", "_", Path(filename or "reference").name)[:100]
        if not safe or safe in (".", ".."): raise StudioError("Invalid upload filename")
        # ComfyUI only receives this generated basename; client paths are never used.
        comfy_input = self.comfy_root / "input"
        if not comfy_input.is_dir():
            raise StudioError("Configured ComfyUI input folder is unavailable")
        uploads = self._private_directory('uploads') if classification=='private' else self.experiments / 'uploads'
        uploads.mkdir(parents=True, exist_ok=True)
        name = f"{uuid.uuid4().hex}_{safe}{IMAGE_TYPES[mime]}"
        metadata = {"file": name, "sha256": hashlib.sha256(body).hexdigest(), "bytes": len(body), "width": width, "height": height, "original_name": safe}
        if classification=='private': metadata['privacy']='private'
        payloads = ((uploads / name, body), (comfy_input / name, body),
                    (uploads / (name + ".json"), json.dumps(metadata, indent=2).encode("utf-8")))
        owned = {}
        stages = []
        def stamp(info):
            return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)
        def unchanged(path):
            expected, digest = owned[path]
            before = path.lstat()
            return (stamp(before) == expected and digest_file(path) == digest
                    and stamp(path.lstat()) == expected)
        try:
            for target, raw in payloads:
                descriptor, filename = tempfile.mkstemp(prefix=".upload-", suffix=".tmp", dir=target.parent)
                stage = Path(filename)
                digest = hashlib.sha256()
                owned[stage] = (stamp(os.fstat(descriptor)), digest.hexdigest())
                stages.append((stage, target))
                offset = 0
                try:
                    while offset < len(raw):
                        count = os.write(descriptor, memoryview(raw)[offset:])
                        if count <= 0: raise OSError("Upload staging write made no progress")
                        digest.update(memoryview(raw)[offset:offset + count]); offset += count
                        owned[stage] = (stamp(os.fstat(descriptor)), digest.hexdigest())
                finally:
                    os.close(descriptor)
                    # Windows can finalize mtime on close; never adopt unknown failed-write bytes.
                    try:
                        info = stage.lstat()
                        previous, expected_digest = owned[stage]
                        if stamp(info)[:3] == previous[:3] and digest_file(stage) == expected_digest:
                            owned[stage] = (stamp(info), expected_digest)
                    except OSError:
                        pass
            for stage, target in stages:
                if not unchanged(stage): raise OSError("Upload stage changed before publication")
                owned[target] = owned[stage]  # Also covers a link that became visible before raising.
                try:
                    os.link(stage, target)  # Same-directory, complete bytes, atomic refusal to overwrite.
                except FileExistsError:
                    owned.pop(target)  # A definite collision never belongs to this request.
                    raise
                if not unchanged(target) or not unchanged(stage):
                    raise OSError("Upload changed during publication")
                stage.unlink(); owned.pop(stage)
            if not all(unchanged(target) for _, target in stages):
                raise OSError("Upload changed before completion")
            return metadata  # The sidecar is last; subsequent indexing failure must retain this upload.
        except BaseException as exc:
            retained = []
            for path in reversed(owned):
                try:
                    # shortcut: no cross-process stat/unlink CAS; add writer coordination if needed.
                    if unchanged(path): path.unlink()
                    else: retained.append(str(path))
                except FileNotFoundError:
                    pass
                except OSError:
                    retained.append(str(path))
            if isinstance(exc, OSError):
                detail = " Retained paths: " + ", ".join(retained) if retained else ""
                raise UploadStorageError("Reference upload failed: " + str(exc) + detail,
                                         code="upload_storage_unconfirmed" if retained else "upload_failed",
                                         retained_paths=retained) from exc
            if retained: exc.add_note("Upload retained paths: " + ", ".join(retained))
            raise

class Handler(BaseHTTPRequestHandler):
    def parse_request(self):
        if not super().parse_request(): return False
        lengths = self.headers.get_all('Content-Length') or []
        # Header parser defects can hide framing fields from get_all().
        if (self.headers.defects or self.headers.get_all('Transfer-Encoding') or len(lengths) > 1 or
                (lengths and not re.fullmatch(r'[0-9]+', lengths[0].strip(' \t')))):
            self.close_connection = True
            self._json(400, {'error': 'Unsupported or ambiguous request framing', 'code': 'invalid_request_framing'})
            return False
        return True

    def end_headers(self):
        # One response boundary covers static, JSON, ranged/proxied media and
        # inherited error responses without changing their body or MIME contract.
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "frame-ancestors 'none'")
        super().end_headers()

    studio: Studio = None
    def log_message(self, fmt, *args): pass
    def _json(self, status, obj):
        if getattr(self, "command", None) == "POST" and isinstance(self.studio, Studio): self.studio.bump_jobs_view()   # every POST answer follows its mutation (#1767); strict test fakes are left untouched
        raw = json.dumps(obj).encode(); self.send_response(status); self.send_header("Content-Type", "application/json"); self.send_header("Cache-Control", "no-store"); self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)
    def _safe_host(self):
        return self.headers.get("Host", "") in (f"127.0.0.1:{PORT}", f"localhost:{PORT}")
    def _safe_mutation(self):
        if not self._safe_host(): return False
        origin = self.headers.get("Origin")
        parsed = urlparse(origin or "")
        return parsed.scheme == "http" and parsed.netloc in (f"127.0.0.1:{PORT}", f"localhost:{PORT}") and not parsed.username and not parsed.password
    def _require_gpu(self):
        """New generation work is refused (409 gpu_leased) while another local GPU tenant holds the lease."""
        lease = getattr(self.studio, "gpu_lease", None)
        if lease: lease.require_available()
    def _drain_refused_body(self):
        """Best-effort bounded drain before refusal; close on missing or ambiguous framing."""
        headers = getattr(self, "headers", None)
        if headers is None:
            self.close_connection = True
            return
        get_all = getattr(headers, "get_all", None)
        if callable(get_all):
            lengths = get_all("Content-Length") or []
            transfer_encoding = get_all("Transfer-Encoding") or []
        else:
            raw_length = headers.get("Content-Length")
            lengths = [] if raw_length is None else [raw_length]
            raw_transfer_encoding = headers.get("Transfer-Encoding")
            transfer_encoding = [] if raw_transfer_encoding is None else [raw_transfer_encoding]
        if len(lengths) != 1 or transfer_encoding:
            self.close_connection = True
        if not drain_for_reset(self):
            self.close_connection = True
    def _content_length(self, limit):
        try: size = int(self.headers.get("Content-Length", ""))
        except ValueError: raise StudioError("Valid Content-Length required")
        if size < 0 or size > limit: raise StudioError("Request body is too large")
        return size
    def _read_body(self, limit):
        size = self._content_length(limit)
        raw = self.rfile.read(size)
        if len(raw) != size:
            self.close_connection = True
            raise StudioError("Incomplete request body; nothing changed")
        return raw
    def _body_json(self, limit=1024 * 1024):
        if self.headers.get("Content-Type", "").split(";", 1)[0] != "application/json": self._drain_refused_body(); raise StudioError("application/json required")
        raw = self._read_body(limit)
        try: return json.loads(raw.decode())
        except RecursionError: raise StudioError("JSON body is nested too deeply") from None
    def _body_object(self):
        # For routes that read fields here or in a helper without their own shape check: `[]` is valid JSON, not a request.
        body = self._body_json()
        if not isinstance(body, dict): raise StudioError("JSON object required")
        return body
    def _media(self, descriptor, job=None):
        query = urlencode({k:descriptor[k] for k in ("filename", "subfolder", "type") if descriptor.get(k) is not None})
        headers = {}
        requested_range = self.headers.get("Range")
        if requested_range:
            if not re.fullmatch(r"bytes=(?:\d+-\d*|-\d+)", requested_range):
                raise StudioError("A single valid byte range is required")
            headers["Range"] = requested_range
        request = Request((job or {}).get('comfy_url', self.studio.comfy_url) + "/view?" + query, headers=headers)
        try: response = urlopen(request, timeout=30)
        except HTTPError as exc:
            if exc.code != 416: raise
            with exc:
                self.send_response(416)
                if (job or {}).get('privacy')=='private':self.send_header('Cache-Control','no-store')
                if exc.headers.get("Content-Range"): self.send_header("Content-Range", exc.headers["Content-Range"])
                self.send_header("Content-Length", "0"); self.end_headers(); return
        # urlopen leaves getresponse() failures unwrapped; a stalled or vanished ComfyUI is still a ComfyUI error.
        except (TimeoutError, ConnectionError, HTTPException) as exc: raise URLError(exc) from exc
        with response:
            self.send_response(response.status)
            if (job or {}).get('privacy')=='private':self.send_header('Cache-Control','no-store')
            for key in ("Content-Type", "Content-Length", "Content-Range", "Accept-Ranges", "ETag", "Last-Modified"):
                if response.headers.get(key): self.send_header(key, response.headers[key])
            self.end_headers()
            try:
                while chunk := response.read(64 * 1024): self.wfile.write(chunk)
            except OSError: return  # headers are sent; a second response would corrupt the body

    def _cache_headers(self, etag, immutable=False):
        # `immutable` only when the URL itself names the bytes (a thumbnail's ?v=<version>-<sha256 prefix>): an asset ID
        # can recur in another Workspace or a rebuilt catalogue with other bytes, so ID-only URLs revalidate (304 by ETag).
        self.send_header("ETag", etag); self.send_header("Cache-Control", "private, max-age=31536000, immutable" if immutable else "private, no-cache")
    def _local_file(self, file, download=False, etag=None, content_type=None, immutable=False, private=False):
        if private: etag=None
        if etag and any(tag.strip().removeprefix("W/") in (etag, "*") for tag in self.headers.get("If-None-Match", "").split(",")):
            self.send_response(304); self._cache_headers(etag, immutable); self.end_headers(); return
        size = file.stat().st_size
        start, end = 0, size - 1
        requested = self.headers.get("Range")
        if requested:
            match = re.fullmatch(r"bytes=(\d*)-(\d*)", requested)
            if not match or not any(match.groups()): raise StudioError("A single byte range is required")
            left, right = match.groups()
            if left: start, end = int(left), min(int(right), end) if right else end
            else: start = max(0, size - int(right))
            if start > end or start >= size:
                self.send_response(416)
                if private:self.send_header('Cache-Control','no-store')
                self.send_header("Content-Range", f"bytes */{size}"); self.send_header("Content-Length", "0"); self.end_headers(); return
        self.send_response(206 if requested else 200)
        self.send_header("Content-Type", content_type or mimetypes.guess_type(str(file))[0] or "application/octet-stream")
        self.send_header("Content-Length", str(end - start + 1)); self.send_header("Accept-Ranges", "bytes")
        if private:self.send_header('Cache-Control','no-store')
        if etag: self._cache_headers(etag, immutable)
        if requested: self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        if download: self.send_header("Content-Disposition", f'attachment; filename="{file.name}"')
        self.end_headers()
        try:
            with file.open("rb") as stream:
                stream.seek(start); remaining = end - start + 1
                while remaining:
                    chunk = stream.read(min(65536, remaining))
                    if not chunk: break
                    self.wfile.write(chunk); remaining -= len(chunk)
        except (BrokenPipeError, ConnectionResetError): pass
    def _asset_query_scope(self):
        scopes = parse_qs(urlparse(self.path).query, keep_blank_values=True).get("workspace_id")
        if scopes is None:
            return None
        if len(scopes) != 1:
            raise WorkspaceError("Supply exactly one Workspace identity")
        return scopes[0]

    def _creation_payload(self):
        payload=self._body_json()
        classification=privacy_scope.creation_for_handler(self,payload)
        if isinstance(payload,dict) and (classification=='private' or 'privacy' in payload):payload=dict(payload,privacy=classification)
        return payload

    def _scoped_job(self, identifier, scope):
        job=self.studio.jobs.get(identifier)
        return job if job and privacy_scope.matches(job.get('privacy','regular'),scope) else None

    def do_GET(self):
        if not self._safe_host(): return self._json(403, {"error":"Loopback Host required"})
        try:
            path = urlparse(self.path).path
            scope=privacy_scope.scope_for_handler(self)
            if path.startswith(('/api/jobs/','/api/image/')) and not self._scoped_job(path.split('/')[3],scope):
                return self._json(404,{'error':'Unknown job'})
            if path == "/api/identity": return self._json(200, self.studio.identity())
            if path == '/api/edit-in-krita': return self._json(200, krita_edit.availability(self.studio))  # #1860: whether the Library can offer Edit in Krita
            if path == '/api/backends':
                result=self.studio.backends.snapshot();result['recovery']=self.studio.runtime_recovery.snapshot();lease=getattr(self.studio,'gpu_lease',None)
                if lease: result['gpu_lease']=lease.snapshot()
                return self._json(200,result)
            if path == '/api/gpu-lease': return self._json(200, self.studio.gpu_lease.snapshot())
            if path == "/api/workspace": return self._json(200, Studio.workspace_snapshot(self.studio,privacy=scope))
            if path == '/api/workspace/continue':
                import workspace_continue
                return self._json(200, workspace_continue.inspect(self.studio,self._asset_query_scope(),scope))
            if path == '/api/briefs' or path.startswith('/api/briefs/'):
                import scene_briefs
                if path == '/api/briefs': return self._json(200, scene_briefs.listing(self.studio, scope))
                if len(path.split('/')) == 4: return self._json(200, scene_briefs.inspect(self.studio, path.split('/')[3], scope))
                raise WorkspaceError('Unknown brief route', status=404)
            if path.startswith("/api/assets/commands/") and len(path.split("/")) == 5:
                return self._json(200, self.studio.assets.command_status(path.split("/")[4], self._asset_query_scope(),privacy=scope))
            if path.startswith("/api/assets/") and path.endswith("/acceptances") and len(path.split("/")) == 5:   # #1832: read-only
                return self._json(200, self.studio.assets.acceptances(path.split("/")[3]))
            if path.startswith("/api/assets/") and path.endswith("/metadata") and len(path.split("/")) == 5:
                return self._json(200, self.studio.assets.metadata(path.split("/")[3], self._asset_query_scope(),privacy=scope))
            if path == "/api/setups": return self._json(200, self.studio.assets.setups())
            if path == "/api/looks": return self._json(200, looks.listing(self.studio))
            if path == "/api/looks/record": return self._json(200, looks.record(self.studio, scope))
            if path == "/api/characters": return self._json(200, characters.listing(self.studio))
            if path == '/api/production': return self._json(200,self.studio.production.list())
            if path == '/api/procedural':
                from procedural import catalog
                return self._json(200,catalog(self.studio))
            if path.startswith('/api/production/campaigns/') and len(path.split('/'))==5:
                return self._json(200,self.studio.production.edit_campaign(path.split('/')[4]))
            if path == '/api/voice-baseline':
                from voice_baseline import capabilities
                return self._json(200,{'capabilities':capabilities(self.studio),'projects':[p for p in self.studio.production.list() if p['kind']=='voice']})
            if path=='/api/av':return self._json(200,self.studio.production.av.list())
            if path.startswith('/api/av/'):
                parts=path.split('/')
                if len(parts)==6 and parts[4]=='sources':return self._local_file(self.studio.production.av.source(parts[3],parts[5]))
                if len(parts)==4:return self._json(200,self.studio.production.av.inspect(parts[3]))
                raise StudioError('Unknown scene route')
            if path.startswith('/api/production/'):
                from urllib.parse import unquote
                parts=path.split('/')
                if len(parts)>=6 and parts[4]=='files':return self._local_file(self.studio.production.file(parts[3],unquote('/'.join(parts[5:]))),urlparse(self.path).query=='download')
                return self._json(200,self.studio.production.get(parts[3],True))
            if path.startswith("/api/uploads/"):
                from urllib.parse import unquote
                name=unquote(path.rsplit("/",1)[-1])
                if not re.fullmatch(r"[0-9a-f]{32}_[A-Za-z0-9._-]+\.(?:png|jpg|webp)",name): raise StudioError("Invalid upload")
                file=self.studio._upload_path(name,scope)
                return self._local_file(file,private=file.parent==self.studio._private_directory('uploads'))
            if path.startswith("/api/assets/") and path.endswith("/file"):
                file, asset = self.studio.assets.file_entry(path.split("/")[3],privacy=scope); digest = asset.get("sha256")
                tag = '"' + digest + '"' if isinstance(digest, str) and asset_thumbs.SHA256.fullmatch(digest) else None
                return self._local_file(file, 'download' in parse_qs(urlparse(self.path).query,keep_blank_values=True), tag,private=asset.get('privacy')=='private')
            if path.startswith("/api/assets/") and path.endswith("/thumb") and len(path.split("/")) == 5:
                query = parse_qs(urlparse(self.path).query, keep_blank_values=True)
                asset_id=path.split('/')[3]
                asset=self.studio.assets.get(asset_id,privacy=scope)
                file, etag = asset_thumbs.thumbnail(self.studio.assets,asset_id,asset_thumbs.requested_size(query.get('w')),privacy=scope)
                return self._local_file(file,etag=etag,content_type=asset_thumbs.CONTENT_TYPE,immutable=asset_thumbs.names_content(query.get('v'),etag),private=asset.get('privacy')=='private')
            if path.startswith("/api/exports/"):
                identifier = path.rsplit("/", 1)[-1]
                if not re.fullmatch(r"[0-9a-f]{32}", identifier): raise StudioError("Invalid export")
                expected_workspace = self._asset_query_scope()
                if expected_workspace is not None:
                    with self.studio.assets.connection() as db: self.studio.assets._check_scope(db, expected_workspace)
                candidates=[self.studio.assets.storage_root(s)/'exports'/(identifier+'.zip') for s in (('regular','private') if scope=='all' else (scope,))]
                file=next((p for p in candidates if p.is_file() and not p.is_symlink() and not p.parent.is_symlink() and p.resolve().parent==p.parent),None)
                if file is None:return self._json(404,{'error':'Export not found'})
                return self._local_file(file,True,private=file.parent.parent==self.studio.assets.storage_root('private'))
            if path.startswith("/api/tiles/source/") and len(path.split("/")) == 5: return self._json(200, tiles.source_status(self.studio, path.split("/")[4]))
            if path.startswith("/api/parallax/source/") and len(path.split("/")) == 5: return self._json(200, parallax.source_status(self.studio, path.split("/")[4]))
            if path.startswith("/api/assets/") and path.endswith("/context") and len(path.split("/")) == 5:
                return self._json(200, continuation.source_context(self.studio, path.split("/")[3],privacy=scope))
            if path.startswith('/api/assets/') and len(path.split('/')) >= 5 and path.split('/')[4] == 'native-exports':
                import native_export_history
                parts=path.split('/');query=parse_qs(urlparse(self.path).query,keep_blank_values=True)
                if len(parts)==5:
                    pages=query.get('offset',['0'])
                    if len(pages)!=1:raise StudioError('Supply one export history page')
                    return self._json(200,native_export_history.inspect(self.studio,parts[3],self._asset_query_scope(),scope,pages[0]))
                if len(parts)==8 and parts[6]=='files':
                    digests=query.get('sha256',[])
                    if len(digests)!=1:raise StudioError('Supply the recorded file hash')
                    return self._local_file(native_export_history.file(self.studio,parts[3],parts[5],parts[7],self._asset_query_scope(),digests[0],scope),True)
                raise StudioError('Unknown export history route')
            if path == "/api/catalog": return self._json(200, self.studio.catalog())
            if path == "/api/wildcards": return self._json(200, {"wildcards": self.studio.wildcards()})
            if path == "/api/options": return self._json(200, self.studio.options(urlparse(self.path).query == "refresh", True))
            if path == "/api/knowledge": return self._json(200, self.studio.knowledge())
            if path == "/api/recipes": return self._json(200, self.studio.recipes())
            if path.startswith("/api/workflows/"):
                preset = self.studio.preset(path.rsplit("/", 1)[-1]); _, workflow = self.studio.graph_for(preset)
                if urlparse(self.path).query == "visual" and preset.get("visual"):
                    workflow = inside(self.studio.root, self.studio.root / preset["visual"])
                suffix = "visual" if urlparse(self.path).query == "visual" and preset.get("visual") else "api"
                data = workflow.read_bytes(); self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Disposition", f'attachment; filename="{preset["id"]}-{suffix}.json"'); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data); return
            if path == "/api/health": return self._json(200, self.studio.health(urlparse(self.path).query == "refresh"))
            if path == "/api/library": return self._json(200, self.studio.library.snapshot())
            if path.startswith("/api/inspect/"): return self._json(200, self.studio.inspect_preset(path.rsplit("/", 1)[-1]))
            if path.startswith("/api/examples/"):
                file = inside(self.studio.root / "examples", self.studio.root / "examples" / path[len("/api/examples/"):])
                if file.suffix.lower() not in (".png", ".jpg", ".webp", ".gif", ".glb") or not file.is_file(): return self._json(404, {"error": "Example not found"})
                data = file.read_bytes(); self.send_response(200); self.send_header("Content-Type", mimetypes.guess_type(str(file))[0] or "application/octet-stream"); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data); return
            if path == "/api/jobs":
                token, cached = self.studio.jobs_view_lookup(scope) if isinstance(self.studio, Studio) else (None, None)   # unchanged jobs answer from the cached bytes: no projection, no hashing (#1767)
                if cached: raw, etag = cached[:2]
                else:
                    with self.studio.lock:
                        snapshot = [job for job in self.studio.jobs.values() if privacy_scope.matches(job.get('privacy','regular'),scope)]
                    payload = [self.studio.public(x) for x in sorted(snapshot, key=lambda j:j["created_at"], reverse=True)]
                    raw = json.dumps(payload).encode()
                    etag = '"' + hashlib.sha256(raw).hexdigest() + '"'
                    if token: self.studio.jobs_view_store(token, raw, etag)
                if any(tag.strip().removeprefix("W/") in (etag, "*") for tag in self.headers.get("If-None-Match", "").split(",")):
                    self.send_response(304); self.send_header("ETag", etag); self.send_header("Cache-Control", "no-store"); self.send_header("Content-Length", "0"); self.end_headers(); return
                self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Cache-Control", "no-store"); self.send_header("ETag", etag); self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw); return
            if path.startswith("/api/jobs/") and path.endswith("/recipe"):
                job = self.studio.jobs.get(path.split("/")[3]); return self._json(200, self.studio.export_recipe(job)) if job else self._json(404, {"error":"Unknown job"})
            if path.startswith("/api/jobs/") and path.endswith("/i2v-diagnostic"):
                job_id = path.split("/")[3]
                return self._json(200, self.studio.i2v_diagnostic(job_id))
            if path.startswith("/api/jobs/") and "/i2v-diagnostic/" in path:
                from urllib.parse import unquote
                parts = path.split("/")
                if len(parts) != 6 or parts[4] != "i2v-diagnostic": raise StudioError("Unknown diagnostic artifact")
                return self._local_file(self.studio.i2v_diagnostic_file(parts[3], unquote(parts[5])))
            if path.startswith("/api/jobs/"):
                parts=path.split("/")
                job=self._scoped_job(parts[3],scope) if len(parts)==4 else None
                return self._json(200,self.studio.public(job)) if job else self._json(404,{"error":"Unknown job"})
            if path.startswith("/api/image/"):
                _, _, _, job_id, index = path.split("/"); job = self.studio.jobs.get(job_id); index = int(index); outputs = job.get("outputs", []) if job else []; image = outputs[index] if 0 <= index < len(outputs) else None
                if not image: return self._json(404, {"error":"Unknown image"})
                if image.get("asset_id"):
                    file,asset=self.studio.assets.file_entry(image['asset_id'],privacy=scope)
                    if asset.get('job_id')!=job_id or asset.get('output_index')!=index or asset.get('privacy','regular')!=job.get('privacy','regular'):
                        return self._json(404,{'error':'Unknown image'})
                    return self._local_file(file,private=asset.get('privacy')=='private')
                # Local operations never produced a ComfyUI /view output. A failed snapshot must
                # retain the original file identity, not borrow an unrelated matching filename (#1228).
                if job.get("operation"):
                    try: file = self.studio.output_path(image, job)
                    except (StudioError, KeyError, TypeError): return self._json(404, {"error":"Unknown image"})
                    return self._local_file(file,private=job.get('privacy')=='private') if file.is_file() else self._json(404, {"error":"Unknown image"})
                return self._media(image, job)
            if path == "/": path = "/index.html"
            if path.startswith("/static/"): path = path[7:]
            file = inside(Path(__file__).parent / "static", Path(__file__).parent / "static" / path.lstrip("/"))
            # App-owned code must not inherit host MIME overrides, including the Windows registry.
            # Preserve the static allowlist without changing host settings.
            static_types = {".html": "text/html", ".js": "text/javascript", ".css": "text/css"}
            static_type = static_types.get(file.suffix)
            # One app-owned optional reference; no general media-directory admission.
            if file == (Path(__file__).parent / "static/look-previews/night-shift-ma-responsive-1024.webp").resolve():
                static_type = "image/webp"
            if not file.is_file() or static_type is None: return self._json(404, {"error":"Not found"})
            data = file.read_bytes(); self.send_response(200); self.send_header("Content-Type", static_type); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
        except (GpuLeaseError, WorkspaceError, UploadStorageError, StaleWildcardsError) as exc: self._json(exc.status, exc.response())
        except (StudioError, ValueError, IndexError) as exc: self._json(400, {"error": str(exc)})
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError): return
        except (URLError, HTTPError): self._json(502, {"error": "ComfyUI did not return this image. Check that ComfyUI is running (Models & setup shows its state), then reload."})
        except OSError as exc:
            detail = exc.strerror or type(exc).__name__
            known = getattr(exc, "filename", None)
            suffix = " (%s)" % Path(known).name if known else ""
            self._json(500, {"error": "Could not read a local file%s: %s" % (suffix, detail)})
    def do_POST(self):
        if not self._safe_mutation():
            self._drain_refused_body()
            return self._json(403, {"error":"Local same-origin request required"})
        try:
            scope=privacy_scope.scope_for_handler(self)
            if self.path.startswith('/api/jobs/'):
                parts=self.path.split('/')
                if len(parts)!=5:
                    self._drain_refused_body();return self._json(400,{'error':'Invalid job action path'})
                if not self._scoped_job(parts[3],scope):
                    self._drain_refused_body();return self._json(400,{'error':'Unknown job'})
            if self.path == "/api/estimate": return self._json(200, self.studio.estimate(self._creation_payload()))
            if self.path == '/api/gpu-lease': return self._json(200, self.studio.gpu_lease.acquire(self._body_json()))
            if self.path == '/api/gpu-lease/release': return self._json(200, self.studio.gpu_lease.release(self._body_json()))
            if self.path == "/api/jobs":
                payload = self._creation_payload()
                # Lease acquisition uses this same interlock. Keep admission and
                # registration indivisible, without holding the lock for HTTP I/O.
                with self.studio.lock:
                    self._require_gpu()
                    result = self.studio.create_job(payload)
                return self._json(201, result)
            if self.path == '/api/backends/switch': return self._json(202, self.studio.backends.switch(self._body_object().get('id')))
            if self.path == '/api/backends/resolve-switch': return self._json(200, self.studio.backends.resolve_switch_record(self._body_object()))
            if self.path == '/api/runtime-recovery/retry': return self._json(202, self.studio.runtime_recovery.reset())
            if self.path == '/api/articulated': return self._json(201,self.studio.production.articulated(self._body_json()))
            if self.path == '/api/procedural/validate':
                from procedural import validate
                return self._json(200,{'intent':validate(self._body_json()),'generation_submitted':False})
            if self.path == '/api/procedural':return self._json(201,self.studio.production.procedural(self._body_json()))
            if urlparse(self.path).path == '/api/assets/import':
                body=self._read_body(20*1024*1024)
                repair={}
                if self.headers.get('X-Parent-Asset') is not None:
                    workspace=self._asset_query_scope()
                    if workspace is None: raise WorkspaceError('Supply the current Workspace identity before importing a repair')
                    repair={'parent':self.headers['X-Parent-Asset'],'note':editor_note(self.headers.get('X-Editor-Note','')),
                            'scope':scope,'expected_workspace_id':workspace}
                try: return self._json(201,self.studio.import_image(self.headers.get('X-Filename','reference'),self.headers.get('Content-Type',''),body,privacy=privacy_scope.creation_for_handler(self),
                                                                    **repair))
                except sqlite3.Error:
                    return self._json(503, {"error": "Asset storage could not confirm this request. Check its receipt before retrying the exact command.",
                                            "code": "asset_storage_unconfirmed"})
            if self.path == "/api/preview": return self._json(200, self.studio.preview(self._creation_payload()))
            if self.path == "/api/wildcards/preview": return self._json(200, self.studio.wildcard_preview(self._creation_payload()))
            if self.path == '/api/av':return self._json(201,self.studio.production.av.create(self._body_json()))
            if self.path == '/api/voice-baseline':return self._json(201,self.studio.production.voice_baseline(self._body_json()))
            if self.path.startswith('/api/av/'):
                parts=self.path.split('/')
                if len(parts)!=4:raise StudioError('Unknown scene command route')
                return self._json(200,self.studio.production.av.command(parts[3],self._body_json()))
            if self.path == '/api/production':return self._json(201,self.studio.production.create(self._body_json()))
            if self.path == '/api/production/campaigns':return self._json(201,self.studio.production.register_edit_campaign(self._body_json()))
            if self.path == '/api/production-export':return self._json(201,self.studio.production.native(self._body_json()))
            if self.path == '/api/experiments/plan': return self._json(200, self.studio.production.plan(self._body_json()))
            if self.path.startswith('/api/production/'):
                parts=self.path.split('/');payload=self._body_json();identifier=parts[3]
                if parts[-1] in ('start','resume'):self._require_gpu()
                if parts[-1]=='start':return self._json(202,self.studio.production.start(identifier))
                if parts[-1]=='stop':return self._json(200,self.studio.production.stop(identifier))
                if parts[-1]=='resume':return self._json(202,self.studio.production.resume(identifier))
                if parts[-1]=='extend-time':
                    if len(parts)!=5:raise StudioError('Unknown time extension route')
                    return self._json(200,self.studio.production.extend_time(identifier,payload))
                if parts[-1]=='review':return self._json(200,self.studio.production.review(identifier,payload))
                if parts[-1]=='check':
                    if len(parts)!=5:raise StudioError('Unknown export-check route')
                    return self._json(200,self.studio.production.check_export(identifier))
                if parts[-1]=='put-away':
                    if len(parts)!=5:raise StudioError('Unknown put-away route')
                    return self._json(200,self.studio.production.put_away(identifier,payload))
                return self._json(404, {"error":"Not found"})  # the body was read above: nothing is left to drain
            if self.path == "/api/references/check":
                payload=self._body_object()
                return self._json(200, self.studio.reference_status(payload,privacy=privacy_scope.creation_for_handler(self,payload)))
            # #1860: open a picture in the configured Krita on a Studio-owned copy, and bring the saved file back as a linked repair. Neither generates.
            krita=re.fullmatch(r'/api/assets/([^/]+)/edit-in-krita(/bring-back)?',urlparse(self.path).path)
            if krita:
                payload=self._body_object();creation=privacy_scope.creation_for_handler(self,payload)
                try:
                    if krita.group(2): return self._json(200,krita_edit.bring_back(self.studio,krita.group(1),payload.get('session'),privacy=creation,scope=scope))
                    return self._json(201,krita_edit.start(self.studio,krita.group(1),privacy=creation,scope=scope))
                except sqlite3.Error:
                    return self._json(503, {"error": "Asset storage could not confirm this request. Check its receipt before retrying the exact command.",
                                            "code": "asset_storage_unconfirmed"})
            if self.path == "/api/assets/update":
                try: return self._json(200, self.studio.assets.update(self._body_json(),privacy=scope))
                except sqlite3.Error:
                    return self._json(503, {"error": "Asset storage could not confirm this request. Check its receipt before retrying the exact command.",
                                            "code": "asset_storage_unconfirmed"})
            acceptance=re.fullmatch(r'/api/assets/([^/]+)/acceptances',urlparse(self.path).path)   # #1832: accept / withdraw / restore, one explicit press each
            if acceptance: return self._json(200, self.studio.assets.accept(acceptance.group(1),self._body_object()))
            if self.path == "/api/collections": return self._json(200, self.studio.assets.collection(self._body_json(),privacy=scope))
            if self.path == "/api/setups": return self._json(200, self.studio.assets.save_setup(self._body_json()))
            # Looks (#1221): save/edit/put away, and prepare Create's fields from a look and a scene. Neither creates a job.
            if self.path == "/api/looks": return self._json(200, looks.command(self.studio, self._body_json()))
            if self.path == "/api/looks/prepare": return self._json(200, looks.prepare(self.studio, self._body_json()))
            if self.path in ('/api/briefs','/api/briefs/prepare','/api/briefs/export'):
                import scene_briefs
                payload = self._body_json()
                scene_briefs.regular(privacy_scope.creation_for_handler(self, payload))
                owner = scene_briefs.working_pack if self.path.endswith('/export') else scene_briefs.prepare if self.path.endswith('/prepare') else scene_briefs.command
                return self._json(201 if self.path.endswith('/export') else 200, owner(self.studio, payload, scope))
            # Characters (#1205): save/edit/put away a character card from a keeper. Never creates a job.
            if self.path == "/api/characters": return self._json(200, characters.command(self.studio, self._body_json()))
            if self.path == "/api/assets/reference":
                payload=self._body_object()
                return self._json(200, self.studio.asset_reference(payload.get("id"),privacy=scope,creation_privacy=privacy_scope.creation_for_handler(self,payload)))
            if self.path == "/api/assets/export": return self._json(201, self.studio.export_assets(self._body_object(),privacy=scope))
            # #1678: a read-only migration plan (POST only because it carries a bounded body), and its Regular->Private apply.
            if urlparse(self.path).path == '/api/assets/migration-plan': return self._json(200, run_migration.plan(self.studio, self._body_object(), scope))
            if urlparse(self.path).path == '/api/assets/migration-apply': return self._json(*run_migration.apply(self.studio, self._body_object(), scope))
            if self.path == "/api/recipe-check": return self._json(200, self.studio.check_recipe(self._creation_payload()))
            if self.path == "/api/folders/open": return self._json(200, self.studio.library.open_folder(self._body_object().get("id")))
            if self.path == "/api/models/install": return self._json(202, self.studio.library.start_install(self._body_object().get("id")))
            if self.path == "/api/workflow-inspect": return self._json(200, self.studio.inspect_workflow(self._body_json()))
            if self.path.startswith("/api/jobs/") and self.path.endswith("/resume"):
                parts = self.path.split('/')
                if len(parts) != 5: raise StudioError('Unknown resume route')
                self._body_json(); return self._json(202, self.studio.resume_job(parts[3]))
            if self.path.startswith("/api/jobs/") and self.path.endswith(("/observe-known", "/dispose-mixed")):
                parts = self.path.split('/')
                if len(parts) != 5: raise StudioError('Unknown mixed batch route')
                action = 'observe' if parts[4] == 'observe-known' else 'dispose'
                result = mixed_batch.command(self.studio, parts[3], action, self._body_json())
                return self._json(202 if action == 'observe' else 200, result)
            if self.path.startswith("/api/jobs/") and self.path.endswith("/abandon"):
                parts = self.path.split('/')
                if len(parts) != 5: raise StudioError('Unknown abandonment route')
                payload = self._body_json()
                if not isinstance(payload, dict): raise StudioError('Abandonment command must be an object')
                return self._json(200, self.studio.abandon_job(parts[3], payload.get('reason'), payload.get('acknowledge_unknown', False)))
            if self.path.startswith("/api/jobs/") and self.path.endswith("/cancel"):
                parts = self.path.split('/')
                if len(parts) != 5: raise StudioError('Unknown cancel route')
                if not isinstance(self._body_json(), dict): raise StudioError('Cancel command must be an object')
                return self._json(202, self.studio.cancel_job(parts[3]))
            if self.path.startswith("/api/jobs/") and self.path.endswith("/stop-tracking"):
                parts = self.path.split('/')
                if len(parts) != 5: raise StudioError('Unknown stop-tracking route')
                return self._json(200, self.studio.stop_tracking(parts[3], self._body_object().get("reason")))
            if self.path.startswith("/api/jobs/") and self.path.endswith("/put-away"):
                parts = self.path.split('/')
                if len(parts) != 5: raise StudioError('Unknown put-away route')
                payload = self._body_json()
                if not isinstance(payload, dict): raise StudioError('Put-away command must be an object')
                return self._json(200, self.studio.put_away_job(parts[3], payload.get('put_away')))
            if self.path == "/api/upload":
                body = self._read_body(20 * 1024 * 1024); return self._json(201, self.studio.upload(self.headers.get("X-Filename", "reference"), self.headers.get("Content-Type", ""), body,privacy=privacy_scope.creation_for_handler(self)))
            # Draws a pose guide and stores it exactly as an upload; it reaches no model and queues nothing.
            # Make seamless (#1220): prepare stores a rolled seam cross as an upload; finish runs Pillow steps. Neither queues a generation.
            if self.path == "/api/tiles/prepare": return self._json(201, tiles.prepare(self.studio, self._body_object()))
            if self.path == "/api/tiles/finish":
                job = tiles.finish(self.studio, self._body_object().get("job_id")); return self._json(200, {"job": self.studio.public(job)})
            # Change only one part: prepare stores the close-up of the owner's box; the finished picture follows the run by itself,
            # and finish asks for it again when the Studio stopped or failed in between. It never runs a model.
            if self.path == "/api/part/prepare": return self._json(201, part_edit.prepare(self.studio, self._body_object()))
            if self.path == "/api/part/finish": return self._json(200, {"job": self.studio.public(part_edit.finish_again(self.studio, self._body_object()))})
            # A front, side and back sheet becomes a 3D figure on the processor; no model files, no queue.
            if self.path == "/api/figures":
                job = sheet_figures.make(self.studio, self._body_object().get("asset_id")); return self._json(200, {"job": self.studio.public(job)})
            # Repair a marked region (#1857): prepare composes the owner's boxes into an RGBA upload for a masked-repair recipe; nothing queues.
            if urlparse(self.path).path == "/api/repair/prepare":
                body = self._body_object(); return self._json(201, region_repair.prepare(self.studio, body, scope, privacy_scope.creation_for_handler(self, body)))
            # Parallax layers (#1219): prepare attaches the source and returns the plate stage; stage returns the other edit's
            # wording for Create; finish runs Pillow steps on a completed plate + isolate pair. None queues a generation.
            if self.path == "/api/parallax/prepare": return self._json(201, parallax.prepare(self.studio, self._body_object()))
            if self.path == "/api/parallax/stage": return self._json(200, parallax.next_stage(self.studio, self._body_object()))
            if self.path == "/api/parallax/finish":
                body = self._body_object(); job = parallax.finish(self.studio, body.get("job_id"), body.get("other_job_id")); return self._json(200, {"job": self.studio.public(job)})
            if self.path == "/api/pose/render": return self._json(201, pose_guide.render(self.studio, self._body_json(pose_guide.MAX_BODY_BYTES)))
            self._drain_refused_body(); return self._json(404, {"error":"Not found"})
        except (GpuLeaseError, WorkspaceError, UploadStorageError, StaleWildcardsError) as exc: self._json(exc.status, exc.response())
        except (StudioError, ValueError, json.JSONDecodeError) as exc:
            if isinstance(exc, StudioError) and getattr(exc, "code", None): self._json(400, exc.response())
            else: self._json(400, {"error": str(exc)})
        except OSError as exc: self._json(500, {"error": "Local operation failed: " + str(exc)[:200]})

class StudioHTTPServer(ThreadingHTTPServer):
    """On Windows SO_REUSEADDR lets a second process bind a listening port; four racing launchers once all bound 8191."""
    _parallax_finisher = None
    if sys.platform == "win32": allow_reuse_address = False
    def server_bind(self):
        if sys.platform == "win32" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"): self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def server_close(self):
        try:
            if self._parallax_finisher is not None: self._parallax_finisher.close()
        finally: super().server_close()

def create_server(repo_root, host=HOST, port=PORT, http_server=StudioHTTPServer, studio_factory=Studio):
    """Bind the loopback port before creating a Studio worker or queue."""
    handler = extend_handler(Handler)
    http = http_server((host, port), handler)
    try:
        is_studio = isinstance(studio_factory, type) and issubclass(studio_factory, Studio)
        handler.studio = studio_factory(Path(repo_root), port=getattr(http, 'server_port', port)) if is_studio else studio_factory(Path(repo_root))
        http.studio = handler.studio
        # Register the concrete owner once; injected read-only facades expose no execution capabilities.
        http._parallax_finisher = handler.studio.parallax_finisher if isinstance(handler.studio, Studio) else None
    except Exception:
        http.server_close(); raise
    return http

def main():
    global PORT
    parser = argparse.ArgumentParser(); parser.add_argument("--repo-root", "--root", dest="repo_root", default=str(Path(__file__).parents[1]))
    parser.add_argument("--port", type=int, default=PORT, help="loopback port (default 8191); a second preview Studio uses another one"); args = parser.parse_args()
    if not 1024 <= args.port <= 65535: parser.error("--port must be 1024-65535")
    PORT = args.port
    with create_server(args.repo_root, port=PORT) as http:
        print(f"Asset Studio ready: http://{HOST}:{PORT}/ (Prompt Lab: /prompt-lab.html)", flush=True)
        http.serve_forever()
if __name__ == "__main__": main()
