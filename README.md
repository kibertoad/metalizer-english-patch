# Metalizer English patch

Play Metalizer (Greenwood Entertainment, 1998), a German strategy game for DOS, in English.

**[Download from the latest release](https://github.com/kibertoad/metalizer-english-patch/releases/latest)**

| Part of the game | With the patch |
|---|---|
| Menus, interface, combat messages | English |
| Mission briefings and objectives | English |
| Pilot biographies | English |
| Installer and sound setup (with rust-dos) | English |
| Speech in combat and in the installer, films | Still German |

## What you need

- Your own copy of the game: the German release on two CDs, or the "2 in 1 Pack: Metalizer and
  Echelon". The patch doesn't include the game.
- A DOS emulator. We recommend [rust-dos](https://github.com/dividebysandwich/rust-dos), which can
  install the game, patch it and start it by itself with our ready-made configuration. You can also use
  DOSBox or one of its forks, but then you
  [set up the emulator and run the patch yourself](#play-with-dosbox-or-another-emulator).

## Play with rust-dos (recommended)

You need the game as CD images for this.

1. Download rust-dos and extract it into a new folder. Until its version 1.11.1 is out, use this
   [development build for Windows](https://pub-8865f6cbd6b9447bad92e25c574ee851.r2.dev/rust-dos-dev-build-2026-12-25-173108Z.zip):
   version 1.11.0 and older can't run the patch by themselves.
2. Download `metalizer-english-rust-dos.zip` from the
   [latest release](https://github.com/kibertoad/metalizer-english-patch/releases/latest) and extract it
   into the same folder. It has the patch and a ready-made
   [configuration](rust-dos/rust-dos.conf), so there is nothing to set up.
3. Copy your CD image into the folder `disc`: the `.cue` file and its `.bin`, or those of both CDs. For
   other images, see [here](docs/rust-dos.md#cd-images).
4. Start `rust-dos.exe`. The game's installer starts by itself after some seconds, in English.
   [These are the buttons to press](docs/rust-dos.md#the-games-installer).

When the installer ends, the patch runs and the game starts in English. From then on, `rust-dos.exe`
starts the game right away.

Have you installed the game already? Copy its `METALIZE` folder into the folder `game` before step 4,
and the installer is skipped.

## Play with DOSBox or another emulator

The patch also runs in DOSBox, its forks such as DOSBox Staging and DOSBox-X, and DOS itself. This takes
more manual work, as there is no ready-made configuration for them:

1. Set up the emulator with a folder as drive C: and the game's CD as drive D:, and install the game.
2. Extract `metalizer-english-patch.zip` from the
   [latest release](https://github.com/kibertoad/metalizer-english-patch/releases/latest) into the
   game's folder, the one with `BATTLE.EXE` in it.
3. At the emulator's DOS prompt, type these lines, with your folder in place of `\METALIZE` if it is
   another one:

   ```
   C:
   CD \METALIZE
   METALENG
   ```

4. Wait for `Done: the game is English now.` Then start the game as you always do.

`METALENG.EXE` is a DOS program, so double-clicking it in today's Windows doesn't work.

## Update the patch

- With rust-dos: extract the new `metalizer-english-rust-dos.zip` over the old files, delete
  `game\METALIZE\RDPATCH.TXT`, and start rust-dos. If you changed `rust-dos.conf`, keep your own.
- With another emulator: extract the new zip over the old files and run `METALENG` again.

## Go back to German

Delete `ENGLISH.VDF` from the game's folder. The patch only adds this file, and leaves the game's own
files as they are.

## If something goes wrong

If the patch stops with an error, the game stays as it was. For rust-dos and the game's sound, see
[more here](docs/rust-dos.md#if-something-goes-wrong).

| Message | What to do |
|---|---|
| `can't open METAL.VDF` | You aren't in the game's folder. Go there with `CD`, or name it: `METALENG C:\METALIZE` |
| `can't open` a path that ends in `METALENG.DAT` | Extract all of the zip. `METALENG.DAT` must be beside `METALENG.EXE` |
| `damaged, or from another version of the game` | Install the game again and retry. If the message stays, the patch doesn't know your release: please [open an issue](https://github.com/kibertoad/metalizer-english-patch/issues) with the message and the release you have |
| `a file is too short`, `can't read a file`, `the game's archives lack` or `isn't an archive of Metalizer` | A file of the game is damaged. Install the game again and retry |
| `can't write` | The game's folder is read-only, or the disk is full |

Found a mistake in the English texts?
[Open an issue](https://github.com/kibertoad/metalizer-english-patch/issues) too.

## More

- [More about playing with rust-dos](docs/rust-dos.md)
- [Changing the texts, building and releasing](docs/development.md)
- [How the patch works](docs/internals.md)

Metalizer and its texts belong to their owners. This is an unofficial fan translation, not connected
with them. The [license](LICENSE) covers the patch's own code.
