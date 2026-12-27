#!/bin/bash
# montage_son.sh dossier_images son.wav sortie.mp4 images_par_seconde crf : images et bande-son, ouverture et fin au noir
D=$1; W=$2; S=$3; I=$4; Q=$5; T=$(mktemp -d); i=0
for f in $D/image_*.jpg; do ln -s $(realpath $f) $T/$(printf %05d $i).jpg; i=$((i+1)); done
f=$(python3 -c "print(round($i/$I-.75,3))")
ffmpeg -y -hide_banner -loglevel warning -framerate $I -i $T/%05d.jpg -i $W -vf "scale=in_color_matrix=bt601:in_range=pc:out_color_matrix=bt709:out_range=tv:flags=lanczos,format=yuv420p,fade=t=in:st=0:d=0.4,fade=t=out:st=$f:d=0.7" -c:v libx264 -preset slow -crf $Q -aq-mode 3 -profile:v high -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 224k -shortest -movflags +faststart $S; rm -r $T; echo $i images
