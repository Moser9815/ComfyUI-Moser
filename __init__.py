"""
ComfyUI-Moser - A collection of custom nodes for ComfyUI.

This package provides various utility nodes for image saving, metadata handling,
style loading, LoRA management, and video combining.
"""

# Import all node modules
from .nodes import latent_nodes
from .nodes import save_image_to_sketchbook
from .nodes import lora_selector
from .nodes import moser_styles_full
from .nodes import moser_styles_pipe
from .nodes import save_image_with_metadata
from .nodes import send_to_controller
from .nodes import first_non_empty_segm
from .nodes import image_fallback
from .nodes import video_combine
from .nodes import power_lora_loader
from .nodes import progress_reporter
from .nodes import text_embed
from .nodes import auto_retry
from .nodes import mask_gate
from .nodes import live_preview  # noqa: F401  (side-effect only: installs progress hook)

# Aggregate all node class mappings
NODE_CLASS_MAPPINGS = {
    **latent_nodes.NODE_CLASS_MAPPINGS,
    **save_image_to_sketchbook.NODE_CLASS_MAPPINGS,
    **lora_selector.NODE_CLASS_MAPPINGS,
    **moser_styles_full.NODE_CLASS_MAPPINGS,
    **moser_styles_pipe.NODE_CLASS_MAPPINGS,
    **save_image_with_metadata.NODE_CLASS_MAPPINGS,
    **send_to_controller.NODE_CLASS_MAPPINGS,
    **first_non_empty_segm.NODE_CLASS_MAPPINGS,
    **image_fallback.NODE_CLASS_MAPPINGS,
    **video_combine.NODE_CLASS_MAPPINGS,
    **power_lora_loader.NODE_CLASS_MAPPINGS,
    **progress_reporter.NODE_CLASS_MAPPINGS,
    **text_embed.NODE_CLASS_MAPPINGS,
    **mask_gate.NODE_CLASS_MAPPINGS,
}

# Aggregate all display name mappings
NODE_DISPLAY_NAME_MAPPINGS = {
    **latent_nodes.NODE_DISPLAY_NAME_MAPPINGS,
    **save_image_to_sketchbook.NODE_DISPLAY_NAME_MAPPINGS,
    **lora_selector.NODE_DISPLAY_NAME_MAPPINGS,
    **moser_styles_full.NODE_DISPLAY_NAME_MAPPINGS,
    **moser_styles_pipe.NODE_DISPLAY_NAME_MAPPINGS,
    **save_image_with_metadata.NODE_DISPLAY_NAME_MAPPINGS,
    **send_to_controller.NODE_DISPLAY_NAME_MAPPINGS,
    **first_non_empty_segm.NODE_DISPLAY_NAME_MAPPINGS,
    **image_fallback.NODE_DISPLAY_NAME_MAPPINGS,
    **video_combine.NODE_DISPLAY_NAME_MAPPINGS,
    **power_lora_loader.NODE_DISPLAY_NAME_MAPPINGS,
    **progress_reporter.NODE_DISPLAY_NAME_MAPPINGS,
    **text_embed.NODE_DISPLAY_NAME_MAPPINGS,
    **mask_gate.NODE_DISPLAY_NAME_MAPPINGS,
}

# Tell ComfyUI where our JavaScript files are located
WEB_DIRECTORY = "./js"

__all__ = ['NODE_CLASS_MAPPINGS', 'NODE_DISPLAY_NAME_MAPPINGS', 'WEB_DIRECTORY']
