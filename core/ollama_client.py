import json
import threading
import requests


class OllamaError(RuntimeError):
    pass


class OllamaClient:
    def __init__(self, base_url: str = "http://localhost:11434", timeout: int = 20):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def is_available(self) -> bool:
        try:
            response = requests.get(f"{self.base_url}/api/version", timeout=3)
            response.raise_for_status()
            return True
        except requests.RequestException:
            return False

    def list_models(self) -> list[str]:
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=self.timeout)
            response.raise_for_status()
            return [item["name"] for item in response.json().get("models", [])]
        except requests.RequestException as exc:
            raise OllamaError(
                "Cannot connect to Ollama. Make sure Ollama is installed and running."
            ) from exc
        except (ValueError, KeyError) as exc:
            raise OllamaError("Ollama returned an unexpected model list.") from exc

    def pull_model(self, model: str):
        try:
            with requests.post(
                f"{self.base_url}/api/pull",
                json={"name": model, "stream": True},
                stream=True,
                timeout=(self.timeout, 1800),
            ) as response:
                response.raise_for_status()
                for line in response.iter_lines(decode_unicode=True):
                    if not line:
                        continue
                    try:
                        data = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if data.get("error"):
                        raise OllamaError(data["error"])
                    yield data
        except requests.RequestException as exc:
            raise OllamaError(f"Could not download model: {exc}") from exc

    def delete_model(self, model: str) -> None:
        try:
            response = requests.delete(
                f"{self.base_url}/api/delete",
                json={"name": model},
                timeout=self.timeout,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            raise OllamaError(f"Could not delete model: {exc}") from exc

    def stream_chat(
        self,
        model: str,
        messages: list[dict],
        temperature: float = 0.7,
        cancel_event: threading.Event | None = None,
    ):
        payload = {
            "model": model,
            "messages": messages,
            "stream": True,
            "options": {"temperature": max(0.0, min(2.0, float(temperature)))},
        }
        try:
            with requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                stream=True,
                timeout=(self.timeout, 300),
            ) as response:
                response.raise_for_status()
                for line in response.iter_lines(decode_unicode=True):
                    if cancel_event and cancel_event.is_set():
                        return
                    if not line:
                        continue
                    try:
                        data = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if data.get("error"):
                        raise OllamaError(data["error"])
                    chunk = data.get("message", {}).get("content", "")
                    if chunk:
                        yield chunk
                    if data.get("done"):
                        return
        except requests.ConnectionError as exc:
            raise OllamaError(
                "Lost connection to Ollama. Check that the local Ollama service is running."
            ) from exc
        except requests.Timeout as exc:
            raise OllamaError("Ollama took too long to respond.") from exc
        except requests.HTTPError as exc:
            detail = ""
            try:
                detail = exc.response.json().get("error", "")
            except Exception:
                pass
            raise OllamaError(detail or f"Ollama HTTP error: {exc}") from exc
