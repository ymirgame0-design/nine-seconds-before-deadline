#!/bin/bash
# Render "Nine seconds before the deadline" — 1080x1920, 30fps, 22.2s.
#
# Everything visual is ffmpeg filters + libass:
#   * drawbox  : backdrop, panel chrome, leaderboard score bars
#   * .ass     : every glyph (this build has no drawtext)
#   * overlay  : the press-pack referral card webm on the tail
# Audio is synthesized: a sine tick each second, a low riser, stamp thumps.
set -euo pipefail

FF=${FF:-/home/opc/.local/bin/ffmpeg}
FP=${FP:-/home/opc/.local/bin/ffprobe}
CARD=${CARD:-$HOME/makefun/x9/card/makefun-card-9x16-transparent.webm}
OUT=${OUT:-$HOME/makefun/x9entry-final.mp4}

cd "$(dirname "$0")"
python3 gen_ass.py

BODY_DUR=19.7      # body ends where the card starts
CARD_DUR=2.5       # matches the press-pack webm
TOTAL=22.2
BG=0x0E0B12        # near-black plate
PANEL=0x16111C     # leaderboard panel
RULE=0x2A2130      # hairlines
BAR=0x2E6E5E       # score bar fill (muted lime, sits under the numbers)

# ---------------------------------------------------------------- body ----
# Backdrop, panel chrome, score bars, then the countdown/leaderboard type.
# Each bar is a fixed drawbox revealed at its row's stamp time — drawbox width
# cannot animate, and a bar that pops with its row reads better than a wipe.
BARS=""
i=0
for spec in "0.32 0.500" "0.72 0.494" "1.12 0.488" "1.52 0.479" "1.92 0.474" \
            "2.32 0.471" "2.72 0.467" "3.12 0.461" "3.52 0.457"; do
  set -- $spec
  t=$1
  frac=$2
  y=$((1160 + i * 88))
  w=$(python3 -c "print(int(620*$frac))")
  BARS="${BARS}drawbox=x=168:y=${y}:w=${w}:h=7:color=${BAR}@0.55:t=fill:enable='gte(t,${t})',"
  i=$((i + 1))
done

$FF -y -v error \
  -f lavfi -i "color=c=${BG}:s=1080x1920:r=30:d=${BODY_DUR}" \
  -filter_complex "\
[0:v]drawbox=x=0:y=0:w=1080:h=1920:color=${BG}:t=fill,\
drawbox=x=72:y=88:w=936:h=880:color=${PANEL}:t=fill,\
drawbox=x=72:y=88:w=936:h=880:color=${RULE}:t=2,\
drawbox=x=168:y=1052:w=744:h=2:color=${RULE}:t=fill,\
${BARS}\
ass=body.ass[v]" \
  -map "[v]" -an -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  -r 30 -t ${BODY_DUR} body.mp4

# --------------------------------------------------------------- audio ----
# Tick every second from t=0, a low riser under the opening, and a thump on
# the lock (9.55s) and on the last entry (12.75s).
$FF -y -v error \
  -f lavfi -i "aevalsrc='if(lt(mod(t,1),0.055),0.55*sin(2*PI*1180*t)*exp(-38*mod(t,1)),0)':s=48000:d=${BODY_DUR}" \
  -f lavfi -i "aevalsrc='0.16*sin(2*PI*(48+26*t)*t)*min(1,max(0,(t-0.4)/3.5))*(1-min(1,max(0,(t-9.2)/1.2)))':s=48000:d=${BODY_DUR}" \
  -f lavfi -i "aevalsrc='0.7*sin(2*PI*58*(t-9.55))*exp(-9*(t-9.55))*gte(t,9.55)':s=48000:d=${BODY_DUR}" \
  -f lavfi -i "aevalsrc='0.62*sin(2*PI*44*(t-12.75))*exp(-7*(t-12.75))*gte(t,12.75)':s=48000:d=${BODY_DUR}" \
  -filter_complex "[0:a][1:a][2:a][3:a]amix=inputs=4:duration=longest:normalize=0,\
alimiter=level_in=1:limit=0.85,\
afade=t=out:st=19.2:d=0.5[a]" \
  -map "[a]" -c:a aac -b:a 128k -ar 48000 -ac 2 -t ${BODY_DUR} body_audio.m4a

# ---------------------------------------------------------------- stitch ---
# Body picture + audio -> one file, then the referral card on the tail.
$FF -y -v error -i body.mp4 -i body_audio.m4a \
  -map 0:v -map 1:a -c:v copy -c:a copy -shortest body_av.mp4

$FF -y -v error \
  -i body_av.mp4 \
  -c:v libvpx-vp9 -i "${CARD}" \
  -f lavfi -i "color=c=${BG}:s=1080x1920:r=30:d=${CARD_DUR}" \
  -filter_complex "\
[2:v]trim=duration=${CARD_DUR},setpts=PTS-STARTPTS[plate];\
[1:v]trim=duration=${CARD_DUR},setpts=PTS-STARTPTS,format=rgba[card];\
[plate][card]overlay=x=0:y=0:format=auto:shortest=1[tailv];\
[tailv]ass=code.ass[tail];\
[0:v][tail]concat=n=2:v=1:a=0[v]" \
  -map "[v]" -an -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  -r 30 -t ${TOTAL} video_only.mp4

# Tail audio: soft pad so the card is not dead silent, then mux.
$FF -y -v error \
  -f lavfi -i "aevalsrc='0.13*sin(2*PI*392*t)+0.07*sin(2*PI*588*t)':s=48000:d=${CARD_DUR}" \
  -af "afade=t=in:st=0:d=0.35,afade=t=out:st=$(python3 -c "print(${CARD_DUR}-0.6)"):d=0.6" \
  -c:a aac -b:a 128k -ar 48000 -ac 2 -t ${CARD_DUR} tail_audio.m4a

$FF -y -v error -i video_only.mp4 -i body_audio.m4a -i tail_audio.m4a \
  -filter_complex "[1:a][2:a]concat=n=2:v=0:a=1[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 128k -ar 48000 -ac 2 \
  -movflags +faststart -t ${TOTAL} "${OUT}"

echo "rendered ${OUT}"
$FP -v error -show_entries format=duration,size -show_entries stream=codec_name,width,height,r_frame_rate -of default=nw=1 "${OUT}"
