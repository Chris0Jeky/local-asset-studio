const $ = s => document.querySelector(s);
const esc = value => String(value ?? '').replace(/[&<>'"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[c]));
const safeUrl = url => { try { const u = new URL(url); return ['http:','https:'].includes(u.protocol) ? u.href : '#'; } catch { return '#'; } };
const gib = n => (Number(n || 0) / 1024 ** 3).toFixed(2) + ' GiB';
const loraSlotKeys = ['lora','lora2','lora3','lora4','lora5','lora6'];
const loraNameKey = key => key + '_name';
const controlKeys = ['seed','steps','cfg','width','height','denoise','lora','lora2','lora3','lora4','lora5','lora6','lora_name','lora2_name','lora3_name','lora4_name','lora5_name','lora6_name','frames','fps','style_weight','pose_strength','ref_guidance','depth_cut','sampler','scheduler'];
let catalog, selected, online = null, schemaAvailable = false, workerAlive = true, healthError = false, missingByPreset = {}, pinMismatchByPreset = {}, jobs = [], pinned = [], uploaded = null, lastUploaded = null, library, mode = 'all', submitting = false, view = 'create', jobsSignature = '', jobsDataSignature = '', activeJobId = null, readPoller = null, jobsEtag = null;
let recipeTemplateHash = null, parentAssets = [], parentByInput = {}, serverSetups = [], knowledge = null, atelierRecipes = [], installedLoras = [], atelierReadEpoch = 0;
let continuationState = null, continuationSource = null;
// Make seamless (#1220): the server's prepared tile plan, sent with Generate; any recipe change or reset drops it.
let tileState = null;
// Parallax layers (#1219): the server's plan for one stage (clean plate or isolate), sent with Generate; any recipe change or reset drops it.
let parallaxState = null;
let estimateTimer = null, estimateAbort = null, estimateKey = '', estimateResultKey = '';
async function api(path, options={}) { const r = await (globalThis.StudioPrivacy?.fetch || fetch)(path, options); const data = await r.json(); if (!r.ok) {const error=Error(data.error || 'Request failed');error.status=r.status;error.data=data;throw error;} return data; }
const post = (path, data, options={}) => api(path, {...options,method:'POST',headers:{'Content-Type':'application/json',...options.headers},body:JSON.stringify(data)});
function privacyOptions(captured=globalThis.StudioPrivacy?.capture?.()) { return captured?{headers:{'X-Studio-Privacy':captured.scope,'X-Studio-Creation-Privacy':captured.privacy}}:{}; }
const getControl = key => document.querySelector('[data-key="' + key + '"]');
// Notification only: programmatic recipe changes do not emit DOM input/change.
function recipeChanged() { document.dispatchEvent?.(new Event('studio:recipe')); if (typeof updateWildcardPreview === 'function') updateWildcardPreview(); }
function i2vModeBlocker() {
  const mode = selected?.i2v_modes?.find(spec => spec.id === $('#i2vMode')?.value);
  const capacity = selected?.wan_decode_capacity;
  // Older catalogue responses retain their authored holds. No family/filename guessing.
  if (!capacity) return mode?.execution_block || null;
  const unknown = 'Wan decode readiness is unavailable. Reload the recipe before generating.';
  const limits = capacity.limits, keys = ['width','height','length','batch_size'];
  if (capacity.version !== 1 || !limits || !Array.isArray(capacity.latents) || !capacity.latents.length
      || !['max_side','max_pixels','max_frames','batch_size'].every(k => Number.isSafeInteger(limits[k]) && limits[k] > 0)) return unknown;
  for (const latent of capacity.latents) {
    if (!latent?.shape || !Array.isArray(latent.bindings)) return unknown;
    const shape = {...latent.shape};
    for (const binding of latent.bindings) {
      if (!binding || !['frames','width','height'].includes(binding.control) || !keys.includes(binding.input)) return unknown;
      let value = getControl(binding.control)?.value;
      // values() omits an empty control; prepare then uses the mode, or the graph literal.
      if (value === '' || value == null) value = mode?.controls?.[binding.control];
      if (value != null) shape[binding.input] = (typeof value === 'number' || typeof value === 'string') ? Number(value) : NaN;
    }
    if (!keys.every(k => Number.isSafeInteger(shape[k]) && shape[k] > 0)) return unknown;
    const {width, height, length: frames, batch_size: batch} = shape;
    if (Math.max(width,height) > limits.max_side || width*height > limits.max_pixels || frames > limits.max_frames || batch !== limits.batch_size)
      return `Held: ordinary Wan decode is unproven for ${width}x${height}, ${frames} frames, latent batch ${batch}. Use at most ${limits.max_side}px per side, ${limits.max_pixels} pixels, ${limits.max_frames} frames and latent batch ${limits.batch_size}. Quick diagnostic, Balanced or Short motion study provide smaller starting points. This is a capacity check, not a quality guarantee.`;
  }
  return null;
}
function applyI2VMode(id, notify=true) {
  const spec = selected?.i2v_modes?.find(mode => mode.id === id);
  if (!spec) return;
  Object.entries(spec.controls || {}).forEach(([key, value]) => {
    const input = key === 'positive' ? $('#positive') : key === 'negative' ? $('#negative') : getControl(key);
    if (input) input.value = value;
  });
  const modeInput = $('#i2vMode'); if (modeInput) modeInput.value = id;
  const note = $('#i2vModeNote'); if (note) note.textContent = [spec.execution_block, spec.description, spec.warning].filter(Boolean).join(' ');
  updateLoraHints(); updateReady(); scheduleTimeEstimate();
  if (notify) recipeChanged();
  if (notify) message(spec.name + ' loaded. Review the settings before generating.' + (spec.warning ? ' ' + spec.warning : ''));
}
function message(text, error=false) { $('#status').textContent = text; $('#status').classList.toggle('error', error); }
function durationLabel(value) {
  const seconds = Math.max(0, Number(value) || 0);
  if (seconds < 60) return Math.max(1, Math.round(seconds)) + ' s';
  const minutes = seconds / 60;
  if (minutes < 60) return (minutes < 10 ? minutes.toFixed(1) : Math.round(minutes)) + ' min';
  const hours = minutes / 60;
  return (hours < 10 ? hours.toFixed(1) : Math.round(hours * 10) / 10) + ' h';
}
function estimateReferenceCount() {
  const attached = typeof attachedReferencePayload === 'function' ? attachedReferencePayload().filter(r => r && r.file && !r.missing).length : 0;
  const fileInputs = ['#reference', '#lastReference'].reduce((count, id) => count + ($('#' + id.slice(1))?.files?.length ? 1 : 0), 0);
  return Math.max(attached, fileInputs, (uploaded ? 1 : 0) + (lastUploaded ? 1 : 0));
}
function renderTimeEstimate(data, key) {
  if (key !== estimateKey || !$('#timeEstimate')) return;
  const box = $('#timeEstimate'), value = $('#estimateValue'), range = $('#estimateRange'), basis = $('#estimateBasis');
  if (!data?.available) {
    value.textContent = 'Unavailable'; range.textContent = data?.reason || 'Choose a supported recipe to estimate it.'; basis.textContent = '';
    box.hidden = false; return;
  }
  const confidence = {high:'high confidence',medium:'medium confidence',low:'low confidence',none:'no history yet'}[data.confidence] || 'provisional';
  value.textContent = durationLabel(data.estimate_seconds);
  range.textContent = 'Typical range: ' + durationLabel(data.range_seconds?.[0]) + '–' + durationLabel(data.range_seconds?.[1]) + ' · ' + confidence + (data.loading_seconds ? ' · about ' + durationLabel(data.loading_seconds) + ' this time, because the model has to load first' : '');
  basis.textContent = (data.basis || []).join(' · ') + '. Queue wait is not included; the estimate learns from completed local ComfyUI runs.';
  box.hidden = false; estimateResultKey = key;
}
function scheduleTimeEstimate() {
  const box = $('#timeEstimate'); if (!box || !selected) return;
  const payload = {preset_id:selected.id, controls:values(), batch_count:Number($('#batch')?.value || 1), reference_count:estimateReferenceCount()};
  const key = JSON.stringify(payload);
  if (key === estimateKey && (estimateTimer || estimateAbort || estimateResultKey === key)) return;
  estimateKey = key; estimateResultKey = '';
  if (estimateTimer) { clearTimeout(estimateTimer); estimateTimer = null; }
  if (estimateAbort) { estimateAbort.abort(); estimateAbort = null; }
  box.hidden = false; $('#estimateValue').textContent = 'Calculating…'; $('#estimateRange').textContent = 'Matching this workflow against completed local runs…'; $('#estimateBasis').textContent = '';
  if (typeof setTimeout !== 'function') return;
  estimateTimer = setTimeout(async () => {
    estimateTimer = null; const controller = new AbortController(); estimateAbort = controller;
    try { renderTimeEstimate(await api('/api/estimate', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload),signal:controller.signal}), key); }
    catch (error) { if (error.name !== 'AbortError' && key === estimateKey) { $('#estimateValue').textContent = 'Unavailable'; $('#estimateRange').textContent = 'The local timing history could not be read.'; $('#estimateBasis').textContent = error.message; } }
    finally { if (estimateAbort === controller) estimateAbort = null; }
  }, 180);
}
const referenceHint = () => selected?.requires_rgba_mask ? 'Required: upload a real RGBA PNG; retain the image RGB, make the repair region transparent, and use width and height divisible by 8.' : (selected?.reference_hint || "PNG, JPG or WebP · up to 20 MiB. The recipe's example is used until replaced.");
function clearReference() { uploaded = lastUploaded = null; parentAssets=[]; parentByInput={}; if(typeof resetReferenceSlots==='function')resetReferenceSlots(); $('#reference').value = ''; $('#lastReference').value = ''; $('#referenceHint').textContent = referenceHint(); }
// Lineage is attributed per attachment point. A slot-less input and a board's distinct lastReference
// source record their claim in parentByInput; a role slot records it on its reference record (parent_asset, supplied by
// /api/assets/reference). A parent survives while any attachment point still claims it, and a parent
// with no attribution anywhere - a job-exported recipe, a production branch - is never dropped by an
// edit: only the point that changed may release what that point claimed.
function parentClaimed(id) { const attached=typeof attachedReferencePayload==='function'?attachedReferencePayload():[]; return Object.values(parentByInput).includes(id)||attached.some(r=>r.file&&!r.missing&&r.parent_asset===id); }
function releaseParentAsset(id) { if(id&&!parentClaimed(id))parentAssets=parentAssets.filter(p=>p!==id); }
function releaseInputParent(input) { if(!(input in parentByInput))return; const id=parentByInput[input]; delete parentByInput[input]; releaseParentAsset(id); }
function claimInputParent(input, id) { releaseInputParent(input); if(!id)return; if(!selected?.reference_slots?.length||input==='lastReference')parentByInput[input]=id; if(!parentAssets.includes(id))parentAssets=[...parentAssets,id]; }
// Pulling a saved source into one attachment point replaces whatever that point held before.
function replaceParentAsset(input, previous, id) { releaseParentAsset(previous); claimInputParent(input, id); }
// A handoff declares the whole lineage: this run descends from one source, on one input.
function setHandoffParent(input, id) { parentAssets=[]; parentByInput={}; claimInputParent(input, id); }
// Recipe picker (#278 audit item 24): grouped by what a recipe makes, one plain line, a picture, speed and download badges.
const PICKER_GROUPS = [['character','Characters & illustration'],['scene','Scenes & backgrounds'],['photo','Photo & product'],['game','Game art'],['edit','Edit or fix a picture'],['video','Video'],['3d','3D']];
const INTENT_GROUP = {edit:'edit', repair:'edit', restyle:'edit', combine:'edit', animate:'video', mesh:'3d'};
function presetGroup(p) {
  const modality = p.modality || 'image', intent = typeof StudioUX !== 'undefined' ? StudioUX.INTENTS.find(i => i.accept(p))?.id : null;
  const group = INTENT_GROUP[intent] || (modality === 'video' ? 'video' : modality === '3d' ? '3d' : p.reference ? 'edit' : null);
  if (group) return group;
  const words = [p.id, p.name, p.category, p.collection].join(' ');
  // products?\b, not product: the "production-workspace" collection put MOSS, HiDream and Qwen 2.1 anime recipes under Photo (QA journeys-4).
  return /pixel|sprite|prop\b|game/i.test(words) ? 'game' : /photo|realvis|realis|products?\b|banner/i.test(words) ? 'photo' : /environment|scene|landscape|background|abstract/i.test(words) ? 'scene' : 'character';
}
// First sentence without decision/issue asides; the full text stays in the editor's recipe card.
function plainLine(text) {
  let line = String(text || '').replace(/\s*\([^)]*(#\d|decision|owner)[^)]*\)/gi, '').replace(/\s+/g, ' ').trim();
  const cut = line.search(/\.\s(?=[A-Z])/); if (cut > 0) line = line.slice(0, cut + 1);
  return line.length > 140 ? line.slice(0, line.lastIndexOf(' ', 136)) + '…' : line;
}
let showcaseExamples = {};
// Thumbnails come only from the committed recipe-default renders (examples/recipe-thumbs-*, the set Make shows), never adult-tagged recipes.
function presetThumb(p) {
  const recipe = atelierRecipes.find(r => r.preset_id === p.id && /\/recipe-thumbs-/.test(showcaseExamples[r.id]?.url || '') && !(r.tags || []).some(t => /adult-illustration|hentai|nsfw/i.test(t)));
  return recipe ? showcaseExamples[recipe.id].url : '';
}
// Speed: the fastest recorded local run of this recipe, else the recipe's own "about N s/min" wording; nothing when neither exists.
function presetPace(p) {
  const runs = atelierRecipes.filter(r => r.preset_id === p.id && r.status === 'executed' && Number(r.evidence?.seconds) > 0).map(r => Number(r.evidence.seconds));
  let seconds = runs.length ? Math.min(...runs) : null, basis = 'Fastest recorded local run of this recipe';
  if (!seconds) { const m = /\babout (\d+(?:\.\d+)?)(?:\s*[-–]\s*\d+)?\s*(s|seconds|min|minutes)\b/i.exec(String(p.description || '')); if (m) { seconds = Number(m[1]) * (/^m/i.test(m[2]) ? 60 : 1); basis = 'Timing stated in the recipe description'; } }
  return seconds ? [seconds < 60 ? 'fast' : seconds > 300 ? 'slow' : 'medium', 'about ' + durationLabel(seconds), basis] : null;
}
function renderPresets() {
  if (!catalog) return;
  const query = $('#presetSearch').value.toLowerCase(), category = $('#categorySelect').value;
  const list = catalog.presets.filter(p => (mode === 'all' || (p.modality || 'image') === mode) && (category === 'All' || p.category === category) && [p.name,p.family,p.description,p.category].join(' ').toLowerCase().includes(query));
  $('#filteredCount').textContent = list.length;
  // Rebuilding the list must not drop keyboard focus: a picked recipe keeps it on its own rebuilt button (#772).
  const focused = document.activeElement?.closest?.('#presetList [data-id]')?.dataset.id;
  const card = p => {
    const pins = Array.isArray(pinMismatchByPreset[p.id]) ? pinMismatchByPreset[p.id] : [], missing = missingByPreset[p.id] || [], thumb = presetThumb(p), pace = presetPace(p);
    const pinBadge = pins.length ? '<em class="badge" title="' + esc(pins.join(', ')) + '">Model verification needs attention</em>' : '';
    const checks = globalThis.StudioReviewChecks && (p.modality || 'image') === 'image'
      ? StudioReviewChecks.summary((typeof assetState === 'undefined' ? [] : assetState.assets).map(a => typeof assetRecord === 'function' ? assetRecord(a.id) : a).filter(a => a && a.preset_id === p.id && a.media_type === 'image'), StudioReviewChecks.forPreset(p)) : null;
    return '<button class="preset ' + (selected?.id === p.id ? 'chosen' : '') + '" data-id="' + esc(p.id) + '" title="' + esc(p.description || '') + '" aria-describedby="preset-description-' + esc(p.id) + '">' + (thumb ? '<img class="preset-thumb" src="' + esc(thumb) + '" alt="" loading="lazy">' : '') + '<b>' + esc(p.name) + '</b><span id="preset-description-' + esc(p.id) + '">' + esc(p.description || '') + '</span><div class="recipe-meta"><span>' + esc(p.family || p.category) + '</span>'
      + (pace ? '<em class="badge pace ' + pace[0] + '" title="' + esc(pace[2]) + '">' + esc(pace[1]) + '</em>' : '')
      + (missing.length ? '<em class="badge need" title="' + esc(missing.join(', ')) + '">Needs download</em>' : '') + pinBadge
      + (checks !== null ? '<span class="preset-check-count muted" title="Owner answers from pictures on the loaded Library page">' + (checks ? 'Loaded checks: ' + esc(checks) : 'Not reviewed yet') + '</span>' : '') + '</div></button>';
  };
  $('#presetList').innerHTML = PICKER_GROUPS.map(([id, label]) => [id, label, list.filter(p => presetGroup(p) === id)]).filter(g => g[2].length)
    .map(([id, label, items]) => '<section class="preset-group" data-group="' + id + '"><h3>' + esc(label) + '</h3><div class="preset-group-items">' + items.map(card).join('') + '</div></section>').join('') || '<p class="muted">No recipes match. Try another collection or search.</p>';
  if (focused) ([...$('#presetList').querySelectorAll('[data-id]')].find(button => button.dataset.id === focused) || $('#presetSearch'))?.focus({preventScroll:true});
}
function updateReady() {
  const missing = missingByPreset[selected?.id] || [];
  const modeBlock = i2vModeBlocker();
  const mode = selected?.i2v_modes?.find(spec => spec.id === $('#i2vMode')?.value), note = $('#i2vModeNote');
  if (note && mode) note.textContent = [modeBlock, mode.description, mode.warning].filter(Boolean).join(' ');
  $('#generate').disabled = submitting || (typeof backendSwitching !== 'undefined' && backendSwitching) || (typeof backendWorkBlocker !== 'undefined' && !!backendWorkBlocker) || !online || !workerAlive || !schemaAvailable || !selected || !!selected.runtime_block || !!modeBlock || missing.length > 0 || (typeof referencesReady==='function'&&!referencesReady()) || continuationBlockers().length > 0;
  const env = ($('#activeBackend')?.textContent || '').trim(); // the running model environment (backends.js writes it); the pill names it
  const healthText = online === null ? healthError ? 'Readiness unavailable' : 'Checking ComfyUI…' : !workerAlive ? 'Studio worker unavailable' : !online ? 'ComfyUI offline' : !schemaAvailable ? 'Checking node readiness' : missing.length ? 'Recipe needs models' : env ? env + ' · connected' : 'ComfyUI connected';
  if ($('#health').textContent !== healthText) $('#health').textContent = healthText;
  $('#health').className = 'pill ' + (online && workerAlive && schemaAvailable && !missing.length ? 'ready' : online === null && !healthError ? '' : 'offline');
  scheduleTimeEstimate();
  if(typeof StudioMake!=='undefined')StudioMake.refreshReadiness?.();
}
const activeLoraSlots = () => loraSlotKeys.filter(k => selected && (selected[loraNameKey(k)] || selected.bindings_extra?.[loraNameKey(k)]));
const loraEntry = name => (name && knowledge?.loras?.[name]) || null;
function renderLoraSlots() {
  const slots = activeLoraSlots(), box = $('#loraSlots');
  box.hidden = !slots.length;
  if (!slots.length) { box.innerHTML = ''; return; }
  const missing = selected.missing_loras || [];
  const kept = {};
  for (const select of box.querySelectorAll('select[data-key]')) if (select.value) kept[select.dataset.key] = select.value;
  box.innerHTML = '<div class="section-title"><h3>Adapter stack</h3><small>Strength 0 turns a slot off and removes it from the submitted graph</small></div>'
    + (missing.length ? '<p class="lora-missing">Authored adapters not installed: ' + esc(missing.join(', ')) + '</p>' : '')
    + slots.map((key,index) => {
      const nameKey = loraNameKey(key), authored = selected.defaults?.[nameKey] || '';
      const options = installedLoras;
      const base = !options.length ? (authored ? [authored] : []) : authored && !options.includes(authored) ? [authored, ...options] : options;
      const extra = kept[nameKey];
      const list = extra && !base.includes(extra) ? [extra, ...base] : base;
      const chosen = extra || authored;
      return '<div class="lora-slot"><label class="lora-file"><span>Slot ' + (index + 1) + '</span><select data-key="' + nameKey + '">' + (list.length ? '' : '<option value="">No installed adapter found</option>') + list.map(v => '<option value="' + esc(v) + '"' + (v === chosen ? ' selected' : '') + '>' + esc(v) + (v === extra && !options.includes(v) ? ' (recorded, not in the list)' : '') + '</option>').join('') + '</select></label>'
        + '<label class="lora-strength"><span>Strength <small class="lora-range" title="Recommended strength range" data-range="' + esc(key) + '"></small></span><input data-key="' + key + '" type="number" min="0" max="2" step="0.05"></label>'
        + '<small class="lora-hint" data-hint="' + esc(key) + '"></small></div>';
    }).join('');
}
// #278 J1: settings-kb trigger_position is start / end / anywhere / none (one entry says "start of prompt").
function triggerPlace(position) {
  const raw = String(position || '').trim(), p = raw.toLowerCase().replace(/\s+of\s+(the\s+)?prompt$/, '');
  return !p || p === 'none' ? '' : ({start:'put it at the start of the prompt', end:'put it at the end of the prompt', anywhere:'put it anywhere in the prompt'})[p] || 'placement: ' + raw;
}
const loraRange = entry => Array.isArray(entry?.strength) ? entry.strength.filter(Number.isFinite) : [];
// A newly chosen adapter starts at the knowledge base's recommended strength; a recorded 0 means "off in recipes", not a
// recommendation, so it falls back to the slot's authored strength, else 1.0, kept inside the recorded range.
function recommendedStrength(key, entry) {
  if (Number(entry?.default) > 0) return Number(entry.default);
  const authored = Number(selected?.defaults?.[key]), top = Math.max(...loraRange(entry), 0);
  const value = authored > 0 ? authored : 1, range = loraRange(entry);
  return range.length ? Math.max(Math.min(...range), Math.min(value, top)) : value;
}
let autoTriggers = {}; // slot key -> the exact fragment this page added to the prompt for that slot
const promptToken = trigger => '(?<![\\p{L}\\p{N}_])' + String(trigger).replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(?![\\p{L}\\p{N}_])';
const promptHas = (text, trigger) => RegExp(promptToken(trigger), 'iu').test(String(text));
function addTrigger(key, auto) {
  const field = $('#positive'), entry = loraEntry(getControl(loraNameKey(key))?.value), trigger = entry?.trigger;
  if (!field || !selected?.positive || !trigger) return '';
  if (promptHas(field.value, trigger)) return 'The trigger ' + trigger + ' is already in the prompt.';
  const text = field.value.replace(/[\s,]+$/, ''), start = /^start/i.test(String(entry.trigger_position || '').trim());
  const fragment = start ? trigger + (text ? ', ' : '') : (!text ? '' : /[.!?;:]$/.test(text) ? ' ' : ', ') + trigger;
  field.value = start ? fragment + text : text + fragment;
  if (auto) autoTriggers[key] = fragment;
  field.dispatchEvent(new Event('input', {bubbles: true}));
  return 'Added the trigger ' + trigger + ' to the ' + (start ? 'start' : 'end') + ' of the prompt.';
}
// Only the exact fragment added for this slot is removed; text the user edited around it stays as typed.
function dropAutoTrigger(key) {
  const fragment = autoTriggers[key], field = $('#positive');
  if (!fragment || !field) return '';
  // Another enabled slot still needs the same trigger: hand the fragment over instead of removing it.
  const trigger = fragment.replace(/^[, ]+|[, ]+$/g, ''), other = activeLoraSlots().find(k => k !== key && Number(getControl(k)?.value) > 0 && String(loraEntry(getControl(loraNameKey(k))?.value)?.trigger || '').toLowerCase() === trigger.toLowerCase());
  if (other) { autoTriggers[other] = fragment; delete autoTriggers[key]; return ''; }
  // Still a whole token where it was put: a leading fragment at the very start, a trailing one before a comma or the end.
  const literal = fragment.split(trigger).map(text => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join(promptToken(trigger)), token = fragment.endsWith(', ') ? RegExp('^' + literal, 'iu') : RegExp(literal + '(?=\\s*(,|$))', 'iu');
  if (!token.test(field.value)) return '';
  delete autoTriggers[key];
  field.value = field.value.replace(token, ''); field.dispatchEvent(new Event('input', {bubbles: true}));
  return 'Removed the trigger ' + fragment.replace(/^[, ]+|[, ]+$/g, '') + ' added for the previous adapter.';
}
function chooseLora(key) {
  const removed = dropAutoTrigger(key), entry = loraEntry(getControl(loraNameKey(key))?.value), input = getControl(key), strength = recommendedStrength(key, entry);
  if (input) { input.value = String(strength); input.dispatchEvent?.(new Event('input', {bubbles: true})); }   // the draft bridge saves on input/change
  return [removed, 'Strength set to ' + strength + (Number(entry?.default) > 0 ? ' (recommended).' : ' (no recommended strength recorded).'), addTrigger(key, true)].filter(Boolean).join(' ');
}
function updateLoraHints() {
  activeLoraSlots().forEach(key => {
    const hint = document.querySelector('[data-hint="' + key + '"]'), range = document.querySelector('[data-range="' + key + '"]'); if (!hint) return;
    const entry = loraEntry(getControl(loraNameKey(key))?.value), span = loraRange(entry), place = triggerPlace(entry?.trigger_position);
    if (range) range.textContent = span.length ? '· ' + (span[0] === span[1] ? span[0] : span[0] + '–' + span[1]) : '';
    if (!entry) { hint.innerHTML = ''; return; }
    const recommended = Number(entry.default) > 0 ? Number(entry.default) : null, off = Number(getControl(key)?.value) === 0;
    const present = entry.trigger && promptHas($('#positive')?.value || '', entry.trigger);
    const words = (entry.trigger ? 'Trigger: ' + entry.trigger + (present ? ' · in the prompt' : place ? ' · ' + place : '') : (entry.label || 'No trigger word')) + (recommended ? ' · recommended ' + recommended : '');
    hint.innerHTML = '<span>' + esc(words) + '</span>'
      + (entry.trigger && !present && selected?.positive ? ' <button type="button" class="subtle" data-lora-trigger="' + esc(key) + '">Add trigger to prompt</button>' : '')
      + (off ? ' <button type="button" class="subtle" data-lora-use="' + esc(key) + '">Use ' + esc(recommendedStrength(key, entry)) + '</button>' : '');
  });
}
function familyRecipes() { return atelierRecipes.filter(r => r.preset_id === selected?.id); }
function renderRecipeChoices() {
  const list = familyRecipes();
  $('#recipeWrap').hidden = !list.length;
  $('#recipeSelect').innerHTML = '<option value="">Recipe defaults</option>' + list.map((r,i) => '<option value="' + i + '">' + esc(r.name) + (r.available === false ? ' · missing adapters' : '') + '</option>').join('');
  $('#recipeNotes').innerHTML = '';
}
function describeRecipe(recipe) {
  return '<p><b>' + esc(recipe.name) + '</b> · ' + (recipe.status === 'executed' ? 'Generated locally; inspect separately' : 'Settings recorded, not executed here') + '</p>'
    + (recipe.notes ? '<p>' + esc(recipe.notes) + '</p>' : '')
    + (recipe.missing?.length ? '<p class="lora-missing">Not installed: ' + esc(recipe.missing.join(', ')) + '</p>' : '')
    + (recipe.evidence?.prompt_id ? '<small>ComfyUI prompt ' + esc(recipe.evidence.prompt_id) + (recipe.evidence.seconds ? ' · ' + esc(recipe.evidence.seconds) + ' s' : '') + '</small>' : '')
    + (recipe.sources || []).map(u => ' <small><a href="' + esc(safeUrl(u)) + '" target="_blank" rel="noreferrer">Source ↗</a></small>').join('');
}
function applyRecipe(recipe) {
  if (!recipe) return;
  if (recipe.preset_id !== selected?.id) {
    if (!catalog.presets.some(p => p.id === recipe.preset_id)) throw Error('This recipe needs a preset that is not in the library');
    selectPreset(recipe.preset_id);
  }
  const modeSpec=selected.i2v_modes?.find(mode=>mode.id===recipe.controls?.mode);
  if(modeSpec)applyI2VMode(modeSpec.id,false);
  const overrides={...(modeSpec?.controls||{}),...(recipe.controls||{})};
  const controls=continuationState?StudioContinuation.settings(selected,overrides,values()):overrides;
  Object.entries(controls).forEach(([k,v]) => { if(k==='mode')return;const el = k === 'positive' ? $('#positive') : k === 'negative' ? $('#negative') : getControl(k); if (el) el.value = v; });
  $('#batch').value = recipe.batch_count || 1; updateLoraHints(); updateReady();
  const index = familyRecipes().findIndex(r => r.id === recipe.id); if (index >= 0) $('#recipeSelect').value = String(index);
  renderNsfwIntel(recipe);
  $('#recipeNotes').innerHTML = describeRecipe(recipe) + (continuationState ? '<p>Only the setup changed. Your source and wording are retained; the recorded execution used the original example, not this image.</p>' : '');
  message(recipe.name + ' loaded. Review the settings before generating.' + (recipe.missing?.length ? ' Some adapters are not installed.' : ''));
  scheduleTimeEstimate(); recipeChanged();
}
async function loadAtelier(current = () => true, refresh = false) {
  // /api/options also warms the server's node schema, so the catalog's own
  // per-preset choices fill in on the next poll; until then this is the list.
  const epoch = ++atelierReadEpoch;
  let loras = [], nextKnowledge = null, recipes = [];
  try { loras = (await api('/api/options' + (refresh ? '?refresh' : ''))).loras || []; } catch (e) {}   // ?refresh skips the server's 120 s options cache
  try { nextKnowledge = await api('/api/knowledge'); } catch (e) {}
  try { recipes = (await api('/api/recipes')).recipes || []; } catch (e) {}
  if (epoch !== atelierReadEpoch || !current()) return;
  installedLoras = loras; knowledge = nextKnowledge; atelierRecipes = recipes;
  // Picker thumbnails only; the list renders without them and fills them in when the showcase arrives.
  try { import('/static/bundle-showcase.js').then(m => { showcaseExamples = m.default?.examples || {}; renderPresets(); }).catch(() => {}); } catch (e) {}
}
const NEGATIVE_COLLAPSE_KEY = 'studio-negative-collapsed';
function negativeCollapsed() { try { return sessionStorage.getItem(NEGATIVE_COLLAPSE_KEY) === '1'; } catch (e) { return false; } }
function rememberNegativeCollapse(open) { try { sessionStorage.setItem(NEGATIVE_COLLAPSE_KEY, open ? '0' : '1'); } catch (e) {} }
$('#negativeWrap')?.addEventListener('toggle', () => rememberNegativeCollapse($('#negativeWrap').open));
// A long recipe description is a research report above step 01: the card shows its first sentence and what the recipe
// asks you to type; the measurements and the licence paragraph stay one disclosure away (#422 slice A).
function insertWildcard(name) {
  const field = $('#positive'); if (!field || field.hidden) return;
  const token = '__' + name + '__';
  const start = field.selectionStart ?? field.value.length, end = field.selectionEnd ?? start;
  const before = field.value.slice(0, start), after = field.value.slice(end);
  const padLeft = before && !/\s$/.test(before) ? ' ' : '';
  const padRight = after && !/^\s/.test(after) ? ' ' : '';
  field.value = before + padLeft + token + padRight + after;
  const cursor = (before + padLeft + token).length;
  field.focus(); field.setSelectionRange(cursor, cursor);
  field.dispatchEvent(new Event('input', {bubbles: true}));
  if (typeof updateReady === 'function') updateReady();
}
let wildcardPreviewDigests = null;  // set only while a preview is shown; Generate carries it so a changed wildcard file is refused
function renderWildcardChips() {
  const host = $('#wildcardChips'); if (!host) return;
  const list = catalog?.wildcards || [];
  updateWildcardPreview();
  if (!selected?.positive || !list.length) { host.hidden = true; host.innerHTML = ''; return; }
  host.hidden = false;
  host.innerHTML = '<p class="muted">Insert __name__ or {a|b}. Preview each picture’s wording before Generate.</p>'
    + list.map(item => '<button type="button" data-wildcard="' + esc(item.name) + '" title="' + esc(item.count) + ' options">' + esc(item.name) + '</button>').join('');
}
let wildcardPreviewRevision = 0;
function wildcardPreviewReason() {
  return ['positive','negative'].some(key => selected?.[key] && /\{|__/.test($('#' + key)?.value || '')) ? '' : 'No wildcards in this prompt.';
}
function updateWildcardPreview() {
  wildcardPreviewRevision++; wildcardPreviewDigests = null;
  const controls = $('#wildcardPreviewControls'); if (!controls) return;
  const reason = wildcardPreviewReason();
  // Shown only when the prompt has wildcard syntax: a preview of nothing is noise and the Create view keeps its height budget.
  controls.hidden = (!selected?.positive && !selected?.negative) || !!reason;
  $('[data-wildcard-preview]').disabled = !!reason; $('#wildcardPreviewReason').textContent = reason; $('#wildcardPreview').textContent = '';
}
async function previewWildcardWording() {
  const button = $('[data-wildcard-preview]'), output = $('#wildcardPreview');
  if (!button || !output || button.disabled || wildcardPreviewReason()) return;
  const revision = wildcardPreviewRevision, captured = globalThis.StudioPrivacy?.capture?.(), current = () => revision === wildcardPreviewRevision && output === $('#wildcardPreview') && (!captured || captured.revision === globalThis.StudioPrivacy?.capture?.().revision);
  button.disabled = true; output.textContent = 'Previewing wording…';
  try {
    const result = await post('/api/wildcards/preview', {preset_id:selected.id,...continuationPayload(),...tilePayload(),...parallaxPayload(),controls:values(),references:attachedReferencePayload(),parent_assets:parentAssets,batch_count:$('#batch').value,expected_template_sha256:recipeTemplateHash}, privacyOptions(captured));
    if (!current()) return;
    wildcardPreviewDigests = result.members.length && Object.keys(result.wildcard_files || {}).length ? result.wildcard_files : null;
    output.innerHTML = result.members.length ? '<p class="muted">Preview only. Generate refuses if a file changed since.</p><ol>' + result.members.map(m => '<li><small>Picture ' + esc(m.index + 1) + ' · Seed ' + esc(m.seed_unknown ? 'unknown' : m.seed_text ?? m.seed) + '</small><div>' + esc(m.positive) + '</div>' + (m.negative ? '<div><small>Avoid: ' + esc(m.negative) + '</small></div>' : '') + (m.truncated ? '…' : '') + '</li>').join('') + '</ol>' : '<p class="muted">No wildcards in this prompt.</p>';
  } catch (e) { if (current()) output.innerHTML = '<p class="error">' + esc(e.message) + '</p>'; }
  finally { if (current()) button.disabled = !!wildcardPreviewReason(); }
}
function renderNsfwIntel(recipe=null) {
  const box = $('#nsfwIntel'), body = $('#nsfwIntelBody');
  if (!box || !body) return;
  const lab = knowledge?.nsfw_lab;
  const family = selected?.family || '';
  const entry = lab?.families?.[family];
  // Adult-lab notes show for adult recipes and for a restored saved setup (its recipe classification is not stored); not on ordinary recipes.
  const adult=/\b(nsfw|hentai|explicit)\b/i.test([selected?.id,selected?.name,...(recipe?.tags||[]),recipe?.name].join(' '));
  if (!selected?.positive || !lab || !entry || (!adult && !recipe?.saved)) { box.hidden = true; body.innerHTML = ''; return; }
  box.hidden = false;
  const wild = (lab.wildcards || []).map(w => '<li><code>__' + esc(w.name) + '__</code> — ' + esc(w.use) + '</li>').join('');
  body.innerHTML = '<p class="muted">' + esc(lab.caveat || '') + '</p>'
    + '<p><b>Undress</b> ' + esc(entry.undress || '') + '</p>'
    + '<p><b>Finish</b> ' + esc(entry.attractive || '') + '</p>'
    + '<p><b>Watch</b> ' + esc(entry.avoid || '') + '</p>'
    + (wild ? '<ul>' + wild + '</ul>' : '')
    + (lab.gallery ? '<p><a href="' + esc(lab.gallery) + '">Open the lab collection</a></p>' : '');
}
function recipeCard(preset) {
  const description = String(preset.description || ''), note = String(preset.commercial_note || '');
  const cut = description.length > 260 ? description.search(/\.\s(?=[A-Z])/) : -1;
  if (cut < 40) return '<p>' + esc(description) + '</p><small>' + esc(note) + '</small>';
  const fills = typeof StudioContinuation !== 'undefined' ? StudioContinuation.fills(preset, preset.continuation_prompt) : [];
  const typing = fills.length ? '<p class="recipe-typing">You fill in: ' + esc(fills.map(f => f.label.toLowerCase()).join(' · ')) + '.</p>' : '';
  return '<p>' + esc(description.slice(0, cut + 1)) + '</p>' + typing + '<details class="create-context-help recipe-more"><summary>More about this recipe</summary><p>' + esc(description.slice(cut + 1).trim()) + '</p><small>' + esc(note) + '</small></details>';
}
function renderSelected() {
  if (!selected) return;
  $('#selectedPreset').innerHTML = '<span class="badge">' + esc(selected.family || selected.category) + '</span> <span class="badge ' + (selected.verified ? 'tested' : '') + '">' + (selected.verified ? 'Run recorded · review separate' : 'Experimental · review separate') + '</span><h2>' + esc(selected.name) + '</h2>' + recipeCard(selected);
  $('#positiveWrap').hidden = !selected.positive;
  $('#positive').value = selected.defaults?.positive || ''; $('#negative').value = selected.defaults?.negative || ''; $('#negativeWrap').hidden = !selected.negative;
  renderWildcardChips();
  renderNsfwIntel();
  // What to avoid is part of the brief, not an advanced setting: open it whenever the recipe binds it,
  // and keep it collapsible. A manual collapse is remembered for this tab only (#278 friction 3).
  if (selected.negative) $('#negativeWrap').open = !negativeCollapsed();
  $('#pipeline').innerHTML = (selected.stages || ['Load model','Conditioning','Sample','Decode','Save output']).map(s => '<span>' + esc(s) + '</span>').join('');
  const variants = selected.variants || [{name:'3-seed audition',batch_count:3}];
  $('#variants').innerHTML = variants.map((v,i) => '<button data-variant="' + i + '"><b>' + esc(v.name) + '</b>' + (selected.reference && typeof StudioContinuation !== 'undefined' ? '<small>' + esc(StudioContinuation.variantHelp(selected,v)) + '</small>' : '') + '</button>').join('');
  const i2vModeControl = selected.i2v_modes?.length ? '<label>I2V mode<select id="i2vMode" data-key="mode">' + selected.i2v_modes.map(spec => '<option value="' + esc(spec.id) + '">' + esc(spec.name || spec.id) + '</option>').join('') + '</select><small id="i2vModeNote"></small></label>' : '';
  const specs = [['seed','Seed','number','min="0" max="9007199254740991" step="1"'],['steps','Steps','number','min="1" max="150"'],['cfg','Guidance (CFG)','number','min="0" max="30" step="0.1"'],['width','Width','number','min="64" max="' + ((selected.dimension_limits || [])[1] || 1536) + '" step="' + (selected.dimension_multiple || 8) + '"'],['height','Height','number','min="64" max="' + ((selected.dimension_limits || [])[1] || 1536) + '" step="' + (selected.dimension_multiple || 8) + '"'],['denoise','Denoise','number','min="0" max="1" step="0.01"'],['style_weight','Style weight','number','min="0" max="2" step="0.05"'],['pose_strength','Pose strength','number','min="0" max="2" step="0.05"'],['ref_guidance','Reference strength','number','min="0" max="10" step="0.1"'],['depth_cut','Cut the depth map below (% of its height; 100 = keep all)','number','min="0" max="100" step="1"'],['lora','LoRA strength','number','min="0" max="2" step="0.05"'],['lora2','LoRA 2 strength','number','min="0" max="2" step="0.05"'],['lora3','LoRA 3 strength','number','min="0" max="2" step="0.05"'],['lora4','LoRA 4 strength','number','min="0" max="2" step="0.05"'],['lora5','LoRA 5 strength','number','min="0" max="2" step="0.05"'],['lora6','LoRA 6 strength','number','min="0" max="2" step="0.05"'],['frames','Frames','number','min="5" max="365" step="' + (selected.frame_grid || 1) + '"'],['fps','Frames per second','number','min="1" max="60" step="1"'],['sampler','Sampler','select',''],['scheduler','Schedule','select','']];
  const inStack = new Set(activeLoraSlots().flatMap(k => [k, loraNameKey(k)]));
  $('#controls').innerHTML = i2vModeControl + specs.filter(([k]) => (selected[k] || selected.bindings_extra?.[k]) && !inStack.has(k)).map(([key,label,type,attrs]) => {
    if(['width','height'].includes(key)&&selected.dimension_limits)attrs='min="'+selected.dimension_limits[0]+'" max="'+selected.dimension_limits[1]+'" step="'+(selected.dimension_multiple||8)+'"';
    if (type === 'select') return '<label>' + label + '<select data-key="' + key + '">' + (selected.choices?.[key] || []).map(v => '<option>' + esc(v) + '</option>').join('') + '</select></label>';
    if (key === 'lora' && typeof selected.defaults?.lora === 'string') { type='text'; attrs=''; label='LoRA filename'; }
    return '<label>' + label + '<input data-key="' + key + '" type="' + type + '" ' + attrs + '>' + (key === 'frames' ? '<small>' + (selected.family==='MiniMax H3'?'24fps · 124 ≈ 5.2s · use 17k+5 frames':'24fps · 81 ≈ 3.4s · use 4k+1 frames') + '</small>' : '') + '</label>';
  }).join('');
  renderLoraSlots(); autoTriggers = {};
  controlKeys.forEach(k => { const input=getControl(k); if (input) input.value=selected.defaults?.[k] ?? ''; });
  if (selected.i2v_modes?.length) applyI2VMode(selected.i2v_default_mode || selected.i2v_modes[0].id, false);
  updateLoraHints(); renderRecipeChoices();
  $('#referenceWrap').hidden = !selected.reference; $('#lastReferenceWrap').hidden = !selected.last_reference; $('#referenceHint').textContent = referenceHint(); $('#referenceLabel').textContent = selected.reference_label || 'Reference / first frame'; $('#lastReferenceLabel').textContent = selected.last_reference_label || 'Last frame'; $('#lastReferenceHint').textContent = selected.last_reference_hint || 'Use the same image at both ends for a loop experiment.';
  if(typeof renderReferenceSlots==='function')renderReferenceSlots();
  $('#workflow').href = '/api/workflows/' + encodeURIComponent(selected.id);
  $('#visualWorkflow').hidden = !selected.visual; $('#visualWorkflow').href = $('#workflow').href + '?visual';
  $('#sourceLink').hidden = !selected.source; $('#sourceLink').href = safeUrl(selected.source);
  $('#generate').textContent = selected.modality === 'video' ? 'Generate video →' : selected.modality === '3d' ? 'Generate mesh →' : 'Generate image →';
  updateReady(); inspectSelected();
  if(selected.runtime_block) message(selected.runtime_block,true);
}
function dependencyMarkup(r) {
  const present=r.present===true, note=r.note || (present?'File present':r.present===false?'Missing · place in the indicated folder':'Availability unknown · inspect this requirement');
  const installation=!present&&r.installable!==true ? '<br><small>'+esc(r.install_note || 'Automatic installation is unavailable; inspect the source and exact destination.')+'</small>' : '';
  const copy=typeof r.path==='string'&&r.path ? '<button data-copy="'+esc(r.path)+'" title="Copy full file path">Copy path</button>' : '';
  const installable=r.present===false&&r.asset_id&&r.installable===true;
  return '<div class="dependency '+(present?'':'missing')+'"><span class="dot">'+(present?'●':'○')+'</span><div class="file-text"><code>'+esc(r.file)+'</code><small>'+esc(note)+'</small>'+installation+'</div>'+copy+(installable?'<button data-install="'+esc(r.asset_id)+'">Install</button>':'')+'</div>';
}
// A recipe ID alone cannot reject A→B→A or repeated-check responses.
let inspectionEpoch=0, inspectionController=null;
async function inspectSelected() {
  const epoch=++inspectionEpoch, preset=selected, id=preset?.id;
  inspectionController?.abort();inspectionController=null;
  if(!id)return;
  const controller=typeof AbortController==='function'?new AbortController():null;
  inspectionController=controller;
  const current=()=>epoch===inspectionEpoch&&selected===preset;
  $('#dependencyCount').textContent='Checking…';
  $('#dependencies').textContent='Checking required files for '+(preset.name||id)+'…';
  $('#dependencies').setAttribute?.('aria-busy','true');
  $('#nodeList').innerHTML='';$('#graphPreview').textContent='';
  let timer=null;
  const deadline=new Promise((_,reject)=>{
    if(typeof setTimeout==='function')timer=setTimeout(()=>{controller?.abort();reject(Error('Required-file check timed out. No installation or generation was started.'));},15000);
  });
  try {
    const data=await Promise.race([api('/api/inspect/'+encodeURIComponent(id),{signal:controller?.signal}),deadline]);
    if(!current())return;
    if(!Array.isArray(data?.requirements)||!Array.isArray(data.nodes)||!data.graph||typeof data.graph!=='object')throw Error('The required-file response is incomplete.');
    // Build all markup before publishing any successful count.
    const requirements=data.requirements.map(dependencyMarkup).join('')||'<p class="muted">No separate weight files in this workflow.</p>';
    const nodes=data.nodes.map(n=>'<code>'+esc(n.type)+'</code>').join('');
    const graph=JSON.stringify(data.graph,null,2);
    $('#dependencyCount').textContent=data.requirements.filter(r=>r.present===true).length+' / '+data.requirements.length+' present';
    $('#dependencies').innerHTML=requirements;$('#nodeList').innerHTML=nodes;$('#graphPreview').textContent=graph;
  } catch(e) {
    if(!current())return;
    $('#dependencyCount').textContent='Unavailable';
    $('#dependencies').innerHTML='<p class="error" role="status">Could not check required files for '+esc(preset.name||id)+': '+esc(e.message)+'</p><button type="button" data-inspect-retry="'+esc(id)+'">Recheck required files</button>';
  } finally {
    if(timer!==null)clearTimeout(timer);
    if(current()){$('#dependencies').setAttribute?.('aria-busy','false');inspectionController=null;}
  }
}

function selectPreset(id, reset=true, transition=false, blankPrompt=false) {
  const next=catalog.presets.find(p=>p.id===id);if(!next)throw Error('This preset is unavailable.');
  if(continuationState&&!transition&&(id!==selected?.id||reset))throw Error('You are continuing an image. Use “Leave this continuation” before loading a different recipe, or reopen Continue with this asset to choose another route.');
  if(transition){continuationState=null;continuationSource=null;}
  if(reset||id!==selected?.id){tileState=null;parallaxState=null;}
  recipeTemplateHash=null;
  if(typeof StudioLooks!=='undefined')StudioLooks.clearApplication();
  selected=blankPrompt?{...next,defaults:{...next.defaults,positive:'',negative:''}}:next; recipeChanged();
  if(reset) clearReference(); $('#batch').value=1; renderPresets(); renderSelected(); recipeChanged(); // Refresh targets against the rendered recipe, after early invalidation.
  // The status line is for events; a blocked recipe's reason is the readiness line beside Generate (QA create-4).
  message('');
}
async function refreshHealth() {
  try {
    const h=await api('/api/health'); online=h.online; workerAlive=h.worker_alive!==false; schemaAvailable=!!h.schema_available; healthError=false; missingByPreset=h.missing_models || {}; pinMismatchByPreset=h.pin_mismatch || {};
    if(typeof renderRecovery==='function')renderRecovery(h.recovery);
    const failure=$('#workerFailure'),lost=h.worker_failure;if(failure){failure.hidden=!lost;failure.title=lost&&!lost.private?String(lost.id):'';failure.textContent=lost?.private?'A private work failure could not be saved. Nothing was resubmitted. Open Private history to inspect it before restarting the Studio.':lost?'Failure record not saved for job '+String(lost.id).slice(0,8)+' ('+lost.action+'). Nothing was resubmitted. Once no other program is holding files in the runs folder, open this job and note its prompt ID, or use Resume observation, before restarting the Studio.':'';}
    if(h.devices?.[0]) $('#hardware').textContent=h.devices[0].name.replace(/^cuda:\d+ /,'').replace(' : native','') + ' · ' + (h.devices[0].vram_total/1024**3).toFixed(0) + ' GB VRAM';
    if(h.comfy_url) $('#comfyLink').href=safeUrl(h.comfy_url);
    updateReady();
    if(!online) message('ComfyUI is offline. Start it with the Asset Studio launcher.',true);
    else if(!schemaAvailable) message('The node schema is unavailable; readiness cannot yet be verified.',true);
    else if(missingByPreset[selected?.id]?.length) message('This recipe needs: ' + missingByPreset[selected.id].join(', '),true);
    if(catalog) renderPresets();
  } catch(e) { online=null; schemaAvailable=false; healthError=true; updateReady(); }
}
function health(){return readPoller?readPoller.refresh('health'):refreshHealth();}
function values() {
  const c={}; if(selected.positive)c.positive=$('#positive').value; if(selected.negative)c.negative=$('#negative').value;
  controlKeys.forEach(k=>{const input=getControl(k); if(input&&input.value!=='')c[k]=input.value;});
  if(selected.i2v_modes?.length && $('#i2vMode')?.value)c.mode=$('#i2vMode').value;
  if(selected.reference&&uploaded)c.reference=uploaded; if(selected.last_reference&&lastUploaded)c.last_reference=lastUploaded; return c;
}
async function uploadInput(id,captured,file=$('#'+id).files[0]) {
  if(!file)return null;
  if(file.size>20*1024*1024)throw Error('Reference image exceeds 20 MiB');
  return (await api('/api/upload',{method:'POST',headers:{'Content-Type':file.type,'X-Filename':file.name,...privacyOptions(captured).headers},body:file})).file;
}
function mediaCard(job,index,output) {
  const id=esc(job.id), base='/api/image/'+id+'/'+index, url=globalThis.StudioPrivacy?.mediaUrl(base,job)||base, type=output.media_type || 'image', prompt=esc(job.controls.positive || job.preset_name), open=expandedPrompts.has(job.id+':'+index);
  const media=type==='video'?'<video controls preload="metadata" src="'+url+'"></video>':type==='audio'?'<audio controls src="'+url+'"></audio>':type==='3d'?'<model-viewer loading="lazy" camera-controls touch-action="pan-y" environment-image="neutral" shadow-intensity="0.7" src="'+url+'" alt="'+esc(job.preset_name)+' mesh"><span slot="poster">Load interactive 3D preview</span></model-viewer>':'<img loading="lazy" src="'+url+'" alt="'+esc(job.preset_name)+' output">';
  return '<article class="imageCard" data-output="'+id+':'+esc(index)+'">'+media+'<div class="card-actions">'+(type==='image'?'<button class="pin" data-job="'+id+'" data-index="'+index+'">Compare</button><button class="reference-output" data-job="'+id+'" data-index="'+index+'">Use as reference</button><button class="reference-output" data-preset="anime-detail-fix" data-job="'+id+'" data-index="'+index+'" title="Repaint detected hands and faces; review settings before generating">Fix hands &amp; face</button><button class="reference-output" data-preset="krea-refine" data-job="'+id+'" data-index="'+index+'" title="Open Krea image refinement; review settings before generating">Refine image</button><button class="reference-output" data-preset="wan22-i2v" data-job="'+id+'" data-index="'+index+'">Animate</button><button class="reference-output" data-preset="trellis-auto-cutout" data-job="'+id+'" data-index="'+index+'">Make 3D</button>':'')+'<a download="'+esc(output.filename || 'asset')+'" href="'+url+'">Download</a><button class="recipe" data-job="'+id+'">Recipe</button></div>'+(window.StudioOutputReview?.markup(output)||'')+'<p class="run-prompt'+(open?' run-prompt-expanded':'')+'" title="'+prompt+'">'+prompt+'</p><button type="button" class="make-link run-prompt-more" aria-expanded="'+open+'">'+(open?'Hide prompt':'Show prompt')+'</button><p><small>Seed '+esc(output.seed ?? job.controls.seed ?? 'default')+' · '+esc(job.preset_name)+'</small></p>'+lookNote(job,output)+tileNote(job,output)+parallaxNote(job,output)+'</article>';
}
// Prompts the user opened stay open across gallery rerenders (polls, filters, Show more) (Codex P2 on #1588); kept beside mediaCard for tests that slice it.
// Also carries the empty-picture advisory (#1704): a completed job whose still is one flat colour or fully transparent is said so,
// next to the picture, and nothing else changes (no rejection, deletion or acceptance).
function lookNote(job,output){
  const empty=output.empty_picture?'<p class="make-warn"><small>'+(output.empty_picture==='transparent'?'Fully transparent':'One flat colour')+': most likely a failed run, not a result.</small></p>':'';
  if(!job.look)return empty;
  const origin='Prepared with '+job.look.name+' (revision '+job.look.revision+')',metrics=output.text_safe;
  let detail='';
  if(job.look.options?.quiet_wall){
    if(metrics?.error)detail='Quiet-left check unavailable: '+metrics.error;
    else if(metrics)detail='Quiet-left detail check: left '+(metrics.left_edge_density*100).toFixed(1)+'%, right '+(metrics.right_edge_density*100).toFixed(1)+'% edge density; '+metrics.comparison+'. Detail proxy only; review text legibility yourself.';
    else detail='Quiet-left detail check unavailable.';
  }
  return empty+'<p><small>'+esc(origin)+(detail?'<br>'+esc(detail):'')+'</small></p>';
}
var expandedPrompts=expandedPrompts||new Set();
function toggleRunPrompt(button){
  const card=button.closest('.imageCard'),prompt=card.querySelector('.run-prompt'),expanded=button.getAttribute('aria-expanded')!=='true';
  if(expanded)expandedPrompts.add(card.dataset.output);else expandedPrompts.delete(card.dataset.output);
  prompt.classList.toggle('run-prompt-expanded',expanded);button.setAttribute('aria-expanded',String(expanded));button.textContent=expanded?'Hide prompt':'Show prompt';
}
// Make seamless (#1220): a finished tile shows its seam score; a completed seam repaint that has no tile yet offers Finish tile.
function tileNote(job,output){
  if(output.tile)return '<p class="tileNote"><small>'+esc(output.tile.summary)+'</small></p>';
  if(!job.tile||job.status!=='completed'||job.tile_finish?.job_id)return '';
  const failed=job.tile_finish?.error;
  return '<p class="disabledReason"><small>'+esc(failed?'Tile not finished: '+failed:'This seam repaint has no finished tile yet.')+'</small></p><button class="finishTile" data-job="'+esc(job.id)+'" title="Composite, flatten, measure the seam and build the 3×3 preview. Nothing is generated.">Finish tile</button>';
}
// A parallax stage's card: its split when there is one, else what is missing and the one next press.
function parallaxNote(job,output){
  if(output.parallax){const p=output.parallax;return '<p class="tileNote"><small>'+esc(p.layer==='strip'?'Parallax strip, camera left / centre / right. ':p.layer[0].toUpperCase()+p.layer.slice(1)+' layer, shift '+p.shift_px+' px. ')+esc(p.summary)+'</small></p>';}
  const claim=job.parallax;if(!claim||job.status!=='completed')return '';
  const other=claim.stage==='plate'?'isolate':'plate',name={plate:'clean plate',isolate:'isolate'},id=esc(job.id),finish=job.parallax_finish;
  const retainedOther=finish?.stages?.[other],pair=typeof retainedOther==='string'?' data-other-job="'+esc(retainedOther)+'"':'',recording=finish?.recording_error?' Split status was not saved: '+finish.recording_error+'.':'';
  if(finish?.job_id)return '<p class="tileNote"><small>Layers split: '+esc(finish.summary||'see the Parallax layers assets')+esc(recording)+'</small></p>'+(recording?'<button class="parallaxFinish" data-job="'+id+'"'+pair+'>Save split status</button>':'');
  if(['queued','running'].includes(finish?.status))return '<p class="tileNote"><small>'+(finish.status==='queued'?'Layer split queued.':'Splitting layers.')+' Both edits are complete; queued generations can continue.'+esc(recording)+'</small></p>';
  const siblings=jobs.filter(j=>j.parallax?.plan_id===claim.plan_id&&j.parallax.stage===other),done=siblings.find(j=>j.status==='completed'),live=siblings.find(j=>['queued','waiting','submitting','running','uncertain'].includes(j.status));
  const failed=finish?.error?'Layers not split: '+finish.error+' ':'';
  if(done)return '<p class="disabledReason"><small>'+esc((failed||'Both edits are in; the layers are not split yet.')+recording)+'</small></p><button class="parallaxFinish" data-job="'+id+'"'+pair+' title="Register both edits, build the far, mid and near layers, measure the recomposite error and make the strip. Nothing is generated.">Split layers</button>';
  if(live?.status==='uncertain')return '<p class="tileNote"><small>The '+name[other]+' edit is uncertain: check it in Recent runs or Problems. Do not press Generate again for it; the layers split once it completes.</small></p>';
  if(live)return '<p class="tileNote"><small>The '+name[other]+' edit is '+esc(live.status)+'; the layers split when it completes.</small></p>';
  const recovery=typeof window!=='undefined'?window.StudioParallaxRecovery:null,parallaxAvailable=!!recovery?.mounted;
  // Until the recovery controller mounts (it loads after the page), say it is loading; only a failed mount asks for a reload.
  const parallaxWhy=recovery?.failed||(!recovery&&typeof document!=='undefined'&&document.readyState==='complete'&&performance.now()>15000)?'Parallax staging is unavailable: reload the page.':'Parallax staging is still loading.';
  if(!parallaxAvailable)return '<p class="disabledReason"><small>This '+name[claim.stage]+' has no '+name[other]+' edit yet.</small></p><p class="disabledReason"><small>'+parallaxWhy+'</small></p><button class="parallaxStage" data-job="'+id+'" data-stage="'+other+'" disabled title="'+parallaxWhy+'">Load the '+name[other]+' edit</button>';
  return '<p class="disabledReason"><small>This '+name[claim.stage]+' has no '+name[other]+' edit yet.</small></p><button class="parallaxStage" data-job="'+id+'" data-stage="'+other+'" title="Load the '+name[other]+' words for this picture into Full editor. Nothing runs until you press Generate.">Load the '+name[other]+' edit</button>';
}
function renderCompare() { $('#compare').hidden=!pinned.length; $('#compareImages').innerHTML=pinned.map(p=>{const url='/api/image/'+esc(p.job)+'/'+esc(p.index);return '<img src="'+esc(globalThis.StudioPrivacy?.mediaUrl(url,jobs.find(j=>j.id===p.job))||url)+'" alt="Pinned comparison">';}).join(''); }
const mixedBatchCommands = new Map(), mixedBatchBusy = new Set();
function renderMixedBatch(job) {
  const batch=job.mixed_batch;if(!batch)return '';
  if(!batch.revision)return '<p role="status">'+esc(batch.message)+'</p>';
  const known=(batch.known||[]).map(s=>'Output '+(s.index+1)+': '+s.status).join(' · ');
  const detail='<p>'+esc(known)+'</p><p>Output '+esc(batch.unknown_index+1)+' has an unknown submission outcome. '+esc(batch.never_submitted_count)+' later outputs were not submitted.</p><p><small>'+esc(batch.message)+'</small></p>';
  if(job.status==='abandoned')return detail;
  // A locked recovery control says why next to it (#278): the job is still being observed, or the check limit is spent.
  const locked=job.status!=='uncertain'?'Available once this job stops being '+String(job.status||'active').replaceAll('_',' ')+'.':'',
    observeLocked=batch.can_observe?'':locked||'The check limit for this batch is used up; its evidence is kept.',disposeLocked=batch.can_dispose?'':locked||'Not available for this batch.';
  return '<details class="mixedBatchControls" data-job="'+esc(job.id)+'" data-revision="'+esc(batch.revision)+'"><summary>Recover mixed batch</summary>'+detail+
    '<button data-mixed-action="observe" data-job="'+esc(job.id)+'" '+(batch.can_observe?'':'disabled')+'>Check known batch receipts</button>'+(observeLocked?'<p class="disabledReason"><small>'+esc(observeLocked)+'</small></p>':'')+'<p><small>Only unresolved known IDs are queried, once per check. No generation, retry, cancellation or later stage.</small></p>'+
    '<label>Reason for local disposition<input data-mixed-reason maxlength="1000" required></label><label><input type="checkbox" data-mixed-ack> I understand that all unresolved remote outcomes remain unknown and this does not cancel remote work.</label>'+
    '<button data-mixed-action="dispose" data-job="'+esc(job.id)+'" '+(batch.can_dispose?'':'disabled')+'>Abandon remaining batch locally</button>'+(disposeLocked?'<p class="disabledReason"><small>'+esc(disposeLocked)+'</small></p>':'')+'<small>Preserves outputs, exact submission evidence and spent reservations. A repair is a separate explicit action.</small></details>';
}
async function mixedBatchAction(button) {
  const identifier=button.dataset.job;if(button.disabled||mixedBatchBusy.has(identifier))return;
  const box=button.closest('.mixedBatchControls'),action=button.dataset.mixedAction;
  if(!box||!['observe','dispose'].includes(action))throw Error('Refresh the batch evidence before choosing an action.');
  const reason=box.querySelector('[data-mixed-reason]')?.value.trim(),ack=box.querySelector('[data-mixed-ack]')?.checked===true;
  if(action==='dispose'&&!reason)throw Error('Give a reason for the local disposition.');
  if(action==='dispose'&&!ack)throw Error('Acknowledge the unresolved remote outcomes before recording this disposition.');
  let request=mixedBatchCommands.get(identifier);
  if(request&&(request.action!==action||(action==='dispose'&&request.payload.reason!==reason)))throw Error('The previous command response is unconfirmed. Retry that exact action and reason or inspect the current job first.');
  if(!request){request={action,payload:{request_id:crypto.randomUUID(),expected_revision:box.dataset.revision,...(action==='dispose'?{reason,acknowledge_unknown:true}:{})}};mixedBatchCommands.set(identifier,request);}
  button.disabled=true;mixedBatchBusy.add(identifier);let confirmed=false;
  try {
    await post('/api/jobs/'+encodeURIComponent(identifier)+(action==='observe'?'/observe-known':'/dispose-mixed'),request.payload);
    confirmed=true;mixedBatchCommands.delete(identifier);await refresh();
  } catch(error) {
    if(!confirmed){
      if(error.status>=400&&error.status<500)mixedBatchCommands.delete(identifier);
      else throw Error('Response not confirmed for request '+request.payload.request_id+'. Inspect the job or retry this exact action; its request identity is retained.');
    }
    throw error;
  } finally {button.disabled=false;mixedBatchBusy.delete(identifier);}
}
// #772: Recent runs grows ten at a time on request. A poll re-render keeps that count, puts focus back on the
// same control of the same output, and waits while a clip in the list plays; unchanged data never touches the DOM.
// Only the gallery waits for a clip: Problems holds no media and always shows the current record, so a new failure
// or the result of Put away / Resume / Stop tracking / Abandon appears at once. A looping clip never waits (no `ended`).
// A card that a poll pushes out of the capped list falls back to Show more (else the last list control); error/emptied
// also release the playback wait (an errored clip never counts as playing), and held Problems hides the gallery cards
// its records supersede (#1074): removed, not hidden, so focus restoration reaches the visible Problems card.
// The key uses the first class only: studio-workbench.js adds `primary` to the kept reference button after each render.
// While held, #recentHeld (outside #gallery, height always reserved, so no card moves) counts what the release will
// show against the last full render: "1 run finished · 1 new run · 2 other changes, shown when the clip stops".
// A run counts as finished once completed; new means a new non-problem run; any other status, cancel or kept-output
// difference is a change. A problem job counts only new kept outputs; its status does not (Problems is live). A gallery card
// removed during the hold and later returned to its shown key counts as a change. Running messages are not counted.
// The release and every forced render clear it; unchanged text is never rewritten (owner decision, 27 Sep 2026).
const RECENT_STEP=10,JOB_FOCUSABLE='button,a,input,select,textarea,summary,video,audio,model-viewer',RECENT_PROBLEM=['failed','partial','uncertain','abandoned'];let recentShown=RECENT_STEP,jobsRenderWait=null,problemsShown='',recentShownKeys=new Map(),recentHeldRemoved=new Set();
function jobControlKey(el){
  if(!el?.dataset||!el.tagName)return null;const owner=el.closest?.('[data-output],[data-problem]');
  return [owner?.dataset.output??(owner?'problem:'+owner.dataset.problem:''),el.tagName,String(el.className||'').split(/\s+/)[0],...Object.keys(el.dataset).filter(k=>k!=='job'&&k!=='index').sort().map(k=>k+'='+el.dataset[k])].join('|');
}
function renderJobs(signature=JSON.stringify(jobs),force=false) {
  if(typeof recentHeldRemoved==='undefined')recentHeldRemoved=new Set(); // journeys load renderJobs alone
  if(signature===jobsSignature&&!recentHeldRemoved.size){showRecentHeld('');return;}
  const gallery=$('#gallery'),host=document.getElementById?.('jobProblemsHost')||null,playing=force?null:[...(gallery.querySelectorAll?.('video,audio')||[])].find(m=>!m.paused&&!m.ended&&!m.loop&&!m.error);
  const focusHosts=[gallery,host].filter(Boolean),active=document.activeElement,focusKey=focusHosts.some(h=>h.contains?.(active))?jobControlKey(active):null,focusInGallery=gallery.contains?.(active);
  const mixedDrafts=new Map([...document.querySelectorAll('.mixedBatchControls')].map(box=>[box.dataset.job,{revision:box.dataset.revision,open:box.open,reason:box.querySelector('[data-mixed-reason]')?.value,ack:box.querySelector('[data-mixed-ack]')?.checked}]));
  // Typed stop-tracking/abandon reasons and the acknowledgement are drafts too: a poll re-render must not erase them.
  const reasonFields='[data-stop-tracking-reason],[data-abandon-reason],[data-abandon-ack]',reasonDrafts=[...document.querySelectorAll(reasonFields)].map(el=>[jobControlKey(el),el.type==='checkbox'?el.checked:el.value]).filter(([key,value])=>key&&value);
  const cards=[],problems=[],keys=new Map(),problemsOpen=$('#jobProblems')?.open;let recentHidden=0;
  jobs.forEach(job=>{
    if(job.status!=='completed'){
      const stopped=job.tracking_disposition?.status==='stopped', promptIds=(job.prompt_ids||[]).join(', ');
      const failure=window.StudioUX?.failureDetails?.(job);
      const failureContext=[failure?.node_type,failure?.exception_type].filter(Boolean).join(' · ');
      const failurePanel=failure?'<div class="jobFailure"><b>'+esc(failure.title||'Why it failed')+'</b><p>'+esc(failure.summary)+'</p><p><b>Next:</b> '+esc(failure.action)+'</p><small>Engine detail'+(failureContext?' · '+esc(failureContext):'')+': '+esc(failure.detail)+'</small></div>':'';
      const stoppedNote=stopped?'<p><b>Tracking stopped</b>: '+esc(job.tracking_disposition.reason)+'<br><small>Recorded '+esc(new Date(job.tracking_disposition.recorded_at*1000).toLocaleString())+'</small></p>':'';
      const resume=stopped&&job.can_resume_tracking?'<button class="resume" data-job="'+esc(job.id)+'">Resume observation of retained prompt</button>':!stopped&&!job.has_pending_submission&&['uncertain','partial'].includes(job.status)&&job.prompt_ids?.length?'<button class="resume" data-job="'+esc(job.id)+'">Resume observation</button>':'';
      const stop=job.can_stop_tracking?'<label>Reason for stopping tracking<input class="stopTrackingReason" data-stop-tracking-reason="'+esc(job.id)+'" maxlength="1000" required></label><button class="stopTracking" data-job="'+esc(job.id)+'">Stop tracking</button><p class="stopTrackingNote"><small>ComfyUI keeps the record of a finished prompt only in memory: a ComfyUI restart, relaunch or crash erases it, and Resume observation then cannot collect the result. Resume first if you may want it.</small></p>':'';
      const abandonNote=job.abandonment?'<p><b>Abandoned locally</b>: '+esc(job.abandonment.reason)+'<br><small>'+esc(job.abandonment.basis==='never_submitted'?'No submission was recorded.':'Remote outcome remains unknown; no cancellation was sent.')+'</small></p>':'';
      const abandon=job.can_abandon?'<div class="abandonJobControls"><label>Reason for abandoning this local job<input data-abandon-reason maxlength="1000" required></label>'+(job.abandon_requires_acknowledgement?'<label><input type="checkbox" data-abandon-ack> I understand the remote outcome is unknown and this does not cancel remote work.</label>':'')+'<p><small>Keep the recipe, evidence and spent reservations. This job will not be retried. Backend switching still checks every live queue.</small></p><button class="abandonJob" data-job="'+esc(job.id)+'">Abandon local job</button></div>':'';
      const problem=['failed','partial','uncertain','abandoned'].includes(job.status);
      const putAway=!problem?'':job.put_away?(job.put_away_basis==='owner'?'<p class="putAwayNote"><small>Put away '+esc(new Date(job.put_away_at*1000).toLocaleString())+'. Status, prompt IDs, outputs and reservations are unchanged.</small></p>':'<p class="putAwayNote"><small>Off your desk because tracking was stopped. Resume observation brings it back.</small></p>')+(job.can_bring_back?'<button class="putAway" data-job="'+esc(job.id)+'" data-put-away="false">Bring back</button>':''):job.can_put_away?'<button class="putAway" data-job="'+esc(job.id)+'" data-put-away="true" title="Hide from Problems and your desk. Nothing is retried, cancelled or deleted.">Put away</button>':job.status==='uncertain'?'<p class="putAwayNote"><small>'+esc(job.can_stop_tracking?'Stop tracking before putting this away; its resume path stays open until then.':'Resolve or abandon this uncertain job before putting it away.')+'</small></p>':'';
      const html='<article class="jobStatus '+esc(job.status)+'" data-problem="'+esc(job.id)+'"><b>'+esc(job.preset_name)+' · '+esc(job.status)+'</b><p>'+esc(job.message)+'</p>'+failurePanel+(promptIds?'<p><small>Known prompt IDs: '+esc(promptIds)+'</small></p>':'')+stoppedNote+abandonNote+renderCancel(job)+resume+stop+abandon+renderMixedBatch(job)+(job.record_error?'':'<button class="recipe" data-job="'+esc(job.id)+'">Recipe</button>')+putAway+'</article>';
      if(problem)problems.push({job,html});else cards.push(html);
    }else if(['too_late','refused','unresolved'].includes(job.cancellation?.state)){
      // A finished run whose cancel did not take effect still says so (#1160 review); its outputs follow as usual.
      cards.push('<article class="jobStatus completed" data-problem="'+esc(job.id)+'"><b>'+esc(job.preset_name)+' · completed</b>'+renderCancel(job)+'</article>');
    }
    const kept=[];job.outputs?.forEach((o,i)=>{const a=typeof assetRecord==='function'?assetRecord(o.asset_id):typeof assetState!=='undefined'&&assetState.assets.find(a=>a.id===o.asset_id);if(a&&a.trashed_at!=null)return;kept.push(o.asset_id??i);if(cards.length>=recentShown)recentHidden++;else cards.push(mediaCard(job,i,o));});
    keys.set(job.id,job.status+'|'+(job.cancellation?.state||'')+'|'+kept.join(','));
  });
  const problemMarkup=renderProblems(problems,problemsOpen);
  if(playing){
    if(jobsRenderWait!==playing){jobsRenderWait=playing;const resume=()=>{playing.removeEventListener('pause',resume);playing.removeEventListener('ended',resume);playing.removeEventListener('error',resume);playing.removeEventListener('emptied',resume);if(jobsRenderWait===playing){jobsRenderWait=null;renderJobs();}};playing.addEventListener('pause',resume);playing.addEventListener('ended',resume);playing.addEventListener('error',resume);playing.addEventListener('emptied',resume);}
    showRecentHeld(recentWaiting(keys));
    if(problemMarkup!==problemsShown||host&&gallery.querySelector?.('#jobProblems')){problemsShown=problemMarkup;if(host){host.innerHTML=problemMarkup;gallery.querySelector?.('#jobProblems')?.remove();}else{const old=gallery.querySelector?.('#jobProblems');if(old){if(problemMarkup)old.outerHTML=problemMarkup;else old.remove();}else if(problemMarkup)gallery.insertAdjacentHTML('beforeend',problemMarkup);}}
    for(const p of problems)for(const el of gallery.querySelectorAll?.('[data-problem]')||[])if(el.dataset?.problem===p.job.id&&!el.closest?.('#jobProblems')){recentHeldRemoved.add(p.job.id);el.remove();}
  } else {
  jobsRenderWait=null;jobsSignature=signature;problemsShown=problemMarkup;recentShownKeys=keys;recentHeldRemoved.clear();showRecentHeld('');
  const more=recentHidden?'<p class="recentMore"><small>'+recentHidden+' older output(s) not shown.</small> <button type="button" data-recent-more>Show '+Math.min(RECENT_STEP,recentHidden)+' more</button></p>':'';
  gallery.className=cards.length||(problems.length&&!host)?'gallery':'galleryEmpty';
  gallery.innerHTML=(cards.length?cards.join('')+more:(problems.length&&!host)?'':'The next good idea starts here.<small>Generate your first output, or <a href="/#assets">open the Library to import existing work</a>. Then choose Continue with this on an output to reuse it.</small>')+(host?'':problemMarkup);
  if(host)host.innerHTML=problemMarkup;
  }
  for(const box of document.querySelectorAll('.mixedBatchControls')){const draft=mixedDrafts.get(box.dataset.job);if(draft){box.open=draft.open;if(draft.revision===box.dataset.revision){box.querySelector('[data-mixed-reason]').value=draft.reason||'';box.querySelector('[data-mixed-ack]').checked=!!draft.ack;}}}
  if(reasonDrafts.length){const fields=[...document.querySelectorAll(reasonFields)];for(const [key,value] of reasonDrafts){const el=fields.find(f=>jobControlKey(f)===key);if(el){if(el.type==='checkbox')el.checked=value;else el.value=value;}}}
  if(focusKey&&!focusHosts.some(h=>h.contains?.(document.activeElement)))focusHosts.flatMap(h=>[...(h.querySelectorAll?.(JOB_FOCUSABLE)||[])]).find(el=>jobControlKey(el)===focusKey)?.focus({preventScroll:true});
  if(focusKey&&focusInGallery&&!playing&&!force&&!focusHosts.some(h=>h.contains?.(document.activeElement)))(gallery.querySelector?.('[data-recent-more]')||[...(gallery.querySelectorAll?.(JOB_FOCUSABLE)||[])].pop())?.focus?.({preventScroll:true});
  if(!playing)renderCompare();
  if(typeof renderRunCancel==='function')renderRunCancel();   // journeys load renderJobs alone
}
function recentWaiting(keys){
  const status=key=>String(key||'').split('|')[0],kept=key=>(String(key||'').split('|')[2]||'').split(',').filter(Boolean),problem=key=>RECENT_PROBLEM.includes(status(key));let finished=0,started=0,outputs=0,other=0;
  for(const [id,key] of keys){const prev=recentShownKeys.get(id);if(problem(key)){const before=new Set(kept(prev));outputs+=kept(key).filter(item=>!before.has(item)).length;continue;}if(status(key)==='completed'&&status(prev)!=='completed')finished++;else if(!prev)started++;else if(prev!==key||recentHeldRemoved.has(id))other++;}
  for(const [id,key] of recentShownKeys)if(!keys.has(id)&&!problem(key))other++;
  const parts=[];if(finished)parts.push(finished+(finished===1?' run finished':' runs finished'));if(started)parts.push(started+(started===1?' new run':' new runs'));if(outputs)parts.push(outputs+(outputs===1?' new output':' new outputs'));if(other)parts.push(other+(parts.length?' other':'')+(other===1?' change':' changes'));
  return parts.length?parts.join(' · ')+', shown when the clip stops':'';
}
// Stateless on purpose (journeys load renderJobs alone): the line's own text is the record, so equal text is never rewritten.
function showRecentHeld(text){const line=$('#recentHeld');if(line&&line.textContent!==text){line.textContent=text;line.title=text;}}
// #940: newest open problems first; put-away ones stay one toggle away and are never deleted.
const PROBLEMS_SHOWN=5;let problemsShowAll=false,problemsShowPutAway=false;
function renderProblems(problems,open){
  if(!problems.length)return'';
  const newest=(a,b)=>(Number(b.job.created_at)||0)-(Number(a.job.created_at)||0);
  const active=problems.filter(p=>!p.job.put_away).sort(newest),away=problems.filter(p=>p.job.put_away).sort(newest);
  const shown=problemsShowAll?active:active.slice(0,PROBLEMS_SHOWN),rest=active.length-shown.length;
  const more=rest>0?'<p class="problemsMore"><small>'+rest+' older problem(s) not shown.</small> <button type="button" data-problems-toggle="all">Show all '+active.length+'</button></p>':problemsShowAll&&active.length>PROBLEMS_SHOWN?'<p class="problemsMore"><button type="button" data-problems-toggle="all">Show newest '+PROBLEMS_SHOWN+' only</button></p>':'';
  const awayToggle=away.length?'<p class="problemsMore"><button type="button" data-problems-toggle="away" aria-expanded="'+problemsShowPutAway+'">'+(problemsShowPutAway?'Hide put away':'Show put away ('+away.length+')')+'</button></p>'+(problemsShowPutAway?'<div class="problemsPutAway">'+away.map(p=>p.html).join('')+'</div>':''):'';
  return '<details id="jobProblems" class="job-problems" '+(open?'open':'')+'><summary>Problems · '+active.length+' run(s)'+(away.length?' · '+away.length+' put away':'')+'</summary>'+(active.length?'':'<p><small>No open problems.</small></p>')+shown.map(p=>p.html).join('')+more+awayToggle+'</details>';
}
// #1138: Cancel targets only this job's own prompt. The server settles a queued job at once and hands anything already
// sent to its worker, which removes a waiting prompt or interrupts this job's running one and records what ComfyUI then
// shows. The control is on every queued or running card and in the run dock; when it cannot act it stays visible,
// disabled, with the server's reason. A render that may be running asks first. Nothing here retries or resubmits.
const ACTIVE_JOB_STATUSES=['queued','waiting','submitting','running'],cancelBusy=new Set();
const CANCEL_STATES={requested:'Cancel requested',refused:'Cancel refused',too_late:'Cancel came too late',unresolved:'Cancel not confirmed'};
function cancelConsequence(job){return job.cancel_needs_confirm?'Stops the render in ComfyUI. Finished outputs are kept. Nothing is retried.':'Removes it from the queue. Nothing has been sent to ComfyUI.';}
function renderCancel(job){
  const record=job.cancellation,state=record?.state,when=record?.requested_at?new Date(record.requested_at*1000).toLocaleTimeString():'';
  const note=state&&CANCEL_STATES[state]?'<p class="cancelNote"><small><b>'+esc(CANCEL_STATES[state])+'</b>'+(when?' ('+esc(when)+')':'')+': '+esc(state==='requested'?'the Studio is checking ComfyUI for this job\'s prompt. Nothing is retried.':record.note||'')+'</small></p>':'';
  if(!ACTIVE_JOB_STATUSES.includes(job.status))return note;
  if(job.can_cancel)return note+'<button class="cancelJob" data-job="'+esc(job.id)+'" data-confirm="'+(job.cancel_needs_confirm?'1':'0')+'">Cancel</button><p class="cancelConsequence"><small>'+esc(cancelConsequence(job))+'</small></p>';
  return note+(state==='requested'?'':'<button class="cancelJob" data-job="'+esc(job.id)+'" disabled>Cancel</button><p class="disabledReason"><small>'+esc(job.cancel_blocked_reason||'This job cannot be cancelled now.')+'</small></p>');
}
async function cancelJob(id,confirmNeeded){
  if(!id||cancelBusy.has(id))return;
  if(confirmNeeded&&!window.confirm('Cancel this render?\n\nStops the render in ComfyUI. Finished outputs are kept. Nothing is retried.'))return;
  cancelBusy.add(id);renderRunCancel();
  try{const job=await post('/api/jobs/'+encodeURIComponent(id)+'/cancel',{});message(job.status==='cancelled'?job.message:'Cancel requested. The Studio is checking ComfyUI; the card shows what it finds.');await refresh();}
  finally{cancelBusy.delete(id);renderRunCancel();}
}
// The run dock follows the run started here, else the newest queued or running job. Its row sits under the status line
// (like the run summary), so the dock's own controls keep their width.
function runToCancel(){const active=jobs.filter(j=>ACTIVE_JOB_STATUSES.includes(j.status));const mine=typeof activeJobId==='undefined'?null:activeJobId;return active.find(j=>j.id===mine)||active.sort((a,b)=>(b.created_at||0)-(a.created_at||0))[0]||null;}
function runCancelBox(){
  let box=document.getElementById?.('runCancel');if(box||!document.createElement)return box||null;
  const status=document.getElementById('status');if(!status)return null;
  box=document.createElement('div');box.id='runCancel';box.className='run-cancel';box.hidden=true;
  box.innerHTML='<button id="cancelRun" type="button">Cancel run</button><small id="cancelRunReason"></small>';status.after(box);
  const button=box.querySelector('#cancelRun');button.onclick=async()=>{try{await cancelJob(button.dataset.job,button.dataset.confirm==='1');}catch(err){message(err.message,true);}};
  return box;
}
function renderRunCancel(){
  const box=runCancelBox(),button=document.getElementById?.('cancelRun'),reason=document.getElementById?.('cancelRunReason');if(!box||!button)return;
  const job=runToCancel(),requested=job?.cancellation?.state==='requested',busy=job&&cancelBusy.has(job.id);
  box.hidden=!job;if(!job)return;
  button.dataset.job=job.id;button.dataset.confirm=job.cancel_needs_confirm?'1':'0';
  button.disabled=!job.can_cancel||busy;button.textContent=requested||busy?'Cancelling…':'Cancel run';
  const why=job.can_cancel?cancelConsequence(job):requested?'Cancel requested. The Studio is checking ComfyUI for this job\'s prompt.':job.cancel_blocked_reason||'This run cannot be cancelled now.';
  button.title=why;if(reason)reason.textContent=why;
}
async function refreshJobs(){try{const response=await (globalThis.StudioPrivacy?.fetch || fetch)('/api/jobs',jobsEtag?{headers:{'If-None-Match':jobsEtag}}:{});if(response.status===304){const current=response.headers?.get?.('ETag');if(current)jobsEtag=current;settleActiveJob(false);return;}if(!response.ok){let detail='Request failed';try{const data=await response.json();if(data&&data.error)detail=data.error;}catch{}const error=Error(detail);error.status=response.status;throw error;}const next=await response.json(),etag=response.headers?.get?.('ETag');jobsEtag=etag||null;const signature=JSON.stringify(next),historyChanged=signature!==jobsDataSignature;jobs=next;jobsDataSignature=signature;renderJobs(signature);if(historyChanged){estimateKey='';estimateResultKey='';scheduleTimeEstimate();}settleActiveJob();}catch(e){message(e.message,true);}}
// The run started here may already be settled in the list a 304 confirms (a fast failure seen by an earlier poll).
// Every run started from this page is announced once when it settles, even after a newer Generate took the status line.
// #1120: an id that can never be announced is dropped: one the list showed and then lost, or one the owner abandoned before a poll saw
// it settle. An id the list has not shown yet stays (a poll that began before the POST returned does not list it).
const SETTLED_JOB_STATUSES=['completed','failed','partial','uncertain','not_submitted','cancelled'],startedJobIds=new Set(),listedStartedJobIds=new Set();
// A 304 repeats no progress message (the list did not change); it only announces a run that had already settled.
function settleActiveJob(fresh=true){const job=jobs.find(j=>j.id===activeJobId);if(job){if(fresh)message(job.preset_name+': '+job.message,['failed','uncertain'].includes(job.status));if(SETTLED_JOB_STATUSES.includes(job.status)||job.status==='abandoned')activeJobId=null;}
  for(const id of [...startedJobIds]){const listed=jobs.find(j=>j.id===id),settled=listed&&SETTLED_JOB_STATUSES.includes(listed.status)?listed:null;
    if(settled||listed?.status==='abandoned'||(!listed&&listedStartedJobIds.has(id))){startedJobIds.delete(id);listedStartedJobIds.delete(id);}else if(listed)listedStartedJobIds.add(id);
    if(settled)document.dispatchEvent(new CustomEvent('studio:job-settled',{detail:settled}));}}
function refresh(){return readPoller?readPoller.refresh('jobs'):refreshJobs();}
function showView(next){view=next;['create','assets','production','models','learn'].forEach(name=>{$('#'+name+'View').hidden=name!==next;document.querySelector('[data-view="'+name+'"]').classList.toggle('active',name===next);});$('.hero').hidden=next!=='create';if(next==='models'||next==='learn')refreshLibrary();if(next==='assets')refreshAssets();if(next==='production')refreshProduction();location.hash=next;}
const MODEL_STATUS_KEY='studio.models.status',MODEL_STATUSES=['all','action','installed'];
function currentModelStatus(){const v=$('#modelStatus')?.value;return MODEL_STATUSES.includes(v)?v:'all';}
function readStoredModelStatus(){try{if(typeof localStorage==='undefined')return 'all';const v=localStorage.getItem(MODEL_STATUS_KEY);return MODEL_STATUSES.includes(v)?v:'all';}catch{return 'all';}}
function writeStoredModelStatus(value){try{if(typeof localStorage!=='undefined')localStorage.setItem(MODEL_STATUS_KEY,value);}catch{}}
function restoreModelStatus(){const select=$('#modelStatus');if(select)select.value=readStoredModelStatus();}
function assetNeedsAction(a){return a?.verified!==true&&!(a?.elsewhere&&a.size_matches);}
function modelStatusMatch(a,status){if(status==='installed')return a?.verified===true||!!(a?.elsewhere&&a.size_matches);if(status==='action')return assetNeedsAction(a);return true;}
// Inventory rows spell the on-disk relative path while curated assets spell the portable
// manifest path (relative_model_path); on a Windows library root both name the same file
// despite separators or case. Canonicalize only for this status classification; installation paths are untouched.
function libraryRootIsWindows(root){return typeof root==='string'&&(/^[A-Za-z]:[\\/]/.test(root)||root.startsWith('\\\\')||root.startsWith('//'));}
function canonicalModelRel(value,windows){const s=String(value??'');return windows?s.replace(/\\/g,'/').toLowerCase():s;}
function inventoryNeedsAction(m,assets,root){const windows=libraryRootIsWindows(root??(typeof library!=='undefined'?library?.model_root:undefined));const key=canonicalModelRel(m?.file,windows);const match=(assets||[]).find(a=>canonicalModelRel(a?.file,windows)===key);return !!match&&assetNeedsAction(match);}
function renderInventory(){if(!library)return;const q=$('#modelSearch').value.toLowerCase(),top=($('#curatedModelSearch')?.value||'').toLowerCase(),status=currentModelStatus(),assets=library.assets||[];const rows=library.inventory.filter(m=>m.file.toLowerCase().includes(q)&&m.file.toLowerCase().includes(top)&&(status==='all'||(status==='action'?inventoryNeedsAction(m,assets):!inventoryNeedsAction(m,assets))));$('#inventory').innerHTML=(library.extra_folders_problem?'<p class="disabledReason">'+esc(library.extra_folders_problem)+'</p>':'')+rows.map(m=>'<div class="inventory-row"><code>'+esc(m.file)+(m.elsewhere?' · '+esc(m.elsewhere):'')+'</code><span>'+gib(m.bytes)+'</span></div>').join('')||'<p class="muted">No matching installed weights.</p>';const count=$('#modelCount');if(count)count.textContent=rows.length+' of '+library.inventory.length+(status==='action'?' need action':status==='installed'?' installed':' shown');}
// What each model file unlocks: looks (/api/looks) and recipes (/api/recipes), joined through the recipe's own file requirements
// (/api/inspect/<recipe>, cached per page) and the adapter names in its controls. Read-only; until it loads the cards carry no "Used by" line.
let modelLooks=null,modelReqs=new Map(),modelReqRetry=new Map(),modelExamples={},modelUseBusy=false;
$('#modelLooks').addEventListener('error',e=>{if(e.target.matches('img')){const s=document.createElement('span');s.className='look-thumb';s.setAttribute('aria-hidden','true');e.target.replaceWith(s);}},true);
async function loadModelUse(){
  if(modelUseBusy)return;modelUseBusy=true;
  try{
    // Looks are re-read on every visit (one GET): a look made, renamed or trashed since the last visit must show here.
    try{const listing=await api('/api/looks');if(Array.isArray(listing?.looks))modelLooks=listing.looks.filter(l=>l&&l.kind==='look'&&!l.trashed_at&&l.body?.preset_id);}catch{}
    if(!Object.keys(modelExamples).length)try{modelExamples=(await import('/static/bundle-showcase.js')).default?.examples||{};}catch{}
    if(modelLooks&&library)renderCuratedModels();   // the looks show at once as "Checking", so the files below do not jump later
    const ids=[...new Set([...(modelLooks||[]).map(l=>l.body.preset_id),...(atelierRecipes||[]).map(r=>r?.preset_id)].filter(id=>typeof id==='string'&&id&&(!modelReqs.has(id)||modelReqs.get(id)===null&&Date.now()>=(modelReqRetry.get(id)||0))))];   // retry failed inspections after two minutes, not every poll
    for(let i=0;i<ids.length;i+=4)await Promise.all(ids.slice(i,i+4).map(async id=>{try{const r=await api('/api/inspect/'+encodeURIComponent(id));modelReqs.set(id,Array.isArray(r?.requirements)?r.requirements:null);}catch{modelReqs.set(id,null);}if(modelReqs.get(id)===null)modelReqRetry.set(id,Date.now()+120000);else modelReqRetry.delete(id);}));
    if(modelLooks||ids.length)renderCuratedModels();
  }catch{}finally{modelUseBusy=false;}
}
const modelBase=f=>String(f||'').split(/[\\/]/).pop().toLowerCase();
function modelUsage(assets,windows){
  const byId=new Map(assets.map(a=>[a.id,a])),byFile=new Map(assets.map(a=>[canonicalModelRel(a.file,windows),a])),byBase=new Map(assets.map(a=>[modelBase(a.file),a])),use=new Map(),states=[];
  const add=(a,kind,item)=>{let u=use.get(a.id);if(!u)use.set(a.id,u={looks:[],recipes:[]});if(!u[kind].some(x=>x.id===item.id))u[kind].push(item);};
  const resolve=r=>byId.get(r.asset_id)||byFile.get(canonicalModelRel(r.file,windows))||null;
  // An adapter the curated library does not list still counts when the inventory has the file; one found nowhere is missing.
  // Only once a disk inventory is reported: before that an unlisted adapter is unknown, not missing. An extension-less name counts too.
  const onDisk=new Set((library?.inventory||[]).map(m=>modelBase(m.file)));
  const loras=c=>Object.entries(c||{}).filter(([k,v])=>/^lora\d*(_name)?$/.test(k)&&typeof v==='string'&&v.trim()&&(/_name$/.test(k)||!Number.isFinite(Number(v)))).map(([,v])=>byBase.get(modelBase(v))||(onDisk.has(modelBase(v))||!onDisk.size?null:{file:'loras/'+String(v).split(/[\\/]/).pop(),present:false,unlisted:true})).filter(Boolean);
  const join=(kind,item,presetId,controls)=>{const missing=[];for(const r of modelReqs.get(presetId)||[]){const a=resolve(r);if(a)add(a,kind,item);if(r.present!==true||r.pin_mismatch)missing.push({...(a||r),present:r.present,pin_mismatch:r.pin_mismatch,listed:!!a});}for(const a of loras(controls)){if(!a.unlisted)add(a,kind,item);if(a.present===false&&!missing.some(m=>m.file===a.file))missing.push({...a,listed:!a.unlisted});}return missing;};
  for(const l of modelLooks||[]){const missing=join('looks',{id:l.id,name:l.name},l.body.preset_id,l.body.controls);states.push({look:l,known:!!modelReqs.get(l.body.preset_id),missing:[...new Map(missing.map(m=>[m.file,m])).values()]});}
  for(const r of atelierRecipes||[])if(r?.id)join('recipes',{id:r.id,name:r.name||r.id},r.preset_id,r.controls);
  return{use,states};
}
// Same picture order as Make (an executed recipe's example, the look's anchor, the 15 Oct proof renders); app/static/make.js is not imported here.
function modelLookThumb(l){const m=(l.lineage||[]).map(x=>/^presets\/recipes\.json · (\S+)/.exec(x.evidence||'')).find(Boolean),proof=['look-preset-stylized-prop','look-preset-pixel-lora','look-preset-realvis','look-preset-zimage-fast'];return m&&modelExamples[m[1]]?.url||(l.anchor_asset_id?'/api/assets/'+encodeURIComponent(l.anchor_asset_id)+'/thumb':proof.includes(l.id)?'/api/examples/make-looks-20261015/'+l.id+'.jpg':null);}
const modelUnlistedNote=m=>esc(m.file||'Unnamed file')+': '+(m.pin_mismatch?'changed file':m.present===false?'missing file':'file not checked')+'; not listed in the model library.'+(m.note?' '+esc(m.note):'');
function modelLooksMarkup(states,query){
  const total=states.filter(s=>s.look.usable!==false).length,known=states.filter(s=>s.known&&s.look.usable!==false),need=known.filter(s=>s.missing.length),ready=known.filter(s=>!s.missing.length),attention=need.some(s=>s.missing.some(m=>m.pin_mismatch||m.present!==false));
  // A look whose recipe is still being inspected holds its row (audit v3 N8): the panel keeps its height when the answers arrive.
  const checking=states.filter(s=>!s.known&&s.look.usable!==false&&!modelReqs.has(s.look.body.preset_id));
  const unavailable=states.filter(s=>!s.known&&s.look.usable!==false&&modelReqs.has(s.look.body.preset_id));
  if(!known.length&&!checking.length&&!unavailable.length)return'';
  const match=s=>!query||[s.look.name,s.look.preset_name,...s.missing.map(m=>m.file)].some(v=>String(v||'').toLowerCase().includes(query));
  const thumb=l=>{const url=modelLookThumb(l);return url?'<img src="'+esc(url)+'" alt="" loading="lazy">':'<span class="look-thumb"></span>';};
  const names=l=>'<b>'+esc(l.name)+'</b><small>'+esc(l.preset_name||l.body.preset_id)+'</small>';
  const rows=need.filter(match).map(s=>{const absent=s.missing.filter(m=>!m.pin_mismatch&&m.present===false).length,changed=s.missing.filter(m=>m.pin_mismatch).length,unknown=s.missing.length-absent-changed;
    const summary=[absent&&absent+' missing file'+(absent===1?'':'s'),changed&&changed+' changed file'+(changed===1?'':'s')+' to check',unknown&&unknown+' file'+(unknown===1?'':'s')+' not checked'].filter(Boolean).join(' · ');
    return'<li class="model-look needs">'+thumb(s.look)+'<span>'+names(s.look)+'<small>'+summary+'</small>'+s.missing.filter(m=>!m.listed).map(m=>'<small>'+modelUnlistedNote(m)+'</small>').join('')+'</span><a href="/#models?need='+encodeURIComponent(s.look.body.preset_id)+'">View files →</a></li>';}).join(''),ok=ready.filter(match).map(s=>'<li class="model-look ready">'+thumb(s.look)+'<span>'+names(s.look)+'</span>'+(window.StudioMake?.goalOf?.(s.look.id)?'<button type="button" data-make-use-look="'+esc(s.look.id)+'">Use in Make</button>':'')+'</li>').join('');
  const wait=checking.filter(match).map(s=>'<li class="model-look checking">'+thumb(s.look)+'<span>'+names(s.look)+'<small>Checking its files…</small></span></li>').join('');
  const failed=unavailable.filter(match).map(s=>'<li class="model-look unavailable">'+thumb(s.look)+'<span>'+names(s.look)+'<small>File check unavailable. Use Refresh inventory to retry. Failed checks wait two minutes between attempts.</small></span></li>').join('');
  return'<div class="section-title"><h3>What you can make</h3><small>'+ready.length+' of '+total+' looks ready now · '+need.length+' need'+(need.length===1?'s':'')+(attention?' attention':' a download')+(checking.length?' · '+checking.length+' still being checked':'')+(unavailable.length?' · '+unavailable.length+' could not be checked':'')+'</small></div>'+(wait?'<section><h4>Checking</h4><ul class="model-look-list">'+wait+'</ul></section>':'')+(failed?'<section><h4>Could not check files</h4><ul class="model-look-list">'+failed+'</ul></section>':'')+(rows?'<section><h4>'+(attention?'Needs attention':'Needs a download')+'</h4><ul class="model-look-list">'+rows+'</ul></section>':'')+(ok?'<section><h4>Ready now</h4><ul class="model-look-list">'+ok+'</ul></section>':'')+(!ok&&!rows&&!wait&&!failed?'<p class="muted">No look matches this search.</p>':'');
}
function modelFailureMarkup(d){
  if(d.status!=='failed')return'';
  const path=typeof d.unverified_path==='string'?d.unverified_path:'',cleanup=typeof d.cleanup==='string'?d.cleanup:'',message=String(d.message||'');
  const detail=cleanup&&message.startsWith(cleanup)?message.slice(cleanup.length).trim():message;
  return(detail?'<p class="error">'+esc(detail)+'</p>':'')+((path||cleanup)?'<div class="model-recovery">'+(path?'<p>Retained unverified file</p><code>'+esc(path)+'</code>':'')+(cleanup?'<p>'+esc(cleanup)+'</p>':'')+'</div>':'');
}
function renderCuratedModels(){
  if(!library)return;const params=new URLSearchParams(location.hash.split('?')[1]||''),need=StudioUX.normalizeView(location.hash)==='models'?(params.get('need')||new URLSearchParams(location.search).get('need')):null;
  $('#modelStatusScope').textContent=need?'Files on disk below':'Show';
  const preset=(catalog?.presets||[]).find(p=>p.id===need),missing=Object.hasOwn(missingByPreset,need)&&Array.isArray(missingByPreset[need])?missingByPreset[need]:[],pins=[...(Object.hasOwn(pinMismatchByPreset,need)&&Array.isArray(pinMismatchByPreset[need])?pinMismatchByPreset[need]:[]),...(modelReqs.get(need)||[]).filter(r=>r.pin_mismatch).map(r=>r.file)],query=$('#curatedModelSearch').value.toLowerCase(),windows=libraryRootIsWindows(library.model_root);
  const busy=library.assets.some(a=>['queued','downloading','verifying'].includes(a.download?.status)&&Date.now()/1000-a.download.updated_at<180);
  const {use,states}=modelUsage(library.assets,windows),listed=(list,limit)=>list.slice(0,limit).map(x=>esc(x.name)).join(', ')+(list.length>limit?' +'+(list.length-limit)+' more':'');
  const neededLooks=states.filter(s=>s.look.body.preset_id===need),required=need?[...(modelReqs.get(need)||[]).filter(r=>r.present!==true||r.pin_mismatch),...neededLooks.flatMap(s=>s.missing)]:[];
  const matches=(a,r)=>a.id===(r.asset_id||r.id)||canonicalModelRel(a.file,windows)===canonicalModelRel(r.file,windows);
  const unlisted=[...new Map(required.filter(r=>!library.assets.some(a=>matches(a,r))&&[r.file,r.note,...neededLooks.map(s=>s.look.name)].some(v=>String(v||'').toLowerCase().includes(query))).map(r=>[canonicalModelRel(r.file,windows),r])).values()];
  const cardStatus=currentModelStatus(),shownCards=library.assets.filter(a=>(need?(()=>{const req=file=>{const key=canonicalModelRel(a.file,windows),required=canonicalModelRel(file,windows);return key===required||key.endsWith('/'+required);};return !a.present&&missing.some(req)||pins.some(req)||required.some(r=>matches(a,r));})():modelStatusMatch(a,cardStatus))&&[a.name,a.family,a.file,...(use.get(a.id)?.looks||[]).map(x=>x.name),...(use.get(a.id)?.recipes||[]).map(x=>x.name)].some(v=>String(v||'').toLowerCase().includes(query))),hiddenCards=library.assets.length-shownCards.length;
  const card=a=>{
      const d=a.download||{},active=['queued','downloading','verifying'].includes(d.status)&&Date.now()/1000-d.updated_at<180,u=use.get(a.id);
      const pinOnly=a.installable!==true,dir=a.status==='invalid_pin'?'':String(a.path||'').replace(/[\\/][^\\/]*$/,'')||(library.model_root?library.model_root+'/'+String(a.file||'').replace(/\/?[^/]*$/,''):'');
      const state=a.verified?'SHA-256 verified':a.elsewhere?(a.size_matches?'Present · other folder':'Other folder · size differs from its pin'):a.verification==='linked-path-refused'?'Linked folder · not managed':pinOnly?(a.present?'Present · pin only':'Pin only · not installed'):a.present?'Present · verify file':active?d.status:'Not installed';
      let host='';try{host=new URL(a.source).hostname;}catch{}
      const usedBy=u&&(u.looks.length||u.recipes.length)?'<p class="model-used" title="'+esc([...u.looks.map(x=>x.name),...u.recipes.map(x=>'recipe: '+x.name)].join('\n'))+'">Used by: '+[u.looks.length?listed(u.looks,4):'',u.recipes.length?'recipes '+listed(u.recipes,3):''].filter(Boolean).join(' · ')+'</p>':'';
      // A missing file says where it comes from and where it goes; the install button below appears enabled only where the library marks the file installable.
      const get=a.present?'':'<div class="model-get"><p>'+(a.source&&host?'Get it from <a href="'+esc(safeUrl(a.source))+'" target="_blank" rel="noreferrer">'+esc(host)+' ↗</a>':'No download source is recorded for this file.')+'</p>'+(dir?'<p>Put it in <code>'+esc(dir)+'</code></p>':'')+'<p class="model-copy">'+(dir?'<button type="button" data-copy="'+esc(dir)+'">Copy folder</button>':'')+(a.path?'<button type="button" data-copy="'+esc(a.path)+'">Copy file path</button>':'')+'</p>'+(pinOnly?'<p>'+esc(a.install_note||'The Studio cannot install this file for you: download it, then copy it into that folder.')+'</p>':'')+'</div>';
      const label=a.verified?'Installed':a.elsewhere?'In another folder':pinOnly?(a.present?'Manual file':'Manual install only'):a.present?'Verify':'Install · '+gib(a.bytes);
      return '<article class="model-card"><span class="badge '+(a.verified?'tested':'')+'">'+esc(state)+'</span><h3>'+esc(a.name)+'</h3><p>'+esc(a.family)+' · '+gib(a.bytes)+'</p><code>'+esc(a.file)+'</code>'+(a.elsewhere?'<p class="muted">Kept in another folder that ComfyUI also reads. The Studio never copies or deletes it.</p><code>'+esc(a.elsewhere)+'</code>':'')+usedBy+(a.trigger?'<p>Trigger: <b>'+esc(a.trigger)+'</b></p>':'')+'<p>'+esc(a.license)+'</p>'+(active?'<progress max="'+a.bytes+'" value="'+(d.bytes_done||0)+'"></progress><p>'+gib(d.bytes_done)+' / '+gib(a.bytes)+'</p>':'')+modelFailureMarkup(d)+get+'<div class="model-actions">'+(a.present&&a.source?'<a href="'+esc(safeUrl(a.source))+'" target="_blank" rel="noreferrer">Source ↗</a>':'')+'<button data-install="'+esc(a.id)+'" '+(a.verified||pinOnly||busy?'disabled':'')+' class="'+(a.present||pinOnly?'quiet':'primary')+'" title="'+esc(pinOnly?(a.install_note||'Automatic installation eligibility is unknown; refresh the library.'):a.present&&!a.verified?'Hash the file and compare it with its pinned SHA-256':'')+'">'+label+'</button></div></article>';
    };
  const group=(name,items,collapsed=false,hint='')=>collapsed?'<details class="model-group"'+(query?' open':'')+'><summary>'+name+' ('+items.length+')</summary>'+(hint?'<p class="muted">'+hint+'</p>':'')+'<div class="model-cards">'+items.map(card).join('')+'</div></details>':'<section><h3>'+name+' ('+items.length+')</h3>'+(hint?'<p class="muted">'+hint+'</p>':'')+'<div class="model-cards">'+items.map(card).join('')+'</div></section>';
  $('#curatedModelTitle').textContent=need?'Files needed for '+(preset?.name||need):'Model files';
  const looksHtml=need?'':modelLooks===null?'<div class="section-title"><h3>What you can make</h3><small>Reading your looks…</small></div><div class="model-looks-wait" aria-hidden="true"></div>':modelLooksMarkup(states,query),box=$('#modelLooks');if(box){box.innerHTML=looksHtml;box.hidden=!looksHtml;box.setAttribute?.('aria-busy',String(!need&&(modelLooks===null||/model-look checking/.test(looksHtml))));}
  // Missing files a look needs lead; ones only a recipe uses follow; ones nothing uses fold under Optional (audit v3 N8). A ?need= list stays whole.
  const usedBy=a=>use.get(a.id)?.looks.length?0:use.get(a.id)?.recipes.length?1:2,missingCards=shownCards.filter(a=>!a.present&&!a.verified).sort((a,b)=>usedBy(a)-usedBy(b)),settled=modelLooks!==null&&[...modelLooks.map(l=>l.body.preset_id),...(atelierRecipes||[]).map(r=>r?.preset_id)].filter(id=>typeof id==='string'&&id).every(id=>Array.isArray(modelReqs.get(id))),optional=need||!settled?[]:missingCards.filter(a=>usedBy(a)===2);   // folded only once every inspection succeeded; a failed one keeps its files under Missing
  $('#modelCards').innerHTML=(need?'<p><a href="/#models" data-models-all>Show everything</a></p>':'')+(unlisted.length?'<section class="model-other-files"><h3>Other required files</h3>'+unlisted.map(m=>'<p class="muted">'+modelUnlistedNote(m)+'</p>').join('')+'</section>':'')+group('Missing',missingCards.filter(a=>!optional.includes(a)))+(optional.length?group('Optional · not used by any look or recipe',optional,true,'Not installed, and nothing in Make or the recipe library needs them now.'):'')+group('On disk, not verified',shownCards.filter(a=>a.present&&!a.verified),!need,'Present on disk; its pinned SHA-256 is not confirmed. Verify reads the file and compares it; nothing changes on disk.')+group('On disk, verified',shownCards.filter(a=>a.verified),!need)+(!shownCards.length?'<p class="muted">'+(need?'No matching files from the model library.':'No matching curated models.')+'</p>':'')+(!need&&hiddenCards?'<p class="muted model-filter-note">'+hiddenCards+' curated model'+(hiddenCards===1?' is':'s are')+' hidden by the active filters. <button type="button" data-model-status-all>Show everything</button></p>':'');
  const reset=()=>{$('#curatedModelSearch').value='';$('#modelStatus').value='all';writeStoredModelStatus('all');renderCuratedModels();renderInventory();};
  $('#modelCards').querySelector('[data-model-status-all]')?.addEventListener('click',reset);
  // A need given as a page query (?need=) is cleared too; the shell routes the /#models link in place and keeps location.search.
  $('#modelCards').querySelector('[data-models-all]')?.addEventListener('click',()=>{const url=new URL(location.href);if(url.searchParams.has('need')){url.searchParams.delete('need');history.replaceState(history.state,'',url.pathname+url.search+url.hash);}reset();});
}
async function refreshLibrary(){
  try{
    library=await api('/api/library');const s=library.storage;
    $('#storage').innerHTML='<div><b>'+gib(s.free_bytes)+'</b><small> free on the model drive</small></div><div class="bar"><span style="width:'+Math.min(100,s.free_bytes/s.total_bytes*100)+'%"></span></div><small>Downloads keep '+gib(s.reserve_bytes)+' free for cache, outputs and system memory. Model folder: '+esc(library.model_root)+'</small>';
    renderCuratedModels();loadModelUse();
    $('#folders').innerHTML=library.folders.map(f=>'<article class="folder"><b>'+esc(f.label)+'</b><code>'+esc(f.path)+'</code>'+(f.unavailable?'<p class="disabledReason"><small>'+esc(f.unavailable)+'</small></p><button data-folder="'+esc(f.id)+'" disabled>Open folder</button>':'<button data-folder="'+esc(f.id)+'">Open folder</button>')+'<button data-copy="'+esc(f.path)+'">Copy path</button></article>').join('');
    $('#collections').innerHTML=(library.collections || []).map(c=>'<article class="collection"><b><a href="'+esc(safeUrl(c.url))+'" target="_blank" rel="noreferrer">'+esc(c.name)+' ↗</a></b><p>'+esc(c.description)+'</p><small>'+esc(c.status || '')+'</small></article>').join('');
    renderInventory();
  }catch(e){$('#downloadStatus').textContent=e.message;}
}
const installing=new Set(); // Per model: a repeat click on the same model is dropped; another model still reaches the server's install lock.
async function install(id){if(installing.has(id))return;installing.add(id);try{const data=await post('/api/models/install',{id});$('#downloadStatus').textContent=data.message;message('Model installation started. Progress is in Models & setup.');await refreshLibrary();}catch(e){$('#downloadStatus').textContent=e.message;message(e.message,true);}finally{installing.delete(id);}}
function saved(){return serverSetups.map(s=>({...s.recipe,name:s.name,id:s.id}));}
async function loadSetups(){
  serverSetups=await api('/api/setups');
  const identity=await api('/api/identity'), migrationKey='asset-studio-setups-migrated:'+identity.workspace;
  if(!localStorage.getItem(migrationKey)){
    let old=[];try{old=JSON.parse(localStorage.getItem('asset-studio-saved')||'[]');}catch{}
    if(Array.isArray(old))for(const recipe of old){
      if(serverSetups.some(s=>s.name===recipe.name&&JSON.stringify(s.recipe)===JSON.stringify(recipe)))continue;
      const digest=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(JSON.stringify(recipe)));
      const id='legacy-'+[...new Uint8Array(digest)].map(v=>v.toString(16).padStart(2,'0')).join('');
      await post('/api/setups',{id,name:recipe.name,recipe});
    }
    localStorage.setItem(migrationKey,'1');serverSetups=await api('/api/setups');
  }
  renderSaved();
}
function renderSaved(){$('#savedList').innerHTML=saved().map((s,i)=>'<span class="saved-chip"><button data-load="'+i+'">'+esc(s.name)+'</button><button data-delete-setup="'+esc(s.id)+'" aria-label="Delete '+esc(s.name)+' setup">×</button></span>').join('')||'<small>Save a variation once it is worth coming back to.</small>';}
// A saved, drafted or imported Make seamless plan is kept only while it still matches the recipe it rides with (#1230).
function staleTilePlan(s,target){return s.tile!=null&&(!target?.tile_route||typeof StudioUX==='undefined'||!StudioUX.normalizePrepared({preset:s.preset,tile:s.tile})||(s.controls?.reference&&s.controls.reference!==s.tile.rolled_file)||!Array.isArray(s.parent_assets)||!s.parent_assets.includes(s.tile.source_asset_id));}
function applySaved(s,{guessLegacyParent=false}={}){
  if(!s||!catalog.presets.some(p=>p.id===s.preset))throw Error('This recipe uses an unavailable preset');
  if(s.privacy!==undefined&&!['regular','private'].includes(s.privacy))throw Error('This recipe has an invalid privacy setting.');
  if(s.privacy==='private'&&globalThis.StudioPrivacy?.creation()!=='private')globalThis.StudioPrivacy?.setCreation('private');
  if(s.continuation!=null&&(!StudioContinuation.normalize(s.continuation)||s.continuation.preset_id!==s.preset))throw Error('Invalid saved continuation.');
  if(s.look_application!=null&&(typeof StudioLooks==='undefined'||!StudioLooks.normalizeApplication(s.look_application,s.preset)))throw Error('Invalid look application state.');
  if(s.look!=null&&(typeof StudioLooks==='undefined'||!StudioLooks.normalizeLook(s.look)))throw Error('Invalid prepared look.');
  const target=catalog.presets.find(p=>p.id===s.preset);
  const droppedTile=s.tileDropped||staleTilePlan(s,target);
  const prepared=typeof StudioUX!=='undefined'?StudioUX.normalizePrepared(droppedTile?{...s,tile:null}:s):(s.tile!=null||s.parallax!=null?null:{});
  if(!prepared||prepared.tile&&!target.tile_route||prepared.parallax&&!target.parallax_route)throw Error('Invalid saved prepared plan for this recipe. Prepare it again from the Library.');
  selectPreset(s.preset);
  tileState=prepared.tile||null;parallaxState=prepared.parallax||null;

  if(typeof StudioLooks!=='undefined')StudioLooks.restoreApplication(s.look_application,s.preset,s.look);
  if(s.continuation!=null){continuationState=StudioContinuation.normalize(s.continuation);continuationSource=null;}
  parentAssets=Array.isArray(s.parent_assets)?s.parent_assets.filter(id=>typeof id==='string'):[];
  if(selected.reference_slots)restoreReferenceSlots(s.references);
  if (s.controls?.mode) applyI2VMode(s.controls.mode, false);
  Object.entries(s.controls||{}).forEach(([k,v])=>{if(k==='mode')return;const el=k==='positive'?$('#positive'):k==='negative'?$('#negative'):getControl(k);if(el)el.value=v;});
  if(typeof renderNsfwIntel==='function')renderNsfwIntel({saved:true});
  if(selected.reference&&typeof s.controls?.reference==='string')uploaded=s.controls.reference;
  if(selected.last_reference&&typeof s.controls?.last_reference==='string')lastUploaded=s.controls.last_reference;
  // A saved setup round-trips each role record's parent_asset and each supported named-input mapping.
  // Board recipes still have a named lastReference continuation source, independent of their role slots.
  // Restore recorded mappings rather than re-deriving them; only a saved setup written before recorded
  // mappings (no `attribution_recorded` marker) falls back to the unambiguous single-parent, single-input
  // guess. A current setup carries the marker, so its empty mapping means "nothing attributed", never
  // "unknown" (#1087 review). Drafts, job exports, production branches and reruns never guess,
  // so an unattributed parent is never dropped by a later edit.
  const filled=[['reference',uploaded],['lastReference',lastUploaded]].filter(([,file])=>file);
  // An empty mapping is absence, not a recorded "nothing": a draft or setup written before #112 has
  // no attribution to restore, and reading {} as one would make the legacy fallback unreachable.
  // On board recipes the guess additionally requires empty role slots: a slot holding a picture
  // makes the single parent's input ambiguous, and the guess must not invent attribution a later
  // edit would then release while the board picture still derives from it (#606 finding 1).
  // A recorded claim is not the test: job-exported recipes carry slot files whose parent_asset
  // the prepared records omit, so any slot file blocks the guess, not just a claimed one.
  const savedMapping=s.parent_by_input,mapped=savedMapping&&typeof savedMapping==='object'&&!Array.isArray(savedMapping)&&Object.keys(savedMapping).length?savedMapping:null;
  const slotOccupied=typeof referenceRecords!=='undefined'&&referenceRecords.some(r=>r&&(r.file||r.parent_asset));
  if(mapped)parentByInput=Object.fromEntries(filled.filter(([input])=>(!selected.reference_slots?.length||input==='lastReference')&&parentAssets.includes(mapped[input])).map(([input])=>[input,mapped[input]]));
  else if(guessLegacyParent&&s.attribution_recorded!==true&&parentAssets.length===1&&filled.length===1&&!slotOccupied)parentByInput={[filled[0][0]]:parentAssets[0]};
  $('#batch').value=s.batch_count||s.batch||1;updateReady();message(droppedTile?'Seamless plan dropped because it no longer matches this setup. Use Make seamless again.':'Recipe loaded. Review the settings before generating.');recipeChanged();
}
function continuationPayload(){return continuationState?{continuation:{...continuationState}}:{};}
function tilePayload(){return tileState&&selected?.id===tileState.preset_id?{tile:{...tileState}}:{};}
function parallaxPayload(){return parallaxState&&selected?.id===parallaxState.preset_id?{parallax:{...parallaxState}}:{};}
// Prepare or next stage of Make parallax layers: the unchanged source is this recipe's picture at its own size, the source its
// parent, and the stage's words are loaded for review. Generate stays the owner's press.
function beginParallax(result){
  const target=catalog.presets.find(p=>p.id===result?.preset_id&&p.parallax_route);
  if(!target)throw Error('The parallax-layers recipe is unavailable.');
  if(continuationState)throw Error('You are continuing an image. Use “Leave this continuation” before making parallax layers.');
  selectPreset(target.id,true,true);
  parallaxState={...result.claim};uploaded=result.file;setHandoffParent('reference',result.plan.source_asset_id);$('#reference').value='';
  $('#positive').value=result.words;
  for(const key of ['width','height']){const input=getControl(key);if(input)input.value=String(result[key]);}
  $('#batch').value=1;
  const step=result.stage==='plate'?'1 of 2, the clean plate':'2 of 2, the isolate';
  $('#referenceHint').textContent='Parallax layers, edit '+step+': '+(result.context?.title||'the picture')+' · '+result.width+' × '+result.height+', attached unchanged. '+result.flag;
  updateReady();
}
// After a stage is queued, the other stage's words are loaded (never run): the second Generate is the owner's own press.
async function afterParallaxSubmit(job,claim,stamp){
  if(claim.stage!=='plate'){message('Isolate edit queued. The Studio splits the layers when both edits complete; nothing else runs.');return;}
  const next=await post('/api/parallax/stage',{job_id:job.id,stage:'isolate'});
  if(!stamp||window.StudioSetupDraft?.stamp()!==stamp||selected?.id!==claim.preset_id||parallaxState?.plan_id!==claim.plan_id||parallaxState?.stage!==claim.stage){message('Clean plate queued. Current Full editor inputs were kept. Use Load the isolate edit on the clean plate card when ready.');return;}
  beginParallax(next);message('Clean plate queued. The isolate edit is loaded: check its words, then press Generate.');
}
// Prepare from the library's Make seamless: the rolled seam cross becomes this recipe's picture, the source its parent.
function beginTile(result){
  const target=catalog.presets.find(p=>p.id===result?.preset_id&&p.tile_route);
  if(!target)throw Error('The seamless-tile recipe is unavailable.');
  if(submitting)throw Error('Wait for the current submission before preparing a tile.');
  if(continuationState)throw Error('You are continuing an image. Use “Leave this continuation” before making a tile.');
  selectPreset(target.id,true,true);
  tileState={...result.plan};uploaded=result.file;setHandoffParent('reference',result.plan.source_asset_id);$('#reference').value='';
  const words=result.context?.positive||target.continuation_prompt;if(words)$('#positive').value=words;
  $('#batch').value=1;
  $('#referenceHint').textContent='Seam cross prepared from '+(result.context?.title||'the texture')+' · '+result.width+' × '+result.height+' · seam band '+result.plan.band_px+' px. '+result.flag;
  updateReady();
}
function continuationBlockerItems(){
  const lookProblem=typeof StudioLooks!=='undefined'?StudioLooks.applicationBlocker(selected?.id):'';
  if(lookProblem)return [{code:'look',message:lookProblem}];
  // Both the original run button and the workbench consume this shared list.
  // Source-free text recipes need wording too; image-only recipes have no binding.
  if(selected?.tile_route&&!tileState)return [{code:'tile',message:'Start from Make seamless on a square, flat texture in the Library.'}];
  if(selected?.parallax_route&&!parallaxState)return [{code:'parallax',message:'Start from Make parallax layers on a picture in the Library.'}];
  if(tileState||parallaxState){const problem=StudioUX.preparedBlocker({preset:selected.id,...tilePayload(),...parallaxPayload(),...(typeof StudioLooks!=='undefined'?StudioLooks.applicationPayload(selected.id):{}),controls:values(),parent_assets:parentAssets,batch:$('#batch').value});if(problem)return [{code:tileState?'tile':'parallax',message:problem}];}
  if(!continuationState)return selected?.positive&&!String($('#positive')?.value||'').trim()?[{code:'wording',message:'Add a prompt to generate.'}]:[];
  const controls=values();
  if(selected?.last_reference&&!controls.last_reference&&$('#lastReference').files?.length)controls.last_reference='pending-local-upload';
  return StudioContinuation.blockerItems(continuationState,selected,controls,parentAssets,attachedReferencePayload());
}
function continuationBlockers(){return continuationBlockerItems().map(item=>item.message);}
// Put the continuation source into the input its recipe reads it from: the pose picture of a style board, else the reference.
// A fresh handoff resets lineage to the source; putting the source back keeps whatever else is attached.
function attachContinuationSource(result,fresh=true){
  const claim=fresh?setHandoffParent:claimInputParent;
  if(StudioContinuation.sourceInput(selected?.continuation_capability)==='last_reference'){lastUploaded=result.file;uploaded=null;claim('lastReference',result.context.asset_id);$('#lastReference').value='';return;}
  uploaded=result.file;claim('reference',result.context.asset_id);
  if(selected.reference_slots?.length){Object.assign(referenceRecords[0],result,{missing:false});renderReferenceSlots();}
  $('#reference').value='';
}
function beginContinuation(result,presetId,intent='edit'){
  const target=catalog.presets.find(p=>p.id===presetId);
  if(!target)throw Error('The destination recipe is unavailable.');
  const prepared=StudioContinuation.initial(result.context,target,intent,result.file);
  if(result.sha256!==result.context.sha256||result.parent_asset!==result.context.asset_id)throw Error('The attached copy does not match the inspected source.');
  if(submitting)throw Error('Wait for the current submission before changing its source.');
  selectPreset(target.id,true,true);
  continuationState=prepared.claim;continuationSource=result.context;
  attachContinuationSource(result);
  $('#positive').value=prepared.positive;if(selected.negative)$('#negative').value=prepared.negative;
  // A restyle that keeps the picture draws it at its own aspect ratio; other routes keep the recipe canvas.
  const canvas=StudioContinuation.canvasFor(result.context,target);if(canvas)for(const key of ['width','height']){const input=getControl(key);if(input)input.value=canvas[key];}
  $('#batch').value=1;updateReady();
}
function leaveContinuation(){
  if(!continuationState)return;
  if(!window.confirm('Leave this source-bound task? The original stays in your library. Save or export this draft first to keep these edits. Full editor will reset to the recipe defaults.'))return;
  selectPreset(selected.id,true,true);message('Continuation ended. Choose a new recipe or reopen Continue with an asset.');
}
async function exportRecipe(id){const data=await api('/api/jobs/'+encodeURIComponent(id)+'/recipe'),a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));a.download='asset-studio-recipe.json';a.click();URL.revokeObjectURL(a.href);}
document.querySelector('nav').onclick=e=>{if(e.target.dataset.view)showView(e.target.dataset.view);};
$('#presetSearch').oninput=renderPresets;$('#categorySelect').onchange=renderPresets;
$('#modalities').onclick=e=>{if(!e.target.dataset.mode)return;mode=e.target.dataset.mode;$('#categorySelect').value='All';document.querySelectorAll('[data-mode]').forEach(b=>b.classList.toggle('active',b.dataset.mode===mode));renderPresets();};
$('#presetList').onclick=e=>{const id=e.target.closest('[data-id]')?.dataset.id;if(id)try{selectPreset(id);}catch(err){message(err.message,true);}};
$('#wildcardChips')?.addEventListener('click', e => {
  const name = e.target.closest('[data-wildcard]')?.dataset.wildcard;
  if (name) insertWildcard(name);
});
$('#wildcardPreviewControls')?.addEventListener('click', e => { if (e.target.closest('[data-wildcard-preview]')) void previewWildcardWording(); });
for (const event of ['input','change']) document.addEventListener(event, e => { if (e.target === $('#positive') || e.target === $('#negative') || e.target.closest?.('#createView')) updateWildcardPreview(); });
document.addEventListener('studio:privacy-change', renderWildcardChips);
$('#variants').onclick=e=>{const i=e.target.closest('[data-variant]')?.dataset.variant;if(i===undefined)return;const v=(selected.variants||[{name:'3-seed audition',batch_count:3}])[i];const controls=selected.reference?StudioContinuation.settings(selected,v.controls,values()):(v.controls||{});Object.entries(controls).forEach(([k,val])=>{const input=k==='positive'?$('#positive'):k==='negative'?$('#negative'):getControl(k);if(input)input.value=val;});$('#batch').value=v.batch_count||1;updateLoraHints();updateReady();scheduleTimeEstimate();message(v.name+' loaded. Press Generate to run.');recipeChanged();};
$('#controls').oninput=()=>updateReady();
$('#controls').onchange=e=>{if(e.target.id==='i2vMode')applyI2VMode(e.target.value);else updateReady();};
  // Choosing an adapter file sets its recommended strength and adds its known trigger; strength 0 (off) drops a trigger this page added.
  $('#loraSlots').onchange=e=>{const key=e.target.dataset?.key||'',slot=loraSlotKeys.find(k=>key===loraNameKey(k));if(slot)message(chooseLora(slot));else if(loraSlotKeys.includes(key)&&Number(e.target.value)===0){const note=dropAutoTrigger(key);if(note)message(note);}updateLoraHints();updateReady();};
  $('#loraSlots').onclick=e=>{const add=e.target.closest('[data-lora-trigger]'),use=e.target.closest('[data-lora-use]');if(add)message(addTrigger(add.dataset.loraTrigger,false)||'This adapter has no recorded trigger word.');else if(use)message(chooseLora(use.dataset.loraUse));else return;updateLoraHints();updateReady();};
  document.addEventListener('input',e=>{if(e.target===$('#positive')){updateReady();updateLoraHints();}else if(e.target.closest('#createView'))scheduleTimeEstimate();});
  document.addEventListener('change',e=>{if(e.target===$('#positive'))updateReady();else if(e.target.closest('#createView'))scheduleTimeEstimate();});
  document.addEventListener('click',e=>{if(e.target.closest('#createView')){if(typeof setTimeout==='function')setTimeout(scheduleTimeEstimate,0);else scheduleTimeEstimate();}});
const recipeDefaultSettings=()=>Object.fromEntries(Object.entries(selected.defaults||{}).filter(([key])=>!['positive','negative','reference','last_reference'].includes(key)));
$('#recipeSelect').onchange=e=>{if(e.target.value===''){applyRecipe({preset_id:selected.id,name:'Recipe defaults',controls:continuationState?{}:recipeDefaultSettings()});return;}try{applyRecipe(familyRecipes()[Number(e.target.value)]);}catch(err){message(err.message,true);}};
$('#randomSeed').onclick=()=>{const input=getControl('seed');if(input)input.value=Math.floor(Math.random()*2147483647);scheduleTimeEstimate();recipeChanged();if(input)message('Seed changed to '+input.value+'. Nothing was generated.');};
$('#reference').onchange=()=>{uploaded=null;releaseInputParent('reference');updateReady();};$('#lastReference').onchange=()=>{lastUploaded=null;releaseInputParent('lastReference');updateReady();};
$('#generate').onclick=async()=>{
  if(submitting||!selected)return;const blocked=continuationBlockers();if(blocked.length){message(blocked.join(' '),true);if(selected.positive&&!String($('#positive').value).trim())$('#positive').focus();return;}submitting=true;updateReady();
  // The whole Create surface stays interactive while uploads are in flight: snapshot the intent the operator pressed Generate for.
  const captured=globalThis.StudioPrivacy?.capture?.(),started=selected,startedHash=recipeTemplateHash,startedStamp=parallaxState?window.StudioSetupDraft?.stamp():null,inputFiles={reference:$('#reference').files[0]||null,lastReference:$('#lastReference').files[0]||null},stagedFiles={reference:uploaded,lastReference:lastUploaded},intent={preset_id:selected.id,...(captured?.privacy==='private'?{privacy:'private'}:{}),...continuationPayload(),...tilePayload(),...parallaxPayload(),...(typeof StudioLooks!=='undefined'?StudioLooks.applicationPayload(selected.id):{}),controls:values(),batch_count:$('#batch').value,expected_template_sha256:recipeTemplateHash,parent_assets:[...parentAssets],references:attachedReferencePayload(),...(typeof wildcardPreviewDigests!=='undefined'&&wildcardPreviewDigests?{wildcard_digests:{...wildcardPreviewDigests}}:{})};
  const samePrivacy=()=>!captured||captured.revision===globalThis.StudioPrivacy?.capture?.().revision;
  const requireDraft=()=>{if(selected!==started||recipeTemplateHash!==startedHash||!samePrivacy()||Object.entries(inputFiles).some(([id,file])=>($('#'+id).files[0]||null)!==file)||uploaded!==stagedFiles.reference||lastUploaded!==stagedFiles.lastReference)throw Error('The recipe, source or privacy choice changed while preparing this run; nothing was submitted. Review this draft, then press Generate again.');};
  try{
    const reference=await uploadInput('reference',captured,inputFiles.reference);requireDraft();
    const lastReference=await uploadInput('lastReference',captured,inputFiles.lastReference);requireDraft();
    uploaded=reference||stagedFiles.reference;lastUploaded=lastReference||stagedFiles.lastReference; // Bind only to the draft and File objects captured before the first await.
    if(selected.reference&&uploaded)intent.controls.reference=uploaded;if(selected.last_reference&&lastUploaded)intent.controls.last_reference=lastUploaded;
    const job=await post('/api/jobs',intent,privacyOptions(captured));if(samePrivacy()&&(!globalThis.StudioPrivacy||globalThis.StudioPrivacy.allows(job))){activeJobId=job.id;message(job.message);}startedJobIds.add(job.id);globalThis.StudioPrivacy?.submitted(captured);
    if(intent.parallax&&samePrivacy())try{await afterParallaxSubmit(job,intent.parallax,startedStamp);}catch(e){if(samePrivacy())message('Queued. The next parallax edit could not be loaded: '+e.message+' Use Load the isolate edit on the clean plate card.',true);}
    await refresh();
  }catch(e){if(samePrivacy())message(e.message,true);}finally{submitting=false;updateReady();}
};
// Ctrl+Enter (Cmd+Enter on a Mac) anywhere in Create does what one click on the Generate button does and nothing more:
// it clicks the real button only while that button is visible and enabled, so the handler's busy guard, readiness gate and
// intent snapshot still decide. A held key repeats keydown; a repeat never submits. A blocked button explains itself (#772).
function generateShortcutBlocker(button){
  if(submitting)return 'A run is already being submitted. Wait for it to finish.';
  if(!button.disabled)return 'Generate is not on screen. Open Full editor, then press Ctrl+Enter again.';
  return String($('#uxBlockers .ux-blocker p')?.textContent||'').trim()||'Generate is not available yet. Review the readiness checks.';
}
function generateShortcut(e){
  // A field that already handled Enter (the pose X/Y inputs) keeps it; an open modal owns the keyboard, even from body.
  if(e.key!=='Enter'||!(e.ctrlKey||e.metaKey)||e.altKey||e.shiftKey||e.isComposing||e.defaultPrevented)return 'ignored';
  const button=$('#generate'),create=$('#createView'),target=e.target;
  if(!button||!create||create.hidden||!(target===document.body||create.contains(target))||target?.closest?.('dialog')||document.querySelector('dialog[open]'))return 'ignored';
  e.preventDefault();
  if(e.repeat)return 'repeat';
  const visible=!button.closest('[hidden]')&&button.getClientRects().length>0;
  if(submitting||button.disabled||!visible){message(generateShortcutBlocker(button),true);return 'blocked';}
  button.click();return 'clicked';
}
if(typeof document!=='undefined')document.addEventListener?.('keydown',generateShortcut);
if(typeof navigator!=='undefined'&&/Mac|iPhone|iPad/.test(navigator.platform||'')){const hint=$('#generateShortcut');if(hint){hint.textContent='⌘ Enter';hint.title='Press Cmd+Enter anywhere in Full editor to generate';}}
const jobActions=new Set();
async function jobAction(key,run){if(jobActions.has(key))return;jobActions.add(key);try{await run();}finally{jobActions.delete(key);}}
$('#gallery').onclick=async e=>{
  try{
    const promptMore=e.target.closest('.run-prompt-more');if(promptMore){toggleRunPrompt(promptMore);return;}
    const mixed=e.target.closest('[data-mixed-action]');if(mixed){await mixedBatchAction(mixed);return;}
    const pin=e.target.closest('.pin');if(pin){const p={job:pin.dataset.job,index:pin.dataset.index},unpin=pinned.some(x=>x.job===p.job&&x.index===p.index),dropped=!unpin&&pinned.length>=2;pinned=unpin?pinned.filter(x=>x.job!==p.job||x.index!==p.index):[...pinned.slice(-1),p];renderCompare();if(dropped)message('Side by side shows two pictures. The oldest pin was replaced by this one.');}
    const recipe=e.target.closest('.recipe');if(recipe)await exportRecipe(recipe.dataset.job);
    const cancel=e.target.closest('.cancelJob');if(cancel){if(!cancel.disabled)await cancelJob(cancel.dataset.job,cancel.dataset.confirm==='1');return;}
    const parallaxFinish=e.target.closest('.parallaxFinish');if(parallaxFinish){await jobAction('parallax:'+parallaxFinish.dataset.job,async()=>{const body={job_id:parallaxFinish.dataset.job};if(parallaxFinish.dataset.otherJob)body.other_job_id=parallaxFinish.dataset.otherJob;const data=await post('/api/parallax/finish',body);message(data?.job?.message||'Layers split.');await refresh();});return;}
    const finishTile=e.target.closest('.finishTile');if(finishTile){await jobAction('tile:'+finishTile.dataset.job,async()=>{const data=await post('/api/tiles/finish',{job_id:finishTile.dataset.job});message(data?.job?.message||'Tile finished.');await refresh();});return;}
    const resume=e.target.closest('.resume');if(resume)await jobAction('resume:'+resume.dataset.job,async()=>{await post('/api/jobs/'+encodeURIComponent(resume.dataset.job)+'/resume',{});await refresh();});
    const toggle=e.target.closest('[data-problems-toggle]');if(toggle){if(toggle.dataset.problemsToggle==='all')problemsShowAll=!problemsShowAll;else problemsShowPutAway=!problemsShowPutAway;jobsSignature='';renderJobs(undefined,true);return;}
    if(e.target.closest('[data-recent-more]')){
      const gallery=$('#gallery'),seen=new Set([...gallery.querySelectorAll('[data-output]')].map(card=>card.dataset.output));recentShown+=RECENT_STEP;jobsSignature='';renderJobs(undefined,true);
      // The last step removes the button: move focus to the first newly revealed output rather than dropping it on <body>.
      if(!gallery.contains?.(document.activeElement))[...gallery.querySelectorAll(JOB_FOCUSABLE)].find(el=>{const card=el.closest('[data-output]');return card&&!seen.has(card.dataset.output);})?.focus({preventScroll:true});
      return;}
    // Put away changes only the record's put_away_at; it never retries, resumes or cancels.
    const away=e.target.closest('.putAway');if(away){away.disabled=true;try{await post('/api/jobs/'+encodeURIComponent(away.dataset.job)+'/put-away',{put_away:away.dataset.putAway==='true'});await refresh();}finally{away.disabled=false;}return;}
    const stop=e.target.closest('.stopTracking');if(stop){const reason=stop.parentElement.querySelector('[data-stop-tracking-reason]')?.value.trim();if(!reason)throw Error('Give a reason before stopping tracking.');await jobAction('stop:'+stop.dataset.job,async()=>{await post('/api/jobs/'+encodeURIComponent(stop.dataset.job)+'/stop-tracking',{reason});await refresh();});}
    const abandon=e.target.closest('.abandonJob');if(abandon){
      const box=abandon.closest('.abandonJobControls'),reason=box.querySelector('[data-abandon-reason]')?.value.trim(),ack=box.querySelector('[data-abandon-ack]');
      if(!reason)throw Error('Give a reason before abandoning this local job.');
      if(ack&&!ack.checked)throw Error('Acknowledge the unknown remote outcome before abandoning this local job.');
      abandon.disabled=true;
      try{await post('/api/jobs/'+encodeURIComponent(abandon.dataset.job)+'/abandon',{reason,acknowledge_unknown:!!ack?.checked});await refresh();}finally{abandon.disabled=false;}
    }
    const ref=e.target.closest('.reference-output');if(ref){
      const source=jobs.find(j=>j.id===ref.dataset.job)?.outputs?.[Number(ref.dataset.index)];
      if(!source?.asset_id)throw Error('This output has no saved asset identity. Refresh the workspace before attaching it.');
      const result=await post('/api/assets/reference',{id:source.asset_id});
      const target=ref.dataset.preset||(selected?.reference?selected.id:catalog.presets.find(p=>p.id==='gentle-variation')?.id);
      const targetPreset=catalog.presets.find(p=>p.id===target),intent=targetPreset?.modality==='video'?'animate':targetPreset?.modality==='3d'?'mesh':'edit';
      beginContinuation(result,target,intent);
      $('#reference').value='';
      $('#referenceHint').textContent='Using the selected output as the reference. It has been copied into this recipe.';
      message('Reference attached. Adjust the prompt, then generate when ready.');
    }
  }catch(err){message(err.message,true);}
};
// A failed availability read can leave a source claim with no staged file. Preserve
// that uncertainty in the draft, but do not persist it as unattributed setup lineage.
function checkedSetupControls() {
  const lookProblem=typeof StudioLooks!=='undefined'?StudioLooks.applicationBlocker(selected?.id):'';
  if(lookProblem)throw Error('Setup not saved. '+lookProblem);
  const controls=values();
  const inputs=[['reference','reference',selected?.reference_label||'Reference / first frame'],['lastReference','last_reference',selected?.last_reference_label||'Last frame']];
  const unstaged=inputs.filter(([input,key])=>selected?.[key]&&$('#'+input).files?.length&&!controls[key]);
  if(unstaged.length)throw Error('Setup not saved: '+unstaged.map(([, ,label])=>label).join(' and ')+
    ' is selected only in this browser and is not uploaded. Import the file into the Library, then use Pull from library to attach it before saving. Your selection and setup name are unchanged.');
  const pending=inputs
    .filter(([input,key])=>parentByInput[input]&&parentAssets.includes(parentByInput[input])&&!controls[key]);
  if(pending.length)throw Error('Setup not saved: reattach '+pending.map(([, ,label])=>label).join(' and ')+
    ' using Pull from library. To use a new local file, import it into the Library first. Its source link has no attached file. Your draft and setup name are unchanged.');
  return controls;
}
function setupMessage(text,error=false){message(text,error);$('#setupStatus').textContent=text;$('#setupStatus').classList.toggle('error',error);}
let savingSetup=false; // A double click stored two setups: each save without an id gets a fresh one.
$('#save').onclick=async()=>{if(!selected||savingSetup)return;const name=$('#saveName').value.trim();if(!name){setupMessage('Give this setup a name first.');return;}savingSetup=true;$('#save').disabled=true;try{await post('/api/setups',{name,recipe:{preset:selected.id,...continuationPayload(),...tilePayload(),...parallaxPayload(),...(typeof StudioLooks!=='undefined'?StudioLooks.applicationPayload(selected.id):{}),controls:checkedSetupControls(),batch:$('#batch').value,parent_assets:parentAssets,parent_by_input:{...parentByInput},attribution_recorded:true,references:attachedReferencePayload()}});$('#saveName').value='';await loadSetups();setupMessage('Setup saved in your workspace, available in every browser.');}catch(e){setupMessage(e.message,true);}finally{savingSetup=false;$('#save').disabled=false;}};
$('#savedList').onclick=async e=>{try{if(e.target.dataset.load!==undefined)applySaved(saved()[e.target.dataset.load],{guessLegacyParent:true});if(e.target.dataset.deleteSetup){await post('/api/setups',{action:'delete',id:e.target.dataset.deleteSetup});await loadSetups();}}catch(err){message(err.message,true);}};
$('#importRecipe').onchange=async e=>{try{const file=e.target.files[0];if(!file)return;if(file.size>1024*1024)throw Error('Recipe must be under 1 MiB');let recipe=JSON.parse(await file.text());const tileDropped=staleTilePlan({preset:recipe.preset_id,tile:recipe.tile,controls:recipe.controls,parent_assets:recipe.parent_assets},catalog.presets.find(p=>p.id===recipe.preset_id));if(tileDropped)recipe={...recipe,tile:null};const check=await post('/api/recipe-check',recipe);applySaved({preset:recipe.preset_id,tileDropped,look:recipe.look,continuation:recipe.continuation,tile:recipe.tile,parallax:recipe.parallax,controls:recipe.controls,batch_count:recipe.batch_count,parent_assets:recipe.parent_assets,references:recipe.references});recipeTemplateHash=check.template_sha256;if(!tileDropped&&(recipe.tile==null||tileState))message('Recipe loaded: embedded workflow matches this preset. Referenced inputs and model files remain local dependencies.');}catch(err){message('Could not import recipe: '+err.message,true);}finally{e.target.value='';}};
$('#refreshModels').onclick=async()=>{
  await api('/api/health?refresh');await health();await loadAtelier(undefined,true);
  // Newly installed adapters clear each recipe's missing_loras; copy the fresh readiness onto the presets in use so Vary and warnings update.
  api('/api/catalog').then(fresh=>{for(const p of fresh?.presets||[]){const own=catalog.presets.find(x=>x.id===p.id);if(own)own.missing_loras=p.missing_loras;if(selected?.id===p.id)selected.missing_loras=p.missing_loras;}updateLoraHints();if(typeof refreshCarriedVary==='function')refreshCarriedVary();}).catch(()=>{});
  if(selected){
    const strengths=activeLoraSlots().map(key=>[key,getControl(key)?.value]);renderLoraSlots();
    for(const [key,value] of strengths){const input=getControl(key);if(input&&value!==undefined)input.value=value;}
    updateLoraHints();
  }
  if(typeof refreshCarriedVary==='function')refreshCarriedVary();await refreshLibrary();
};$('#modelSearch').oninput=renderInventory;$('#curatedModelSearch').oninput=()=>{renderCuratedModels();renderInventory();};$('#modelStatus').onchange=async()=>{writeStoredModelStatus($('#modelStatus').value);await refreshLibrary();};restoreModelStatus();
function configureReadPolling(){
  if(!window.ReadPoller||readPoller)return;
  readPoller=new window.ReadPoller();window.StudioReadPoller=readPoller;
  window.addEventListener?.('pagehide',event=>{if(!event.persisted)readPoller.dispose();});
  window.addEventListener?.('pageshow',event=>{if(event.persisted)readPoller.wake(true);});
  const readAssets=refreshAssets,readProduction=refreshProduction,readLibrary=refreshLibrary;
  refreshAssets=(...args)=>readPoller.refresh('assets',...args);
  refreshProduction=(...args)=>readPoller.refresh('production',...args);
  refreshLibrary=(...args)=>readPoller.refresh('library',...args);
  readPoller.register('jobs',{interval:()=>jobs.some(j=>['running','waiting','queued'].includes(j.status))?4000:15000,task:refreshJobs});
  readPoller.register('health',{interval:15000,task:refreshHealth});
  readPoller.register('assets',{interval:15000,shouldPoll:()=>view==='assets',task:readAssets});
  readPoller.register('production',{interval:15000,shouldPoll:()=>view==='production',task:readProduction});
  readPoller.register('library',{interval:15000,shouldPoll:()=>view==='models'||view==='learn',task:readLibrary});
  window.dispatchEvent?.(new Event('studio-read-poller-ready'));
}
document.addEventListener('click',async e=>{
  const inspectRetry=e.target.closest('[data-inspect-retry]');
  if(inspectRetry){if(inspectRetry.dataset.inspectRetry===selected?.id)await inspectSelected();return;}

  const copy=e.target.closest('[data-copy]'),folder=e.target.closest('[data-folder]'),button=e.target.closest('[data-install]');
  try{if(copy){await navigator.clipboard.writeText(copy.dataset.copy);copy.textContent='Copied';}if(folder)await post('/api/folders/open',{id:folder.dataset.folder});if(button&&!button.disabled)await install(button.dataset.install);}catch(err){message(err.message,true);$('#downloadStatus').textContent=err.message;}
});
$('#importWorkflow').onchange=async e=>{
  try{const file=e.target.files[0];if(!file)return;if(file.size>1024*1024)throw Error('Workflow JSON must be under 1 MiB');const report=await post('/api/workflow-inspect',{workflow:JSON.parse(await file.text()),name:file.name});$('#importReport').innerHTML='<p><b>'+report.node_count+' nodes inspected</b> · '+esc(report.format)+'</p><p>Missing nodes: '+esc(report.missing_nodes.join(', ')||'none detected')+'</p><p>Model filenames: '+esc(report.models.join(', ')||'none found in saved values')+'</p><p>Missing files: '+esc(report.missing_models.join(', ')||'none detected')+'</p><small>'+esc(report.note)+'</small>';}catch(err){$('#importReport').textContent=err.message;}finally{e.target.value='';}
};
// A privacy view owns its visible history and comparisons, including in-flight reads.
document.addEventListener?.('studio:privacy-change',event=>{if(event.detail.previousScope===event.detail.scope)return;jobsEtag=null;jobsSignature='';jobsDataSignature='';jobs=[];pinned=[];activeJobId=null;expandedPrompts.clear();renderJobs();renderCompare();void refresh();});

(async()=>{
  // #1649: companion classic scripts define Workspace and polling readers after app.js in the document.
  if(document.readyState==='loading')await new Promise(resolve=>document.addEventListener('DOMContentLoaded',resolve,{once:true}));
  try{
    catalog=await api('/api/catalog');await loadAtelier();$('#recipeCount').textContent=catalog.presets.length+' editable recipes';
    $('#categorySelect').innerHTML=['All',...new Set(catalog.presets.map(p=>p.category||'Other'))].map(c=>'<option>'+esc(c)+'</option>').join('');
    selectPreset(catalog.presets.find(p=>p.id==='anima-portrait')?.id||catalog.presets[0].id,true,false,true);
  }catch(e){message(e.message,true);return;}
  // Each later stage is independent: one failing read (saved setups, a legacy migration) must not leave
  // health, jobs, the library and polling unstarted until a reload. The first failure stays on screen.
  const failed=[];
  for(const [label,stage] of [['Saved setups',loadSetups],['Health',health],['Jobs',refresh],['Library',refreshAssets],['Models',refreshLibrary]]){
    try{await stage();}catch(e){failed.push(label+' could not load: '+e.message);}
  }
  const initial=location.hash.slice(1);if(['create','assets','production','models','learn'].includes(initial))showView(initial);
  configureReadPolling();readPoller?.start();
  if(failed.length)message(failed.join(' ')+' The rest of the Studio started; reload to retry.',true);
})();
