"""
SmOrSim TA — LoRA fine-tuning script.

Run on Google Colab (free T4 GPU) or any machine with >= 6 GB VRAM.

Setup (in Colab):
    !pip install unsloth trl datasets

Usage:
    python finetune.py
"""

import json
from pathlib import Path

from unsloth import FastLanguageModel
from trl import SFTTrainer
from transformers import TrainingArguments
from datasets import Dataset

BASE_MODEL = "unsloth/Phi-3-mini-4k-instruct"
MAX_SEQ_LENGTH = 2048
DATASET_PATH = Path(__file__).parent / "dataset.jsonl"
OUTPUT_DIR = Path(__file__).parent / "output"
GGUF_DIR = Path(__file__).parent / "smorsim-ta-gguf"

LORA_R = 16
LORA_ALPHA = 32
LORA_DROPOUT = 0.05
TARGET_MODULES = [
    "q_proj", "k_proj", "v_proj", "o_proj",
    "gate_proj", "up_proj", "down_proj",
]

TRAINING_ARGS = dict(
    output_dir=str(OUTPUT_DIR),
    num_train_epochs=3,
    per_device_train_batch_size=4,
    gradient_accumulation_steps=2,
    learning_rate=2e-4,
    weight_decay=0.01,
    warmup_steps=10,
    logging_steps=5,
    save_strategy="epoch",
    fp16=True,
    optim="adamw_8bit",
)


def load_dataset() -> Dataset:
    """Load training data from JSONL and format for chat fine-tuning."""
    system_prompt_path = Path(__file__).parent.parent / "prompts" / "system.txt"
    system_prompt = system_prompt_path.read_text(encoding="utf-8").strip()

    examples = []
    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            entry = json.loads(line)
            messages = entry["messages"]
            formatted = f"<|system|>\n{system_prompt}<|end|>\n"
            for msg in messages:
                role = msg["role"]
                content = msg["content"]
                formatted += f"<|{role}|>\n{content}<|end|>\n"
            examples.append({"text": formatted})

    return Dataset.from_list(examples)


def main():
    print(f"Loading base model: {BASE_MODEL}")
    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=BASE_MODEL,
        max_seq_length=MAX_SEQ_LENGTH,
        load_in_4bit=True,
    )

    print("Applying LoRA adapters...")
    model = FastLanguageModel.get_peft_model(
        model,
        r=LORA_R,
        lora_alpha=LORA_ALPHA,
        target_modules=TARGET_MODULES,
        lora_dropout=LORA_DROPOUT,
        bias="none",
        use_gradient_checkpointing="unsloth",
    )

    print(f"Loading dataset from: {DATASET_PATH}")
    dataset = load_dataset()
    print(f"  {len(dataset)} training examples loaded")

    trainer = SFTTrainer(
        model=model,
        tokenizer=tokenizer,
        train_dataset=dataset,
        dataset_text_field="text",
        max_seq_length=MAX_SEQ_LENGTH,
        args=TrainingArguments(**TRAINING_ARGS),
    )

    print("Starting training...")
    trainer.train()
    print("Training complete!")

    print(f"Saving LoRA adapter to: {OUTPUT_DIR}")
    model.save_pretrained(str(OUTPUT_DIR))
    tokenizer.save_pretrained(str(OUTPUT_DIR))

    print(f"Exporting to GGUF (q4_k_m) at: {GGUF_DIR}")
    model.save_pretrained_gguf(
        str(GGUF_DIR),
        tokenizer,
        quantization_method="q4_k_m",
    )

    print("\nDone! Next steps:")
    print(f"  1. Copy the .gguf file from {GGUF_DIR}/ to your machine")
    print("  2. Create a Modelfile (see training/Modelfile)")
    print("  3. Run: ollama create smorsim-ta -f Modelfile")
    print("  4. Test: ollama run smorsim-ta")


if __name__ == "__main__":
    main()
