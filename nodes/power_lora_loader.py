"""
Moser Power LoRA Loader
Standalone implementation with dynamic inputs and random strength support.
"""

import random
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
        super().__init__()
    
    def __getitem__(self, key):
        # Return a tuple with our any type for unknown keys
        return (self.any_type_str,)
    
    def __contains__(self, key):
        # We accept any key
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


class MoserPowerLoraLoader:
    """
    Powerful, flexible node to add multiple loras with optional random strength.
    
    Features:
    - Add unlimited loras via UI button
    - Each lora can have fixed or random strength
    - Right-click on lora for options (toggle, delete, move)
    - Outputs LORA_STACK for use with MoserLoraApply
    """
    
    NAME = "Moser Power Lora Loader"
    CATEGORY = "Moser/LoRA"
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {},
            "optional": FlexibleOptionalInputType(),
            "hidden": {},
        }
    
    RETURN_TYPES = ("LORA_STACK",)
    RETURN_NAMES = ("Lora Stack",)
    FUNCTION = "build_lora_stack"
    
    def build_lora_stack(self, **kwargs):
        """Build a lora stack from the dynamic inputs provided by the UI."""
        stack = []
        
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
