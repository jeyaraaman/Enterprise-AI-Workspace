
import requests


OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen3.5:9b"


def generate_response(
    prompt: str,
    system_prompt: str | None = None,
) -> str:

    if not prompt or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    messages = []

    if system_prompt:
        messages.append({
            "role": "system",
            "content": system_prompt,
        })

    messages.append({
        "role": "user",
        "content": prompt,
    })

    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "stream": False,
        "think": False,
        "format": "json",
        "options": {
            "temperature": 0.2,
            "num_ctx": 4096,
            "num_predict": 600,
        },
    }

    try:
        response = requests.post(
            OLLAMA_URL,
            json=payload,
            timeout=180,
        )

        response.raise_for_status()

    except requests.RequestException as error:

        print("\n========== OLLAMA REQUEST ERROR ==========")
        print("Error:", repr(error))
        print("Payload model:", payload.get("model"))
        print("Message count:", len(messages))

        total_prompt_characters = sum(
            len(message.get("content", ""))
            for message in messages
        )

        print(
            "Total prompt characters:",
            total_prompt_characters,
        )

        print("===========================================\n")

        raise RuntimeError(
            f"Ollama request failed: {error}"
        ) from error

    try:
        data = response.json()

    except ValueError as error:
        raise RuntimeError(
            "Ollama returned an invalid JSON response."
        ) from error

    message = data.get("message", {})
    answer = message.get("content", "")

    if not answer or not answer.strip():
        raise RuntimeError(
            f"Ollama returned an empty response. "
            f"Full response: {data}"
        )

    return answer.strip()
