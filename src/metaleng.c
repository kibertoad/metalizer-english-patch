/* METALENG.EXE: makes Metalizer (Greenwood, 1998) English.
 *
 *     METALENG [folder]      writes ENGLISH.VDF into the game's folder
 *     METALENG [folder] /U   deletes it again
 *
 * The game opens every *.VDF in its folder, and takes a file from the archive
 * with the newest date. So the patch only adds an archive, and the game's own
 * files stay as they are. Most of what goes into it is on the game's disc: an
 * unfinished English version in METAL1.VDF. METALENG.DAT, beside this program,
 * has the texts that were missing or are better now.
 *
 * 16-bit DOS, large model, Open Watcom. See tools/build.py for METALENG.DAT.
 */
#include <direct.h>
#include <io.h>
#include <malloc.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned long u32;

#define FOLDER 0x80000000UL
#define LAST 0x40000000UL
#define DATE ((18UL << 25) | (12UL << 21) | (24UL << 16)) /* 1998-12-24 */

#define ENTRIES 1044  /* in the German text table of the update */
#define ENGLISH 1022  /* the English table matches it up to here */
#define PREFIX 904    /* "D_": which language's files the game opens */
#define TEXTS 64002U  /* bytes of text in a table, before its offsets */
#define OFFSETS 2019
#define PILOTS 50

typedef struct {
    u32 at, size;
} Part;

typedef struct {
    char folder[13], name[13];
    u32 at, size;
} File;

static const char *const menu[] = {"CAMP", "LOAD", "MPG", "QUIT", "SOUND", "SPG"};
#define MENUS 6

static File files[64];
static int count;
static char out_path[160], new_path[160], old_path[160];
static FILE *out;
static u8 buffer[8192];
static u32 crc_table[256];

static void fail(const char *what, const char *name)
{
    printf("\nMETALENG: %s %s\nThe game was not changed.\n", what, name);
    if (out) {
        fclose(out);
        remove(new_path);
    }
    exit(1);
}

static void get(FILE *f, void *to, u16 size)
{
    if (fread(to, 1, size, f) != size) fail("a file is too short:", "is it damaged?");
}

static void put(const void *from, u16 size)
{
    if (fwrite(from, 1, size, out) != size) fail("can't write", "ENGLISH.VDF. Is the disk full?");
}

static void go(FILE *f, u32 at)
{
    if (fseek(f, at, SEEK_SET)) fail("can't read", "a file");
}

static void copy(FILE *from, u32 at, u32 size)
{
    go(from, at);
    while (size) {
        u16 n = size > sizeof buffer ? sizeof buffer : (u16)size;
        get(from, buffer, n);
        put(buffer, n);
        size -= n;
    }
}

static u32 crc(FILE *f, Part part)
{
    u32 c = 0xFFFFFFFFUL;
    u16 i, n;
    go(f, part.at);
    while (part.size) {
        n = part.size > sizeof buffer ? sizeof buffer : (u16)part.size;
        get(f, buffer, n);
        for (i = 0; i < n; i++) c = crc_table[(u8)(c ^ buffer[i])] ^ (c >> 8);
        part.size -= n;
    }
    return c ^ 0xFFFFFFFFUL;
}

/* An entry's name in an archive is 12 characters, filled up with spaces. */
static void padded(char *to, const char *name)
{
    memset(to, ' ', 12);
    memcpy(to, name, strlen(name));
}

#pragma pack(push, 1)
typedef struct {
    char name[12];
    u32 at, size, unused;
} Entry;
#pragma pack(pop)

static int entry_in(FILE *f, u32 root, u32 number, const char *name, Entry *e)
{
    char wanted[12];
    padded(wanted, name);
    for (;; number++) {
        go(f, root + number * sizeof *e);
        get(f, e, sizeof *e);
        if (!memcmp(e->name, wanted, 12)) return 1;
        if (e->size & LAST) return 0;
    }
}

static Part find(FILE *f, const char *folder, const char *name)
{
    Entry e;
    Part part;
    u32 root;
    go(f, 0x11E);
    get(f, &root, 4);
    if (!entry_in(f, root, 0, folder, &e) || !entry_in(f, root, e.at, name, &e))
        fail("the game's archives lack", name);
    part.at = e.at;
    part.size = e.size & 0x3FFFFFFFUL;
    return part;
}

static FILE *archive(const char *folder, const char *name)
{
    static char path[160];
    char magic[12];
    FILE *f;
    sprintf(path, "%s%s", folder, name);
    f = fopen(path, "rb");
    if (!f) fail("can't open", path);
    go(f, 0x100);
    get(f, magic, 12);
    if (memcmp(magic, "PSVDSC_V1.10", 12)) fail("isn't an archive of Metalizer:", path);
    return f;
}

static void begin(const char *folder, const char *name)
{
    File *f = &files[count++];
    strcpy(f->folder, folder);
    strcpy(f->name, name);
    f->at = ftell(out);
}

static void end(void)
{
    files[count - 1].size = ftell(out) - files[count - 1].at;
}

/* The text table: the disc's English one with the entries of METALENG.DAT.
 * The last ones, which only the update has, are all in METALENG.DAT. */
static void text_table(FILE *dat, FILE *base, FILE *update, Part english, Part german)
{
    u8 *old = _fmalloc(TEXTS), *text = _fmalloc(TEXTS);
    static u16 from[OFFSETS], to[OFFSETS];
    u16 left, next = 0xFFFF, i, at = 0, size;
    u8 length;
    static u8 line[256];

    if (!old || !text) fail("not enough memory:", "400 KB must be free");
    go(base, english.at);
    get(base, old, TEXTS);
    get(base, from, sizeof from);
    go(update, german.at + TEXTS);
    get(update, to, sizeof to);
    _fmemset(text, 0, TEXTS);

    get(dat, &left, 2);
    for (i = 0; i < ENTRIES; i++) {
        if (next == 0xFFFF && left) {
            get(dat, &next, 2);
            get(dat, &length, 1);
            get(dat, line, length);
            left--;
        }
        to[i] = at;
        if (i == next) {
            _fmemcpy(text + at, line, length);
            at += length;
            next = 0xFFFF;
        } else if (i == PREFIX) {
            /* The voices and films exist in German only. With "D_" the game
             * finds them, and the English files under the German names. */
            _fmemcpy(text + at, "D_", 2);
            at += 2;
        } else if (i < ENGLISH) {
            size = from[i + 1] - from[i];
            _fmemcpy(text + at, old + from[i], size);
            at += size;
        } else {
            /* A German entry that the English table lacks: only unused ones
             * are left here, the first of them a line of digits. */
            static u16 g[2];
            go(update, german.at + TEXTS + 2UL * i);
            get(update, g, 4);
            size = g[1] - g[0];
            if (size) {
                go(update, german.at + g[0]);
                get(update, buffer, size);
                _fmemcpy(text + at, buffer, size);
                at += size;
            }
        }
    }
    to[ENTRIES] = at;
    /* 16 empty lines of 80 characters after the texts, which the game fills. */
    for (i = 0; i < 16; i++) to[1999 + i] = at + 80 * i;

    begin("DAT", "TEXT_D.DAT");
    put(text, TEXTS);
    put(to, sizeof to);
    end();
    _ffree(old);
    _ffree(text);
}

/* The pilots: the pictures and skills of the disc's file, new biographies. */
static void pilots(FILE *dat, FILE *base, Part mps)
{
    static u32 from[PILOTS], to[PILOTS];
    u32 start, before, total;
    u16 n, i, size;

    begin("WARRIOR", "D_PILOT.MPS");
    start = ftell(out);
    copy(base, mps.at, 0x10A + sizeof to);
    go(base, mps.at + 0x10A);
    get(base, from, sizeof from);
    get(dat, &n, 2);
    if (n != PILOTS) fail("METALENG.DAT", "is damaged");
    for (i = 0; i < PILOTS; i++) {
        to[i] = ftell(out) - start;
        get(dat, &before, 4);
        get(dat, &size, 2);
        copy(base, mps.at + from[i], before);
        put(&size, 2);
        get(dat, buffer, size);
        put(buffer, size);
    }
    total = ftell(out) - start;
    copy(base, mps.at + mps.size - 4, 4);
    end();
    go(out, start + 0x104);
    put(&total, 4);
    go(out, start + 0x10A);
    put(to, sizeof to);
    fseek(out, 0, SEEK_END);
}

static void directory(int folders)
{
    static const char title[] = "Metalizer English patch\r\n";
    struct {
        u16 count, files;
        u32 date, size;
        u16 entry;
        u32 root;
    } head;
    Entry e;
    u32 size = ftell(out);
    int i, k = folders;

    go(out, 0);
    memset(buffer, 0x1A, 256);
    memcpy(buffer, title, sizeof title - 1);
    put(buffer, 256);
    put("PSVDSC_V1.10\r\n\r\n", 16);
    head.count = folders + count;
    head.files = count;
    head.date = DATE;
    head.size = size;
    head.entry = sizeof e;
    head.root = 0x122;
    put(&head.count, 2);
    put(&head.files, 2);
    put(&head.date, 4);
    put(&head.size, 4);
    put(&head.entry, 2);
    put(&head.root, 4);
    e.unused = 0;
    for (i = 0; i < count; i++) {
        if (i && !strcmp(files[i].folder, files[i - 1].folder)) continue;
        padded(e.name, files[i].folder);
        e.at = folders + i;
        e.size = FOLDER | (--k ? 0 : LAST);
        put(&e, sizeof e);
    }
    for (i = 0; i < count; i++) {
        padded(e.name, files[i].name);
        e.at = files[i].at;
        e.size = files[i].size;
        if (i + 1 == count || strcmp(files[i].folder, files[i + 1].folder)) e.size |= LAST;
        put(&e, sizeof e);
    }
}

int main(int argc, char **argv)
{
    static char folder[130], path[160], magic[10];
    FILE *dat, *base, *update;
    Part german, english, mps, part;
    u32 want[3], c, sum;
    u16 missions, size;
    int i, k, had, undo = 0;
    char name[13], *slash;

    puts("METALENG: English patch for Metalizer (Greenwood, 1998)");
    for (i = 1; i < argc; i++) {
        if (!stricmp(argv[i], "/U")) undo = 1;
        else if (argv[i][0] == '/' || folder[0] || strlen(argv[i]) > 120) {
            puts("METALENG [folder of the game] [/U]\n"
                 "Without a folder, the current one is used. /U takes the patch away.");
            return 1;
        } else strcpy(folder, argv[i]);
    }
    if (folder[0] && !strchr("\\/:", folder[strlen(folder) - 1])) strcat(folder, "\\");
    sprintf(out_path, "%sENGLISH.VDF", folder);
    sprintf(new_path, "%sENGLISH.TMP", folder);
    sprintf(old_path, "%sENGLISH.OLD", folder);

    if (undo) {
        if (remove(out_path)) {
            printf(access(out_path, 0) ? "There is no %s to delete.\n"
                                       : "Can't delete %s. Is it write-protected?\n", out_path);
            return 1;
        }
        puts("The game is German again.");
        return 0;
    }

    for (i = 0; i < 256; i++) {
        for (c = i, k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320UL ^ (c >> 1) : c >> 1;
        crc_table[i] = c;
    }
    strncpy(path, argv[0], sizeof path - 14);
    slash = strrchr(path, '\\');
    strcpy(slash ? slash + 1 : path, "METALENG.DAT");
    dat = fopen(path, "rb");
    if (!dat) fail("can't open", path);
    get(dat, magic, 10);
    if (memcmp(magic, "METALENG2", 10)) fail("isn't the right file:", path);
    get(dat, &sum, 4);
    part.at = 14;
    part.size = filelength(fileno(dat)) - 14;
    if (crc(dat, part) != sum) fail(path, "is damaged");
    go(dat, 14);
    get(dat, want, sizeof want);

    update = archive(folder, "METAL.VDF");
    base = archive(folder, "METAL1.VDF");
    german = find(update, "DAT", "TEXT_D.DAT");
    english = find(base, "DAT", "TEXT_E.DAT");
    mps = find(base, "WARRIOR", "E_PILOT.MPS");
    puts("Checking the game's files...");
    if (crc(update, german) != want[0] || crc(base, english) != want[1] || crc(base, mps) != want[2])
        fail("this is another version of the game,", "which the patch doesn't know.");

    out = fopen(new_path, "w+b");
    if (!out) fail("can't write", new_path);
    puts("Writing ENGLISH.VDF...");
    /* Room for the directory, whose size depends on the number of files. */
    {
        u32 here = ftell(dat);
        u16 n, id;
        u8 length;
        get(dat, &n, 2);
        while (n--) {
            get(dat, &id, 2);
            get(dat, &length, 1);
            get(dat, buffer, length);
        }
        get(dat, &missions, 2);
        go(dat, here);
    }
    if (missions > 50) fail("METALENG.DAT", "is damaged");
    memset(buffer, 0, sizeof buffer);
    put(buffer, 0x122 + sizeof(Entry) * (4 + 1 + MENUS + missions + 1));

    /* The folders and the files in each stand in the order of their names. */
    text_table(dat, base, update, english, german);
    for (i = 0; i < MENUS; i++) {
        sprintf(name, "E_%s.PUT", menu[i]);
        part = find(base, "ICONS", name);
        name[0] = 'D';
        begin("ICONS", name);
        copy(base, part.at, part.size);
        end();
    }
    get(dat, &missions, 2);
    while (missions--) {
        get(dat, name, 12);
        name[12] = 0;
        for (i = 11; name[i] == ' '; i--) name[i] = 0;
        get(dat, &size, 2);
        get(dat, buffer, size);
        begin("MISSION", name);
        put(buffer, size);
        end();
    }
    pilots(dat, base, mps);
    directory(4);
    if (fclose(out)) {
        out = 0;
        remove(new_path);
        fail("can't write", new_path);
    }
    out = 0;
    fclose(base);
    fclose(update);
    fclose(dat);
    /* An earlier ENGLISH.VDF is kept until the new one has its name. */
    remove(old_path);
    had = !rename(out_path, old_path);
    if (rename(new_path, out_path)) {
        if (had) rename(old_path, out_path);
        remove(new_path);
        fail("can't replace", out_path);
    }
    remove(old_path);
    puts("Done: the game is English now. Voices and films stay German.");
    return 0;
}
