# -*- coding: utf-8 -*-
# Applies .st files (same format export_pous.py writes) to a CODESYS project, builds it and saves it
# under a new name (IronPython, runs inside CODESYS).
#   & "C:\Program Files\CODESYS 3.5.21.50\CODESYS\Common\CODESYS.exe" --profile="CODESYS V3.5 SP21 Patch 5" --noUI `
#     --runscript="codesys\tools\apply_pous.py" --scriptargs:"<source.project> <st folder> <output.project>"
# The .st path relative to the folder is the object path under Application, e.g.
#   Digital Twin TCP Communication\FB_DigitalTwinTCPCommunication\ParseStream.st
# A missing object whose parent is a function block is created as a method.
# The output project is always saved; check the build lines ("Compile complete -- 0 errors") in stdout.
import sys, os, io

# Paths with spaces break --scriptargs, so they can also come from APPLY_SRC / APPLY_ST / APPLY_DST
if len(sys.argv) >= 4:
    src, st_dir, dst = sys.argv[1], sys.argv[2], sys.argv[3]
else:
    src, st_dir, dst = os.environ["APPLY_SRC"], os.environ["APPLY_ST"], os.environ["APPLY_DST"]
DECL = u"// ---- declaration ----\n"
IMPL = u"// ---- implementation ----\n"

proj = projects.open(src)
app = proj.active_application

def child(parent, name):
    for c in parent.get_children():
        if c.get_name() == name:
            return c
    return None

def parse(fn):
    with io.open(fn, "r", encoding="utf-8") as f:
        t = f.read().replace(u"\r\n", u"\n")
    if not t.startswith(DECL):
        raise Exception("missing declaration marker: " + fn)
    t = t[len(DECL):]
    if IMPL in t:
        decl, impl = t.split(IMPL, 1)
    else:
        decl, impl = t, None
    return decl.rstrip(u"\n") + u"\n", (impl.rstrip(u"\n") + u"\n") if impl is not None else None

for root, dirs, files in os.walk(st_dir):
    for f in sorted(files):
        if not f.endswith(".st"):
            continue
        rel = os.path.relpath(os.path.join(root, f), st_dir)[:-3].split(os.sep)
        obj = app
        for i, name in enumerate(rel):
            nxt = child(obj, name)
            if nxt is None and i == len(rel) - 1:
                obj.create_method(name)
                nxt = child(obj, name)   # the returned object has no textual interface; look it up again
                print("CREATED method " + "/".join(rel))
            if nxt is None:
                raise Exception("object not found: " + "/".join(rel))
            obj = nxt
        decl, impl = parse(os.path.join(root, f))
        if obj.has_textual_declaration:   # actions have no declaration part
            obj.textual_declaration.replace(decl)
        if impl is not None and obj.has_textual_implementation:
            obj.textual_implementation.replace(impl)
        print("APPLIED " + "/".join(rel))

app.build()
proj.save_as(dst)
print("SAVED " + dst)
proj.close()
print("DONE")
