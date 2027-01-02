"""DataForge-AI as one Windows program. It needs no Docker, Python or Node.js.

It runs the usual backend on this computer only, keeps everything in one data folder and
shows the app in its own window. Closing the window stops it. build-exe.ps1 makes the .exe.
"""

import ctypes, hmac, logging, os, secrets, shutil, socket, subprocess, sys, threading, time
import urllib.request, webbrowser
from pathlib import Path

BUNDLE = getattr(sys, "_MEIPASS", "")
HERE = Path(BUNDLE or Path(__file__).resolve().parent)
DATA = Path(os.getenv("LOCALAPPDATA") or Path.home()) / "DataForge-AI"
MONTH = 30 * 86400


def message(text):
    uncover()
    ctypes.windll.user32.MessageBoxW(None, text, "DataForge-AI", 0x40)


def uncover():
    """Take the start picture away. Only the .exe has one."""
    try:
        import pyi_splash

        pyi_splash.close()
    except (ImportError, RuntimeError):
        pass


def own_files(use):
    """Programs started from here must not pick up the files packed into this one."""
    ctypes.windll.kernel32.SetDllDirectoryW(BUNDLE if use and BUNDLE else None)


def first(name="DataForge-AI"):
    """Only one copy may use the data. Windows frees this name when the program ends."""
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.restype = ctypes.c_void_p
    handle = kernel.CreateMutexW(None, False, "Local\\" + name)
    if ctypes.get_last_error() != 183:
        return True
    kernel.CloseHandle(ctypes.c_void_p(handle))
    return False


def prepare():
    """Settings come from the data folder only, never from another app's .env file."""
    from dotenv import load_dotenv

    for name in ("VERCEL", "DATABASE_URL", "TEST_DB", "OMNI_DISABLE_LIVE"):
        os.environ.pop(name, None)
    settings = DATA / ".env"
    if not settings.exists():
        shutil.copy(HERE / ".env.example", settings)
    load_dotenv(settings, encoding="utf-8-sig")  # Some editors add a mark at the start.
    os.environ.update(PYTHON_DOTENV_DISABLED="1", OMNI_DESKTOP=str(DATA))
    os.chdir(HERE)


def storage(engine):
    """Let background work and the screens share the data file without losing changes."""
    from sqlalchemy import event

    @event.listens_for(engine, "connect")
    def connected(connection, _):
        connection.isolation_level = None
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA busy_timeout=60000")

    @event.listens_for(engine, "begin")
    def begun(connection):
        # One change at a time, which PostgreSQL does with row locks.
        connection.exec_driver_sql("BEGIN IMMEDIATE")


def add_pages(app, key, folder, more):
    """Serve the website's files, and sign in the person this computer's data belongs to."""
    import main
    from fastapi.middleware.trustedhost import TrustedHostMiddleware
    from fastapi.responses import RedirectResponse
    from fastapi.staticfiles import StaticFiles

    # A website cannot reach the app by pointing its own name at this computer.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1"])

    class Pages(StaticFiles):
        def lookup_path(self, path):
            # On Windows, Next.js saves "name.__PAGE__.txt" as "name/__PAGE__.txt".
            for name in (path + ".html", path, path.replace(".__PAGE__", "/__PAGE__")):
                found = super().lookup_path(name)
                if found[1]:
                    break
            return found

    def check(given):
        # Only the program knows the key, so a website or another person cannot use this.
        right = hmac.compare_digest(given.encode(), key.encode())
        main.require(right, "Open DataForge-AI again.", 403)

    @app.get("/api/window/more")
    def another(given: str = ""):
        check(given)
        main.require(more(), "DataForge-AI is closing.", 503)

    @app.get("/api/window")
    def window(given: str = ""):
        check(given)
        with main.engine.begin() as c:
            people = c.execute(main.select(main.users)).all()
            if len(people) != 1:
                return RedirectResponse("/login" if people else "/signup", 303)
            page = RedirectResponse("/workspace", 303)
            main.sign_in(c, page, people[0].company, people[0].email, MONTH)
            return page

    @app.get("/")
    def start():
        return RedirectResponse("/workspace", 303)

    app.mount("/", Pages(directory=folder, html=True))


def listen():
    for port in (47821, 0):
        s = socket.socket()
        s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            s.bind(("127.0.0.1", port))
            s.listen()
            return s
        except OSError:
            s.close()
    raise OSError("No free port")


def browser():
    """Edge comes with Windows. Chrome can show the same kind of window."""
    for path in (
        "Microsoft/Edge/Application/msedge.exe",
        "Google/Chrome/Application/chrome.exe",
    ):
        for name in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
            program = Path(os.getenv(name) or "C:/") / path
            if program.exists():
                return program


def show(address):
    program = browser()
    if not program:
        webbrowser.open(address)
        return None
    own_files(False)
    return subprocess.Popen(
        [
            str(program),
            "--app=" + address,
            "--user-data-dir=" + str(DATA / "window"),
            "--window-size=1320,880",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-background-mode",
        ]
    )


class Windows:
    """The app's open windows. The program ends with the last one."""

    def __init__(self, address):
        self.address, self.open, self.closing = address, [], False
        self.lock = threading.Lock()

    def more(self):
        with self.lock:
            if not self.closing:
                window = show(self.address)
                self.open += [window] if window else []
            return not self.closing

    def wait(self):
        while self.open:
            self.open[0].wait()
            with self.lock:
                self.open.pop(0)
                self.closing = not self.open


def asked(address):
    """Ask the copy that is already running for another window. While it closes, it says no."""
    direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        direct.open(address.replace("?", "/more?"), timeout=10)
        return True
    except OSError:
        return False


def main():
    DATA.mkdir(parents=True, exist_ok=True)
    place = DATA / "address.txt"
    for _ in range(300):
        if first():
            break
        if place.exists() and asked(place.read_text()):
            return
        time.sleep(0.2)  # The other copy is still starting, or closing.
    else:
        return message("DataForge-AI is still closing. Please try again.")
    place.unlink(missing_ok=True)
    sys.stdout = sys.stderr = open(DATA / "app.log", "w", 1, encoding="utf8")
    logging.basicConfig(stream=sys.stderr, level=logging.WARNING)
    windows = None
    try:
        key = secrets.token_urlsafe(32)
        door = listen()
        address = f"http://127.0.0.1:{door.getsockname()[1]}/api/window?given={key}"
        # The window opens now and waits for its first page while the rest loads.
        windows = Windows(address)
        windows.more()
        own_files(True)
        prepare()
        import db

        storage(db.engine)
        import main as backend, local_ai, uvicorn

        db.meta.create_all(db.engine)
        folder = HERE / ("site" if BUNDLE else ".next-desktop")
        add_pages(backend.app, key, folder, windows.more)
        own_files(False)
        server = uvicorn.Server(uvicorn.Config(backend.app, log_config=None))
        work = threading.Thread(target=server.run, args=([door],), daemon=True)
        work.start()
        while not server.started:
            if not work.is_alive():
                raise RuntimeError("The server stopped")
            time.sleep(0.05)
        place.write_text(address)
        uncover()
        opened = time.time()
        windows.wait()
        if time.time() - opened < 1:
            # Another browser process shows the page, so its end cannot be seen from here.
            message("DataForge-AI is open in your browser. Press OK here to close it.")
        place.unlink(missing_ok=True)
        local_ai.stop_all()
        db.engine.dispose()
    except Exception:
        logging.exception("Could not run")
        for window in windows.open if windows else []:
            window.terminate()
        message(f"DataForge-AI could not start. The reason is in {DATA / 'app.log'}")
    sys.stderr.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
