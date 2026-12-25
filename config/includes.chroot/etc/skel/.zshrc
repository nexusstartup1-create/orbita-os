# Orbita OS · zsh in stile Kali, con i colori di Orbita

# ── opzioni ─────────────────────────────────────────────
setopt autocd interactivecomments magicequalsubst nonomatch notify numericglobsort promptsubst
WORDCHARS=${WORDCHARS//\/}
PROMPT_EOL_MARK=""
HISTFILE=~/.zsh_history
HISTSIZE=10000
SAVEHIST=20000
setopt hist_expire_dups_first hist_ignore_dups hist_ignore_space hist_verify share_history

# ── completamento ───────────────────────────────────────
source /usr/share/orbita/terminale/avvio.zsh
zstyle ':completion:*' menu select
zstyle ':completion:*' matcher-list 'm:{a-zA-Z}={A-Za-z}'
zstyle ':completion:*' list-colors "${(s.:.)LS_COLORS}"
zstyle ':completion:*:descriptions' format '%F{#A8C8FF}── %d ──%f'

# ── tasti ───────────────────────────────────────────────
bindkey -e
bindkey '^[[1;5C' forward-word      # Ctrl+→
bindkey '^[[1;5D' backward-word     # Ctrl+←
bindkey '^[[H' beginning-of-line
bindkey '^[[F' end-of-line
bindkey '^[[3~' delete-char
bindkey '^U' backward-kill-line

# ── prompt su due righe (stile Kali) ────────────────────
# ┌──(utente㉿orbita)-[~/cartella]
# └─$
autoload -Uz vcs_info
zstyle ':vcs_info:git:*' formats ' %F{#8FD3F0} %b%f'
precmd() {
  vcs_info
  print -Pn "\e]0;%n@%m: %~\a"        # titolo della finestra
}
if [[ $EUID -eq 0 ]]; then
  _U='%F{#FFB4AB}' ; _S='#'           # root: in evidenza
else
  _U='%F{#A8C8FF}' ; _S='$'
fi
_L='%F{#3F78D8}'
PROMPT=$'${_L}┌──(%B'${_U}$'%n㉿%m%b${_L})-[%B%F{#E2E2E9}%(6~.%-1~/…/%4~.%5~)%b${_L}]${vcs_info_msg_0_}\n${_L}└─%B'${_U}${_S}$'%b%f '
RPROMPT='%(?..%F{#FFB4AB}✗ %?%f )%F{#5A6475}%*%f'

# ── colori ──────────────────────────────────────────────
export LESS_TERMCAP_md=$'\e[1;38;2;168;200;255m' LESS_TERMCAP_me=$'\e[0m' LESS_TERMCAP_us=$'\e[4;38;2;143;211;240m' LESS_TERMCAP_ue=$'\e[0m'
alias grep='grep --color=auto'
alias diff='diff --color=auto'
alias ip='ip --color=auto'

# eza al posto di ls, bat al posto di cat (se installati)
if command -v eza >/dev/null; then
  alias ls='eza --icons=auto --group-directories-first'
  alias ll='eza -l --icons=auto --git --group-directories-first'
  alias la='eza -la --icons=auto --git --group-directories-first'
  alias tree='eza --tree --icons=auto'
else
  alias ls='ls --color=auto'; alias ll='ls -lh'; alias la='ls -lah'
fi
command -v batcat >/dev/null && alias cat='batcat --paging=never --style=plain' && export BAT_THEME=ansi

# scorciatoie utili
alias ..='cd ..'
alias ...='cd ../..'
alias porte='ss -tulpn'                 # chi è in ascolto sulla rete
alias mioip='curl -s ifconfig.me; echo' # IP pubblico
alias strumenti='orbita-strumenti'

# ── plugin ──────────────────────────────────────────────
[ -f /usr/share/zsh-autosuggestions/zsh-autosuggestions.zsh ] && {
  source /usr/share/zsh-autosuggestions/zsh-autosuggestions.zsh
  ZSH_AUTOSUGGEST_HIGHLIGHT_STYLE='fg=#5A6475'
}
[ -f /usr/share/doc/fzf/examples/key-bindings.zsh ] && source /usr/share/doc/fzf/examples/key-bindings.zsh   # Ctrl+R cronologia, Ctrl+T file
[ -f /etc/zsh_command_not_found ] && source /etc/zsh_command_not_found
# va caricato per ultimo
[ -f /usr/share/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh ] && {
  source /usr/share/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh
  ZSH_HIGHLIGHT_STYLES[command]='fg=#A8C8FF,bold'
  ZSH_HIGHLIGHT_STYLES[builtin]='fg=#A8C8FF,bold'
  ZSH_HIGHLIGHT_STYLES[alias]='fg=#A8C8FF,bold'
  ZSH_HIGHLIGHT_STYLES[unknown-token]='fg=#FFB4AB'
  ZSH_HIGHLIGHT_STYLES[path]='fg=#8FD3F0,underline'
  ZSH_HIGHLIGHT_STYLES[single-quoted-argument]='fg=#8FD9A8'
  ZSH_HIGHLIGHT_STYLES[double-quoted-argument]='fg=#8FD9A8'
}

# le aggiunte di Orbita: git nel prompt, tempi, z, p, Esc Esc (togli questa riga per farne a meno)
[ -r /usr/share/orbita/terminale/orbita.zsh ] && source /usr/share/orbita/terminale/orbita.zsh

# benvenuto: il pianeta gira finché non inizi a scrivere (pianeta spento per toglierlo)
if [[ -o interactive && -t 0 && -t 1 && -z "$ZSH_EXECUTION_STRING" && "$TERM_PROGRAM" != vscode ]] && command -v pianeta >/dev/null; then
  () {
    local k=$(mktemp) t; vcs_info
    ORBITA_TASTI=$k ORBITA_PROMPT=${(%%)${(e)PROMPT}} pianeta --saluto
    [[ $? -eq 4 ]] && { rm -f $k; exit }
    t=$(<$k); rm -f $k; [[ -n $t ]] && print -rz -- "$t"
  }
fi
