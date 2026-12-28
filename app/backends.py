"""Explicit switches between known local ComfyUI environments, never package upgrades."""
from __future__ import annotations
import copy
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import subprocess
import threading
import time
import uuid
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, ProxyHandler, build_opener
from urllib.error import HTTPError
from backend_contracts import connection_refused, endpoint_ready, loopback_port, queue_is_idle, readiness, timed_out
import backend_state
import gpu_memory


class _ProcessEntry(ctypes.Structure):
    """PROCESSENTRY32W: one row of Windows' own process list."""
    _fields_=[('dwSize',wintypes.DWORD),('cntUsage',wintypes.DWORD),('th32ProcessID',wintypes.DWORD),('th32DefaultHeapID',ctypes.c_size_t),
              ('th32ModuleID',wintypes.DWORD),('cntThreads',wintypes.DWORD),('th32ParentProcessID',wintypes.DWORD),
              ('pcPriClassBase',wintypes.LONG),('dwFlags',wintypes.DWORD),('szExeFile',wintypes.WCHAR*260)]


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):return None


def work_blocker(observed, *, active, profiles, busy, state_issue):
    """Project one observation into a refusal; never adopt or publish its selection."""
    if busy:return 'A backend switch is running. Wait for it to finish.'
    if state_issue:return state_issue
    if isinstance(observed,backend_state.StateError):return str(observed)
    reason=backend_state.blocker(observed.value)
    if reason:return reason
    saved=observed.value.get('active','primary')
    if saved not in profiles:return 'Shared backend state selects an unknown environment; inspect its saved selection before starting work.'
    if saved!=active:return 'The saved backend selection differs from this Studio. Switch explicitly in Models & setup or restart Studio after inspection before starting work.'
    return None


# --reserve-vram replaces ComfyUI's default rather than adding to it (600+100 MiB on this 16,304 MB Windows
# card, comfy/model_management.py:863-867). ComfyUI's free-VRAM figure does not subtract what dwm and other
# apps hold, so a model it loads "completely" can spill into WDDM shared memory. A measured reserve
# (config `primary_reserve_vram: "auto"`, app/gpu_memory.py) cured that for Qwen-Image 2.1, but on the primary
# it turned Krea 2's full load into a partial one with per-step LoRA patches: 95 s/step against 35 s/step at
# 0.6 (23 September 2026). 0.6 stays the default; "auto" is opt-in. docs/RUNTIME-PRECONDITIONS.md section 8.
PRIMARY_RESERVE_VRAM=0.6
# Loaded into the primary through --extra-model-paths-config: its evictions count what other processes hold on the GPU,
# so a VAE decode no longer overflows into WDDM shared memory; load decisions are untouched (docs/RUNTIME-PRECONDITIONS.md
# section 10). Config `primary_vram_guard: false` leaves it out.
VRAM_GUARD_PATHS=Path(__file__).resolve().parents[1]/'runtime-patches/comfy-extensions/extra-paths.yaml'
# The HIP runtime otherwise retains about 2 GB of freed VRAM after jobs. The primary launch carries this in its
# child environment only; config `primary_gpu_resource_cache_size: false` launches it without the variable.
PRIMARY_GPU_RESOURCE_CACHE_SIZE='1'


class BackendManager:
    def __init__(self, studio):
        self.studio=studio;self.busy=False;self.operation=None;self.last_launch_reserve=None
        self.state_path=studio.root/'.runtime/backend-state.json'
        self._state=backend_state.Store(self.state_path);self._state_snapshot=None;self._owned_operation=None
        self._owner=backend_state.current_owner();self.state_issue=None;self._uncertain_publication=None
        config=studio.config;primary=Path(config.get('comfy_root',studio.comfy_root)).resolve()
        python=Path(config.get('python','C:/AI/ComfyUI_windows_portable/python_embeded/python.exe')).resolve()
        isolated=Path(config.get('hidream_root','C:/AI/experiments/hidream-o1/ComfyUI')).resolve()
        qwen21=Path(config.get('qwen21_root','C:/AI/experiments/qwen-image-21/ComfyUI')).resolve()
        moss=Path(config.get('moss_root','C:/AI/experiments/moss-image/ComfyUI')).resolve()
        self.profiles={
            'primary':{'id':'primary','name':'Main library','root':str(primary),'url':config.get('comfy_url','http://127.0.0.1:8188'),
                       'python':str(python),'port':8188,'entry':str(primary/'main.py'),
                       'disable_pinned_memory':config.get('primary_disable_pinned_memory') is True,
                       'vram_guard':config.get('primary_vram_guard',True) is not False,
                       'gpu_resource_cache_size':config.get('primary_gpu_resource_cache_size',True) is not False,
                       'reserve_vram':self.configured_reserve(config.get('primary_reserve_vram',PRIMARY_RESERVE_VRAM)),
                       'pidfile':str(primary.parent.parent/'comfyui.pid'),'description':'Everyday image, video and 3D workflows'},
            'hidream':{'id':'hidream','name':'HiDream O1 · isolated','root':str(isolated),'url':'http://127.0.0.1:8192',
                       'python':str(python),'port':8192,'entry':str(studio.root/'scripts/hidream-launch.py'),
                       'description':'Separate Transformers overlay; the ROCm Torch installation is shared unchanged'},
            'h3':{'id':'h3','name':'H3 loader experiment','root':str(primary),'url':'http://127.0.0.1:8194',
                  'python':str(python),'port':8194,'entry':str(studio.root/'scripts/h3-launch.py'),
                  'description':'Opt-in encoder and diffusion loader; uses the main model folders without editing installed ComfyUI code'},
            'qwen21':{'id':'qwen21','name':'Qwen-Image 2.1 · isolated','root':str(qwen21),'url':'http://127.0.0.1:8196',
                      'python':str(python),'port':8196,'entry':str(studio.root/'scripts/qwen21-launch.py'),
                      'description':'ComfyUI v0.37.0 checkout with its own Comfy Kitchen overlay; the ROCm Torch installation is shared unchanged'},
            'moss':{'id':'moss','name':'MOSS-Image · isolated','root':str(moss),'url':'http://127.0.0.1:8198',
                    'python':str(python),'port':8198,'entry':str(studio.root/'scripts/moss-launch.py'),'library':str(primary),
                    'description':'ComfyUI v0.42.1 checkout (MOSS-Image needs 0.42+) with its own Comfy Kitchen overlay; models and LoRAs are read from the main library by path; the ROCm Torch installation is shared unchanged'},
        }
        ports=[]
        for profile in self.profiles.values():
            profile['port']=loopback_port(profile['url']);profile['url']=profile['url'].rstrip('/')
            ports.append(profile['port'])
        if len(set(ports))!=len(ports):raise ValueError('Managed backends must use distinct loopback ports')
        self.active='primary'
        try:
            try:self._state_snapshot=self._state.read()
            except backend_state.StateConflict:self._state_snapshot=self._state.read()
            try:
                # Without even our own process identity, absence in this process
                # view is not enough to reconcile another Studio's saved owner.
                if self._owner is not None:self._state_snapshot=self._state.reconcile(self._state_snapshot)
            except backend_state.StateConflict:self._state_snapshot=self._state.read()
        except backend_state.StateError as exc:self.state_issue=str(exc)
        if self._state_snapshot is not None:
            saved=self._state_snapshot.value
            if saved.get('active') in self.profiles:self.active=saved['active']
            elif saved.get('active'):self.state_issue='Shared backend state selects an unknown environment; inspect the saved selection.'
            self.operation=copy.deepcopy(saved.get('operation'))
        if self.active not in self.profiles:self.active='primary'
        self.activate(self.active)

    @staticmethod
    def request(profile, route, timeout=2):
        loopback_port(profile['url'])
        # Never send a local control request through environment proxies or redirects.
        try:
            with build_opener(ProxyHandler({}),_NoRedirect()).open(profile['url']+route,timeout=timeout) as response:
                payload=response.read(1024*1024+1)
                if len(payload)>1024*1024:raise ValueError('Backend response exceeds the observation limit')
                return json.loads(payload)
        except HTTPError as exc:
            exc.close()
            raise

    def readiness(self, profile):
        return readiness(profile,self.studio.root)

    def available(self, profile):
        return self.readiness(profile)['ready']

    def snapshot(self):
        profiles=[]
        for profile in self.profiles.values():
            record={k:profile[k] for k in ('id','name','url','root','description')};record['readiness']=self.readiness(profile);record['installed']=record['readiness']['ready']
            try:record['online']=endpoint_ready(self.request(profile,'/system_stats',0.8))
            except (OSError,ValueError):record['online']=False
            profiles.append(record)
        with self.studio.lock:
            active=self.active;busy=self.busy;operation=copy.deepcopy(self.operation);last_launch_reserve=copy.deepcopy(self.last_launch_reserve);state_issue=self.state_issue;uncertain=self._uncertain_publication if state_issue else None
            try:shared=self._state.read()
            except backend_state.StateError as exc:shared=exc
        for profile in profiles:profile['active']=active==profile['id']
        if isinstance(shared,backend_state.StateError):shared_state={'sha256':None,'blocker':str(shared),'resolvable':False}
        else:
            shared_state={'sha256':shared.identity[1] if shared.identity else None,'operation':shared.value.get('operation'),
                          'blocker':state_issue or backend_state.blocker(shared.value),
                          'resolvable':not busy and backend_state.resolution_allowed(shared,self._owner,uncertain)}
        return {'active':active,'busy':busy,'operation':operation,'profiles':profiles,'last_launch_reserve':last_launch_reserve,
                'state_issue':state_issue,'shared_state':shared_state,
                'work_blocker':work_blocker(shared,active=active,profiles=self.profiles,busy=busy,state_issue=state_issue)}

    def resolve_switch_record(self, payload):
        """Settle the exact inspected record and align an unconfirmed completed selection."""
        with self.studio.lock:
            if self.busy:raise backend_state.StateError('A backend switch is still running in this Studio')
            current=self._state.read();operation=current.value.get('operation') or {};activation=None
            uncertain=self._uncertain_publication if self.state_issue else None
            if (operation.get('status')=='completed' and backend_state.valid_owner(self._owner)
                    and operation.get('owner')==self._owner and current.identity is not None
                    and current.identity[1]==uncertain):
                identifier=current.value['active']
                if identifier not in self.profiles or operation.get('target')!=identifier:
                    raise backend_state.StateError('The completed switch does not match a known saved environment; inspect its state before resolving')
                if identifier!=self.active:
                    if self._local_work():raise ValueError('Finish or reconcile active Studio work before restoring the saved environment')
                    # Prepare every fallible local object before publishing. A lost
                    # publication reply must leave routing unchanged and retryable.
                    activation=self._prepare_activation(identifier)
            try:resolved=self._state.resolve(current,payload,self._owner,uncertain)
            except backend_state.StateUnconfirmed as exc:self._state_failed(exc);raise
            if activation is not None:self._apply_activation(activation)
            self._state_snapshot=resolved;self.operation=copy.deepcopy(resolved.value.get('operation'));self.state_issue=None;self._uncertain_publication=None
        return self.snapshot()

    def _state_failed(self, exc, *, admission=False):
        """Do not turn a stale worker's error into another write over the current operation."""
        # reserve() uses StateUnconfirmed once replacement may have started. A
        # plain initial refusal published no operation; the next admission must read/CAS
        # afresh, even if this follow-up observation is temporarily unavailable.
        clean_admission=(admission and isinstance(exc,backend_state.StateError)
                         and not isinstance(exc,backend_state.StateUnconfirmed) and backend_state.valid_owner(self._owner))
        self.state_issue=None if clean_admission else str(exc);self._owned_operation=None
        self._uncertain_publication=exc.attempted_sha256 if isinstance(exc,backend_state.StateUnconfirmed) else None
        try:
            self._state_snapshot=self._state.read();self.operation=copy.deepcopy(self._state_snapshot.value.get('operation'))
        except backend_state.StateError as observed:
            self._state_snapshot=None
            if not clean_admission:self.state_issue=str(observed)

    def _admit_shared(self):
        if self.state_issue:raise backend_state.StateError(self.state_issue)
        current=self._state.read();reason=backend_state.blocker(current.value)
        if reason:raise backend_state.StateError(reason)
        if current.value.get('active','primary') not in self.profiles:raise backend_state.StateError('Shared backend state selects an unknown environment')
        self._state_snapshot=current;self.operation=copy.deepcopy(current.value.get('operation'))

    def require_work_admission(self):
        """Caller holds Studio's lock; observe state without changing a worker's expected record."""
        current=None if self.busy or self.state_issue else self._state.read()
        reason=work_blocker(current,active=self.active,profiles=self.profiles,busy=self.busy,state_issue=self.state_issue)
        if reason:raise backend_state.StateError(reason)

    def _begin_switch(self, identifier):
        """Caller holds Studio's lock; publish the owner before starting a worker."""
        operation={'id':uuid.uuid4().hex,'target':identifier,'status':'running','started_at':time.time(),
                   'message':'Checking owned local runtimes','owner':copy.deepcopy(self._owner),'phase':'checking'}
        try:self._state_snapshot=self._state.reserve(self._state_snapshot,operation)
        except backend_state.StateError as exc:self._state_failed(exc,admission=True);raise
        self.operation=copy.deepcopy(self._state_snapshot.value['operation']);self.busy=True
        self._uncertain_publication=None
        self._owned_operation={'id':operation['id'],'owner':copy.deepcopy(operation['owner'])}

    def _save(self, *, active=None):
        try:
            if self._state_snapshot is None:raise backend_state.StateError('Backend state is unconfirmed; inspect it before retrying')
            self._state_snapshot=self._state.update(self._state_snapshot,self._owned_operation,self.operation,active)
            self._uncertain_publication=None
        except backend_state.StateError as exc:self._state_failed(exc);raise

    @staticmethod
    def models_root(profile):
        """The models folder a profile reads: its own checkout's, or the shared main library's when the profile names a `library` (moss)."""
        return Path(profile.get('library') or profile['root'])/'models'

    def _prepare_activation(self, identifier):
        from model_library import ModelLibrary
        profile=self.profiles[identifier];root=Path(profile['root'])
        library=ModelLibrary(self.studio.root,root,backend_id=identifier,models_root=self.models_root(profile))
        return identifier,profile['url'],root,library

    def _apply_activation(self, prepared):
        self.active,self.studio.comfy_url,self.studio.comfy_root,self.studio.library=prepared
        self.studio._schema=None;self.studio._schema_at=0

    def activate(self, identifier):
        self._apply_activation(self._prepare_activation(identifier))

    def _local_work(self, ignore_job_ids=()):
        if getattr(self.studio, "reference_jobs", None) and self.studio.reference_jobs.busy(): return True
        # An uncertain job whose tracking the operator stopped is a closed record, not local work: switch() still refuses
        # while its prompt is live in any ComfyUI queue (_idle) or kept in any running ComfyUI's history (_stopped_results).
        # Resuming tracking makes it block again.
        # `ignore_job_ids` is the GPU lease's stale-uncertain age-out (#979); switch() never passes it. It exempts only a
        # record still 'uncertain' when read here: the same id queued, waiting, submitting or running blocks as usual.
        # Iterate a snapshot: handler threads can insert into studio.jobs mid-loop, which raises on a live view.
        return any(self._blocking_job(j, ignore_job_ids) for j in list(self.studio.jobs.values())) or any(p['state']['status'] in ('queued','running','observing') for p in self.studio.production.list())

    @classmethod
    def _blocking_job(cls, job, ignore_job_ids=()):
        status=job.get('status')
        if status not in ('queued','waiting','submitting','running','uncertain'):return False
        return status!='uncertain' or not (cls._stopped_record(job) or job.get('id') in ignore_job_ids)

    @staticmethod
    def _stopped_record(job):
        disposition=job.get('tracking_disposition')
        return job.get('status')=='uncertain' and isinstance(disposition,dict) and disposition.get('status')=='stopped'

    def _stopped_results(self, extra_job_ids=()):
        """Refuse while a stopped record's prompt is still in a running ComfyUI's in-memory history.

        Stopping that process would discard the only descriptor of a completed result that Resume observation could still
        record. An endpoint that refuses connections with no listener has no history left to lose; any other failure is unknown.
        `extra_job_ids` (GPU lease only, #979) adds the stale uncertain records the lease exempted from `_local_work`."""
        # primary-comfy-args imports the static launcher helpers without the repo package path.
        from studio_workflow.privacy import is_regular
        stopped=[job for job in list(self.studio.jobs.values()) if self._stopped_record(job) or (job.get('status')=='uncertain' and job.get('id') in extra_job_ids)]
        if not stopped:return
        # A backend with no listening socket has no in-memory history to lose; ask the process table once per profile.
        live=[profile for profile in self.profiles.values() if self.process(profile) is not None]
        for job in stopped:
            for prompt_id in job.get('prompt_ids') or []:
                if type(prompt_id) is not str or not prompt_id:continue
                for profile in live:
                    try:history=self.request(profile,'/history/'+quote(prompt_id,safe=''))
                    except OSError as exc:
                        raise ValueError('ComfyUI history is unknown for '+profile['name']+'; existing processes were preserved') from exc
                    if not isinstance(history,dict):raise ValueError('ComfyUI history is unknown for '+profile['name']+'; existing processes were preserved')
                    if prompt_id in history:
                        subject='Job '+str(job.get('id',''))[:8] if is_regular(job) else 'Private work'
                        raise ValueError(subject+' has a result in '+profile['name']+"'s history; resume its observation before switching")

    @staticmethod
    def configured_reserve(value):
        if value=='auto':return 'auto'
        if isinstance(value,bool) or not isinstance(value,(int,float,str)):raise ValueError('primary_reserve_vram must be "auto" or a number of GiB')
        try:number=float(value)
        except ValueError:raise ValueError('primary_reserve_vram must be "auto" or a number of GiB') from None
        if not 0<=number<=12:raise ValueError('primary_reserve_vram must be between 0 and 12 GiB')
        return number

    @staticmethod
    def launch_reserve(target, exclude_pids=()):
        """The --reserve-vram decision for one launch: the configured number, else what other processes hold on the GPU.

        `exclude_pids` drops backends this switch just stopped, whose counters can lag their exit."""
        if target.get('reserve_vram','auto')!='auto':return {'reserve_gib':float(target['reserve_vram']),'basis':'configured','others_bytes':None,'adapter':None,'unknown_reason':None}
        return gpu_memory.launch_reserve_gib(exclude_pids=exclude_pids)

    @staticmethod
    def primary_argv(target, reserve=None):
        reserve=reserve or BackendManager.launch_reserve(target)
        argv=[target['python'],'-s',target['entry'],'--windows-standalone-build','--disable-auto-launch','--disable-api-nodes','--preview-method','latent2rgb','--listen','127.0.0.1','--port',str(target['port']),'--reserve-vram',format(reserve['reserve_gib'],'g')]
        if target.get('disable_pinned_memory') is True:argv.append('--disable-pinned-memory')
        if target.get('vram_guard') is True and VRAM_GUARD_PATHS.is_file():argv+=['--extra-model-paths-config',str(VRAM_GUARD_PATHS)]
        return argv

    @staticmethod
    def launch_env(target):
        """Child environment for one launch, or None to inherit Studio's environment unchanged.

        Only the primary launch gets a copy of os.environ, so Studio's own environment is never modified:
        it adds GPU_RESOURCE_CACHE_SIZE, or, when configured off, drops one inherited from Studio's
        environment. Every other backend keeps Popen's inherit-by-default behaviour exactly as before."""
        if target.get('id')!='primary':return None
        env=dict(os.environ)
        if target.get('gpu_resource_cache_size') is False:env.pop('GPU_RESOURCE_CACHE_SIZE',None)
        else:env['GPU_RESOURCE_CACHE_SIZE']=PRIMARY_GPU_RESOURCE_CACHE_SIZE
        return env

    @staticmethod
    def matches_configured_process(profile, executable, argv, cwd):
        if Path(executable).resolve()!=Path(profile['python']).resolve():return False
        # The entry must be the executed script, not a later .py argument to another command.
        args=list(argv[1:])
        while args and args[0] in ('-s','-u','-B','-E','-I','-O','-OO'):args.pop(0)
        if not args or not isinstance(args[0],str) or args[0].startswith('-'):return False
        if (Path(cwd)/args.pop(0)).resolve()!=Path(profile['entry']).resolve():return False
        argv=args
        if profile['id']=='primary':
            try:return argv.count('--listen')==1 and argv.count('--port')==1 and argv[argv.index('--listen')+1]=='127.0.0.1' and argv[argv.index('--port')+1]==str(profile['port'])
            except (ValueError,IndexError):return False
        flag='--install-root' if profile['id']=='hidream' else '--comfy-root'
        expected=Path(profile['root']).parent if profile['id']=='hidream' else Path(profile['root'])
        try:return argv.count(flag)==1 and (Path(cwd)/argv[argv.index(flag)+1]).resolve()==expected.resolve()
        except (ValueError,IndexError):return False

    def process(self, profile):
        import psutil
        candidates=set()
        try:
            for connection in psutil.net_connections(kind='tcp'):
                if connection.status!='LISTEN' or connection.laddr.port!=profile['port']:continue
                if connection.laddr.ip!='127.0.0.1' or not connection.pid:
                    raise ValueError(f"Port {profile['port']} has an unverified listener. Studio will not stop it.")
                candidates.add(connection.pid)
            if len(candidates)>1:raise ValueError('Backend process ownership is ambiguous; all processes preserved')
            for pid in candidates:
                process=psutil.Process(pid)
                if self.matches_configured_process(profile,process.exe(),process.cmdline(),process.cwd()):return process
                raise ValueError(f"Port {profile['port']} is owned by another command. Studio will not stop it.")
        except (psutil.NoSuchProcess,psutil.AccessDenied) as exc:
            raise ValueError('Backend process ownership could not be verified; retry after inspecting the runtime') from exc
        return None

    def configured_processes(self, profile):
        """Find exact configured launch commands even before they bind their fixed port."""
        import psutil
        matches=[]
        for process in psutil.process_iter():
            try:
                name=process.name()
            except psutil.NoSuchProcess:continue
            except psutil.AccessDenied:
                # Without even a name, this process could be the configured launcher.
                raise ValueError('A process identity could not be read while checking the configured backend; no recovery launch was authorized')
            if not isinstance(name,str) or not name:
                name=self.windows_process_name(process.pid)
                if not name:raise ValueError('A process name could not be read while checking the configured backend; no recovery launch was authorized')
            if Path(name).stem.casefold()!=Path(profile['python']).stem.casefold():continue
            try:
                if self.matches_configured_process(profile,process.exe(),process.cmdline(),process.cwd()):matches.append(process)
            except psutil.NoSuchProcess:continue
            except psutil.AccessDenied as exc:
                # A protected Python process can be our launcher before it has bound its port, unless it provably is not.
                if self.foreign_python(profile,process):continue
                raise ValueError('A candidate configured Python process could not be verified; no recovery launch was authorized') from exc
        return matches

    @staticmethod
    def foreign_python(profile, process):
        """True only when a protected Python process is provably not our launcher: another user owns it (the Studio
        launches as its own user), or its executable is not the configured Python. 5 Nov 2026: Python processes of a
        Codex sandbox user denied their command lines, and every recovery restart was refused with 409."""
        import psutil
        try:
            owner=process.username()
        except psutil.NoSuchProcess:return True
        except (psutil.AccessDenied,OSError):owner=None
        if isinstance(owner,str) and owner.strip():
            # Failure to inspect Studio is not evidence that the candidate exited.
            try:own=psutil.Process().username()
            except (psutil.NoSuchProcess,psutil.AccessDenied,OSError):own=None
            if isinstance(own,str) and own.strip() and owner.casefold()!=own.casefold():return True
        try:
            exe=process.exe()
            # A blank or relative answer proves nothing: it would resolve against the Studio's own directory.
            return isinstance(exe,str) and os.path.isabs(exe) and Path(exe).resolve()!=Path(profile['python']).resolve()
        except psutil.NoSuchProcess:return True
        except (psutil.AccessDenied,OSError,ValueError):return False

    @staticmethod
    def windows_process_name(pid):
        """Read one protected Windows process name without trusting psutil's blank fields.

        Windows' own process list answers in milliseconds and needs no rights to the process. 27 Dec 2026: the PowerShell
        this used took 24 to 27 s to start on a busy processor, past its 2 s limit, and every launch was refused."""
        if os.name!='nt' or not isinstance(pid,int) or pid<=0:return None
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.CreateToolhelp32Snapshot.argtypes=[wintypes.DWORD,wintypes.DWORD];kernel.CreateToolhelp32Snapshot.restype=wintypes.HANDLE
        kernel.CloseHandle.argtypes=[wintypes.HANDLE]
        for step in (kernel.Process32FirstW,kernel.Process32NextW):step.argtypes=[wintypes.HANDLE,ctypes.POINTER(_ProcessEntry)];step.restype=wintypes.BOOL
        snapshot=kernel.CreateToolhelp32Snapshot(2,0)  # TH32CS_SNAPPROCESS
        if snapshot is None or snapshot==ctypes.c_void_p(-1).value:return None
        try:
            entry=_ProcessEntry();entry.dwSize=ctypes.sizeof(entry);more=kernel.Process32FirstW(snapshot,ctypes.byref(entry))
            while more:
                if entry.th32ProcessID==pid:return entry.szExeFile.strip() or None
                more=kernel.Process32NextW(snapshot,ctypes.byref(entry))
            return None
        finally:kernel.CloseHandle(snapshot)

    def launch_recovery(self, profile, on_spawn=None):
        """Launch exactly one selected profile without switching or stopping any process.

        When ``on_spawn`` is callable it is invoked with the launched PID
        immediately after spawn and before pidfile work, so a caller can attest
        the exact process this invocation started for later reconciliation."""
        identifier=profile['id'];stamp=time.strftime('%Y%m%d-%H%M%S')+'-recovery';logs=self.studio.root/'.runtime/backends';logs.mkdir(parents=True,exist_ok=True)
        if identifier=='primary':
            self.last_launch_reserve=dict(self.launch_reserve(profile),recorded_at=time.time(),profile=identifier);argv=self.primary_argv(profile,self.last_launch_reserve)
        elif identifier=='hidream':argv=[profile['python'],'-s',profile['entry'],'--install-root',str(Path(profile['root']).parent)]
        else:argv=[profile['python'],'-s',profile['entry'],'--comfy-root',profile['root']]
        env=self.launch_env(profile)
        with (logs/(stamp+'-out.log')).open('w') as out,(logs/(stamp+'-error.log')).open('w') as err:
            launched=subprocess.Popen(argv,cwd=profile['root'],stdout=out,stderr=err,env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            if callable(on_spawn):
                on_spawn(launched.pid)
        if identifier=='primary':Path(profile['pidfile']).write_text(str(launched.pid))
        return launched.pid

    def _idle(self, profile, allow_offline=False):
        try:queue=self.request(profile,'/queue')
        except OSError as exc:
            # HTTP errors and inaccessible listeners are not evidence of absence, nor is a timeout while something listens.
            # A refusal is, and so is a timeout with no listening socket at all: Windows answers a closed loopback port only
            # after ~2 s of SYN retries (2.05 s measured 23 Sep 2026), past the probe timeout.
            if allow_offline and (connection_refused(exc) or timed_out(exc)) and self.process(profile) is None:return False
            raise ValueError('ComfyUI queue state is unknown for '+profile['name']+'; existing processes were preserved') from exc
        queue_is_idle(queue)
        return True

    def _check_retained_startup(self):
        """A previously launched process can still be loading before it binds its port."""
        operation=self.operation or {}
        if operation.get('status') not in ('failed','interrupted'):return
        pid=operation.get('preserved_pid',operation.get('pid'));profile=self.profiles.get(operation.get('target'))
        if not isinstance(pid,int) or not profile:return
        import psutil
        try:
            process=psutil.Process(pid)
            if not self.matches_configured_process(profile,process.exe(),process.cmdline(),process.cwd()):return
            listener=self.process(profile)
            if listener is None or listener.pid!=pid:
                raise ValueError('A retained startup process is still alive without a verified listener. Inspect it before switching again.')
            self._idle(profile)
        except psutil.NoSuchProcess:return
        except psutil.AccessDenied as exc:raise ValueError('Cannot inspect the retained startup process; no new backend will be launched') from exc

    def _check_startup_processes(self):
        """A refused port is not evidence that its configured launcher is absent."""
        listeners={}
        for profile in self.profiles.values():
            processes=self.configured_processes(profile)
            if not processes:continue
            listener=self.process(profile)
            identity=(listener.pid,listener.create_time()) if listener else None
            if len(processes)!=1 or identity!=(processes[0].pid,processes[0].create_time()):
                raise ValueError(profile['name']+' has a configured startup process without a unique matching listener. '
                                 'Existing processes were preserved; inspect startup before switching explicitly.')
            listeners[profile['id']]=listener
        return listeners

    def switch(self, identifier):
        if not isinstance(identifier,str) or identifier not in self.profiles:raise ValueError('Unknown backend')
        if not self.available(self.profiles[identifier]):raise ValueError('This environment is not installed completely. '+self.readiness(self.profiles[identifier])['message'])
        with self.studio.lock:
            if self.busy:raise ValueError('A backend switch is already running; follow its current status')
            self._admit_shared()
            # A switch launches a backend; while another local GPU tenant holds the lease that is refused (409 gpu_leased).
            lease=getattr(self.studio,'gpu_lease',None)
            if lease:lease.require_available()
            if self._local_work():raise ValueError('Finish or reconcile active Studio work before switching backends')
            self._check_retained_startup()
            self._check_startup_processes()
            # Check every endpoint, including work submitted directly through ComfyUI.
            for profile in self.profiles.values():self._idle(profile,allow_offline=True)
            self._stopped_results()
            self._begin_switch(identifier)
        try:threading.Thread(target=self._switch,args=(identifier,),daemon=True,name='studio-backend-switch').start()
        except Exception as exc:
            with self.studio.lock:
                try:
                    self.operation.update(status='failed',finished_at=time.time(),message='Switch worker did not start: '+str(exc)[:300]);self._save()
                finally:self.busy=False;self._owned_operation=None
            raise
        return self.snapshot()

    def _switch(self, identifier):
        launched=None
        try:
            with self.studio.lock:self._state.check_owned(self._state_snapshot,self._owned_operation)
            target=self.profiles[identifier]
            if not self.available(target):raise ValueError(self.readiness(target)['message'])
            with self.studio.lock:
                if self._local_work():raise ValueError('New Studio work arrived; reconcile it before switching')
            # Preflight every process before any destructive action. A foreign target
            # must not be discovered only after stopping the healthy current backend.
            observed={}
            for key,profile in self.profiles.items():
                self._idle(profile,allow_offline=True)
                process=self.process(profile)
                observed[key]=(process.pid,process.create_time()) if process else None
            self._check_startup_processes()
            for key,profile in self.profiles.items():
                if key==identifier:continue
                process=self.process(profile)
                if not process:
                    if observed[key] is not None:raise ValueError('Backend process changed during preflight; retry explicitly')
                    continue
                if observed[key]!=(process.pid,process.create_time()):raise ValueError('Backend process changed during preflight; all remaining processes preserved')
                # Recheck just before termination; only this verified, idle local process is stopped.
                self._idle(profile)
                self._check_startup_processes()
                stopped={'profile':key,'pid':process.pid,'created_at':process.create_time(),'matched_entry':profile['entry']}
                with self.studio.lock:
                    self.operation.setdefault('stopped_processes', []).append(stopped)
                    self.operation.update(phase='stopping',message='Stopping idle '+profile['name']);self._save()
                process.terminate();process.wait(timeout=15)
            owned=self.process(target)
            if owned and observed[identifier]!=(owned.pid,owned.create_time()):raise ValueError('Target process changed during preflight; retry explicitly')
            if not owned:
                if observed[identifier] is not None:raise ValueError('Target process disappeared during preflight; retry explicitly')
                with self.studio.lock:self.operation['message']='Starting '+target['name'];self._save()
                verified_listeners=self._check_startup_processes()
                # The startup scan may have verified a target listener after the
                # earlier preflight observation. Reuse it instead of launching a
                # second configured process from the stale `owned` snapshot.
                owned=verified_listeners.get(identifier)
                if not owned:
                    stamp=time.strftime('%Y%m%d-%H%M%S')+'-'+self.operation['id'];logs=self.studio.root/'.runtime/backends';logs.mkdir(parents=True,exist_ok=True);env=None
                    if identifier=='primary':
                        stopped=[p['pid'] for p in self.operation.get('stopped_processes',[])]
                        reserve=dict(self.launch_reserve(target,stopped),recorded_at=time.time(),profile=identifier,stopped_pids=stopped)
                        argv=self.primary_argv(target,reserve);env=self.launch_env(target)
                        with self.studio.lock:self.last_launch_reserve=reserve;self.operation['launch_reserve']=reserve
                    elif identifier=='hidream':argv=[target['python'],'-s',target['entry'],'--install-root',str(Path(target['root']).parent)]
                    else:argv=[target['python'],'-s',target['entry'],'--comfy-root',target['root']]
                    with (logs/(stamp+'-out.log')).open('w') as out,(logs/(stamp+'-error.log')).open('w') as err:
                        with self.studio.lock:self.operation.update(phase='launch-intent',log_directory=str(logs));self._save()
                        launched=subprocess.Popen(argv,cwd=target['root'],stdout=out,stderr=err,env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                    with self.studio.lock:self.operation.update(pid=launched.pid,phase='launched');self._save()
                    if identifier=='primary':Path(target['pidfile']).write_text(str(launched.pid))
                    for _ in range(120):
                        if launched.poll() is not None:raise ValueError('The selected runtime exited during startup; inspect its saved log')
                        try:
                            if endpoint_ready(self.request(target,'/system_stats')):break
                        except (OSError,ValueError):pass
                        time.sleep(1)
                    else:raise ValueError('Runtime startup timed out; no generation was submitted')
            # Reusing an existing listener also requires a healthy, idle endpoint.
            if not endpoint_ready(self.request(target,'/system_stats')):raise ValueError('Target endpoint is not ready')
            self._idle(target)
            if launched:
                listener=self.process(target)
                if listener is None or listener.pid!=launched.pid:raise ValueError('Ready endpoint does not belong to the launched process; inspect retained runtime')
            with self.studio.lock:
                activation=self._prepare_activation(identifier)
                self.operation.update(status='completed',finished_at=time.time(),message=target['name']+' endpoint is ready. Model inference was not checked; no generation submitted.');self._save(active=identifier)
                self._apply_activation(activation)
        except backend_state.StateError as exc:
            with self.studio.lock:self._state_failed(exc)
        except Exception as exc:
            # A timed-out launcher may already be accepting direct ComfyUI jobs.
            # Never terminate it blindly during cleanup or silently restart the old family.
            preserved=launched and launched.poll() is None
            with self.studio.lock:
                if preserved:self.operation.update(preserved_pid=launched.pid,recovery='Inspect the retained runtime and queue, then switch explicitly. No automatic retry.')
                if launched is None and self.operation.get('phase')=='launch-intent':self.operation['inspection_required']=True
                self.operation.update(status='failed',finished_at=time.time(),message=str(exc)[:500])
                try:self._save()
                except backend_state.StateError:pass
        finally:
            with self.studio.lock:self.busy=False;self._owned_operation=None
