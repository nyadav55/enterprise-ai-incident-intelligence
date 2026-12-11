


from abc import ABC, abstractmethod
import requests


class BaseLLMProvider(ABC):

    @abstractmethod
    def generate(
        self,
        prompt: str,
        response_format: dict | None = None
    ) -> str:
        pass


class OllamaProvider(BaseLLMProvider):

    def __init__(
        self,
        model: str = "qwen2.5:3b",
        base_url: str = "http://localhost:11434"
    ):
        self.model = model
        self.api_url = f"{base_url}/api/chat"

    def generate(
        self,
        prompt: str,
        response_format: dict | None = None
    ) -> str:

        print(f"LLM prompt length: {len(prompt)} characters")

        request_data = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "stream": False,
            "options": {
                "temperature": 0,
                "num_predict": 256,
                "num_ctx": 4096
            }
        }

        # Request structured JSON when a schema is provided.
        if response_format is not None:
            request_data["format"] = response_format

        response = requests.post(
            self.api_url,
            json=request_data,
            timeout=(10, 180)
        )

        response.raise_for_status()

        result = response.json()

        print(
            "LLM total time:",
            round(result.get("total_duration", 0) / 1e9, 2),
            "seconds"
        )

        print("Output tokens:", result.get("eval_count", 0))

        return result["message"]["content"]
