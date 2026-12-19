/* M159 Phase 2 — language-preference matrix probe.
 * Embedded strings (langtest.rc): per scenario a STRINGTABLE id with a
 * controlled language coverage; each scenario loads via FindResourceExW /
 * FindResourceW / LoadStringW and self-grades against Windows semantics
 * (MSDN FindResourceEx + NT LdrResSearchResource as implemented by wine
 * dlls/ntdll/resource.c find_entry + locale.c get_resource_lcids).
 *
 * Scenario map (string ids):
 *  1..4   coverage {0x0409 en, 0x0000 neutral, 0x0407 de, 0x0401 ar}
 *         -> neutral request must pick the LANG_NEUTRAL variant (rank 0)
 *  11     coverage {0x0409 only}      -> neutral request -> en-US terminal
 *  21     coverage {0x0429 fa only}   -> neutral request -> FIRST-ENTRY fallback
 *  31     coverage {0x0407 de only}   -> explicit 0x0414 (sv) -> FAIL 1815
 *  41     coverage {0x0407 de only}   -> explicit 0x0407      -> de exact
 *  51     coverage {0x0809 en-GB,0x0409 en} -> explicit 0x0809 -> en-GB exact
 *  61     coverage {0x0409 en,0x0407 de}    -> explicit 0x0809 -> primary en
 *         (NT: exact miss -> locale-idx UI list -> primary en-GB->en; wine
 *          get_resource_lcids(explicit) = [exact, neutral]; observed Wine
 *          behavior recorded as-is)
 *  71..74 mixed completeness: 0x0409 has 4 strings, 0x0401 ar only 2
 *         -> LoadStringW 73/74 under ar must fail/empty, under en succeed
 */
#include <windows.h>
#include <stdio.h>

static void dump_block(DWORD id, LANGID want, const char* tag, const char* expect) {
    void* hmod = GetModuleHandleW(NULL);
    DWORD blk = (id >> 4) + 1;   /* LoadStringW id -> STRINGTABLE block */
    SetLastError(0);
    void* r = NULL;
    if (want == 0xFFFF) r = FindResourceW(hmod, MAKEINTRESOURCEW(blk), (LPCWSTR)RT_STRING);
    else                r = FindResourceExW(hmod, (LPCWSTR)RT_STRING, MAKEINTRESOURCEW(blk), want);
    DWORD err = GetLastError();
    if (!r) { printf("S[%s] want=%#06x -> MISS err=%lu expect=%s\n", tag, want, (unsigned long)err, expect); return; }
    HGLOBAL g = LoadResource(hmod, r);
    void* p = LockResource(g);
    DWORD sz = SizeofResource(hmod, r);
    if (!p || sz < 2) { printf("S[%s] want=%#06x -> EMPTY expect=%s\n", tag, want, expect); return; }
    /* scan all 16 slots; the first NON-EMPTY string identifies the variant */
    WORD slen = 0; DWORD off = 0, n = 0;
    for (int i = 0; i < 16; i++) {
        WORD L = *(WORD*)((BYTE*)p + off);
        if (L) { slen = L; n = (L < 60) ? L : 60;
                 memcpy((void*)((BYTE*)p + off + 2), (void*)(0), 0); /* noop */
                 break; }
        off += 2 + L * 2;
    }
    if (!slen) { printf("S[%s] want=%#06x -> ALL-16-EMPTY expect=%s\n", tag, want, expect); return; }
    WCHAR buf[64] = { 0 };
    memcpy(buf, (BYTE*)p + off + 2, n * 2);
    char out[128]; int o = 0;
    for (DWORD i = 0; i < n && o < 120; i++) {
        WCHAR c = buf[i];
        if (c >= 32 && c < 127) out[o++] = (char)c;
        else o += sprintf(out + o, "\\u%04x", c);
    }
    out[o] = 0;
    printf("S[%s] want=%#06x -> LOADED first=\"%s\" (%u wchars, size=%lu) expect=%s\n",
           tag, want, out, slen, (unsigned long)sz, expect);
}

static void loadstr(DWORD id, const char* tag, const char* expect) {
    SetLastError(0);
    WCHAR w[128]; DWORD err_before = GetLastError();
    int n = LoadStringW(GetModuleHandleW(NULL), id, w, 120);
    DWORD err = GetLastError();
    char out[256]; int o = 0;
    for (int i = 0; i < n && i < 120 && o < 240; i++) {
        if (w[i] >= 32 && w[i] < 127) out[o++] = (char)w[i];
        else o += sprintf(out + o, "\\u%04x", w[i]);
    }
    out[o] = 0;
    printf("S[%s] LoadStringW(id=%lu) -> %d chars \"%s\" err=%lu expect=%s\n",
           tag, (unsigned long)id, n, out, (unsigned long)err, expect);
}

static int g_lang_seen = 0; static WORD g_lang_ids[16];
static BOOL CALLBACK lang_cb(HMODULE h, LPCWSTR t, LPCWSTR n, WORD lang, LONG_PTR p) {
    (void)h; (void)t; (void)n; (void)p;
    if (g_lang_seen < 16) g_lang_ids[g_lang_seen] = lang;
    g_lang_seen++;
    return g_lang_seen < 8;
}
static int g_name_seen = 0;
static BOOL CALLBACK name_cb(HMODULE h, LPCWSTR t, LPWSTR n, LONG_PTR p) {
    (void)h; (void)t; (void)n; (void)p;
    g_name_seen++;
    return g_name_seen < 32;
}

int main(void) {
    LCID th = GetThreadLocale();
    printf("ENV GetUserDefaultLangID=%#06x GetUserDefaultUILanguage=%#06x "
           "GetSystemDefaultLangID=%#06x GetSystemDefaultUILanguage=%#06x "
           "GetThreadLocale=%#06lx GetThreadUILanguage=%#06x\n",
           GetUserDefaultLangID(), GetUserDefaultUILanguage(),
           GetSystemDefaultLangID(), GetSystemDefaultUILanguage(),
           (unsigned long)th, GetThreadUILanguage());
    dump_block(1,  0xFFFF, "S04-neutral4lang", "NEUTRAL:one (rank0 neutral)");
    dump_block(11, 0xFFFF, "S11-terminal-en", "EN:one-0409 (rank3 0x409)");
    dump_block(21, 0xFFFF, "S10-first-entry", "DE:only-0407 (first entry of {fa,de} block, entry order wins)");
    dump_block(31, 0x0414, "S11-missing-lang", "MISS err=1815");
    dump_block(41, 0x0407, "S01-explicit-de", "DE:one-0407 exact");
    dump_block(51, 0x0809, "S02-exact-engb", "GB:one-0809 exact");
    dump_block(61, 0x0809, "S03-primary-en", "EN or GB (primary-family rule; compare runtimes)");
    loadstr(71, "S12-en-full", "EN:mixed-1 (id71 en full)");
    loadstr(74, "S12-en-74", "EN:mixed-extra (id74 en only)");
    loadstr(73, "S12-en-extra", "EN:mixed-3 (id73 exists in en)");
    loadstr(81, "S12-ar-partial", "AR:mixed-block81 (id81 exists in ar)");
    loadstr(83, "S12-ar-missing", "MISS/empty (ar block lacks id83)");
    /* P5 (KE-14): real enum semantics — one callback per directory entry */
    g_lang_seen = 0;
    BOOL ok1 = EnumResourceLanguagesW(GetModuleHandleW(NULL), (LPCWSTR)RT_STRING,
                                      MAKEINTRESOURCEW(1), lang_cb, 0);
    printf("S[P5-langs] EnumResourceLanguagesW(blk1) -> ret=%d n=%d langs="
           "%#06x,%#06x,%#06x,%#06x expect=0,0401,0407,0409 (dir order)\n",
           ok1, g_lang_seen,
           (unsigned)g_lang_ids[0], (unsigned)g_lang_ids[1],
           (unsigned)g_lang_ids[2], (unsigned)g_lang_ids[3]);
    g_name_seen = 0;
    BOOL ok2 = EnumResourceNamesW(GetModuleHandleW(NULL), (LPCWSTR)RT_STRING,
                                  name_cb, 0);
    printf("S[P5-names] EnumResourceNamesW(RT_STRING) -> ret=%d n=%d expect=6\n",
           ok2, g_name_seen);
    g_name_seen = 0;
    BOOL ok3 = EnumResourceNamesW(GetModuleHandleW(NULL), (LPCWSTR)97,
                                  name_cb, 0);
    DWORD e3 = GetLastError();
    printf("S[P5-nomiss] EnumResourceNamesW(type97) -> ret=%d err=%lu expect=0,1813\n",
           ok3, (unsigned long)e3);
    printf("DONE\n");
    return 0;
}
