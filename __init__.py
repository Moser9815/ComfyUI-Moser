"""
ComfyUI-Moser - A collection of custom nodes for ComfyUI.

This package provides various utility nodes for image saving, metadata handling,
style loading, LoRA management, and video combining.
"""

# Import all node modules
from .nodes import metadata_saver
from .nodes import latent_nodes
from .nodes import moser_styles_loader
from .nodes import hello_world_image
from .nodes import save_image_to_sketchbook
from .nodes import civitai_metadata_saver
from .nodes import lora_selector
from .nodes import prompt_mixer
from .nodes import extract_positive_prompt
from .nodes import value_override
from .nodes import moser_styles_full
from .nodes import save_image_with_metadata
from .nodes import send_to_controller
from .nodes import first_non_empty_segm
from .nodes import segs_compare
from .nodes import image_fallback
from .nodes import lora_string_loader
from .nodes import video_combine
from .nodes import lora_loader
from .nodes import lora_stack
from .nodes import power_lora_loader
from .nodes import power_lora_simple
from .nodes import progress_reporter
from .nodes import text_embed

# Aggregate all node class mappings
NODE_CLASS_MAPPINGS = {
    **metadata_saver.NODE_CLASS_MAPPINGS,
    **latent_nodes.NODE_CLASS_MAPPINGS,
    **moser_styles_loader.NODE_CLASS_MAPPINGS,
    **hello_world_image.NODE_CLASS_MAPPINGS,
    **save_image_to_sketchbook.NODE_CLASS_MAPPINGS,
    **civitai_metadata_saver.NODE_CLASS_MAPPINGS,
    **lora_selector.NODE_CLASS_MAPPINGS,
    **prompt_mixer.NODE_CLASS_MAPPINGS,
    **extract_positive_prompt.NODE_CLASS_MAPPINGS,
    **value_override.NODE_CLASS_MAPPINGS,
    **moser_styles_full.NODE_CLASS_MAPPINGS,
    **save_image_with_metadata.NODE_CLASS_MAPPINGS,
    **send_to_controller.NODE_CLASS_MAPPINGS,
    **first_non_empty_segm.NODE_CLASS_MAPPINGS,
    **segs_compare.NODE_CLASS_MAPPINGS,
    **image_fallback.NODE_CLASS_MAPPINGS,
    **lora_string_loader.NODE_CLASS_MAPPINGS,
    **video_combine.NODE_CLASS_MAPPINGS,
    **lora_loader.NODE_CLASS_MAPPINGS,
    **lora_stack.NODE_CLASS_MAPPINGS,
    **power_lora_loader.NODE_CLASS_MAPPINGS,
    **power_lora_simple.NODE_CLASS_MAPPINGS,
    **progress_reporter.NODE_CLASS_MAPPINGS,
    **text_embed.NODE_CLASS_MAPPINGS,
}

# Aggregate all display name mappings
NODE_DISPLAY_NAME_MAPPINGS = {
    **metadata_saver.NODE_DISPLAY_NAME_MAPPINGS,
    **latent_nodes.NODE_DISPLAY_NAME_MAPPINGS,
    **moser_styles_loader.NODE_DISPLAY_NAME_MAPPINGS,
    **hello_world_image.NODE_DISPLAY_NAME_MAPPINGS,
    **save_image_to_sketchbook.NODE_DISPLAY_NAME_MAPPINGS,
    **civitai_metadata_saver.NODE_DISPLAY_NAME_MAPPINGS,
    **lora_selector.NODE_DISPLAY_NAME_MAPPINGS,
    **prompt_mixer.NODE_DISPLAY_NAME_MAPPINGS,
    **extract_positive_prompt.NODE_DISPLAY_NAME_MAPPINGS,
    **value_override.NODE_DISPLAY_NAME_MAPPINGS,
    **moser_styles_full.NODE_DISPLAY_NAME_MAPPINGS,
    **save_image_with_metadata.NODE_DISPLAY_NAME_MAPPINGS,
    **send_to_controller.NODE_DISPLAY_NAME_MAPPINGS,
    **first_non_empty_segm.NODE_DISPLAY_NAME_MAPPINGS,
    **segs_compare.NODE_DISPLAY_NAME_MAPPINGS,
    **image_fallback.NODE_DISPLAY_NAME_MAPPINGS,
    **lora_string_loader.NODE_DISPLAY_NAME_MAPPINGS,
    **video_combine.NODE_DISPLAY_NAME_MAPPINGS,
    **lora_loader.NODE_DISPLAY_NAME_MAPPINGS,
    **lora_stack.NODE_DISPLAY_NAME_MAPPINGS,
    **power_lora_loader.NODE_DISPLAY_NAME_MAPPINGS,
    **power_lora_simple.NODE_DISPLAY_NAME_MAPPINGS,
    **progress_reporter.NODE_DISPLAY_NAME_MAPPINGS,
    **text_embed.NODE_DISPLAY_NAME_MAPPINGS,
}

# Tell ComfyUI where our JavaScript files are located
WEB_DIRECTORY = "./js"

__all__ = ['NODE_CLASS_MAPPINGS', 'NODE_DISPLAY_NAME_MAPPINGS', 'WEB_DIRECTORY']
