"""Pluggable decision brain.

The agent architecture (tools -> metrics -> brain -> checker) never changes
when the brain changes. A brain is anything with:

    complete(messages) -> (text, usage_dict)

where messages is a list of {"role": ..., "content": ...} dicts and
usage_dict carries model / prompt_tokens / completion_tokens for logging.

Default brain: GroqBrain. Any user who clones this repo enters their OWN
key through the environment (never in code):

    export GROQ_API_KEY="<your-key>"          # your key, from console.groq.com
    export GROQ_MODEL="openai/gpt-oss-120b"  # optional, this is the default

Swapping providers means writing one small class with the same complete()
method; tools.py, metrics.py and checker.py are untouched.
"""
import json
import os
import urllib.error
import urllib.request

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODELS = ["openai/gpt-oss-120b", "qwen/qwen3.8-27b", "openai/gpt-oss-20b"]


class BrainError(RuntimeError):
    def __init__(self, status, body):
        super().__init__(f"brain API error {status}: {str(body)[:300]}")
        self.status = status
        self.body = body


class GroqBrain:
    """Decision brain backed by the Groq API, key from the environment."""

    def __init__(self, api_key=None, models=None):
        self.api_key = api_key or os.environ.get("GROQ_API_KEY")
        if not self.api_key:
            raise RuntimeError(
                "No API key found. Set your own key in the environment first:\n"
                '  export GROQ_API_KEY="<your-key>"   # from console.groq.com\n'
                "Never hardcode the key in code or files."
            )
        env_model = os.environ.get("GROQ_MODEL")
        self.models = models or ([env_model] if env_model else list(DEFAULT_MODELS))
        self._idx = 0

    @property
    def model(self):
        return self.models[self._idx % len(self.models)]

    def rotate_model(self):
        """Move to the next model (e.g. after a per-day rate cap)."""
        self._idx += 1
        return self.model

    def complete(self, messages, max_tokens=2600, temperature=0.2):
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "reasoning_effort": "low",
            "response_format": {"type": "json_object"},
        }
        request = urllib.request.Request(
            GROQ_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
                # Groq sits behind Cloudflare; a browser-like UA avoids 403/1010.
                "User-Agent": ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                               "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"),
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                resp = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            raise BrainError(e.code, e.read().decode("utf-8", errors="replace"))
        usage = resp.get("usage", {})
        record = {
            "model": payload["model"],
            "prompt_tokens": usage.get("prompt_tokens"),
            "completion_tokens": usage.get("completion_tokens"),
        }
        return resp["choices"][0]["message"]["content"], record
