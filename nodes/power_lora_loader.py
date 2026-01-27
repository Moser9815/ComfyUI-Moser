"""
Moser Power LoRA Loader
Standalone implementation with dynamic inputs and random strength support.
"""

import random
import re
import folder_paths
from nodes import LoraLoader
from typing import Optional, Tuple, Any, List, Dict
import os

# Type alias for our lora stack
LORA_STACK_TYPE = List[Dict[str, Any]]


# Implement our own FlexibleOptionalInputType (simplified version of rgthree's)
class FlexibleOptionalInputType(dict):
    """
    Allows dynamic inputs - ComfyUI will accept any input we provide at runtime.
    Based on rgthree's implementation but standalone.
    """
    def __init__(self, any_type_str="*"):
        self.any_type_str = any_type_str
        # Add explicit inputs that should always be available
        super().__init__({
            "Style Import": ("STRING", {"forceInput": True}),
        })
    
    def __getitem__(self, key):
        # Return explicit keys if they exist
        if key in dict.keys(self):
            return dict.__getitem__(self, key)
        # Return a tuple with our any type for unknown keys
        return (self.any_type_str,)
    
    def __contains__(self, key):
        # Reject the old style_import key to prevent duplicates
        if key == "style_import":
            return False
        # We accept any other key
        return True


def get_lora_by_filename(filename, log_node=None):
    """
    Find a lora file by name. Returns the full relative path or None.
    Simplified version of rgthree's function.
    """
    if not filename or filename == "None":
        return None
    
    # Check if it exists directly
    lora_path = folder_paths.get_full_path("loras", filename)
    if lora_path and os.path.exists(lora_path):
        return filename
    
    # Try finding it in the loras list
    all_loras = folder_paths.get_filename_list("loras")
    for lora in all_loras:
        if lora == filename or os.path.basename(lora) == filename:
            return lora
    
    return None


def parse_lora_string(lora_string: str) -> List[Dict[str, Any]]:
    """
    Parse a lora string in the format: <lora:filename:weight>, <lora:filename:weight>
    Returns a list of dicts with 'name' and 'weight' keys.
    """
    if not lora_string or not lora_string.strip():
        return []
    
    results = []
    # Match <lora:name:weight> pattern - weight can be int or float
    pattern = r'<lora:([^:>]+):([^>]+)>'
    matches = re.findall(pattern, lora_string)
    
    for name, weight_str in matches:
        try:
            weight = float(weight_str)
            results.append({
                'name': name.strip(),
                'weight': weight
            })
        except ValueError:
            print(f"[parse_lora_string] Invalid weight '{weight_str}' for lora '{name}'")
            continue
    
    return results


class MoserPowerLoraLoader:
    """
    Powerful, flexible node to add multiple loras with optional random strength.
    
    Features:
    - Add unlimited loras via UI button
    - Each lora can have fixed or random strength
    - Right-click on lora for options (toggle, delete, move)
    - Accept lora_string input (e.g., from Moser Styles Full "Image Loras")
    - Outputs LORA_STACK for use with MoserLoraApply
    """
    
    NAME = "Moser Power Lora Loader"
    CATEGORY = "Moser/LoRA"
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {},
            "optional": FlexibleOptionalInputType("*"),
            "hidden": {},
        }
    
    RETURN_TYPES = ("LORA_STACK",)
    RETURN_NAMES = ("Lora Stack",)
    FUNCTION = "build_lora_stack"
    
    def build_lora_stack(self, **kwargs):
        """Build a lora stack from the dynamic inputs provided by the UI and Style Import input."""
        stack = []
        
        # Debug: log what we received
        print(f"[MoserPowerLoraLoader] Received kwargs keys: {list(kwargs.keys())}")
        for k, v in kwargs.items():
            print(f"[MoserPowerLoraLoader]   {k}: {type(v).__name__} = {v if not isinstance(v, dict) else dict(v)}")
        
        # First, parse the Style Import input (e.g., from Moser Styles Full "Image Loras")
        style_import = kwargs.get("Style Import", None)
        if style_import:
            parsed_loras = parse_lora_string(style_import)
            for lora_info in parsed_loras:
                lora_name = lora_info['name']
                weight = lora_info['weight']
                
                # Find the actual lora file
                lora_file = get_lora_by_filename(lora_name, log_node=self.NAME)
                if lora_file is None:
                    print(f"[MoserPowerLoraLoader] Warning: LoRA from string not found: {lora_name}")
                    continue
                
                lora_config = {
                    "name": lora_file,
                    "filename": os.path.basename(lora_file),
                    "strength": round(weight, 3),
                    "source": "lora_string",
                    "random": False,
                }
                stack.append(lora_config)
                print(f"[MoserPowerLoraLoader] Added from string: {lora_config['filename']} at {weight:.3f}")
        
        # Then process UI-added loras
        for key, value in kwargs.items():
            key_upper = key.upper()
            # Look for lora inputs from the UI (format: lora_1, lora_2, etc.)
            if key_upper.startswith('LORA_') and isinstance(value, dict):
                if not value.get('on', True):
                    continue
                
                lora_name = value.get('lora')
                if not lora_name or lora_name == "None":
                    continue
                
                # Get the actual lora filename
                lora_file = get_lora_by_filename(lora_name, log_node=self.NAME)
                if lora_file is None:
                    print(f"[MoserPowerLoraLoader] Warning: LoRA not found: {lora_name}")
                    continue
                
                # Check if random mode is enabled
                use_random = value.get('random', False)
                
                if use_random:
                    # Random mode - use min/max range
                    strength_min = value.get('strengthMin', 0.5)
                    strength_max = value.get('strengthMax', 1.0)
                    actual_min = min(strength_min, strength_max)
                    actual_max = max(strength_min, strength_max)
                    final_strength = random.uniform(actual_min, actual_max)
                else:
                    # Fixed mode - use strength value
                    final_strength = value.get('strength', 1.0)
                
                # Add to stack
                lora_config = {
                    "name": lora_file,
                    "filename": os.path.basename(lora_file),
                    "strength": round(final_strength, 3),
                    "source": "moser_power",
                    "random": use_random,
                }
                
                if use_random:
                    lora_config["strength_min"] = actual_min
                    lora_config["strength_max"] = actual_max
                
                stack.append(lora_config)
                
                mode_str = f"random {actual_min:.2f}-{actual_max:.2f}" if use_random else "fixed"
                print(f"[MoserPowerLoraLoader] Added {lora_config['filename']} at {final_strength:.3f} ({mode_str})")
        
        return (stack,)
    
    @classmethod
    def IS_CHANGED(cls, **kwargs):
        # Check if any lora has random mode enabled
        for key, value in kwargs.items():
            if key.upper().startswith('LORA_') and isinstance(value, dict):
                if value.get('random', False):
                    # Force re-execution for random values
                    return float("nan")
        return None


class MoserLoraCollector:
    """
    Combine multiple lora stacks into one.
    Chainable - can connect multiple collectors together.
    
    This is the hub where all your lora sources meet before applying.
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {},
            "optional": {
                "lora_stack_1": ("LORA_STACK",),
                "lora_stack_2": ("LORA_STACK",),
                "lora_stack_3": ("LORA_STACK",),
                "lora_stack_4": ("LORA_STACK",),
                "lora_stack_5": ("LORA_STACK",),
            },
        }
    
    RETURN_TYPES = ("LORA_STACK",)
    RETURN_NAMES = ("lora_stack",)
    FUNCTION = "collect_loras"
    CATEGORY = "Moser/LoRA"
    
    def collect_loras(
        self,
        lora_stack_1: Optional[LORA_STACK_TYPE] = None,
        lora_stack_2: Optional[LORA_STACK_TYPE] = None,
        lora_stack_3: Optional[LORA_STACK_TYPE] = None,
        lora_stack_4: Optional[LORA_STACK_TYPE] = None,
        lora_stack_5: Optional[LORA_STACK_TYPE] = None,
    ) -> Tuple[LORA_STACK_TYPE]:
        combined = []
        
        for stack in [lora_stack_1, lora_stack_2, lora_stack_3, lora_stack_4, lora_stack_5]:
            if stack:
                combined.extend(stack)
        
        return (combined,)


class MoserLoraApply:
    """
    Apply all LoRAs from a collected stack to the model and clip.
    
    This is where MODEL and CLIP inputs are required.
    Place this node where you need the loras applied.
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": ("MODEL",),
                "clip": ("CLIP",),
            },
            "optional": {
                "lora_stack": ("LORA_STACK",),
            },
        }
    
    RETURN_TYPES = ("MODEL", "CLIP", "STRING")
    RETURN_NAMES = ("model", "clip", "lora_metadata")
    FUNCTION = "apply_loras"
    CATEGORY = "Moser/LoRA"
    
    def apply_loras(
        self, 
        model, 
        clip, 
        lora_stack: Optional[LORA_STACK_TYPE] = None
    ) -> Tuple[Any, Any, str]:
        # If no stack provided, just passthrough
        if not lora_stack:
            return (model, clip, "")
        
        # Track applied loras for metadata
        applied_loras = []
        
        for lora_config in lora_stack:
            lora_name = lora_config["name"]
            strength = lora_config["strength"]
            
            # Skip if strength is 0
            if strength == 0:
                continue
            
            # Get the full lora path
            lora_path = folder_paths.get_full_path("loras", lora_name)
            if lora_path is None:
                print(f"[MoserLoraApply] Warning: LoRA not found: {lora_name}")
                continue
            
            # Apply the lora (same strength for both model and clip)
            model, clip = LoraLoader().load_lora(model, clip, lora_name, strength, strength)
            
            # Track for metadata
            applied_loras.append({
                "name": lora_config["filename"],
                "strength": strength,
            })
            
            source = lora_config.get("source", "unknown")
            print(f"[MoserLoraApply] Applied {lora_config['filename']} at strength {strength:.3f} (from {source})")
        
        # Generate metadata string in format compatible with viewer
        # Format: <lora:filename:strength>, <lora:filename:strength>, ...
        lora_strings = [f"<lora:{l['name']}:{l['strength']:.2f}>" for l in applied_loras]
        lora_metadata = ", ".join(lora_strings)
        
        return (model, clip, lora_metadata)


# Node mappings for ComfyUI
NODE_CLASS_MAPPINGS = {
    "MoserPowerLoraLoader": MoserPowerLoraLoader,
    "MoserLoraCollector": MoserLoraCollector,
    "MoserLoraApply": MoserLoraApply,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "MoserPowerLoraLoader": "Moser Power LoRA Loader",
    "MoserLoraCollector": "Moser LoRA Collector",
    "MoserLoraApply": "Moser LoRA Apply",
}
