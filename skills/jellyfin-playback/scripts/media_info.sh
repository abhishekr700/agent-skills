#!/usr/bin/env bash
# Show a video's formats, and its average and peak video bitrate over 6 s windows. Read-only.
# Usage: media_info.sh FILE [START_SECONDS=600] [LENGTH_SECONDS=120]
set -euo pipefail
[ $# -ge 1 ] || { sed -n '2,3p' "$0" 2>/dev/null || echo "usage: media_info.sh FILE [START] [LENGTH]"; exit 2; }
file=$1 start=${2:-600} len=${3:-120}
[ -r "$file" ] || { echo "cannot read: $file" >&2; exit 1; }
probe=/usr/lib/jellyfin-ffmpeg/ffprobe
[ -x "$probe" ] || probe=$(command -v ffprobe) || { echo "ffprobe not found" >&2; exit 1; }

"$probe" -v error -show_entries stream=index,codec_type,codec_name,profile,width,height,pix_fmt,color_transfer:stream_tags=language \
  -of compact=p=0 "$file"
"$probe" -v error -show_entries format=duration,bit_rate -of default=nw=1 "$file" |
  awk -F= '$1=="duration"{printf "duration %.0f min\n",$2/60} $1=="bit_rate"{printf "whole file average %.1f Mbit/s (all tracks)\n",$2/1e6}'
"$probe" -v error -select_streams v:0 -read_intervals "${start}%+${len}" -show_entries packet=pts_time,size -of csv=p=0 "$file" |
  awk -F, -v s="$start" '
    $1 != "N/A" { i = int($1 / 6); b[i] += $2; if (!n++ || i < lo) lo = i; if (i > hi) hi = i }
    END {
      # the first and last windows are only partly covered, so leave them out
      for (i in b) if (i + 0 > lo && i + 0 < hi) { m = b[i] * 8 / 6e6; t += m; k++; if (m > x) { x = m; at = i * 6 } }
      if (!k) { print "no full 6 s window in that range; try another START or a longer LENGTH"; exit 1 }
      printf "video from %d s: %d windows of 6 s, average %.1f, peak %.1f Mbit/s (at %d s)\n", s, k, t / k, x, at
    }'
