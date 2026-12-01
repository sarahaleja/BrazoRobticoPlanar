#!/usr/bin/env bash
# PreToolUse(Bash): ante 'git commit', 'gh pr create' o 'gh release create', verifica identidad y ausencia de atribución a IA.
cmd=$(python3 -c 'import sys,json;print(json.load(sys.stdin).get("tool_input",{}).get("command",""))')
echo "$cmd" | grep -qE 'git( -C [^ ]+)? commit|gh pr (create|edit)|gh release create' || exit 0
pat='[Cc]o-[Aa]uthored-[Bb]y|Generated with|noreply@anthropic\.com|Claude-Session|claude\.ai/code'
if echo "$cmd" | grep -qE "$pat"; then
  echo "BLOQUEADO: el mensaje contiene atribución a herramientas de IA. Eliminar trailers/firmas." >&2; exit 2; fi
if echo "$cmd" | grep -qE 'git( -C [^ ]+)? commit'; then
  n=$(git config user.name); e=$(git config user.email)
  if [ -z "$n" ] || [ -z "$e" ] || echo "$n $e" | grep -qiE 'claude|anthropic'; then
    echo "BLOQUEADO: identidad git no autorizada ('$n' <$e>). Configurar la identidad de la propietaria SOLO en este repo (git config --local) tras su autorización." >&2; exit 2; fi
  allowed=$(git config --local --get proyecto.autorizado 2>/dev/null)
  if [ "$allowed" != "$e" ]; then
    echo "BLOQUEADO: la identidad <$e> no está marcada como autorizada (git config --local proyecto.autorizado <email>)." >&2; exit 2; fi
fi
exit 0
