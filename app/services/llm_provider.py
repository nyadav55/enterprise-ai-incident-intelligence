# BaseLLMProvider: defines the common contract.

# OllamaProvider: implements that contract using Ollama.

# generate(): accepts a prompt and returns the generated text.

# Later, another provider can implement the same generate() method.
# This is an example of abstraction and polymorphism in Python.

# num_predict: 256 -	Limits generated output to 256 tokens
# num_ctx: 4096	- Sets the model context window
# timeout=(10, 180)	- 10-second connection timeout, 240-second read timeout
# prompt_eval_count	- Measures prompt processing
# eval_count	- Measures generated tokens
# total_duration	- Measures total Ollama processing time

# Common LLM provider interface.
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
                "num_predict": 512,  # Allow enough tokens for complete JSON
                "num_ctx": 4096
            }
        }

        # Request structured JSON when a schema is provided.
        if response_format is not None:
            request_data["format"] = response_format

        response = requests.post(
            self.api_url,
            json=request_data,
            timeout=(10, 240)  # Allow slower local model inference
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
