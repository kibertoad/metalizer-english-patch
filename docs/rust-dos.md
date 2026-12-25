# Playing with rust-dos

The steps are in the [README](../README.md#play-with-rust-dos-recommended). This page has the details.

The ready-made configuration needs `patch=` in `[launch]`, which rust-dos has after version 1.11.0
([dividebysandwich/rust-dos#5376](https://github.com/dividebysandwich/rust-dos/pull/5376)).

## The folder

```
rust-dos.exe    with its other files
rust-dos.conf   the settings for the game
disc            your CD images
game            the emulated drive C:, where the installer puts the game
patch           the English patch, and SETUP.BAT, which runs the installer in English
```

On Linux and macOS, or with an installed rust-dos, start it with `rust-dos --config rust-dos.conf`.

## CD images

`rust-dos.conf` takes all `.cue` files in the folder `disc`. For images of another kind, change the
ending in its `D=` line, for example:

```ini
D="disc/*.ccd" cdrom
```

rust-dos reads `.cue`, `.ccd`, `.mds`, `.chd` and `.iso`. Name the images of two CDs so that the first CD
comes first, such as `METALIZER_1.cue` and `METALIZER_2.cue`. When the game asks for the other CD, press
Ctrl+F4.

## The game's installer

It starts after some seconds, in which `SETUP.BAT` copies it from the CD to make it English. It is used
with the mouse.

1. SOUNDSETUP: click `Sound Blaster pro / 16 / AWE`, then `220`, `7` and `1`, then `OK`.
2. Click `TEST`. `OK` comes back when the sound has played. Click it.
3. INSTALLATION: click a size. `Extended installation` (120 MB) is the largest.
4. Click `C:` and press Enter to accept `C:\METALIZE`. The patch looks for the game there.
5. README: click `QUIT`. The patch runs and the game starts.

The copy takes about 120 MB in `game\METSETUP`, and is deleted when the installer ends. If you close rust-dos
before that, delete the folder yourself.

## If something goes wrong

| Problem | What to do |
|---|---|
| `Drive D: has no CD with the installer of Metalizer.` | rust-dos found no CD image, or not the first CD. If the folder `disc` has no `.cue` file, copy the image there, or change the `D=` line ([above](#cd-images)) |
| The game has no sound, or stops with `Sound Error 21` | The sound isn't set up. In the game's main menu click `SOUNDSETUP`, or run `SNDSETUP` in `C:\METALIZE`, and do steps 1 and 2 above |
| `The installer runs in German instead.` | The line above it says why the English one couldn't be made. The German one installs the same game: its `VERLASSEN` is QUIT, and `Erweiterte Installation` the largest size |
| The game is still German | The patch stopped with an error. Type `E:\METALENG C:\METALIZE` at the DOS prompt to see it, and look it up in the [README](../README.md#if-something-goes-wrong) |

rust-dos runs each patch once, and lists it in `game\METALIZE\RDPATCH.TXT`. Delete that file to run the
patch again.

## What was tested

The development build of 25 December 2026 (commit 30ff6bb17) on Windows, with this configuration and
images of both releases: the installer, the patch, the main menu, the start of a campaign, the city, and a
pilot's biography.
