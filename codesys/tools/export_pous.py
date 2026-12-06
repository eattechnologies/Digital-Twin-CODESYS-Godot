# -*- coding: utf-8 -*-
# Exports every POU of a CODESYS project to plain-text .st files (IronPython, runs inside CODESYS).
# Usage (PowerShell), from the repo root. Work on a COPY of the project so the open IDE lock does not matter:
#   Copy-Item codesys\<proj>\X.project $env:TEMP\p.project
#   $env:POU_OUT = "codesys\<proj>\pous"
#   & "C:\Program Files\CODESYS 3.5.21.50\CODESYS\Common\CODESYS.exe" --profile="CODESYS V3.5 SP21 Patch 5" --noUI --runscript="codesys\tools\export_pous.py" --scriptargs:"$env:TEMP\p.project"
import sys, os, io
out = os.environ.get("POU_OUT")
proj = projects.open(sys.argv[1])
def walk(o, path):
    for c in o.get_children():
        name = c.get_name()
        try: decl = c.textual_declaration.text if c.has_textual_declaration else None
        except: decl = None
        try: impl = c.textual_implementation.text if c.has_textual_implementation else None
        except: impl = None
        if decl is not None or impl is not None:
            rel = path[3:] + [name]   # drop Device / Plc Logic / Application
            fn = os.path.join(out, *rel) + ".st"
            d = os.path.dirname(fn)
            if not os.path.isdir(d): os.makedirs(d)
            with io.open(fn, "w", encoding="utf-8") as f:
                f.write(u"// ---- declaration ----\n" + (decl or u"") + u"\n")
                if impl: f.write(u"// ---- implementation ----\n" + impl + u"\n")
        walk(c, path + [name])
for o in proj.get_children():
    walk(o, [o.get_name()])
proj.close()
print("DONE")
