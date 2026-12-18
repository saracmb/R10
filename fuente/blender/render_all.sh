#!/bin/bash
cd "$(dirname "$0")"
B=/Applications/Blender.app/Contents/MacOS/Blender
while read v t c n; do
  $B -b R10.blend -P render.py -- $v $t $c 96 1600 "$PWD/renders/$n.png" 2>&1 | grep -E "Saved|Traceback|Error"
done <<LIST
base day Cam_1_Sala_central 01_sala_central_dia
base night Cam_1_Sala_central 02_sala_central_noche
A day Cam_1_Sala_central 03_variante_A_rasilla_dia
B day Cam_1_Sala_central 04_variante_B_antracita_dia
base day Cam_3_Fachada_inclinada 05_fachada_inclinada_dia
base day Cam_4_Zona_norte 06_zona_norte_dia
base night Cam_2_Fachada_oeste 07_fachada_oeste_noche
base day Cam_5_Aerea 08_vista_aerea
LIST
