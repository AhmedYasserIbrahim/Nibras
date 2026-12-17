"""Turning predicted motor-imagery actions into text.

Stage 1 maps each predicted action to one of eight letters (E, T, A, O, I,
N, S, R). Stage 2 passes the resulting letter sequence to a small local
language model, which returns the most likely intended English word. The
model handles missing letters and letters outside the eight-letter set
(for example "NITE" -> "NIGHT").
"""

from __future__ import annotations

import re
from typing import Iterable

from .config import ACTION_TO_LETTER

LETTERS = "".join(ACTION_TO_LETTER.values())

SYSTEM_PROMPT = (
    "You are a spelling correction and word completion assistant. "
    f"The user is typing words using only 8 letters: {', '.join(LETTERS)}. "
    "Some letters in the target word may be missing or substituted with the "
    "nearest available letter. Return ONLY the single most likely intended "
    "English word. Do not explain. Return one word only."
)

FEW_SHOT = [
    ("RANI", "RAIN"),
    ("TRAI", "TRAIN"),
    ("STARE", "STARE"),
    ("OTION", "MOTION"),
    ("NITE", "NIGHT"),
    ("EATIN", "EATING"),
]


def actions_to_letters(actions: Iterable[str]) -> str:
    """Map a sequence of predicted actions to a letter string."""
    return "".join(ACTION_TO_LETTER[a] for a in actions)


class WordCompleter:
    """Few-shot word completion with a small instruction-tuned model on CPU.

    The default is Qwen2-0.5B-Instruct (about 1 GB). The model is downloaded
    from Hugging Face on first use.
    """

    def __init__(self, model_name: str = "Qwen/Qwen2-0.5B-Instruct",
                 max_new_tokens: int = 10):
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModelForCausalLM.from_pretrained(model_name, device_map="cpu")
        self.model.eval()
        self.max_new_tokens = max_new_tokens

    def _messages(self, letters: str):
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        for given, word in FEW_SHOT:
            messages += [{"role": "user", "content": given},
                         {"role": "assistant", "content": word}]
        messages.append({"role": "user", "content": letters.upper()})
        return messages

    def complete(self, letters: str) -> str:
        import torch

        text = self.tokenizer.apply_chat_template(
            self._messages(letters), tokenize=False, add_generation_prompt=True)
        inputs = self.tokenizer([text], return_tensors="pt")
        with torch.no_grad():
            out = self.model.generate(
                **inputs, max_new_tokens=self.max_new_tokens, do_sample=False,
                pad_token_id=self.tokenizer.eos_token_id)
        generated = out[0][inputs.input_ids.shape[-1]:]
        reply = self.tokenizer.decode(generated, skip_special_tokens=True).strip()
        return re.split(r"[\s.,;!?]", reply)[0].upper()
