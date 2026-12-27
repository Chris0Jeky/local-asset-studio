"""Read-only preset dependency projection over the existing curated model library.

A loader contract or explicit declaration supplies a folder, never a basename match.
Presence, install eligibility and runtime compatibility are independent observations.
"""
from pathlib import Path
import os
import re
import stat

from download_contracts import relative_model_path, validate_pins
from model_library import FOLDERS, SUFFIXES
import extra_model_paths

from studio_workflow.model_contracts import ANNOTATOR_SELECTIONS, MODEL_INPUT_FOLDERS

# Do not misclassify ordinary prompt/output text merely because it ends in a suffix.
TEXT_FIELDS = {'text', 'prompt', 'positive', 'negative', 'filename_prefix'}
PIN_FIX = 're-download from the pinned source or update the pin deliberately'


def path_key(value):
    """Match Windows path aliases without conflating distinct POSIX files."""
    return value.casefold() if os.name == 'nt' else value


def valid_fingerprint(record, size, mtime_ns):
    """A damaged cache is a miss, never pin evidence. This remains a stat cache."""
    if isinstance(record, dict) and record.get('digest_unavailable'): return False
    return (isinstance(record, dict) and type(record.get('bytes')) is int
            and type(record.get('mtime_ns')) is int and record['bytes'] == size
            and record['mtime_ns'] == mtime_ns and isinstance(record.get('sha256'), str)
            and re.fullmatch(r'[0-9a-f]{64}', record['sha256']) is not None)


def model_selection(kind, field, value):
    if (kind, field) in ANNOTATOR_SELECTIONS: return False
    return isinstance(value, str) and ((kind, field) in MODEL_INPUT_FOLDERS or
        field not in TEXT_FIELDS and Path(value).suffix.lower() in SUFFIXES | {'.patch'})


def declared_path(value):
    path = relative_model_path(value)
    if len(path.parts) < 2 or path.parts[0] not in FOLDERS:
        raise ValueError('Declare a relative file in a supported model folder')
    return path.as_posix()


def pin_mismatch(asset, observed_bytes, observed_sha256=None, digest_unavailable=False):
    """Compare observed size (and digest, when one exists) with one exact-path pin. None when unpinned or agreeing."""
    try: validate_pins(asset)
    except (ValueError, TypeError): return None
    if digest_unavailable:
        note = (f"Content verification unavailable for library pin {asset['id']}: file changed while hashing so its digest is unavailable; "
                f"pinned sha256 {asset['sha256']} ({asset['bytes']} bytes), observed sha256 unavailable ({observed_bytes} bytes); {PIN_FIX}.")
        return {'asset_id': asset['id'], 'pinned_sha256': asset['sha256'], 'observed_sha256': None,
                'pinned_bytes': asset['bytes'], 'observed_bytes': observed_bytes, 'note': note}
    if observed_bytes == asset['bytes'] and observed_sha256 in (None, asset['sha256']): return None
    observed = observed_sha256 or 'not hashed on a readiness poll'
    note = (f"Content differs from library pin {asset['id']}: pinned sha256 {asset['sha256']} ({asset['bytes']} bytes), "
            f"observed sha256 {observed} ({observed_bytes} bytes); {PIN_FIX}.")
    return {'asset_id': asset['id'], 'pinned_sha256': asset['sha256'], 'observed_sha256': observed_sha256,
            'pinned_bytes': asset['bytes'], 'observed_bytes': observed_bytes, 'note': note}


def cached_pin_mismatch(asset, stamp, record):
    """Readiness never hashes: only a cached digest for this exact size and mtime is evidence; size alone is a stat fact."""
    if stamp is None: return None
    size, mtime_ns = stamp
    fresh = valid_fingerprint(record, size, mtime_ns)
    unavailable = isinstance(record, dict) and bool(record.get('digest_unavailable')) and record.get('bytes') == size and record.get('mtime_ns') == mtime_ns
    return pin_mismatch(asset, size, record['sha256'] if fresh else None, digest_unavailable=unavailable)


def _presence(root, relative, observations, extra=(None, None)):
    folders, problem = extra[0] or {}, extra[1]; key = (str(root), relative, tuple(map(str, folders.get(relative.split('/')[0], []))))
    if key not in observations:
        target = root / relative
        try:
            # Check lexical children before resolving, including broken symlinks.
            for item in (target, *target.parents):
                if item == root: break
                if item.is_symlink() or (hasattr(item, 'is_junction') and item.is_junction()):
                    raise ValueError('Model path is a link; inspect the declared location')
            path = target.resolve()
            if not path.is_relative_to(root): raise ValueError('Model path escapes its backend library')
            try: info = path.stat()
            except FileNotFoundError: info = None
            present = info is not None and stat.S_ISREG(info.st_mode) and info.st_size > 0
            occupied = info is not None
            moved = None if occupied else extra_model_paths.find(folders, relative)
            note = ('File present; content and runtime compatibility are separate checks.' if present else
                    'Destination is occupied by an empty or non-regular entry; inspect it before choosing a replacement.' if occupied else
                    'Missing file; place it in the indicated folder.')
            if moved: path, info, present, occupied = moved[0].resolve(), moved[1], True, True; note = extra_model_paths.note(moved[0])
            elif problem and not occupied: note += ' ' + problem + '.'
            observations[key] = (str(path), present, note, occupied, (info.st_size, info.st_mtime_ns) if present else None)
        except (OSError, ValueError) as exc:
            observations[key] = (None, None, 'File availability unknown: ' + str(exc)[:250], None, None)
    return observations[key]


def index_pins(assets):
    """Group same-path pins in declaration order; callers may reuse within one request."""
    known = {}
    for asset in assets:
        if isinstance(asset, dict) and isinstance(asset.get('file'), str):
            known.setdefault(path_key(asset['file']), []).append(asset)
    return known


def requirements(library, preset, graph, model_root, *, assets=None, known_pins=None, observations=None, fingerprints=None, extra=(None, None)):
    """Project exact paths, cheap presence and existing installer policy. Never write, never hash.

    `fingerprints` is production preflight's digest cache; it is read, never refreshed."""
    root = Path(model_root).resolve(); pinned_root = root == library.models.resolve()
    fingerprints = fingerprints if isinstance(fingerprints, dict) else {}
    observations = {} if observations is None else observations
    if known_pins is None:
        assets = library.manifest().get('assets', []) if assets is None else assets
        known = index_pins(assets)
    else:
        known = known_pins
    declarations = preset.get('model_files', [])
    if not isinstance(declarations, list): raise ValueError('model_files must be a list of relative model paths')
    declarations = list(dict.fromkeys(declared_path(value) for value in declarations))
    rows = {}

    def add(relative, binding=None, selection=None, error=None):
        key = relative if relative is not None else ('unknown', binding, selection)
        if key in rows: return
        row = {'file': relative or selection, 'folder': relative.split('/')[0] if relative else None,
               'path': None, 'present': None, 'occupied': None, 'asset_id': None, 'source': None,
               'installable': False, 'install_note': error, 'note': error, 'pin_mismatch': None}
        if relative is not None:
            row['path'], row['present'], row['note'], row['occupied'], stamp = _presence(root, relative, observations, extra)
            pins = known.get(path_key(relative), [])
            if len(pins) == 1:
                asset = pins[0]; row.update(asset_id=asset.get('id'), source=asset.get('source'))
                # A pin describes the curated library's exact path, not a same-named file under another backend.
                mismatch = cached_pin_mismatch(asset, stamp, fingerprints.get(row['path'])) if pinned_root and row['present'] is True else None
                if mismatch: row.update(pin_mismatch=mismatch, note=mismatch['note'])
                try:
                    validate_pins(asset)
                    if row['present'] is None or row['occupied'] is True and row['present'] is False: blocked = row['note']
                    elif root != library.models.resolve(): blocked = 'Select the matching backend explicitly before using its model installer.'
                    else: blocked = library.install_block(asset, row['present'], extra[0])
                except (ValueError, OSError) as exc: blocked = str(exc)
                row.update(installable=blocked is None, install_note=blocked)
            else:
                row['install_note'] = ('Multiple exact-path pins need review; automatic installation is unavailable.' if pins else
                    'No exact-path curated pin; review the source and checksum before installing manually.')
                if pins and pinned_root:
                    row.update(pin_conflict=True, note=row['install_note'])
        rows[key] = row

    for relative in declarations: add(relative)
    for node_id, node in graph.items():
        kind = node.get('class_type')
        for field, value in node.get('inputs', {}).items():
            if not model_selection(kind, field, value): continue
            # Comfy selections may use native Windows separators; manifest paths stay portable.
            selection = value.replace('\\', '/')
            try:
                relative_model_path(selection)
                folder = MODEL_INPUT_FOLDERS.get((kind, field))
                if folder: relative = declared_path(folder + '/' + selection)
                else:
                    matches = [path for path in declarations if path == selection or path.endswith('/' + selection)]
                    if len(matches) != 1: raise ValueError('Model folder unknown or ambiguous; declare its exact relative path in model_files.')
                    relative = matches[0]
                add(relative)
            except ValueError as exc:
                add(None, (str(node_id), field), value, f'{kind}.{field}: {exc}')
    return list(rows.values())
