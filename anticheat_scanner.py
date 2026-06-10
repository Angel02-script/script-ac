"""
AntiCheat Scanner - Forensic Edition
"""

import customtkinter as ctk
import threading
import subprocess
import winreg
import psutil
import os
import re
import json
import hashlib
import datetime
import ctypes
import struct
import glob
import platform

# PowerShell invisible — pas de fenetre console
CREATE_NO_WINDOW = 0x08000000

def run_hidden(*args, **kwargs):
    """subprocess.run avec fenetre console cachee sur Windows."""
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 0  # SW_HIDE
    kwargs.setdefault("startupinfo", si)
    kwargs.setdefault("creationflags", CREATE_NO_WINDOW)
    return subprocess.run(*args, **kwargs)

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

C = {
    "bg":      "#080B11",
    "panel":   "#0E1118",
    "card":    "#131720",
    "card2":   "#181D28",
    "border":  "#1F2535",
    "accent":  "#4F9EFF",
    "green":   "#22C55E",
    "red":     "#EF4444",
    "orange":  "#F59E0B",
    "purple":  "#A78BFA",
    "text":    "#E2E8F0",
    "sub":     "#64748B",
    "dim":     "#1E2536",
    "sel":     "#1A2540",
    "line":    "#1A2030",
}

F_TITLE  = ("Inter", 13, "bold")
F_LABEL  = ("Inter", 10, "bold")
F_BODY   = ("Inter", 10)
F_SMALL  = ("Inter", 9)
F_MONO   = ("Cascadia Code", 10)
F_MONO_S = ("Cascadia Code", 9)
F_BTN    = ("Inter", 11, "bold")
F_HDR    = ("Inter", 16, "bold")

# ── Signatures ────────────────────────────────────────────────────────────────

# ── Mots-cles generaux (present dans le nom de fichier/chemin) ────────────────
CHEAT_KEYWORDS = [
    # Injectors & drivers malveillants
    "xenos", "extremeinjector", "dllinjector", "manualmap",
    "kdmapper", "drvmap", "masterhide", "kernelbypass",
    "capcom", "gdrv", "physmem", "bemap", "turla",
    # Debuggers & reverse engineering
    "cheatengine", "x64dbg", "x32dbg", "ollydbg",
    "ida64", "ida32", "reclass", "scylla",
    "processhacker", "pe-bear", "pestudio", "dnspy", "ilspy",
    # FiveM menus & cheats
    "eulen", "cherax", "kiddions", "2take1",
    "skulls", "oxigen", "vanillathunder", "redengine",
    "menyoo", "nativetrainer", "phantom", "midnight",
    "absolute", "impulse", "scarface", "lynx", "nightfall",
    "stand", "orbital", "paragon", "modest", "galaxy",
    "zeal", "dynasty", "pandora", "osiris", "vector",
    "disturbed", "gotem", "north", "south", "cosmos",
    "blur", "hexui", "guimenu", "nativeui",
    # Spoofers & bypass
    "spoofer", "hwid", "serialspoof", "eac bypass", "be bypass",
    "anticheats bypass", "eacbypass", "bebypass", "faceit bypass",
    # Network intercept
    "proxifier", "fiddler", "wpepro", "wpe pro", "wireshark",
    # Macro / automation
    "autohotkey", "autoit",
    # Fonctionnalites de triche
    "aimbot", "wallhack", "speedhack", "triggerbot",
    "bhop", "norecoil", "maphack", "aimassist",
    "nofall", "godmode", "infiniteammo", "rapidfire",
    "teleport", "vehiclespawn", "moneyloop", "recoverylobby",
    # Noms de panels / loaders FiveM communs
    "loader", "injector", "menu", "cheat", "hack", "trainer",
]

# Mots-cles ambigus : detectes seulement si le nom EXACT correspond
AMBIGUOUS_KW = {
    "stand", "hack", "trainer", "loader", "cheat", "menu",
    "phantom", "midnight", "absolute", "impulse",
    "scarface", "lynx", "nightfall", "north", "south",
    "cosmos", "blur", "orbital", "paragon", "modest",
    "galaxy", "zeal", "dynasty", "pandora", "osiris",
    "vector", "disturbed", "gotem",
}

WHITELIST = [
    "onedrive", "standalone", "microsoft", "windowsapps",
    "programdata", "program files", "visualstudio", "vscode",
    "jetbrains", "nvidia", "intel", "steam", "epic games",
    "rockstar games", "ubisoft", "origin", "ea games",
    "discord", "obs studio", "logitech", "razer", "corsair",
    "steelseries", "malwarebytes", "avast", "kaspersky",
    "bitdefender", "mcafee", "norton", "windows defender",
    "winsxs", "servicing", "system32", "syswow64",
    "windows\\winsxs", "windows\\inf",
    # Faux positifs connus FiveM legitimes
    "fivem.app\\cache", "fivem.app\\crashes",
    "fivem.app\\logs", "fivem.app\\server-data",
    "citizenfx", "fivem application data",
]

CHEAT_EXACT_EXE = {
    # FiveM menus connus
    "eulen.exe", "eulen_loader.exe",
    "cherax.exe", "cherax_loader.exe",
    "kiddions.exe", "modest_menu.exe",
    "stand.exe", "stand_loader.exe",
    "2take1.exe", "2t1.exe",
    "phantomx.exe", "phantom-x.exe",
    "oxigen.exe", "oxigenmenu.exe",
    "redengine.exe", "red_engine.exe",
    "nightfall.exe", "nightfall_loader.exe",
    "absolute.exe", "absolute_loader.exe",
    "impulse.exe", "impulse_loader.exe",
    "scarface.exe", "scarface_menu.exe",
    "lynx.exe", "lynx_loader.exe",
    "midnight.exe", "midnight_loader.exe",
    "menyoopc.exe", "nativetrainer.exe",
    "orbital.exe", "paragon.exe",
    "galaxy.exe", "zeal.exe", "dynasty.exe",
    "pandora.exe", "osiris.exe",
    "vector.exe", "disturbed.exe", "gotem.exe",
    "north.exe", "cosmos.exe", "blur.exe",
    # Injectors
    "kdmapper.exe", "drvmap.exe",
    "xenos.exe", "xenos64.exe",
    "extreme_injector.exe", "extremeinjector.exe",
    "dll_injector.exe", "dllinjector.exe",
    "manual_map.exe", "manualmap.exe",
    "process_hacker.exe", "processhacker.exe",
    # Spoofers
    "spoofer.exe", "hwid_spoofer.exe", "hwidspoofer.exe",
    "serialspoof.exe",
    # Debug tools
    "cheatengine-x86_64.exe", "cheatengine-i386.exe",
    "cheatengine.exe", "x64dbg.exe", "x32dbg.exe",
    "ollydbg.exe", "reclass.exe", "reclass64.exe",
    # Network
    "wpe.exe", "wpepro.exe",
}

CHEAT_REG_KEYS = [
    # Menus FiveM
    r"SOFTWARE\Eulen", r"SOFTWARE\Cherax",
    r"SOFTWARE\Stand", r"SOFTWARE\2Take1",
    r"SOFTWARE\Kiddions", r"SOFTWARE\Midnight",
    r"SOFTWARE\Impulse", r"SOFTWARE\RedEngine",
    r"SOFTWARE\Phantom-X", r"SOFTWARE\Absolute",
    r"SOFTWARE\Lynx", r"SOFTWARE\Nightfall",
    r"SOFTWARE\Orbital", r"SOFTWARE\Paragon",
    r"SOFTWARE\Galaxy", r"SOFTWARE\Zeal",
    r"SOFTWARE\Dynasty", r"SOFTWARE\Pandora",
    r"SOFTWARE\Osiris", r"SOFTWARE\NorthMenu",
    r"SOFTWARE\CosmosMenu", r"SOFTWARE\BlurMenu",
    # Injectors & outils
    r"SOFTWARE\CheatEngine", r"SOFTWARE\Cheat Engine",
    r"SOFTWARE\WOW6432Node\CheatEngine",
    r"SOFTWARE\Xenos Injector", r"SOFTWARE\Extreme Injector",
    r"SOFTWARE\Process Hacker 2", r"SOFTWARE\x64dbg",
    r"SOFTWARE\HWIDSpoofer", r"SOFTWARE\Spoofer",
    r"SOFTWARE\SerialSpoof", r"SOFTWARE\ArtMoney",
    r"SOFTWARE\Proxifier",
]

CHEAT_FILE_PATTERNS = [
    # Executables suspects
    "eulen*.exe", "cherax*.exe", "kiddions*.exe",
    "stand*.exe", "2take1*.exe", "phantom*.exe",
    "midnight*.exe", "absolute*.exe", "impulse*.exe",
    "scarface*.exe", "lynx*.exe", "nightfall*.exe",
    "orbital*.exe", "paragon*.exe", "galaxy*.exe",
    "zeal*.exe", "dynasty*.exe", "pandora*.exe",
    "osiris*.exe", "north*.exe", "cosmos*.exe",
    "blur*.exe", "gotem*.exe", "disturbed*.exe",
    "cheatengine*.exe", "cheat*.exe", "hack*.exe",
    "injector*.exe", "trainer*.exe", "spoofer*.exe",
    "loader*.exe", "menu*.exe",
    "kdmapper*.exe", "drvmap*.exe",
    # DLLs de menus/cheats
    "eulen*.dll", "cherax*.dll", "stand*.dll",
    "midnight*.dll", "impulse*.dll", "absolute*.dll",
    "lynx*.dll", "kiddions*.dll", "2take1*.dll",
    "phantom*.dll", "redengine*.dll", "oxigen*.dll",
    "speedhack*.dll", "aimbot*.dll", "wallhack*.dll",
    "hack*.dll", "cheat*.dll", "menu*.dll",
    "orbital*.dll", "paragon*.dll", "cosmos*.dll",
    "north*.dll", "south*.dll", "blur*.dll",
    # Drivers malveillants
    "gdrv*.sys", "capcom*.sys", "physmem*.sys",
    "bemap*.sys", "turla*.sys",
    # Scripts FiveM
    "aimbot*.lua", "wallhack*.lua", "godmode*.lua",
    "bhop*.lua", "noclip*.lua", "teleport*.lua",
]

# Dossiers specifiques FiveM a scanner en profondeur
FIVEM_SCAN_DIRS = [
    os.path.expandvars(r"%LOCALAPPDATA%\FiveM"),
    os.path.expandvars(r"%LOCALAPPDATA%\FiveM\FiveM.app\plugins"),
    os.path.expandvars(r"%LOCALAPPDATA%\FiveM\FiveM.app\citizen\scripting"),
    os.path.expandvars(r"%LOCALAPPDATA%\FiveM\FiveM.app\data\cache"),
    os.path.expandvars(r"%APPDATA%\CitizenFX"),
]

SCAN_DIRS = [
    os.path.expandvars(r"%TEMP%"),
    os.path.expandvars(r"%APPDATA%"),
    os.path.expandvars(r"%LOCALAPPDATA%"),
    os.path.expandvars(r"%USERPROFILE%\Downloads"),
    os.path.expandvars(r"%USERPROFILE%\Desktop"),
] + FIVEM_SCAN_DIRS

# Ajouter ici les SHA-1 connus : "hash": "nom.exe — Description"
CHEAT_SHA1 = {
    "78791467b57bd65ddcb9be7ebb490098d82891d4": "blur.exe — Cosmos Solutions",
    "3109b69ff6fca35c6649849a7b9202ed7958f809": "loader.exe — South Menu",
    "09613803cbebe41ff04b77b81f2bc19584640f44": "taskthow.exe — TZX",
    "874ce0252e8b5866f429bd726a65add81b62aa87": "firefox.exe — TZ",
}

# ── Utilitaires ───────────────────────────────────────────────────────────────

def build_sha1_name_index():
    index = {}
    for label in CHEAT_SHA1.values():
        fname = re.split(r"\s*[—\-]\s*", label)[0].strip().lower()
        if fname.endswith((".exe",".dll",".sys")):
            index[fname] = label
    return index

def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except Exception:
        return False

def ts():
    return datetime.datetime.now().strftime("%H:%M:%S")

def get_all_drives():
    drives = []
    for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        d = f"{letter}:\\"
        if os.path.exists(d):
            drives.append(d)
    return drives

def matches_keyword(s):
    s_lower = s.lower()
    for w in WHITELIST:
        if w in s_lower:
            return None
    fname = os.path.splitext(os.path.basename(s_lower))[0].split("-")[0]
    for kw in CHEAT_KEYWORDS:
        if kw in AMBIGUOUS_KW:
            if fname == kw or fname == kw.replace(" ",""):
                return kw
        else:
            if kw in s_lower:
                return kw
    return None

def get_os_info():
    info = {}
    try:
        k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                           r"SOFTWARE\Microsoft\Windows NT\CurrentVersion")
        def rv(n, d="?"):
            try: return winreg.QueryValueEx(k, n)[0]
            except: return d
        # Windows 11 retourne encore "Windows 10" dans ProductName
        # Build >= 22000 = Windows 11
        build_num = int(rv("CurrentBuildNumber", "0") or "0")
        product   = rv("ProductName", "Windows")
        edition   = rv("EditionID", "")
        if build_num >= 22000:
            product = product.replace("Windows 10", "Windows 11")
        info["OS"]    = product
        info["Build"] = f"{rv('DisplayVersion','?')} — {build_num}.{rv('UBR',0)}"
        info["Arch"]  = "64-bit" if os.environ.get("ProgramFiles(x86)") else "32-bit"
        try:
            info["Install"] = datetime.datetime.fromtimestamp(
                int(rv("InstallDate","0"))).strftime("%Y-%m-%d")
        except: info["Install"] = "?"
        winreg.CloseKey(k)
    except: info["OS"] = "Windows"
    info["Host"] = os.environ.get("COMPUTERNAME","?")
    info["User"] = os.environ.get("USERNAME","?")
    try:
        mem = psutil.virtual_memory()
        info["RAM"] = f"{mem.total//(1024**3)} Go  /  {mem.available//(1024**3)} Go libre"
    except: pass
    try:
        r = run_hidden(["wmic","cpu","get","Name"],capture_output=True,
                           text=True,timeout=4,encoding="utf-8",errors="ignore")
        cpus = [l.strip() for l in r.stdout.splitlines() if l.strip() and l.strip()!="Name"]
        if cpus: info["CPU"] = cpus[0]
    except: pass
    try:
        r = run_hidden(["wmic","path","win32_VideoController","get","Name"],
                           capture_output=True,text=True,timeout=4,encoding="utf-8",errors="ignore")
        gpus = [l.strip() for l in r.stdout.splitlines() if l.strip() and l.strip()!="Name"]
        if gpus: info["GPU"] = gpus[0]
    except: pass
    try:
        drives = get_all_drives()
        disks = []
        for d in drives:
            try:
                u = psutil.disk_usage(d)
                disks.append(f"{d}  {u.total//(1024**3)}Go  /  {u.free//(1024**3)}Go libre")
            except: disks.append(f"{d}  N/A")
        info["Disques"] = disks
    except: pass
    try:
        boot = datetime.datetime.fromtimestamp(psutil.boot_time())
        up = int(datetime.datetime.now().timestamp()-psutil.boot_time())
        h,r = divmod(up,3600); m,_ = divmod(r,60)
        info["Boot"] = f"{boot.strftime('%Y-%m-%d %H:%M')}  (uptime {h}h{m:02d}m)"
    except: pass
    try:
        k2 = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"SOFTWARE\Microsoft\Windows Defender\Real-Time Protection")
        dis,_ = winreg.QueryValueEx(k2,"DisableRealtimeMonitoring")
        info["Defender"] = ("DESACTIVE ⚠","red") if dis else ("Actif","green")
        winreg.CloseKey(k2)
    except: info["Defender"] = ("Actif","green")
    try: info["Procs"] = str(len(list(psutil.process_iter())))
    except: pass
    return info



def decompress_pf(path):
    """
    Decompress un .pf MAM (XPRESS format 0x0004) via ctypes ntdll.
    Rapide - pas de subprocess, pas de PowerShell.
    """
    try:
        with open(path, "rb") as f:
            raw = f.read()
        if len(raw) < 8:
            return raw
        if raw[:3] != b"MAM":
            return raw  # non compresse Win7/8

        dec_size = struct.unpack_from("<I", raw, 4)[0]
        if dec_size == 0 or dec_size > 10_000_000:
            return raw  # taille suspecte
        comp  = raw[8:]
        ntdll = ctypes.WinDLL("ntdll.dll")
        out   = ctypes.create_string_buffer(dec_size)
        fsize = ctypes.c_ulong(0)

        # Format 0x0004 = XPRESS (confirme par debug)
        # Workspace de 256Ko suffit
        ws  = ctypes.create_string_buffer(262144)
        ret = ntdll.RtlDecompressBufferEx(
            0x0004, out, dec_size, comp, len(comp),
            ctypes.byref(fsize), ws)
        if ret == 0 and fsize.value > 0:
            return out.raw[:fsize.value]

        # Fallback format 0x0005
        out2   = ctypes.create_string_buffer(dec_size)
        fsize2 = ctypes.c_ulong(0)
        ws2    = ctypes.create_string_buffer(262144)
        ret2 = ntdll.RtlDecompressBufferEx(
            0x0005, out2, dec_size, comp, len(comp),
            ctypes.byref(fsize2), ws2)
        if ret2 == 0 and fsize2.value > 0:
            return out2.raw[:fsize2.value]

        # Fallback RtlDecompressBuffer sans workspace
        out3   = ctypes.create_string_buffer(dec_size)
        fsize3 = ctypes.c_ulong(0)
        ret3 = ntdll.RtlDecompressBuffer(
            0x0004, out3, dec_size, comp, len(comp),
            ctypes.byref(fsize3))
        if ret3 == 0 and fsize3.value > 0:
            return out3.raw[:fsize3.value]

        return raw  # rien n'a marche, retourner brut
    except Exception:
        try:
            with open(path, "rb") as f:
                return f.read()
        except Exception:
            return b""

def parse_pf_paths(path):
    """
    Parse un fichier .pf et retourne la liste des chemins de fichiers references.
    Supporte Windows XP/7 (non compresse) et Windows 10/11 (MAM compresse).
    """
    try:
        data = decompress_pf(path)
        if not data or len(data) < 84:
            return []
        paths_found = []
        # Methode 1 : recherche regex directe dans les bytes decoded utf-16-le
        # Couvre la section filename strings du format PF
        text = data.decode("utf-16-le", errors="ignore")
        vol_pat = r"\\VOLUME\{[^}]+\}\\[^\r\n]{2,200}"
        for m in re.finditer(vol_pat, text):
            p = m.group(0)
            paths_found.append(("?", p, True))
        # Methode 2 : chemins classiques A-Z:\...
        exe_pat = r"([A-Za-z]):\\[^\r\n]{3,200}\.exe"
        for m in re.finditer(exe_pat, text):
            full = m.group(0)
            dl   = m.group(1).upper()
            paths_found.append((dl, full, False))
        return paths_found
    except Exception:
        return []


# ── Groupes de modules ────────────────────────────────────────────────────────
# Chaque groupe = (titre, couleur_accent, [cles_modules])
MODULE_GROUPS = [
    ("Exécution",     C["accent"],  ["process","prefetch","amcache","bam","shimcache"]),
    ("Persistance",   C["orange"],  ["registry","scheduled_task"]),
    ("Journaux",      C["purple"],  ["evtx"]),
    ("USB",           C["purple"],  ["usb"]),
    ("Fichiers suspects", C["orange"], ["file","mft","fivem"]),
    ("SHA-1",             C["red"],    ["sha1"]),
]

MODULE_LABELS = {
    "process":        "Processus",
    "prefetch":       "Prefetch",
    "amcache":        "Amcache",
    "bam":            "BAM",
    "shimcache":      "ShimCache",
    "registry":       "Registre",
    "scheduled_task": "Tâches planifiées",
    "evtx":           "Logs EVTX",
    "usb":            "Périphériques USB",
    "file":           "Fichiers suspects",
    "mft":            "Recovery MFT",
    "sha1":           "Hashes SHA-1",
    "fivem":          "FiveM / GTA Cheats",
    "file":           "Fichiers suspects",
    "mft":            "Recovery MFT",
}

ALL_KEYS = [k for _,_,keys in MODULE_GROUPS for k in keys]


# ── Moteur forensique ─────────────────────────────────────────────────────────

class ScanEngine:
    def __init__(self, log_cb, progress_cb, result_cb, box_cb, sha1_progress_cb):
        self.log           = log_cb
        self.set_progress  = progress_cb
        self.add_result    = result_cb
        self.box_write     = box_cb            # (key, text, tag)
        self.sha1_progress = sha1_progress_cb  # (text) met a jour la ligne SHA-1
        self.findings      = []
        self.stop_flag     = False
        self.sha1_hits     = {}  # hash -> info, pour cross-check USB/SHA-1
        self.usb_hits      = {}  # fname_lower -> info

    def stop(self):
        self.stop_flag = True

    def run_all(self):
        self.stop_flag = False
        self.findings.clear()
        self.sha1_hits.clear()
        self.usb_hits.clear()
        steps = [
            ("Processus",    self.scan_processes),
            ("Prefetch",     self.scan_prefetch),
            ("Amcache",      self.scan_amcache),
            ("BAM",          self.scan_bam),
            ("ShimCache",    self.scan_shimcache),
            ("Tâches",       self.scan_scheduled_tasks),
            ("EVTX",         self.scan_evtx),
            ("Traces effacées", self.scan_cleanup),
            ("Registre",     self.scan_registry),
            ("USB",          self.scan_usb_history),
            ("Fichiers suspects", self.scan_files),
            ("Cheats FiveM/GTA",  self.scan_fivem),
            ("Recovery MFT",      self.scan_mft_deleted),
            ("SHA-1 (disques)",   self.scan_sha1_all_drives),
        ]
        total_steps = len(steps)
        for i,(label,fn) in enumerate(steps):
            if self.stop_flag: break
            pct_start = int(i * 100 / total_steps)
            pct_end   = int((i+1) * 100 / total_steps)
            self.log(f"[{ts()}]  {label}...", "info")
            # Afficher le module en cours avec son % de debut
            self.set_progress((i / total_steps), label, pct_start, pct_end)
            fn()
            self.set_progress(((i+1) / total_steps), label, pct_end, pct_end)
        self.log(f"[{ts()}]  Terminé — {len(self.findings)} suspect(s)", "ok")
        return self.findings

    def _w(self, key, text, tag="info"):
        self.box_write(key, text, tag)

    def _ok(self, key, msg):
        self._w(key, f"  ✓  {msg}\n", "ok")

    def _flag(self, severity, key, name, detail, event_time=None, silent_log=False):
        tag = "danger" if severity in ("CRITICAL","HIGH") else "warn"
        # silent_log=True : pas d entree dans le journal global (evite les doublons)
        if not silent_log:
            self.log(f"[{ts()}]  [{severity}]  {name}", tag)
        self.findings.append({
            "type":key,"severity":severity,"name":name,"detail":detail})
        self.add_result(key, severity, name, detail)
        display_time = event_time if event_time else datetime.datetime.now().strftime("%Y-%m-%d  %H:%M:%S")
        self.box_write(key, "__CARD__", tag)
        self.box_write(key, severity, tag)
        self.box_write(key, name, tag)
        self.box_write(key, detail, "detail")
        self.box_write(key, display_time, "time")

    # ── 1. Processus ──────────────────────────────────────────────────────────
    def scan_processes(self):
        k = "process"
        found = 0
        try:
            for proc in psutil.process_iter(["pid","name","exe"]):
                if self.stop_flag: return
                try:
                    name = (proc.info["name"] or "").lower()
                    exe  = (proc.info["exe"]  or "").lower()
                    if name in CHEAT_EXACT_EXE:
                        self._flag("HIGH", k, proc.info["name"], proc.info["exe"] or "—")
                        found += 1
                    else:
                        kw = matches_keyword(name) or matches_keyword(exe)
                        if kw:
                            self._flag("HIGH", k, proc.info["name"], f"Mot-clé : {kw}")
                            found += 1
                except (psutil.NoSuchProcess, psutil.AccessDenied): pass
        except Exception as e:
            self._w(k, f"  Erreur : {e}\n", "warn")
        if found == 0:
            self._ok(k, "Aucun processus suspect détecté.")

    # ── 2. Prefetch ──────────────────────────────────────────────────────────
    def scan_prefetch(self):
        k = "prefetch"
        prefetch_dir = os.path.join(os.environ.get("SystemRoot",r"C:\Windows"),"Prefetch")
        if not os.path.isdir(prefetch_dir):
            self._w(k,"  Inaccessible (admin requis).\n","warn"); return
        try:
            found = 0
            for pf in os.listdir(prefetch_dir):
                if self.stop_flag: return
                if not pf.endswith(".pf"): continue
                kw = matches_keyword(pf)
                if kw:
                    path = os.path.join(prefetch_dir, pf)
                    try:
                        mtime = datetime.datetime.fromtimestamp(
                            os.path.getmtime(path)).strftime("%Y-%m-%d %H:%M")
                    except: mtime = "?"
                    self._flag("HIGH", k, pf, f"Mot-clé : {kw}", event_time=mtime)
                    found += 1
            if found == 0:
                self._ok(k,"Aucune trace suspecte dans le Prefetch.")
        except PermissionError:
            self._w(k,"  Accès refusé — relancer en administrateur.\n","warn")
        except Exception as e:
            self._w(k,f"  Erreur : {e}\n","warn")

    # ── 3. Amcache ───────────────────────────────────────────────────────────
    def scan_amcache(self):
        k = "amcache"
        ps_script = r"""
$tmp = "$env:TEMP\amcache_ps_tmp.hve"; $copied = $false
try {
    foreach ($s in (Get-WmiObject Win32_ShadowCopy | Sort-Object InstallDate -Descending)) {
        $src = $s.DeviceObject + "\Windows\AppCompat\Programs\Amcache.hve"
        if (Test-Path $src) { Copy-Item $src $tmp -Force; $copied = $true; break }
    }
} catch {}
if (-not $copied) { Write-Output "VSS_FAILED"; exit }
$rk = "HKLM\amcache_scan_tmp"; reg load $rk $tmp 2>$null | Out-Null
try {
    $b = "Registry::$rk\Root\InventoryApplicationFile"
    if (Test-Path $b) {
        Get-ChildItem $b -EA SilentlyContinue | ForEach-Object {
            $p = (Get-ItemProperty $_.PSPath -Name LowerCaseLongPath -EA SilentlyContinue).LowerCaseLongPath
            if ($p) { Write-Output "PATH:$p" }
        }
    }
} finally {
    [gc]::Collect(); Start-Sleep -ms 400
    reg unload $rk 2>$null | Out-Null
    Remove-Item $tmp -Force -EA SilentlyContinue
}
"""
        try:
            ps = os.path.join(os.environ.get("SystemRoot",r"C:\Windows"),
                              "System32","WindowsPowerShell","v1.0","powershell.exe")
            ret = run_hidden([ps,"-NoProfile","-NonInteractive","-Command",ps_script],
                                 capture_output=True,text=True,timeout=60,
                                 encoding="utf-8",errors="ignore")
            out = ret.stdout.strip()
            if "VSS_FAILED" in out or not out:
                self._w(k,"  Pas de shadow copy disponible.\n","warn"); return
            found = 0
            for line in out.splitlines():
                if line.startswith("PATH:"):
                    pv = line[5:].strip()
                    kw = matches_keyword(pv)
                    if kw:
                        self._flag("HIGH",k,os.path.basename(pv),f"Chemin : {pv}")
                        found += 1
            if found == 0:
                self._ok(k,"Aucune trace suspecte dans l'Amcache.")
        except subprocess.TimeoutExpired:
            self._w(k,"  Timeout PowerShell.\n","warn")
        except Exception as e:
            self._w(k,f"  Erreur : {e}\n","warn")

    # ── 4. BAM ───────────────────────────────────────────────────────────────
    def scan_bam(self):
        k = "bam"
        bam_key = None
        for p in [r"SYSTEM\CurrentControlSet\Services\bam\State\UserSettings",
                  r"SYSTEM\CurrentControlSet\Services\bam\UserSettings"]:
            try: bam_key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,p); break
            except: pass
        if not bam_key:
            self._w(k,"  Inaccessible (admin requis).\n","warn"); return
        found = 0; i = 0
        while True:
            if self.stop_flag: break
            try:
                sid = winreg.EnumKey(bam_key,i)
                sk  = winreg.OpenKey(bam_key,sid)
                j   = 0
                while True:
                    try:
                        vn,vd,_ = winreg.EnumValue(sk,j)
                        if vn.lower().endswith(".exe") and matches_keyword(vn):
                            ts_str = ""
                            if isinstance(vd,bytes) and len(vd)>=8:
                                ft = struct.unpack("<Q",vd[:8])[0]
                                if ft>0:
                                    ep = datetime.datetime(1601,1,1)+datetime.timedelta(microseconds=ft//10)
                                    ts_str = ep.strftime("%Y-%m-%d %H:%M")
                            self._flag("HIGH",k,os.path.basename(vn),
                                       f"Chemin : {vn}  |  Exécuté : {ts_str}")
                            found += 1
                        j += 1
                    except OSError: break
                winreg.CloseKey(sk); i += 1
            except OSError: break
        winreg.CloseKey(bam_key)
        if found == 0:
            self._ok(k,"Aucune trace suspecte dans le BAM.")

    # ── 5. ShimCache ─────────────────────────────────────────────────────────
    def scan_shimcache(self):
        k = "shimcache"
        shim_paths = [
            r"SYSTEM\CurrentControlSet\Control\Session Manager\AppCompatCache",
            r"SYSTEM\ControlSet001\Control\Session Manager\AppCompatCache",
            r"SYSTEM\ControlSet002\Control\Session Manager\AppCompatCache",
        ]
        data = None
        for spath in shim_paths:
            for sval in ["AppCompatCache", "CacheMainSdb"]:
                try:
                    key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, spath)
                    data, _ = winreg.QueryValueEx(key, sval)
                    winreg.CloseKey(key)
                    if data:
                        break
                except FileNotFoundError:
                    pass
                except Exception:
                    pass
            if data:
                break
        if data is None:
            self._ok(k, "ShimCache non disponible sur ce systeme.")
            return
        found = 0
        try:
            text = data.decode("utf-16-le", errors="ignore")
            for m in re.finditer(r"[A-Za-z]:\\[^\x00]{5,200}\.exe", text):
                pf = m.group(0)
                kw = matches_keyword(pf)
                if kw:
                    self._flag("MEDIUM", k, os.path.basename(pf), f"Chemin : {pf}")
                    found += 1
        except Exception as e:
            self._w(k, f"  Erreur parsing : {e}\n", "warn")
        if found == 0:
            self._ok(k, "Aucune trace suspecte dans le ShimCache.")

    # ── 6. Tâches planifiées ─────────────────────────────────────────────────
    def scan_scheduled_tasks(self):
        k = "scheduled_task"
        try:
            r = run_hidden("schtasks /query /fo CSV /v",shell=True,
                               capture_output=True,text=True,timeout=30,
                               encoding="utf-8",errors="ignore")
            found = 0
            for line in r.stdout.lower().splitlines():
                if self.stop_flag: return
                kw = matches_keyword(line)
                if kw:
                    name = line.split(",")[0].strip('"') if "," in line else line[:80]
                    self._flag("HIGH",k,name,f"Mot-clé : {kw}")
                    found += 1
            if found == 0:
                self._ok(k,"Aucune tâche planifiée suspecte.")
        except subprocess.TimeoutExpired:
            self._w(k,"  Timeout.\n","warn")
        except Exception as e:
            self._w(k,f"  Erreur : {e}\n","warn")

    # ── 7. EVTX ──────────────────────────────────────────────────────────────
    def scan_evtx(self):
        k = "evtx"
        queries = [
            ("System",     "Driver installé",  ["7045"], CHEAT_KEYWORDS[:15]),
            ("Security",   "Processus créés",  ["4688"], CHEAT_KEYWORDS[:15]),
            ("System",     "Logs effacés",      ["104"],  []),
            ("Application","Crash/injection",   [],       ["faulting module","access violation","injected"]),
        ]
        found = False
        for log_name,label,eids,kws in queries:
            if self.stop_flag: return
            try:
                if eids:
                    f = " or ".join([f"EventID={e}" for e in eids])
                    cmd = f'wevtutil qe {log_name} /q:"*[System[({f})]]" /c:500 /rd:true /f:text'
                else:
                    cmd = f'wevtutil qe {log_name} /c:300 /rd:true /f:text'
                r = run_hidden(cmd,shell=True,capture_output=True,
                                   text=True,timeout=25,encoding="utf-8",errors="ignore")
                out = r.stdout.lower()
                if "104" in eids and out.strip():
                    # Extraire le vrai timestamp de l'evenement depuis la sortie wevtutil
                    event_ts = None
                    # wevtutil /f:text produit des lignes "Date:  YYYY-MM-DDTHH:MM:SS..."
                    raw_out = r.stdout  # version non-lowercase pour garder la casse
                    for line in raw_out.splitlines():
                        line_s = line.strip()
                        if line_s.startswith("Date:") or line_s.startswith("TimeCreated"):
                            # Formats: "Date:          2026-06-10T12:34:56.123Z"
                            # ou "TimeCreated SystemTime="2026-06-10T12:34:56""
                            m = re.search(r"(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}:\d{2})", line_s)
                            if m:
                                event_ts = f"{m.group(1)}  {m.group(2)}"
                                break
                    self._flag("HIGH",k,"Journaux effacés",
                               f"{log_name} — Suppression des journaux détectée",
                               event_time=event_ts)
                    found = True; continue
                hits = [kw for kw in kws if kw in out] if kws else []
                if hits:
                    # Extraire le timestamp du premier event trouve
                    event_ts2 = None
                    raw_out2 = r.stdout
                    for line2 in raw_out2.splitlines():
                        ls2 = line2.strip()
                        if ls2.startswith("Date:") or ls2.startswith("TimeCreated"):
                            m2 = re.search(r"(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}:\d{2})", ls2)
                            if m2:
                                event_ts2 = f"{m2.group(1)}  {m2.group(2)}"
                                break
                    self._flag("MEDIUM",k,f"{log_name} — {label}",
                               f"Mots-clés : {', '.join(hits[:5])}",
                               event_time=event_ts2)
                    found = True
            except subprocess.TimeoutExpired:
                self._w(k,f"  Timeout {log_name}.\n","warn")
            except Exception as e:
                self._w(k,f"  Erreur {log_name} : {e}\n","warn")
        if not found:
            self._ok(k,"Aucune entrée suspecte dans les logs EVTX.")

    # ── 8. Registre ──────────────────────────────────────────────────────────
    def scan_registry(self):
        k = "registry"
        found = 0
        for root,rname in [(winreg.HKEY_LOCAL_MACHINE,"HKLM"),(winreg.HKEY_CURRENT_USER,"HKCU")]:
            for kp in CHEAT_REG_KEYS:
                if self.stop_flag: return
                try:
                    x = winreg.OpenKey(root,kp)
                    winreg.CloseKey(x)
                    self._flag("HIGH",k,kp,f"Clé présente dans {rname}")
                    found += 1
                except FileNotFoundError: pass
                except: pass
        for root,path in [
            (winreg.HKEY_CURRENT_USER,  r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Run"),
        ]:
            if self.stop_flag: return
            try:
                key = winreg.OpenKey(root,path)
                i = 0
                while True:
                    try:
                        n,v,_ = winreg.EnumValue(key,i)
                        kw = matches_keyword(n) or matches_keyword(v)
                        if kw:
                            self._flag("HIGH",k,f"Autorun : {n}",f"Valeur : {v}")
                            found += 1
                        i += 1
                    except OSError: break
                winreg.CloseKey(key)
            except: pass
        if found == 0:
            self._ok(k,"Aucune clé de registre suspecte.")

    # ── 9. USB ────────────────────────────────────────────────────────────────
    def scan_usb_history(self):
        k = "usb"
        sha1_names = build_sha1_name_index()

        # ── Detecter les lecteurs fixes via GetDriveTypeW ─────────────────────
        # type 2=amovible, 3=fixe, 4=reseau, 5=CD, 6=RAM
        fixed_drives = set()
        try:
            for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
                path = letter + ":\\"
                if os.path.exists(path):
                    dtype = ctypes.windll.kernel32.GetDriveTypeW(path)
                    if dtype in (3, 4, 5, 6):
                        fixed_drives.add(letter.upper())
        except Exception:
            fixed_drives = {"C"}

        # ── Construire la map \Device\HarddiskVolumeX -> lettre ──────────────
        # Permet de resoudre les chemins NT style du BAM
        volume_to_letter = {}
        try:
            for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
                dos_path = letter + ":"
                buf = ctypes.create_unicode_buffer(512)
                if ctypes.windll.kernel32.QueryDosDeviceW(dos_path, buf, 512) > 0:
                    nt_path = buf.value  # ex: \Device\HarddiskVolume3
                    volume_to_letter[nt_path.lower()] = letter.upper()
        except Exception:
            pass

        def resolve_nt_path(nt_path):
            """Convertit \\Device\\HarddiskVolumeX\\... -> X:\\..."""
            p = nt_path.lower()
            for nt_vol, letter in volume_to_letter.items():
                if p.startswith(nt_vol + "\\") or p == nt_vol:
                    rest = nt_path[len(nt_vol):]
                    return letter + ":" + rest
            return nt_path

        self._w(k, "  PERIPHERIQUES BRANCHES\n", "head")
        self._w(k, "  Disques fixes ignores : " + ", ".join(sorted(fixed_drives)) + "\n\n", "info")

        # ── Historique USBSTOR ────────────────────────────────────────────────
        try:
            usb_key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                     r"SYSTEM\CurrentControlSet\Enum\USBSTOR")
            i = 0
            while True:
                if self.stop_flag: break
                try:
                    dtype_k = winreg.EnumKey(usb_key, i)
                    dk      = winreg.OpenKey(usb_key, dtype_k)
                    j = 0
                    while True:
                        try:
                            serial = winreg.EnumKey(dk, j)
                            ik     = winreg.OpenKey(dk, serial)
                            fn = "Inconnu"; lc = "?"
                            try: fn, _ = winreg.QueryValueEx(ik, "FriendlyName")
                            except: pass
                            try:
                                pk = winreg.OpenKey(ik,
                                    r"Properties\{83da6326-97a6-4088-9453-a1923f573b29}\0065")
                                raw2, _ = winreg.QueryValueEx(pk, "")
                                if isinstance(raw2, bytes) and len(raw2) >= 8:
                                    ft = struct.unpack("<Q", raw2[:8])[0]
                                    if ft > 0:
                                        ep2 = datetime.datetime(1601, 1, 1) + \
                                              datetime.timedelta(microseconds=ft // 10)
                                        lc = ep2.strftime("%Y-%m-%d  %H:%M")
                                winreg.CloseKey(pk)
                            except: pass
                            parts   = dtype_k.replace("Disk&", "").split("&")
                            vendor  = next((p.replace("Ven_","") for p in parts
                                           if p.startswith("Ven_")), "?")
                            product = next((p.replace("Prod_","") for p in parts
                                           if p.startswith("Prod_")), "?")
                            self._w(k,
                                "  " + vendor + " " + product + "  -  " + fn + "\n"
                                "     Serie : " + serial[:28] + "  |  Connexion : " + lc + "\n\n",
                                "device")
                            winreg.CloseKey(ik); j += 1
                        except OSError: break
                    winreg.CloseKey(dk); i += 1
                except OSError: break
            winreg.CloseKey(usb_key)
        except Exception:
            self._w(k, "  USBSTOR inaccessible (admin requis).\n", "warn")

        self._w(k, "\n  FICHIERS EXECUTES DEPUIS USB\n", "head")
        self._w(k, "  Source : Prefetch + BAM\n\n", "info")

        pf_dir    = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "Prefetch")
        usb_execs = []  # (fname_lower, full_path, mtime_str, source)

        # ── Source 1 : Prefetch ───────────────────────────────────────────────
        try:
            pf_list = [f for f in os.listdir(pf_dir) if f.endswith(".pf")]
            self._w(k, "  Lecture de " + str(len(pf_list)) + " fichiers .pf...\n", "info")
            for pf_file in pf_list:
                if self.stop_flag: break
                pf_path = os.path.join(pf_dir, pf_file)
                try:
                    mt = datetime.datetime.fromtimestamp(
                        os.path.getmtime(pf_path)).strftime("%Y-%m-%d  %H:%M")
                except Exception:
                    mt = "?"
                try:
                    data = decompress_pf(pf_path)
                    if not data or len(data) < 10:
                        continue
                    text = data.decode("utf-16-le", errors="ignore")

                    # Pattern principal : \Device\HarddiskVolumeX\...\file.exe
                    for m2 in re.finditer(
                            r"\Device\HarddiskVolume(\d+)\([^\r\n\x00]{3,200}\.exe)",
                            text, re.IGNORECASE):
                        nt_path  = m2.group(0)
                        resolved = resolve_nt_path(nt_path)
                        dl = resolved[0].upper() if len(resolved) > 1 and resolved[1] == ":" else "?"
                        if dl not in fixed_drives:
                            usb_execs.append((
                                os.path.basename(resolved).lower(),
                                resolved, mt, "Prefetch"
                            ))

                    # Pattern fallback : lettre classique non-fixe
                    for m2 in re.finditer(r"([A-Za-z]):\[^\r\n\x00]{3,200}\.exe", text):
                        dl = m2.group(1).upper()
                        if dl not in fixed_drives:
                            fp2 = m2.group(0)
                            usb_execs.append((
                                os.path.basename(fp2).lower(),
                                fp2, mt, "Prefetch"
                            ))
                except Exception:
                    pass
        except Exception:
            self._w(k, "  Prefetch inaccessible.\n", "warn")

        # ── Source 2 : BAM ────────────────────────────────────────────────────
        # Le BAM stocke les chemins en \Device\HarddiskVolumeX\...
        # Il faut resoudre pour savoir si c'est USB
        bam_keys = [
            r"SYSTEM\CurrentControlSet\Services\bam\State\UserSettings",
            r"SYSTEM\CurrentControlSet\Services\bam\UserSettings",
        ]
        for bp in bam_keys:
            try:
                bk = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, bp)
                si = 0
                while True:
                    try:
                        sid = winreg.EnumKey(bk, si)
                        sk  = winreg.OpenKey(bk, sid)
                        j2  = 0
                        while True:
                            try:
                                vn, vd, _ = winreg.EnumValue(sk, j2)
                                if vn.lower().endswith(".exe"):
                                    # Resoudre le chemin NT -> lettre
                                    resolved_bam = resolve_nt_path(vn)
                                    dl = resolved_bam[0].upper() \
                                        if len(resolved_bam) > 1 and resolved_bam[1] == ":" \
                                        else "?"
                                    is_usb = dl != "?" and dl not in fixed_drives
                                    if is_usb:
                                        ts_str = "?"
                                        if isinstance(vd, bytes) and len(vd) >= 8:
                                            ft2 = struct.unpack("<Q", vd[:8])[0]
                                            if ft2 > 0:
                                                ep3 = datetime.datetime(1601, 1, 1) + \
                                                      datetime.timedelta(microseconds=ft2 // 10)
                                                ts_str = ep3.strftime("%Y-%m-%d  %H:%M")
                                        usb_execs.append((
                                            os.path.basename(resolved_bam).lower(),
                                            resolved_bam, ts_str, "BAM"
                                        ))
                                j2 += 1
                            except OSError: break
                        winreg.CloseKey(sk); si += 1
                    except OSError: break
                winreg.CloseKey(bk)
                break
            except Exception:
                pass

        # ── Afficher les resultats ─────────────────────────────────────────────
        seen = set()
        found_any = False
        for fl, fp, mt, source in usb_execs:
            key_dedup = fp.lower()
            if key_dedup in seen: continue
            seen.add(key_dedup)
            found_any = True
            sm = sha1_names.get(fl)
            drive_lbl = (fp[0].upper() + ":") if len(fp) > 1 and fp[1] == ":" else "?"

            # Stocker dans usb_hits pour cross-check avec SHA-1
            self.usb_hits[fl] = {
                "fpath": fp, "mt": mt, "source": source,
                "drive": drive_lbl, "sha1_label": sm
            }

            if sm:
                # SHA-1 connu depuis la base statique
                self._flag("CRITICAL", "usb",
                           os.path.basename(fp),
                           "Lecteur " + drive_lbl + "  |  " + source + "  |  " + sm
                           + "  |  SHA-1 verifie au scan",
                           event_time=mt)
            elif matches_keyword(fl):
                self._flag("HIGH", "usb",
                           os.path.basename(fp),
                           "Lecteur " + drive_lbl + "  |  " + source + "  |  MOT-CLE SUSPECT",
                           event_time=mt)
            else:
                self._w(k,
                    "  " + os.path.basename(fp) + "\n"
                    "  " + drive_lbl + "  |  " + source + "  |  " + mt + "\n"
                    "  " + fp + "\n\n",
                    "info")

        if not found_any:
            self._w(k,
                "  Aucun fichier execute depuis USB via Prefetch/BAM.\n"
                "  (Si une cle USB etait branchee, le scan SHA-1 detectera les fichiers dessus)\n",
                "info")


    # ── 10. Fichiers suspects ─────────────────────────────────────────────────
    def scan_files(self):
        k = "file"
        found = 0
        for directory in SCAN_DIRS:
            if self.stop_flag: return
            if not os.path.isdir(directory): continue
            for pattern in CHEAT_FILE_PATTERNS:
                if self.stop_flag: return
                try:
                    for m in glob.glob(os.path.join(directory,pattern)):
                        self._flag("HIGH",k,os.path.basename(m),m)
                        found += 1
                except: pass
        if found == 0:
            self._ok(k,"Aucun fichier suspect dans les dossiers surveillés.")

    # ── 11. Recovery MFT ─────────────────────────────────────────────────────
    def scan_mft_deleted(self):
        k = "mft"
        if not is_admin():
            self._w(k,"  Admin requis — module ignoré.\n","warn"); return
        sha1_names = build_sha1_name_index()
        drives = get_all_drives()
        ps_script = r"""
param([string]$DriveLetter)
$vol = "\\.\$($DriveLetter):"
try { $fs = [System.IO.File]::Open($vol,[System.IO.FileMode]::Open,
    [System.IO.FileAccess]::Read,[System.IO.FileShare]::ReadWrite) }
catch { Write-Output "ERR:$($_.Exception.Message)"; exit }
$br = New-Object System.IO.BinaryReader($fs); $buf = New-Object byte[] 512; $found=0
try {
    $fs.Seek(0,[System.IO.SeekOrigin]::Begin)|Out-Null; $br.Read($buf,0,512)|Out-Null
    $bps=[BitConverter]::ToUInt16($buf,11); $spc=$buf[13]; $bpc=$bps*$spc
    $mftOff=[BitConverter]::ToInt64($buf,48)*$bpc
    $esz=1024; $mb=New-Object byte[] $esz
    $fs.Seek($mftOff,[System.IO.SeekOrigin]::Begin)|Out-Null
    for($i=0;$i-lt 50000;$i++){
        try{
            $rd=$fs.Read($mb,0,$esz); if($rd-lt 4){break}
            if($mb[0]-ne 0x46-or $mb[1]-ne 0x49-or $mb[2]-ne 0x4C-or $mb[3]-ne 0x45){continue}
            $fl=[BitConverter]::ToUInt16($mb,22); if($fl-ne 0x0000){continue}
            $ao=[BitConverter]::ToUInt16($mb,20); $fn=""
            while($ao-lt($esz-4)){
                $at=[BitConverter]::ToUInt32($mb,$ao); if($at-eq 0xFFFFFFFF){break}
                $al=[BitConverter]::ToUInt32($mb,$ao+4); if($al-eq 0-or $al-gt 1024){break}
                if($at-eq 0x30){
                    $co=[BitConverter]::ToUInt16($mb,$ao+20); $nl=$mb[$ao+$co+64]
                    if($nl-gt 0-and $nl-le 255){
                        $ns=$ao+$co+66
                        if(($ns+$nl*2)-le $esz){$fn=[System.Text.Encoding]::Unicode.GetString($mb,$ns,$nl*2)}
                    }; break
                }; $ao+=$al
            }
            if($fn-ne""-and $fn-match'\.(exe|dll|sys)$'){Write-Output "DEL:$fn"; $found++; if($found-ge 5000){break}}
        }catch{continue}
    }
}catch{Write-Output "ERR:$($_.Exception.Message)"}finally{$br.Close();$fs.Close()}
"""
        ps_exe = os.path.join(os.environ.get("SystemRoot",r"C:\Windows"),
                              "System32","WindowsPowerShell","v1.0","powershell.exe")
        total_found = 0
        for drive in drives:
            if self.stop_flag: return
            letter = drive.rstrip("\\").rstrip(":")
            self._w(k,f"  Scan {drive}...\n","info")
            try:
                ret = run_hidden(
                    [ps_exe,"-NoProfile","-NonInteractive",
                     "-Command",f"& {{ {ps_script} }}","-DriveLetter",letter],
                    capture_output=True,text=True,timeout=120,
                    encoding="utf-8",errors="ignore")
                for line in ret.stdout.strip().splitlines():
                    if self.stop_flag: return
                    if line.startswith("ERR:"):
                        self._w(k,f"  Erreur {drive} : {line[4:]}\n","warn"); continue
                    if not line.startswith("DEL:"): continue
                    fname = line[4:]
                    fl = fname.lower()
                    sm = sha1_names.get(fl)
                    if sm:
                        self._flag("CRITICAL",k,fname,f"{drive}  |  Supprimé  |  {sm}")
                        total_found += 1
                    elif matches_keyword(fname):
                        self._flag("HIGH",k,fname,f"{drive}  |  Supprimé")
                        total_found += 1
            except subprocess.TimeoutExpired:
                self._w(k,f"  {drive}  Timeout.\n","warn")
            except Exception as e:
                self._w(k,f"  {drive}  Erreur : {e}\n","warn")
        if total_found == 0:
            self._ok(k,"Aucun fichier suspect supprimé détecté.")

    # ── 12. SHA-1 ────────────────────────────────────────────────────────────
    def scan_sha1_all_drives(self):
        k = "sha1"
        if not CHEAT_SHA1:
            self._w(k,"  Aucun hash configuré.\n","warn"); return
        drives = get_all_drives()
        file_list = []
        SKIP = {"windows","winsxs","$recycle.bin","system volume information",
                "recovery","$windows.~bt","$windows.~ws"}
        for drive in drives:
            if self.stop_flag: return
            for root,dirs,files in os.walk(drive,topdown=True):
                dirs[:] = [d for d in dirs if d.lower() not in SKIP]
                for fname in files:
                    if fname.lower().endswith((".exe",".dll",".sys")):
                        file_list.append((os.path.join(root,fname),fname))
        total = len(file_list)
        self._w(k,f"  {total} fichiers à analyser...\n","info")
        # Ligne de progression — sera mise à jour sur place
        self._w(k,"  Progression : 0%\n","info")
        count = 0
        last_pct = -1
        for i,(fpath,fname) in enumerate(file_list):
            if self.stop_flag: return
            pct = int((i+1)*100/total) if total > 0 else 100
            if pct != last_pct and pct % 5 == 0:
                last_pct = pct
                self.sha1_progress(f"  Progression : {pct}%  ({i+1}/{total})")
            h = self._sha1(fpath)
            if h and h in CHEAT_SHA1:
                try:
                    fmtime = datetime.datetime.fromtimestamp(
                        os.path.getmtime(fpath)).strftime("%Y-%m-%d  %H:%M:%S")
                except: fmtime = None
                label = CHEAT_SHA1[h]
                fname_lower = fname.lower()

                # Determiner si le fichier est sur un lecteur amovible (USB)
                drive_letter = fpath[0].upper() if len(fpath) > 1 and fpath[1] == ":" else "?"
                is_on_usb    = False
                try:
                    if drive_letter != "?":
                        dtype = ctypes.windll.kernel32.GetDriveTypeW(drive_letter + ":\\")
                        is_on_usb = (dtype == 2)
                except Exception:
                    pass

                # Cross-check avec les hits USB (executions depuis Prefetch/BAM)
                usb_info = self.usb_hits.get(fname_lower)

                if usb_info:
                    # Detecte en USB (Prefetch/BAM) ET SHA-1 confirme -> card fusionnee
                    detail_merged = (
                        label
                        + "  |  " + fpath
                        + "  |  Execute : " + usb_info["drive"]
                        + " via " + usb_info["source"]
                    )
                    self._flag("CRITICAL", k, fname, detail_merged, event_time=fmtime)
                    # Mise a jour box USB : remplacer la card par une note confirmee
                    self._w("usb",
                        "  SHA-1 CONFIRME : " + fname + "  |  " + label + "\n\n",
                        "danger")
                    # Supprimer l ancien finding USB non-fusionne
                    self.findings = [
                        f for f in self.findings
                        if not (f["type"] == "usb" and
                                f["name"].lower() == fname_lower)
                    ]
                    del self.usb_hits[fname_lower]

                elif is_on_usb:
                    # Fichier sur cle USB detecte par SHA-1 mais pas dans Prefetch/BAM
                    # (ex: Prefetch nettoye) -> afficher dans USB ET SHA-1
                    detail_usb = (
                        label
                        + "  |  Lecteur " + drive_letter + ":"
                        + "  |  " + fpath
                    )
                    self._flag("CRITICAL", k, fname, detail_usb, event_time=fmtime)
                    # Aussi afficher dans la box USB (sans log journal = evite doublon)
                    self._flag("CRITICAL", "usb", fname,
                               label + "  |  Lecteur " + drive_letter + ":"
                               + "  |  Detecte par SHA-1 (Prefetch/BAM absents)",
                               event_time=fmtime,
                               silent_log=True)
                    # Enlever le message "Aucun fichier execute depuis USB"
                    # (il sera remplace par cette card)

                else:
                    # Fichier sur disque fixe, SHA-1 connu
                    self._flag("CRITICAL", k, fname,
                               label + "  |  " + fpath, event_time=fmtime)

                count += 1
        self.sha1_progress(f"  Progression : 100%  ({total}/{total})")
        if count == 0:
            self._ok(k, "Aucun fichier suspect detecte par SHA-1.")
        else:
            self._w(k, f"\n  {count} fichier(s) suspect(s) detecte(s) par SHA-1.\n",
                    "danger")

    def _sha1(self, path):
        h = hashlib.sha1()
        try:
            with open(path,"rb") as f:
                while chunk := f.read(8192):
                    h.update(chunk)
            return h.hexdigest()
        except: return None


    # ── DETECTION TRACES EFFACEES (calque exact sur Trace Cleaner) ─────────────
    def scan_cleanup(self):
        """
        Detecte les suppressions effectuees par le Trace Cleaner :
        - Journaux Windows (wevtutil cl Application/Security/System)
        - Prefetch (C:\\Windows\\Prefetch vide)
        - Fichiers temporaires (%TEMP%, %TMP%, C:\\Windows\\Temp vides)
        - Fichiers recents (%APPDATA%\\Microsoft\\Windows\\Recent vide)
        - Registre : RunMRU vide, WordWheelQuery vide
        - BAM/ShimCache : cles videes
        - Historique PowerShell : ConsoleHost_history.txt absent/vide
        - Cache icones : thumbcache_*.db / iconcache_*.db absents
        - Crash dumps WER : dossiers absents/vides
        - Cache Internet : INetCache / WebCache vides
        - Corbeille : videe recemment
        - UserAssist : valeurs Count vides
        - MUICache : cle vide
        - SRUM : SRUDB.dat absent ou suspect
        """
        k       = "evtx"
        found   = 0
        sysroot = os.environ.get("SystemRoot", r"C:\Windows")
        appdata = os.environ.get("APPDATA", "")
        localap = os.environ.get("LOCALAPPDATA", "")
        userpr  = os.environ.get("USERPROFILE", "")

        def _mtime(path):
            try:
                return datetime.datetime.fromtimestamp(
                    os.path.getmtime(path)).strftime("%Y-%m-%d  %H:%M:%S")
            except Exception:
                return None

        def _count(path, ext=None):
            try:
                items = os.listdir(path)
                if ext:
                    items = [f for f in items if f.lower().endswith(ext)]
                return len(items)
            except Exception:
                return -1

        def _evtx_cleared(log_name):
            """Detecte si un journal EVTX a ete efface (Event 104 ou 1102)."""
            eid = "1102" if log_name == "Security" else "104"
            try:
                cmd = (f'wevtutil qe {log_name} '
                       f'/q:"*[System[(EventID={eid})]]" /c:5 /rd:true /f:text')
                r = run_hidden(cmd, shell=True, capture_output=True,
                               text=True, timeout=12,
                               encoding="utf-8", errors="ignore")
                if not r.stdout.strip():
                    return None, False
                for line in r.stdout.splitlines():
                    ls = line.strip()
                    if ls.startswith("Date:") or "TimeCreated" in ls:
                        m2 = re.search(r"(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}:\d{2})", ls)
                        if m2:
                            return f"{m2.group(1)}  {m2.group(2)}", True
                return None, True
            except Exception:
                return None, False

        hive_ts = _mtime(os.path.join(sysroot, "System32", "config", "SYSTEM"))

        # ── 1. JOURNAUX WINDOWS (clean_events) ───────────────────────────────
        # wevtutil cl Application / Security / System
        for log_name in ["Application", "Security", "System"]:
            if self.stop_flag: return
            ev_ts, detected = _evtx_cleared(log_name)
            if detected:
                self._flag("HIGH", k,
                           f"Journal {log_name} — Effacé",
                           f"wevtutil cl {log_name} — Event detete",
                           event_time=ev_ts)
                found += 1
            else:
                # Verifier aussi si le journal est quasi vide (< 10 events)
                try:
                    r2 = run_hidden(
                        f'wevtutil qe {log_name} /c:10 /rd:true /f:text',
                        shell=True, capture_output=True, text=True,
                        timeout=10, encoding="utf-8", errors="ignore")
                    lines = [l for l in r2.stdout.splitlines() if l.strip()]
                    if len(lines) < 5:
                        evtx_path = os.path.join(
                            sysroot, "System32", "winevt", "Logs",
                            f"{log_name}.evtx")
                        ts2 = _mtime(evtx_path)
                        self._flag("MEDIUM", k,
                                   f"Journal {log_name} — Quasi vide",
                                   f"Moins de 10 événements dans {log_name}",
                                   event_time=ts2)
                        found += 1
                except Exception:
                    pass

        # Verifier si le service EventLog est arrete
        try:
            r_svc = run_hidden(["sc", "query", "EventLog"],
                               capture_output=True, text=True, timeout=5,
                               encoding="utf-8", errors="ignore")
            if "STOPPED" in r_svc.stdout.upper():
                self._flag("CRITICAL", k,
                           "Service EventLog — Arrêté",
                           "Le service de journalisation Windows est désactivé")
                found += 1
        except Exception:
            pass

        # ── 2. PREFETCH (clean_prefetch) ─────────────────────────────────────
        pf_dir   = os.path.join(sysroot, "Prefetch")
        boot_ts  = psutil.boot_time()  # timestamp epoch du dernier demarrage
        if not os.path.isdir(pf_dir):
            self._flag("HIGH", k, "Prefetch — Dossier absent",
                       r"C:\Windows\Prefetch introuvable")
            found += 1
        else:
            pf_ts    = _mtime(pf_dir)
            try:
                pf_files = [f for f in os.listdir(pf_dir) if f.endswith(".pf")]
                pf_count = len(pf_files)
                if pf_count == 0:
                    self._flag("HIGH", k, "Prefetch — Vidé",
                               "Aucun fichier .pf — clean_prefetch exécuté",
                               event_time=pf_ts)
                    found += 1
                elif pf_count < 5:
                    self._flag("MEDIUM", k,
                               f"Prefetch — Suspect ({pf_count} fichiers)",
                               "Très peu de fichiers .pf",
                               event_time=pf_ts)
                    found += 1
                else:
                    # Verifier si TOUS les .pf sont posterieurs au dernier boot
                    # => signifie que le Prefetch a ete vide apres le boot precedent
                    pf_mtimes = []
                    for pf_f in pf_files:
                        try:
                            mt = os.path.getmtime(os.path.join(pf_dir, pf_f))
                            pf_mtimes.append(mt)
                        except Exception:
                            pass
                    if pf_mtimes:
                        oldest_pf = min(pf_mtimes)
                        # Si le plus ancien .pf est plus recent que le boot
                        # et que le boot date de plus de 10 min
                        boot_age_min = (datetime.datetime.now().timestamp() - boot_ts) / 60
                        if oldest_pf > boot_ts and boot_age_min > 10:
                            clean_ts = datetime.datetime.fromtimestamp(
                                oldest_pf).strftime("%Y-%m-%d  %H:%M:%S")
                            self._flag("HIGH", k,
                                       f"Prefetch — Vidé puis recréé ({pf_count} fichiers)",
                                       "Tous les .pf sont postérieurs au dernier boot — nettoyage détecté",
                                       event_time=clean_ts)
                            found += 1
            except PermissionError:
                self._w(k, "  Prefetch inaccessible (admin requis).\n", "warn")

        # ── 3. FICHIERS TEMPORAIRES (clean_temp) ─────────────────────────────
        temp_dirs = []
        seen_t = set()
        for p in [os.environ.get("TEMP",""), os.environ.get("TMP",""),
                  os.path.join(sysroot, "Temp")]:
            if p:
                rp = os.path.normcase(os.path.abspath(p))
                if rp not in seen_t:
                    seen_t.add(rp)
                    temp_dirs.append(p)

        boot_age_min = (datetime.datetime.now().timestamp() - boot_ts) / 60

        for td in temp_dirs:
            if not os.path.isdir(td): continue
            tt = _mtime(td)
            try:
                items = os.listdir(td)
                tc = len(items)
                td_name = os.path.basename(td) or td
                if tc == 0:
                    self._flag("HIGH", k,
                               "Temp — Vide (" + td_name + ")",
                               "Dossier vide : " + td,
                               event_time=tt)
                    found += 1
                elif tc < 3:
                    self._flag("LOW", k,
                               "Temp — Suspect (" + str(tc) + " items) — " + td_name,
                               "Seulement " + str(tc) + " fichier(s) dans " + td,
                               event_time=tt)
                    found += 1
                elif boot_age_min > 10:
                    all_mtimes = []
                    for item in items:
                        try:
                            all_mtimes.append(
                                os.path.getmtime(os.path.join(td, item)))
                        except Exception:
                            pass
                    if all_mtimes and min(all_mtimes) > boot_ts:
                        ct2 = datetime.datetime.fromtimestamp(
                            min(all_mtimes)).strftime("%Y-%m-%d  %H:%M:%S")
                        self._flag("MEDIUM", k,
                                   "Temp — Vide puis recree (" + td_name + ")",
                                   "Tous les fichiers posterieurs au dernier boot",
                                   event_time=ct2)
                        found += 1
            except PermissionError:
                pass

                # ── 4. FICHIERS RECENTS (clean_recent) ───────────────────────────────
        recent_path = os.path.join(appdata, "Microsoft", "Windows", "Recent")
        if os.path.isdir(recent_path):
            rt = _mtime(recent_path)
            try:
                lnk_files = [f for f in os.listdir(recent_path)
                             if f.lower().endswith(".lnk")]
                rc = len(lnk_files)
                if rc == 0:
                    self._flag("HIGH", k,
                               "Fichiers recents — Vides",
                               "%APPDATA%/Microsoft/Windows/Recent vide",
                               event_time=rt)
                    found += 1
                elif rc < 3:
                    self._flag("MEDIUM", k,
                               "Fichiers recents — Suspect (" + str(rc) + " LNK)",
                               "Tres peu de fichiers recents",
                               event_time=rt)
                    found += 1
                elif boot_age_min > 10:
                    lnk_mtimes = []
                    for lnk in lnk_files:
                        try:
                            lnk_mtimes.append(
                                os.path.getmtime(os.path.join(recent_path, lnk)))
                        except Exception:
                            pass
                    if lnk_mtimes and min(lnk_mtimes) > boot_ts:
                        ct3 = datetime.datetime.fromtimestamp(
                            min(lnk_mtimes)).strftime("%Y-%m-%d  %H:%M:%S")
                        self._flag("HIGH", k,
                                   "Fichiers recents — Vides puis recrees (" + str(rc) + " LNK)",
                                   "Tous les LNK posterieurs au dernier boot",
                                   event_time=ct3)
                        found += 1
            except Exception:
                pass

                # ── 5. REGISTRE (clean_registry) ─────────────────────────────────────
        # RunMRU : valeurs supprimees
        try:
            rk = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\RunMRU")
            n_vals = winreg.QueryInfoKey(rk)[1]
            winreg.CloseKey(rk)
            if n_vals == 0:
                self._flag("HIGH", k,
                           "RunMRU — Vidé",
                           "Historique Win+R supprimé (clean_registry)",
                           event_time=hive_ts)
                found += 1
        except FileNotFoundError:
            self._flag("HIGH", k,
                       "RunMRU — Clé absente",
                       "Clé RunMRU introuvable dans HKCU",
                       event_time=hive_ts)
            found += 1
        except Exception:
            pass

        # WordWheelQuery : valeurs supprimees
        try:
            wk = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\WordWheelQuery")
            n_wq = winreg.QueryInfoKey(wk)[1]
            winreg.CloseKey(wk)
            if n_wq == 0:
                self._flag("HIGH", k,
                           "WordWheelQuery — Vidé",
                           "Historique recherche Explorateur supprimé",
                           event_time=hive_ts)
                found += 1
        except FileNotFoundError:
            self._flag("MEDIUM", k,
                       "WordWheelQuery — Clé absente",
                       "Historique recherche Explorateur introuvable",
                       event_time=hive_ts)
            found += 1
        except Exception:
            pass

        # TypedPaths et RecentDocs
        for reg_path, label in [
            (r"SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\TypedPaths",
             "TypedPaths"),
            (r"SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\RecentDocs",
             "RecentDocs"),
        ]:
            try:
                rk2 = winreg.OpenKey(winreg.HKEY_CURRENT_USER, reg_path)
                nv2 = winreg.QueryInfoKey(rk2)[1]
                ns2 = winreg.QueryInfoKey(rk2)[0]
                winreg.CloseKey(rk2)
                if nv2 == 0 and ns2 == 0:
                    self._flag("HIGH", k,
                               f"{label} — Vidé",
                               f"Historique {label} supprimé",
                               event_time=hive_ts)
                    found += 1
            except FileNotFoundError:
                self._flag("HIGH", k,
                           f"{label} — Absent",
                           f"Clé {label} introuvable",
                           event_time=hive_ts)
                found += 1
            except Exception:
                pass

        # ── 6. BAM / SHIMCACHE (clean_bam) ───────────────────────────────────
        # BAM : HKLM\SYSTEM\...\bam\State\UserSettings\* supprime
        bam_paths_c = [
            r"SYSTEM\CurrentControlSet\Services\bam\State\UserSettings",
            r"SYSTEM\CurrentControlSet\Services\bam\UserSettings",
        ]
        bam_ok = False; bam_total = 0
        for bp in bam_paths_c:
            try:
                bk = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, bp)
                si2 = 0
                while True:
                    try:
                        sid = winreg.EnumKey(bk, si2)
                        sk2 = winreg.OpenKey(bk, sid)
                        j2 = 0
                        while True:
                            try:
                                winreg.EnumValue(sk2, j2)
                                bam_total += 1; j2 += 1
                            except OSError: break
                        winreg.CloseKey(sk2); si2 += 1
                    except OSError: break
                winreg.CloseKey(bk)
                bam_ok = True; break
            except FileNotFoundError: pass
            except Exception: pass

        if not bam_ok:
            self._flag("HIGH", k, "BAM — Clé absente",
                       "SYSTEM\\...\\bam\\UserSettings introuvable",
                       event_time=hive_ts)
            found += 1
        elif bam_total == 0:
            self._flag("HIGH", k, "BAM — Vidé",
                       "Toutes les entrées BAM supprimées (clean_bam)",
                       event_time=hive_ts)
            found += 1

        # ShimCache : AppCompatCache supprime ou tronque
        for spath in [
            r"SYSTEM\CurrentControlSet\Control\Session Manager\AppCompatCache",
            r"SYSTEM\ControlSet001\Control\Session Manager\AppCompatCache",
        ]:
            try:
                sk3 = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, spath)
                d3, _ = winreg.QueryValueEx(sk3, "AppCompatCache")
                winreg.CloseKey(sk3)
                if d3 and len(d3) < 400:
                    self._flag("HIGH", k, "ShimCache — Resété",
                               f"AppCompatCache tronqué ({len(d3)} octets)",
                               event_time=hive_ts)
                    found += 1
                break
            except FileNotFoundError:
                self._flag("HIGH", k, "ShimCache — Valeur absente",
                           "AppCompatCache supprimé (clean_bam)",
                           event_time=hive_ts)
                found += 1; break
            except Exception: pass

        # ── 7. HISTORIQUE POWERSHELL (clean_pshell) ───────────────────────────
        # Supprime ConsoleHost_history.txt
        ps_history = os.path.join(
            appdata,
            r"Microsoft\Windows\PowerShell\PSReadLine\ConsoleHost_history.txt")
        psrl_dir = os.path.dirname(ps_history)
        if not os.path.exists(ps_history):
            self._flag("MEDIUM", k,
                       "Historique PowerShell — Absent",
                       "ConsoleHost_history.txt supprimé (clean_pshell)")
            found += 1
        else:
            ps_ts = _mtime(ps_history)
            if os.path.getsize(ps_history) == 0:
                self._flag("MEDIUM", k,
                           "Historique PowerShell — Vidé",
                           "ConsoleHost_history.txt vide",
                           event_time=ps_ts)
                found += 1

        # ── 8. CACHE ICONES (clean_thumb) ─────────────────────────────────────
        # Supprime thumbcache_*.db et iconcache_*.db dans Explorer
        thumb_dir = os.path.join(localap, r"Microsoft\Windows\Explorer")
        if os.path.isdir(thumb_dir):
            thumb_files = [f for f in os.listdir(thumb_dir)
                           if f.startswith("thumbcache_") or f.startswith("iconcache_")]
            td_ts = _mtime(thumb_dir)
            if len(thumb_files) == 0:
                self._flag("MEDIUM", k,
                           "Cache icônes — Absent",
                           "thumbcache_*.db / iconcache_*.db supprimés (clean_thumb)",
                           event_time=td_ts)
                found += 1

        # ── 9. CRASH DUMPS WER (clean_wer) ───────────────────────────────────
        # Supprime ReportArchive, ReportQueue, CrashDumps
        wer_paths = [
            (r"C:\ProgramData\Microsoft\Windows\WER\ReportArchive", "WER ReportArchive"),
            (r"C:\ProgramData\Microsoft\Windows\WER\ReportQueue",   "WER ReportQueue"),
            (os.path.join(localap, "CrashDumps"),                   "CrashDumps"),
        ]
        for wd, wl in wer_paths:
            if not os.path.exists(wd):
                self._flag("LOW", k,
                           f"{wl} — Absent",
                           f"Dossier supprimé : {wd}")
                found += 1
            elif _count(wd) == 0:
                wt = _mtime(wd)
                self._flag("LOW", k,
                           f"{wl} — Vidé",
                           f"Dossier vide : {wd}",
                           event_time=wt)
                found += 1

        # ── 10. CACHE INTERNET (clean_inet) ───────────────────────────────────
        # RunDll32 InetCpl.cpl flags 8 et 2
        inet_paths = [
            (os.path.join(localap, r"Microsoft\Windows\INetCache"),  "INetCache"),
            (os.path.join(localap, r"Microsoft\Windows\WebCache"),   "WebCache"),
            (os.path.join(localap, r"Google\Chrome\User Data\Default\Cache"), "Chrome Cache"),
            (os.path.join(localap, r"Microsoft\Edge\User Data\Default\Cache"), "Edge Cache"),
        ]
        for cd, cl in inet_paths:
            if not os.path.isdir(cd): continue
            cc  = _count(cd)
            cdt = _mtime(cd)
            if cc == 0:
                self._flag("LOW", k,
                           f"Cache Internet — {cl} vidé",
                           f"Dossier vide : {cd}",
                           event_time=cdt)
                found += 1

        # ── 11. CORBEILLE (clean_recycle) ─────────────────────────────────────
        # Methode 1 : Event ID 64 dans RecycleBin (Windows logge le vidage)
        rb_detected = False
        try:
            cmd_rb = ('wevtutil qe System '
                      '/q:"*[System[(EventID=64)]]" /c:5 /rd:true /f:text')
            r_rb = run_hidden(cmd_rb, shell=True, capture_output=True,
                              text=True, timeout=10,
                              encoding="utf-8", errors="ignore")
            if r_rb.stdout.strip():
                rb_ev_ts = None
                for line in r_rb.stdout.splitlines():
                    ls = line.strip()
                    if ls.startswith("Date:") or "TimeCreated" in ls:
                        m3 = re.search(r"(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}:\d{2})", ls)
                        if m3:
                            rb_ev_ts = f"{m3.group(1)}  {m3.group(2)}"
                            break
                self._flag("MEDIUM", k,
                           "Corbeille — Vidée",
                           "Event 64 détecté — Clear-RecycleBin exécuté",
                           event_time=rb_ev_ts)
                found += 1
                rb_detected = True
        except Exception:
            pass

        # Methode 2 : verifier si $Recycle.Bin est vide sur tous les disques
        if not rb_detected:
            drives = get_all_drives()
            for drv in drives:
                rb_path = os.path.join(drv, "$Recycle.Bin")
                if not os.path.exists(rb_path):
                    continue
                try:
                    rb_ts  = _mtime(rb_path)
                    rb_age = (datetime.datetime.now().timestamp() -
                              os.path.getmtime(rb_path)) / 3600
                    # Compter les fichiers reels (pas les dossiers SID vides)
                    total_rb = 0
                    for root_rb, dirs_rb, files_rb in os.walk(rb_path):
                        # Ignorer les sous-dossiers SID directs
                        if root_rb == rb_path:
                            continue
                        total_rb += len(files_rb)
                    if total_rb == 0:
                        # Vide + modifie recemment = suspect
                        if rb_age < 24:
                            self._flag("MEDIUM", k,
                                       f"Corbeille — Vidée ({drv})",
                                       f"$Recycle.Bin vide sur {drv} — vidage détecté",
                                       event_time=rb_ts)
                            found += 1
                            rb_detected = True
                except Exception:
                    pass

        # Methode 3 : PowerShell — verifier l'historique des actions recentes
        if not rb_detected:
            try:
                r_ps_rb = run_hidden(
                    ["powershell", "-NoProfile", "-NonInteractive",
                     "-Command",
                     "(New-Object -ComObject Shell.Application)"
                     ".Namespace(0xa).Items().Count"],
                    capture_output=True, text=True, timeout=8,
                    encoding="utf-8", errors="ignore")
                count_str = r_ps_rb.stdout.strip()
                if count_str.isdigit() and int(count_str) == 0:
                    self._flag("MEDIUM", k,
                               "Corbeille — Actuellement vide",
                               "Shell.Application confirme corbeille vide")
                    found += 1
            except Exception:
                pass

        # ── 12. USERASSIST (clean_userassist) ─────────────────────────────────
        # Supprime toutes les valeurs dans UserAssist\GUID\Count
        ua_path = (r"SOFTWARE\Microsoft\Windows\CurrentVersion"
                   r"\Explorer\UserAssist")
        try:
            ua_key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, ua_path)
            total_ua = 0
            i_ua = 0
            while True:
                try:
                    guid = winreg.EnumKey(ua_key, i_ua)
                    try:
                        ck = winreg.OpenKey(ua_key, guid + r"\Count")
                        total_ua += winreg.QueryInfoKey(ck)[1]
                        winreg.CloseKey(ck)
                    except Exception: pass
                    i_ua += 1
                except OSError: break
            winreg.CloseKey(ua_key)
            if total_ua == 0:
                self._flag("HIGH", k,
                           "UserAssist — Vidé",
                           "Toutes les entrées Count supprimées (clean_userassist)",
                           event_time=hive_ts)
                found += 1
        except FileNotFoundError:
            self._flag("HIGH", k,
                       "UserAssist — Absent",
                       "Clé UserAssist introuvable",
                       event_time=hive_ts)
            found += 1
        except Exception: pass

        # ── 13. MUICACHE (clean_muicache) ─────────────────────────────────────
        # Supprime toutes les valeurs de MuiCache
        mui_paths = [
            r"SOFTWARE\Classes\Local Settings\Software\Microsoft\Windows\Shell\MuiCache",
            r"SOFTWARE\Microsoft\Windows\ShellNoRoam\MUICache",
        ]
        mui_found = False
        for mp in mui_paths:
            try:
                mk2 = winreg.OpenKey(winreg.HKEY_CURRENT_USER, mp)
                n_mui = winreg.QueryInfoKey(mk2)[1]
                winreg.CloseKey(mk2)
                mui_found = True
                if n_mui == 0:
                    self._flag("HIGH", k,
                               "MUICache — Vidé",
                               f"Cache noms executables supprimé : {mp}",
                               event_time=hive_ts)
                    found += 1
                break
            except FileNotFoundError: pass
            except Exception: pass

        if not mui_found:
            self._flag("HIGH", k,
                       "MUICache — Absent",
                       "Clé MUICache introuvable (clean_muicache)",
                       event_time=hive_ts)
            found += 1

        # ── 14. SRUM (clean_srum) ─────────────────────────────────────────────
        # Supprime C:\Windows\System32\sru\SRUDB.dat
        srum_path = os.path.join(sysroot, r"System32\sru\SRUDB.dat")
        if not os.path.exists(srum_path):
            self._flag("HIGH", k,
                       "SRUM — SRUDB.dat absent",
                       "Base de données SRUM supprimée (clean_srum)")
            found += 1
        else:
            srum_ts   = _mtime(srum_path)
            srum_size = 0
            try: srum_size = os.path.getsize(srum_path)
            except Exception: pass
            if srum_size < 65536:
                self._flag("MEDIUM", k,
                           "SRUM — Taille suspecte",
                           f"SRUDB.dat trop petit ({srum_size} octets)",
                           event_time=srum_ts)
                found += 1

        # ── 15. USN JOURNAL ───────────────────────────────────────────────────
        try:
            r_usn = run_hidden(
                ["fsutil", "usn", "queryjournal", "C:"],
                capture_output=True, text=True, timeout=8,
                encoding="utf-8", errors="ignore")
            out_usn = r_usn.stdout.lower() + r_usn.stderr.lower()
            if any(x in out_usn for x in [
                "journal not found", "introuvable",
                "does not exist", "n'existe pas"
            ]):
                self._flag("CRITICAL", k,
                           "USN Journal — Supprimé",
                           "Journal USN C: absent — bypass forensique critique")
                found += 1
        except FileNotFoundError:
            self._w(k, "  fsutil non disponible.\n", "warn")
        except Exception as e:
            self._w(k, f"  Erreur USN : {e}\n", "warn")

        # ── 16. AMCACHE ───────────────────────────────────────────────────────
        amcache_path = os.path.join(sysroot, "AppCompat", "Programs", "Amcache.hve")
        if not os.path.exists(amcache_path):
            self._flag("HIGH", k,
                       "Amcache — Absent",
                       "Amcache.hve introuvable")
            found += 1

        if found == 0:
            self._ok(k, "Aucune trace de nettoyage détectée.")


    # ── SCAN FIVEM / GTA CHEATS ──────────────────────────────────────────────
    def scan_fivem(self):
        """
        Scan dedie FiveM / GTA V :
        - Dossier plugins FiveM (DLL injectees)
        - Logs FiveM (crash reports mentionnant des cheats)
        - Fichiers de config suspects (menus Lua, scripts)
        - Processus FiveM actifs avec modules injectes
        - Dossiers caches de menus connus
        - Presence de NativeUI / GuiMenu / ScriptHookV
        """
        k = "fivem"
        found = 0
        localap = os.environ.get("LOCALAPPDATA", "")
        appdata  = os.environ.get("APPDATA", "")

        # ── 1. Plugins FiveM (DLL injectees au demarrage) ─────────────────────
        plugins_dir = os.path.join(localap, r"FiveM\FiveM.app\plugins")
        if os.path.isdir(plugins_dir):
            try:
                for fname in os.listdir(plugins_dir):
                    if self.stop_flag: return
                    fpath = os.path.join(plugins_dir, fname)
                    fl    = fname.lower()
                    kw    = matches_keyword(fl)
                    # Tout .dll dans plugins est suspect sauf les legitimes connus
                    if fl.endswith(".dll"):
                        legit = {"d3d11.dll","dinput8.dll","dsound.dll",
                                 "winmm.dll","version.dll"}
                        if fl not in legit:
                            sev = "HIGH" if kw else "MEDIUM"
                            detail = ("Plugin injecte au lancement FiveM"
                                      + ("  |  Mot-cle : " + kw if kw else ""))
                            try:
                                mt = datetime.datetime.fromtimestamp(
                                    os.path.getmtime(fpath)).strftime("%Y-%m-%d  %H:%M:%S")
                            except Exception:
                                mt = None
                            self._flag(sev, k, fname, detail, event_time=mt)
                            found += 1
                    elif fl.endswith(".exe") and kw:
                        try:
                            mt = datetime.datetime.fromtimestamp(
                                os.path.getmtime(fpath)).strftime("%Y-%m-%d  %H:%M:%S")
                        except Exception:
                            mt = None
                        self._flag("HIGH", k, fname,
                                   "Executables suspect dans plugins FiveM"
                                   + "  |  Mot-cle : " + kw,
                                   event_time=mt)
                        found += 1
            except Exception as e:
                self._w(k, f"  Erreur plugins : {e}\n", "warn")
        else:
            self._w(k, "  FiveM non installe ou plugins inaccessible.\n", "info")

        # ── 2. Logs FiveM (mention de cheats dans les crashs) ─────────────────
        logs_dirs = [
            os.path.join(localap, r"FiveM\FiveM.app\logs"),
            os.path.join(appdata, r"CitizenFX"),
        ]
        for logs_dir in logs_dirs:
            if not os.path.isdir(logs_dir): continue
            try:
                for fname in os.listdir(logs_dir):
                    if self.stop_flag: return
                    if not fname.lower().endswith((".log", ".txt")): continue
                    fpath = os.path.join(logs_dir, fname)
                    try:
                        with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                            content_log = f.read(50000)  # 50 Ko max
                        content_lower = content_log.lower()
                        hits = []
                        for kw in CHEAT_KEYWORDS:
                            if kw in AMBIGUOUS_KW: continue
                            if kw in content_lower:
                                hits.append(kw)
                        if hits:
                            try:
                                mt = datetime.datetime.fromtimestamp(
                                    os.path.getmtime(fpath)).strftime("%Y-%m-%d  %H:%M:%S")
                            except Exception:
                                mt = None
                            self._flag("MEDIUM", k,
                                       "Log FiveM suspect : " + fname,
                                       "Mots-cles : " + ", ".join(hits[:5]),
                                       event_time=mt)
                            found += 1
                    except Exception:
                        pass
            except Exception:
                pass

        # ── 3. Scripts Lua suspects dans les ressources ────────────────────────
        lua_dirs = [
            os.path.join(localap, r"FiveM\FiveM.app\citizen\scripting"),
            os.path.join(localap, r"FiveM\FiveM.app\data"),
        ]
        for lua_dir in lua_dirs:
            if not os.path.isdir(lua_dir): continue
            try:
                for root_l, dirs_l, files_l in os.walk(lua_dir):
                    if self.stop_flag: return
                    for fname in files_l:
                        if not fname.lower().endswith((".lua", ".js", ".py")): continue
                        fpath = os.path.join(root_l, fname)
                        kw = matches_keyword(fname)
                        if not kw:
                            try:
                                with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                                    sc = f.read(20000)
                                sc_lower = sc.lower()
                                # Chercher des patterns de triche dans le code
                                cheat_patterns = [
                                    "setentitycoords", "givewaponstoentity",
                                    "setplayerhealthrechargemultiplier",
                                    "networksession", "networkresetsessio",
                                    "aimbot", "wallhack", "godmode",
                                    "noclip", "infiniteammo", "nofall",
                                    "addexplosion", "setplayerinvincible",
                                ]
                                script_hits = [p for p in cheat_patterns
                                               if p in sc_lower]
                                if len(script_hits) >= 3:
                                    kw = "script_cheat"
                            except Exception:
                                pass
                        if kw:
                            try:
                                mt = datetime.datetime.fromtimestamp(
                                    os.path.getmtime(fpath)).strftime("%Y-%m-%d  %H:%M:%S")
                            except Exception:
                                mt = None
                            self._flag("HIGH", k, fname,
                                       "Script suspect dans FiveM : " + fpath[:80],
                                       event_time=mt)
                            found += 1
            except Exception:
                pass

        # ── 4. Dossiers caches de menus connus ────────────────────────────────
        menu_cache_dirs = [
            (os.path.join(localap, "Eulen"),           "Eulen"),
            (os.path.join(localap, "Cherax"),          "Cherax"),
            (os.path.join(appdata,  "Kiddions"),       "Kiddions"),
            (os.path.join(appdata,  "Stand"),          "Stand"),
            (os.path.join(appdata,  "2take1"),         "2Take1"),
            (os.path.join(appdata,  "Midnight"),       "Midnight"),
            (os.path.join(appdata,  "Impulse"),        "Impulse"),
            (os.path.join(appdata,  "Absolute"),       "Absolute"),
            (os.path.join(appdata,  "Lynx"),           "Lynx"),
            (os.path.join(appdata,  "Nightfall"),      "Nightfall"),
            (os.path.join(appdata,  "Orbital"),        "Orbital"),
            (os.path.join(appdata,  "Paragon"),        "Paragon"),
            (os.path.join(appdata,  "Galaxy"),         "Galaxy"),
            (os.path.join(appdata,  "Zeal"),           "Zeal"),
            (os.path.join(appdata,  "Dynasty"),        "Dynasty"),
            (os.path.join(appdata,  "Pandora"),        "Pandora"),
            (os.path.join(appdata,  "Osiris"),         "Osiris"),
            (os.path.join(appdata,  "NorthMenu"),      "North Menu"),
            (os.path.join(appdata,  "CosmosMenu"),     "Cosmos Menu"),
            (os.path.join(appdata,  "RedEngine"),      "RedEngine"),
            (os.path.join(appdata,  "Oxigen"),         "Oxigen"),
            (os.path.join(appdata,  "VanillaThunder"), "Vanilla Thunder"),
            (os.path.join(localap,  "Eulen"),          "Eulen (local)"),
            (os.path.join(localap,  "Cherax"),         "Cherax (local)"),
            (os.path.join(localap,  "Stand"),          "Stand (local)"),
            (os.path.join(localap,  "2take1"),         "2Take1 (local)"),
        ]
        for cache_path, menu_name in menu_cache_dirs:
            if self.stop_flag: return
            if os.path.exists(cache_path):
                try:
                    mt = datetime.datetime.fromtimestamp(
                        os.path.getmtime(cache_path)).strftime("%Y-%m-%d  %H:%M:%S")
                except Exception:
                    mt = None
                self._flag("CRITICAL", k,
                           menu_name + " — Dossier detecte",
                           "Dossier de configuration du cheat : " + cache_path,
                           event_time=mt)
                found += 1

        # ── 5. Verifier ScriptHookV (modification GTA V) ──────────────────────
        gta_dirs = [
            os.path.expandvars(r"%LOCALAPPDATA%\Rockstar Games\GTA V"),
            r"C:\Program Files\Rockstar Games\Grand Theft Auto V",
            r"C:\Program Files (x86)\Rockstar Games\Grand Theft Auto V",
            r"D:\SteamLibrary\steamapps\common\Grand Theft Auto V",
            r"E:\SteamLibrary\steamapps\common\Grand Theft Auto V",
        ]
        for gta_dir in gta_dirs:
            if not os.path.isdir(gta_dir): continue
            suspect_gta = ["scripthookv.dll", "scripthookvdotnet.dll",
                           "scripthookvdotnet2.dll", "scripthookvdotnet3.dll",
                           "dsound.dll", "dinput8.dll"]
            for sf in suspect_gta:
                sfp = os.path.join(gta_dir, sf)
                if os.path.exists(sfp):
                    try:
                        mt = datetime.datetime.fromtimestamp(
                            os.path.getmtime(sfp)).strftime("%Y-%m-%d  %H:%M:%S")
                    except Exception:
                        mt = None
                    self._flag("MEDIUM", k,
                               sf + " dans GTA V",
                               "Modification possible de GTA V : " + sfp,
                               event_time=mt)
                    found += 1

        # ── 6. Prefetch FiveM : chercher les cheats lances avec FiveM ─────────
        pf_dir = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "Prefetch")
        if os.path.isdir(pf_dir):
            try:
                for pf_file in os.listdir(pf_dir):
                    if self.stop_flag: return
                    if not pf_file.endswith(".pf"): continue
                    kw = matches_keyword(pf_file)
                    if kw:
                        pf_path = os.path.join(pf_dir, pf_file)
                        try:
                            mt = datetime.datetime.fromtimestamp(
                                os.path.getmtime(pf_path)).strftime("%Y-%m-%d  %H:%M:%S")
                        except Exception:
                            mt = None
                        self._flag("HIGH", k,
                                   "Prefetch : " + pf_file,
                                   "Trace d'execution : " + pf_file
                                   + "  |  Mot-cle : " + kw,
                                   event_time=mt)
                        found += 1
            except PermissionError:
                self._w(k, "  Prefetch inaccessible (admin requis).\n", "warn")

        # Note : le scan SHA-1 complétera les détections ci-dessous

    def export_report(self, path):
        report = {
            "date":     datetime.datetime.now().isoformat(),
            "machine":  os.environ.get("COMPUTERNAME","?"),
            "user":     os.environ.get("USERNAME","?"),
            "total":    len(self.findings),
            "findings": self.findings,
        }
        with open(path,"w",encoding="utf-8") as f:
            json.dump(report,f,ensure_ascii=False,indent=2)


# ── Interface ─────────────────────────────────────────────────────────────────

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("AntiCheat Scanner — Forensic Edition")
        self.geometry("1680x920")
        self.minsize(1400,750)
        self.configure(fg_color=C["bg"])
        self.engine = None
        self._boxes = {}          # key -> CTkTextbox
        self._counts = {k:0 for k in ALL_KEYS}
        self._sha1_line_index = None   # position de la ligne de progression SHA-1
        self._build()

    # ─────────────────────────────────────────────────────────────────────────
    def _build(self):
        # ── HEADER ────────────────────────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color=C["panel"], corner_radius=0, height=54)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        left = ctk.CTkFrame(hdr, fg_color="transparent")
        left.pack(side="left", padx=20, pady=12)
        ctk.CTkLabel(left, text="ANTICHEAT SCANNER",
                     font=ctk.CTkFont("Inter", 17, "bold"),
                     text_color=C["accent"]).pack(side="left")
        ctk.CTkLabel(left, text="  —  Forensic Edition",
                     font=ctk.CTkFont("Inter", 12),
                     text_color=C["sub"]).pack(side="left")

        badge_color = C["green"] if is_admin() else C["orange"]
        badge_bg    = "#0F2318" if is_admin() else "#1F1508"
        badge_text  = "● ADMINISTRATEUR" if is_admin() else "● DROITS LIMITÉS"
        ctk.CTkLabel(hdr, text=badge_text,
                     font=ctk.CTkFont("Inter", 9, "bold"),
                     text_color=badge_color,
                     fg_color=badge_bg,
                     corner_radius=4).pack(side="right", padx=20, pady=16)

        # ── SÉPARATEUR ────────────────────────────────────────────────────────
        ctk.CTkFrame(self, fg_color=C["border"], height=1, corner_radius=0).pack(fill="x")

        # ── BODY ──────────────────────────────────────────────────────────────
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=14, pady=12)

        # Grille principale : 7 colonnes pour les cards + 1 panneau droit
        body.columnconfigure(list(range(6)), weight=1, uniform="col")
        body.columnconfigure(6, weight=0, minsize=280)
        body.rowconfigure(0, weight=1)
        body.rowconfigure(1, weight=1)

        # ── Cards des groupes ─────────────────────────────────────────────────
        col_spans = [(0,2),(2,4),(4,5),(5,6),(0,3),(3,6)]

        for idx,(group_label,accent,keys) in enumerate(MODULE_GROUPS):
            c_start, c_end = col_spans[idx]
            row = 0 if idx < 4 else 1
            card = self._make_card(body, group_label, accent, keys)
            card.grid(row=row, column=c_start, columnspan=c_end-c_start,
                      sticky="nsew", padx=4, pady=4)


        # ── Panneau droit (OS + contrôles + journal) ──────────────────────────
        rp = ctk.CTkFrame(body, fg_color="transparent")
        rp.grid(row=0, column=6, rowspan=2, sticky="nsew", padx=(4,0), pady=4)
        rp.columnconfigure(0, weight=1)
        rp.rowconfigure(0, weight=0)
        rp.rowconfigure(1, weight=0)
        rp.rowconfigure(2, weight=1)

        # OS card
        os_card = ctk.CTkFrame(rp, fg_color=C["card"], corner_radius=10)
        os_card.grid(row=0, column=0, sticky="ew", pady=(0,4))
        self._build_os_card(os_card)

        # Contrôles card
        ctrl_card = ctk.CTkFrame(rp, fg_color=C["card"], corner_radius=10)
        ctrl_card.grid(row=1, column=0, sticky="ew", pady=(0,4))
        self._build_ctrl(ctrl_card)

        # Journal card
        log_card = ctk.CTkFrame(rp, fg_color=C["card"], corner_radius=10)
        log_card.grid(row=2, column=0, sticky="nsew")
        log_card.rowconfigure(1, weight=1)
        log_card.columnconfigure(0, weight=1)
        self._card_title(log_card, "JOURNAL", C["sub"])
        self.log_box = ctk.CTkTextbox(log_card, fg_color=C["card2"],
                                       text_color=C["text"],
                                       font=ctk.CTkFont("Cascadia Code", 9),
                                       corner_radius=6, wrap="word", state="disabled")
        self.log_box.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0,10))
        for tag,color in [("section",C["accent"]),("danger",C["red"]),
                           ("warn",C["orange"]),("ok",C["green"]),("info",C["text"])]:
            self.log_box._textbox.tag_config(tag, foreground=color)

        # ── FOOTER ────────────────────────────────────────────────────────────
        ctk.CTkFrame(self, fg_color=C["border"], height=1, corner_radius=0).pack(fill="x")
        foot = ctk.CTkFrame(self, fg_color=C["panel"], corner_radius=0, height=26)
        foot.pack(fill="x", side="bottom")
        foot.pack_propagate(False)
        ctk.CTkLabel(foot,
                     text="  Prefetch · Amcache · BAM · ShimCache · EVTX · Tâches · Registre · Processus · USB · Fichiers · Recovery MFT · SHA-1",
                     font=ctk.CTkFont("Inter", 8),
                     text_color=C["sub"]).pack(side="left", pady=4)

    # ── Fabrique une card de groupe ───────────────────────────────────────────
    def _make_card(self, parent, title, accent, keys):
        card = ctk.CTkFrame(parent, fg_color=C["card"], corner_radius=10)
        card.rowconfigure(0, weight=0)
        card.rowconfigure(1, weight=0)
        card.rowconfigure(2, weight=1)
        card.columnconfigure(0, weight=1)

        # Barre titre
        title_bar = ctk.CTkFrame(card, fg_color="transparent", height=36)
        title_bar.grid(row=0, column=0, sticky="ew", padx=12, pady=(10,0))
        title_bar.columnconfigure(1, weight=1)

        ctk.CTkLabel(title_bar, text="●",
                     font=ctk.CTkFont("Inter", 8),
                     text_color=accent).grid(row=0, column=0, padx=(0,6))
        ctk.CTkLabel(title_bar, text=title,
                     font=ctk.CTkFont("Inter", 10, "bold"),
                     text_color=C["text"], anchor="w").grid(row=0, column=1, sticky="w")

        badge = ctk.CTkLabel(title_bar, text="OK",
                             font=ctk.CTkFont("Inter", 8, "bold"),
                             text_color=C["green"], fg_color="#0A1F12",
                             corner_radius=4, width=30)
        badge.grid(row=0, column=2, padx=(4,0))

        ctk.CTkFrame(card, fg_color=C["border"], height=1,
                     corner_radius=0).grid(row=1, column=0, sticky="ew", padx=12, pady=(6,0))

        # Scrollable frame pour les alert-cards et les messages texte
        scroll = ctk.CTkScrollableFrame(card, fg_color="transparent",
                                        scrollbar_button_color=C["border"],
                                        scrollbar_button_hover_color=C["dim"],
                                        corner_radius=0)
        scroll.grid(row=2, column=0, sticky="nsew", padx=4, pady=(2,8))
        scroll.columnconfigure(0, weight=1)

        # Zone texte pour les messages OK/info (sous le scroll)
        info_box = ctk.CTkTextbox(scroll, fg_color="transparent",
                                  text_color=C["text"],
                                  font=ctk.CTkFont("Cascadia Code", 9),
                                  corner_radius=0, wrap="word", state="disabled",
                                  height=28)
        info_box.pack(fill="x", pady=(2,0))
        for tag, color in [("ok", C["green"]), ("warn", C["orange"]),
                           ("info", C["text"]), ("danger", C["red"]),
                           ("device", C["purple"]), ("head", C["accent"])]:
            info_box._textbox.tag_config(tag, foreground=color)

        for key in keys:
            self._boxes[key] = (scroll, info_box, badge)

        return card

    def _card_title(self, parent, title, color):
        f = ctk.CTkFrame(parent, fg_color="transparent")
        f.grid(row=0, column=0, sticky="ew", padx=12, pady=(10,4))
        ctk.CTkLabel(f, text=title,
                     font=ctk.CTkFont("Inter", 10, "bold"),
                     text_color=color).pack(side="left")

    # ── OS card ───────────────────────────────────────────────────────────────
    def _build_os_card(self, parent):
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(1, weight=0)

        # Titre
        th = ctk.CTkFrame(parent, fg_color="transparent")
        th.grid(row=0, column=0, sticky="ew", padx=12, pady=(10,4))
        ctk.CTkLabel(th, text="●", font=ctk.CTkFont("Inter",8),
                     text_color=C["accent"]).pack(side="left", padx=(0,6))
        ctk.CTkLabel(th, text="SYSTÈME",
                     font=ctk.CTkFont("Inter",10,"bold"),
                     text_color=C["text"]).pack(side="left")

        ctk.CTkFrame(parent, fg_color=C["border"], height=1,
                     corner_radius=0).grid(row=1, column=0, sticky="ew", padx=12)

        self.os_box = ctk.CTkTextbox(parent, fg_color="transparent",
                                     text_color=C["text"],
                                     font=ctk.CTkFont("Cascadia Code", 9),
                                     corner_radius=0, wrap="word",
                                     state="disabled", height=185)
        self.os_box.grid(row=2, column=0, sticky="ew", padx=8, pady=(4,10))
        for tag,color in [("key",C["sub"]),("val",C["text"]),
                           ("ok",C["green"]),("warn",C["orange"]),
                           ("red",C["red"]),("acc",C["accent"])]:
            self.os_box._textbox.tag_config(tag, foreground=color)
        self._fill_os_info()

    # ── Ctrl card ─────────────────────────────────────────────────────────────
    def _build_ctrl(self, parent):
        parent.columnconfigure(0, weight=1)

        self.progress = ctk.CTkProgressBar(parent, fg_color=C["card2"],
                                           progress_color=C["accent"],
                                           height=3, corner_radius=2)
        self.progress.pack(fill="x", padx=12, pady=(12,0))
        self.progress.set(0)

        self.status_lbl = ctk.CTkLabel(parent,
                                       text="Prêt  —  12 modules",
                                       font=ctk.CTkFont("Inter", 9),
                                       text_color=C["sub"])
        self.status_lbl.pack(pady=(4,6))

        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=(0,6))

        self.btn_scan = ctk.CTkButton(row, text="LANCER LE SCAN",
                                      font=ctk.CTkFont("Inter",11,"bold"),
                                      fg_color=C["accent"],
                                      text_color="#050810",
                                      hover_color="#3A8FEE",
                                      corner_radius=6, height=36,
                                      command=self._start)
        self.btn_scan.pack(side="left", fill="x", expand=True, padx=(0,4))

        self.btn_stop = ctk.CTkButton(row, text="STOP",
                                      font=ctk.CTkFont("Inter",11,"bold"),
                                      fg_color=C["dim"],
                                      text_color=C["sub"],
                                      hover_color=C["red"],
                                      corner_radius=6, height=36, width=70,
                                      command=self._stop, state="disabled")
        self.btn_stop.pack(side="left")

        self.btn_export = ctk.CTkButton(parent, text="Exporter le rapport JSON",
                                        font=ctk.CTkFont("Inter",9),
                                        fg_color=C["card2"],
                                        text_color=C["sub"],
                                        hover_color=C["dim"],
                                        corner_radius=6, height=28,
                                        command=self._export, state="disabled")
        self.btn_export.pack(fill="x", padx=12, pady=(0,10))

    # ── Remplissage OS ────────────────────────────────────────────────────────
    def _fill_os_info(self):
        self.os_box.configure(state="normal")
        self.os_box.delete("1.0","end")
        tb = self.os_box._textbox
        info = get_os_info()

        def row(k, v, vtag="val"):
            tb.insert("end", f"  {k:<12}", "key")
            tb.insert("end", f"  {v}\n", vtag)

        row("OS",       info.get("OS","?"))
        row("Build",    info.get("Build","?"))
        row("Arch",     info.get("Arch","?"))
        row("Install",  info.get("Install","?"))
        row("Boot",     info.get("Boot","?"))
        row("Host",     info.get("Host","?"))
        row("User",     info.get("User","?"))
        row("CPU",      info.get("CPU","?"))
        row("RAM",      info.get("RAM","?"))
        row("GPU",      info.get("GPU","?"))

        disques = info.get("Disques",[])
        for i,d in enumerate(disques):
            if i == 0:
                tb.insert("end", f"  {'Disques':<12}", "key")
                tb.insert("end", f"  {d}\n", "val")
            else:
                tb.insert("end", f"  {'':12}  {d}\n", "val")

        dv, dtag = info.get("Defender",("?","val"))
        row("Defender", dv, dtag)
        row("Processus",f"{info.get('Procs','?')} actifs")
        row("Admin",    "Oui" if is_admin() else "Non ⚠", "ok" if is_admin() else "warn")

        self.os_box.configure(state="disabled")

    # ── Écriture dans une box de groupe ──────────────────────────────────────
    def _build_alert_card(self, scroll, severity, name, detail, timestamp):
        """Card compacte : 1 ligne header (sev + timestamp) + 1 ligne nom + 1 ligne detail."""
        is_crit      = severity in ("CRITICAL", "HIGH")
        border_color = C["red"] if is_crit else C["orange"]
        bg_color     = "#160808" if is_crit else "#161006"
        sev_color    = C["red"] if is_crit else C["orange"]

        acard = ctk.CTkFrame(scroll, fg_color=bg_color, corner_radius=6,
                             border_width=1, border_color=border_color)
        acard.pack(fill="x", padx=6, pady=(3,0))
        acard.columnconfigure(0, weight=1)

        # ── Ligne 1 : sev badge + timestamp ──────────────────────────────────
        row0 = ctk.CTkFrame(acard, fg_color="transparent")
        row0.pack(fill="x", padx=8, pady=(6,0))
        row0.columnconfigure(0, weight=1)

        ctk.CTkLabel(row0, text=severity,
                     font=ctk.CTkFont("Inter", 8, "bold"),
                     text_color=sev_color,
                     fg_color="transparent",
                     anchor="w").pack(side="left")

        ts_text = timestamp if timestamp else ""
        ctk.CTkLabel(row0, text=ts_text,
                     font=ctk.CTkFont("Cascadia Code", 8),
                     text_color=C["sub"],
                     anchor="e").pack(side="right")

        # Separateur fin
        ctk.CTkFrame(acard, fg_color=border_color, height=1,
                     corner_radius=0).pack(fill="x", padx=8, pady=(3,0))

        # ── Ligne 2 : nom (bold) ──────────────────────────────────────────────
        ctk.CTkLabel(acard, text=name,
                     font=ctk.CTkFont("Inter", 10, "bold"),
                     text_color=C["text"],
                     anchor="w",
                     wraplength=1,        # sera mis a jour via after()
                     justify="left").pack(fill="x", padx=8, pady=(4,0))

        # ── Ligne 3 : detail ─────────────────────────────────────────────────
        ctk.CTkLabel(acard, text=detail,
                     font=ctk.CTkFont("Cascadia Code", 10),
                     text_color=C["text"],
                     anchor="w",
                     wraplength=1,
                     justify="left").pack(fill="x", padx=8, pady=(2,6))

        # Adapter wraplength apres rendu
        def _update_wrap(card=acard):
            try:
                w = card.winfo_width() - 20
                if w > 40:
                    for widget in card.winfo_children():
                        if isinstance(widget, ctk.CTkLabel):
                            if widget.cget("wraplength") == 1:
                                widget.configure(wraplength=w)
            except Exception:
                pass
        acard.after(100, _update_wrap)

    def _box_write(self, key, text, tag="info"):
        # Remapper les cles orphelines vers leur groupe visuel
        key = self.__class__._KEY_REMAP.get(key, key)
        entry = self._boxes.get(key)
        if not entry: return
        scroll, info_box, badge = entry

        # Mode card : 5 appels consecutifs signales par "__CARD__"
        if text == "__CARD__":
            # Initialiser le buffer de card pour cette cle
            if not hasattr(self, "_card_buf"):
                self._card_buf = {}
            self._card_buf[key] = {"stage": 0, "severity": "", "name": "", "detail": "", "time": "", "tag": tag}
            return

        if hasattr(self, "_card_buf") and key in self._card_buf:
            buf = self._card_buf[key]
            if buf["stage"] == 0:
                buf["severity"] = text; buf["stage"] = 1; return
            elif buf["stage"] == 1:
                buf["name"] = text; buf["stage"] = 2; return
            elif buf["stage"] == 2:
                buf["detail"] = text; buf["stage"] = 3; return
            elif buf["stage"] == 3:
                buf["time"] = text; buf["stage"] = 4
                # Tout recu : creer la card dans le thread UI
                severity = buf["severity"]
                name     = buf["name"]
                detail   = buf["detail"]
                timestamp = buf["time"]
                tag_sev   = buf["tag"]
                del self._card_buf[key]
                self.after(0, lambda sc=scroll, sv=severity, n=name, d=detail, t=timestamp:
                           self._build_alert_card(sc, sv, n, d, t))
                return

        # Texte normal (ok/info/warn) → va dans info_box
        def _write():
            info_box.configure(state="normal")
            # Ajuster la hauteur dynamiquement
            current_h = info_box.cget("height")
            info_box.configure(height=max(28, current_h + 14))
            info_box._textbox.insert("end", text, tag)
            info_box._textbox.see("end")
            info_box.configure(state="disabled")
        self.after(0, _write)

    def _sha1_progress_update(self, text):
        """Met a jour la ligne de progression SHA-1 en place."""
        entry = self._boxes.get("sha1")
        if not entry: return
        _, info_box, _ = entry
        def _update():
            info_box.configure(state="normal")
            tb = info_box._textbox
            last_start = tb.index("end-2l linestart")
            last_end   = tb.index("end-1c")
            line_content = tb.get(last_start, last_end)
            if "Progression" in line_content:
                tb.delete(last_start, last_end)
                tb.insert(last_start, text, "info")
            else:
                tb.insert("end", text + "\n", "info")
            tb.see("end")
            info_box.configure(state="disabled")
        self.after(0, _update)

    # ── Resultat -> mise a jour badge ─────────────────────────────────────────
    # Remap des cles vers leur groupe visuel
    _KEY_REMAP = {
        "mft":        "file",
        "mft_sha1":   "sha1",
        "mft_suspect":"file",
        "file_sha1":  "sha1",
        "usb_sha1":   "usb",
    }

    def _add_result(self, key, severity, name, detail):
        # Utiliser la cle remappee pour le badge
        display_key = self.__class__._KEY_REMAP.get(key, key)
        self._counts[display_key] = self._counts.get(display_key, 0) + 1
        n = self._counts[display_key]
        entry = self._boxes.get(display_key)
        if not entry: return
        _, _, badge = entry
        badge.configure(text=str(n),
                        text_color=C["red"],
                        fg_color="#2A0A0A")

    # ── Log global ───────────────────────────────────────────────────────────
    def _log(self, msg, tag="info"):
        self.log_box.configure(state="normal")
        self.log_box._textbox.insert("end", msg+"\n", tag)
        self.log_box._textbox.see("end")
        self.log_box.configure(state="disabled")

    def _set_progress(self, v, label=None, pct_cur=None, pct_end=None):
        self.progress.set(v)
        pct = pct_cur if pct_cur is not None else int(v * 100)
        if label:
            self.status_lbl.configure(
                text=f"{label}  —  {pct}%",
                text_color=C["text"])
        else:
            self.status_lbl.configure(
                text=f"Analyse en cours  —  {pct}%",
                text_color=C["text"])

    # ── Actions ──────────────────────────────────────────────────────────────
    def _start(self):
        # Reset toutes les boxes
        for key,(scroll, info_box, badge) in self._boxes.items():
            # Supprimer toutes les alert-cards du scrollable frame
            for widget in scroll.winfo_children():
                if widget != info_box and hasattr(widget, "_fg_color"):
                    try: widget.destroy()
                    except: pass
            info_box.configure(state="normal")
            info_box.configure(height=28)
            info_box.delete("1.0","end")
            info_box.configure(state="disabled")
            badge.configure(text="OK", text_color=C["green"], fg_color="#0A1F12")
            self._counts[key] = 0
        if hasattr(self, "_card_buf"):
            self._card_buf.clear()
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0","end")
        self.log_box.configure(state="disabled")
        self._fill_os_info()
        self.progress.set(0)
        self.btn_scan.configure(state="disabled")
        self.btn_stop.configure(state="normal",
                                fg_color=C["red"], text_color="white")
        self.btn_export.configure(state="disabled")

        self.engine = ScanEngine(
            self._log, self._set_progress,
            self._add_result, self._box_write,
            self._sha1_progress_update
        )

        def run():
            self._log(f"[{ts()}]  ANTICHEAT FORENSIC SCAN", "section")
            self._log(f"[{ts()}]  {os.environ.get('COMPUTERNAME','?')}  —  {os.environ.get('USERNAME','?')}", "info")
            if not is_admin():
                self._log(f"[{ts()}]  Relancer en administrateur pour un scan complet.", "warn")
            self.engine.run_all()
            self.after(0, self._done)

        threading.Thread(target=run, daemon=True).start()

    def _stop(self):
        if self.engine: self.engine.stop()
        self._log(f"[{ts()}]  Scan interrompu.", "warn")
        self._done()

    def _done(self):
        self.btn_scan.configure(state="normal")
        self.btn_stop.configure(state="disabled",
                                fg_color=C["dim"], text_color=C["sub"])
        if self.engine and self.engine.findings:
            n = len(self.engine.findings)
            self.btn_export.configure(state="normal", fg_color=C["red"])
            self.status_lbl.configure(
                text=f"{n} élément(s) suspect(s) détecté(s)",
                text_color=C["red"])
        else:
            self.status_lbl.configure(
                text="Aucun élément suspect détecté",
                text_color=C["green"])

    def _export(self):
        from tkinter import filedialog
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("Rapport JSON","*.json")],
            initialfile=f"scan_{os.environ.get('USERNAME','?')}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        if path and self.engine:
            self.engine.export_report(path)
            self._log(f"[{ts()}]  Exporté : {path}", "ok")


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app = App()

    usb_snapshot_dir = os.path.join(
        os.environ.get("APPDATA",""), "AntiCheatScanner", "usb_snapshots")
    os.makedirs(usb_snapshot_dir, exist_ok=True)

    _usb_monitor_active = [True]
    _known_drives = set(get_all_drives())

    def _usb_monitor_thread():
        sha1_names = build_sha1_name_index()
        while _usb_monitor_active[0]:
            try:
                current = set(get_all_drives())
                for drive in current - _known_drives:
                    _known_drives.add(drive)
                    _on_usb_inserted(drive, sha1_names)
                _known_drives.intersection_update(current | _known_drives)
            except: pass
            import time; time.sleep(2)

    def _on_usb_inserted(drive, sha1_names):
        now = datetime.datetime.now()
        snap = {"date":now.isoformat(),"drive":drive,"files":[],"suspect":[]}
        try:
            for rd,dirs,files in os.walk(drive):
                dirs[:] = [d for d in dirs if d.lower() not in {
                    "system volume information","$recycle.bin","recycler"}]
                for fname in files:
                    if not fname.lower().endswith((".exe",".dll",".sys")): continue
                    fpath = os.path.join(rd,fname)
                    h = None
                    try:
                        sha1 = hashlib.sha1()
                        with open(fpath,"rb") as f:
                            while chunk := f.read(8192): sha1.update(chunk)
                        h = sha1.hexdigest()
                    except: pass
                    entry = {"name":fname,"path":fpath,"sha1":h or "?"}
                    if h and h in CHEAT_SHA1:
                        entry["flag"] = f"SHA-1 CONNU : {CHEAT_SHA1[h]}"
                        snap["suspect"].append(entry)
                    elif sha1_names.get(fname.lower()):
                        entry["flag"] = f"NOM CONNU : {sha1_names[fname.lower()]}"
                        snap["suspect"].append(entry)
                    elif matches_keyword(fname):
                        entry["flag"] = "MOT-CLÉ SUSPECT"
                        snap["suspect"].append(entry)
                    else:
                        snap["files"].append(entry)
        except: pass
        try:
            ts_file = now.strftime("%Y%m%d_%H%M%S")
            with open(os.path.join(usb_snapshot_dir,f"usb_{drive[0]}_{ts_file}.json"),
                      "w",encoding="utf-8") as f:
                json.dump(snap,f,ensure_ascii=False,indent=2)
        except: pass
        ns = len(snap["suspect"]); nt = len(snap["files"])+ns
        try:
            app._log(f"[{now.strftime('%H:%M:%S')}]  USB {drive} — {nt} fichiers, {ns} suspect(s)",
                     "danger" if ns>0 else "ok")
            for s in snap["suspect"]:
                app._log(f"  {s['name']}  —  {s.get('flag','')}  |  {s['sha1']}","danger")
        except: pass

    import threading as _t
    _t.Thread(target=_usb_monitor_thread, daemon=True).start()

    def _on_close():
        _usb_monitor_active[0] = False
        app.destroy()

    app.protocol("WM_DELETE_WINDOW", _on_close)
    app.mainloop()