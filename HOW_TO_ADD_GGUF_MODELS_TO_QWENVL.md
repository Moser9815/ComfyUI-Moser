# How to Add Custom GGUF Models to ComfyUI-QwenVL

Last applied: 2026-02-11

## The Problem

The ComfyUI-QwenVL node does NOT scan the filesystem for .gguf files.
It uses a **static JSON config** to define every model it shows in its dropdown.
If you download a new GGUF model and just drop it in the models folder, the node will not see it.

## What to Edit

**Config file:**
```
C:\Users\rober\Documents\ComfyUI\ComfyUI\custom_nodes\ComfyUI-QwenVL\gguf_models.json
```

This file has three top-level keys:
- `"base_dir"` -- relative path from ComfyUI's `models/` directory (default: `"llm/GGUF"`)
- `"Qwen_model"` -- text-only LLM models (no vision)
- `"qwenVL_model"` -- vision-language models (these have an `mmproj_file`)

## How to Add a New Vision Model

Add a new entry inside the `"qwenVL_model"` object. Here is the exact block that was
added for Qwen2.5-VL-7B-Abliterated-Caption-it as a reference:

```json
"Qwen2.5-VL-7B-Abliterated-Caption-it-GGUF": {
  "author": "mradermacher",
  "repo_name": "Qwen2.5-VL-7B-Abliterated-Caption-it-GGUF",
  "repo_id": "mradermacher/Qwen2.5-VL-7B-Abliterated-Caption-it-GGUF",
  "mmproj_file": "Qwen2.5-VL-7B-Abliterated-Caption-it.mmproj-Q8_0.gguf",
  "model_files": [
    "Qwen2.5-VL-7B-Abliterated-Caption-it.Q4_K_M.gguf"
  ],
  "defaults": {
    "context_length": 8192,
    "image_max_tokens": 4096,
    "n_batch": 512,
    "gpu_layers": -1,
    "top_k": 0,
    "pool_size": 4194304
  }
}
```

### Field reference

| Field | What it does |
|---|---|
| `author` | Subfolder name under the base GGUF directory (e.g. `mradermacher`, `Qwen`) |
| `repo_name` | Subfolder name under the author folder |
| `repo_id` | HuggingFace repo ID -- used for auto-download if files aren't found locally |
| `mmproj_file` | Filename of the multimodal projector file (required for vision models) |
| `model_files` | Array of GGUF model filenames -- each one becomes a selectable option in the node |
| `defaults` | Default parameter values for the node UI |

## Where to Place the Actual Files

The node expects files at this path:
```
{ComfyUI}/models/{base_dir}/{author}/{repo_name}/{filename}
```

For the example above, that means:
```
C:\Users\rober\Documents\ComfyUI\ComfyUI\models\LLM\GGUF\mradermacher\Qwen2.5-VL-7B-Abliterated-Caption-it-GGUF\
    Qwen2.5-VL-7B-Abliterated-Caption-it.Q4_K_M.gguf
    Qwen2.5-VL-7B-Abliterated-Caption-it.mmproj-Q8_0.gguf
```

Both the model file and the mmproj file go in the same folder.

## Generic Steps for Any New Model

1. Find the model's HuggingFace repo (e.g. `mradermacher/SomeModel-GGUF`)
2. Note the author name, repo name, model filename(s), and mmproj filename
3. Open `gguf_models.json` in the ComfyUI-QwenVL custom node folder
4. Add a new entry in `"qwenVL_model"` (for vision models) or `"Qwen_model"` (for text-only) using the template above
5. Create the folder: `models/LLM/GGUF/{author}/{repo_name}/`
6. Place the .gguf files (model + mmproj) in that folder
7. Restart ComfyUI

## After a QwenVL Update Overwrites gguf_models.json

If an update to ComfyUI-QwenVL resets `gguf_models.json`, just re-add the JSON block
from above into the `"qwenVL_model"` section. The files on disk don't need to move.
