"""
Moser Styles Pipe nodes - Pipe variants of Moser Styles Full.

MoserStylesPipe: Same as MoserStylesFull but outputs a single MOSER_STYLES_PIPE.
MoserStylesPipeOut: Takes a MOSER_STYLES_PIPE and unpacks all outputs.
"""

from .moser_styles_full import MoserStylesFull


class MoserStylesPipe(MoserStylesFull):
    """
    Same as MoserStylesFull but outputs everything as a single pipe.
    """

    RETURN_TYPES = ("MOSER_STYLES_PIPE",)
    RETURN_NAMES = ("Styles Pipe",)
    FUNCTION = "load_style_pipe"

    def load_style_pipe(self, mode: str, previous_prompt: int, next_prompt: int, minimum: int, maximum: int):
        result = super().load_style(mode, previous_prompt, next_prompt, minimum, maximum)
        return (result,)


class MoserStylesPipeOut:
    """
    Takes a MOSER_STYLES_PIPE and unpacks all outputs.
    Toggle Pony Tags to include PDXL quality tags in the main Positive/Negative outputs.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "styles_pipe": ("MOSER_STYLES_PIPE",),
            },
            "optional": {
                "Toggle Pony Tags": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "When enabled, Positive/Negative outputs include PDXL tags. When disabled, they contain raw prompts."
                }),
            }
        }

    CATEGORY = "Moser/Styles"
    RETURN_TYPES = ("STRING", "STRING", "STRING", "STRING", "STRING", "STRING", "STRING", "STRING", "INT", "STRING")
    RETURN_NAMES = ("Positive", "Negative", "PDXL Positive", "PDXL Negative", "Motion Prompt", "Image Loras", "Motion Loras High", "Motion Loras Low", "Prompt Number", "Prompt Name")
    FUNCTION = "unpack"

    def unpack(self, styles_pipe, **kwargs):
        """Unpack the pipe. If Toggle Pony Tags is True, Positive/Negative contain PDXL versions."""
        toggle_pony_tags = kwargs.get("Toggle Pony Tags", False)

        if styles_pipe is None:
            return ("", "", "", "", "", "", "", "", 0, "")

        # Pipe order: Positive, Negative, PDXL Positive, PDXL Negative, Motion, Image Loras, Motion High, Motion Low, Number, Name
        raw_positive = styles_pipe[0]
        raw_negative = styles_pipe[1]
        pdxl_positive = styles_pipe[2]
        pdxl_negative = styles_pipe[3]
        motion = styles_pipe[4]
        image_loras = styles_pipe[5]
        motion_high = styles_pipe[6]
        motion_low = styles_pipe[7]
        prompt_num = styles_pipe[8]
        prompt_name = styles_pipe[9]

        # Choose which version to output as the main Positive/Negative
        if toggle_pony_tags:
            positive = pdxl_positive
            negative = pdxl_negative
        else:
            positive = raw_positive
            negative = raw_negative

        return (positive, negative, pdxl_positive, pdxl_negative, motion, image_loras, motion_high, motion_low, prompt_num, prompt_name)


NODE_CLASS_MAPPINGS = {
    "MoserStylesPipe": MoserStylesPipe,
    "MoserStylesPipeOut": MoserStylesPipeOut,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "MoserStylesPipe": "Moser Styles Pipe",
    "MoserStylesPipeOut": "Moser Styles Pipe Out",
}
