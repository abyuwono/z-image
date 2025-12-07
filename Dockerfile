# Z-Image Turbo RunPod Serverless
# Based on ComfyUI with Z-Image-Turbo model for fast image generation

FROM nvidia/cuda:12.1.1-cudnn8-devel-ubuntu22.04

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1

# Install system dependencies
RUN apt-get update && apt-get install -y \
    python3 \
    python3-pip \
    python3-venv \
    git \
    wget \
    curl \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Create symlinks for python
RUN ln -sf /usr/bin/python3 /usr/bin/python

# Install Python packages
RUN pip install --no-cache-dir --upgrade pip

# Install PyTorch with CUDA 12.1 support
RUN pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121

# Install other dependencies
RUN pip install -U "huggingface_hub[hf_transfer]"
RUN pip install runpod websocket-client

WORKDIR /

# Clone ComfyUI
RUN git clone https://github.com/comfyanonymous/ComfyUI.git && \
    cd /ComfyUI && \
    pip install -r requirements.txt

# Install ComfyUI Manager
RUN cd /ComfyUI/custom_nodes && \
    git clone https://github.com/Comfy-Org/ComfyUI-Manager.git && \
    cd ComfyUI-Manager && \
    pip install -r requirements.txt

# Create model directories
RUN mkdir -p /ComfyUI/models/text_encoders
RUN mkdir -p /ComfyUI/models/diffusion_models
RUN mkdir -p /ComfyUI/models/unet
RUN mkdir -p /ComfyUI/models/vae
RUN mkdir -p /ComfyUI/models/loras

# Download Z-Image-Turbo models from Hugging Face
# Text Encoder: Qwen 3 4B (~8GB)
RUN echo "Downloading text encoder..." && \
    wget --progress=dot:giga https://huggingface.co/Comfy-Org/z_image_turbo/resolve/main/split_files/text_encoders/qwen_3_4b.safetensors \
    -O /ComfyUI/models/text_encoders/qwen_3_4b.safetensors

# Diffusion Model: Z-Image Turbo BF16 (~12GB)
RUN echo "Downloading diffusion model..." && \
    wget --progress=dot:giga https://huggingface.co/Comfy-Org/z_image_turbo/resolve/main/split_files/diffusion_models/z_image_turbo_bf16.safetensors \
    -O /ComfyUI/models/diffusion_models/z_image_turbo_bf16.safetensors

# Create symlink in unet folder for UNETLoader compatibility
RUN ln -sf /ComfyUI/models/diffusion_models/z_image_turbo_bf16.safetensors /ComfyUI/models/unet/z_image_turbo_bf16.safetensors

# VAE: AE (~400MB)
RUN echo "Downloading VAE..." && \
    wget --progress=dot:giga https://huggingface.co/Comfy-Org/z_image_turbo/resolve/main/split_files/vae/ae.safetensors \
    -O /ComfyUI/models/vae/ae.safetensors

# Optional: Pixel Art Style LoRA (can be enabled via API)
RUN echo "Downloading Pixel Art LoRA (optional)..." && \
    wget --progress=dot:giga https://huggingface.co/tarn59/pixel_art_style_lora_z_image_turbo/resolve/main/pixel_art_style_z_image_turbo.safetensors \
    -O /ComfyUI/models/loras/pixel_art_style_z_image_turbo.safetensors || echo "LoRA download failed, continuing..."

# Alicia Vikander LoRA - trigger word: aliciavikander
RUN echo "Downloading Alicia Vikander LoRA..." && \
    wget --progress=dot:giga "https://huggingface.co/malcolmrey/zimage/resolve/main/zimage_aliciavikander_v1.safetensors?download=true" \
    -O /ComfyUI/models/loras/zimage_aliciavikander_v1.safetensors || echo "Alicia Vikander LoRA download failed, continuing..."

# Copy handler and workflow files
COPY . .
RUN chmod +x /entrypoint.sh

CMD ["/entrypoint.sh"]
