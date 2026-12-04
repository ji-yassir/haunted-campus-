"""Build a standalone executable:  python build.py   (needs: pip install pyinstaller)
PyInstaller does not cross-compile: build on Linux for Linux, on Windows for Windows."""
import os, subprocess, sys

try:
    import PyInstaller  # noqa: F401
except ImportError:
    sys.exit("PyInstaller is missing. Run: pip install pyinstaller")

here = os.path.dirname(os.path.abspath(__file__))
subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile",
                "--name", "haunted-campus", "--add-data", f"templates{os.pathsep}templates", "app.py"],
               cwd=here, check=True)
print("Done:", os.path.join(here, "dist", "haunted-campus" + (".exe" if os.name == "nt" else "")))
