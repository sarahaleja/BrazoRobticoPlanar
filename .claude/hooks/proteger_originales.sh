#!/usr/bin/env bash
# PreToolUse(Edit|Write): bloquea modificaciones a material académico y a diseños CAD/STL/DXF originales.
# Para un cambio autorizado, la propietaria debe aprobarlo y registrarlo en 01_gestion/decisiones_diseno.md.
f=$(python3 -c 'import sys,json;d=json.load(sys.stdin);print(d.get("tool_input",{}).get("file_path") or d.get("tool_input",{}).get("notebook_path",""))')
case "$f" in
  */00_referencias/material_asignatura/*|*/02_mecanica/fusion/*|*/02_mecanica/stl/*|*/02_mecanica/impresion/*|*.3mf|*.gcode|*/02_mecanica/tablero/*.dxf|*.f3d|*.F3D|*.stl|*.STL|*.dxf|*.DXF)
    echo "BLOQUEADO: '$f' es un archivo original protegido (material académico o CAD). Requiere autorización explícita de la propietaria." >&2
    exit 2;;
esac
exit 0
