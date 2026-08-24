"""
Moser Mask Gate - Passes mask through only if it's valid (non-empty).
Outputs None if the mask is empty or has zero dimensions.
"""

import torch


class MoserMaskGate:
    """
    Checks if a mask is valid (non-empty, non-zero dimensions).
    If valid, passes it through. If not, outputs None.

    Use this before nodes that crash on empty masks (like ClownGuide).
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {},
            "optional": {
                "mask": ("MASK",),
            }
        }

    CATEGORY = "Moser/Mask"
    RETURN_TYPES = ("MASK",)
    RETURN_NAMES = ("mask",)
    FUNCTION = "gate"

    def gate(self, mask=None):
        if mask is None:
            print("[MoserMaskGate] No mask input, outputting None")
            return (None,)

        # Check for empty tensor
        if mask.numel() == 0:
            print("[MoserMaskGate] Empty mask (0 elements), outputting None")
            return (None,)

        # Check for zero dimensions
        if any(d == 0 for d in mask.shape):
            print(f"[MoserMaskGate] Zero-dimensional mask {mask.shape}, outputting None")
            return (None,)

        # Check if mask is all zeros (no actual mask data)
        if mask.sum() == 0:
            print(f"[MoserMaskGate] All-zero mask {mask.shape}, outputting None")
            return (None,)

        print(f"[MoserMaskGate] Valid mask {mask.shape}, passing through")
        return (mask,)


class MoserMaskGateGuide:
    """
    Takes a mask and a guide input. If the mask is invalid, outputs None for the guide.
    This completely disables the guide when no valid mask is detected.

    Connect:
    - mask: from your detector
    - guide: from ClownGuide_Beta

    Output goes to ClownsharKSampler's guide input.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {},
            "optional": {
                "mask": ("MASK",),
                "guide": ("GUIDE",),
            }
        }

    CATEGORY = "Moser/Mask"
    RETURN_TYPES = ("GUIDE",)
    RETURN_NAMES = ("guide",)
    FUNCTION = "gate"

    def _is_valid_mask(self, mask):
        if mask is None:
            return False
        if mask.numel() == 0:
            return False
        if any(d == 0 for d in mask.shape):
            return False
        if mask.sum() == 0:
            return False
        return True

    def gate(self, mask=None, guide=None):
        if not self._is_valid_mask(mask):
            print("[MoserMaskGateGuide] Invalid/empty mask, disabling guide (outputting None)")
            return (None,)

        print(f"[MoserMaskGateGuide] Valid mask {mask.shape}, passing guide through")
        return (guide,)


NODE_CLASS_MAPPINGS = {
    "MoserMaskGate": MoserMaskGate,
    "MoserMaskGateGuide": MoserMaskGateGuide,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "MoserMaskGate": "Moser Mask Gate",
    "MoserMaskGateGuide": "Moser Mask Gate (Guide)",
}
