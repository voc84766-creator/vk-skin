from pathlib import Path

def edit(path, old, new, n=1):
    p=Path(path); s=p.read_text(); assert s.count(old)==n, (path,old[:100],s.count(old)); p.write_text(s.replace(old,new))

edit('web/index.html','waveRecovery:waveModes.includes(waveActive)','waveRecovery:waveModes.includes(waveActive), trackRecovery:true')
edit('vk_session.py',"a.get('waveRecovery') is True", "(a.get('trackRecovery') is True or a.get('waveRecovery') is True)",2)
edit('vk_session.py', 'self.library_recovery_at=None', 'self.library_recovery_at=None; self.recovery_cache={}',2)
edit('vk_session.py','    def recover_wave_track(self, track, candidates):\n        """Use a current catalog result only for a missing ID in a wave.', '''    @staticmethod
    def recovery_key(track):
        return (str(track.get('id','')),str(track.get('title','')),str(track.get('artist','')),asint(track.get('dur')))
    def recover_wave_track(self, track, candidates):
        """Use a current catalog result only for a missing ID during playback.''')
edit('vk_session.py',"        return {**stream, 'resolvedTrack':current}",'''        if len(self.recovery_cache)>=256:self.recovery_cache.clear()
        self.recovery_cache[self.recovery_key(track)]=(time.monotonic(),current['id'])
        return {**stream, 'resolvedTrack':current}''')
edit('vk_session.py','            if self.fresh(cached):return cached\n','''            if self.fresh(cached):return cached
            # Cache successful, unambiguous recovery for a short time within this session.
            if key not in self.tracks and key not in self.reload_ids and (a.get('trackRecovery') is True or a.get('waveRecovery') is True):
                rk=self.recovery_key(track); hit=self.recovery_cache.get(rk)
                if hit:
                    stamp,target=hit; current=self.tracks.get(target); candidate=self.streams.get(target)
                    if time.monotonic()-stamp<45 and current and target not in self.blocked and self.fresh(candidate):
                        return {**candidate,'resolvedTrack':current}
                    self.recovery_cache.pop(rk,None)
''')
edit('web/index.html','now-f.last>=1000/24','now-f.last>=1000/12')
edit('web/index.html','Math.min(devicePixelRatio||1,1.35,1200/w)','Math.min(devicePixelRatio||1,1,900/w)')
p=Path('web/linux.css');p.write_text(p.read_text()+'\n/* Native desktop: lower-cost ambient rendering, preserve layout and user controls. */\n#v14Ambient{filter:blur(48px) saturate(.9)}\n#stgBg{filter:blur(48px) saturate(1.05)}\n')
edit('web/index.html','    toastErr(e);\n    if (it.src === \'vk\' || it.src === \'ya\') {','''    const message=String(e?.message||e);
    const reason=/ограничил|HTTP 40[13]/i.test(message)?'restricted':/Исходный трек|исходный трек|данные аудиопотока|Данных для обновления/i.test(message)?'catalog_missing':/декодировать|Формат аудио|HLS/i.test(message)?'media_format':/заблокировал запуск/i.test(message)?'autoplay':/не ответил|вовремя|Сеть|Нет связи/i.test(message)?'timeout_network':'other';
    inv('log_ui',{level:'error',reason,source:it.src}).catch(()=>{});
    toastErr(e);
    if (it.src === 'vk' || it.src === 'ya') {''')
edit('app.py',"            if level not in ('info','error','toast'):level='info'\n",'''            if level not in ('info','error','toast'):level='info'
            reason=a.get('reason');source=a.get('source')
            detail=''
            if reason in ('restricted','catalog_missing','media_format','autoplay','timeout_network','other','audio_progress'):
                detail=' reason='+reason
                if source in ('vk','ya','local','au','spotify','yt'):detail+=' source='+source
''')
edit('app.py',"+' '+level+' UI event\\n')","+' '+level+' UI event'+detail+'\\n')")
edit('src-tauri/src/service.rs','Command::new("python3").arg(root.join("app.py"))','Command::new("/usr/bin/python3").arg("-E").env_remove("PYTHONHOME").env_remove("PYTHONPATH").arg(root.join("app.py"))')
for name in ['web/index.html','app.py','src-tauri/src/main.rs','src-tauri/Cargo.toml','src-tauri/tauri.conf.json','build-appimage.sh','start.sh','tests/ui_check.py']:
    p=Path(name);s=p.read_text();assert '1.12.3' in s,name;p.write_text(s.replace('1.12.3','1.12.4'))
edit('tests/test_catalog.py',' def test_wave_falls_back_to_title_search(self):',''' def test_regular_queue_recovers_and_reuses_fresh_match(self):
  c=self.client();old={'id':'7_999','title':'Test & Track','artist':'Artist','dur':90000}
  result=c.dispatch('resolve',{'track':old,'trackRecovery':True});self.assertEqual(result['resolvedTrack']['id'],'7_23')
  c.al=lambda *args:self.fail('Fresh recovery should not search again')
  self.assertEqual(c.dispatch('resolve',{'track':old,'trackRecovery':True})['resolvedTrack']['id'],'7_23')
  c.blocked.add(old['id'])
  with self.assertRaisesRegex(RuntimeError,'ограничил'):c.dispatch('resolve',{'track':old,'trackRecovery':True})
  c.set_session('vk.ru','new-session');self.assertFalse(c.recovery_cache)
 def test_wave_falls_back_to_title_search(self):''')
edit('tests/test_app.py',' def test_yandex_device_flow(self):',''' def test_safe_playback_diagnostic(self):
  self.rpc('log_ui',{'level':'error','reason':'catalog_missing','source':'vk','message':'SECRET'})
  self.rpc('log_ui',{'level':'error','reason':'SECRET','source':'SECRET'})
  log=(self.app.home/'app.log').read_text();self.assertIn('reason=catalog_missing source=vk',log);self.assertNotIn('SECRET',log)
 def test_yandex_device_flow(self):''')
