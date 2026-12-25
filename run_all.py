"""run_all.py - run the whole pipeline with one command.

  python run_all.py                  # all steps on complaints.xlsx
  python run_all.py --demo           # check the 3 local demo pages instead
  python run_all.py --no-llm         # skip the local LLM step
  python run_all.py my_data.csv      # use another complaint file

A failed step is retried once. Optional steps are reported and skipped;
if a required step fails, the run stops so that old results are not reused.
Then review the results with:  streamlit run app.py
"""
import subprocess
import sys
import time
import urllib.request

DEMO_PAGES = [f"http://localhost:8000/{p}.html" for p in ("invest", "bank", "shop")]


def ollama_running():
    # llm_extract.py carries on when Ollama is down, so check before starting it
    try:
        urllib.request.urlopen("http://localhost:11434", timeout=3)
        return True
    except OSError:
        return False


def run(name, command, required=True):
    for attempt in (1, 2):
        print(f"\n=== {name}" + (" (retry)" if attempt == 2 else "") + " ===", flush=True)
        if subprocess.run([sys.executable, *command]).returncode == 0:
            return "OK"
    if required:
        sys.exit(f"\nStopped: '{name}' failed. Fix the error above and run again.")
    return "FAILED (skipped)"


def main():
    args = sys.argv[1:]
    demo, use_llm = "--demo" in args, "--no-llm" not in args
    files = [a for a in args if not a.startswith("--")]
    data = files[0] if files else "complaints.xlsx"
    log = {}

    log["Extract indicators"] = run("Extract indicators", ["extract.py", data])
    if use_llm:
        if not ollama_running():
            log["Classify with local LLM"] = "SKIPPED (Ollama is not running)"
        elif data.lower().endswith((".xlsx", ".xls")):
            log["Classify with local LLM"] = run("Classify with local LLM", ["llm_extract.py", data], required=False)
        else:
            log["Classify with local LLM"] = "SKIPPED (needs an Excel file)"
    log["Link scam networks"] = run("Link scam networks", ["network.py"], required=False)

    server = None
    try:
        if demo:
            server = subprocess.Popen([sys.executable, "demo_server.py"],
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(2)
        log["Check websites"] = run("Check websites", ["web_check.py"] + (["--url", *DEMO_PAGES] if demo else []))
    finally:
        if server:
            server.terminate()
    log["Score risk"] = run("Score risk", ["risk_score.py"])

    print("\n=== Summary ===")
    for step, result in log.items():
        print(f"{step:<26} {result}")
    print("\nNext: streamlit run app.py")


if __name__ == "__main__":
    main()
