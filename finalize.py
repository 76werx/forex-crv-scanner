import subprocess, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# Commit deletions
subprocess.run(["git", "add", "-A"], shell=True)
r = subprocess.run(["git", "commit", "-m", "cleanup temp files"], shell=True, capture_output=True, text=True)
print(r.stdout if r.stdout else "Nothing to commit")

# Final status
print("\n=== FINAL STATUS ===")
subprocess.run(["git", "status"], shell=True)
print()
subprocess.run(["git", "log", "--oneline"], shell=True)
print()

# File count
files = subprocess.run(["git", "ls-files"], shell=True, capture_output=True, text=True)
py_files = [f for f in files.stdout.split("\n") if f.endswith(".py")]
print(f"Python-Dateien in Git: {len(py_files)}")
