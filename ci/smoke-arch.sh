#!/usr/bin/env bash
set -euo pipefail
# Run only in the isolated CI environment, not on the user's system.
root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT
cp -a "$1/." "$root/"
mkdir "$root/music" "$root/data" "$root/runtime"
chmod 700 "$root/runtime"
ffmpeg -v error -f lavfi -i 'sine=frequency=440:duration=14' -c:a libmp3lame "$root/music/CI - Audio test.mp3"
# Test copy only. Exercise the real packaged UI and media pipeline with a local fixture.
python3 - "$root/worker/web/index.html" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
assert s.count('</body></html>')==1
p.write_text(s.replace('</body></html>', '''<script>
const checkWait = ms => new Promise(r=>setTimeout(r,ms));
async function checkProgress(audio,previous=0){
  for(let n=0;n<80;n++){
    if(!audio.paused && audio.currentTime>previous+.3 && playing)return;
    await checkWait(250);
  }
  throw Error('audio not advancing');
}
addEventListener('keydown',async function ciTest(e){
  if(e.code!=='F8')return;
  if(!lib.length||!document.querySelector('#rLib')?.onclick)return;
  removeEventListener('keydown',ciTest);
  try{
    const track=toItem(lib[0]), audio=window.VKLinux.audio;
    await playList([track],0);
    await checkProgress(audio);
    await inv('log_ui',{level:'info',reason:'audio_progress',source:'local'});
    await playList([track],0,'mix');
    await checkProgress(audio);
    await inv('log_ui',{level:'info',reason:'audio_progress',source:'local'});
    const original=queue;
    await toggleWave();
    if(!audio.paused||queue!==original)throw Error('mix pause');
    const before=audio.currentTime;
    await toggleWave();
    await checkProgress(audio,before);
    if(queue!==original)throw Error('mix reset');
    await inv('log_ui',{level:'info',reason:'audio_progress',source:'local'});
  }catch(e){document.title='CI audio failed';console.error(e);}
});
</script></body></html>'''))
PY
chmod -R u+rwX,go+rX "$root"
useradd -m -s /bin/bash vksmoke
chown -R vksmoke:vksmoke "$root"
runuser -u vksmoke -- dbus-run-session -- bash -euo pipefail -c '
  cd "$1"
  export DISPLAY=:99 XDG_RUNTIME_DIR="$PWD/runtime" XDG_DATA_HOME="$PWD/data" XDG_CACHE_HOME="$PWD/cache"
  Xvfb :99 -screen 0 1280x900x24 -nolisten tcp >xvfb.log 2>&1 &
  xv=$!
  trap "kill $xv 2>/dev/null || true" EXIT
  sleep 2
  openbox >wm.log 2>&1 &
  wm=$!
  pulseaudio --start --exit-idle-time=-1
  pactl load-module module-null-sink sink_name=ci_audio
  pactl set-default-sink ci_audio
  ./vk-skin --data-dir "$PWD/data" --music-dir "$PWD/music" >app.out 2>&1 &
  pid=$!
  cleanup(){ kill "$pid" "$wm" "$xv" 2>/dev/null || true; cat app.out; cat data/app.log 2>/dev/null || true; }
  trap cleanup EXIT
  win=""
  for i in $(seq 1 80); do
    kill -0 "$pid"
    win=$(xdotool search --onlyvisible --name "VK Skin 1.12.4" 2>/dev/null | sed -n "1p" || true)
    [ -n "$win" ] && break
    sleep 1
  done
  test -n "$win"
  xdotool windowactivate --sync "$win"
  count=0
  for i in $(seq 1 70); do
    kill -0 "$pid"
    count=$(grep -c "reason=audio_progress source=local" data/app.log 2>/dev/null || true)
    if [[ "$count" = 3 ]]; then break; fi
    xdotool key F8
    sleep 1
  done
  test "$count" = 3
  xdotool key alt+F4
  for i in $(seq 1 15); do
    if ! kill -0 "$pid" 2>/dev/null; then wait "$pid"; exit 0; fi
    sleep 1
  done
  exit 1
' bash "$root"
