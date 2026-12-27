#!/bin/bash
# Re-embed MP3 cover art as small baseline JPEG in an ID3v2.3 tag, the only kind the
# player's JPEGBMP decoder reliably shows (progressive/PNG/large covers show the placeholder).
# Usage: fix_art.sh /run/media/$USER/<player>/MUSIC
set -u
find "$1" -iname '*.mp3' -print0 | while IFS= read -r -d '' f; do
  ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width -of csv=p=0 "$f" </dev/null | grep -q . || continue
  ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width -of csv=p=0 "$f" </dev/null | grep -qx "mjpeg,200" && continue
  t="${f%.*}.fixart.mp3"
  if ffmpeg -nostdin -v error -y -i "$f" -map 0:a -map 0:v:0 -c:a copy -c:v mjpeg -q:v 3 \
       -vf "crop=min(iw\,ih):min(iw\,ih),scale=200:200" -pix_fmt yuvj420p \
       -disposition:v attached_pic -id3v2_version 3 "$t"; then
    mv "$t" "$f" && echo "fixed: $f"
  else
    rm -f "$t"; echo "FAILED (left untouched): $f"
  fi
done
