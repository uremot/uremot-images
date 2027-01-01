" Neovim is EDITOR and VISUAL here. These are settings only: no plugin and no colour scheme. A person's own init.lua or
" init.vim is read instead of this file. This is Vim script because Neovim looks for an init.lua in the home only.

" Absolute line numbers, not relative. On a screen that is read as an image,
" the numbers are the only coordinate system the text has: with them a frame
" carries addressable positions and "the error is at 214" survives being
" screenshotted, without them a reader can only describe code by quoting it.
" Relative numbering optimises for the person typing `12j`, and costs exactly
" the property that matters here.
set number
set norelativenumber

" Which line the cursor is on, stated as a highlight rather than as a 2px bar
" that survives no downscale at all.
set cursorline

" Always reserve the sign column. Without it the entire file shifts one column
" sideways the moment a diagnostic appears, and a horizontal shift of every
" glyph on screen is a full re-encode of the frame for no new information.
set signcolumn=yes

" No soft wrap: a wrapped line breaks the one-to-one relation between a screen
" row and a line number, which is what the numbers above are for.
set nowrap
set scrolloff=3
set sidescrolloff=8

" Yank goes to the X clipboard, which is what `read_clipboard` reads. This is
" the standard nvim setting everyone sets, and here it doubles as the exact-text
" path off this desktop: select, yank, read the bytes rather than transcribing
" them out of a JPEG. `xclip` is installed, which is what the provider needs.
set clipboard=unnamedplus

set mouse=a
set splitbelow
set splitright
set ignorecase
set smartcase
set undofile

" Off, so that syntax has the terminal's 16 colours, which stay apart in the video (alacritty.toml says why). A colour
" scheme with colours of its own looks flat until you turn this on.
set notermguicolors
