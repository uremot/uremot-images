# The window's title is its folder, or the program that runs. Those are what tells two terminals apart in a screenshot:
# the user and the host are the same in all of them.
#
# The prompt has two lines, and the second is only the sign. A short bright line with nothing else on it separates one
# command from the output before it.

# Non-interactive shells (scp, rsync, `bash -c`) must stay silent.
case $- in
    *i*) ;;
    *) return ;;
esac

# Nothing here waits for the window to be tiled. There was a 200ms settle at this
# point, and it existed for exactly one reason: the band was drawn by erasing to
# end of line, alacritty creates the pty at its own default size, i3 resizes a
# moment later, and the shell won that race and painted the first band 80 columns
# wide. No chrome is width-dependent any more, so the race has nothing to lose
# and the first prompt is 200ms earlier.
shopt -s checkwinsize histappend
HISTSIZE=10000
HISTFILESIZE=20000
HISTCONTROL=ignoreboth

alias ls='ls --color=auto'
alias grep='grep --color=auto'

# Tab completion for git branches, apt packages, ssh hosts and the rest.
#
# This file replaces Debian's stock ~/.bashrc, which is where the equivalent
# block normally lives, so without it completion is silently absent on a box
# that has git and apt and ssh on it and is meant for developers. Guarded rather
# than assumed present, so a base image that drops the package degrades to a
# plain shell instead of an error on every login.
if [ -f /usr/share/bash-completion/bash_completion ]; then
    . /usr/share/bash-completion/bash_completion
fi

# Colours are written as truecolor rather than as ANSI indices on purpose: the
# prompt is chrome, not program output, and it should not move when a program
# changes the palette. They are the same tokens the rest of the desktop uses:
# `accent` for who, `fg` for where, `accent` again for the sigil.
__uremot_id='\[\e[38;2;0;184;219m\]\u@\h \[\e[38;2;216;221;223m\]\w\[\e[0m\]'
__uremot_title='\[\e]0;\w\a\]'

PS1="${__uremot_title}${__uremot_id}"'\n\[\e[38;2;0;184;219m\]$\[\e[0m\] '

# While a program runs, the title is its name; the escape in PS1 puts the folder back at the next prompt. The name only,
# since a command's arguments and variables can hold a secret, and the title is in every screenshot. What isn't a command
# that bash knows, such as `TOKEN=...`, leaves the title alone.
#
# bash runs a DEBUG trap for no function or subshell, so completion and `$(...)` never set the title. The test for a
# terminal is needed: `bash -ic ...` into a pipe is interactive too, and would print the escape as text.
__uremot_title_program() {
    local program=${BASH_COMMAND%%[[:space:]]*}
    if [ -t 1 ] && type -t -- "$program" >/dev/null; then
        printf '\033]0;%s\007' "${program##*/}"
    fi
}
trap __uremot_title_program DEBUG
