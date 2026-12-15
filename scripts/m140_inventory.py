#!/usr/bin/env python3
# M140 Phase A: build the fixed 30-app inventory CSV with real AppDB lookups.
import csv, subprocess, re, html
REPO = "/home/z/my-project/workspace/miniwin-engineering"
APPS = [
 ("001","7-Zip","Archive","https://www.7-zip.org","https://www.7-zip.org/download.html","https://www.7-zip.org/a/7z2409-x64.exe","24.09","1.6MB","x64","installer(NSIS)","7z2409-x64.exe"),
 ("002","PeaZip","Archive","https://peazip.github.io","https://github.com/peazip/PeaZip/releases","https://github.com/peazip/PeaZip/releases/download/10.4.0/peazip_portable-10.4.0.WINDOWS.zip","10.4.0","13.4MB","x64","portable zip","peazip/peazip_portable-10.4.0.WINDOWS/peazip.exe"),
 ("003","NanaZip","Archive","https://github.com/M2Team/NanaZip","https://github.com/M2Team/NanaZip/releases","(MSIX/Store only)","latest","-","x64","MSIX/Store","NOT_OBTAINED"),
 ("004","WinRAR","Archive","https://www.win-rar.com","https://www.win-rar.com/download.html","https://www.win-rar.com/fileadmin/winrar/version/winrar-x64-712.exe","7.12","3.3MB","x64","installer(SFX)","app3/winrar/WinRAR.exe"),
 ("005","Bandizip","Archive","https://www.bandisoft.com","https://www.bandisoft.com/bandizip/","https://dl.bandisoft.com/bandizip/BANDIZIP-SETUP-X64.EXE","latest","-","x64","installer","NOT_OBTAINED"),
 ("006","Double Commander","File manager","https://doublecmd.sourceforge.io","https://sourceforge.net/projects/doublecmd/","https://sourceforge.net/projects/doublecmd/files/Snapshots/","1.1.x snapshot","-","x64","portable zip","pilot100/dl/doublecmd/doublecmd/doublecmd.exe"),
 ("007","FreeCommander","File manager","https://freecommander.com","https://freecommander.com/en/downloads/","https://freecommander.com/downloads/FreeCommanderXE-32_portable.zip","-","-","x86/x64","portable","NOT_OBTAINED"),
 ("008","Q-Dir","File manager","https://www.softwareok.com","https://www.softwareok.com/?seite=Freeware/Q-Dir","http://www.softwareok.com/Download/Q-Dir_Installer_x64.zip","-","-","x64","installer zip","NOT_OBTAINED"),
 ("009","Explorer++","File manager","https://explorerplusplus.com","https://explorerplusplus.com/download","https://explorerplusplus.com/software/Explorer++_1.4.0_beta.2_x64.zip","1.4.0 beta","-","x64","portable zip","NOT_OBTAINED"),
 ("010","WinSCP","Network/file mgr","https://winscp.net","https://winscp.net/eng/downloads.php","https://winscp.net/download/WinSCP-6.3.x-Portable.zip","-","-","x64","portable","NOT_OBTAINED"),
 ("011","PuTTY","Network utility","https://www.chiark.greenend.org.uk/~sgtatham/putty/","https://www.putty.org","https://the.earth.li/~sgtatham/putty/latest/w64/putty.exe","latest","1.7MB","x64","portable exe","pilot100/dl/putty64.exe"),
 ("012","KiTTY","Network utility","https://swisscat.free.fr/kitty/","https://sourceforge.net/projects/kitty/","https://sourceforge.net/projects/kitty/files/kitty/","-","-","x86","portable exe","NOT_OBTAINED"),
 ("013","Tftpd64","Network utility","https://tftpd32.jounin.net","https://tftpd32.jounin.net/tftpd32_download.html","https://github.com/PJO2/tftpd64/releases/download/v4.70/Tftpd64_Installer_v4.70.exe","4.70","0.7MB","x86","installer","pilot100/dl/Tftpd64_Installer_v4.70.exe"),
 ("014","Angry IP Scanner","Network utility","https://angryip.org","https://angryip.org/download/#windows","https://github.com/angryip/angry-ip-scanner/releases","3.9.x","-","x64","installer exe","NOT_OBTAINED"),
 ("015","Advanced IP Scanner","Network utility","https://www.advanced-ip-scanner.com","https://www.advanced-ip-scanner.com/download/","https://download.advanced-ip-scanner.com/download/files/Advanced_IP_Scanner_2.5.4594.1.exe","2.5.4594.1","21MB","x64","installer","pilot100/dl/Advanced_IP_Scanner_2.5.4594.1.exe"),
 ("016","Notepad++","Text editor","https://notepad-plus-plus.org","https://notepad-plus-plus.org/downloads/","https://github.com/notepad-plus-plus/notepad-plus-plus/releases/download/v8.7.8/npp.8.7.8.Installer.x64.exe","8.7.8","6.7MB","x64","installer","pilot100/dl/npp.8.7.8.Installer.x64.exe"),
 ("017","AkelPad","Text editor","https://akelpad.sourceforge.net","https://akelpad.sourceforge.net/en/download.php","http://akelpad.sourceforge.net/files/akelpad-*.zip","4.9.x","-","x86","portable zip","NOT_OBTAINED"),
 ("018","HxD","Hex editor","https://mh-nexus.de","https://mh-nexus.de/en/hxd/","https://mh-nexus.de/downloads/HxDSetupEN.zip","-","-","x64","installer","NOT_OBTAINED"),
 ("019","WinMerge","File comparison","https://winmerge.org","https://winmerge.org/downloads/","https://github.com/winmerge/winmerge/releases","2.16.x","-","x64","portable","sweep50/dl/winmergeu/WinMergeU.exe"),
 ("020","PSPad","Text editor","https://www.pspad.com","https://www.pspad.com/en/download.php","https://pspad.poradna.net/release/pspad553en.zip","5.5.3","12.2MB","x86","portable zip","pilot100/dl/pspad/PSPad.exe"),
 ("021","WinDirStat","Disk utility","https://windirstat.net","https://github.com/windirstat/windirstat/releases","https://github.com/windirstat/windirstat/releases/download/release/v2.9.3/WinDirStat.zip","2.9.3","3.8MB","x64","portable zip","pilot100/dl/windirstat/x64/WinDirStat.exe"),
 ("022","WizTree","Disk utility","https://diskanalyzer.com","https://diskanalyzer.com/download","https://diskanalyzer.com/download/WizTree-4-Setup.exe","-","-","x64","installer","NOT_OBTAINED"),
 ("023","TreeSize Free","Disk utility","https://www.jam-software.com","https://www.jam-software.com/treesize_free","https://download.jam-software.com/treesize_free/TreeSizeFreeSetup.exe","-","-","x64","installer","NOT_OBTAINED"),
 ("024","RAMMap","System utility","https://learn.microsoft.com/sysinternals","https://download.sysinternals.com/files/RAMMap.zip","https://download.sysinternals.com/files/RAMMap.zip","1.x","-","x64","portable zip","sweep028/sweep/rammap64"),
 ("025","Process Explorer","System utility","https://learn.microsoft.com/sysinternals","https://download.sysinternals.com/files/Process-Explorer.zip","https://download.sysinternals.com/files/ProcessExplorer.zip","17.x","-","x64","portable zip","sweep50/dl/procexp64/procexp64.exe"),
 ("026","Autoruns","System utility","https://learn.microsoft.com/sysinternals","https://download.sysinternals.com/files/Autoruns.zip","https://download.sysinternals.com/files/Autoruns.zip","14.x","-","x64","portable zip","sweep50/dl/autoruns64/Autoruns64.exe"),
 ("027","BgInfo","System utility","https://learn.microsoft.com/sysinternals","https://download.sysinternals.com/files/BgInfo.zip","https://download.sysinternals.com/files/BgInfo.zip","4.x","-","x64","portable zip","portable/dl/bginfo64.exe"),
 ("028","Disk2vhd","System utility","https://learn.microsoft.com/sysinternals","https://download.sysinternals.com/files/Disk2vhd.zip","https://download.sysinternals.com/files/Disk2vhd.zip","2.x","-","x64","portable zip","portable/dl/disk2vhd64.exe"),
 ("029","Everything","Search utility","https://www.voidtools.com","https://www.voidtools.com/downloads/","https://www.voidtools.com/Everything-1.4.1.1024.x64-Setup.exe","1.4.1","-","x64","installer","(dl/everything*.exe)"),
 ("030","WinObj","System utility","https://learn.microsoft.com/sysinternals","https://download.sysinternals.com/files/WinObj.zip","https://download.sysinternals.com/files/WinObj.zip","3.x","-","x64","portable zip","sweep116/dl/winobj64.exe"),
]
# real AppDB lookup for each name
def appdb(name):
    try:
        out = subprocess.run(["curl","-L","-sS","-m","15",
            f"https://appdb.winehq.org/objectManager.php?sClass=application&sSearch={name}"],
            capture_output=True, text=True, timeout=20).stdout
        m = re.search(r'sClass=application&iId=(\d+)[^>]*>\s*([^<]+)', out)
        if m: return f"https://appdb.winehq.org/objectManager.php?sClass=application&iId={m.group(1)}", m.group(2)[:40], "SEARCH_HITLESS" if not m.group(1) else "VERIFIED_SEARCH_HIT"
        return "", "", "NO_APPDB_HIT"
    except Exception:
        return "", "", "APPDB_PROBE_FAILED"
rows = []
for aid, name, cat, site, dpage, durl, ver, size, arch, ptype, exe in APPS:
    u, title, status = appdb(name)
    rows.append({"id":aid,"application":name,"category":cat,"official_site":site,
        "official_download_page":dpage,"direct_download_url":durl,"version":ver,"file_size":size,
        "architecture":arch,"portable_or_installer":ptype,"winehq_appdb_url":u,
        "appdb_status":status,"local_exe_path":exe})
with open(f"{REPO}/docs/M140_INVENTORY.csv","w",newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)
print("rows:", len(rows), "| appdb hits:", sum(1 for r in rows if r["winehq_appdb_url"]))
for r in rows[:6]: print(r["id"], r["application"], r["winehq_appdb_url"] or "-", r["appdb_status"])
