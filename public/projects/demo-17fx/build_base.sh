#!/usr/bin/env bash
# Rebuilds base.mp4 (not in git, 26 MB): five demo talking clips from ffmpeg-skill, cropped to 9:16, frame-exact, with a music bed.
# Then: tools/onealpha/oa_fx/.venv/bin/python tools/onealpha/oa_fx/oa_fx.py --plan plan.json base.mp4 ../../../exports/onealpha-17-effects-demo.mp4
set -e
D=${DEMOS:-path/to/ffmpeg-skill/demos/footage}; M=${MUSIC:-$HOME/.claude/skills/ghost-editor/library/music/digital-clouds.mp3}
V="crop=ih*9/16:ih,scale=1080:1920:flags=lanczos,fps=30,setsar=1"
T(){ echo "[$1:v]$V,trim=end_frame=$2,setpts=PTS-STARTPTS[$3]"; }
ffmpeg -y -ss 0.1 -i $D/veo_talk_en.mp4 -ss 0.1 -i $D/veo_pause_en.mp4 -ss 0.1 -i $D/veo_greenscreen.mp4 -ss 0.1 -i $D/veo_talk_ja.mp4 -ss 2 -i $D/ai_talk_en.mp4 -stream_loop -1 -i $M \
 -filter_complex "$(T 0 228 a);$(T 1 228 b);$(T 2 228 c);$(T 3 228 d);$(T 4 57 e);[a][b][c][d][e]concat=n=5:v=1:a=0[v];[5:a]atrim=0:32.3,afade=t=in:d=0.5,afade=t=out:st=30.8:d=1.5,loudnorm=I=-16:TP=-1.5[au]" \
 -map "[v]" -map "[au]" -t 32.3 -c:v libx264 -crf 16 -preset fast -pix_fmt yuv420p -c:a aac -b:a 192k base.mp4
