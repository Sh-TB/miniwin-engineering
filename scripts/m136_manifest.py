#!/usr/bin/env python3
# M136 PILOT_100_MANIFEST.csv generator: all 100 rows; batch-1 filled from
# actual execution evidence; everything else honestly PENDING/NOT_TESTED.
import csv, os, json, hashlib
REPO = "/home/z/my-project/workspace/miniwin-engineering"
EV = f"{REPO}/evidence/pilot100"

NAMES = [
 "7-Zip","WinRAR","PeaZip","FreeCommander","Total Commander","Double Commander",
 "Everything","WinDirStat","WizTree","FreeFileSync",
 "Process Explorer","Process Monitor","Autoruns","TCPView","RAMMap","VMMap",
 "Disk2vhd","BgInfo","AccessEnum","WinObj",
 "PuTTY","WinSCP","FileZilla Client","KiTTY","Tftpd64","Advanced IP Scanner",
 "Angry IP Scanner","Wireshark","Nmap","MobaXterm",
 "Notepad++","Notepad2","Notepad3","SciTE","Geany","PSPad","HxD","WinMerge",
 "Beyond Compare","Resource Hacker",
 "IrfanView","XnView","FastStone Image Viewer","Paint.NET","GIMP","Inkscape",
 "Greenshot","ShareX","ScreenToGif","PhotoFiltre",
 "SumatraPDF","Foxit PDF Reader","PDF-XChange Editor","Adobe Acrobat Reader",
 "LibreOffice","AbiWord","WinDjView","Calibre","DjVuLibre","PDF24 Creator",
 "VLC","MPC-HC","foobar2000","AIMP","Audacity","Winamp","GOM Player",
 "PotPlayer","VirtualDub","Media Player Classic",
 "CPU-Z","GPU-Z","HWiNFO","Speccy","CrystalDiskInfo","CrystalDiskMark",
 "Process Hacker","Core Temp","Open Hardware Monitor","AIDA64",
 "KeePass","Ditto Clipboard","7+ Taskbar Tweaker","Classic Shell",
 "Open-Shell","Rufus","Ventoy","TeraCopy","TreeSize Free","Revo Uninstaller",
 "Minesweeper","DOSBox","ScummVM","Lazarus IDE","Inno Setup","NSIS",
 "Free Pascal IDE","VeraCrypt","Blender","Sublime Text",
]
assert len(NAMES) == 100, len(NAMES)

# batch-1 facts (all from this session; nothing invented)
B1 = {
 1:  {"exe":"artifacts/pilot100/dl/7z2409-x64.exe","ver":"24.09","url":"https://www.7-zip.org/a/7z2409-x64.exe"},
 2:  {"exe":"artifacts/portable/dl/WinRAR712.exe","ver":"7.12","url":"(sweep116 manifest, verified 7415b18099d4...)"},
 3:  {"exe":"artifacts/pilot100/dl/tcmd1150x64.exe","ver":"11.50","url":"https://totalcommander.ch/win/tcmd1150x64.exe"},
 4:  {"exe":"artifacts/portable/dl/everything64.exe","ver":"1.4.1","url":"(sweep082 manifest)"},
 5:  {"exe":"artifacts/pilot100/dl/dc/doublecmd/doublecmd.exe","ver":"1.1.30",
      "url":"https://github.com/doublecmd/doublecmd/releases/download/v1.1.30/doublecmd-1.1.30.x86_64-win64.zip"},
}
BLOCKED1 = {
 6:  ("PeaZip","download dead: github release asset 9B Not Found (api rate-limited, 2 versions tried)"),
 7:  ("FreeCommander","download dead: freecommander.com returned 239B page (2 URL variants)"),
 8:  ("WinDirStat","download dead: github release asset 9B Not Found"),
 9:  ("WizTree","download dead: diskanalyzer.com returned 17KB HTML not installer"),
 10: ("FreeFileSync","download dead: freefilesync.org returned 53KB page not installer"),
}

def sha16(rel):
    p = os.path.join(REPO, rel)
    if os.path.exists(p): return hashlib.sha256(open(p,"rb").read()).hexdigest()
    return "UNKNOWN"

def appdb_url(name):
    from urllib.parse import quote
    return "https://appdb.winehq.org/objectManager.php?sClass=application&searchTerm=" + quote(name)

rows = []
for i, name in enumerate(NAMES, 1):
    if i in B1:
        b = B1[i]; slot = f"{i:03d}-{name.lower().replace(' ','').replace('+','')}"
        d = os.path.join(EV, slot)
        wsha = msha = "UNKNOWN"; wh = mw = "NOT_CAPTURED"
        try:
            mt = json.load(open(os.path.join(d,"metrics.json")))
            if mt.get("wine"): wsha, wh = mt["wine"]["sha256"][:16], f"{mt['wine']['width']}x{mt['wine']['height']}"
            if mt.get("miniwin"): msha, mw = mt["miniwin"]["sha256"][:16], f"{mt['miniwin']['width']}x{mt['miniwin']['height']}"
        except Exception: pass
        eng_ok = os.path.exists(os.path.join(d,"miniwin.png"))
        rows.append([f"{i:03d}", name, appdb_url(name), "UNKNOWN (search URL only; report not yet fetched)",
            "NOT_VERIFIED (AppDB rating not experimentally verified)", "NOT_FETCHED", "UNKNOWN",
            b["ver"], "x64", "9.0 (fresh capture)", f"CAPTURED_FRESH sha {wsha} {wh}",
            b["url"], sha16(b["exe"]),
            "REFERENCE_CONFIRMED_LOCAL (fresh wine screenshot; AppDB report pending)",
            "EXECUTED (wine + miniwin)", "ENGINE_RENDERED" if eng_ok else "ENGINE_EXECUTED_NO_FRAME",
            f"evidence/pilot100/{slot}/"])
    elif i in BLOCKED1:
        nm, why = BLOCKED1[i]
        rows.append([f"{i:03d}", name, appdb_url(name), "UNKNOWN", "NOT_VERIFIED", "NOT_FETCHED", "UNKNOWN",
            "UNKNOWN","UNKNOWN","NOT_RUN","NOT_FOUND","NOT_FOUND","UNKNOWN",
            f"REFERENCE_BLOCKED: {why}", "BLOCKED (no binary)", "NOT_TESTED", f"evidence/pilot100/{i:03d}-{name.lower().replace(' ','')}/ (metadata only)"])
    else:
        rows.append([f"{i:03d}", name, appdb_url(name), "UNKNOWN", "NOT_VERIFIED", "NOT_FETCHED", "UNKNOWN",
            "UNKNOWN","UNKNOWN","NOT_RUN","NOT_FOUND","NOT_FOUND","UNKNOWN",
            "PENDING (batch not reached; no evidence, none invented)", "NOT_TESTED", "NOT_TESTED", "NOT_CREATED"])

cols = ["id","name","appdb_url","appdb_id","rating","report_url","report_date",
        "app_version","architecture","wine_version","wine_screenshot_url",
        "executable_url","sha256","reference_status","batch_status","miniwin_status","evidence_path"]
os.makedirs(f"{REPO}/docs", exist_ok=True)
with open(f"{REPO}/docs/PILOT_100_MANIFEST.csv","w",newline="") as f:
    csv.writer(f).writerows([cols]+rows)
print("manifest rows:", len(rows))
print("batch1 executed:", sum(1 for r in rows if r[14].startswith("EXECUTED")))
print("batch1 blocked:", sum(1 for r in rows if r[13].startswith("REFERENCE_BLOCKED")))
