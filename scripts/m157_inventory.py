#!/usr/bin/env python3
"""M157 Phase 1 — corpus inventory builder.

Walks plugins/*/plugin.tsv, resolves each app's real executable on disk
(artifact or zip-unpacked payload, same resolution as the runners use),
assigns a diversity category, and emits docs/m157_inventory.tsv.

Categories (brief section 3 diversity requirements):
  sysinternals / nirsoft / archiver / editor / filemanager / registry /
  network / system-monitor / game / installer / builtin-w12 / other
"""
import os, glob, subprocess

REPO = "/home/z/my-project/workspace/miniwin-engineering"

CATS = {
    "sysinternals": "autoruns procexp procmon rammap bginfo zoomit diskmon adexplorer du64 sigcheck accesschk handle listdlls disk2vhd tcpview pslist psmark pendmoves contig sdelete streams strings sync testlimit loads adapters diskext efsdump junction pipelist regjump regdelnull shellrunas psfile psgetsid psinfo pskill psloggedon psloglist pspasswd psping psservice psshutdown pssuspend hex2dec cacheset clockres coreinfo livekd logonsessions autologon desktops shareenum adrestore",
    "nirsoft": "produkey searchmyfiles cports appcrashview advancedrun bulkfilechanger devmanview driverview dnsquerysniffer downtester hashmyfiles iconsext installedcodec macaddressview networktrafficview regscanner regdllview regfileexport runasdate servicewin shexview specialfoldersview usbdeview usblogview volumeid whatinstartup whois wirelessnetview winlister winlogonview filetypesman resourcesextract renamer untangle volumouse nircmd adinsight countrytraceroute accessenum downct",
    "archiver": "winrar WinRAR 7zsetup winraruninst winrarinstd 7z",
    "editor": "npp notepad hxd",
    "filemanager": "qdir winnc everything",
    "registry": "regedit winobj reg",
    "network": "putty pageant idman netgame",
    "system-monitor": "cpustres driverview usbdeview vmmap diskusage",
    "game": "mines fifteen towers lightup flood pattern solo untangle",
    "installer": "nppsetup 7zsetup",
}

def cat_for(name):
    n = name.lower()
    for c, keys in CATS.items():
        for k in keys.split():
            if n.startswith(k.lower()) or k.lower() in n:
                return c
    return "other"

def manifest(path):
    d = {}
    for line in open(path, encoding="utf-8", errors="replace"):
        parts = line.rstrip("\n").split("\t")
        if len(parts) >= 2 and parts[0] and not parts[0].startswith("#"):
            d.setdefault(parts[0], parts[1])
    return d

def resolve_exe(m):
    """Return the real exe path on disk, or '' if absent."""
    art = m.get("artifact", "")
    exe = m.get("exe", "")
    unpack = m.get("unpack", "")
    if m.get("sandbox_tree") and unpack != "zip":
        # installed apps live in a provisioned sandbox; find via evidence tree
        st = m.get("sandbox_tree", "")
        if st.startswith("$SANDBOX_OF:"):
            st = f"evidence/{m['sandbox_tree'][len('$SANDBOX_OF:'): ]}/sandbox"
        p = os.path.join(REPO, st, exe) if st else ""
        return p if p and os.path.isfile(p) else ""
    if unpack == "zip":
        if art and os.path.isfile(os.path.join(REPO, art)):
            dest = os.path.join(REPO, (art[:-4] + ".x") if art.endswith(".zip") else art + ".x")
            p = os.path.join(dest, exe)
            if os.path.isfile(p):
                return p
            # try legacy .x variants / portable dl unpack dir
            for cand in glob.glob(os.path.join(REPO, "artifacts/portable/unpacked", "*", exe)):
                return cand
        return ""
    p = os.path.join(REPO, art)
    return p if art and os.path.isfile(p) else ""

def main():
    rows = []
    # Local + fetched real-world applications (paths verified this session).
    LOCALS = [
        # Sysinternals / NirSoft locals (artifacts/sweep50/dl, sweep116, sweep118)
        ("autoruns64",   "artifacts/sweep50/dl/autoruns64/Autoruns64.exe"),
        ("bginfo64",     "artifacts/sweep50/dl/bginfo64/Bginfo64.exe"),
        ("coreinfo64",   "artifacts/sweep50/dl/coreinfoex64/Coreinfo64.exe"),
        ("cports",       "artifacts/sweep50/dl/cports/cports.exe"),
        ("diskmon64",    "artifacts/sweep50/dl/diskmon64/Diskmon64.exe"),
        ("pageant",      "artifacts/sweep50/dl/pageant/pageant.exe"),
        ("procexp64",    "artifacts/sweep50/dl/procexp64/procexp64.exe"),
        ("procmon64",    "artifacts/sweep50/dl/procmon64/Procmon64.exe"),
        ("produkey",     "artifacts/sweep50/dl/produkey/ProduKey.exe"),
        ("putty",        "artifacts/sweep50/dl/putty/putty.exe"),
        ("puttygen",     "artifacts/sweep50/dl/puttygen/puttygen.exe"),
        ("rammap64",     "artifacts/sweep50/dl/rammap64/RAMMap64.exe"),
        ("searchmyfiles","artifacts/sweep50/dl/searchmyfiles/SearchMyFiles.exe"),
        ("winmergeu",    "artifacts/sweep50/dl/winmergeu/WinMergeU.exe"),
        ("zoomit64",     "artifacts/sweep50/dl/zoomit64/ZoomIt64.exe"),
        ("winrar",       "artifacts/app3/winrar/WinRAR.exe"),
        ("notepadpp86",  "artifacts/app3/notepadpp/notepad++.exe"),
        ("idman642",     "artifacts/app3/idm/idman642build37.exe"),
        # fetched hash-pinned guests (.cache/miniwin/guests/*.x)
        ("tcpview64",    ".cache/miniwin/guests/tcpview64.x/tcpview64.exe"),
        ("everything",   ".cache/miniwin/guests/everything.x/everything.exe"),
        ("resourcesextract", ".cache/miniwin/guests/resourcesextract.x/ResourcesExtract.exe"),
        ("shexview",     ".cache/miniwin/guests/shexview.x/shexview.exe"),
        ("npp8981",      ".cache/miniwin/guests/npp.portable.x64.x/notepad++.exe"),
        ("notepad2mod",  ".cache/miniwin/guests/notepad2mod.portable.x/Notepad2.exe"),
        ("renamer",      ".cache/miniwin/guests/renamer.portable.x/ReNamer.exe"),
        ("usbdeview",    ".cache/miniwin/guests/usbdeview.x/USBDeview.exe"),
        ("hashmyfiles",  ".cache/miniwin/guests/hashmyfiles.x/HashMyFiles.exe"),
        ("devmanview",   ".cache/miniwin/guests/devmanview.x/DevManView.exe"),
        ("psloglist64",  ".cache/miniwin/guests/psloglist64/psloglist64.exe"),
        ("7zip-installer", ".cache/miniwin/guests/7zip.installer.x64/7z2501-x64.exe"),
        # batch-2 NirSoft (SHA-verified artifacts/portable/unpacked)
        ("runasdate",    "artifacts/portable/unpacked/runasdate/RunAsDate.exe"),
        ("winlister",    "artifacts/portable/unpacked/winlister/winlister.exe"),
        ("whatinstartup","artifacts/portable/unpacked/whatinstartup/WhatInStartup.exe"),
        ("specialfoldersview", "artifacts/portable/unpacked/specialfoldersview/SpecialFoldersView.exe"),
        ("driverview",   "artifacts/portable/unpacked/driverview/DriverView.exe"),
        ("installedcodec","artifacts/portable/unpacked/installedcodec/InstalledCodec.exe"),
        ("volumouse",    "artifacts/portable/unpacked/volumouse/volumouse.exe"),
        ("wirelessnetview","artifacts/portable/unpacked/wirelessnetview/WirelessNetView.exe"),
        ("serviwin",     "artifacts/portable/unpacked/servicewin/serviwin.exe"),
        ("dnsquerysniffer","artifacts/portable/unpacked/dnsquerysniffer/DNSQuerySniffer.exe"),
        ("downtester",   "artifacts/portable/unpacked/downtester/DownTester.exe"),
        ("regfileexport","artifacts/portable/unpacked/regfileexport/RegFileExport.exe"),
    ]
    for n, rel in LOCALS:
        p = os.path.join(REPO, rel)
        if os.path.isfile(p):
            rows.append((n, "x64", cat_for(n), p, os.path.getsize(p)))

    rows.sort(key=lambda r: r[0])
    # wine12 builtin PEs (guests built by wine itself; Arabic-locale resources,
    # delay-load imports — the KE-06 family). GUI-relevant subset + console
    # honesty rows.
    BUILTINS = ("notepad.exe regedit.exe explorer.exe write.exe hh.exe "
                "system32/winemine.exe system32/winecfg.exe system32/cmd.exe")
    for b in BUILTINS.split():
        p = f"/home/z/my-project/workspace/w12wpfx/drive_c/windows/{b}"
        if os.path.isfile(p):
            n = "w12_" + os.path.basename(p).lower()
            rows.append((n, "x64", "builtin-w12", p, os.path.getsize(p)))
    for mf in sorted(glob.glob(os.path.join(REPO, "plugins/*/plugin.tsv"))):
        name = os.path.basename(os.path.dirname(mf))
        m = manifest(mf)
        exe = resolve_exe(m)
        if not exe:
            continue
        real = os.path.realpath(exe)
        if any(os.path.realpath(r[3]) == real for r in rows):
            continue  # same binary already inventoried under its canonical name
        rows.append((name, m.get("arch", "?"), cat_for(name), exe, os.path.getsize(exe)))
    out = os.path.join(REPO, "docs", "m157_inventory.tsv")
    with open(out, "w") as f:
        f.write("name\tarch\tcategory\texe\tbytes\n")
        for r in rows:
            f.write("\t".join(str(x) for x in r) + "\n")
    cats = {}
    for r in rows:
        cats[r[2]] = cats.get(r[2], 0) + 1
    print(f"inventory: {len(rows)} apps -> {out}")
    for c in sorted(cats, key=lambda x: -cats[x]):
        print(f"  {c:15s} {cats[c]}")

if __name__ == "__main__":
    main()
