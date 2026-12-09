"""Local-only model adapter; never downloads models or uses paid APIs."""
import json
import urllib.request

class Ollama:
    def __init__(self, model, temperature=0, timeout=120):
        self.model = model
        self.temperature = temperature
        self.timeout = timeout
        self.usage = []
    def request(self, path, payload=None):
        body = None if payload is None else json.dumps(payload).encode()
        req = urllib.request.Request("http://127.0.0.1:11434" + path, data=body,
                                     headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            return json.load(r)
    def models(self):
        return self.request("/api/tags")["models"]
    def __call__(self, messages, structured=False):
        payload = {"model":self.model, "messages":messages, "stream":False,
                   "options":{"temperature":self.temperature}}
        if structured:
            payload["format"] = "json"
        result = self.request("/api/chat", payload)
        self.usage.append({"input_tokens":result.get("prompt_eval_count"),
                           "output_tokens":result.get("eval_count")})
        return result["message"]["content"]
