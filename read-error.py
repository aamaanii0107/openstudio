import os

# Check the eplusout.err file from the last run
err_path = r"run_0\run\eplusout.err"

if os.path.exists(err_path):
    with open(err_path, "r") as f:
        content = f.read()
    print(content)
else:
    print("File not found:", err_path)