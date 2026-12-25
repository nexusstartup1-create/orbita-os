# Completamento veloce: l'elenco si ricontrolla una volta al giorno, le altre volte si usa quello già pronto
autoload -Uz compinit
() {
  setopt localoptions extendedglob
  local d=~/.cache/zcompdump; mkdir -p ~/.cache
  if [[ -n $d(#qN.mh-20) ]]; then compinit -C -d $d; else compinit -d $d; touch $d; fi
  [[ -s $d.zwc && ! $d -nt $d.zwc ]] || zcompile $d 2>/dev/null
}
