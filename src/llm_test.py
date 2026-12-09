import sys
sys.path.insert(0, "src")
sys.stdout.reconfigure(encoding="utf-8")
from llm import generate

PROMPT = "Merkezi Bank nedir? Azerbaycan dilinde bir cumle ile cavab ver."
for model in ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-flash-latest"]:
    print("=== " + model)
    try:
        print(generate(PROMPT, model=model)[:300])
    except Exception as e:
        print("XETA:", type(e).__name__, str(e)[:150])
