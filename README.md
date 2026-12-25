# Metalizer English patch

Makes Metalizer (Greenwood Entertainment, 1998), a German strategy game for DOS, playable in
English.

The game's disc holds an unfinished English version that the German release never uses. The patch
switches it on, translates what it had left in German, and rewrites its briefings and biographies.

| Part of the game | With the patch |
|---|---|
| Menus, interface, combat messages | English |
| Mission briefings and objectives | English, newly translated |
| Pilot biographies | English, newly translated from the longer German ones |
| Speech in combat, films | German |

You need your own copy of the game. This repository has no files of it, and the patch takes the rest
of the English version from your installation. It works with these releases, which have the same
archives of texts and graphics (the newest is from 9 April 1998):

- the German release on two CDs (volume names `METALIZER_1` and `METALIZER_2`)
- the "2 in 1 Pack: Metalizer and Echelon"

With any other version it stops and changes nothing.

## Installing

Install the game first (from CD 1 of the two), in any of the installer's three sizes. Copy
`METALENG.EXE` and `METALENG.DAT` from [`dist`](dist) into one folder, and run the program in DOS or a
DOS emulator with the game's folder:

```
METALENG C:\METALIZE
```

It writes one new file, `ENGLISH.VDF`, into that folder. The game's own files stay as they are.

To get the German game back, delete `ENGLISH.VDF` or run `METALENG C:\METALIZE /U`.

### With rust-dos

A version of rust-dos with `patch=` in `[launch]`
([dividebysandwich/rust-dos#5376](https://github.com/dividebysandwich/rust-dos/pull/5376)) runs the
patch by itself before the game's first start. Put the two files in a folder, mount it, and name the
program:

```ini
[drives]
C=game
D="disc/Metalizer.cue" cdrom
E=patch -ro

[launch]
patch=E:\METALENG.EXE C:\METALIZE
game=C:\METALIZE\BATTLE.EXE
```

With the two CDs, list both images, and press Ctrl+F4 to change them when the game asks for the other
one:

```ini
D="disc/METALIZER_1.ccd" "disc/METALIZER_2.ccd" cdrom
```

rust-dos runs each patch once. After an update of this patch, delete its line in
`C:\METALIZE\RDPATCH.TXT` to run it again.

## Changing the texts

The texts are in [`text`](text): `interface.txt`, `briefings.txt` and `pilots.txt`. The biography
screen doesn't show double quotes.

Building needs Python 3, Open Watcom 2 and an installed game:

```sh
sh build.sh path/to/METALIZE
```

- `tools/build.py` packs the texts into `dist/METALENG.DAT`. With `--vdf` it also writes the archive
  that the DOS program should make, to compare the two.
- `src/metaleng.c` is the DOS program.
- `tools/vdf.py` and `tools/lz.py` describe the game's archives and its text compression.

## How it works

The game opens every `*.VDF` in its folder and takes each file from the archive with the newest date.
`ENGLISH.VDF` is dated after the game's own update, so its files win.

Entry 904 of the text table is `D_` or `E_`, and starts the names of all files that depend on the
language. The disc has speech and films under `D_` only, so the patch leaves the entry at `D_` and puts
the English files under the German names.

The unused English briefings are older than the game's last update. They give outdated time limits for
missions 14, 25 and 30, and wrong directions for 23 and 32. The new ones follow the updated German
texts.

## Copyright

Metalizer and its texts belong to their owners. This is an unofficial fan translation, not connected
with them. The license covers the patch's own code.
