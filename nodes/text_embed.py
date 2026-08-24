"""
Moser Text Embed Nodes
Simple positive and negative text embedding nodes with string input combining.
"""

from typing import Tuple, Any, Optional


class MoserPositiveTextEmbed:
    """
    Combines an optional string input with a text field and encodes to positive conditioning.
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "clip": ("CLIP",),
                "text": ("STRING", {"default": "", "multiline": True, "dynamicPrompts": True}),
            },
            "optional": {
                "string_input": ("STRING", {"forceInput": True}),
            },
        }

    RETURN_TYPES = ("CONDITIONING",)
    RETURN_NAMES = ("Positive",)
    FUNCTION = "encode"
    CATEGORY = "Moser/Text"
    
    def encode(
        self,
        clip,
        text: str,
        string_input: Optional[str] = None,
    ) -> Tuple[Any]:
        if clip is None:
            raise RuntimeError("ERROR: clip input is invalid: None")
        
        # Combine string_input and text with comma delimiter
        parts = []
        if string_input and string_input.strip():
            parts.append(string_input.strip())
        if text and text.strip():
            parts.append(text.strip())
        
        combined_text = ", ".join(parts) if parts else ""
        
        # Encode using CLIP - use the scheduled version like ComfyUI core does
        tokens = clip.tokenize(combined_text)
        return (clip.encode_from_tokens_scheduled(tokens),)


class MoserNegativeTextEmbed:
    """
    Combines an optional string input with a text field and encodes to negative conditioning.
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "clip": ("CLIP",),
                "text": ("STRING", {"default": "", "multiline": True, "dynamicPrompts": True}),
            },
            "optional": {
                "string_input": ("STRING", {"forceInput": True}),
            },
        }

    RETURN_TYPES = ("CONDITIONING",)
    RETURN_NAMES = ("Negative",)
    FUNCTION = "encode"
    CATEGORY = "Moser/Text"
    
    def encode(
        self,
        clip,
        text: str,
        string_input: Optional[str] = None,
    ) -> Tuple[Any]:
        if clip is None:
            raise RuntimeError("ERROR: clip input is invalid: None")
        
        # Combine string_input and text with comma delimiter
        parts = []
        if string_input and string_input.strip():
            parts.append(string_input.strip())
        if text and text.strip():
            parts.append(text.strip())
        
        combined_text = ", ".join(parts) if parts else ""
        
        # Encode using CLIP - use the scheduled version like ComfyUI core does
        tokens = clip.tokenize(combined_text)
        return (clip.encode_from_tokens_scheduled(tokens),)


# Node mappings for ComfyUI
NODE_CLASS_MAPPINGS = {
    "MoserPositiveTextEmbed": MoserPositiveTextEmbed,
    "MoserNegativeTextEmbed": MoserNegativeTextEmbed,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "MoserPositiveTextEmbed": "Moser Positive Text Embed",
    "MoserNegativeTextEmbed": "Moser Negative Text Embed",
}
