# The window's title is its folder and the running command. Those are what tells two terminals apart in a screenshot: the
# user and the host are the same in all of them.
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

# Title tracks the foreground command while it runs; the PS1 escape above puts
# the directory back at the next prompt. Safe as a DEBUG trap because bash does
# not inherit DEBUG into functions or subshells without `functrace`, so command
# substitution never fires it, and PROMPT_COMMAND is unset so nothing competes.
# The tty test is not redundant with the interactive guard above: `bash -ic ...`
# with a pipe on stdout is interactive and would print the escape as text. `if`
# rather than `&&` so the trap always returns 0.
trap 'if [ -t 1 ]; then printf "\033]0;%s\007" "$BASH_COMMAND"; fi' DEBUG
