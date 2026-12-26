#!/bin/bash
# montage.sh sortie.mp4 crf dossier plans... : assemble les images rendues à 24 i/s, fondu d'ouverture et de fin
S=$1; Q=$2; D=$3; shift 3; rm -rf suite_$$; mkdir suite_$$; i=0
for p in "$@"; do for f in $D/${p}_*.jpg; do ln -s ../$f suite_$$/$(printf %05d $i).jpg; i=$((i+1)); done; done
f=$(python3 -c "print(round(($i-22)/24,3))")
ffmpeg -y -hide_banner -loglevel warning -framerate 24 -i suite_$$/%05d.jpg -vf "scale=in_color_matrix=bt601:in_range=pc:out_color_matrix=bt709:out_range=tv:flags=lanczos,format=yuv420p,fade=t=in:st=0:d=0.45,fade=t=out:st=$f:d=0.9" -c:v libx264 -preset slow -crf $Q -aq-mode 3 -profile:v high -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -movflags +faststart "$S"; rm -r suite_$$; ls -la "$S"; ffprobe -v error -select_streams v -count_packets -show_entries stream=width,height,avg_frame_rate,nb_read_packets,pix_fmt,duration -of csv=p=0 "$S"
