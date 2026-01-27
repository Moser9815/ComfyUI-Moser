"""
Moser Custom Metadata Saver - Save images with custom metadata fields.
"""

import json
import os
from PIL import Image
from PIL.PngImagePlugin import PngInfo
import numpy as np

import folder_paths


class MoserCustomMetadataSaver:
    """Save images with custom metadata fields for workflow tracking."""
    
    def __init__(self):
        self.output_dir = folder_paths.get_output_directory()
        self.type = "output"
        self.prefix_append = ""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "images": ("IMAGE",),
                "filename_prefix": ("STRING", {"default": "ComfyUI"}),
                "Workflow": ("STRING", {"default": ""}),
                "S1_Checkpoint": ("STRING", {"default": ""}),
                "S1_Sampler": ("STRING", {"default": ""}),
                "S1_Scheduler": ("STRING", {"default": ""}),
                "S1_Seed": ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff}),
                "S1_Steps": ("INT", {"default": 20, "min": 1, "max": 10000}),
                "S1_CFG": ("FLOAT", {"default": 7.0, "min": 0.0, "max": 100.0, "step": 0.1}),
                "S2_Checkpoint": ("STRING", {"default": ""}),
                "S2_Sampler": ("STRING", {"default": ""}),
                "S2_Scheduler": ("STRING", {"default": ""}),
                "S2_Seed": ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff}),
                "S2_Steps": ("INT", {"default": 20, "min": 1, "max": 10000}),
                "S2_CFG": ("FLOAT", {"default": 7.0, "min": 0.0, "max": 100.0, "step": 0.1}),
                "S2_Flux_Guidance": ("FLOAT", {"default": 1.0, "min": 0.0, "max": 10.0, "step": 0.1}),
                "S2_Denoise": ("FLOAT", {"default": 1.0, "min": 0.0, "max": 1.0, "step": 0.01}),
                "Detailer_Checkpoint": ("STRING", {"default": ""}),
                "Upscaler_Checkpoint": ("STRING", {"default": ""}),
            },
        }

    RETURN_TYPES = ()
    FUNCTION = "save_image_with_custom_metadata"
    OUTPUT_NODE = True
    CATEGORY = "Moser"

    def save_image_with_custom_metadata(self, images, filename_prefix, Workflow, S1_Checkpoint, S1_Sampler, S1_Scheduler, S1_Seed, S1_Steps, S1_CFG,
                                        S2_Checkpoint, S2_Sampler, S2_Scheduler, S2_Seed, S2_Steps, S2_CFG, S2_Flux_Guidance, S2_Denoise,
                                        Detailer_Checkpoint, Upscaler_Checkpoint):
        filename_prefix += self.prefix_append
        full_output_folder, filename, counter, subfolder, filename_prefix = folder_paths.get_save_image_path(filename_prefix, self.output_dir, images[0].shape[1], images[0].shape[0])
        results = list()

        for image in images:
            i = 255. * image.cpu().numpy()
            img = Image.fromarray(np.clip(i, 0, 255).astype(np.uint8))

            custom_metadata = {
                "Workflow": Workflow,
                "S1 Checkpoint": S1_Checkpoint,
                "S1 Sampler": S1_Sampler,
                "S1 Scheduler": S1_Scheduler,
                "S1 Seed": S1_Seed,
                "S1 Steps": S1_Steps,
                "S1 CFG": S1_CFG,
                "S2 Checkpoint": S2_Checkpoint,
                "S2 Sampler": S2_Sampler,
                "S2 Scheduler": S2_Scheduler,
                "S2 Seed": S2_Seed,
                "S2 Steps": S2_Steps,
                "S2 CFG": S2_CFG,
                "S2 Flux Guidance": S2_Flux_Guidance,
                "S2 Denoise": S2_Denoise,
                "Detailer Checkpoint": Detailer_Checkpoint,
                "Upscaler Checkpoint": Upscaler_Checkpoint
            }

            file = f"{filename}_{counter:05}_.png"
            img.save(os.path.join(full_output_folder, file), pnginfo=self.create_pnginfo(custom_metadata))
            results.append({
                "filename": file,
                "subfolder": subfolder,
                "type": self.type
            })
            counter += 1

        return {"ui": {"images": results}}

    def create_pnginfo(self, metadata):
        pnginfo = PngInfo()
        pnginfo.add_text("CustomMetadata", json.dumps(metadata))
        return pnginfo


# Keep old name as alias for backwards compatibility
CCustomMetadataSaver = MoserCustomMetadataSaver


NODE_CLASS_MAPPINGS = {
    "MoserCustomMetadataSaver": MoserCustomMetadataSaver,
    # Keep old mapping for backwards compatibility with existing workflows
    "CCustomMetadataSaver": MoserCustomMetadataSaver,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "MoserCustomMetadataSaver": "Moser Custom Metadata Saver",
    "CCustomMetadataSaver": "Custom Metadata Saver (Legacy)",
}
