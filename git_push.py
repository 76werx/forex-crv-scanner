import subprocess, os
os.chdir(r"C:\Users\Admin\forex_crv_scanner")

subprocess.run(["git", "add", "-A"], shell=True)
r = subprocess.run(["git", "commit", "-m", "fix: dashboard cloud-sicher, requirements optimiert"],
                   shell=True, capture_output=True, text=True)
print(r.stdout)
if r.stderr:
    print(r.stderr)

r = subprocess.run(["git", "push"], shell=True, capture_output=True, text=True)
print(r.stdout)
if r.stderr:
    print(r.stderr)
