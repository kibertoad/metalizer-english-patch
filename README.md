# Metalizer English patch

Play Metalizer (Greenwood Entertainment, 1998), a German strategy game for DOS, in English.

**[Download the patch](https://github.com/kibertoad/metalizer-english-patch/releases/latest)**
(`metalizer-english-patch.zip`)

| Part of the game | With the patch |
|---|---|
| Menus, interface, combat messages | English |
| Mission briefings and objectives | English |
| Pilot biographies | English |
| Speech in combat, films | Still German |

## What you need

- Your own copy of the game: the German release on two CDs, or the "2 in 1 Pack: Metalizer and
  Echelon". The patch doesn't include the game.
- DOS or a DOS emulator, such as DOSBox or [rust-dos](https://github.com/dividebysandwich/rust-dos).
  The patch is a DOS program, so double-clicking it in today's Windows doesn't work.

## Install the patch

1. Install the game, if you haven't yet. Any of the installer's three sizes will do.
2. Download `metalizer-english-patch.zip` and extract it into the game's folder, the one with
   `BATTLE.EXE` in it.
3. Start your DOS emulator and go to its DOS prompt.
4. Type these lines, pressing Enter after each. If you installed the game somewhere else, use that
   folder in place of `\METALIZE`.

   ```
   C:
   CD \METALIZE
   METALENG
   ```

5. Wait for `Done: the game is English now.` Then start the game as you always do.

You do this once. The patch adds one file, `ENGLISH.VDF`, and leaves the game's own files as they are.

With rust-dos you can also have the patch
[installed automatically](docs/rust-dos.md) before the game's first start.

## Update the patch

Extract the new zip over the old files and run `METALENG` again.

## Go back to German

Delete `ENGLISH.VDF` from the game's folder, or type `METALENG /U` there.

## If something goes wrong

If the patch stops with an error, the game stays as it was.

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

- [Automatic installation with rust-dos](docs/rust-dos.md)
- [Changing the texts, building and releasing](docs/development.md)
- [How the patch works](docs/internals.md)

Metalizer and its texts belong to their owners. This is an unofficial fan translation, not connected
with them. The [license](LICENSE) covers the patch's own code.
