#!/bin/bash
# re-render every view where the ceiling (tray) is visible; PNG goes to a temp folder, JPG to renders/
cd "$(dirname "$0")"
B=/Applications/Blender.app/Contents/MacOS/Blender
TMP="${TMPDIR:-/tmp}/r10_png"; mkdir -p "$TMP"
while read v t c n; do
  $B -b R10.blend -P render.py -- $v $t $c 96 1600 "$TMP/$n.png" 2>&1 | grep -E "Saved|Traceback|Error"
  sips -s format jpeg -s formatOptions 86 "$TMP/$n.png" --out "renders/$n.jpg" >/dev/null && echo "JPG $n"
done <<LIST
base day Cam_1_Sala_central 01_sala_central_dia
base night Cam_1_Sala_central 02_sala_central_noche
A day Cam_1_Sala_central 03_variante_A_rasilla_dia
B day Cam_1_Sala_central 04_variante_B_antracita_dia
base day Cam_3_Fachada_inclinada 05_fachada_inclinada_dia
base day Cam_4_Zona_norte 06_zona_norte_dia
base night Cam_2_Fachada_oeste 07_fachada_oeste_noche
A2 day Cam_1_Sala_central 10_variante_A2_rasilla_recta_dia
A day Cam_6_Detalle_suelo 09_variante_A_rasilla_detalle
A2 day Cam_6_Detalle_suelo 11_variante_A2_rasilla_recta_detalle
base day Cam_5_Aerea 08_vista_aerea
LIST
echo ALL DONE
