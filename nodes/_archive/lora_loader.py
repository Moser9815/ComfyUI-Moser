"""
Moser LoRA Loader - A LoRA loader with manual and random strength modes
"""

import random
import folder_paths
import comfy.utils
import comfy.sd


class MoserLoraLoader:
    """
    LoRA loader with two modes:
    - Manual: Set a specific strength value
    - Random: Generate a random strength between min and max values
    """
    
    def __init__(self):
        self.loaded_lora = None

    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "model": ("MODEL",),
                "clip": ("CLIP",),
                "lora_name": (folder_paths.get_filename_list("loras"),),
                "mode": (["manual", "random"],),
                "strength_model": ("FLOAT", {"default": 1.0, "min": -10.0, "max": 10.0, "step": 0.01}),
                "strength_clip": ("FLOAT", {"default": 1.0, "min": -10.0, "max": 10.0, "step": 0.01}),
                "min_strength": ("FLOAT", {"default": 0.5, "min": -10.0, "max": 10.0, "step": 0.01}),
                "max_strength": ("FLOAT", {"default": 1.0, "min": -10.0, "max": 10.0, "step": 0.01}),
            }
        }

    RETURN_TYPES = ("MODEL", "CLIP", "FLOAT", "FLOAT")
    RETURN_NAMES = ("MODEL", "CLIP", "strength_model_used", "strength_clip_used")
    FUNCTION = "load_lora"
    CATEGORY = "Moser"

    def load_lora(self, model, clip, lora_name, mode, strength_model, strength_clip, min_strength, max_strength):
        # Determine the actual strength values based on mode
        if mode == "random":
            # Ensure min <= max
            actual_min = min(min_strength, max_strength)
            actual_max = max(min_strength, max_strength)
            strength_model_used = random.uniform(actual_min, actual_max)
            strength_clip_used = random.uniform(actual_min, actual_max)
        else:
            # Manual mode - use the specified strengths
            strength_model_used = strength_model
            strength_clip_used = strength_clip

        # If both strengths are 0, just return the original model and clip
        if strength_model_used == 0 and strength_clip_used == 0:
            return (model, clip, strength_model_used, strength_clip_used)

        # Load the LoRA file
        lora_path = folder_paths.get_full_path_or_raise("loras", lora_name)
        lora = None
        
        if self.loaded_lora is not None:
            if self.loaded_lora[0] == lora_path:
                lora = self.loaded_lora[1]
            else:
                self.loaded_lora = None

        if lora is None:
            lora = comfy.utils.load_torch_file(lora_path, safe_load=True)
            self.loaded_lora = (lora_path, lora)

        # Apply the LoRA to model and clip
        model_lora, clip_lora = comfy.sd.load_lora_for_models(model, clip, lora, strength_model_used, strength_clip_used)
        
        return (model_lora, clip_lora, strength_model_used, strength_clip_used)

    @classmethod
    def IS_CHANGED(s, model, clip, lora_name, mode, strength_model, strength_clip, min_strength, max_strength):
        # Always re-execute when in random mode to get new random values
        if mode == "random":
            return float("nan")
        return (lora_name, strength_model, strength_clip)


class MoserLoraLoaderModelOnly:
    """
    LoRA loader (model only) with two modes:
    - Manual: Set a specific strength value
    - Random: Generate a random strength between min and max values
    """
    
    def __init__(self):
        self.loaded_lora = None

    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "model": ("MODEL",),
                "lora_name": (folder_paths.get_filename_list("loras"),),
                "mode": (["manual", "random"],),
                "strength_model": ("FLOAT", {"default": 1.0, "min": -10.0, "max": 10.0, "step": 0.01}),
                "min_strength": ("FLOAT", {"default": 0.5, "min": -10.0, "max": 10.0, "step": 0.01}),
                "max_strength": ("FLOAT", {"default": 1.0, "min": -10.0, "max": 10.0, "step": 0.01}),
            }
        }

    RETURN_TYPES = ("MODEL", "FLOAT")
    RETURN_NAMES = ("MODEL", "strength_used")
    FUNCTION = "load_lora"
    CATEGORY = "Moser"

    def load_lora(self, model, lora_name, mode, strength_model, min_strength, max_strength):
        # Determine the actual strength value based on mode
        if mode == "random":
            # Ensure min <= max
            actual_min = min(min_strength, max_strength)
            actual_max = max(min_strength, max_strength)
            strength_used = random.uniform(actual_min, actual_max)
        else:
            # Manual mode - use the specified strength
            strength_used = strength_model

        # If strength is 0, just return the original model
        if strength_used == 0:
            return (model, strength_used)

        # Load the LoRA file
        lora_path = folder_paths.get_full_path_or_raise("loras", lora_name)
        lora = None
        
        if self.loaded_lora is not None:
            if self.loaded_lora[0] == lora_path:
                lora = self.loaded_lora[1]
            else:
                self.loaded_lora = None

        if lora is None:
            lora = comfy.utils.load_torch_file(lora_path, safe_load=True)
            self.loaded_lora = (lora_path, lora)

        # Apply the LoRA to model only
        model_lora, _ = comfy.sd.load_lora_for_models(model, None, lora, strength_used, 0)
        
        return (model_lora, strength_used)

    @classmethod
    def IS_CHANGED(s, model, lora_name, mode, strength_model, min_strength, max_strength):
        # Always re-execute when in random mode to get new random values
        if mode == "random":
            return float("nan")
        return (lora_name, strength_model)


NODE_CLASS_MAPPINGS = {
    "MoserLoraLoader": MoserLoraLoader,
    "MoserLoraLoaderModelOnly": MoserLoraLoaderModelOnly,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "MoserLoraLoader": "Moser LoRA Loader",
    "MoserLoraLoaderModelOnly": "Moser LoRA Loader (Model Only)",
}
