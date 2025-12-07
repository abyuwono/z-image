# Z-Image Turbo RunPod Serverless

Fast image generation using **Z-Image-Turbo** model from Alibaba's Tongyi Lab.

## 🚀 Features

- **6B Parameter Model**: Powerful and efficient image generation
- **Sub-second Inference**: Fast generation on enterprise GPUs
- **Photorealistic Quality**: Strong photorealistic image generation with excellent aesthetics
- **Bilingual Text Rendering**: Accurate Chinese and English text rendering
- **LoRA Support**: Optional LoRA models for style customization

## 📦 Model Components

| Component | Model | Size |
|-----------|-------|------|
| Text Encoder | qwen_3_4b.safetensors | ~8GB |
| Diffusion Model | z_image_turbo_bf16.safetensors | ~12GB |
| VAE | ae.safetensors | ~400MB |

## 🛠️ Deployment

### Build Docker Image

```bash
docker build -t z-image-serverless .
```

### Push to Docker Registry

```bash
docker tag z-image-serverless your-registry/z-image-serverless:latest
docker push your-registry/z-image-serverless:latest
```

### Deploy on RunPod

1. Create a new Serverless Endpoint on [RunPod](https://www.runpod.io/)
2. Use the Docker image: `your-registry/z-image-serverless:latest`
3. Configure GPU: Minimum 24GB VRAM (A5000, RTX 4090, L40, A100)
4. Set environment variables if needed

## 📋 API Parameters

### Required

| Parameter | Type | Description |
|-----------|------|-------------|
| `prompt` | string | Text description of the image to generate |

### Optional

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `width` | integer | 1024 | Image width (recommended: 512-2048) |
| `height` | integer | 1024 | Image height (recommended: 512-2048) |
| `seed` | integer | -1 | Random seed (-1 for random) |
| `steps` | integer | 9 | Inference steps (8-12 recommended for Turbo) |
| `cfg` | float | 1 | CFG scale (1 for ComfyUI workflow) |
| `sampler` | string | "res_multistep" | Sampler name |
| `scheduler` | string | "simple" | Scheduler type |
| `shift` | float | 3 | ModelSamplingAuraFlow shift value |
| `batch_size` | integer | 1 | Number of images to generate |
| `lora_name` | string | null | LoRA model filename |
| `lora_strength` | float | 1.0 | LoRA strength (0.0-2.0) |

## 📤 Request Example

```json
{
  "input": {
    "prompt": "Young Chinese woman in red Hanfu, intricate embroidery. Impeccable makeup, red floral forehead pattern. Elaborate high bun, golden phoenix headdress.",
    "width": 1024,
    "height": 1024,
    "seed": 42,
    "steps": 9
  }
}
```

## 📥 Response Example

### Single Image

```json
{
  "image": "base64_encoded_image_data...",
  "seed": 42,
  "width": 1024,
  "height": 1024
}
```

### Batch Images

```json
{
  "images": ["base64_image_1...", "base64_image_2..."],
  "seed": 42,
  "width": 1024,
  "height": 1024,
  "count": 2
}
```

## 🎨 Using LoRA

### Auto-Trigger LoRAs

LoRAs are automatically applied when their trigger word appears in the prompt. You can optionally specify a custom strength using the syntax `trigger(strength)`.

| Trigger Word | LoRA | Default Strength | Description |
|--------------|------|------------------|-------------|
| `aliciavikander` | zimage_aliciavikander_v1.safetensors | 0.85 | Alicia Vikander style |

#### Dynamic Strength Syntax

| Prompt Example | Strength Used |
|----------------|---------------|
| `aliciavikander as a warrior` | 0.85 (default) |
| `aliciavikander(1.0) as a warrior` | 1.0 |
| `aliciavikander(0.7) portrait` | 0.7 |
| `aliciavikander(2.5) photo` | 2.0 (clamped to max) |
| `aliciavikander(0.3) style` | 0.5 (clamped to min) |

**Strength range**: 0.5 - 2.0 (values outside this range are automatically clamped)

### Manual LoRA Selection

To manually specify a LoRA model:

```json
{
  "input": {
    "prompt": "A pixel art castle on a hill",
    "lora_name": "pixel_art_style_z_image_turbo.safetensors",
    "lora_strength": 1.0
  }
}
```

### Pre-included LoRAs

| LoRA File | Description |
|-----------|-------------|
| `pixel_art_style_z_image_turbo.safetensors` | Pixel art style |
| `zimage_aliciavikander_v1.safetensors` | Alicia Vikander (trigger: `aliciavikander`) |

## 📊 Performance

| Resolution | Steps | Approximate Time* |
|------------|-------|------------------|
| 512x512 | 8 | ~0.5s |
| 1024x1024 | 8 | ~1.5s |
| 1024x1024 | 9 | ~1.8s |
| 2048x2048 | 8 | ~5s |

*Times measured on A100 80GB GPU

## 🔗 References

- [Z-Image GitHub](https://github.com/Tongyi-MAI/Z-Image)
- [Hugging Face Model](https://huggingface.co/Tongyi-MAI/Z-Image-Turbo)
- [ComfyUI](https://github.com/comfyanonymous/ComfyUI)

## 📄 License

Z-Image models are released under Apache 2.0 license by Alibaba Tongyi Lab.
# z-image
