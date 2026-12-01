#!/usr/bin/env bash
# PostToolUse(Edit|Write): verificación ligera (sin compilar firmware ni correr simulaciones).
f=$(python3 -c 'import sys,json;print(json.load(sys.stdin).get("tool_input",{}).get("file_path",""))')
case "$f" in
  *.py)   python3 -m py_compile "$f" 2>&1 || { echo "Error de sintaxis en $f" >&2; exit 2; } ;;
  *.json) python3 -m json.tool "$f" >/dev/null 2>&1 || { echo "JSON inválido: $f" >&2; exit 2; } ;;
esac
exit 0
