"""
Moser First Non-Empty Segs - Return the first non-empty segmentation result.
"""


class MoserFirstNonEmptySegs:
    """Return the first non-empty segmentation from multiple inputs."""
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "segs_1": ("SEGS",),
            },
            "optional": {
                "segs_2": ("SEGS", {"default": None}),
                "segs_3": ("SEGS", {"default": None}),
            }
        }

    RETURN_TYPES = ("SEGS",)
    FUNCTION = "process"
    CATEGORY = "Moser/Image"

    def process(self, segs_1, segs_2=None, segs_3=None):
        # Check each segs in order and return the first non-empty one
        if segs_1 and len(segs_1) > 0:
            return (segs_1,)
        if segs_2 and len(segs_2) > 0:
            return (segs_2,)
        if segs_3 and len(segs_3) > 0:
            return (segs_3,)
        
        # If all are empty, return an empty list
        return ([],)


# Keep old name as alias for backwards compatibility
FirstNonEmptySegm = MoserFirstNonEmptySegs


NODE_CLASS_MAPPINGS = {
    "MoserFirstNonEmptySegs": MoserFirstNonEmptySegs,
    # Keep old mapping for backwards compatibility
    "FirstNonEmptySegm": MoserFirstNonEmptySegs,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "MoserFirstNonEmptySegs": "Moser First Non-Empty Segs",
    "FirstNonEmptySegm": "First Non-Empty Segs (Legacy)",
}
