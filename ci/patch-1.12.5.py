from pathlib import Path

def edit(path, old, new, n=1):
    p=Path(path);s=p.read_text();assert s.count(old)==n,(path,old[:120],s.count(old));p.write_text(s.replace(old,new))

# Cache only successful mix metadata, never cookies/URLs, bounded to this session.
edit('vk_session.py','self.recovery_cache={}','self.recovery_cache={}; self.mix_search_cache={}',2)
edit('vk_session.py',"            if not q:return []\n            p=self.al('section'",'''            if not q:return []
            mix=a.get('mixPlayable') is True
            def eligible(tracks):
                return [t for t in tracks if t['id'] not in self.blocked and (self.fresh(self.streams.get(t['id'])) or t['id'] in self.reload_ids)]
            cache_key=q.casefold()
            if mix and cache_key in self.mix_search_cache:
                stamp, rows=self.mix_search_cache[cache_key]
                if time.monotonic()-stamp<45:
                    ready=eligible(rows)
                    if ready:return ready
                self.mix_search_cache.pop(cache_key,None)
            p=self.al('section' ''')
edit('vk_session.py',"p=self.al('section' ,", "p=self.al('section',")
edit('vk_session.py', '''                if a.get('mixPlayable') is True:
                    # No URLs or renewal metadata are exposed to the UI. Only
                    # current results with service-provided playback data qualify.
                    tracks=[t for t in tracks if t['id'] not in self.blocked and (self.fresh(self.streams.get(t['id'])) or t['id'] in self.reload_ids)]''','''                if mix:
                    # Cache only successful metadata, re-check current rights/expiry on every hit.
                    tracks=eligible(tracks)
                    if tracks:
                        if len(self.mix_search_cache)>=32:self.mix_search_cache.clear()
                        self.mix_search_cache[cache_key]=(time.monotonic(),tracks)
'''.rstrip())
edit('web/vk-mix.js', '  const api={playlists,collect,smart,seeds,queries,unavailable};', '''  async function buildCatalog(db,search,active=()=>true,onError=()=>{}){
    const catalog=[];let completed=0;
    for(const q of queries(db)){
      if(!active())return [];
      try{const rows=await search(q);if(!active())return [];if(Array.isArray(rows))catalog.push(...rows);completed++;}
      catch(e){if(!active())return [];onError(e);if(!catalog.length||/HTTP (?:30[12378]|401|403|429)|войдите|ограничил|не разрешил/i.test(String(e?.message||e)))throw e;break;}
      const ranked=smart(db,{currentOnly:true},catalog);
      if(completed>=2&&ranked.length>=24&&new Set(ranked.flatMap(artistKeys)).size>=3)return ranked;
    }
    return active()?smart(db,{currentOnly:true},catalog):[];
  }
  const api={playlists,collect,smart,seeds,queries,unavailable,buildCatalog};''')
edit('web/index.html','    const w = await mixWave();','    const w = await mixWave(()=>request===waveRequest&&previousQueue===queue);')
edit('web/index.html', '''async function mixWave() {
  const catalog=[];
  if(vkLogged){
    for(const q of VKLocalMix.queries(db)){
      try{const tracks=await inv('vk_search',{q,mixPlayable:true});if(Array.isArray(tracks))catalog.push(...tracks);}
      catch(e){logErr('smartMixSearch',e);if(!catalog.length)throw e;break;}
    }
    const tracks=VKLocalMix.smart(db,{currentOnly:true},catalog);
    waveDiagnostic('catalog','mix',tracks.length);
    if(tracks.length)return tracks;
  }
  return await fallbackMix();
}''','''async function mixWave(active=()=>true) {
  if(vkLogged){
    const tracks=await VKLocalMix.buildCatalog(db,q=>inv('vk_search',{q,mixPlayable:true}),active,e=>logErr('smartMixSearch',e));
    if(!active())return [];
    waveDiagnostic('catalog','mix',tracks.length);
    if(tracks.length)return tracks;
  }
  return active()?await fallbackMix():[];
}''')
edit('web/direct-player.js','this.timeout=opts.timeout||20000;','this.resolveTimeout=opts.resolveTimeout??opts.timeout??90000;this.mediaTimeout=opts.mediaTimeout??opts.timeout??20000;')
edit('web/direct-player.js',"      const j=this.job;this.job=null;this.state='idle';\n      if(j)","      const j=this.job;this.job=null;this.state='idle';\n      if(!j&&!this.audio.getAttribute?.('src')&&!this.audio.src)return;\n      if(j)")
edit('web/direct-player.js','let cancel, rejectStart, timer, started=false, hls=null, done=false;','let cancel, rejectStart, timer, started=false, hls=null, done=false, playRequested=false;')
edit('web/direct-player.js',"timer=setTimeout(()=>reject(new Error(this.state==='resolving'?'Сервис не ответил на запрос аудиопотока.':'Аудиопоток не начал воспроизведение вовремя.')),this.timeout);", "timer=setTimeout(()=>reject(new Error('Сервис не ответил на запрос аудиопотока.')),this.resolveTimeout);")
edit('web/direct-player.js',"const url=sourceURL(r?.url);this.state='loading';a.addEventListener('error',onError);", "const url=sourceURL(r?.url);clearTimeout(timer);this.state='loading';a.addEventListener('error',onError);timer=setTimeout(()=>reject(new Error('Аудиопоток не начал воспроизведение вовремя.')),this.mediaTimeout);")
edit('web/direct-player.js','const play=async()=>{if(this.job!==j)return;try{','const play=async()=>{if(this.job!==j||playRequested)return;playRequested=true;try{')
edit('web/index.html',"const saveDb = () => { desktopPinned(); clearTimeout(dbt); dbt = setTimeout(() => inv('db_set', { db }), 500); };", "const saveDb = (refreshPinned=true) => { if(refreshPinned)desktopPinned(); clearTimeout(dbt); dbt = setTimeout(() => {inv('db_set', { db }).catch(e=>logErr('saveDb',e));}, 500); };")
edit('web/index.html',"inv('log_ui', { level: 'error', message: where + ': ' + (e && e.message ? e.message : e) });", "inv('log_ui', { level: 'error', message: where + ': ' + (e && e.message ? e.message : e) }).catch(()=>{});")
edit('web/index.html',"inv('log_ui', { level: kind === 'err' ? 'error' : 'toast', message: String(m) });", "inv('log_ui', { level: kind === 'err' ? 'error' : 'toast', message: String(m) }).catch(()=>{});")
edit('web/index.html',"  const k = cur ? key(cur) : '';\n  document.querySelectorAll('[data-k]').forEach((e) => { e.classList.toggle('on', e.classList.contains('it') && e.dataset.k === k); const hb = e.querySelector('.heart'); if (hb) hb.classList.toggle('on', db.likes.includes(e.dataset.k)); });", "  const k = cur ? key(cur) : '', likes=new Set(db.likes);\n  document.querySelectorAll('[data-k]').forEach((e) => { e.classList.toggle('on', e.classList.contains('it') && e.dataset.k === k); const hb = e.querySelector('.heart'); if (hb) hb.classList.toggle('on', likes.has(e.dataset.k)); });")
edit('web/index.html',"  const seq = ++playSeq, previous = cur; playPending=seq;waveInterrupted=false; qi = i; cur = it; playing = false; renderBar(); stopWeb();\n  try {", "  if(waveLoading){++waveRequest;waveLoading=false;}\n  const seq = ++playSeq, previous = cur; playPending=seq;waveInterrupted=false; qi = i; cur = it; playing = false;\n  try {\n    renderBar();stopWeb();")
edit('web/index.html',".slice(0,60); saveDb(); renderBar();", ".slice(0,60); saveDb(false); renderBar();")
edit('web/index.html',"if (a) $('cover').src = a;", "if (a&&$('cover').getAttribute('src')!==a) $('cover').src = a;")
edit('web/index.html',"if (a) { cov.src = a; cov.hidden", "if (a) { if(cov.getAttribute('src')!==a)cov.src = a; cov.hidden")
edit('web/index.html',"if (cur && WEB.includes(cur.src) && !waveInterrupted && !va.paused) { playing = true; renderBar(); }", "if (cur && WEB.includes(cur.src) && !playPending && !waveInterrupted && !va.paused && !playing) { playing = true; renderBar(); }")
edit('web/index.html',"if (cur && WEB.includes(cur.src) && !va.ended) { playing = false; renderBar(); }", "if (cur && WEB.includes(cur.src) && !playPending && va.paused && !va.ended && playing) { playing = false; renderBar(); }")
edit('web/index.html',"if (cur && WEB.includes(cur.src)) next(true);", "if (cur && WEB.includes(cur.src) && !playPending && va.ended) next(true);")
edit('web/index.html',"  setInterval(async () => {\n    if (!cur) return;\n    try {\n      if (cur.src === 'local')", "  let pollBusy=false;\n  setInterval(async () => {\n    if (!cur||pollBusy||playPending||!['local','spotify'].includes(cur.src)) return;\n    const seq=playSeq;pollBusy=true;\n    try {\n      if (cur.src === 'local')")
edit('web/index.html',"const s = await inv('pl_state'); playing", "const s = await inv('pl_state'); if(seq!==playSeq)return;pollErr=0; playing")
edit('web/index.html',"const s = await inv('sp_now'); if (!s) return; playing", "const s = await inv('sp_now'); if (!s||seq!==playSeq) return;pollErr=0; playing")
edit('web/index.html',"    } catch (e) { if (++pollErr < 3) logErr('poll', e); }\n  }, 400);", "    } catch (e) { if (++pollErr < 3) logErr('poll', e); }finally{pollBusy=false;}\n  }, 400);")
edit('web/linux.js',"  let graph=null;", "  let graph=null,curveCrush=null;")
edit('web/linux.js',"    const curve=new Float32Array(4096),steps=Math.pow(2,Math.max(3,16-fx.crush));\n    for(let i=0;i<curve.length;i++){const x=i/(curve.length-1)*2-1;curve[i]=fx.crush?Math.round(x*steps)/steps:x;}\n    shape.curve=curve;", "    if(curveCrush!==fx.crush){\n      const curve=new Float32Array(4096),steps=Math.pow(2,Math.max(3,16-fx.crush));\n      for(let i=0;i<curve.length;i++){const x=i/(curve.length-1)*2-1;curve[i]=fx.crush?Math.round(x*steps)/steps:x;}\n      shape.curve=curve;curveCrush=fx.crush;\n    }")
edit('web/linux.js',"case 'pl_stop':active=false;local.pause();local.removeAttribute('src');local.load();updateGraph();return null;", "case 'pl_stop':if(!active&&!local.getAttribute('src'))return null;active=false;local.pause();local.removeAttribute('src');local.load();updateGraph();return null;")
edit('web/linux.js',"    const response=await fetch('/rpc',{method:'POST',headers:{'Content-Type':'application/json','X-VK-CSRF':secret},body:JSON.stringify({cmd,args}),keepalive:['db_set','cfg_set'].includes(cmd)&&JSON.stringify(args).length<50000});\n    const body=await response.json();if(!body.ok)throw new Error(body.error||'Ошибка Linux-адаптера');return body.value;", "    const payload=JSON.stringify({cmd,args});let response,body;\n    try{response=await fetch('/rpc',{method:'POST',headers:{'Content-Type':'application/json','X-VK-CSRF':secret},body:payload,keepalive:['db_set','cfg_set'].includes(cmd)&&payload.length<50000});body=await response.json();}\n    catch{throw new Error('Локальный сервис не ответил. Повторите действие.');}\n    if(response.ok===false||!body.ok)throw new Error(body.error||'Ошибка Linux-адаптера');return body.value;")
for name in ['web/index.html','app.py','src-tauri/src/main.rs','src-tauri/Cargo.toml','src-tauri/tauri.conf.json','build-appimage.sh','start.sh','tests/ui_check.py']:
    p=Path(name);s=p.read_text();assert '1.12.4' in s,name;p.write_text(s.replace('1.12.4','1.12.5'))
edit('tests/test_catalog.py',' def test_short_metadata_and_unknown_rows(self):',''' def test_mix_search_cache_rechecks_rights_and_session(self):
  c=self.client();calls=[];a=self.sample()
  def fake(act,form):
   calls.append(act);return [None,{'playlists':[{'title':'Все треки','list':[a]}]}]
  c.al=fake;args={'q':'Artist','mixPlayable':True}
  self.assertEqual(len(c.dispatch('search',args)),1)
  self.assertEqual(len(c.dispatch('search',args)),1);self.assertEqual(calls,['section'])
  a[12]={'restricted':True};c.remember([a]);self.assertEqual(c.dispatch('search',args),[])
  self.assertEqual(calls,['section','section'])
  c.set_session('vk.ru','new-session');self.assertFalse(c.mix_search_cache)
 def test_mix_search_cache_expiry(self):
  from unittest.mock import patch
  c=self.client();args={'q':'Artist','mixPlayable':True}
  with patch('vk_session.time.monotonic',return_value=100):c.dispatch('search',args)
  with patch('vk_session.time.monotonic',return_value=146):
   with patch.object(c,'al',wraps=c.al) as al:c.dispatch('search',args);self.assertEqual(al.call_count,1)
 def test_short_metadata_and_unknown_rows(self):''')
p=Path('tests/test_direct_player.js');p.write_text(p.read_text()+'''
test('idle stop does not reset a clean audio element',()=>{const a=new Audio();let loads=0;a.load=()=>loads++;const p=new DirectPlayer(a,Hls);p.stop();p.stop();assert.equal(loads,0);});
test('catalog and media have separate timeout budgets',async()=>{const a=new Audio();const p=new DirectPlayer(a,Hls,{resolveTimeout:500,mediaTimeout:10});await p.start(()=>new Promise(r=>setTimeout(()=>r(stream),30)));assert.equal(p.state,'playing');p.stop();a.play=()=>new Promise(()=>{});await assert.rejects(p.start(()=>stream),/не начал воспроизведение/);});
test('repeated HLS manifest event cannot start twice',async()=>{const a=new Audio(),p=new DirectPlayer(a,Hls);const t=p.start(()=>({...stream,type:'hls'}));await tick();const h=Hls.last;h.emit('manifest');h.emit('manifest');await t;assert.equal(a.plays,1);p.stop();});
''')
p=Path('tests/test_vk_mix.js');p.write_text(p.read_text()+'''
test('catalog stops cancelled requests before further searches',async()=>{let calls=0,active=true;const r=await mix.buildCatalog(db,async()=>{calls++;active=false;return [a];},()=>active);assert.deepEqual(r,[]);assert.equal(calls,1);});
test('catalog stops early after diverse playable pool is ready',async()=>{let calls=0;const pool=Array.from({length:36},(_,i)=>track('9_'+i,['A','B','C'][i%3],{dur:90000}));const r=await mix.buildCatalog(db,async()=>{calls++;return pool;});assert.equal(calls,2);assert(r.length>=24);});
test('catalog does not ignore explicit denial after partial success',async()=>{let calls=0;await assert.rejects(mix.buildCatalog(db,async()=>{if(++calls===1)return [a];throw Error('VK: HTTP 403');}),/403/);});
''')
