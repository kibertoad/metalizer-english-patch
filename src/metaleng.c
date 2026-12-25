/* METALENG.EXE: makes Metalizer (Greenwood, 1998) English.
 *
 *     METALENG [folder]      writes ENGLISH.VDF into the game's folder
 *     METALENG [folder] /U   deletes it again
 *     METALENG CD FOLDER /I  prepares the game's installer in English
 *     METALENG FOLDER /C     deletes what /I made
 *
 * The game opens every *.VDF in its folder, and takes a file from the archive
 * with the newest date. So the patch only adds an archive, and the game's own
 * files stay as they are. Most of what goes into it is on the game's disc: an
 * unfinished English version in METAL1.VDF. METALENG.DAT, beside this program,
 * has the texts that were missing or are better now. What those need of the
 * game (indents, the numbers beside the weapons' labels, the pilots' callsigns,
 * ages and kills) is read from the installed game too.
 *
 * 16-bit DOS, large model, Open Watcom. See tools/build.py for METALENG.DAT.
 */
#include <direct.h>
#include <dos.h>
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
#define BIOGRAPHY 2000 /* a pilot's compressed biography is shorter */

typedef struct {
    u32 at, size;
} Part;

typedef struct {
    char folder[13], name[13];
    u32 at, size;
} File;

/* Everything that is read from the game's files, with its CRC-32 without the
 * last `cut` bytes. The last 4 bytes of the pilots are the file's own checksum,
 * which makes the CRC-32 of every whole pilot file the same. So that file is
 * checked without them first, and then with them. */
static const struct {
    const char *folder, *name;
    u32 crc;
    u8 cut;
} known[] = {
    {"DAT", "TEXT_D.DAT", 0xE2AAF45BUL, 0}, /* in METAL.VDF, the others in METAL1.VDF */
    {"DAT", "TEXT_E.DAT", 0x8D96F099UL, 0},
    {"WARRIOR", "E_PILOT.MPS", 0xFCD4CBCCUL, 4},
    {"WARRIOR", "E_PILOT.MPS", 0xFFFFFFFFUL, 0},
    {"ICONS", "E_CAMP.PUT", 0xE2B96920UL, 0},
    {"ICONS", "E_LOAD.PUT", 0x647DC148UL, 0},
    {"ICONS", "E_MPG.PUT", 0xFA4A284EUL, 0},
    {"ICONS", "E_QUIT.PUT", 0x6788B458UL, 0},
    {"ICONS", "E_SOUND.PUT", 0x94DC9E8DUL, 0},
    {"ICONS", "E_SPG.PUT", 0x0CAD60CAUL, 0},
};
#define KNOWN (sizeof known / sizeof *known)
/* The installer's archive, D_INST.VDF, and its texts, INSTALL.CFG. They are the
 * same on all known discs. */
#define ARCHIVE_CRC 0xF7167009UL
#define SETUP_CRC 0x9E9D906DUL
#define SETUP_SIZE 7742U
enum { GERMAN, ENGLISH_TEXTS, PILOT_FILE, MENU = 4 };
#define MENUS (KNOWN - MENU)

static File files[64];
static int count;
static const char *undone = "The game was not changed.", *target = "ENGLISH.VDF";
static char out_path[160], new_path[160], old_path[160];
static FILE *out;
static u8 buffer[8192];
static u32 crc_table[256];

static void fail(const char *what, const char *name)
{
    printf("\nMETALENG: %s %s\n%s\n", what, name, undone);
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
    if (fwrite(from, 1, size, out) != size) {
        printf("\nIs the disk full?");
        fail("can't write", target);
    }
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

static u8 *table(FILE *f, Part part, u16 *offsets)
{
    u8 *text = _fmalloc(TEXTS);
    if (!text) fail("not enough memory:", "400 KB must be free");
    go(f, part.at);
    get(f, text, TEXTS);
    get(f, offsets, OFFSETS * sizeof *offsets);
    return text;
}

#define LABELS 8

/* The text table: the disc's English one with the entries of METALENG.DAT.
 * The last ones, which only the update has, are all in METALENG.DAT. */
static void text_table(FILE *dat, FILE *base, FILE *update, Part english, Part german)
{
    static u16 from[OFFSETS], old[OFFSETS], to[OFFSETS];
    static char label[LABELS][32], translation[LABELS][32];
    static u8 line[256];
    u8 *en = table(base, english, from), *de = table(update, german, old);
    u8 *text = _fmalloc(TEXTS), *was;
    u16 left, next = 0xFFFF, i, at = 0, size, k;
    u8 length, labels;

    if (!text) fail("not enough memory:", "400 KB must be free");
    _fmemset(text, 0, TEXTS);
    get(dat, &labels, 1);
    if (labels > LABELS) fail("METALENG.DAT", "is damaged");
    for (k = 0; k < labels; k++) {
        get(dat, label[k], 32);
        get(dat, translation[k], 32);
    }

    get(dat, &left, 2);
    for (i = 0; i < ENTRIES; i++) {
        if (next == 0xFFFF && left) {
            get(dat, &next, 2);
            get(dat, &length, 1);
            get(dat, line, length);
            left--;
        }
        to[i] = at;
        was = de + old[i];
        size = old[i + 1] - old[i];
        /* A weapon's data: a label, then a tab position and a number. */
        for (k = 0; k < labels; k++) {
            u16 n = strlen(label[k]);
            if (size > n && !_fmemcmp(was, label[k], n) && was[n] == 3) break;
        }
        if (i == next) {
            /* The text gets the indent of the German one. */
            for (k = 0; k < size && was[k] == ' '; k++) text[at++] = ' ';
            _fmemcpy(text + at, line, length);
            at += length;
            next = 0xFFFF;
        } else if (k < labels) {
            u16 n = strlen(label[k]), m = strlen(translation[k]);
            _fmemcpy(text + at, translation[k], m);
            _fmemcpy(text + at + m, was + n, size - n);
            at += m + size - n;
        } else if (i == PREFIX) {
            /* The voices and films exist in German only. With "D_" the game
             * finds them, and the English files under the German names. */
            _fmemcpy(text + at, "D_", 2);
            at += 2;
        } else if (i < ENGLISH) {
            size = from[i + 1] - from[i];
            _fmemcpy(text + at, en + from[i], size);
            at += size;
        } else {
            /* A German entry that the English table lacks: only unused ones
             * are left here, the first of them a line of digits. */
            _fmemcpy(text + at, was, size);
            at += size;
        }
    }
    _fmemcpy(to + ENTRIES, old + ENTRIES, (OFFSETS - ENTRIES) * sizeof *to);
    to[ENTRIES] = at;
    /* 16 empty lines of 80 characters after the texts, which the game fills. */
    for (i = 0; i < 16; i++) to[1999 + i] = at + 80 * i;

    begin("DAT", "TEXT_D.DAT");
    put(text, TEXTS);
    put(to, sizeof to);
    end();
    _ffree(en);
    _ffree(de);
    _ffree(text);
}

/* Expands the start of a compressed text, up to `room` bytes. tools/lz.py
 * describes the compression. Returns the size, or 0 if it isn't such a text. */
static u16 expand(const u8 *from, u16 left, u8 *to, u16 room)
{
    u16 at = 0, token, n, back;
    u8 flags = 0, bit = 0;
#define NEXT (left ? (left--, *from++) : (bad = 1, 0))
    int bad = 0;
    while (at < room) {
        if (!bit) {
            flags = NEXT;
            bit = 0x80;
        }
        if (!(flags & bit)) {
            to[at++] = NEXT;
        } else {
            token = NEXT;
            token |= (u16)NEXT << 8;
            if (!token) break;
            back = token >> 4;
            n = token & 15;
            if (!n) {
                for (n = back + 16; n && at < room && !bad; n--) to[at++] = NEXT;
            } else {
                n = n == 1 ? NEXT + 16 : n + 1;
                if (back >= at) return 0;
                for (; n && at < room; n--, at++) to[at] = to[at - back - 1];
            }
        }
        if (bad) return 0;
        bit >>= 1;
    }
#undef NEXT
    return at;
}

/* The start of a biography, which stays as it is: the lines with the callsign,
 * age and kills, and the empty ones after them. */
static u16 head_size(const u8 *text, u16 size)
{
    u16 i, lines = 0;
    if (size < 10 || memcmp(text, "\5Callsign:", 10)) return 0;
    for (i = 0; i + 1 < size; i++) {
        if (text[i] != '\r' || text[i + 1] != '\n') continue;
        if (++lines < 3) continue;
        while (i + 1 < size && text[i] == '\r' && text[i + 1] == '\n') i += 2;
        return i;
    }
    return 0;
}

/* Finds the biography in a pilot's entry, which ends with it: its size, and
 * that many bytes. Returns its place in the entry, and the head of its text. */
static u32 biography(FILE *base, u32 at, u32 size, u8 *head, u16 *length)
{
    static u8 text[256];
    u16 n = size > BIOGRAPHY ? BIOGRAPHY : (u16)size, i;
    go(base, at + size - n);
    get(base, buffer, n);
    for (i = 0; i + 20 < n; i++) {
        if (*(u16 *)(buffer + i) != n - i - 2) continue;
        *length = head_size(text, expand(buffer + i + 2, n - i - 2, text, sizeof text));
        if (*length < 23) continue;
        memcpy(head, text, *length);
        return size - n + i;
    }
    fail("a pilot has no biography:", "are the game's files damaged?");
    return 0;
}

/* The pilots: the pictures and skills of the disc's file, new biographies. */
static void pilots(FILE *dat, FILE *base, Part mps)
{
    static u32 from[PILOTS + 1], to[PILOTS];
    static u8 head[256];
    u32 start, before, total;
    u16 n, i, size, length, token;
    u8 flags = 0x80;

    begin("WARRIOR", "D_PILOT.MPS");
    start = ftell(out);
    copy(base, mps.at, 0x10A + sizeof to);
    go(base, mps.at + 0x10A);
    get(base, from, sizeof to);
    go(base, mps.at + 0x104);
    get(base, &from[PILOTS], 4);
    get(dat, &n, 2);
    if (n != PILOTS) fail("METALENG.DAT", "is damaged");
    for (i = 0; i < PILOTS; i++) {
        to[i] = ftell(out) - start;
        before = biography(base, mps.at + from[i], from[i + 1] - from[i], head, &length);
        copy(base, mps.at + from[i], before);
        /* The head as the first 8 items of the compressed text: a run of all
         * but 7 bytes, and these. What follows starts with its own flags. */
        get(dat, &n, 2);
        size = 3 + length + n;
        token = (length - 7 - 16) << 4;
        /* A token of 0 would be the end of the text. */
        if (!token || n > sizeof buffer) fail("METALENG.DAT", "is damaged");
        put(&size, 2);
        put(&flags, 1);
        put(&token, 2);
        put(head, length);
        get(dat, buffer, n);
        put(buffer, n);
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

/* A file in the setup folder, which shows that this program made the folder. */
#define MARK "METALENG.TMP"

/* Opens a file of the setup folder for writing. */
static void create(const char *folder, const char *name)
{
    static char shown[160];
    sprintf(new_path, "%s%s", folder, name);
    strcpy(shown, new_path);
    target = shown;
    out = fopen(new_path, "w+b");
    if (!out) fail("can't write", new_path);
}

static void finish(void)
{
    FILE *f = out;
    out = 0;
    if (fclose(f)) {
        remove(new_path);
        fail("can't write", new_path);
    }
}

/* Copies the files that match, except the films, which the installer leaves
 * on the CD. The copies aren't write-protected, as the files on a CD are. */
static int copy_files(const char *from, const char *pattern, const char *to)
{
    static char path[160];
    struct find_t found;
    int n = 0;
    unsigned more;
    sprintf(path, "%s%s", from, pattern);
    for (more = _dos_findfirst(path, _A_NORMAL | _A_RDONLY | _A_ARCH, &found); !more; more = _dos_findnext(&found)) {
        FILE *f;
        if (!memcmp(found.name, "METALV", 6)) continue;
        sprintf(path, "%s%s", from, found.name);
        f = fopen(path, "rb");
        if (!f) fail("can't open", path);
        create(to, found.name);
        copy(f, 0, found.size);
        finish();
        fclose(f);
        n++;
    }
    return n;
}

/* INSTALL.CFG with the texts of METALENG.DAT. The file is lines of text, all
 * of whose bytes but the line ends have their highest bit turned round. */
static void texts_of_installer(FILE *dat, const char *from, const char *to)
{
    static char path[160], section[32], line[256], wanted[32], key[32], text[128];
    static u8 disc[SETUP_SIZE];
    Part whole;
    FILE *f;
    u32 list = ftell(dat);
    u16 i, at = 0, n, left, used = 0;
    u8 size;

    sprintf(path, "%sINSTALL.CFG", from);
    f = fopen(path, "rb");
    if (!f) fail("can't open", path);
    whole.at = 0;
    whole.size = filelength(fileno(f));
    if (whole.size != SETUP_SIZE || crc(f, whole) != SETUP_CRC)
        fail("damaged, or from another version of the game:", "INSTALL.CFG");
    go(f, 0);
    get(f, disc, SETUP_SIZE);
    fclose(f);

    create(to, "INSTALL.CFG");
    get(dat, &left, 2);
    list += 2;
    while (at < SETUP_SIZE) {
        for (n = 0; at < SETUP_SIZE && disc[at] != '\n'; at++) {
            if (disc[at] != '\r' && n < sizeof line - 1) line[n++] = disc[at] ^ 0x80;
        }
        at++;
        line[n] = 0;
        if (line[0] == '[') {
            strncpy(section, line + 1, sizeof section - 1);
            if (strchr(section, ']')) *strchr(section, ']') = 0;
        } else if (!memcmp(line, "D_", 2)) {
            go(dat, list);
            for (i = 0; i < left; i++) {
                get(dat, wanted, sizeof wanted);
                get(dat, key, sizeof key);
                get(dat, &size, 1);
                if (size >= sizeof text) fail("METALENG.DAT", "is damaged");
                get(dat, text, size);
                text[size] = 0;
                n = strlen(key);
                if (!strcmp(wanted, section) && !memcmp(line, key, n) && line[n] == '=') {
                    strcpy(line + n + 1, text);
                    used++;
                    break;
                }
            }
        }
        n = strlen(line);
        for (i = 0; i < n; i++) line[i] ^= 0x80;
        put(line, n);
        put("\r\n", 2);
    }
    if (used != left) fail("METALENG.DAT", "doesn't fit the installer");
    finish();
}

/* Puts the English pictures and the last page into the copy of D_INST.VDF, the
 * only archive that the installer opens: after its end, and their places into
 * its directory. */
static void installer_files(FILE *dat, const char *to)
{
    static char path[160], name[13];
    Part whole;
    Entry e;
    u16 n, size, i;
    u32 root, number, at;

    sprintf(path, "%sD_INST.VDF", to);
    target = path;
    out = fopen(path, "r+b");
    if (!out) fail("can't open", path);
    strcpy(new_path, path);
    whole.at = 0;
    whole.size = filelength(fileno(out));
    if (crc(out, whole) != ARCHIVE_CRC) fail("damaged, or from another version of the game:", "D_INST.VDF");
    get(dat, &n, 2);
    for (i = 0; i < n; i++) {
        get(dat, name, 12);
        get(dat, &size, 2);
        if (size > sizeof buffer) fail("METALENG.DAT", "is damaged");
        go(out, 0x11E);
        get(out, &root, 4);
        go(out, root);
        get(out, &e, sizeof e);
        for (number = e.at;; number++) {
            go(out, root + number * sizeof e);
            get(out, &e, sizeof e);
            if (!memcmp(e.name, name, 12)) break;
            if (e.size & LAST) fail("the installer lacks", name);
        }
        fseek(out, 0, SEEK_END);
        at = ftell(out);
        get(dat, buffer, size);
        put(buffer, size);
        e.at = at;
        e.size = size | e.size & LAST;
        go(out, root + number * sizeof e);
        put(&e, sizeof e);
    }
    finish();
}

/* A folder in which the installer from the CD runs in English. The installer
 * takes everything from the current folder, and a CD can't be changed: so the
 * folder gets a copy of its files, and the English ones go into that. */
static void prepare(FILE *dat, const char *from, const char *to, u32 pictures, u32 texts)
{
    static char path[160], other[160];

    undone = "Nothing was installed.";
    sprintf(path, "%sMETAL1.VDF", from);
    if (access(path, 0)) fail("this isn't the game's folder on the CD:", from);
    strcpy(path, to);
    path[strlen(path) - 1] = 0;
    if (mkdir(path)) {
        sprintf(other, "%s" MARK, to);
        if (access(other, 0)) fail("can't make the folder, or it is there already:", path);
    }
    /* First of all the file by which clean() knows the folder. */
    create(to, MARK);
    finish();
    puts("Preparing the installer in English...");
    copy_files(from, "*.*", to);
    sprintf(path, "%sUPDATE\\", from);
    sprintf(other, "%sUPDATE", to);
    mkdir(other);
    strcat(other, "\\");
    copy_files(path, "*.*", other);

    go(dat, texts);
    texts_of_installer(dat, from, to);

    go(dat, pictures);
    installer_files(dat, to);
}

/* Deletes a folder's files, and MARK only after all others: without it, clean()
 * and prepare() would refuse what is left. */
static void delete_files(const char *folder)
{
    static char path[160];
    struct find_t found;
    sprintf(path, "%s*.*", folder);
    while (!_dos_findfirst(path, _A_NORMAL | _A_RDONLY | _A_ARCH, &found)) {
        char name[160];
        int last = !strcmp(found.name, MARK) && _dos_findnext(&found);
        sprintf(name, "%s%s", folder, last ? MARK : found.name);
        if (remove(name) || last) return;
    }
}

/* Deletes the folder of prepare(), which is known by the file MARK. */
static int clean(char *folder)
{
    static char path[160];
    sprintf(path, "%s" MARK, folder);
    if (!folder[0] || access(path, 0)) {
        printf("%s isn't a folder that /I made.\n", folder);
        return 1;
    }
    sprintf(path, "%sUPDATE\\", folder);
    delete_files(path);
    path[strlen(path) - 1] = 0;
    rmdir(path);
    delete_files(folder);
    folder[strlen(folder) - 1] = 0;
    if (rmdir(folder)) {
        printf("Can't delete all of %s.\n", folder);
        return 1;
    }
    return 0;
}

int main(int argc, char **argv)
{
    static char folder[130], second[130], path[160], magic[10];
    FILE *dat, *base, *update;
    static Part parts[KNOWN];
    Part part;
    u32 c, sum;
    u16 missions, size;
    int i, k, had, undo = 0, setup = 0, cleaning = 0;
    u32 pictures, texts;
    char name[13], *slash;

    puts("METALENG: English patch for Metalizer (Greenwood, 1998)");
    for (i = 1; i < argc; i++) {
        if (!stricmp(argv[i], "/U")) undo = 1;
        else if (!stricmp(argv[i], "/I")) setup = 1;
        else if (!stricmp(argv[i], "/C")) cleaning = 1;
        else if (argv[i][0] == '/' || second[0] || strlen(argv[i]) > 120) goto usage;
        else strcpy(folder[0] ? second : folder, argv[i]);
    }
    if (setup != (second[0] != 0) || undo + setup + cleaning > 1 || cleaning && !folder[0]) {
    usage:
        puts("METALENG [folder of the game] [/U]\n"
             "Without a folder, the current one is used. /U takes the patch away.\n"
             "METALENG D:\\METALIZE C:\\METSETUP /I\n"
             "prepares the installer of the CD in drive D: in English, in C:\\METSETUP.\n"
             "METALENG C:\\METSETUP /C deletes that folder.");
        return 1;
    }
    if (second[0] && second[strlen(second) - 1] != '\\') strcat(second, "\\");
    if (folder[0] && !strchr("\\/:", folder[strlen(folder) - 1])) strcat(folder, "\\");
    sprintf(out_path, "%sENGLISH.VDF", folder);
    sprintf(new_path, "%sENGLISH.TMP", folder);
    sprintf(old_path, "%sENGLISH.OLD", folder);

    if (cleaning) return clean(folder);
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
    if (memcmp(magic, "METALENG4", 10)) fail("isn't the right file:", path);
    get(dat, &sum, 4);
    part.at = 14;
    part.size = filelength(fileno(dat)) - 14;
    if (crc(dat, part) != sum) fail(path, "is damaged");
    go(dat, 14);
    get(dat, &missions, 2);
    get(dat, &pictures, 4);
    get(dat, &texts, 4);
    if (missions > 50) fail("METALENG.DAT", "is damaged");
    if (setup) {
        prepare(dat, folder, second, pictures, texts);
        puts("Done: the installer is English.");
        return 0;
    }

    update = archive(folder, "METAL.VDF");
    base = archive(folder, "METAL1.VDF");
    puts("Checking the game's files...");
    for (i = 0; i < KNOWN; i++) {
        FILE *from = i == GERMAN ? update : base;
        part = parts[i] = find(from, known[i].folder, known[i].name);
        part.size -= known[i].cut;
        if (crc(from, part) != known[i].crc)
            fail("damaged, or from another version of the game:", known[i].name);
    }

    out = fopen(new_path, "w+b");
    if (!out) fail("can't write", new_path);
    puts("Writing ENGLISH.VDF...");
    /* Room for the directory, whose size depends on the number of files. */
    memset(buffer, 0, sizeof buffer);
    put(buffer, 0x122 + sizeof(Entry) * (4 + 1 + MENUS + missions + 1));

    go(dat, 24);
    /* The folders and the files in each stand in the order of their names. */
    text_table(dat, base, update, parts[ENGLISH_TEXTS], parts[GERMAN]);
    for (i = MENU; i < KNOWN; i++) {
        strcpy(name, known[i].name);
        name[0] = 'D';
        begin("ICONS", name);
        copy(base, parts[i].at, parts[i].size);
        end();
    }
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
    pilots(dat, base, parts[PILOT_FILE]);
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
