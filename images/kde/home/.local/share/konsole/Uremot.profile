# The one Konsole profile, the default (konsolerc): UremotOS's palette and JetBrains Mono.
[Appearance]
ColorScheme=Uremot
Font=JetBrains Mono,13,-1,5,400,0,0,0,0,0,0,0,0,0,0,1

[Cursor Options]
CursorShape=0

[General]
# Konsole falls back to $SHELL, which the Plasma session started by supervisord does not set: without a
# command it warned "Could not find ''" on every new terminal.
Command=/bin/bash
Name=Uremot
Parent=FALLBACK/

[Scrolling]
HistorySize=20000
