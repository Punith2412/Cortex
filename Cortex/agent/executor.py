import os, shutil, subprocess, webbrowser
from pathlib import Path
import tkinter.messagebox as msgbox
from agent.brain import analyze_file
try:
    import pyautogui
    HAS_PYAUTOGUI = True
except ImportError:
    HAS_PYAUTOGUI = False
from config import SUCCESS, ERROR, ACCENT, WARNING

HOME      = os.environ.get("USERPROFILE", os.path.expanduser("~"))
DESKTOP   = os.path.join(HOME, "Desktop")
DOCUMENTS = os.path.join(HOME, "Documents")
DOWNLOADS = os.path.join(HOME, "Downloads")
SEARCH_ROOTS = [DESKTOP, HOME, DOCUMENTS, DOWNLOADS, "C:\\"]

# Map common app names to their executable
APP_MAP = {
    # Browser
    "browser":      "start msedge",
    "chrome":       "start chrome",
    "google chrome":"start chrome",
    "edge":         "start msedge",
    "firefox":      "start firefox",

    # Dev tools
    "vscode":       "code",
    "vs code":      "code",
    "visual studio code": "code",
    "anaconda":     "anaconda-navigator",
    "jupyter":      "jupyter notebook",
    "pycharm":      "pycharm",

    # System
    "file explorer":"explorer",
    "explorer":     "explorer",
    "files":        "explorer",
    "camera":       "start microsoft.windows.camera:",
    "calculator":   "calc",
    "notepad":      "notepad",
    "paint":        "mspaint",
    "wordpad":      "write",
    "cmd":          "cmd",
    "powershell":   "powershell",
    "terminal":     "wt",
    "task manager": "taskmgr",
    "control panel":"control",
    "settings":     "start ms-settings:",

    # Media
    "spotify":      "start spotify",
    "vlc":          "vlc",
    "photos":       "start ms-photos:",
    "movies":       "start mswindowsvideo:",

    # Communication
    "discord":      "start discord",
    "telegram":     "start telegram",
    "whatsapp":     "start whatsapp",
    "teams":        "start msteams:",
    "zoom":         "start zoom",

    # Office
    "excel":        "start excel",
    "word":         "start winword",
    "powerpoint":   "start powerpnt",

    "camera":       "microsoft.windows.camera:",
"file explorer":"explorer.exe",
"explorer":     "explorer.exe",
"anaconda":     "anaconda-navigator.exe",
}

def open_system_app(name: str):
    import shutil, time
    name_lower = name.lower().strip()
    exe = APP_MAP.get(name_lower, name_lower)

    # Windows Store / protocol apps
    if ":" in exe:
        try:
            os.startfile(exe)
            return True
        except:
            pass

    # Check if exe exists in PATH
    if shutil.which(exe):
        subprocess.Popen(exe, shell=True)
        return True

    # Search common install locations
    search_dirs = [
        os.environ.get("PROGRAMFILES", "C:\\Program Files"),
        os.environ.get("PROGRAMFILES(X86)", "C:\\Program Files (x86)"),
        os.environ.get("LOCALAPPDATA", ""),
        os.environ.get("APPDATA", ""),
        HOME,
    ]
    for d in search_dirs:
        try:
            for p in Path(d).rglob(f"{name}*.exe"):
                subprocess.Popen(str(p), shell=True)
                return True
        except:
            continue

    # Final fallback — Windows search (requires pyautogui)
    if HAS_PYAUTOGUI:
        pyautogui.hotkey("win")
        time.sleep(0.8)
        pyautogui.write(name, interval=0.05)
        time.sleep(0.5)
        pyautogui.press("enter")
    else:
        # fallback: try running by name directly
        try:
            subprocess.Popen(name, shell=True)
        except Exception:
            pass
    return True
def search_file(name: str) -> str:
    name_lower = name.lower().strip()
    for root in SEARCH_ROOTS:
        try:
            for entry in Path(root).rglob("*"):
                if name_lower in entry.name.lower():
                    return str(entry)
        except:
            continue
    return ""

def resolve_path(path: str) -> Path:
    if not path or path == "__search_result__":
        return Path(DESKTOP)
    low = path.lower().strip()
    if low == "desktop":    return Path(DESKTOP)
    if low == "home":       return Path(HOME)
    if low == "documents":  return Path(DOCUMENTS)
    if low == "downloads":  return Path(DOWNLOADS)
    if low in ("c:", "c:\\", "c drive"): return Path("C:\\")
    if os.path.isabs(path): return Path(path)
    found = search_file(path)
    if found: return Path(found)
    return Path(DESKTOP) / path


class Executor:
    def __init__(self, os_ref):
        self.os = os_ref
        self._last_search = ""

    def run(self, calls: list, log) -> str:
        results = []
        for call in calls:
            fn   = call.get("fn", "")
            args = call.get("args", {})
            for k, v in args.items():
                if v == "__search_result__" and self._last_search:
                    args[k] = self._last_search
            result = self._execute(fn, args, log)
            results.append(result)
            if fn == "done":
                break
        return "\n".join(results)

    def _execute(self, fn, args, log):
        try:
            if fn == "open_app":
                app = args.get("app", "").lower()
                if app in ("browser", "notepad", "calculator", "files"):
                    self.os.open_app(app)
                else:
                    open_system_app(app)
                log(f"Opened {app}")
                return f"opened {app}"

            elif fn == "browser_go":
                url = args.get("url", "")
                if not url.startswith("http"):
                    url = "https://" + url
                webbrowser.open(url)
                self.os.open_app("browser")
                self.os.browser.url_var.set(url)
                self.os.browser.status.configure(text=f"Opened: {url}", fg=SUCCESS)
                log(f"Opened → {url}")
                return f"opened {url}"

            elif fn == "notepad_write":
                text   = args.get("text", "")
                append = args.get("append", False)
                self.os.notepad.write(text, append)
                self.os.open_app("notepad")
                log("Wrote to notepad")
                return "wrote"

            elif fn == "notepad_save":
                filename = args.get("filename", "") or args.get("path", "untitled.txt")
                saved = self.os.notepad.save(filename)
                log(f"Saved → {saved}")
                return f"saved {saved}"

            elif fn == "notepad_clear":
                self.os.notepad.clear()
                log("Cleared notepad")
                return "cleared"

            elif fn == "file_search":
                name = args.get("name", "")
                log(f"Searching '{name}'...")
                found = search_file(name)
                if found:
                    self._last_search = found
                    log(f"Found → {found}")
                    return found
                log(f"Not found: {name}")
                return "not found"

            elif fn == "file_analyze":
                path = args.get("path", self._last_search)
                if not path or not Path(path).exists():
                    found = search_file(args.get("path", ""))
                    if found:
                        path = found
                    else:
                        log("File not found")
                        return "not found"
                log(f"Analyzing {Path(path).name}...")
                analysis = analyze_file(path)
                self.os.notepad.write(
                    f"── Analysis: {Path(path).name} ──\n\n{analysis}", False)
                self.os.open_app("notepad")
                log("Analysis complete")
                return analysis[:100]

            elif fn == "folder_open":
                name = args.get("name", "")
                log(f"Searching '{name}'...")
                found = search_file(name)
                if found:
                    p = Path(found)
                    folder = found if p.is_dir() else str(p.parent)
                    self.os.filemanager.load(folder)
                    self.os.open_app("files")
                    log(f"Opened → {folder}")
                    return f"opened {folder}"
                log(f"Not found: {name}")
                return "not found"

            elif fn == "file_read":
                path = resolve_path(args.get("path", ""))
                if not path.exists():
                    found = search_file(args.get("path", ""))
                    if found:
                        path = Path(found)
                    else:
                        log("Not found")
                        return "not found"
                content = path.read_text(encoding="utf-8", errors="ignore")
                self.os.notepad.write(f"── {path.name} ──\n{content}", False)
                self.os.open_app("notepad")
                log(f"Read → {path.name}")
                return "read"

            elif fn == "file_create":
                path    = resolve_path(args.get("path", "untitled.txt"))
                content = args.get("content", "")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
                log(f"Created → {path.name}")
                return f"created {path}"

            elif fn == "file_delete":
                path = resolve_path(args.get("path", ""))
                if not path.exists():
                    found = search_file(args.get("path", ""))
                    if found:
                        path = Path(found)
                    else:
                        log("Not found")
                        return "not found"
                if msgbox.askyesno("Confirm Delete", f"Delete '{path.name}'?"):
                    path.unlink() if path.is_file() else shutil.rmtree(path)
                    log(f"Deleted → {path.name}")
                    return "deleted"
                return "cancelled"

            elif fn == "file_rename":
                path    = resolve_path(args.get("path", ""))
                newname = args.get("newname", "")
                if not path.exists():
                    found = search_file(args.get("path", ""))
                    if found:
                        path = Path(found)
                path.rename(path.parent / newname)
                log(f"Renamed → {newname}")
                return "renamed"

            elif fn == "file_list":
                path = resolve_path(args.get("path", "desktop"))
                if not path.exists():
                    log(f"Not found: {path}")
                    return "not found"
                entries = sorted(path.iterdir(),
                                 key=lambda x: (x.is_file(), x.name.lower()))
                result  = "\n".join(
                    ("📁 " if e.is_dir() else "📄 ") + e.name
                    for e in entries[:100])
                self.os.notepad.write(f"── {path} ──\n{result}", False)
                self.os.open_app("notepad")
                log(f"Listed → {path.name}")
                return "listed"

            elif fn == "calculate":
                expr   = args.get("expression", "")
                result = str(eval(expr))
                self.os.calculator.show_result(expr, result)
                self.os.open_app("calculator")
                log(f"{expr} = {result}")
                return result

            elif fn == "done":
                msg = args.get("message", "Done")
                log(f"✓ {msg}")
                return msg

            else:
                log(f"Unknown: {fn}")
                return f"unknown: {fn}"

        except Exception as e:
            log(f"Error in {fn}: {e}")
            return f"failed: {e}"