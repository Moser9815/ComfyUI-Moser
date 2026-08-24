"""
Moser Styles Full - Load prompts from JSON styles file with random/increment/decrement support.

This node loads prompt data from a JSON file and supports multiple selection modes:
- Manual: Use the exact next_prompt number specified
- Random: JS calculates random number within min/max range
- Increment: JS increments after each execution (wraps at max)
- Decrement: JS decrements after each execution (wraps at min)

Widget behavior:
- previous_prompt: Shows the prompt number that was used in the LAST generation
- next_prompt: Shows the prompt number that WILL be used in the NEXT generation
- When user manually edits next_prompt, mode auto-switches to Manual
- When mode changes, JS immediately calculates the new next_prompt value

The mode logic is handled by the companion JavaScript file (js/moser_styles_full.js).
"""

import json
import time
import glob
from pathlib import Path
import folder_paths
import os
from .progress_reporter import send_progress, ensure_preview_dir, PREVIEW_DIR


class MoserStylesFull:
    """
    A ComfyUI node that loads style/prompt information from a JSON file.
    
    JSON Format Expected:
    {
        "styles": [
            {
                "number": 1,
                "name": "Style Name",
                "positive": "positive prompt text",
                "negative": "negative prompt text",
                "motion": "motion prompt for video",
                "imageLoras": [{"path": "lora.safetensors", "weight": 1.0}],
                "motionLorasHigh": [{"path": "motion_lora.safetensors", "weight": 1.0}],
                "motionLorasLow": [{"path": "motion_lora.safetensors", "weight": 1.0}]
            },
            ...
        ]
    }
    """
    
    # PDXL quality prefixes (Pony Diffusion XL style tags)
    PDXL_POSITIVE_PREFIX = (
        "score_9, score_8_up, score_8, score_7_up, score_7, "
        "RAW, photo, photorealistic, HD, dynamic lighting, "
        "masterpiece, rating_explicit, rating_questionable, (realistic:1.3),"
    )
    
    PDXL_NEGATIVE_PREFIX = (
        "score_1, score_2, score_3, score_4, score_5, score_6, "
        "glitched, distorted, blurry face, low quality, bad quality, low-res, "
        "error, jpeg artefacts, cropped, poorly drawn, censored, "
        "text, signature, watermark, username, artist name, chibi, "
        "ugly face, ugly eyes, bad eyes, deformed eyes, cross-eyed, "
        "deformed, disfigured, bad anatomy, wrong anatomy, closed eyes, "
        "extra fingers, extra hands, bad hands, low detail, "
        "line art, monochrome, grayscale, face asymmetry, eyes asymmetry, "
        "multiple eyelids, deformed limbs, deformed body"
    )
    
    # Path to the styles JSON file
    STYLES_FILE = Path(r"C:\Users\rober\Playground\Styles\styles.json")

    def __init__(self):
        self.data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
        os.makedirs(self.data_dir, exist_ok=True)
        self.state_file = os.path.join(self.data_dir, "moser_styles_full_data.json")
        self._styles_cache = None
        self._styles_mtime = 0

    def _load_styles(self) -> dict:
        """Load styles from JSON file with caching."""
        try:
            # Check if file has been modified since last load
            current_mtime = self.STYLES_FILE.stat().st_mtime
            
            if self._styles_cache is None or current_mtime > self._styles_mtime:
                with open(self.STYLES_FILE, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # Convert list to dict keyed by number for fast lookup
                self._styles_cache = {}
                for style in data.get('styles', []):
                    num = style.get('number')
                    if num and num > 0:
                        self._styles_cache[num] = style
                
                self._styles_mtime = current_mtime
                print(f"[MoserStylesFull] Loaded {len(self._styles_cache)} styles from JSON")
            
            return self._styles_cache
        except Exception as e:
            print(f"[MoserStylesFull] Error loading styles: {e}")
            return {}

    @classmethod
    def INPUT_TYPES(cls):
        """Define the node's input widgets."""
        return {
            "required": {
                "mode": (["Manual", "Random", "Increment", "Decrement"],),
                "previous_prompt": ("INT", {
                    "default": 1, 
                    "min": 1, 
                    "max": 9999,
                    "tooltip": "The prompt number that was used in the LAST generation (read-only, updated by JS)"
                }),
                "next_prompt": ("INT", {
                    "default": 1, 
                    "min": 1, 
                    "max": 9999,
                    "tooltip": "The prompt number that WILL be used in the NEXT generation"
                }),
                "minimum": ("INT", {
                    "default": 1, 
                    "min": 1, 
                    "max": 9999,
                    "tooltip": "Minimum prompt number for Random/Increment/Decrement modes"
                }),
                "maximum": ("INT", {
                    "default": 100, 
                    "min": 1, 
                    "max": 9999,
                    "tooltip": "Maximum prompt number for Random/Increment/Decrement modes"
                }),
            }
        }

    CATEGORY = "Moser/Styles"
    RETURN_TYPES = ("STRING", "STRING", "STRING", "STRING", "STRING", "STRING", "STRING", "STRING", "INT", "STRING")
    RETURN_NAMES = ("Positive", "Negative", "PDXL Positive", "PDXL Negative", "Motion Prompt", "Image Loras", "Motion Loras High", "Motion Loras Low", "Prompt Number", "Prompt Name")
    FUNCTION = "load_style"
    
    @classmethod
    def IS_CHANGED(cls, **kwargs):
        """
        Always return NaN to force re-execution.
        This ensures the node picks up JS widget changes.
        """
        return float("NaN")

    def _format_loras(self, lora_list: list) -> str:
        """
        Convert a list of lora entries to ComfyUI lora string format.
        
        Supports both old format (list of strings) and new format (list of {path, weight} objects).
        """
        if not lora_list:
            return ""
        
        formatted = []
        for lora in lora_list:
            if isinstance(lora, dict):
                # New format: {"path": "file.safetensors", "weight": 1.0}
                path = lora.get('path', '')
                weight = lora.get('weight', 1.0)
            else:
                # Old format: just a string filename
                path = lora
                weight = 1.0
            
            if path:
                # Format: <lora:filename:weight>
                formatted.append(f"<lora:{path}:{weight}>")
        
        return ", ".join(formatted)

    def _save_state(self, prompt_number: int, mode: str, minimum: int, maximum: int):
        """Save current state for external tools (optional)."""
        try:
            state = {
                "current_number": prompt_number,
                "last_mode": mode,
                "last_min": minimum,
                "last_max": maximum
            }
            with open(self.state_file, 'w') as f:
                json.dump(state, f)
        except Exception:
            pass  # Non-critical, don't fail the node

    def load_style(self, mode: str, previous_prompt: int, next_prompt: int, minimum: int, maximum: int):
        """
        Main node execution function.
        
        Uses next_prompt as the prompt number to load.
        The JS will update previous_prompt to this value and calculate a new next_prompt after execution.
        """
        # --- Progress Start: clear previews and notify viewer ---
        try:
            ensure_preview_dir()
            pattern = os.path.join(PREVIEW_DIR, "preview_*.jpg")
            for f in glob.glob(pattern):
                try:
                    os.remove(f)
                except:
                    pass
            send_progress({
                "event": "workflow_start",
                "workflow_name": "Generation",
                "timestamp": time.time(),
            })
        except Exception as e:
            print(f"[MoserProgress] Error sending workflow_start: {e}")

        empty_result = ("", "", "", "", "", "", "", "", 0, "")

        # Load styles from JSON
        styles = self._load_styles()
        if not styles:
            print("[MoserStylesFull] No styles loaded")
            return empty_result
        
        print(f"[MoserStylesFull] Python received: mode={mode}, previous_prompt={previous_prompt}, next_prompt={next_prompt}, min={minimum}, max={maximum}")

        # Use next_prompt as the selected number
        selected_number = next_prompt
        
        # Find the style or closest match
        if selected_number not in styles:
            available = sorted(styles.keys())
            if available:
                selected_number = min(available, key=lambda x: abs(x - selected_number))
                print(f"[MoserStylesFull] Prompt #{next_prompt} not found, using closest: #{selected_number}")
            else:
                return empty_result
        
        style = styles[selected_number]
        
        # Extract style data
        name = style.get('name', '')
        positive = style.get('positive', '')
        negative = style.get('negative', '')
        motion = style.get('motion', '')
        image_loras = style.get('imageLoras', [])
        motion_loras_high = style.get('motionLorasHigh', [])
        motion_loras_low = style.get('motionLorasLow', [])
        
        # Build PDXL versions with prefixes
        pdxl_positive = f"{self.PDXL_POSITIVE_PREFIX} {positive}" if positive else self.PDXL_POSITIVE_PREFIX
        pdxl_negative = f"{self.PDXL_NEGATIVE_PREFIX}, {negative}" if negative else self.PDXL_NEGATIVE_PREFIX
        
        # Format loras as ComfyUI strings
        image_loras_str = self._format_loras(image_loras)
        motion_loras_high_str = self._format_loras(motion_loras_high)
        motion_loras_low_str = self._format_loras(motion_loras_low)
        
        # Save state for external tools
        self._save_state(selected_number, mode, minimum, maximum)
        
        print(f"[MoserStylesFull] Loaded #{selected_number}: {name or '(unnamed)'}")
        
        return (
            positive,
            negative,
            pdxl_positive,
            pdxl_negative,
            motion,
            image_loras_str,
            motion_loras_high_str,
            motion_loras_low_str,
            selected_number,
            name
        )


class MoserStylesFullDisplay(MoserStylesFull):
    """
    Same as MoserStylesFull but displays the positive prompt text on the node.
    """
    
    # Mark as output node so we can send UI data back
    OUTPUT_NODE = True

    @classmethod
    def INPUT_TYPES(cls):
        """Define the node's input widgets."""
        return {
            "required": {
                "mode": (["Manual", "Random", "Increment", "Decrement"],),
                "previous_prompt": ("INT", {
                    "default": 1, 
                    "min": 1, 
                    "max": 9999,
                    "tooltip": "The prompt number that was used in the LAST generation (read-only, updated by JS)"
                }),
                "next_prompt": ("INT", {
                    "default": 1, 
                    "min": 1, 
                    "max": 9999,
                    "tooltip": "The prompt number that WILL be used in the NEXT generation"
                }),
                "minimum": ("INT", {
                    "default": 1, 
                    "min": 1, 
                    "max": 9999,
                    "tooltip": "Minimum prompt number for Random/Increment/Decrement modes"
                }),
                "maximum": ("INT", {
                    "default": 100, 
                    "min": 1, 
                    "max": 9999,
                    "tooltip": "Maximum prompt number for Random/Increment/Decrement modes"
                }),
            },
            "hidden": {
                "unique_id": "UNIQUE_ID",
            }
        }

    def load_style(self, mode: str, previous_prompt: int, next_prompt: int, minimum: int, maximum: int, unique_id=None):
        """
        Same as parent but also returns UI data to display on the node.
        """
        # Call parent method
        result = super().load_style(mode, previous_prompt, next_prompt, minimum, maximum)
        
        # Extract the positive prompt (first element) for display
        positive = result[0] if result[0] else "(empty)"
        prompt_num = result[8]  # Index shifted due to Motion Prompt output
        name = result[9]
        
        # Build display text
        display_lines = []
        if name:
            display_lines.append(f"#{prompt_num}: {name}")
        else:
            display_lines.append(f"#{prompt_num}")
        display_lines.append("")
        display_lines.append(positive[:500] + "..." if len(positive) > 500 else positive)
        
        display_text = "\n".join(display_lines)
        
        # Return both UI data and the regular result
        return {"ui": {"text": [display_text]}, "result": result}


NODE_CLASS_MAPPINGS = {
    "MoserStylesFull": MoserStylesFull,
    "MoserStylesFullDisplay": MoserStylesFullDisplay,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "MoserStylesFull": "Moser Styles Full",
    "MoserStylesFullDisplay": "Moser Styles Full (Display)",
}
