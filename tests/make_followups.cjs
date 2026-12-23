// #1438: run Make's preparation, restore and retry code with synthetic API replies; never submit a job.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const {test}=require('node:test');
const make=fs.readFileSync(path.join(__dirname,'../app/static/make.js'),'utf8');
const between=(start,end)=>{assert.ok(make.includes(start)&&make.includes(end));return make.slice(make.indexOf(start),make.indexOf(end,make.indexOf(start)));};
const privacy=between('  const creationPrivacy=','  const json=')+between('  const classified=','  // Curated,');

test('an accepted work refusal updates Make Generate without replacing its composer or draft',()=>{
  const nodes=new Map(),look={id:'look',body:{preset_id:'primary-recipe'}},preset={id:'primary-recipe'},reason='The saved selection differs. Switch explicitly in Models & setup.';
  const q=id=>{if(!nodes.has(id))nodes.set(id,{disabled:false,textContent:'',innerHTML:'',dataset:{},attributes:{},setAttribute(k,v){this.attributes[k]=v;},removeAttribute(k){delete this.attributes[k];}});return nodes.get(id);};
  const state={busy:false,status:'',compare:false},context={window:{},q,state,GOALS:[],goal:()=>({}),current:()=>look,tunedPreset:()=>preset,
    placeStatus(){},statusEl:q('#makeStatus'),blockerMarkup:(_look,text)=>text,whyPreset:()=>preset,escape:String,
    backendSwitching:false,backendWorkBlocker:'',online:true,workerAlive:true,schemaAvailable:true,
    render(){throw Error('A readiness change must not rebuild the composer');}};
  context.lookWhy=()=>context.blocker(look);vm.createContext(context);
  vm.runInContext(between('  function runtimeBlocker()','  const blockerMarkup=')+between('  function syncOperation(){','  const say=')+make.match(/  window\.StudioMake=.*\n/)[0],context);
  context.syncOperation();assert.equal(q('#makeGenerate').disabled,false);
  q('#makeScene').value='Keep this draft';const composer=q('#makeComposer'),draft=q('#makeScene');
  context.backendWorkBlocker=reason;
  assert.equal(context.runtimeBlocker(),reason);
  assert.equal(typeof context.window.StudioMake.refreshReadiness,'function');context.window.StudioMake.refreshReadiness();
  assert.equal(q('#makeGenerate').disabled,true);assert.equal(q('#makeWhy').innerHTML,reason);assert.equal(q('#makeGenerate').attributes['aria-describedby'],'makeWhy');
  assert.equal(q('#makeScene'),draft);assert.equal(draft.value,'Keep this draft');assert.equal(q('#makeComposer'),composer);
  context.backendSwitching=true;context.window.StudioMake.refreshReadiness();assert.equal(q('#makeWhy').innerHTML,reason,'Specific work refusal takes priority over a generic switching message');
  context.backendSwitching=false;context.backendWorkBlocker='';context.window.StudioMake.refreshReadiness();
  assert.equal(q('#makeGenerate').disabled,false);assert.equal(q('#makeWhy').innerHTML,'');assert.equal(q('#makeGenerate').attributes['aria-describedby'],undefined);
});

test('Tune seeds follow the target recipe, including extra bindings and locked zero',async()=>{
  for(const originalSeed of [false,true])for(const targetSeed of [false,true,'extra'])for(const reseed of [false,true]){
    const original={id:'original',...(originalSeed?{seed:['1','seed']}:{})},target={id:'target',...(targetSeed==='extra'?{bindings_extra:{seed:['2','seed']}}:targetSeed?{seed:['2','seed']}:{})};
    const look={id:'look',revision:0,body:{controls:{}}},tune={preset:target.id,reseed,seed:0,rows:[],cleared:[]},requests=[];
    const context={structuredClone,Uint32Array,crypto:{getRandomValues:a=>{a[0]=123;return a;}},
      presets:()=>[original,target],presetFor:()=>original,tuneOf:()=>tune,tuneSummary:()=>'',shapeSize:()=>[512,512],SLOTS:[],
      q:s=>({value:s==='#makeScene'?'a room':s==='#makeShape'?'square':'1'}),view:{querySelectorAll:()=>[]},
      json:async(url,body)=>{requests.push({url,body});return{controls:{positive:'a room'},look:{id:'look',name:'Night Shift',revision:0,options:{quiet_wall:true}}};}};
    const prepared=vm.runInNewContext(make.match(/  const NAMED=.*\n/)[0]+between('  function applyTune(','  function renderTune(')+between('  async function prepared(','  let estimateEpoch=')+';prepared',context);
    const result=await prepared(look);
    assert.equal(result.look.id,'look');assert.equal(result.look.options.quiet_wall,true);assert.equal(result.preset_id,'target');assert.equal(result.controls.seed,targetSeed?(reseed?123:0):undefined,JSON.stringify({originalSeed,targetSeed,reseed}));
    assert.deepEqual(requests.map(r=>r.url),['/api/looks/prepare']);
  }
});

test('a swapped sampler or scheduler reaches Make as one plain notice (owner, 16 Oct 2026)',async()=>{
  for(const [notices,expected] of [[['Sampler a swapped.','Scheduler b swapped.'],'Sampler a swapped. Scheduler b swapped.'],[undefined,'']]){
    const p={id:'p'},look={id:'look',revision:0,body:{controls:{}}},tune={preset:p.id,reseed:false,seed:null,rows:[],cleared:[]};
    const context={structuredClone,Uint32Array,crypto:{},presets:()=>[p],presetFor:()=>p,tuneOf:()=>tune,tuneSummary:()=>'',shapeSize:()=>[512,512],SLOTS:[],
      q:s=>({value:s==='#makeScene'?'a room':s==='#makeShape'?'square':'1'}),view:{querySelectorAll:()=>[]},json:async()=>({controls:{positive:'a room',sampler:'euler'},...(notices?{notices}:{})})};
    const prepared=vm.runInNewContext(make.match(/  const NAMED=.*\n/)[0]+between('  function applyTune(','  function renderTune(')+between('  async function prepared(','  let estimateEpoch=')+';prepared',context);
    const result=await prepared(look);
    assert.equal(result.notice,expected);assert.equal(result.controls.sampler,'euler');
  }
  assert.match(make,/const \{scene,tune,tuned,notice,\.\.\.submit\}=request;/,'the notice is never sent on to /api/jobs');
});

test('a tuned recipe replaces inherited sampler and scheduler with its offered defaults',async()=>{
  for(const sampler of ['inherited','offered','tuned'])for(const scheduler of ['inherited','offered']){
    const original={id:'original'},target={id:'target',name:'Other recipe',sampler:['1','sampler_name'],choices:{sampler:['target-sampler','custom'],scheduler:['target-scheduler']},defaults:{sampler:'target-sampler',scheduler:'target-scheduler'}};
    const look={id:'look',revision:0,body:{controls:{}}},tune={preset:target.id,reseed:false,rows:[],cleared:[],sampler:sampler==='tuned'?'custom':''};
    const controls={sampler:sampler==='offered'?'target-sampler':'old-sampler',scheduler:scheduler==='offered'?'target-scheduler':'old-scheduler'};
    const context={structuredClone,presets:()=>[original,target],presetFor:()=>original,tuneOf:()=>tune,tuneSummary:()=>'',shapeSize:()=>[512,512],SLOTS:[],
      q:s=>({value:s==='#makeScene'?'a room':s==='#makeShape'?'square':'1'}),view:{querySelectorAll:()=>[]},json:async()=>({controls,notices:['Original recipe notice.']})};
    const prepared=vm.runInNewContext(make.match(/  const NAMED=.*\n/)[0]+between('  function applyTune(','  function renderTune(')+between('  async function prepared(','  let estimateEpoch=')+';prepared',context);
    const result=await prepared(look),notices=['Original recipe notice.'];
    assert.equal(result.preset_id,target.id);assert.equal(result.controls.sampler,sampler==='tuned'?'custom':'target-sampler');assert.equal(result.controls.scheduler,'target-scheduler');
    if(sampler==='inherited')notices.push("This look's sampler old-sampler is not offered by Other recipe; using its default target-sampler.");
    if(scheduler==='inherited')notices.push("This look's scheduler old-scheduler is not offered by Other recipe; using its default target-scheduler.");
    assert.equal(result.notice,notices.join(' '));
    assert.ok(!('notes' in result),'per-variant notes never ride into the /api/jobs body');
    // A compare reports a variant's swap only when that variant is sent, never for the unsent base run.
    context.sweepPlan=()=>({axis:{label:'Model'},runs:[{label:'Other recipe',tune}]});
    const swept=await prepared(look,true);assert.equal(swept.notice,'Original recipe notice.');assert.equal(JSON.stringify(swept.variants[0].notes),JSON.stringify(notices.slice(1)));delete context.sweepPlan;
  }
});

test('choosing a character uses a live preferred Restyle look or the default and shows its look note',async()=>{
  const fallback={id:'default'},preferred={id:'preferred'},note="Its preferred look is put away; Make uses the goal's default look.";
  for(const [available,look_note,expected] of [[[fallback,preferred],null,'preferred'],[[fallback],note,'default'],[[fallback,preferred],note,'default'],[[fallback],"Its preferred look's recipe is no longer usable; Make uses the goal's default look.",'default'],[[],note,null],[[fallback,{id:'previous'}],note,'previous']]){
    const c={id:'mira',canon_asset_id:'canon',body:{who:'Mira',clothes:'green cloak',look_id:'preferred'},look_note},state={form:{},styleLook:'previous',styleWords:true};
    let said='';const context={state,window:{},usableCharacters:()=>[c],lookPictures:()=>available,goal:()=>({intent:'restyle'}),privacyEpoch:0,needAsset:async id=>({id}),choosePicture:(id,asset)=>{state.pick=asset;},renderPictures(){},say:text=>{said=text;},q:()=>null};
    const choose=vm.runInNewContext(privacy+between('  async function chooseCharacter(','  const chosenCharacter=')+';chooseCharacter',context);context.chooseCharacter=choose;
    const click=vm.runInNewContext('(function(e){'+between("    const character=e.target.closest('[data-make-character]');","    const saveChar=e.target.closest(")+'})',context);
    click({target:{closest:()=>({dataset:{makeCharacter:'mira'}})}});await new Promise(r=>setImmediate(r));
    assert.equal(state.character,'mira');assert.equal(state.pick.id,'canon');assert.equal(state.form.who,'Mira');assert.equal(state.form.clothes,'green cloak');
    assert.equal(state.styleLook,expected);assert.equal(state.styleWords,!available.length);assert.ok(said.includes(look_note||'Your character is chosen'));
    context.goal=()=>({intent:'edit'});said='';click({target:{closest:()=>({dataset:{makeCharacter:'mira'}})}});await new Promise(r=>setImmediate(r));assert.ok(!said.includes('preferred'),'the look note is for Restyle only');context.goal=()=>({intent:'restyle'});
    delete c.body.look_id;state.styleLook='own choice';await choose('mira');assert.equal(state.styleLook,'own choice','no preferred look leaves the current choice alone');
  }
});

test('a kept picture in the line-up can become the canon: one edit with the revision read, never a generation (#1205)',async()=>{
  const c={id:'mira',name:'Mira',revision:3,canon_asset_id:'canon',lineage:[{role:'canon',asset_id:'canon'}],body:{who:'Mira'}};
  const state={library:[{id:'canon'},{id:'keep-a',lineage:['canon'],review:'selected'},{id:'skip',lineage:['canon'],review:'rejected'}],review:{},characters:[c]};
  const markup=vm.runInNewContext(privacy+between('  const LINEUP_MAX','  async function fillLineups')+';lineupMarkup',{state,escape:String,thumbUrl:a=>'/t/'+a.id,pictureLabel:a=>a.id});
  const html=markup(c);
  assert.equal((html.match(/data-make-canon="/g)||[]).length,1,'only a kept, non-canon picture offers the swap');
  assert.match(html,/data-make-canon="keep-a" data-make-canon-of="mira"[^>]*>Use as canon</);
  const swap=between('  async function swapCanon(','  // A failed read keeps')+';swapCanon';
  const run=async(reply)=>{const calls=[],said=[];let reloaded=0;
    const context={state,usableCharacters:()=>[c],requestPrivacy:()=>({privacy:'normal'}),classified:()=>'normal',privacyEpoch:1,CSS:{escape:String},
      json:async(url,body)=>{calls.push({url,body});if(reply)throw reply;return{};},loadCharacters:async()=>{reloaded++;},refreshCharacters(){},q:()=>null,sayChars:t=>said.push(t)};
    const swapCanon=vm.runInNewContext(swap,context);await swapCanon('mira','keep-a');await swapCanon('mira','canon');   // the canon itself is a no-op
    return{calls,said,reloaded};};
  const ok=await run();
  assert.equal(JSON.stringify(ok.calls),JSON.stringify([{url:'/api/characters',body:{action:'edit',id:'mira',expected_revision:3,canon_asset_id:'keep-a'}}]));
  assert.equal(ok.reloaded,1);assert.match(ok.said[0],/now uses that picture as its canon/);
  const stale=await run(Object.assign(Error('stale'),{status:409}));
  assert.equal(stale.reloaded,1);assert.match(stale.said[0],/changed somewhere else.*canon was not changed/);
  const refused=await run(Object.assign(Error('That picture is put away; restore it before making it the canon'),{status:400}));
  assert.equal(refused.reloaded,0);assert.match(refused.said[0],/Could not change the canon: That picture is put away/);
  assert.match(make,/const canon=e\.target\.closest\('\[data-make-canon\]'\);if\(canon\)\{void once\('character:'/,'the press runs through the per-character in-flight guard');
});

test('the canon a swap replaced stays in the line-up with Use as canon, so one press swaps back (#1718)',async()=>{
  const c={id:'mira',name:'Mira',revision:3,canon_asset_id:'canon',previous_canon_asset_id:null,lineage:[{role:'canon',asset_id:'canon'}],body:{who:'Mira'}};
  const state={library:[{id:'canon'},{id:'keep-a',lineage:['canon'],review:'selected'}],review:{},characters:[c]};
  const markup=vm.runInNewContext(privacy+between('  const LINEUP_MAX','  async function fillLineups')+';lineupMarkup',{state,escape:String,thumbUrl:a=>'/t/'+a.id,pictureLabel:a=>a.id});
  const calls=[],context={state,usableCharacters:()=>[c],requestPrivacy:()=>({privacy:'normal'}),classified:()=>'normal',privacyEpoch:1,CSS:{escape:String},q:()=>null,sayChars(){},refreshCharacters(){},loadCharacters:async()=>{},
    json:async(url,body)=>{calls.push(body);if(body.expected_revision!==c.revision)throw Object.assign(Error('stale'),{status:409});   // characters.py: the replaced canon becomes previous_canon, the revision moves
      c.previous_canon_asset_id=c.canon_asset_id;c.canon_asset_id=body.canon_asset_id;c.revision++;return{};}};
  const swapCanon=vm.runInNewContext(between('  async function swapCanon(','  // A failed read keeps')+';swapCanon',context);
  assert.doesNotMatch(markup(c),/Previous canon/,'nothing to go back to before a swap');
  await swapCanon('mira','keep-a');
  assert.equal(c.canon_asset_id,'keep-a');
  const after=markup(c);
  assert.match(after,/data-make-canon="canon" data-make-canon-of="mira"[^>]*>Use as canon</,'the replaced canon is offered back');
  assert.match(after,/Previous canon/);assert.equal((after.match(/data-make-canon="/g)||[]).length,1,'the new canon offers nothing');
  await swapCanon('mira','canon');
  assert.equal(JSON.stringify(calls),JSON.stringify([{action:'edit',id:'mira',expected_revision:3,canon_asset_id:'keep-a'},{action:'edit',id:'mira',expected_revision:4,canon_asset_id:'canon'}]));
  assert.equal(c.canon_asset_id,'canon');assert.match(markup(c),/data-make-canon="keep-a" data-make-canon-of="mira"[^>]*>Use as canon</,'and the swap can be undone again');
  assert.equal((markup(c).match(/data-make-canon="keep-a"/g)||[]).length,1,'a previous canon that is also a descendant shows once');
  c.previous_canon_asset_id='gone';assert.doesNotMatch(markup(c),/Previous canon/,'a previous canon no longer in the library is not offered');
});

function restoreHarness(failure,status='completed'){
  const requests=[],queue=[],saved=[],state={runs:[]};let response=failure;
  const context={state,window:{},view:{dataset:{}},sessionStorage:{getItem:()=>null,removeItem(){}},readDraft:()=>null,restoreDraft:async()=>{},savedRuns:[{id:'saved',look:'My look',scene:'a room',tune:{seed:0}}],restoredRuns:false,
    presets:()=>[{}],loadCharacters:async()=>{},render(){},renderRuns(){},refreshPickers(){},seedRuns:async()=>{throw Error('Must retain saved history');},
    remember:()=>saved.push(JSON.stringify(state.runs)),FINAL:['completed','failed','uncertain'],
    setTimeout:(fn,delay)=>{const timer={fn,delay};queue.push(timer);return timer;},clearTimeout:timer=>{const i=queue.indexOf(timer);if(i>=0)queue.splice(i,1);},
    fetch:async(url,options={})=>{requests.push({url,options});if(url==='/api/looks')return{ok:true,json:async()=>({looks:[]})};
      if(response==='network')throw TypeError('Network unavailable');return{ok:response===200,status:response,json:async()=>response===200?{id:'saved',status,outputs:[]}:({error:'Unavailable'})};}};
  const api=vm.runInNewContext((make.match(/  const observing=.*\n/)?.[0]||'')+between('  const creationPrivacy=','  // Curated,')+between('  const timers=new Map();','  // A finished run')+between('  let pendingNavigation=null;','  window.StudioMake=')+between('  async function load(){','  // The gallery folds away')+';({load,pending:()=>timers.size})',context);
  return{...api,state,requests,saved,queue,respond:code=>{response=code;},jobStatus:next=>{status=next;},tick:async()=>{const timer=queue.shift();assert.ok(timer);await timer.fn();}};
}

test('restored transport and HTTP failures retain history and reuse bounded back-off until recovery',async()=>{
  for(const failure of ['network',503,429]){
    const h=restoreHarness(failure);await h.load();
    assert.equal(h.state.runs.length,1);assert.equal(h.state.runs[0].lost,true);assert.equal(h.state.runs[0].scene,'a room');assert.equal(h.state.runs[0].tune.seed,0);
    assert.equal(JSON.parse(h.saved.at(-1))[0].job.id,'saved');
    for(const delay of [5000,10000,20000,30000,30000]){assert.equal(h.queue[0].delay,delay);await h.tick();}
    h.respond(200);await h.tick();assert.equal(h.state.runs[0].lost,false);assert.equal(h.state.runs[0].job.status,'completed');assert.equal(h.pending(),0);assert.equal(h.queue.length,0);
    assert.ok(h.requests.every(r=>!r.options.method),'recovery only reads; it never resubmits');
  }
});

test('restore drops only a confirmed 404 and does not poll the missing run',async()=>{
  const h=restoreHarness(404);await h.load();assert.equal(h.state.runs.length,0);assert.equal(h.pending(),0);assert.equal(h.queue.length,0);assert.equal(h.saved.at(-1),'[]');
  assert.deepEqual(h.requests.map(r=>r.url),['/api/looks','/api/jobs/saved']);
});

// Use the actual retention/render/persistence code, with only the DOM and timers replaced.
function historyHarness(runs,saved=[]){
  const storage=new Map([['studio.make',JSON.stringify({runs:saved})]]),timers=new Map(runs.map(r=>[r.job.id,r.job.id])),cleared=[],state={goal:'character',runs};
  const policy=make.includes('  const observing=')?between('  const observing=','  const remember='):'';
  const context={state,timers,window:{},rememberDraft(){},runTitle(){},q:()=>({}),clearTimeout:id=>cleared.push(id),localStorage:{getItem:k=>storage.get(k),setItem:(k,v)=>storage.set(k,v)}};
  const render=between('  function renderRuns(){','    planPolish(')+'return list;}';
  const api=vm.runInNewContext(privacy+make.match(/  const FINAL=.*\n/)[0]+policy+between('  const remember=','  const presets=')+render+';({remember,renderRuns,savedRuns,restored:()=>{restoredRuns=true;}})',context);
  return{...api,state,timers,cleared,saved:()=>JSON.parse(storage.get('studio.make')).runs};
}
const run=(id,status='completed',group)=>({job:{id,status},look:id,scene:'a room',group});

test('six-card history retains every running card and whole mixed Compare groups, including after reload',()=>{
  const runs=Array.from({length:5},(_,i)=>run('done-'+i)).concat([run('pair-a','completed','pair'),run('pair-b','completed','pair'),run('old-done'),run('queued','queued'),run('painting','running'),run('unknown','uncertain'),run('mixed-done','completed','mixed'),run('mixed-running','observing','mixed')]);
  const expected=runs.filter(r=>r.job.id!=='old-done').map(r=>r.job.id),h=historyHarness(runs);h.restored();h.remember();
  assert.deepEqual(h.saved().map(r=>r.id),expected,'persistence retains complete cards and all ongoing runs');
  assert.equal(h.renderRuns().length,10);assert.deepEqual(h.state.runs.map(r=>r.job.id),expected);assert.deepEqual(h.cleared,['old-done']);
  for(const id of ['queued','painting','unknown','mixed-running'])assert.ok(h.timers.has(id));
  const reload=historyHarness([],h.saved());assert.deepEqual(Array.from(reload.savedRuns,r=>r.id),expected,'restore must not truncate a Compare or ongoing runs');
  reload.remember();assert.deepEqual(reload.saved().map(r=>r.id),expected,'remember before load also keeps the saved history');
});

test('a finished overflow Compare rolls off as a whole, while lost contact stays observed',()=>{
  const runs=Array.from({length:6},(_,i)=>run('done-'+i)).concat([run('a','completed','old'),run('b','failed','old'),{...run('lost','completed'),lost:true},run('stopped','uncertain')]);
  runs.at(-1).job.tracking_disposition={status:'stopped'};
  const h=historyHarness(runs);h.restored();h.renderRuns();h.remember();
  assert.deepEqual(h.state.runs.map(r=>r.job.id),runs.slice(0,6).map(r=>r.job.id).concat('lost'));
  assert.deepEqual(h.saved().map(r=>r.id),h.state.runs.map(r=>r.job.id));assert.deepEqual(h.cleared,['a','b','stopped']);
});

function compareHarness(leaveAt,failure){
  const state={goal:'character',busy:false,runs:[]},view={hidden:false,isConnected:true},requests=[],statuses=[],polled=[];let observer;
  const leave=()=>{view.hidden=true;observer?.callback([{oldValue:null}]);view.hidden=false;observer?.callback([{oldValue:''}]);};
  const context={state,view,window:{},Uint32Array,crypto:{getRandomValues:a=>a},compareList:()=>[1,2,3].map(id=>({id:'look-'+id,name:'Look '+id,body:{}})),compareBlocker:()=>'',q:()=>({value:'a room'}),say:s=>statuses.push(s),
    MutationObserver:class{constructor(callback){this.callback=callback;observer=this;}observe(){}disconnect(){this.disconnected=true;}},
    presetFor:()=>({id:'preset'}),shapeSize:()=>[512,512],bound:()=>false,remember(){},renderRuns(){},poll:id=>polled.push(id),syncOperation(){},
    json:async(url,body)=>{requests.push({url,body});if(url==='/api/looks/prepare'){if(leaveAt==='prepare')leave();return{controls:{},look:{id:body.id,name:body.id,revision:0},notices:['Swap '+body.id+'.']};}
      if(failure&&requests.filter(r=>r.url==='/api/jobs').length===(failure.at||2)){const e=Error('Request refused');if(failure.status!==undefined)e.status=failure.status;throw e;}
      if(leaveAt==='job')leave();return{id:'job-'+requests.filter(r=>r.url==='/api/jobs').length,status:'queued'};}};
  const generate=vm.runInNewContext(privacy+between('  function leaveWatch(){','  // Your pictures lives')+';generateCompare',context);
  return{generate,state,requests,statuses,polled,disconnected:()=>observer?.disconnected};
}

test('Compare navigation during prepare sends zero; navigation during a job keeps only that job and never resumes',async()=>{
  for(const [at,count] of [['prepare',0],['job',1]]){
    const h=compareHarness(at);await h.generate();
    assert.equal(h.requests.filter(r=>r.url==='/api/jobs').length,count,at);assert.equal(h.state.runs.length,count);assert.equal(h.polled.length,count);
    // Codex P2 on #1514: only a look whose job started reports its sampler swap.
    assert.equal(h.statuses.at(-1),'Started '+count+' of 3; the rest were not sent because you left Make.'+(count?' Swap look-1.':''));assert.equal(h.state.busy,false);assert.equal(h.disconnected(),true);
    await Promise.resolve();assert.equal(h.requests.filter(r=>r.url==='/api/jobs').length,count,'returning never sends remaining jobs');
  }
});

test('Compare still sends every look when Make stays visible',async()=>{
  const h=compareHarness();await h.generate();assert.deepEqual(h.requests.filter(r=>r.url==='/api/jobs').map(r=>r.body.look.id),['look-1','look-2','look-3']);assert.equal(h.state.runs.length,3);assert.equal(h.polled.length,3);assert.match(h.statuses.at(-1),/^Started 3 pictures/);assert.equal(h.state.busy,false);
});

test('Compare distinguishes an uncertain last send from an HTTP refusal, without retrying',async()=>{
  for(const at of [1,2])for(const status of [undefined,400]){
    const h=compareHarness(null,{at,status});await h.generate();const said=h.statuses.at(-1);
    assert.equal(h.requests.filter(r=>r.url==='/api/jobs').length,at);assert.equal(h.state.runs.length,at-1);assert.equal(h.state.busy,false);
    if(status===undefined){assert.match(said,/the last one may have started and is not shown here; check the library and Problems before trying again/);assert.doesNotMatch(said,/were not sent|send.*again/);}
    else if(at===2)assert.match(said,/Started 1 of 3; the rest were not sent/);
    if(at===2)assert.match(said,/Swap look-1\./);assert.doesNotMatch(said,/Swap look-2\./);
  }
});

test('uncertain restored runs keep polling reads until the job settles',async()=>{
  const h=restoreHarness(200,'uncertain');await h.load();assert.equal(h.pending(),1);await h.tick();assert.equal(h.pending(),1);
  h.jobStatus('completed');await h.tick();assert.equal(h.pending(),0);assert.ok(h.requests.every(r=>!r.options.method));
});

test('an uncertain run polls at the back-off ceiling, not every 2.5 s (#1514 review)',async()=>{
  const h=restoreHarness(200,'uncertain');await h.load();await h.tick();assert.equal(h.queue[0].delay,30000);
});

test('unfinished cards past the six are capped at 20 (#1514 review)',()=>{
  const runs=Array.from({length:6},(_,i)=>run('done-'+i)).concat(Array.from({length:25},(_,i)=>run('busy-'+i,'running')));
  const h=historyHarness(runs);h.restored();assert.equal(h.renderRuns().length,26);
});

test('uncertain observation can resume and Stop tracking clears its polling timer',async()=>{
  for(const action of ['resume','stop']){
    const state={runs:[run('job','uncertain')]},polled=[],cleared=[],timers=new Map([['job','timer']]);
    const context={window:{},state,timers,CSS:{escape:x=>x},q:()=>({value:'owner stopped'}),json:async()=>({status:'uncertain',tracking_disposition:{status:action==='resume'?'active':'stopped'}}),
      renderRuns(){},remember(){},say(){},poll:id=>polled.push(id),clearTimeout:id=>cleared.push(id)};
    const recover=vm.runInNewContext(privacy+make.match(/  const FINAL=.*\n/)[0]+(make.match(/  const observing=.*\n/)?.[0]||'')+between('  async function recover(','  const marks=')+';recover',context);
    await recover({dataset:action==='resume'?{makeResume:'job'}:{makeStop:'job'}});
    assert.deepEqual(polled,action==='resume'?['job']:[]);assert.deepEqual(cleared,action==='stop'?['timer']:[]);assert.equal(timers.has('job'),action==='resume');
  }
});

test('Make single and comparison pictures show the recorded quiet-left diagnostic',()=>{
  const app=fs.readFileSync(path.join(__dirname,'../app/static/app.js'),'utf8');
  const note=app.slice(app.indexOf('function lookNote('),app.indexOf('var expandedPrompts='));
  for(const group of [false,true])for(const unavailable of [false,true]){
    const output={filename:'scene.png',asset_id:'picture-1',text_safe:unavailable?{error:'unsupported image'}:{left_edge_density:0.02,right_edge_density:0.1,comparison:'left quieter'}};
    const job={id:'job-1',status:'completed',controls:{seed:4},look:{id:'look-night-shift',name:'<Night Shift>',revision:2,options:{quiet_wall:true}},outputs:[output]};
    const runs=[{job,look:'Night Shift',scene:'A room'}],cards=[{group,id:'job-1',runs}];let rendered='';
    const box={children:[],contains:()=>false,querySelectorAll:()=>[]};
    const context={state:{runs},window:{},runCards:()=>cards,q:()=>box,planPolish(){},layout(){},runTitle(){},tick(){},observing:()=>false,joining:()=>false,
      FINAL:['completed'],words:job=>job.status,picture:()=>true,pictureTitle:String,escape:String,esc:s=>String(s).replaceAll('<','&lt;'),
      recovery:()=>'',marks:()=>'',characterMarkup:()=>'',actions:()=>'',selectedOf:()=>null,draftRun:()=>false,
      document:{activeElement:{},createElement:()=>({children:[],set innerHTML(value){rendered=value;}})}};
    const render=vm.runInNewContext(privacy+note+between('  function renderRuns(){','  // Picture goals stay in Make')+';renderRuns',context);
    render();
    assert.match(rendered,/Prepared with &lt;Night Shift>/);
    assert.match(rendered,/<span data-make-clock="job-1" aria-hidden="true"><\/span>/,'every card carries a silent clock slot');
    if(unavailable)assert.match(rendered,/Quiet-left check unavailable: unsupported image/);
    else{assert.match(rendered,/left 2\.0%, right 10\.0%/);assert.match(rendered,/Detail proxy only/);}
  }
});

test('recorded and new seed result handoffs retain Look provenance without submitting',async()=>{
  const source=fs.readFileSync(path.join(__dirname,'../app/static/studio-workbench.js'),'utf8');
  const handler=source.slice(source.indexOf('  resultPanel.onclick=async e=>{'),source.indexOf('  // Number keys 1-5'));
  const look={id:'look-night-shift',name:'Night Shift',revision:2,options:{quiet_wall:true}};
  for(const mode of ['recorded','new']){
    let saved;const calls=[],recipe={preset_id:'plain',controls:{positive:'scene',seed:4},look,parent_assets:[],references:[]};
    const panel={},context={resultPanel:panel,pairActionBusy:false,setupStamp:()=>'',syncReady(){},q:()=>({}),
      jobs:[{id:'job-1',status:'completed',outputs:[{seed:4}]}],catalog:{presets:[{id:'plain'}]},
      api:async()=>recipe,post:async url=>{calls.push(url);return{template_sha256:'checked'};},
      crypto:{getRandomValues:array=>{array[0]=9;return array;}},StudioContinuation:{combineReferences:()=>[]},
      selectPreset(){},applySaved(value){saved=value;},saveDraft(){},updateReady(){},recipeChanged(){},announce:message=>{throw Error(message);}};
    vm.runInNewContext(handler,context);
    await panel.onclick({target:{closest:()=>({dataset:{uxRerun:mode,job:'job-1',index:'0'}})}});
    assert.equal(JSON.stringify(saved.look),JSON.stringify(look));
    assert.equal(saved.controls.seed,mode==='new'?'9':'4');
    assert.deepEqual(calls,['/api/recipe-check']);
  }
});

test('look cards and the chosen look show the owner\'s own Keep and Not this marks, only when there are some (#1699)',async()=>{
  const slots=[{dataset:{makeRecord:'a'},innerHTML:'old'},{dataset:{makeRecord:'b'},innerHTML:'old'}],fetched=[];
  const context={escape:v=>String(v),state:{record:{a:{pictures:5,kept:3,not_this:2,needs_work:1},b:{pictures:2,kept:0,not_this:0,needs_work:2},c:{pictures:1,kept:1,not_this:0,needs_work:0},d:{pictures:1,kept:0,not_this:1,needs_work:0}}},
    privacyEpoch:0,json:async path=>{fetched.push(path);return{looks:{a:{pictures:6,kept:4,not_this:2,needs_work:0}}};},view:{querySelectorAll:s=>s==='[data-make-record]'?slots:[]}};
  vm.createContext(context);vm.runInContext(between('  const recordLine=','  const goal=()')+';this.recordLine=recordLine;this.recordSlot=recordSlot;this.refreshRecord=refreshRecord;',context);
  assert.match(context.recordLine({id:'a'}),/^<small class="make-record" title="[^"]*">Your marks: 3 kept · 2 not this<\/small>$/);
  assert.match(context.recordLine({id:'c'}),/Your marks: 1 kept<\/small>$/);assert.match(context.recordLine({id:'d'}),/Your marks: 1 not this<\/small>$/);
  assert.equal(context.recordLine({id:'b'}),'','Needs-work marks alone are not a Make mark');assert.equal(context.recordLine({id:'unknown'}),'');
  context.state.record=undefined;assert.equal(context.recordLine({id:'a'}),'');
  assert.match(make,/tested\(l\)\+recordSlot\(l\)\+/,'look cards carry the line next to Tested well');assert.match(make,/tested\(chosen\)\+recordSlot\(chosen\)\+/,'the chosen-look summary carries it too');
  await context.refreshRecord();assert.deepEqual(fetched,['/api/looks/record']);
  assert.match(slots[0].innerHTML,/Your marks: 4 kept · 2 not this/);assert.equal(slots[1].innerHTML,'');
  assert.match(between('  async function saveReview(','  const reviewOf='),/state\.review\[id\]=value;renderRuns\(\);void refreshRecord\(\);/,'saving a mark refreshes the line');
});

// Run clock and tab title: the real helpers with only document, timers and /api/estimate replaced.
function clockHarness(runs){
  const listeners={},requests=[],slows=runs.map(()=>({hidden:true,textContent:''})),els=runs.map((r,i)=>({dataset:{makeClock:r.job.id},textContent:'',closest:()=>({querySelector:()=>slows[i]})})),timers=[];
  const document={title:'Local Asset Studio',hidden:false,addEventListener:(k,fn)=>{listeners[k]=fn;},querySelectorAll:()=>els};
  const context={document,state:{runs},FINAL:['completed','failed'],Date,privacyEpoch:0,
    rough:e=>e?.confidence==='none',duration:s=>s<90?Math.round(s)+' s':Math.round(s/60)+' min',
    json:async(url,body,captured)=>{requests.push({url,body,captured});return{estimate_seconds:180,confidence:'medium'};},
    runPrivacy:r=>r.privacy||'regular',requestPrivacy:(scope,privacy)=>({scope,privacy}),
    setTimeout:fn=>{timers.push(fn);return timers.length;},clearTimeout(){}};
  const api=vm.runInNewContext(between('  const PAINTING=','  function words(job)')+';({runClock,runTitle,tick,slowRun,SLOW,estimates})',context);
  return{...api,document,listeners,requests,els,slows,timers,context};
}

test('a painting card shows elapsed time against the usual time on this PC, and nothing once it ends',()=>{
  const {runClock}=clockHarness([]),job={status:'running',started_at:1000},e={estimate_seconds:180,confidence:'medium'};
  assert.equal(runClock(job,e,1080),'1:20 of about 3 min');
  assert.equal(runClock(job,e,1300),'5:00, longer than the usual 3 min');
  const cold={...e,estimate_seconds:15,loading_seconds:75};   // the model has to load first: past the usual time, but not late yet
  assert.equal(runClock(job,cold,1010),'0:10 of about 15 s');assert.equal(runClock(job,cold,1060),'1:00, about 75 s when the model loads first');assert.equal(runClock(job,cold,1200),'3:20, longer than the usual 15 s');
  assert.equal(runClock(job,{estimate_seconds:180,confidence:'none'},1080),'1:20','a generic guess is not shown as the usual time');
  assert.equal(runClock(job,null,1065),'1:05');
  assert.equal(runClock({...job,status:'completed'},e,1080),'');
  assert.equal(runClock({status:'queued'},e,1080),'','waiting has no painting clock');
});

test('the tab title counts unfinished runs and ticks a finish seen only after the tab returns',()=>{
  const runs=[{job:{id:'a',status:'running'}},{job:{id:'b',status:'queued'}}],h=clockHarness(runs);
  h.runTitle();assert.equal(h.document.title,'(2) Local Asset Studio');
  h.document.hidden=true;runs[0].job.status='completed';runs[1].job.status='failed';h.runTitle();
  assert.equal(h.document.title,'✓ Local Asset Studio');
  h.document.hidden=false;h.listeners.visibilitychange();assert.equal(h.document.title,'Local Asset Studio');
});

test('tick fills each clock, asks /api/estimate once per run and stops when nothing paints',async()=>{
  const now=Date.now()/1000,runs=[{privacy:'private',job:{id:'a',status:'running',started_at:now-20,preset_id:'p',controls:{steps:8},batch_count:2,references:[{}]}}],h=clockHarness(runs);
  h.tick();assert.match(h.els[0].textContent,/^ · 0:2\d$/);assert.equal(h.timers.length,1);
  await new Promise(r=>setImmediate(r));h.tick();
  assert.match(h.els[0].textContent,/^ · 0:2\d of about 3 min$/);
  assert.equal(h.requests.length,1);assert.deepEqual(JSON.parse(JSON.stringify(h.requests[0])),{url:'/api/estimate',body:{preset_id:'p',controls:{steps:8},batch_count:2,reference_count:1},captured:{scope:'private',privacy:'private'}},'the estimate reads the run’s own privacy history');
  runs[0].job.status='completed';const before=h.timers.length;h.tick();assert.equal(h.els[0].textContent,'');assert.equal(h.timers.length,before,'no further tick is scheduled');
});

// #1731: Tune's Quality help and Base model line are terse; the lab anecdote, the licence note and the model-type explanation sit verbatim behind a native Why disclosure.
const tuneHarness=()=>{
  const box={innerHTML:''},context={tp:{id:'tp',name:'Tuned',model:{file:'diffusion_models/m.safetensors'},commercial_note:''},look:{id:'l',body:{controls:{}}},list:[],SLOTS:[],box,
    escape:s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'),state:{tune:{}}};
  Object.assign(context,{current:()=>context.look,q:id=>id==='#makeTuneBody'?box:null,presetFor:()=>context.tp,tuneOf:()=>({rows:[],cleared:[]}),tunedPreset:()=>context.tp,models:()=>context.list,missingFor:()=>[],
    compatible:()=>[],freeSlot:()=>null,halve:n=>n,bound:()=>false,modelLabel:p=>p.name,tuneChanged(){},
    fullSteps:()=>30,turboFits:()=>true,speed:()=>['fast'],draftOf:()=>15,TURBO:{steps:8}});
  vm.createContext(context);
  vm.runInContext(make.match(/  const nonCommercial=.*\n/)[0]+make.match(/  const licence=.*\n/)[0]+between('  function draftMarkup(','  const draftRun=')+between('  function renderTune(){','  // A tune change redraws'),context);
  return context;
};
const visible=html=>html.split('<details')[0];
test('Anima Quality help is one terse line; the lab anecdote sits verbatim behind Why',()=>{
  const html=tuneHarness().draftMarkup({id:'l'}),hint=html.match(/<small id="makeDraftHint"[^>]*>(.*?)<\/small>/)[1];
  assert.equal(hint,'Draft ≈ half the time; in one lab test extra steps barely changed an Anima picture.');
  assert.doesNotMatch(visible(html),/19 Oct|lab picture|Make the final/);
  const why=html.match(/<details class="make-why"><summary>Why<\/summary><small class="muted">(.*?)<\/small><\/details>/)[1];
  assert.equal(why,'On Anima models the turbo Draft takes about half the time; on one 19 Oct lab picture it came close to a full run, and 20, 30 and 40 steps looked alike, so there is no Fine. Compare with As made on your own picture. A draft card offers “Make the final” at the full 30 steps.');
});
test('Base model line shows the file and the Non-commercial chip only for a recorded non-commercial recipe; the notes sit behind Why',()=>{
  const note='Non-commercial only: see the licence.',c=tuneHarness();
  c.tp={...c.tp,commercial_note:note};c.list=[{id:'o',name:'Other'}];c.renderTune();
  const html=c.box.innerHTML,after=html.slice(html.indexOf('Base model'));
  assert.match(after,/diffusion_models\/m\.safetensors <small class="make-licence" title="Non-commercial only: see the licence\.">Non-commercial<\/small><\/small><details class="make-why"><summary>Why<\/summary><small class="muted">Non-commercial only: see the licence\. · Same model type: the look’s words and LoRAs carry over; pictures will differ\.<\/small><\/details>/);
  assert.doesNotMatch(visible(after).replace(/<[^>]*>/g,''),/Same model type|see the licence\./);
  const free=tuneHarness();free.renderTune();
  assert.doesNotMatch(free.box.innerHTML,/make-licence/);
  assert.match(free.box.innerHTML,/<summary>Why<\/summary><small class="muted">No other model in the library takes this look’s words and LoRAs\.<\/small>/);
});
test('a waiting card adds about how long until its turn only when every run ahead has a usable estimate (#1707)',async()=>{
  const usual={fast:{estimate_seconds:60,confidence:'high'},slow:{estimate_seconds:180,confidence:'medium'},guess:{estimate_seconds:60,confidence:'low'},none:{estimate_seconds:60,confidence:'none'}};
  const scene=(now,{ahead=2,second='fast',firstPrivacy,first='slow',only}={})=>{
    const runs=[{job:{id:'r',status:'running',created_at:1,started_at:1000,preset_id:first}},{job:{id:'q1',status:'queued',created_at:2,preset_id:second,queue_ahead:1}},{job:{id:'me',status:'queued',created_at:3,preset_id:'fast',queue_ahead:ahead}}];
    if(firstPrivacy)runs[0].privacy=firstPrivacy;
    if(only){runs.splice(1,1);runs[1].job.queue_ahead=1;}
    const h=clockHarness(runs);h.context.Date={now:()=>now*1000};h.context.json=async(url,body)=>{h.requests.push({url,body});return usual[body.preset_id];};
    return{h,runs,mine:h.els[runs.length-1]};
  };
  const settle=async h=>{h.tick();await new Promise(r=>setImmediate(r));h.tick();await new Promise(r=>setImmediate(r));h.tick();};
  // The running run has 120 s of its 180 s left (1060 - 1000 spent), plus the queued run's 60 s: 180 s, about 3 min.
  let {h,runs,mine}=scene(1060);h.tick();assert.equal(mine.textContent,'','no minutes before every estimate is known');
  assert.ok(h.timers.length>0,'the tick keeps running while estimates load');
  await settle(h);assert.equal(mine.textContent,' · about 3 min');
  const calls=h.requests.length;assert.equal(calls,2,'one estimate per run ahead, none for the waiting card itself');
  runs[0].job.started_at=1030;h.tick();h.tick();assert.equal(mine.textContent,' · about 4 min','the running run counts only what is left of its usual time (150 s + 60 s)');
  assert.equal(h.requests.length,calls,'ticks and polls reuse the cached estimates');
  // Rounding: whole minutes, never under one, and the running run's remainder is floored at 30 s.
  for(const [now,text] of [[1090,' · about 2 min'],[1100,' · about 1 min'],[5000,' · about 1 min']]){
    const s=scene(now,{only:true});await settle(s.h);assert.equal(s.mine.textContent,text,'now '+now);}
  // Anything unknown ahead leaves only "N ahead": a low or generic estimate, a gap in the count, another privacy, a run waiting for memory.
  for(const [name,options,edit] of [['low confidence',{second:'guess'}],['generic guess',{second:'none'}],['a run not shown here',{ahead:3}],['another privacy',{firstPrivacy:'private'}],['waiting for memory',{},r=>{r[0].job.status='waiting';}]]){
    const s=scene(1060,options);if(edit)edit(s.runs);await settle(s.h);assert.equal(s.mine.textContent,'',name+': no partial sum');}
  // Nothing ahead (queue_ahead 0) and no other card: no made-up minute.
  {const s=scene(1060,{only:true});s.runs[1].job.queue_ahead=0;s.runs[0].job.status='completed';await settle(s.h);assert.equal(s.mine.textContent,'','queue_ahead 0 shows no minutes');
    const t=scene(1060,{only:true});t.runs[1].job.queue_ahead=0;await settle(t.h);assert.equal(t.mine.textContent,'','queue_ahead 0 with a running card shows no minutes');}
  // Two hung estimate requests never starve a painting card's own: each painting card asks regardless of the two-at-a-time cap.
  {const runs=['a','b','c'].map(id=>({job:{id,status:'running',started_at:1000,preset_id:'fast'}})),h=clockHarness(runs);h.context.json=(url,body)=>{h.requests.push({url,body});return new Promise(()=>{});};
    h.tick();assert.equal(h.requests.length,3);}
  // A privacy switch clears the cache, and an answer already on its way for the old privacy is dropped.
  ({h,runs,mine}=scene(1060));let release;h.context.json=()=>new Promise(r=>{release=()=>r(usual.fast);});h.tick();
  h.context.privacyEpoch=1;h.estimates.clear();release();await new Promise(r=>setImmediate(r));assert.equal(h.estimates.size,0,'a late answer for the old privacy is not cached');
  assert.match(between('    privacyEpoch++;draftRevision++','    restoredRuns=false;'),/estimates\.clear\(\)/,'the privacy switch clears cached estimates');
});

test('the slow-state hint needs a well-measured usual time and a large overrun, and is advice only',async()=>{
  const {slowRun}=clockHarness([]),job={status:'running',started_at:1000},high={estimate_seconds:60,confidence:'high'};
  assert.equal(slowRun(job,high,1000+170),false,'under usual+120 s');
  assert.equal(slowRun(job,high,1000+181),true,'past both 3x and usual+120 s');
  assert.equal(slowRun(job,{...high,loading_seconds:200},1000+290),false,'a model that loads for 200 s is not a slow PC');assert.equal(slowRun(job,{...high,loading_seconds:200},1000+301),true);
  assert.equal(slowRun(job,{estimate_seconds:600,confidence:'high'},1000+1801),true,'3x governs long runs');
  assert.equal(slowRun(job,{estimate_seconds:600,confidence:'high'},1000+1700),false);
  assert.equal(slowRun(job,{estimate_seconds:60,confidence:'medium'},1000+9999),false,'medium confidence never warns');
  assert.equal(slowRun({...job,status:'completed'},high,1000+9999),false);
  const now=Date.now()/1000,runs=[{job:{id:'a',status:'running',started_at:now-400,preset_id:'p'}}],h=clockHarness(runs);
  h.context.json=async(url,body)=>{h.requests.push({url,body});return{estimate_seconds:60,confidence:'high'};};
  h.tick();assert.equal(h.slows[0].hidden,true,'no hint before the estimate is known');
  await new Promise(r=>setImmediate(r));h.tick();assert.equal(h.slows[0].hidden,false);assert.equal(h.slows[0].textContent,h.SLOW);
  assert.ok(h.requests.every(r=>r.url==='/api/estimate'),'only the estimate is read; nothing is cancelled or sent');
  runs[0].job.status='completed';h.tick();assert.equal(h.slows[0].hidden,true);assert.equal(h.slows[0].textContent,'');
});

test('a waiting card names how many runs are ahead, and a moved position redraws the card',()=>{
  const words=vm.runInNewContext(make.match(/  function words\(job\).*\n/)[0]+';words',{joining:()=>false});
  assert.equal(words({status:'queued',queue_ahead:2}),'Waiting its turn · 2 ahead');
  assert.equal(words({status:'queued',queue_ahead:0}),'Waiting its turn');
  assert.equal(words({status:'queued'}),'Waiting its turn');
  const stamp=vm.runInNewContext(make.match(/  const stamp=.*\n/)[0]+';stamp',{});
  assert.notEqual(stamp({status:'queued',queue_ahead:2}),stamp({status:'queued',queue_ahead:1}));
});

test('a hidden tab polls unfinished runs every 15 s, reads once on return, and keeps failure back-off',async()=>{
  const queue=[],listeners={},doc={hidden:true,addEventListener:(k,fn)=>{listeners[k]=fn;}},requests=[];let fail=false;
  const run={job:{id:'a',status:'running'}},state={runs:[run]};
  const context={state,document:doc,privacyEpoch:0,joining:()=>false,observing:r=>r.job.status==='running',runPrivacy:()=>'regular',requestPrivacy:()=>({}),
    renderRuns(){},remember(){},refreshPickers(){},json:async url=>{requests.push(url);if(fail)throw Error('down');return {id:'a',status:'running'};},
    setTimeout:(fn,delay)=>{const t={fn,delay};queue.push(t);return t;},clearTimeout:t=>{const i=queue.indexOf(t);if(i>=0)queue.splice(i,1);}};
  context.globalThis=context;
  const api=vm.runInNewContext(between('  const timers=new Map();','  // A finished run')+';({poll})',context);
  api.poll('a');assert.equal(queue.at(-1).delay,15000,'hidden: 15 s');
  doc.hidden=false;listeners.visibilitychange();assert.equal(queue.at(-1).delay,2500,'return: an immediate normal-cadence read is scheduled');
  await queue.shift().fn();assert.equal(queue.at(-1).delay,2500,'visible: 2.5 s');
  doc.hidden=true;fail=true;await queue.shift().fn();assert.equal(queue.at(-1).delay,15000,'hidden floor applies to back-off too');
  doc.hidden=false;for(let i=0;i<4;i++)await queue.shift().fn();assert.equal(queue.at(-1).delay,30000,'visible back-off still caps at 30 s');
});

// A fake page for the switch tests: the composer's Shape, How many and option boxes are recreated with defaults by render(), as renderComposer does.
function switchHarness(status='One model environment at a time. Switching never starts a generation.'){
  const moss={id:'moss-t2i',backend_id:'moss',runtime_block:'Switch to MOSS-Image · isolated to use this recipe.'},said=[],clicks=[],intervals=[],cleared=[],renders=[],estimates=[];
  const options={moss:{textContent:'MOSS-Image · isolated · online'},primary:{textContent:'Main library · online'}},choice={value:'primary'},go={disabled:false,click(){clicks.push(choice.value);}};
  const nodes={'#makeShape':{value:'design'},'#makeCount':{value:'4'},'[data-make-option="x"]':{dataset:{makeOption:'x'},checked:true}},fresh=()=>{nodes['#makeShape']={value:'design'};nodes['#makeCount']={value:'4'};nodes['[data-make-option="x"]']={dataset:{makeOption:'x'},checked:true};};
  const context={escape:s=>String(s).replace(/&/g,'&amp;'),byId:id=>id==='moss-t2i'?moss:null,tunedPreset:()=>moss,backendActive:'primary',backendSwitching:false,say:t=>said.push(t),CSS:{escape:String},state:{compare:false},
    render(){renders.push(1);fresh();},estimate(){estimates.push(1);},q:sel=>nodes[sel]||null,view:{querySelectorAll:()=>[nodes['[data-make-option="x"]']]},
    document:{querySelector:s=>s==='#backendChoice'?choice:s==='#switchBackend'?go:s==='#backendStatus'?{textContent:status}:options[/value="(\w+)"/.exec(s)?.[1]]||null},setInterval:fn=>{intervals.push(fn);return 1;},clearInterval(t){cleared.push(t);}};
  const api=vm.runInNewContext(between('  const blockerMarkup=','  // Tune this look')+';({blockerMarkup,switchEnvironment,cardWhy,envBanner})',context);
  return {api,context,moss,said,clicks,intervals,cleared,renders,estimates,choice,go,nodes};
}
test('a look on another model environment offers an explicit switch; the press clicks the environment switch once and never generates (moss-look-1019)',()=>{
  const {api,context,moss,said,clicks,intervals,choice,go}=switchHarness();
  const html=api.blockerMarkup({},moss.runtime_block,'moss-t2i');
  assert.match(html,/^Runs in MOSS-Image · isolated, not the running Main library\./);assert.match(html,/data-make-switch="moss"[^>]*>Switch to MOSS-Image · isolated</);assert.match(html,/Stops Main library\. About a minute\. Nothing is generated\./);
  assert.doesNotMatch(api.blockerMarkup({},'Needs 1 model file first: open Models & setup.','moss-t2i'),/data-make-switch/,'only the environment refusal offers a switch');
  assert.doesNotMatch(api.blockerMarkup({},'Switch to MOSS-Image · isolated to use this recipe. And more.','moss-t2i'),/data-make-switch/,'a reworded refusal is not guessed at');
  // One banner above the gallery carries the switch; a card keeps only the "Runs in X" tag (QA create-12).
  const card=api.cardWhy({},moss.runtime_block,'moss-t2i');assert.equal(card,'Runs in MOSS-Image · isolated');assert.doesNotMatch(card,/data-make-switch/);
  assert.match(api.cardWhy({},'Needs 1 model file first: open Models & setup.','moss-t2i'),/Models &amp; setup<\/a>|Models &amp; setup/,'a non-environment reason keeps its words');
  const banner=api.envBanner([[moss,moss.runtime_block],[moss,moss.runtime_block],[null,'Needs 1 model file first: open Models & setup.']]);
  assert.match(banner,/^<p class="make-env-banner"[^>]*><b>2 looks run in MOSS-Image · isolated, not the running Main library\.<\/b>/);assert.equal(banner.match(/data-make-switch=/g).length,1,'one switch for every look that needs it');
  assert.equal(api.envBanner([[null,'Needs 1 model file first: open Models & setup.']]),'','no banner when no look needs another environment');
  assert.deepEqual(clicks,[],'building the markup switches nothing');
  go.disabled=true;api.switchEnvironment('moss');assert.deepEqual(clicks,[]);assert.match(said.at(-1),/operation is running/);
  go.disabled=false;api.switchEnvironment('moss');assert.deepEqual(clicks,['moss'],'one click on the environment switch');assert.match(said.at(-1),/Switching to MOSS-Image · isolated… Nothing is generated/);
  context.backendSwitching=true;intervals.at(-1)();assert.match(said.at(-1),/Switching to/,'still switching: the watcher waits');
  context.backendSwitching=false;context.backendActive='moss';intervals.at(-1)();assert.match(said.at(-1),/MOSS-Image · isolated is running\. Press Generate when ready\./);assert.deepEqual(clicks,['moss']);
});
test('the redraw after a switch keeps Shape, How many and the option boxes the user set (Codex P2 on #1898)',()=>{
  const h=switchHarness();h.nodes['#makeShape'].value='portrait';h.nodes['#makeCount'].value='1';h.nodes['[data-make-option="x"]'].checked=false;
  h.api.switchEnvironment('moss');h.context.backendActive='moss';h.intervals.at(-1)();
  assert.equal(h.renders.length,1,'the gallery is redrawn');assert.equal(h.nodes['#makeShape'].value,'portrait');assert.equal(h.nodes['#makeCount'].value,'1','one picture stays one, not four');assert.equal(h.nodes['[data-make-option="x"]'].checked,false);
  assert.equal(h.estimates.length,1,'the estimate follows the restored values');
});
test('a server refusal of the switch is shown in Make, stops the watcher and puts the dropdown back (review of #1898)',()=>{
  const reason='Finish or reconcile active Studio work before switching backends.',h=switchHarness(reason);
  h.api.switchEnvironment('moss');assert.equal(h.choice.value,'moss');
  h.context.backendSwitching=false;h.context.backendActive='primary';h.intervals.at(-1)();
  assert.match(h.said.at(-1),/Did not switch to MOSS-Image · isolated: Finish or reconcile active Studio work before switching backends\. Nothing was generated\./);
  assert.equal(h.choice.value,'primary','the dropdown is not left on MOSS');assert.equal(h.cleared.length,2,'the watcher stops (once when started, once on the refusal)');assert.equal(h.renders.length,0);
  const quiet=switchHarness();quiet.api.switchEnvironment('moss');quiet.context.backendActive='primary';quiet.intervals.at(-1)();assert.match(quiet.said.at(-1),/Did not switch to .*Models & setup shows why/,'with no reason on the status line it still says it did not switch');
});
