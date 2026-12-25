# Automatic installation with rust-dos

rust-dos can run the patch by itself before the game's first start. This needs a version with `patch=`
in `[launch]`
([dividebysandwich/rust-dos#5376](https://github.com/dividebysandwich/rust-dos/pull/5376)), which is
newer than 1.11.0. With an older one, [install the patch by hand](../README.md#install-the-patch).

1. Extract `metalizer-english-patch.zip` into a folder of its own, here `patch`.
2. Mount that folder in the game's configuration, and name the program:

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
