import logging
import base64
from openai import OpenAI
try:
    from ..config1 import config1
except ImportError:
    import sys
    from config1 import config1

logger = logging.getLogger(__name__)

class VisionAnalyst:
    def __init__(self, api_key: str):
        if not api_key:
            raise ValueError("OpenAI API Key is required")
        
        self.client = OpenAI(api_key=api_key)
        
    def _encode_image(self, image_bytes: bytes) -> str:
        """Encodes bytes to base64 string."""
        return base64.b64encode(image_bytes).decode('utf-8')

    def describe_visual(self, image_bytes: bytes, visual_type: str = "general") -> str:
        """
        Sends image bytes to OpenAI for description.
        """
        if not image_bytes:
            return "[Empty Image]"

        base64_image = self._encode_image(image_bytes)
        
        try:
            response = self.client.chat.completions.create(
                model=config1.VISION_MODEL_NAME,
                messages=[
                    {
                        "role": "system",
                        "content": config1.VISION_SYSTEM_PROMPT
                    },
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": f"Analyze this visual. Context: {visual_type}"},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{base64_image}"
                                }
                            }
                        ]
                    }
                ],
                max_tokens=500
            )
            
            content = response.choices[0].message.content
            if content:
                return content.strip()
            else:
                logger.warning("OpenAI returned empty response.")
                return "[Analysis Failed: Empty Response]"

        except Exception as e:
            logger.error(f"OpenAI API Error: {str(e)}")
            return f"[Analysis Failed: {str(e)}]"
