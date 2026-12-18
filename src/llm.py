"""Single entry point to the LLM. To switch provider/model, change only this file or LLM_MODEL in .env."""
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

DEFAULT_MODEL = os.getenv("LLM_MODEL", "gemini-3.5-flash-lite")
_client = None


def _get_client():
    global _client
    if _client is None:
        _client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    return _client


def generate(prompt, system=None, model=None, temperature=0.0):
    """Send a prompt, return the answer text."""
    config = types.GenerateContentConfig(
        system_instruction=system,
        temperature=temperature,
    )
    resp = _get_client().models.generate_content(
        model=model or DEFAULT_MODEL,
        contents=prompt,
        config=config,
    )
    return resp.text


def generate_with_tools(prompt, tool_functions, system=None, model=None, max_calls=8, temperature=0.0):
    """Let the model call the given Python functions; the SDK runs them and feeds results back."""
    config = types.GenerateContentConfig(
        system_instruction=system,
        temperature=temperature,
        tools=tool_functions,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(maximum_remote_calls=max_calls),
    )
    resp = _get_client().models.generate_content(
        model=model or DEFAULT_MODEL,
        contents=prompt,
        config=config,
    )
    return resp.text
