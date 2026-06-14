# SmOrSim TA — Model Training

This directory contains everything needed to fine-tune the SmOrSim teaching assistant model.

## Prerequisites

- Google Colab (free tier, T4 GPU) or local machine with 6+ GB VRAM
- Ollama installed locally (https://ollama.ai)

## Training Pipeline

### 1. Prepare data

Training examples are in `dataset.jsonl`. Each line is a JSON object with a `messages` array
containing user/assistant conversation pairs. The system prompt from `../prompts/system.txt`
is automatically prepended during training.

To add more training data, append JSONL lines following the existing format.

### 2. Fine-tune

On Google Colab or a GPU machine:

```bash
pip install unsloth trl datasets
python finetune.py
```

Training takes ~30-60 minutes on a T4 GPU with the current dataset size.

### 3. Deploy to Ollama

After training exports the GGUF file:

```bash
# Copy the gguf file to this directory if trained on Colab
# Then register with Ollama:
ollama create smorsim-ta -f Modelfile
```

### 4. Verify

```bash
ollama run smorsim-ta "What does the ADD instruction do in SmOrSim?"
```

## Model Details

- Base: Phi-3-mini-4k-instruct (3.8B parameters)
- Method: QLoRA (4-bit quantization during training)
- LoRA rank: 16, alpha: 32
- Export: GGUF q4_k_m (~2.3 GB)
- Inference RAM: ~3 GB
