"""Writes dist/LICENSES.txt with the licences of the open-source parts of DataForge-AI.exe.

Most of them ask that their text is passed on with the program. build-exe.ps1 runs this.
"""

import importlib.metadata, json, re, subprocess, sys
from pathlib import Path
from PyInstaller.archive.readers import CArchiveReader

wanted = re.compile(r"licen[sc]e|copying|notice", re.I)
parts = {"Python": [Path(sys.base_prefix) / "LICENSE.txt"]}

program = CArchiveReader("dist/DataForge-AI.exe")
inside = [*program.toc, *program.open_embedded_archive("PYZ.pyz").toc]
owners = importlib.metadata.packages_distributions()
names = {owner for n in inside for owner in owners.get(re.split(r"[\\/.]", n)[0], [])}
for name in sorted(names, key=str.lower):
    package = importlib.metadata.distribution(name)
    parts[f"{name} {package.version}"] = [
        Path(f.locate())
        for f in package.files or []
        if wanted.match(f.name) and f.suffix != ".py"
    ]

# The website's packages, including the tools that build it.
listed = subprocess.run(
    "npm ls --omit=dev --all --parseable", shell=True, capture_output=True, text=True
)
for folder in map(Path, sorted(set(listed.stdout.splitlines()[1:]))):
    about = json.loads((folder / "package.json").read_text("utf8"))
    texts = [f for f in folder.iterdir() if wanted.match(f.name) and f.is_file()]
    parts[f"{about['name']} {about['version']} ({about.get('license')})"] = texts

with open("dist/LICENSES.txt", "w", encoding="utf8") as out:
    out.write("DataForge-AI.exe contains these open-source parts. Thank you to their authors.\n")
    for name, texts in parts.items():
        out.write(f"\n{'=' * 80}\n{name}\n{'=' * 80}\n")
        for text in texts:
            out.write(text.read_text("utf8", errors="replace").strip() + "\n\n")
print("Licences of", len(parts), "parts written to dist/LICENSES.txt")
