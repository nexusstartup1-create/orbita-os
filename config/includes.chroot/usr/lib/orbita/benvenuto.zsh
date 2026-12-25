# benvenuto: il pianeta gira finché non inizi a scrivere (pianeta spento per toglierlo)
if [[ -o interactive && -t 0 && -t 1 && -z "$ZSH_EXECUTION_STRING" && "$TERM_PROGRAM" != vscode ]] && command -v pianeta >/dev/null; then
  () {
    local k=$(mktemp) t; vcs_info
    ORBITA_TASTI=$k ORBITA_PROMPT=${(%%)${(e)PROMPT}} pianeta --saluto
    [[ $? -eq 4 ]] && { rm -f $k; exit }
    t=$(<$k); rm -f $k; [[ -n $t ]] && print -rz -- "$t"
  }
fi
