# -*- coding: utf-8 -*-
# Downloads a project to its PLC and starts it (IronPython, runs inside CODESYS).
#   $env:DL_PROJECT = "<project>"
#   & "C:\Program Files\CODESYS 3.5.21.50\CODESYS\Common\CODESYS.exe" --profile="CODESYS V3.5 SP21 Patch 5" --noUI `
#     --runscript="codesys\tools\download_and_run.py"
# Optional: DL_USER / DL_PASSWORD when the runtime has user management on.
import os

proj = projects.open(os.environ["DL_PROJECT"])
app = proj.active_application

user = os.environ.get("DL_USER")
if user:
    online.set_default_credentials(user, os.environ.get("DL_PASSWORD", ""))

oa = online.create_online_application(app)
print("LOGIN...")
oa.login(OnlineChangeOption.Never, True)   # full download, overwrite what runs there
print("LOGGED IN, state " + str(oa.application_state))
if oa.application_state != ApplicationState.run:
    oa.start()
print("STATE " + str(oa.application_state))
oa.create_boot_application()               # starts again after a runtime restart
print("BOOT APPLICATION CREATED")
oa.logout()
proj.close()
print("DONE")
