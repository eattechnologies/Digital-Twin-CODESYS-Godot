# -*- coding: utf-8 -*-
# Prints the object tree, task configuration and libraries of a CODESYS project, then builds it
# and prints the compiler messages (IronPython, runs inside CODESYS). Work on a COPY of the project.
#   & "C:\Program Files\CODESYS 3.5.21.50\CODESYS\Common\CODESYS.exe" --profile="CODESYS V3.5 SP21 Patch 5" --noUI --runscript="codesys\tools\probe_project.py" --scriptargs:"$env:TEMP\p.project" > out.txt
import sys
proj = projects.open(sys.argv[1])

def walk(o, depth):
    for c in o.get_children():
        line = "  " * depth + c.get_name()
        try:
            if c.is_task:
                line += "  [TASK prio=%s type=%s interval=%s]" % (c.priority, c.kind_of_task, c.interval)
        except Exception as e:
            pass
        print(line)
        walk(c, depth + 1)

walk(proj, 0)

for o in proj.get_children(recursive=True):
    try:
        if o.is_libman:
            for lib in o.get_libraries():
                print("LIB", lib)
    except Exception:
        pass

app = proj.active_application
app.build()
for msg in system.get_message_objects():
    print("MSG", msg)
proj.close()
print("DONE")
