#!/usr/bin/env bash
# Goruntu + ses karisimi + (istege bagli) yakili altyazi -> MP4
# Kullanim: birlestir.sh <video.mp4> <ses.m4a|wav> <altyazi.srt|-> <cikti.mp4> [bas_sn] [sure_sn]
set -euo pipefail
V="$1"; A="$2"; SRT="$3"; OUT="$4"; BAS="${5:-0}"; SURE="${6:-}"
DUR=()
[ -n "$SURE" ] && DUR=(-t "$SURE")
if [ "$SRT" != "-" ]; then
  STIL="FontName=DejaVu Sans,FontSize=19,Bold=1,PrimaryColour=&H00F5F1E6,OutlineColour=&H80000000,BorderStyle=3,Outline=1,Shadow=0,MarginV=42,BackColour=&H70000000"
  ffmpeg -loglevel error -y -i "$V" -ss "$BAS" "${DUR[@]}" -i "$A" -map 0:v -map 1:a \
    -vf "subtitles='$SRT':force_style='$STIL'" -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p \
    -c:a aac -b:a 256k -ar 48000 -shortest -movflags +faststart "$OUT"
else
  ffmpeg -loglevel error -y -i "$V" -ss "$BAS" "${DUR[@]}" -i "$A" -map 0:v -map 1:a -c:v copy \
    -c:a aac -b:a 256k -ar 48000 -shortest -movflags +faststart "$OUT"
fi
ffprobe -v error -show_entries format=duration:stream=width,height,r_frame_rate,codec_name -of compact "$OUT"
