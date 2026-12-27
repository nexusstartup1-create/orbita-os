# Terminale di Orbita: quello che il sistema aggiunge al tuo .zshrc (una riga «source» lo carica; toglila per farne a meno).
# Non cambia quello che hai già scritto tu: alias e tasti si mettono solo se il nome è libero.
[[ -o interactive ]] || return 0
zmodload zsh/datetime
_orb_alias() { (( $+aliases[$1] || $+functions[$1] || $+commands[$1] )) || alias -- "$1=$2" }

# ── cronologia e cartelle ──
(( HISTSIZE < 100000 )) && HISTSIZE=100000; (( SAVEHIST < 100000 )) && SAVEHIST=100000
setopt extended_history hist_ignore_all_dups hist_reduce_blanks auto_pushd pushd_ignore_dups pushd_silent
zstyle ':completion:*' use-cache on; zstyle ':completion:*' cache-path ~/.cache/zsh-completamenti
zstyle ':completion:*' group-name ''
zstyle ':completion:*' matcher-list 'm:{a-zA-Z}={A-Za-z}' 'r:|[._-]=* r:|=*' 'l:|=* r:|=*'

# ── git nel prompt, senza far aspettare: lo stato arriva un attimo dopo e il prompt si aggiorna da solo ──
if [[ ${functions[precmd]-} == *vcs_info* && ${PROMPT-} == *vcs_info_msg_0_* ]]; then
  unfunction precmd
  typeset -g _orb_fd= _orb_dir= _orb_t=0 _orb_tempo=
  _orb_git() {        # stampa la scritta da mettere nel prompt
    local l ramo= oid= n=0 su=0 giu=0 g x=
    while IFS= read -r l; do
      case $l in
        '# branch.oid '*) oid=${l#\# branch.oid } ;;
        '# branch.head '*) ramo=${l#\# branch.head } ;;
        '# branch.ab '*) su=${${l#*+}%% *}; giu=${l##*-} ;;
        '#'*) ;;
        *) (( n++ )) ;;
      esac
    done < <(GIT_OPTIONAL_LOCKS=0 command git status --porcelain=v2 --branch 2>/dev/null)
    [[ -n $ramo ]] || return
    [[ $ramo == '(detached)' ]] && ramo=${oid[1,7]}
    g=$(command git rev-parse --git-dir 2>/dev/null)
    [[ -d $g/rebase-merge || -d $g/rebase-apply ]] && x=' rebase'; [[ -f $g/MERGE_HEAD ]] && x=' merge'
    ramo=${ramo//\%/%%}
    print -rn -- " %F{#8FD3F0} $ramo%f"
    (( n )) && print -rn -- " %F{#FFB454}●$n%f"
    (( su )) && print -rn -- " %F{#7CB4FF}↑$su%f"; (( giu )) && print -rn -- " %F{#7CB4FF}↓$giu%f"
    [[ -n $x ]] && print -rn -- "%F{#FFB4AB}$x%f"
  }
  _orb_arrivato() {
    local r=; IFS= read -r -u $1 r; zle -F $1; exec {1}<&-; _orb_fd=
    [[ $r != "$vcs_info_msg_0_" ]] && { vcs_info_msg_0_=$r; (( $+functions[_orb_componi] )) && _orb_componi; zle reset-prompt; zle -R }
  }
  _orb_precmd() {
    local esito=$? s=$(( _orb_t ? EPOCHREALTIME - _orb_t : 0 )); _orb_t=0; _orb_tempo=
    if (( s >= 2 )); then
      local -i i=$s
      if (( i >= 3600 )); then _orb_tempo="$((i/3600))h $((i%3600/60))m"; elif (( i >= 60 )); then _orb_tempo="$((i/60))m $((i%60))s"; else _orb_tempo="${i}s"; fi
    fi
    print -Pn "\e]0;%~\a"
    [[ -n $_orb_fd ]] && { zle -F $_orb_fd 2>/dev/null; exec {_orb_fd}<&-; _orb_fd= }
    [[ $PWD != $_orb_dir ]] && { _orb_dir=$PWD; vcs_info_msg_0_= }      # cartella nuova: niente ramo di quella vecchia
    if (( $+functions[_orb_componi] )); then
      (( _orb_primo )) || print; _orb_primo=0; _orb_esito=$esito; _orb_componi; PROMPT=$_orb_lunga      # una riga vuota fra un comando e l'altro
    fi
    exec {_orb_fd}< <(_orb_git; print)
    zle -F $_orb_fd _orb_arrivato
  }
  _orb_preexec() { _orb_t=$EPOCHREALTIME; print -rn -- $'\e]0;'"${${1%%$'\n'*}[1,60]//[[:cntrl:]]/}"$'\a' }
  autoload -Uz add-zsh-hook; add-zsh-hook precmd _orb_precmd; add-zsh-hook preexec _orb_preexec
  RPROMPT='%(?..%F{#FFB4AB}✗ %?%f  )${_orb_tempo:+%F{#FFB454\}$_orb_tempo%f  }%F{#5A6475}%*%f'

  # ── la riga di comando di Orbita ──
  #   ╭─ ~/Progetti/sito   main ●2 ━━━━━━━━━━━━●╌╌╌╌╌╌ 3s  15:48      la luna percorre la riga come il giorno: a sinistra mezzanotte, in mezzo mezzogiorno
  #   ╰─❯                                                            premuto Invio, quella vecchia si riduce a un «❯»: resta solo quello che serve
  # riga classica  torna a quella di prima (riga nuova la rimette)
  if [[ ! -e ~/.config/orbita/riga-classica ]]; then
    typeset -g _orb_sopra= _orb_esito=0 _orb_primo=1
    typeset -g _orb_lunga='${_orb_sopra}'$'\n''%F{#3F78D8}╰─%(?.%F{#FF9A2E}.%F{#FF6B5E})%B%(!.#.❯)%b%f '
    _orb_lungo() { local z='%([BSUbfksu]|([FK]|){*})'; REPLY=${#${(S%%)1//$~z/}} }      # quanto è larga una scritta, senza i colori
    _orb_componi() {
      setopt localoptions extendedglob
      local REPLY dove=${(%):-%(6~.%-1~/…/%3~.%~)} sx= dx= riga= c; local -i l n m k i; dove=${dove//\%/%%}
      sx='%F{#3F78D8}╭─%f'
      if (( EUID == 0 )); then sx+='%F{#FF6B5E}%K{#FF6B5E}%F{#0B1330}%Broot%b%k%F{#FF6B5E}%f '; elif [[ -n $SSH_CONNECTION ]]; then sx+='%F{#8FD9A8}%n@%m%f '; fi
      sx+="%F{#2468EE}%K{#2468EE}%F{#FFFFFF}%B$dove%b%k%F{#2468EE}%f$vcs_info_msg_0_ "
      (( _orb_esito )) && dx+=" %F{#FF6B5E}✗ $_orb_esito%f "
      [[ -n $_orb_tempo ]] && dx+=" %F{#FFB454}$_orb_tempo%f "
      dx+=' %F{#7F8FB8}%D{%H:%M}%f'
      _orb_lungo $sx; l=$REPLY; _orb_lungo $dx; n=$(( COLUMNS - l - REPLY - 1 ))
      if (( n >= 8 )); then
        strftime -s c '%H %M' $EPOCHSECONDS; k=$(( 10#${c% *} * 60 + 10#${c#* } )); m=$(( (n - 1) * k / 1440 ))
        local -a scia=('#5AA2FF' '#4584E6' '#3568C4' '#294F9C' '#203C78'); local prima= ; i=$m
        for c in $scia; do (( i > 0 )) || break; k=$(( i < 3 ? i : 3 )); prima="%F{$c}${(l:$k::━:)}$prima"; (( i -= k )); done
        (( i > 0 )) && prima="%F{#1C3163}${(l:$i::━:)}$prima"
        riga="$prima%F{#FF9A2E}●"; k=$(( n - 1 - m )); (( k > 0 )) && riga+="%F{#24376B}${(l:$k::╌:)}"; riga+='%f'
      else dx=; fi
      _orb_sopra=$sx$riga$dx
    }
    _orb_accorcia() { [[ $CONTEXT == start ]] || return 0; PROMPT='%F{#5B78B8}❯%f '; zle reset-prompt; return 0 }
    autoload -Uz add-zle-hook-widget && add-zle-hook-widget line-finish _orb_accorcia
    (( $+functions[TRAPWINCH] )) || TRAPWINCH() { _orb_componi; zle && { zle reset-prompt; zle -R }; return 0 }
    RPROMPT=; PROMPT=$_orb_lunga; _orb_componi
  fi
fi

# ── attrezzi, se ci sono ──
(( $+commands[zoxide] )) && eval "$(zoxide init zsh)"            # z nome: salta alla cartella dove vai spesso
(( $+commands[direnv] )) && eval "$(direnv hook zsh)"            # variabili diverse per ogni progetto (.envrc)
(( $+commands[fdfind] )) && { _orb_alias fd fdfind; export FZF_DEFAULT_COMMAND='fdfind --hidden --exclude .git' FZF_CTRL_T_COMMAND='fdfind --hidden --exclude .git' }
export FZF_DEFAULT_OPTS="${FZF_DEFAULT_OPTS:---height 45% --layout reverse --border rounded --info inline-right --color=bg+:#1B2A4A,fg+:#FFFFFF,hl:#4AA8FF,hl+:#7CC4FF,border:#33507F,prompt:#FF9A2E,pointer:#FF9A2E,marker:#8FD9A8,info:#7A88A2}"
(( $+commands[batcat] )) && export FZF_CTRL_T_OPTS="${FZF_CTRL_T_OPTS:---preview 'batcat --color=always --style=numbers --line-range :200 {} 2>/dev/null || ls -la {}'}"
if (( $+commands[delta] )) && [[ -z $GIT_PAGER ]] && ! command git config --global core.pager >/dev/null 2>&1; then
  export GIT_PAGER="delta --navigate --line-numbers --hyperlinks --syntax-theme=ansi --minus-style='syntax #3A1D24' --plus-style='syntax #17352A' --minus-emph-style='syntax #6B2A35' --plus-emph-style='syntax #22613F' --file-style='#7CB4FF bold' --hunk-header-style='#8FD3F0'"
fi

# ── comandi corti ──
riga() {                                                           # riga classica · riga nuova: la riga di comando
  case $1 in
    classica) mkdir -p ~/.config/orbita; : > ~/.config/orbita/riga-classica ;;
    nuova) rm -f ~/.config/orbita/riga-classica ;;
    *) print "riga classica   la riga di comando di prima\nriga nuova      quella con la luna"; return 2 ;;
  esac
  print "Fatto: la vedi nei terminali che apri da adesso."
}
mkcd() { mkdir -p -- "$1" && cd -- "$1" }                         # crea una cartella ed entraci
(( $+functions[p] + $+aliases[p] + $+commands[p] )) || p() {      # p: scegli un progetto ed entraci
  local d; (( $+commands[fzf] )) || { bottega elenco; return }
  d=$(python3 -IS -c 'import json,sys;[print(x["cartella"]+"\t"+x["nome"]+"\t"+x["lingua"]+"\t"+x["ramo"]) for x in json.load(sys.stdin)]' < <(bottega elenco --json) | fzf --delimiter '\t' --with-nth 2,3,4 --query "$*" --select-1 --preview 'git -C {1} log --oneline --color=always -12 2>/dev/null; echo; ls {1}') && cd -- "${d%%$'\t'*}"
}
if (( $+commands[orbita] )); then                                  # orbita: tutti i comandi; quello scelto compare già scritto (anche Ctrl+O)
  orbita() { if (( $# )) || [[ ! -t 1 ]]; then command orbita "$@"; else local c="$(command orbita --scegli)"; [[ -n $c ]] && print -rz -- "$c"; return 0; fi }
  _orb_menu() { local c; zle -I; c="$(command orbita --scegli </dev/tty)"; [[ -n $c ]] && { BUFFER=$c; CURSOR=$#BUFFER }; zle reset-prompt }
  zle -N _orb_menu; bindkey '^O' _orb_menu
fi
(( $+functions[cerca] + $+aliases[cerca] )) || cerca() {           # cerca parola: dentro ai file di questa cartella, con l'anteprima
  [[ -n $1 ]] || { print "cerca parola   trova una parola dentro ai file, e apre quello che scegli"; return 2 }
  (( $+commands[rg] && $+commands[fzf] )) || { grep -rnI --color=auto -- "$*" .; return }
  local r=$(rg --line-number --no-heading --color=always --smart-case --max-columns 200 -- "$*" | fzf --ansi --delimiter : --preview 'batcat --color=always --style=numbers --highlight-line {2} {1} 2>/dev/null || cat {1}' --preview-window 'right,55%,+{2}/2') f n
  [[ -n $r ]] || return 0; f=${r%%:*}; n=${${r#*:}%%:*}
  if (( $+commands[code] )); then code --goto "$f:$n"; else ${EDITOR:-nano} +$n -- "$f"; fi
}
_orb_alias g git; _orb_alias gs 'git status -sb'; _orb_alias gd 'git diff'; _orb_alias ga 'git add'; _orb_alias gc 'git commit'; _orb_alias gp 'git push'
_orb_alias gl "git log --graph --date=relative --pretty=format:'%C(yellow)%h%C(reset) %s %C(blue)%an%C(reset) %C(dim)%ad%C(auto)%d'"
_orb_alias py python3; _orb_alias json 'jq .'; _orb_alias copia wl-copy; _orb_alias incolla wl-paste; _orb_alias apri xdg-open
(( $+commands[lazygit] )) && _orb_alias lg lazygit

# ── tasti ──
autoload -Uz edit-command-line up-line-or-beginning-search down-line-or-beginning-search
zle -N edit-command-line; zle -N up-line-or-beginning-search; zle -N down-line-or-beginning-search
bindkey '^X^E' edit-command-line                                    # Ctrl+X Ctrl+E: scrivi il comando nell'editor
for k in '^[[A' '^[OA'; do bindkey $k up-line-or-beginning-search; done      # ↑ ↓: solo i comandi che cominciano così
for k in '^[[B' '^[OB'; do bindkey $k down-line-or-beginning-search; done; unset k
_orb_sudo() { [[ -z $BUFFER ]] && BUFFER=$(fc -ln -1); if [[ $BUFFER == sudo\ * ]]; then BUFFER=${BUFFER#sudo }; else BUFFER="sudo $BUFFER"; fi; CURSOR=$#BUFFER }
zle -N _orb_sudo; bindkey '^[^[' _orb_sudo                          # Esc Esc: aggiunge o toglie sudo
if (( $+commands[lazygit] )); then _orb_lazygit() { zle -I; lazygit </dev/tty; }; zle -N _orb_lazygit; bindkey '^G' _orb_lazygit; fi      # Ctrl+G: git a tutto schermo

# ── un comando che qui non c'è: se è uno strumento di Kali parte da lì ──
(( $+functions[command_not_found_handler] )) && functions -c command_not_found_handler _orb_cnf
command_not_found_handler() {
  if (( $+commands[kali] )) && [[ -t 0 && -r /usr/share/orbita/kali.tsv ]] && command grep -q -- "^$1"$'\t' /usr/share/orbita/kali.tsv 2>/dev/null; then kali --manca "$@"; return; fi
  if (( $+functions[_orb_cnf] )); then _orb_cnf "$@"; else print -u2 -r -- "zsh: command not found: $1"; return 127; fi
}

# «sudo airmon-ng»: se qui non c'è e in Kali sì, va di là
if (( $+commands[kali] )); then sudo() {
  if [[ -t 0 && $1 == [A-Za-z0-9]* && $1 != *=* && $1 != */* && ! -x /usr/sbin/$1 && ! -x /sbin/$1 && ! -x /usr/local/sbin/$1 ]] && (( ! $+commands[$1] )) && command grep -q -- "^$1"$'\t' /usr/share/orbita/kali.tsv 2>/dev/null; then kali sudo "$@"; else command sudo "$@"; fi
}; fi

# ── aperto dalla voce: il comando è già scritto (e parte, se l'ha chiesto) ──
autoload -Uz add-zle-hook-widget
_orb_dice() { add-zle-hook-widget -d line-init _orb_dice; unset ORBITA_ZITTO; BUFFER=$_orb_detto; CURSOR=$#BUFFER; unset _orb_detto; [[ -n $_orb_parte ]] && zle .accept-line }
if [[ -n $ORBITA_COMANDO$ORBITA_SCRITTO ]]; then
  typeset -g _orb_detto=$ORBITA_COMANDO$ORBITA_SCRITTO _orb_parte=${ORBITA_COMANDO:+1}; unset ORBITA_COMANDO ORBITA_SCRITTO
  export ORBITA_ZITTO=1                                             # niente pianeta: c'è già da fare
  add-zle-hook-widget line-init _orb_dice
fi

# ── la voce in un terminale già aperto: il comando arriva qui dentro, senza passare dalla tastiera ──
# Una coda privata per ogni shell (cartella 0700): "1comando" lo scrive e lo lancia, "0comando" lo scrive soltanto.
if [[ -n $XDG_RUNTIME_DIR && -t 0 ]] && zmodload zsh/system 2>/dev/null; then
  typeset -g _orb_coda=$XDG_RUNTIME_DIR/orbita-ordini/guscio.$$ _orb_codafd
  if mkdir -p -m 700 ${_orb_coda:h} 2>/dev/null && command rm -f $_orb_coda && mkfifo -m 600 $_orb_coda 2>/dev/null && sysopen -rw -o cloexec -u _orb_codafd $_orb_coda 2>/dev/null; then
    _orb_ordine() {
      local r; IFS= read -r -u $_orb_codafd r || return
      if [[ $r[1] == 1 ]]; then        # da qui zsh non lascia premere Invio: si chiude la riga come fa Ctrl+C e il comando parte dalla prossima
        BUFFER=; zle -R; typeset -g _orb_detto=${r[2,-1]} _orb_parte=1; add-zle-hook-widget line-init _orb_dice; (sleep .05; kill -INT $$) &!
      else BUFFER=${r[2,-1]}; CURSOR=$#BUFFER; zle -R; fi
    }
    zle -N _orb_ordine; zle -F -w $_orb_codafd _orb_ordine
    autoload -Uz add-zsh-hook; _orb_via() { [[ $ZSH_SUBSHELL == 0 ]] && command rm -f $_orb_coda }; add-zsh-hook zshexit _orb_via
  fi
fi
return 0
