import requests
import logging
import os
from app.core.interfaces import IImageGenerator

logger = logging.getLogger(__name__)

class PollinationsImageGenerator(IImageGenerator):
    def __init__(self):
        self.base_url = "https://pollinations.ai/p/"
        self.width = 1280
        self.height = 720
        self.model = "flux" # Explicitly requesting Flux if supported, or default

    async def generate_image(self, prompt: str, output_path: str) -> bool:
        # Sanitize prompt for URL
        # Pollinations handles URL encoding, but robust prompt handling is good.
        # We add 'seed' for pseudo-randomness if we wanted, but requests does it.
        
        # Construct simplified prompt query
        # Format: https://pollinations.ai/p/{prompt}?width={w}&height={h}&model={model}&nologo=true
        
        # Note: 'nologo=true' might optionally hide watermark if supported by specific endpoint version,
        # but predominantly it's free/open.
        
        try:
            params = {
                "width": self.width,
                "height": self.height,
                "model": self.model,
                "seed": 42, # Static seed for testing? No, remove for production randomness or pass in.
                "nologo": "true"
            }
            
            # We append prompt to path, as per Pollinations API
            url = f"{self.base_url}{requests.utils.quote(prompt)}"
            
            logger.info(f"Generating image via Pollinations: {prompt[:50]}...")
            
            # Using sync requests in async wrapper (or use httpx in real prod)
            # For MVP/Task, blocking is acceptable or we run in executor.
            response = requests.get(url, params=params, timeout=30)
            
            if response.status_code == 200:
                with open(output_path, "wb") as f:
                    f.write(response.content)
                logger.info(f"Image saved to {output_path}")
                return True
            else:
                logger.error(f"Pollinations API Error: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Image generation failed: {e}")
            return False
