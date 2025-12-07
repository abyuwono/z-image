"""
Z-Image Turbo RunPod Serverless Handler

Fast image generation using Z-Image-Turbo model (6B parameters)
with sub-second inference latency on enterprise GPUs.
"""

import runpod
from runpod.serverless.utils import rp_upload
import os
import websocket
import base64
import json
import uuid
import logging
import urllib.request
import urllib.parse
import time

# Logging setup
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

server_address = os.getenv('SERVER_ADDRESS', '127.0.0.1')
client_id = str(uuid.uuid4())

# LoRA trigger word mapping: { trigger_word: lora_filename }
# Default strength is 0.85, but can be overridden with trigger(strength) syntax
LORA_TRIGGERS = {
    "aliciavikander": "zimage_aliciavikander_v1.safetensors",
    # Add more trigger words here as needed
    # "pixelart": "pixel_art_style_z_image_turbo.safetensors",
}

# LoRA strength limits
LORA_DEFAULT_STRENGTH = 0.85
LORA_MIN_STRENGTH = 0.5
LORA_MAX_STRENGTH = 2.0


def detect_lora_from_prompt(prompt_text: str) -> tuple:
    """
    Detect if prompt contains any LoRA trigger words with optional dynamic strength.
    
    Syntax:
    - "aliciavikander" → uses default strength (0.85)
    - "aliciavikander(1.0)" → uses strength 1.0
    - "aliciavikander(0.7)" → uses strength 0.7
    - Strength is clamped to 0.5-2.0 range
    
    Returns (lora_name, lora_strength) if found, else (None, None)
    """
    import re
    prompt_lower = prompt_text.lower()
    
    for trigger, lora_name in LORA_TRIGGERS.items():
        # Pattern: trigger word optionally followed by (number)
        # e.g., "aliciavikander" or "aliciavikander(1.0)" or "aliciavikander(0.85)"
        pattern = rf'{re.escape(trigger)}(?:\(([0-9]*\.?[0-9]+)\))?'
        match = re.search(pattern, prompt_lower)
        
        if match:
            # Check if strength was specified in parentheses
            strength_str = match.group(1)
            if strength_str:
                try:
                    strength = float(strength_str)
                    # Clamp to valid range
                    strength = max(LORA_MIN_STRENGTH, min(LORA_MAX_STRENGTH, strength))
                    logger.info(f"Detected LoRA trigger '{trigger}' with custom strength: {strength}")
                except ValueError:
                    strength = LORA_DEFAULT_STRENGTH
                    logger.info(f"Detected LoRA trigger '{trigger}' with invalid strength, using default: {strength}")
            else:
                strength = LORA_DEFAULT_STRENGTH
                logger.info(f"Detected LoRA trigger '{trigger}' with default strength: {strength}")
            
            return (lora_name, strength)
    
    return (None, None)


def queue_prompt(prompt):
    """Queue a prompt to ComfyUI server"""
    url = f"http://{server_address}:8188/prompt"
    logger.info(f"Queueing prompt to: {url}")
    p = {"prompt": prompt, "client_id": client_id}
    data = json.dumps(p).encode('utf-8')
    req = urllib.request.Request(url, data=data)
    return json.loads(urllib.request.urlopen(req).read())


def get_image(filename, subfolder, folder_type):
    """Get image data from ComfyUI server"""
    url = f"http://{server_address}:8188/view"
    logger.info(f"Getting image from: {url}")
    data = {"filename": filename, "subfolder": subfolder, "type": folder_type}
    url_values = urllib.parse.urlencode(data)
    with urllib.request.urlopen(f"{url}?{url_values}") as response:
        return response.read()


def get_history(prompt_id):
    """Get generation history from ComfyUI server"""
    url = f"http://{server_address}:8188/history/{prompt_id}"
    logger.info(f"Getting history from: {url}")
    with urllib.request.urlopen(url) as response:
        return json.loads(response.read())


def get_images(ws, prompt):
    """Execute prompt and get generated images"""
    prompt_id = queue_prompt(prompt)['prompt_id']
    output_images = {}
    
    while True:
        out = ws.recv()
        if isinstance(out, str):
            message = json.loads(out)
            if message['type'] == 'executing':
                data = message['data']
                if data['node'] is None and data['prompt_id'] == prompt_id:
                    break
        else:
            continue

    history = get_history(prompt_id)[prompt_id]
    for node_id in history['outputs']:
        node_output = history['outputs'][node_id]
        images_output = []
        if 'images' in node_output:
            for image in node_output['images']:
                # Read image file and encode to base64
                image_data = get_image(image['filename'], image['subfolder'], image['type'])
                images_output.append(base64.b64encode(image_data).decode('utf-8'))
        output_images[node_id] = images_output

    return output_images


def load_workflow(workflow_path):
    """Load workflow JSON file"""
    with open(workflow_path, 'r') as file:
        return json.load(file)


def handler(job):
    """
    RunPod serverless handler for Z-Image generation
    
    Input parameters:
    - prompt: Text description of the image to generate (required)
    - negative_prompt: Text description of what to avoid (optional)
    - width: Image width, default 1024 (optional)
    - height: Image height, default 1024 (optional)
    - seed: Random seed for reproducibility (optional, -1 for random)
    - steps: Number of inference steps, default 9 (optional)
    - cfg: Classifier-free guidance scale, default 1 for ComfyUI (optional)
    - sampler: Sampler name, default "res_multistep" (optional)
    - scheduler: Scheduler name, default "simple" (optional)
    - shift: ModelSamplingAuraFlow shift value, default 3 (optional)
    - batch_size: Number of images to generate, default 1 (optional)
    - lora_name: Optional LoRA model name (optional)
    - lora_strength: LoRA strength, default 1.0 (optional)
    """
    job_input = job.get("input", {})
    logger.info(f"Received job input: {job_input}")
    
    # Validate required inputs
    if "prompt" not in job_input:
        return {"error": "prompt is required"}
    
    # Load workflow
    prompt = load_workflow("/z_image_turbo_api.json")
    
    # Get parameters with defaults
    text_prompt = job_input.get("prompt", "")
    width = job_input.get("width", 1024)
    height = job_input.get("height", 1024)
    seed = job_input.get("seed", -1)  # -1 = random
    steps = job_input.get("steps", 9)  # Z-Image Turbo uses 8-9 steps
    cfg = job_input.get("cfg", 1)  # ComfyUI workflow default
    sampler = job_input.get("sampler", "res_multistep")
    scheduler = job_input.get("scheduler", "simple")
    shift = job_input.get("shift", 3)
    batch_size = job_input.get("batch_size", 1)
    lora_name = job_input.get("lora_name", None)
    lora_strength = job_input.get("lora_strength", 1.0)
    
    # Auto-detect LoRA from prompt trigger words if not explicitly specified
    if not lora_name:
        auto_lora, auto_strength = detect_lora_from_prompt(text_prompt)
        if auto_lora:
            lora_name = auto_lora
            lora_strength = auto_strength
            logger.info(f"Auto-detected LoRA: {lora_name} (strength={lora_strength})")
    
    # If seed is -1, generate random seed
    if seed == -1:
        import random
        seed = random.randint(0, 2**63 - 1)
    
    logger.info(f"Generating image with prompt: {text_prompt[:100]}...")
    logger.info(f"Parameters: width={width}, height={height}, seed={seed}, steps={steps}")
    
    # Set prompt text (node 45 - CLIPTextEncode)
    prompt["45"]["inputs"]["text"] = text_prompt
    
    # Set image dimensions (node 41 - EmptySD3LatentImage)
    prompt["41"]["inputs"]["width"] = width
    prompt["41"]["inputs"]["height"] = height
    prompt["41"]["inputs"]["batch_size"] = batch_size
    
    # Set KSampler parameters (node 44)
    prompt["44"]["inputs"]["seed"] = seed
    prompt["44"]["inputs"]["steps"] = steps
    prompt["44"]["inputs"]["cfg"] = cfg
    prompt["44"]["inputs"]["sampler_name"] = sampler
    prompt["44"]["inputs"]["scheduler"] = scheduler
    prompt["44"]["inputs"]["denoise"] = 1.0
    
    # Set ModelSamplingAuraFlow shift (node 47)
    prompt["47"]["inputs"]["shift"] = shift
    
    # Set LoRA if specified - dynamically add node 48
    if lora_name:
        # Add LoraLoaderModelOnly node (node 48)
        prompt["48"] = {
            "class_type": "LoraLoaderModelOnly",
            "inputs": {
                "model": ["46", 0],
                "lora_name": lora_name,
                "strength_model": lora_strength
            }
        }
        # Rewire node 47 to get model from node 48 (LoRA) instead of node 46 (UNET)
        prompt["47"]["inputs"]["model"] = ["48", 0]
        logger.info(f"LoRA enabled: {lora_name} with strength {lora_strength}")
    else:
        # No LoRA - node 47 connects directly to node 46 (already set in JSON)
        logger.info("No LoRA specified, using base model")
    
    # Connect to ComfyUI WebSocket
    ws_url = f"ws://{server_address}:8188/ws?clientId={client_id}"
    logger.info(f"Connecting to WebSocket: {ws_url}")
    
    # Check HTTP connection first (max 2 minutes)
    http_url = f"http://{server_address}:8188/"
    logger.info(f"Checking HTTP connection to: {http_url}")
    
    max_http_attempts = 120
    for http_attempt in range(max_http_attempts):
        try:
            response = urllib.request.urlopen(http_url, timeout=5)
            logger.info(f"HTTP connection successful (attempt {http_attempt+1})")
            break
        except Exception as e:
            logger.warning(f"HTTP connection failed (attempt {http_attempt+1}/{max_http_attempts}): {e}")
            if http_attempt == max_http_attempts - 1:
                raise Exception("Cannot connect to ComfyUI server. Please check if the server is running.")
            time.sleep(1)
    
    ws = websocket.WebSocket()
    # WebSocket connection with retry (max 3 minutes)
    max_attempts = 36  # 3 minutes (5 seconds per attempt)
    for attempt in range(max_attempts):
        try:
            ws.connect(ws_url)
            logger.info(f"WebSocket connection successful (attempt {attempt+1})")
            break
        except Exception as e:
            logger.warning(f"WebSocket connection failed (attempt {attempt+1}/{max_attempts}): {e}")
            if attempt == max_attempts - 1:
                raise Exception("WebSocket connection timeout (3 minutes)")
            time.sleep(5)
    
    # Generate images
    images = get_images(ws, prompt)
    ws.close()
    
    # Find and return images
    for node_id in images:
        if images[node_id]:
            # Return first image (or all if batch_size > 1)
            if batch_size == 1:
                return {
                    "image": images[node_id][0],
                    "seed": seed,
                    "width": width,
                    "height": height
                }
            else:
                return {
                    "images": images[node_id],
                    "seed": seed,
                    "width": width,
                    "height": height,
                    "count": len(images[node_id])
                }
    
    return {"error": "No images generated"}


runpod.serverless.start({"handler": handler})
