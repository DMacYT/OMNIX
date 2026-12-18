# OMNIX model training

This folder defines the first dataset workflow. It does **not** contain a trained model or claim that OMNIX is already an independent foundation model.

## What we are building first

The realistic first milestone is an OMNIX fine-tune: start from an open-weight model, check its license, then train it on a curated dataset that teaches the response style and task behavior we want. The result remains a derivative of that base model.

Training a foundation model from random initialization would require a very large corpus, distributed GPU compute, and a long research cycle. It is not the first milestone for this project.

## Dataset format

Use UTF-8 JSONL: one JSON object per line. Each record contains a `messages` array with role/content pairs:

```json
{"messages":[{"role":"user","content":"Explain what a variable is in programming."},{"role":"assistant","content":"A variable is a named place to store a value that a program can use or change."}]}
```

See `dataset.example.jsonl` for small illustrative examples. They are format examples, not enough data to train a useful model.

Allowed roles: `system`, `user`, and `assistant`. Each record must include at least one user message and one assistant answer. Keep answers accurate, original, and useful. Remove duplicates, low-quality examples, copyrighted material without permission, and private information.

## Validate a dataset

From the repository root:

```powershell
py training/validate_dataset.py path/to/omnix_dataset.jsonl
```

The validator checks JSON syntax, message structure, roles, empty content, and duplicate records. It does not judge factual quality or licensing.

## Training workflow

1. Decide the intended model capabilities and evaluation criteria.
2. Choose a base model whose license permits the intended fine-tuning and distribution.
3. Curate examples for coding, learning support, explanations, writing, and general assistant behavior.
4. Split examples into training and held-out evaluation sets. Never evaluate only on examples used for training.
5. Fine-tune with a suitable method such as LoRA/QLoRA, after checking the base model's hardware requirements.
6. Evaluate correctness, instruction following, refusal behavior, hallucinations, and regressions.
7. Export/convert only in formats supported by the selected runtime, while respecting the base model license.
8. Version the dataset, training configuration, base model, and resulting OMNIX release.

Do not assume the desktop with 16 GB system RAM can fine-tune every model. GPU VRAM, quantization support, sequence length, and training framework compatibility determine what is practical. Start with a small model and a small experiment.

## Dataset governance

- Keep a record of each dataset source and its license/permission.
- Do not scrape private conversations or include personal data without explicit permission.
- Keep a separate evaluation set.
- Review generated/synthetic examples manually before adding them.
- Record dataset version and changes alongside each model release.


## Merge, deduplicate and split datasets

After reviewing several source JSONL files, combine them into reproducible training and evaluation sets:

```powershell
py training/build_dataset.py training/my_examples.jsonl training/extra_examples.jsonl --output-dir training/output --eval-ratio 0.1 --seed 42
```

The script validates each record's message structure, removes exact duplicate records, shuffles with a fixed seed, and writes `train.jsonl` and `eval.jsonl`. It does not assess factual accuracy, safety, copyright, or example quality. Review all records manually. The output folder is intended to remain local and should not be committed if it contains private or unlicensed data.
