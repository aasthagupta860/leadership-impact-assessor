
import requests

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5:1.5b"


def generate_ai_response(prompt):
    """
    Generate a response using the locally installed Ollama model.
    Returns a dictionary with success status and response/error.
    """

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL_NAME,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "You are an evidence-based leadership "
                            "programme analyst. Use only the facts "
                            "provided in the user's prompt. Never invent "
                            "statistics, participant numbers, KPI values, "
                            "or outcomes. If information is missing, "
                            "explicitly say it is unavailable. "
                            "Do not claim causation without sufficient "
                            "evidence."
                        )
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "stream": False,
                "options": {
                    "temperature": 0.1
                }
            },
            timeout=300
        )

        response.raise_for_status()
        result = response.json()

        return {
            "success": True,
            "text": result["message"]["content"],
            "model": MODEL_NAME
        }

    except requests.exceptions.RequestException as error:
        return {
            "success": False,
            "text": "",
            "model": MODEL_NAME,
            "error": str(error)
        }
