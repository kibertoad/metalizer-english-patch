@ECHO OFF
REM Runs the installer of the CD in drive D: in English. METALENG, in drive E:, copies
REM it to C:\METSETUP, changes its texts there, and the copy is deleted at the end.
IF NOT EXIST D:\METALIZE\INSTALL.EXE GOTO NOCD
E:\METALENG D:\METALIZE C:\METSETUP /I
IF ERRORLEVEL 1 GOTO GERMAN
C:
CD \METSETUP
D:\METALIZE\INSTALL.EXE
GOTO CLEAN
:GERMAN
REM An unfinished copy would take the room that the game needs.
E:\METALENG C:\METSETUP /C >NUL
ECHO The installer runs in German instead.
PAUSE
D:
CD \METALIZE
INSTALL
:CLEAN
C:
CD \
E:\METALENG C:\METSETUP /C >NUL
GOTO END
:NOCD
ECHO Drive D: has no CD with the installer of Metalizer.
:END
