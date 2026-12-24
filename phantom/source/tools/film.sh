#!/usr/bin/env bash
# Render the film in short parts (each one is retried if the graphics card gives up), join them and add the sound.
# bash source/tools/film.sh     writes videos/phantom-showcase.mp4
cd "$(dirname "$0")/../.." || exit 1
D=$(python -c "import json;print(json.load(open('teardown/phantom-film/timeline.json'))['duration'])"); S=9; P=work/film; mkdir -p $P videos; : > $P/list.txt
[ "$1" = keep ] || rm -f $P/part-*.mp4
for ((a=0; a<D; a+=S)); do b=$((a+S<D ? a+S : D)); f="$PWD/$P/part-$(printf %02d $a).mp4"; want=$(((b-a)*60))
  for try in 1 2 3; do
    [ -f "$f" ] && [ "$(ffprobe -v error -count_packets -select_streams v -show_entries stream=nb_read_packets -of csv=p=0 "$f" | tr -d '\r,')" = $want ] && break
    [ $try = 1 ] || sleep 4; bash source/tools/teardown.sh capture phantom-film --size 1080x1350 --dpr 1 --from $a --to $b --crf 15 --out "$f" 2>&1 | tail -n 1
  done
  n=$(ffprobe -v error -count_packets -select_streams v -show_entries stream=nb_read_packets -of csv=p=0 "$f" | tr -d '\r,'); [ "$n" = $want ] || { echo "part $a FAILED ($n of $want frames)"; exit 1; }; echo "part $a ok"
  echo "file '$(cygpath -m "$f")'" >> $P/list.txt
done
ffmpeg -loglevel error -y -f concat -safe 0 -i $P/list.txt -i teardown/out/phantom-score.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest -movflags +faststart videos/phantom-showcase.mp4 && echo "FILM DONE ${SECONDS}s"
