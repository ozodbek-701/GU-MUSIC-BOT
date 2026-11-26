import aiohttp

async def search_tracks(query: str):
    url = "https://itunes.apple.com/search"
    params = {"term": query, "entity": "song", "limit": 5}
    timeout = aiohttp.ClientTimeout(total=15)
    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url, params=params) as resp:
                if resp.status != 200:
                    return []
                data = await resp.json()
                return data.get("results", [])
    except Exception:
        return []

async def recognize_audio(audio_bytes: bytes, api_token: str, filename: str):
    # Audio yuborilgan parcha AudD xizmatiga jo‘natiladi.
    url = "https://api.audd.io/"
    form = aiohttp.FormData()
    form.add_field("api_token", api_token)
    form.add_field("return", "spotify,apple_music")
    form.add_field("file", audio_bytes, filename=filename, content_type="application/octet-stream")
    timeout = aiohttp.ClientTimeout(total=45)
    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(url, data=form) as resp:
                payload = await resp.json()
                return payload.get("result") if payload.get("status") == "success" else None
    except Exception:
        return None

def detect_social_platform(text: str):
    value = text.lower()
    platforms = {
        "youtube.com": "YouTube", "youtu.be": "YouTube",
        "tiktok.com": "TikTok", "instagram.com": "Instagram",
        "facebook.com": "Facebook", "fb.watch": "Facebook",
        "soundcloud.com": "SoundCloud"
    }
    for domain, name in platforms.items():
        if domain in value and value.startswith(("http://", "https://")):
            return name
    return None
