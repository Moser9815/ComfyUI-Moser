# Moser LoRA Stack System

A flexible system for managing LoRAs with support for random strengths and multiple sources.

## Nodes

### 1. Moser Power LoRA Loader
**UI-based lora management with random strength support**

- Click "➕ Add Lora" to add loras
- Each lora shows: `[Toggle] LoRA Name [Strength]`
- Right-click on any lora for options:
  - Toggle On/Off
  - Switch between Fixed/Random strength
  - Move Up/Down
  - Remove

**Random Mode:**
- Right-click → "Random Strength"
- Click the strength value to set min/max range
- Shows as `🎲 0.50-1.00` 
- Generates new random value each execution

**Output:** `LORA_STACK` (not MODEL/CLIP)

---

### 2. Moser LoRA Collector
**Combine multiple lora sources**

- Has 5 inputs for different LORA_STACK sources
- Combines them all into one stack
- Chainable - output can connect to another collector

**Use case:** Mix Power Lora Loader + individual random loras

---

### 3. Moser LoRA Apply
**Apply collected loras to MODEL/CLIP**

- Takes: MODEL, CLIP, LORA_STACK
- Applies all loras from the stack
- Outputs: MODEL, CLIP, lora_metadata (string)

**The lora_metadata output** is formatted for your Save Image node:
```
<lora:character.safetensors:0.85>, <lora:style.safetensors:1.00>
```

---

## Usage Examples

### Simple: Just Moser Power Lora
```
[Checkpoint Loader] → MODEL/CLIP
                         ↓
[Moser Power LoRA Loader] → LORA_STACK
                               ↓
[Moser LoRA Apply] ← MODEL/CLIP
       ↓
MODEL/CLIP + metadata → [KSampler]
```

### Advanced: Multiple Routes
```
[Checkpoint] → MODEL/CLIP
                  ↓
[Moser Power LoRA] → LORA_STACK ─┬→ [Apply] ← MODEL/CLIP → Sampler 1
                                 │
                                 └→ [Apply] ← MODEL/CLIP → Sampler 2
```

### Complex: Mix Sources
```
[Moser Power LoRA] → STACK ─┐
                            ├→ [Collector] → [Apply] → MODEL/CLIP
[Moser LoRA Random] → STACK ─┘
```

---

## Key Features

✅ **Random strength per lora** - Each lora can have its own min/max range  
✅ **Reusable stacks** - Define once, apply to multiple routes  
✅ **Metadata output** - Automatic format for Viewer app  
✅ **rgthree UI** - Familiar interface with Add button and right-click  
✅ **No double-application** - Loras only applied at the Apply node  

---

## Notes

- **Requires rgthree-comfy** to be installed
- Restart ComfyUI after installation
- Nodes appear under **Moser/LoRA** category
