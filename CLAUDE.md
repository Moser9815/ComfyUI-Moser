# ComfyUI-Moser

Custom node pack for ComfyUI by Robert Moser.

## Structure

```
__init__.py          # Node registration — aggregates all NODE_CLASS_MAPPINGS
nodes/               # Python node implementations (one file per node or group)
js/                  # Frontend JS (widget customization via app.registerExtension)
data/                # Static data files (styles JSON)
video_formats/       # Video encoding format configs
nodes/_archive/      # Archived/unused nodes
```

## Patterns I Must Follow

**Pattern**: Node class structure
**Do**: Use `@classmethod INPUT_TYPES(cls)`, tuple for `RETURN_TYPES`, string for `FUNCTION`, `CATEGORY = "Moser"` or `"Moser/subcategory"`
**Don't**: Use instance method for INPUT_TYPES, forget CATEGORY, use a method name that doesn't match FUNCTION string
**Why**: ComfyUI silently fails to register the node — no error, it just won't appear

**Pattern**: Node registration
**Do**: Export `NODE_CLASS_MAPPINGS` and `NODE_DISPLAY_NAME_MAPPINGS` dicts in every node file, then import and spread into `__init__.py`
**Don't**: Register nodes anywhere else, or forget to add to both dicts in `__init__.py`
**Why**: Missing from either dict = node won't load or will show internal class name

**Pattern**: Return values
**Do**: Always return a tuple, even for single values: `return (result,)`
**Don't**: Return bare values: `return result`
**Why**: ComfyUI unpacks return as tuple matching RETURN_TYPES — bare value causes cryptic errors

**Pattern**: Logging
**Do**: Print with class prefix: `print("[MoserMaskGate] message")`
**Don't**: Use bare `print()` or generic logger without node identification
**Why**: ComfyUI console is shared across all nodes — unprefixed messages are undiagnosable

**Pattern**: Image tensors
**Do**: Expect IMAGE type as torch tensor shape `(B, H, W, C)` with values 0-1 float
**Don't**: Assume numpy array, assume shape `(B, C, H, W)`, assume 0-255 range
**Why**: ComfyUI uses BHWC format unlike PyTorch convention — wrong shape = garbled images

**Pattern**: Optional inputs
**Do**: Put optional inputs in `"optional": {}` dict, default to `None` in function signature
**Don't**: Put optional inputs in `"required": {}` with a default — ComfyUI will still require them
**Why**: ComfyUI enforces required inputs at the UI level, ignoring Python defaults

**Pattern**: JS frontend extensions
**Do**: Use `app.registerExtension({ name: "Moser.NodeName", ... })` pattern
**Don't**: Modify ComfyUI core JS files
**Why**: Core modifications break on updates. Extensions load via WEB_DIRECTORY

**Pattern**: Model/file paths
**Do**: Use `import folder_paths` and its methods for resolving model directories
**Don't**: Hardcode paths or use `os.path` relative to the node file for model locations
**Why**: ComfyUI manages model directories centrally, users may have custom paths

## Adding a New Node

1. Create `nodes/my_node.py` with class, `NODE_CLASS_MAPPINGS`, `NODE_DISPLAY_NAME_MAPPINGS`
2. Add import to `__init__.py`: `from .nodes import my_node`
3. Add to both `NODE_CLASS_MAPPINGS` and `NODE_DISPLAY_NAME_MAPPINGS` spreads in `__init__.py`
4. If JS needed, add to `js/` — auto-loaded via `WEB_DIRECTORY = "./js"`

## Common Mistakes to Avoid

- `INPUT_TYPES` must be a `@classmethod`, not a regular method or staticmethod
- Custom type strings (like `"MOSER_STYLES_PIPE"`) must match exactly between producer and consumer nodes
- `"hidden"` inputs (like `"prompt": "PROMPT"`) use string values, not tuples
- The `OUTPUT_NODE = True` flag is required for terminal nodes (save, display) or they won't execute
- ComfyUI caches node outputs — if your node has side effects, set `OUTPUT_NODE = True`
- Never modify files outside this custom_nodes pack — ComfyUI core is not ours

## Commands

- ComfyUI root: `C:\Users\rober\Documents\ComfyUI\ComfyUI`
- Test imports: `cd ComfyUI && python -c "import custom_nodes.ComfyUI-Moser"`

## When I Make a Mistake

If the user corrects me on something project-specific:
1. Reflect: what did I do wrong and why?
2. Abstract: what's the general pattern, not just this instance?
3. Update: add a Do/Don't/Why entry to "Patterns I Must Follow" above
4. Save: update memory files if this is a recurring pattern

If unsure about a pattern, READ the existing code first — don't guess.
