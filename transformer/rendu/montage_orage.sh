#!/bin/bash
# montage_orage.sh dossier_prises dossier_film sortie.mp4 [pas] : monte le film sous l'averse à partir des images tirées.
# dossier_prises : un sous-dossier par prise (phare, roue… passage, dos) ; dossier_film : images du film entier. pas 2 : brouillon à 12 images par seconde ; pas 1 : 24.
set -e; P=${4:-2}; D=$(mktemp -d)
python3 - "$1" "$2" "$D" "$P" <<'E2'
import os, sys
G, F, D, P = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3], int(sys.argv[4]); L = []
for p, n in (('phare', 72), ('roue', 66), ('retro', 78), ('parebrise', 78), ('vitres', 72), ('calandre', 66), ('feu', 72), ('passage', 192)): L += [f'{G}/{p}/image_{i:04d}.jpg' for i in range(36, 36 + n, P)]
# freinage : on entre quand la voiture est déjà proche, sinon elle arrive deux fois ; puis la main frappe la route, le dos, la ville, le pied, le robot debout
for d, a, b in ((F, 66, 126), (F, 126, 207), (G + '/dos', 207, 288), (F, 288, 552)): L += [f'{d}/image_{i:04d}.jpg' for i in range(a + a % P, b, P)]
M = [f for f in L if not os.path.exists(f)]
if M: sys.exit(f'{len(M)} images manquantes, dont {M[0]}')
for k, f in enumerate(L): os.symlink(f, f'{D}/{k:04d}.jpg')
print(len(L), 'images,', len(L) * P / 24, 's')
E2
ffmpeg -y -loglevel error -framerate $((24 / P)) -i "$D/%04d.jpg" -vf "scale=in_color_matrix=bt601:in_range=pc:out_color_matrix=bt709:out_range=tv:flags=lanczos,format=yuv420p" -c:v libx264 -preset slow -crf 17 -r 24 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -movflags +faststart "$3"; rm -r "$D"
