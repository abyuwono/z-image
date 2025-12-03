"""
Z-Image RunPod Serverless Client

Test client for Z-Image generation endpoint.
"""

import runpod
import base64
import time
import os
import sys

# Set your RunPod API key
RUNPOD_API_KEY = os.getenv("RUNPOD_API_KEY", "your-runpod-api-key")
ENDPOINT_ID = os.getenv("Z_IMAGE_ENDPOINT_ID", "your-endpoint-id")


def generate_image(
    prompt: str,
    width: int = 1024,
    height: int = 1024,
    seed: int = -1,
    steps: int = 9,
    cfg: float = 1,
    lora_name: str = None,
    lora_strength: float = 1.0,
    output_path: str = None
):
    """
    Generate an image using Z-Image Turbo model.
    
    Args:
        prompt: Text description of the image
        width: Image width (default: 1024)
        height: Image height (default: 1024)
        seed: Random seed (-1 for random)
        steps: Inference steps (default: 9)
        cfg: CFG scale (default: 1)
        lora_name: Optional LoRA model name
        lora_strength: LoRA strength (default: 1.0)
        output_path: Path to save the generated image
    
    Returns:
        dict: Response with image data and metadata
    """
    runpod.api_key = RUNPOD_API_KEY
    
    # Prepare input
    input_data = {
        "prompt": prompt,
        "width": width,
        "height": height,
        "seed": seed,
        "steps": steps,
        "cfg": cfg
    }
    
    if lora_name:
        input_data["lora_name"] = lora_name
        input_data["lora_strength"] = lora_strength
    
    print(f"🎨 Generating image...")
    print(f"   Prompt: {prompt[:80]}...")
    print(f"   Size: {width}x{height}")
    print(f"   Steps: {steps}, CFG: {cfg}")
    
    # Create endpoint
    endpoint = runpod.Endpoint(ENDPOINT_ID)
    
    # Run job
    start_time = time.time()
    run = endpoint.run(input_data)
    
    # Wait for completion
    print("⏳ Waiting for generation...")
    result = run.output()
    elapsed = time.time() - start_time
    
    print(f"✅ Generation completed in {elapsed:.2f}s")
    
    if "error" in result:
        print(f"❌ Error: {result['error']}")
        return result
    
    # Save image if output path specified
    if output_path and "image" in result:
        image_data = base64.b64decode(result["image"])
        with open(output_path, "wb") as f:
            f.write(image_data)
        print(f"💾 Image saved to: {output_path}")
    
    # Print metadata
    print(f"   Seed: {result.get('seed', 'N/A')}")
    print(f"   Dimensions: {result.get('width', 'N/A')}x{result.get('height', 'N/A')}")
    
    return result


def main():
    """Example usage"""
    # Example 1: Simple generation
    result = generate_image(
        prompt="A majestic tiger walking through a misty bamboo forest at dawn, photorealistic, 8k, detailed fur",
        width=1024,
        height=1024,
        seed=42,
        output_path="tiger_forest.png"
    )
    
    # Example 2: With pixel art LoRA
    result = generate_image(
        prompt="A pixel art castle on a floating island with waterfalls",
        width=1024,
        height=1024,
        lora_name="pixel_art_style_z_image_turbo.safetensors",
        lora_strength=1.0,
        output_path="pixel_castle.png"
    )
    
    # Example 3: Portrait
    result = generate_image(
        prompt="Young Chinese woman in red Hanfu, intricate embroidery. Impeccable makeup, red floral forehead pattern. Elaborate high bun, golden phoenix headdress, red flowers, beads.",
        width=768,
        height=1024,
        output_path="hanfu_portrait.png"
    )


if __name__ == "__main__":
    main()
