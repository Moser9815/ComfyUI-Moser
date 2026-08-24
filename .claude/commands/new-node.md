---
description: Create a new ComfyUI custom node in the Moser pack
---

Create a new ComfyUI custom node called "$ARGUMENTS".

1. Create `nodes/$ARGUMENTS.py` with the standard node class pattern (INPUT_TYPES, RETURN_TYPES, FUNCTION, CATEGORY="Moser", NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS)
2. Add the import and mapping entries to `__init__.py`
3. Ask me what inputs/outputs the node should have before writing the implementation
