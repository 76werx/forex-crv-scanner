import subprocess, os

os.chdir(os.path.dirname(os.path.abspath(__file__)))

# Git config
subprocess.run(["git", "config", "user.email", "user@forexscanner.local"], shell=True)
subprocess.run(["git", "config", "user.name", "Forex Scanner"], shell=True)

# Add
print("=== Add ===")
subprocess.run(["git", "add", "-A"], shell=True)

# Commit
print("=== Commit ===")
r = subprocess.run(["git", "commit", "-m", "initial commit"], shell=True, capture_output=True, text=True)
print(r.stdout)
if r.stderr:
    print(r.stderr)

# Log
print("=== Log ===")
subprocess.run(["git", "log", "--oneline"], shell=True)
