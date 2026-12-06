from pathlib import Path

def edit(path, old, new, n=1):
    p=Path(path);s=p.read_text();assert s.count(old)==n,(path,old[:120],s.count(old));p.write_text(s.replace(old,new))

edit('vk_session.py','self.library_recovery_at=None; self.recovery_cache={}', 'self.library_recovery_at=None; self.library_recovery_rows=[]; self.recovery_cache={}',2)
edit('vk_session.py','    def recover_wave_track(self, track, candidates):','    def recover_wave_track(self, track, candidates, search_more=True):')
edit('vk_session.py',"            return ' '.join(unicodedata.normalize('NFKC', str(value or '')).casefold().split())", "            return ' '.join(unicodedata.normalize('NFKC', html.unescape(str(value or ''))).casefold().split())\n        def norm_artist(value):\n            return re.sub(r'\\s*,\\s*', ',', norm(value))")
edit('vk_session.py',"title, artist = norm(track.get('title')), norm(track.get('artist'))", "title, artist = norm(track.get('title')), norm_artist(track.get('artist'))")
edit('vk_session.py',"norm(t.get('artist')) == artist", "norm_artist(t.get('artist')) == artist")
edit('vk_session.py',"        if not found:\n            rows = self.dispatch('search', {'q':str(track['title'])[:150]})", "        if not found and search_more:\n            rows = self.dispatch('search', {'q':str(track['title'])[:150], 'recoveryLookup':True})")
edit('vk_session.py',"                tracks=self.remember(b.get('list',[]))\n                if mix:",'''                if a.get('recoveryLookup') is True:
                    # Search blocks can contain different subsets of current results.
                    # Preserve explicit denial on duplicate rows, and do not infer renewal data.
                    rows=[]; seen={}; denied=set()
                    for block in [b]+[x for x in blocks if x is not b]:
                        for row in block.get('list',[]):
                            if not isinstance(row,list) or len(row)<6:continue
                            k=f'{asint(row[1])}_{asint(row[0])}'
                            flags=row[12] if len(row)>12 else None
                            if isinstance(flags,str):
                                try:flags=json.loads(flags)
                                except ValueError:flags={}
                            restricted=isinstance(flags,dict) and any(flags.get(x) in (True,1,'1','true') for x in ('restricted','unavailable','drm','is_restricted'))
                            if k not in seen:
                                seen[k]=len(rows);rows.append(row)
                            elif restricted or (k not in denied and len(rows[seen[k]])<=12 and len(row)>12):
                                rows[seen[k]]=row
                            if restricted:denied.add(k)
                    tracks=self.remember(rows)
                else:
                    tracks=self.remember(b.get('list',[]))
                if mix:''')
edit('vk_session.py',"candidates=self.dispatch('search',{'q':f'{track[\"artist\"]} {track[\"title\"]}'[:300]})", "candidates=self.dispatch('search',{'q':f'{track[\"artist\"]} {track[\"title\"]}'[:300],'recoveryLookup':True})")
edit('vk_session.py',"candidates=self.dispatch('search',{'q':f'{artist} {title}'.strip()}) if title else []", "candidates=self.dispatch('search',{'q':f'{artist} {title}'.strip(),'recoveryLookup':True}) if title else []")
edit('vk_session.py', '''                    # Old history may refer to a track absent from search but still
                    # present in the user's own library. Only exact IDs are accepted.
                    if key not in self.tracks and (self.library_recovery_at is None or time.monotonic()-self.library_recovery_at>60):
                        self.section(self.user(),-1)
                        self.library_recovery_at=time.monotonic()
''','''                    # A fresh library read can contain an exact ID or a unique metadata match.
                    if key not in self.tracks and (self.library_recovery_at is None or time.monotonic()-self.library_recovery_at>60):
                        self.library_recovery_rows=self.section(self.user(),-1)
                        self.library_recovery_at=time.monotonic()
                    if key not in self.tracks and (a.get('trackRecovery') is True or a.get('waveRecovery') is True) and self.library_recovery_rows:
                        # Only use current, unambiguous records with service-provided data.
                        recovered=self.recover_wave_track(track,self.library_recovery_rows,search_more=False)
                        if recovered:return recovered
''')
edit('vk_session.py',"        if len(found) != 1:\n            return None\n        current = next(iter(found.values()))\n        if current['id'] in self.blocked:\n            return None", "        if len(found) != 1:\n            if found and any(k in self.blocked for k in found):\n                raise RuntimeError('VK ограничил воспроизведение подходящей записи. Откройте официальный плеер.')\n            if found:raise RuntimeError('Найдено несколько совпадающих записей VK. Выберите трек из актуального поиска.')\n            return None\n        current = next(iter(found.values()))\n        if current['id'] in self.blocked:\n            raise RuntimeError('VK ограничил воспроизведение подходящей записи. Откройте официальный плеер.')")
edit('tests/test_catalog.py',' def test_wave_falls_back_to_title_search(self):',''' def test_recovery_checks_secondary_search_block(self):
  c=self.client();a=self.sample();other=self.sample();other[0]=24;other[3]='Other'
  c.al=lambda *args:[None,{'playlists':[{'title':'Все треки','list':[other]},{'title':'Other block','list':[a]}]}]
  old={'id':'7_999','title':'Test & Track','artist':'Artist','dur':90000}
  self.assertEqual(c.dispatch('resolve',{'track':old,'trackRecovery':True})['resolvedTrack']['id'],'7_23')
 def test_recovery_uses_current_library_when_search_missing(self):
  c=self.client();calls=[];a=self.sample();a[4]='Artist, Other'
  def fake(act,form):
   calls.append(act)
   if act=='section':return [None,{'playlists':[{'title':'Все треки','list':[]}]}]
   return [{'list':[a],'hasMore':False}]
  c.al=fake;old={'id':'7_999','title':'Test & Track','artist':'Artist,Other','dur':90000}
  self.assertEqual(c.dispatch('resolve',{'track':old,'trackRecovery':True})['resolvedTrack']['id'],'7_23')
  self.assertEqual(calls,['section','section','load_section'])
  c.set_session('vk.ru','new-session');self.assertEqual(c.library_recovery_rows,[])
 def test_recovery_duplicate_denial_is_not_overwritten(self):
  c=self.client();a=self.sample();denied=self.sample();denied[12]={'restricted':True}
  c.al=lambda *args:[None,{'playlists':[{'title':'Все треки','list':[a]},{'title':'Other block','list':[denied]},{'title':'Another block','list':[a]}]}]
  with self.assertRaisesRegex(RuntimeError,'ограничил'):c.dispatch('resolve',{'track':{'id':'7_999','title':'Test & Track','artist':'Artist','dur':90000},'trackRecovery':True})
  self.assertNotIn('7_23',c.streams)
 def test_wave_falls_back_to_title_search(self):''')
for name in ['web/index.html','app.py','src-tauri/src/main.rs','src-tauri/Cargo.toml','src-tauri/tauri.conf.json','build-appimage.sh','start.sh','tests/ui_check.py']:
    p=Path(name);s=p.read_text();assert '1.12.5' in s,name;p.write_text(s.replace('1.12.5','1.12.6'))
