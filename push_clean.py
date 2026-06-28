import subprocess, os
os.chdir(r"C:\Users\Admin\forex_crv_scanner")
subprocess.run(["git", "add", "-A"], shell=True)
r = subprocess.run(["git", "commit", "-m", "cleanup"], shell=True, capture_output=True, text=True)
print(r.stdout or r.stderr or "Nothing to commit")
subprocess.run(["git", "push"], shell=True)
