"""
Moser Power LoRA Loader - Simplified Version
Multiple lora inputs with random strength support.
No rgthree dependency required.
"""

import os
import random
import folder_paths
from nodes import LoraLoader
from typing import List, Dict, Any, Optional, Tuple

# Type alias
LORA_STACK_TYPE = List[Dict[str, Any]]


def get_lora_list():
    """Get list of available loras with None option."""
    return ['None'] + folder_paths.get_filename_list("loras")


class MoserPowerLoraSimple:
    """
    Multiple LoRA loader with random strength support.
    Add up to 10 loras, each with optional random strength.
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        lora_list = get_lora_list()
        
        inputs = {"required": {}, "optional": {}}
        
        # Add 10 lora slots
        for i in range(1, 11):
            inputs["optional"][f"lora_{i}"] = (lora_list,)
            inputs["optional"][f"strength_{i}"] = ("FLOAT", {
                "default": 1.0, "min": -10.0, "max": 10.0, "step": 0.01
            })
            inputs["optional"][f"mode_{i}"] = (["fixed", "random"],)
            inputs["optional"][f"min_{i}"] = ("FLOAT", {
                "default": 0.5, "min": -10.0, "max": 10.0, "step": 0.01
            })
            inputs["optional"][f"max_{i}"] = ("FLOAT", {
                "default": 1.0, "min": -10.0, "max": 10.0, "step": 0.01
            })
        
        return inputs
    
    RETURN_TYPES = ("LORA_STACK",)
    RETURN_NAMES = ("lora_stack",)
    FUNCTION = "build_stack"
    CATEGORY = "Moser/LoRA"
    
    def build_stack(self, **kwargs):
        stack = []
        
        for i in range(1, 11):
            lora = kwargs.get(f"lora_{i}", "None")
            if lora == "None" or not lora:
                continue
            
            strength = kwargs.get(f"strength_{i}", 1.0)
            mode = kwargs.get(f"mode_{i}", "fixed")
            strength_min = kwargs.get(f"min_{i}", 0.5)
            strength_max = kwargs.get(f"max_{i}", 1.0)
            
            # Calculate final strength
            if mode == "random":
                actual_min = min(strength_min, strength_max)
                actual_max = max(strength_min, strength_max)
                final_strength = random.uniform(actual_min, actual_max)
            else:
                final_strength = strength
            
            # Add to stack
            lora_config = {
                "name": lora,
                "filename": os.path.basename(lora),
                "strength": round(final_strength, 3),
                "source": "moser_power_simple",
            }
            
            stack.append(lora_config)
            
            mode_str = f"random {strength_min:.2f}-{strength_max:.2f}" if mode == "random" else "fixed"
            print(f"[MoserPowerLoraSimple] Slot {i}: {lora_config['filename']} at {final_strength:.3f} ({mode_str})")
        
        return (stack,)
    
    @classmethod
    def IS_CHANGED(cls, **kwargs):
        # Check if any lora uses random mode
        for i in range(1, 11):
            mode = kwargs.get(f"mode_{i}", "fixed")
            lora = kwargs.get(f"lora_{i}", "None")
            if mode == "random" and lora != "None":
                return float("nan")
        return None


# Keep the other nodes from lora_stack.py
class MoserLoraCollector:
    """Combine multiple lora stacks."""
    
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
    
    def collect_loras(self, **kwargs):
        combined = []
        for key, stack in kwargs.items():
            if stack:
                combined.extend(stack)
        return (combined,)


class MoserLoraApply:
    """Apply all LoRAs from stack to model/clip."""
    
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
    
    def apply_loras(self, model, clip, lora_stack=None):
        if not lora_stack:
            return (model, clip, "")
        
        applied_loras = []
        
        for lora_config in lora_stack:
            lora_name = lora_config["name"]
            strength = lora_config["strength"]
            
            if strength == 0:
                continue
            
            lora_path = folder_paths.get_full_path("loras", lora_name)
            if lora_path is None:
                print(f"[MoserLoraApply] Warning: LoRA not found: {lora_name}")
                continue
            
            model, clip = LoraLoader().load_lora(model, clip, lora_name, strength, strength)
            
            applied_loras.append({
                "name": lora_config["filename"],
                "strength": strength,
            })
            
            source = lora_config.get("source", "unknown")
            print(f"[MoserLoraApply] Applied {lora_config['filename']} at {strength:.3f} (from {source})")
        
        lora_strings = [f"<lora:{l['name']}:{l['strength']:.2f}>" for l in applied_loras]
        lora_metadata = ", ".join(lora_strings)
        
        return (model, clip, lora_metadata)


NODE_CLASS_MAPPINGS = {
    "MoserPowerLoraSimple": MoserPowerLoraSimple,
    "MoserLoraCollectorSimple": MoserLoraCollector,
    "MoserLoraApplySimple": MoserLoraApply,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "MoserPowerLoraSimple": "Moser Power LoRA (Simple)",
    "MoserLoraCollectorSimple": "Moser LoRA Collector",
    "MoserLoraApplySimple": "Moser LoRA Apply",
}
