import asyncio
import httpx
import os
from dotenv import load_dotenv

async def test_sarvam_tts():
    load_dotenv(dotenv_path="d:\\clawbot-symptom-checker\\clawbot-symptom-checker\\backend\\.env")
    api_key = os.getenv("SARVAM_API_KEY")
    if not api_key:
        print("NO API KEY")
        return

    payload = {
        "text": "నమస్కారం, నేను మీ CARELOOP బుకింగ్ అసిస్టెంట్. మీ క్లినిక్ అపాయింట్‌మెంట్ ఏర్పాటు చేయడానికి నేను ఇక్కడ ఉన్నాను.",
        "target_language_code": "te-IN",
        "speaker": "sudha",
        "pace": 1.0,
        "speech_sample_rate": 8000,
        "model": "bulbul:v3",
    }
    
    headers = {
        "api-subscription-key": api_key,
        "Content-Type": "application/json",
    }
    
    print("Sending request for Telugu with speaker 'pavithra'...")
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://api.sarvam.ai/text-to-speech",
            headers=headers,
            json=payload,
        )
        print("Status:", response.status_code)
        with open("d:\\clawbot-symptom-checker\\clawbot-symptom-checker\\tts_error.log", "w", encoding="utf-8") as f:
            f.write(response.text)
        print("Status:", response.status_code)
        print("Wrote full response to tts_error.log")

if __name__ == "__main__":
    asyncio.run(test_sarvam_tts())
