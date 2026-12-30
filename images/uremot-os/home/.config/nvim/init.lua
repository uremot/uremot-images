-- Neovim is EDITOR and VISUAL here. These are settings only: no plugin and no colour scheme.

-- Absolute line numbers, not relative. On a screen that is read as an image,
-- the numbers are the only coordinate system the text has: with them a frame
-- carries addressable positions and "the error is at 214" survives being
-- screenshotted, without them a reader can only describe code by quoting it.
-- Relative numbering optimises for the person typing `12j`, and costs exactly
-- the property that matters here.
vim.opt.number = true
vim.opt.relativenumber = false

-- Which line the cursor is on, stated as a highlight rather than as a 2px bar
-- that survives no downscale at all.
vim.opt.cursorline = true

-- Always reserve the sign column. Without it the entire file shifts one column
-- sideways the moment a diagnostic appears, and a horizontal shift of every
-- glyph on screen is a full re-encode of the frame for no new information.
vim.opt.signcolumn = "yes"

-- No soft wrap: a wrapped line breaks the one-to-one relation between a screen
-- row and a line number, which is what the numbers above are for.
vim.opt.wrap = false
vim.opt.scrolloff = 3
vim.opt.sidescrolloff = 8

-- Yank goes to the X clipboard, which is what `read_clipboard` reads. This is
-- the standard nvim setting everyone sets, and here it doubles as the exact-text
-- path off this desktop: select, yank, read the bytes rather than transcribing
-- them out of a JPEG. `xclip` is installed, which is what the provider needs.
vim.opt.clipboard = "unnamedplus"

vim.opt.mouse = "a"
vim.opt.splitbelow = true
vim.opt.splitright = true
vim.opt.ignorecase = true
vim.opt.smartcase = true
vim.opt.undofile = true

-- `termguicolors` is deliberately left off.
--
-- Turning it on is the near-universal default in a modern nvim config, and it
-- is wrong on this desktop specifically. With it on, nvim paints syntax from
-- the colourscheme's own 24-bit palette and the terminal's 16 colours are
-- bypassed entirely. Those sixteen are not arbitrary here: they were solved in
-- OKLCH and spaced ~17 apart in BT.601 luma precisely because chroma is
-- subsampled 4:2:0 on the way out, and a colourscheme that was designed on a
-- monitor has no such property. Off, syntax highlighting inherits the
-- separation the terminal palette already guarantees.
--
-- If you install a colourscheme and it looks flat, this line is why.
vim.opt.termguicolors = false
