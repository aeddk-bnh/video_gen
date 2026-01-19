import asyncio
import os
from pathlib import Path
from dotenv import load_dotenv

# Load env before importing services
load_dotenv()

# Setup Logging
import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("FreeTierTest")

async def main():
    logger.info("🚀 Starting Free Tier Integration Test...")
    
    # Check Key
    if not os.getenv("GOOGLE_API_KEY"):
        logger.error("❌ GOOGLE_API_KEY is missing in .env!")
        return

    # 1. Test Script Generation (Gemini)
    logger.info("\n[1/3] Testing Gemini Script Generation...")
    from app.services.script_generator import ScriptGeneratorService
    
    script_gen = ScriptGeneratorService()
    # Dummy transcript
    transcript = "The future of AI is here. It is free, fast, and open for everyone. Adapters allow us to switch providers easily."
    
    try:
        scenes = await script_gen.generate_script(
            transcript=transcript,
            target_word_count=50,
            visual_style="cyberpunk"
        )
        logger.info(f"✅ Generated {len(scenes)} scenes!")
        logger.info(f"Scene 1 Text: {scenes[0].text}")
        logger.info(f"Scene 1 Prompt: {scenes[0].image_prompt}")
    except Exception as e:
        logger.error(f"❌ Script Gen Failed: {e}")
        return

    first_scene = scenes[0]
    PROJECT_ID = "test_project_free_tier"
    
    # 2. Test Image Generation (Pollinations)
    logger.info("\n[2/3] Testing Pollinations Image Generation...")
    from app.services.image_generator import ImageGeneratorService
    
    img_gen = ImageGeneratorService() # Defaults to pollinations per config
    try:
        img_path = await img_gen.generate_image(
            prompt=first_scene.image_prompt,
            project_id=PROJECT_ID,
            scene_id=1
        )
        logger.info(f"✅ Image Saved: {img_path}")
    except Exception as e:
        logger.error(f"❌ Image Gen Failed: {e}")

    # 3. Test Voice Generation (Edge TTS)
    logger.info("\n[3/3] Testing EdgeTTS Voice Generation...")
    from app.services.voice_generator import VoiceGeneratorService
    
    voice_gen = VoiceGeneratorService() # Defaults to edge-tts per config
    try:
        audio_path, duration = await voice_gen.generate_voice(
            text=first_scene.text,
            project_id=PROJECT_ID,
            scene_id=1,
            voice_style="male-neutral"
        )
        logger.info(f"✅ Audio Saved: {audio_path} (Duration: {duration}s)")
    except Exception as e:
        logger.error(f"❌ Voice Gen Failed: {e}")
        
    logger.info("\n✨ Test Complete! Check the 'media' folder.")

if __name__ == "__main__":
    asyncio.run(main())
