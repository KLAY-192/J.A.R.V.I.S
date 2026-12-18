import httpx

class FishAudioClient:
    def __init__(self, base_url: str = "http://127.0.0.1:8080"):
        self.base_url = base_url.rstrip("/")

    async def check_health(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                res = await client.get(f"{self.base_url}/v1/health")
                return res.status_code == 200
        except Exception:
            return False

    async def synthesize_speech(
        self,
        text: str,
        reference_id: str | None = None,
        speed: float = 1.0,
        format: str = "wav"
    ) -> bytes:
        payload = {
            "text": text,
            "format": format,
            "normalize": True,
        }
        if reference_id:
            payload["reference_id"] = reference_id

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(f"{self.base_url}/v1/tts", json=payload)
            response.raise_for_status()
            return response.content
