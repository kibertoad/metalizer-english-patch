# How the patch works

The game's disc holds an unfinished English version that the German release never uses. The patch
switches it on, translates what it had left in German, and replaces its briefings and biographies with
new translations. The biographies are translated from the German ones, which are longer. All parts
that the disc has in English come from the player's own installation.

## The archive

The game opens every `*.VDF` in its folder and takes each file from the archive with the newest date.
`ENGLISH.VDF` is dated after the game's own update, so its files win.

## The language prefix

Entry 904 of the text table is `D_` or `E_`, and starts the names of all files that depend on the
language. The disc has speech and films under `D_` only, so the patch leaves the entry at `D_` and puts
the English files under the German names.

## What is read from the installation

`METALENG.DAT` has only the new texts. When it runs, `METALENG.EXE` takes the rest from the player's
game:

- the English texts, menu pictures and pilots of the disc's unfinished version
- the indent of each interface text, from the German one
- the tab positions and numbers beside the weapons' labels
- the callsign, age and kills at the start of each biography

## The briefings

The unused English briefings are older than the game's last update. They give outdated time limits for
missions 14, 25 and 30, and wrong directions for 23 and 32. The new ones follow the updated German
texts.

## The installer

The installer, `INSTALL.EXE`, reads its texts from `INSTALL.CFG`, whose bytes have their highest bit
turned round, and its pictures from `D_INST.VDF`. Both have German and English entries, but the program
always takes the German ones (`D_`), and the English pictures aren't on the disc. It takes all files from
the current folder, so a changed copy of them is enough, and the CD stays as it is.

`METALENG D:\METALIZE C:\METSETUP /I` makes that folder: a copy of the installer's files without the
films, with English texts in the German entries of `INSTALL.CFG`, and with the pictures of QUIT and BACK
and the last page in `D_INST.VDF`. It checks the checksums of these two files first. `METALENG
C:\METSETUP /C` deletes the folder, and refuses one that `/I` didn't make. `rust-dos/patch/SETUP.BAT`
runs both around the installer, and falls back to the German installer when `/I` fails.

The installer copies the two files into the game's folder, where its sound setup uses them. So that is
English too. The game's folder of an installation that was made in German keeps its German sound setup.

## Supported releases

`METALENG.EXE` compares the checksum of everything that it reads from the game (the two text tables, the
pilot file and the six menu pictures) before it writes anything, and stops at a file that it doesn't
know. The archives' directories, which only locate these files, have no checksum. The two-CD release
(volume names `METALIZER_1` and `METALIZER_2`) and the "2 in 1 Pack: Metalizer and Echelon" have the
same archives of texts and graphics, the newest from 9 April 1998.
