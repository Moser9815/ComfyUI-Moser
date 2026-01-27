"""
Moser Image Fallback - Return the first available image from multiple inputs.
"""

import torch


class MoserImageFallback:
    """Return the first non-empty image from multiple optional inputs."""
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "optional": {
                "image_1": ("IMAGE", {"default": None}),
                "image_2": ("IMAGE", {"default": None}),
            }
        }

    RETURN_TYPES = ("IMAGE",)
    FUNCTION = "process"
    CATEGORY = "Moser/Image"

    def process(self, **kwargs):
        # Get the inputs from kwargs, with None as default
        image_1 = kwargs.get('image_1', None)
        image_2 = kwargs.get('image_2', None)
        
        # Check if image_1 exists and is not empty
        if image_1 is not None and len(image_1) > 0:
            return (image_1,)
        
        # If image_1 is empty or None, return image_2 if it exists
        if image_2 is not None and len(image_2) > 0:
            return (image_2,)
        
        # If both images are empty, return an empty tensor to prevent errors
        return (torch.zeros((1, 3, 512, 512)),)


# Keep old name as alias for backwards compatibility
ImageFallback = MoserImageFallback


NODE_CLASS_MAPPINGS = {
    "MoserImageFallback": MoserImageFallback,
    # Keep old mapping for backwards compatibility
    "ImageFallback": MoserImageFallback,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "MoserImageFallback": "Moser Image Fallback",
    "ImageFallback": "Image Fallback (Legacy)",
}
