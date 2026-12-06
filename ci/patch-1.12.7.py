from pathlib import Path

def edit(path, old, new, n=1):
    p=Path(path);s=p.read_text();assert s.count(old)==n,(path,old[:120],s.count(old));p.write_text(s.replace(old,new))

edit('vk_session.py','self.mix_search_cache={}', 'self.mix_search_cache={}; self.recovery_choices={}; self.prepare_deadline=None',2)
edit('vk_session.py',"        try:\n            with req.build_opener(NoRedirect()).open(r,timeout=10) as res:",'''        timeout=10
        if self.prepare_deadline is not None:
            timeout=min(timeout,self.prepare_deadline-time.monotonic())
            if timeout<=0:raise RuntimeError('Подготовка следующего трека отложена')
        try:
            with req.build_opener(NoRedirect()).open(r,timeout=timeout) as res:''')
edit('vk_session.py', '''        if len(found) != 1:
            if found and any(k in self.blocked for k in found):
                raise RuntimeError('VK ограничил воспроизведение подходящей записи. Откройте официальный плеер.')
            if found:raise RuntimeError('Найдено несколько совпадающих записей VK. Выберите трек из актуального поиска.')
            return None
        current = next(iter(found.values()))''','''        if any(k in self.blocked for k in found):
            raise RuntimeError('VK ограничил воспроизведение подходящей записи. Откройте официальный плеер.')
        if not found:return None
        # An exact duration is stronger than a match within the +/- 3s tolerance.
        exact={k:t for k,t in found.items() if asint(t.get('dur'))==duration}
        if exact:found=exact
        if len(found)>1:
            streams=[self.streams.get(k) for k in found]
            # Different catalog IDs may point to exactly the same current audio.
            if all(self.fresh(s) for s in streams) and all(s==streams[0] for s in streams):
                found={min(found):found[min(found)]}
            else:
                if len(self.recovery_choices)>=32:self.recovery_choices.clear()
                self.recovery_choices[self.recovery_key(track)]=(time.monotonic(),list(found.values())[:20])
                raise RuntimeError('Найдено несколько совпадающих записей VK. Выберите запись для воспроизведения.')
        current = next(iter(found.values()))''')
edit('vk_session.py',"        if cmd=='resolve':\n",'''        if cmd=='choices':
            track=a.get('track') or {}
            if str(track.get('id','')) in self.blocked:return []
            stamp,rows=self.recovery_choices.get(self.recovery_key(track),(0,[]))
            if time.monotonic()-stamp>120 or any(t['id'] in self.blocked for t in rows):return []
            return rows
        if cmd=='prepare':
            # Same signed-in resolver, bounded best-effort warmup; no URLs returned to UI.
            self.prepare_deadline=time.monotonic()+3
            try:
                self.dispatch('resolve',{'track':a.get('track'),'trackRecovery':True})
                return True
            except (RuntimeError,ValueError):return False
            finally:self.prepare_deadline=None
        if cmd=='resolve':
''')
edit('vk_session.py', '''    def call(self,cmd,args=None):
        with self.lock:
''','''    def call(self,cmd,args=None):
        if cmd=='prepare':
            if not self.lock.acquire(blocking=False):return False
            try:
                if self.proc is None or self.proc.poll() is not None:return False
                return self._call(cmd,args)
            finally:self.lock.release()
        return self._call(cmd,args)
    def _call(self,cmd,args=None):
        with self.lock:
''')
edit('vk_session.py',"('status','my','playlist','playlists','search','resolve','library_info')", "('status','my','playlist','playlists','search','resolve','choices','prepare','library_info')")
edit('app.py',"'vk_search','vk_resolve','vk_library_info'", "'vk_search','vk_resolve','vk_choices','vk_prepare','vk_library_info'")
edit('web/index.html','let directPlayer = null;', '''let directPlayer = null;
let prepareTimer=null, prepareBusy=false, prepareLateSeq=-1;
function prepareNext(seq){
  clearTimeout(prepareTimer);
  if(shuffle||repeat==='one'||!playing||desktopSleepEnd)return;
  const list=queue, index=qi+1<list.length?qi+1:repeat==='all'?0:-1;
  const target=list[index];if(target?.src!=='vk')return;
  prepareTimer=setTimeout(async()=>{
    if(prepareBusy||seq!==playSeq||queue!==list||queue[index]!==target||!playing||playPending||waveLoading||shuffle||repeat==='one'||desktopSleepEnd)return;
    prepareBusy=true;
    try{await inv('vk_prepare',{track:target});}catch{}finally{prepareBusy=false;}
  },1200);
}
async function chooseVkRecording(it,i,seq){
  try{
    const rows=await inv('vk_choices',{track:it});
    if(seq!==playSeq||queue[i]!==it)return;
    if(!Array.isArray(rows)||!rows.length){toast('Список устарел. Повторите поиск трека.');return;}
    openDialog('Выберите запись VK',h('div',{},
      h('p',{className:'muted',textContent:'Название и исполнитель совпадают, но это разные записи каталога. Выбор изменит только текущую очередь.'}),
      ...rows.map(t=>h('div',{className:'row'},btn(t.title+' — '+t.artist+' · '+fmt(t.dur)+' · '+t.id,()=>{
        if(seq!==playSeq||queue[i]!==it)return;
        closeDlg();queue[i]=t;playAt(i);
      }))),btn('Закрыть',closeDlg)));
  }catch(e){if(seq===playSeq)toastErr(e);}
}''')
edit('web/index.html','  let it = queue[i]; if (!it) return;', '  clearTimeout(prepareTimer);\n  let it = queue[i]; if (!it) return;')
edit('web/index.html',"    if (waveModes.includes(waveActive)) waveDiagnostic('playing',waveActive,skipped);", "    if (waveModes.includes(waveActive)) waveDiagnostic('playing',waveActive,skipped);\n    prepareNext(seq);")
edit('web/index.html', '    progress(va.currentTime * 1000, durMs);', '''    progress(va.currentTime * 1000, durMs);
    if(playing&&!playPending&&!va.paused&&durMs-va.currentTime*1000>4000&&durMs-va.currentTime*1000<20000&&prepareLateSeq!==playSeq){
      prepareLateSeq=playSeq;prepareNext(playSeq);
    }''')
edit('web/index.html',"          btn('Повторить', ()=>{closeDlg();playAt(i);}),", "          it.src==='vk' && /несколько совпадающих записей/i.test(message) ? btn('Выбрать запись',()=>chooseVkRecording(it,i,seq),'ac') : null,\n          btn('Повторить', ()=>{closeDlg();playAt(i);}),")
edit('tests/test_catalog.py',"    if kind=='duration':a[5]=150", "    if kind=='ambiguous':b[12]['audio_streams'][0]['url']='https://cdn.vkuseraudio.net/other.mp3'\n    if kind=='duration':a[5]=150")
edit('tests/test_catalog.py',' def test_wave_rejects_ambiguous_wrong_duration_and_restricted_matches(self):',''' def test_recovery_collapses_identical_stream_duplicates(self):
  c=self.client();a=self.sample();b=self.sample();b[0]=24
  c.al=lambda *args:[None,{'playlists':[{'title':'Все треки','list':[a,b]}]}]
  old={'id':'7_999','title':'Test & Track','artist':'Artist','dur':90000}
  self.assertEqual(c.dispatch('resolve',{'track':old,'trackRecovery':True})['resolvedTrack']['id'],'7_23')
 def test_recovery_prefers_exact_duration(self):
  c=self.client();a=self.sample();b=self.sample();b[0]=24;b[5]=92;b[12]['audio_streams'][0]['url']='https://cdn.vkuseraudio.net/other.mp3'
  c.al=lambda *args:[None,{'playlists':[{'title':'Все треки','list':[b,a]}]}]
  old={'id':'7_999','title':'Test & Track','artist':'Artist','dur':90000}
  self.assertEqual(c.dispatch('resolve',{'track':old,'trackRecovery':True})['resolvedTrack']['id'],'7_23')
 def test_recovery_choices_are_metadata_only_and_recheck_denial(self):
  c=self.client();a=self.sample();b=self.sample();b[0]=24;b[12]['audio_streams'][0]['url']='https://cdn.vkuseraudio.net/other.mp3'
  c.al=lambda *args:[None,{'playlists':[{'title':'Все треки','list':[a,b]}]}]
  old={'id':'7_999','title':'Test & Track','artist':'Artist','dur':90000}
  with self.assertRaisesRegex(RuntimeError,'несколько'):c.dispatch('resolve',{'track':old,'trackRecovery':True})
  rows=c.dispatch('choices',{'track':old});self.assertEqual({t['id'] for t in rows},{'7_23','7_24'});self.assertNotIn('mp3',json.dumps(rows))
  c.blocked.add('7_24');self.assertEqual(c.dispatch('choices',{'track':old}),[])
 def test_prepare_warms_resolver_and_does_not_expose_url(self):
  c=self.client();old={'id':'7_999','title':'Test & Track','artist':'Artist','dur':90000}
  self.assertIs(c.dispatch('prepare',{'track':old}),True);self.assertIsNone(c.prepare_deadline)
  c.al=lambda *args:self.fail('prepared track should already be cached')
  self.assertEqual(c.dispatch('resolve',{'track':old,'trackRecovery':True})['resolvedTrack']['id'],'7_23')
  c.blocked.add(old['id']);self.assertIs(c.dispatch('prepare',{'track':old}),False)
 def test_wave_rejects_ambiguous_wrong_duration_and_restricted_matches(self):''')
for name in ['web/index.html','app.py','src-tauri/src/main.rs','src-tauri/Cargo.toml','src-tauri/tauri.conf.json','build-appimage.sh','start.sh','tests/ui_check.py']:
    p=Path(name);s=p.read_text();assert '1.12.6' in s,name;p.write_text(s.replace('1.12.6','1.12.7'))
