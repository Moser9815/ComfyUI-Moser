"""
Lora String Loader - Load multiple LoRAs from a formatted string.

This node takes a string of LoRAs in the format:
    <lora:filename.safetensors:weight>, <lora:another.safetensors:weight>, ...

And applies them sequentially to the model and clip.

This is designed to work with the MoserStylesFull node's Image Loras and Motion Loras outputs.
"""

import re
import folder_paths
import comfy.utils
import comfy.sd


class LoraStringLoader:
    """
    Load multiple LoRAs from a formatted string.
    
    Input format: <lora:filename.safetensors:weight>, <lora:another.safetensors:weight>
    
    Each LoRA is applied sequentially with its specified weight.
    """
    
    def __init__(self):
        self.loaded_loras = {}  # Cache loaded loras: {path: lora_data}

    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "model": ("MODEL", {"tooltip": "The diffusion model to apply LoRAs to."}),
                "clip": ("CLIP", {"tooltip": "The CLIP model to apply LoRAs to."}),
                "lora_string": ("STRING", {
                    "default": "", 
                    "multiline": False,
                    "tooltip": "LoRA string in format: <lora:file.safetensors:weight>, ..."
                }),
            },
            "optional": {
                "strength_multiplier": ("FLOAT", {
                    "default": 1.0, 
                    "min": 0.0, 
                    "max": 10.0, 
                    "step": 0.05,
                    "tooltip": "Multiply all LoRA weights by this value"
                }),
            }
        }

    RETURN_TYPES = ("MODEL", "CLIP")
    RETURN_NAMES = ("model", "clip")
    OUTPUT_TOOLTIPS = ("The model with LoRAs applied.", "The CLIP with LoRAs applied.")
    FUNCTION = "load_loras"
    CATEGORY = "Moser"
    DESCRIPTION = "Load multiple LoRAs from a formatted string like <lora:file.safetensors:1.0>"

    def parse_lora_string(self, lora_string: str) -> list:
        """
        Parse a lora string and return a list of (filename, weight) tuples.
        
        Handles formats:
        - <lora:filename.safetensors:1.0>
        - <lora:filename:0.8>
        - Multiple loras separated by commas
        """
        if not lora_string or not lora_string.strip():
            return []
        
        loras = []
        
        # Pattern to match <lora:name:weight> format
        pattern = r'<lora:([^:>]+):([^>]+)>'
        matches = re.findall(pattern, lora_string)
        
        for filename, weight_str in matches:
            try:
                weight = float(weight_str)
                loras.append((filename.strip(), weight))
            except ValueError:
                print(f"[LoraStringLoader] Invalid weight '{weight_str}' for lora '{filename}', skipping")
                continue
        
        return loras

    def find_lora_path(self, lora_name: str) -> str | None:
        """
        Find the full path to a lora file.
        
        Searches in the standard loras folder and handles various naming conventions.
        """
        # Get all available loras
        available_loras = folder_paths.get_filename_list("loras")
        
        # Normalize the search name (handle both forward and back slashes)
        lora_name_normalized = lora_name.replace('/', '\\').replace('\\', '/')
        lora_name_backslash = lora_name.replace('/', '\\')
        
        # Try exact match first (with both slash directions)
        if lora_name in available_loras:
            return folder_paths.get_full_path("loras", lora_name)
        if lora_name_backslash in available_loras:
            return folder_paths.get_full_path("loras", lora_name_backslash)
        
        # Try with .safetensors extension
        if not lora_name.endswith('.safetensors'):
            name_with_ext = f"{lora_name}.safetensors"
            name_with_ext_backslash = f"{lora_name_backslash}.safetensors"
            if name_with_ext in available_loras:
                return folder_paths.get_full_path("loras", name_with_ext)
            if name_with_ext_backslash in available_loras:
                return folder_paths.get_full_path("loras", name_with_ext_backslash)
        
        # Normalize for case-insensitive comparison (convert all to forward slashes for matching)
        def normalize(s):
            return s.lower().replace('\\', '/')
        
        lora_lower = normalize(lora_name)
        
        # Try case-insensitive match with normalized paths
        for available in available_loras:
            if normalize(available) == lora_lower:
                return folder_paths.get_full_path("loras", available)
        
        # Try partial match on just the filename (ignore directory differences)
        # Extract just the filename from the search term
        search_filename = lora_lower.split('/')[-1]
        
        for available in available_loras:
            available_normalized = normalize(available)
            # Try full path match
            if lora_lower in available_normalized:
                print(f"[LoraStringLoader] Partial match: '{lora_name}' -> '{available}'")
                return folder_paths.get_full_path("loras", available)
            # Try filename-only match
            available_filename = available_normalized.split('/')[-1]
            if search_filename == available_filename:
                print(f"[LoraStringLoader] Filename match: '{lora_name}' -> '{available}'")
                return folder_paths.get_full_path("loras", available)
        
        return None

    def load_single_lora(self, lora_path: str):
        """Load a single lora file with caching."""
        if lora_path in self.loaded_loras:
            return self.loaded_loras[lora_path]
        
        lora = comfy.utils.load_torch_file(lora_path, safe_load=True)
        self.loaded_loras[lora_path] = lora
        return lora

    def load_loras(self, model, clip, lora_string: str, strength_multiplier: float = 1.0):
        """
        Parse the lora string and apply all loras to the model and clip.
        """
        # Parse the lora string
        loras = self.parse_lora_string(lora_string)
        
        if not loras:
            print("[LoraStringLoader] No loras to apply")
            return (model, clip)
        
        print(f"[LoraStringLoader] Applying {len(loras)} lora(s)...")
        
        current_model = model
        current_clip = clip
        
        for lora_name, weight in loras:
            # Apply strength multiplier
            effective_weight = weight * strength_multiplier
            
            if effective_weight == 0:
                print(f"[LoraStringLoader] Skipping '{lora_name}' (weight is 0)")
                continue
            
            # Find the lora file
            lora_path = self.find_lora_path(lora_name)
            
            if lora_path is None:
                print(f"[LoraStringLoader] WARNING: Could not find lora '{lora_name}', skipping")
                continue
            
            try:
                # Load the lora
                lora = self.load_single_lora(lora_path)
                
                # Apply to model and clip
                current_model, current_clip = comfy.sd.load_lora_for_models(
                    current_model, 
                    current_clip, 
                    lora, 
                    effective_weight,  # strength_model
                    effective_weight   # strength_clip
                )
                
                print(f"[LoraStringLoader] Applied '{lora_name}' with weight {effective_weight:.2f}")
                
            except Exception as e:
                print(f"[LoraStringLoader] ERROR loading '{lora_name}': {e}")
                continue
        
        return (current_model, current_clip)


class LoraStringLoaderModelOnly:
    """
    Load multiple LoRAs from a formatted string (model only, no CLIP).
    
    Useful for models that don't use CLIP or when you only want to affect the model.
    """
    
    def __init__(self):
        self.loader = LoraStringLoader()

    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "model": ("MODEL", {"tooltip": "The diffusion model to apply LoRAs to."}),
                "lora_string": ("STRING", {
                    "default": "", 
                    "multiline": False,
                    "tooltip": "LoRA string in format: <lora:file.safetensors:weight>, ..."
                }),
            },
            "optional": {
                "strength_multiplier": ("FLOAT", {
                    "default": 1.0, 
                    "min": 0.0, 
                    "max": 10.0, 
                    "step": 0.05,
                    "tooltip": "Multiply all LoRA weights by this value"
                }),
            }
        }

    RETURN_TYPES = ("MODEL",)
    RETURN_NAMES = ("model",)
    OUTPUT_TOOLTIPS = ("The model with LoRAs applied.",)
    FUNCTION = "load_loras"
    CATEGORY = "Moser"
    DESCRIPTION = "Load multiple LoRAs from a formatted string (model only)"

    def load_loras(self, model, lora_string: str, strength_multiplier: float = 1.0):
        """Apply loras to model only."""
        result_model, _ = self.loader.load_loras(model, None, lora_string, strength_multiplier)
        return (result_model,)


NODE_CLASS_MAPPINGS = {
    "LoraStringLoader": LoraStringLoader,
    "LoraStringLoaderModelOnly": LoraStringLoaderModelOnly,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "LoraStringLoader": "Lora String Loader",
    "LoraStringLoaderModelOnly": "Lora String Loader (Model Only)",
}
