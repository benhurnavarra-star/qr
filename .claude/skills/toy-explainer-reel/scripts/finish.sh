#!/bin/bash
# overlay the sums, burn captions, normalise audio
set -e
cd "$(dirname "$0")"
python3 - <<'P'
s=open('cap.ass').read()
st="Style: N,"; s=s.replace(st,"Style: K,Inter ExtraBold,72,&H00FFFFFF,&H00302020,&H80000000,0,3,20,0,8,40,40,240\n"+st,1)
G=r"{\c&H7BE07B&}"; R=r"{\c&H7F7FFF&}"
for a,b,t in [(34.4,37.1,"Puhunan ₱2 + Tubo ₱1 = ₱3"),(37.2,41.0,"300 × ₱1 = "+G+"₱300 kita"),(41.1,44.9,"500 ginawa, 350 nabenta"),(44.9,48.7,"₱1,050 − ₱1,000"),(48.7,51.0,"₱1,050 − ₱1,000 = "+R+"₱50")]:
    s=s.rstrip('\n')+f"\nDialogue: 2,0:00:{a:05.2f},0:00:{b:05.2f},K,{t}\n"
open('cap2.ass','w').write(s)
P
ffmpeg -y -v error -framerate 12 -pattern_type glob -i 'fr/*.jpg' -i mix.wav -vf "scale=1080:1920:flags=lanczos,ass=cap2.ass,fps=24" -af "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000" -c:v libx264 -preset medium -crf 23 -pix_fmt yuv420p -c:a aac -b:a 160k -t 88 -movflags +faststart panaderya-reel.mp4
