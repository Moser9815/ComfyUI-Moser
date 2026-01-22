"""
Moser LoRA Stack System
A flexible system for managing loras from multiple sources:
1. MoserLoraRandom - Define lora with random strength (like current MoserLoraLoader but no apply)
2. MoserLoraFromRgthree - Extract loras from rgthree Power Lora Loader
3. MoserLoraCollector - Combine multiple lora sources (chainable)
4. MoserLoraApply - Apply all collected loras to model/clip

This allows mixing rgthree UI with random strength loras.
"""

import os
import random
import folder_paths
from nodes import LoraLoader
from typing import List, Dict, Any, Optional, Tuple

# Type alias for our lora stack (list of lora configs)
LORA_STACK_TYPE = List[Dict[str, Any]]


def get_lora_list():
    """Get list of available loras with None option."""
    return ['None'] + folder_paths.get_filename_list("loras")


class MoserLoraRandom:
    """
    Define a LoRA with random strength range.
    Does NOT apply the lora - outputs to collector for later application.
    
    This allows you to use random strengths alongside rgthree Power Lora Loader.
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "lora": (get_lora_list(),),
                "strength_min": ("FLOAT", {
                    "default": 0.5, 
                    "min": -10.0, 
                    "max": 10.0, 
                    "step": 0.01,
                }),
                "strength_max": ("FLOAT", {
                    "default": 1.0, 
                    "min": -10.0, 
                    "max": 10.0, 
                    "step": 0.01,
                }),
            },
        }
    
    RETURN_TYPES = ("LORA_STACK",)
    RETURN_NAMES = ("lora_stack",)
    FUNCTION = "create_random_lora"
    CATEGORY = "Moser/LoRA"
    
    def create_random_lora(
        self, 
        lora: str, 
        strength_min: float,
        strength_max: float,
    ) -> Tuple[LORA_STACK_TYPE]:
        # Skip if no lora selected
        if lora == "None":
            return ([],)
        
        # Calculate random strength
        actual_min = min(strength_min, strength_max)
        actual_max = max(strength_min, strength_max)
        final_strength = random.uniform(actual_min, actual_max)
        
        # Create lora config
        lora_config = {
            "name": lora,
            "filename": os.path.basename(lora),
            "strength": round(final_strength, 3),
            "source": "moser_random",
        }
        
        return ([lora_config],)
    
    @classmethod
    def IS_CHANGED(cls, lora, strength_min, strength_max):
        # Always re-execute to get new random values
        return float("nan")


class MoserLoraFromRgthree:
    """
    Extract lora information from rgthree Power Lora Loader.
    
    Connect this AFTER rgthree's MODEL/CLIP outputs.
    It reads the workflow to find what loras rgthree applied.
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": ("MODEL",),
                "clip": ("CLIP",),
            },
            "hidden": {
                "prompt": "PROMPT",
                "extra_pnginfo": "EXTRA_PNGINFO",
            },
        }
    
    RETURN_TYPES = ("MODEL", "CLIP", "LORA_STACK")
    RETURN_NAMES = ("model", "clip", "lora_stack")
    FUNCTION = "extract_loras"
    CATEGORY = "Moser/LoRA"
    
    def extract_loras(
        self, 
        model, 
        clip,
        prompt=None,
        extra_pnginfo=None
    ) -> Tuple[Any, Any, LORA_STACK_TYPE]:
        stack = []
        
        # Try to extract loras from the workflow
        if prompt:
            # Look for rgthree Power Lora Loader nodes in the prompt
            for node_id, node_data in prompt.items():
                if node_data.get("class_type") == "Power Lora Loader (rgthree)":
                    inputs = node_data.get("inputs", {})
                    
                    # Extract lora inputs (they're named lora_1, lora_2, etc.)
                    for key, value in inputs.items():
                        if key.startswith("lora_") and isinstance(value, dict):
                            if value.get("on") and value.get("lora"):
                                lora_name = value["lora"]
                                strength = value.get("strength", 1.0)
                                
                                lora_config = {
                                    "name": lora_name,
                                    "filename": os.path.basename(lora_name),
                                    "strength": strength,
                                    "source": "rgthree",
                                }
                                stack.append(lora_config)
        
        # Passthrough model and clip, output extracted loras
        return (model, clip, stack)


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
    "MoserLoraRandom": MoserLoraRandom,
    "MoserLoraFromRgthree": MoserLoraFromRgthree,
    "MoserLoraCollector": MoserLoraCollector,
    "MoserLoraApply": MoserLoraApply,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "MoserLoraRandom": "Moser LoRA Random",
    "MoserLoraFromRgthree": "Moser LoRA from rgthree",
    "MoserLoraCollector": "Moser LoRA Collector",
    "MoserLoraApply": "Moser LoRA Apply",
}
