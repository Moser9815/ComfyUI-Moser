"""
Moser Progress Reporter Node
Reports workflow progress to the Playground Viewer app
"""

import json
import time
import os
import glob
import numpy as np
from PIL import Image

# Try to import requests, fall back to urllib if not available
try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    import urllib.request
    import urllib.error
    HAS_REQUESTS = False

# Configuration - where to send progress updates
VIEWER_URL = "http://127.0.0.1:3001/api/comfy-progress"

# Preview storage - use absolute path to Viewer's public folder
PREVIEW_DIR = r"C:\Users\rober\OneDrive\Documents\Playground\Viewer\public\previews"
MAX_PREVIEWS = 9


def ensure_preview_dir():
    """Create preview directory if it doesn't exist"""
    if not os.path.exists(PREVIEW_DIR):
        os.makedirs(PREVIEW_DIR, exist_ok=True)
        print(f"[MoserProgress] Created preview directory: {PREVIEW_DIR}")


def cleanup_old_previews():
    """Keep only the most recent MAX_PREVIEWS images"""
    ensure_preview_dir()
    pattern = os.path.join(PREVIEW_DIR, "preview_*.jpg")
    files = glob.glob(pattern)
    
    if len(files) > MAX_PREVIEWS:
        # Sort by modification time, oldest first
        files.sort(key=os.path.getmtime)
        # Delete oldest files
        for f in files[:-MAX_PREVIEWS]:
            try:
                os.remove(f)
                print(f"[MoserProgress] Deleted old preview: {os.path.basename(f)}")
            except Exception as e:
                print(f"[MoserProgress] Error deleting {f}: {e}")


def send_progress(data: dict) -> bool:
    """Send progress data to the Viewer app"""
    print(f"[MoserProgress] Sending event: {data.get('event', 'unknown')}")
    try:
        json_data = json.dumps(data)
        
        if HAS_REQUESTS:
            print(f"[MoserProgress] Using requests library to POST to {VIEWER_URL}")
            response = requests.post(
                VIEWER_URL,
                json=data,
                timeout=2
            )
            print(f"[MoserProgress] Response: {response.status_code}")
            return response.status_code == 200
        else:
            print(f"[MoserProgress] Using urllib to POST to {VIEWER_URL}")
            req = urllib.request.Request(
                VIEWER_URL,
                data=json_data.encode('utf-8'),
                headers={'Content-Type': 'application/json'},
                method='POST'
            )
            with urllib.request.urlopen(req, timeout=2) as response:
                print(f"[MoserProgress] Response: {response.status}")
                return response.status == 200
    except Exception as e:
        print(f"[MoserProgress] ERROR sending to {VIEWER_URL}: {e}")
        return False


class MoserProgressStart:
    """
    Place at the start of your workflow to mark the beginning of a generation.
    Connect to your first node to ensure it runs first.
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "workflow_name": ("STRING", {"default": "Generation", "multiline": False}),
                "total_stages": ("INT", {"default": 1, "min": 1, "max": 10}),
            },
            "optional": {
                "any_input": ("*",),  # Pass-through to ensure execution order
            },
        }
    
    RETURN_TYPES = ("*",)
    RETURN_NAMES = ("passthrough",)
    FUNCTION = "report_start"
    CATEGORY = "Moser/Progress"
    
    def report_start(self, workflow_name: str, total_stages: int, any_input=None):
        print(f"[MoserProgress] === WORKFLOW START: {workflow_name} ({total_stages} stages) ===")
        
        # Clear old previews at workflow start
        ensure_preview_dir()
        pattern = os.path.join(PREVIEW_DIR, "preview_*.jpg")
        for f in glob.glob(pattern):
            try:
                os.remove(f)
            except:
                pass
        print(f"[MoserProgress] Cleared preview directory")
        
        send_progress({
            "event": "workflow_start",
            "workflow_name": workflow_name,
            "total_stages": total_stages,
            "timestamp": time.time(),
        })
        return (any_input,)


class MoserProgressStage:
    """
    Place after each KSampler to report stage completion.
    Pass the latent through to maintain workflow connections.
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "latent": ("LATENT",),
                "stage_name": ("STRING", {"default": "Stage 1", "multiline": False}),
                "stage_number": ("INT", {"default": 1, "min": 1, "max": 10}),
            },
            "optional": {
                "steps_completed": ("INT", {"default": 0}),
                "total_steps": ("INT", {"default": 0}),
            }
        }
    
    RETURN_TYPES = ("LATENT",)
    RETURN_NAMES = ("latent",)
    FUNCTION = "report_stage"
    CATEGORY = "Moser/Progress"
    
    def report_stage(self, latent, stage_name: str, stage_number: int, 
                     steps_completed: int = 0, total_steps: int = 0):
        print(f"[MoserProgress] === STAGE COMPLETE: {stage_name} ({stage_number}) ===")
        send_progress({
            "event": "stage_complete",
            "stage_name": stage_name,
            "stage_number": stage_number,
            "steps_completed": steps_completed,
            "total_steps": total_steps,
            "timestamp": time.time(),
        })
        return (latent,)


class MoserProgressEnd:
    """
    Place at the end of your workflow to mark completion.
    Connect to your final output node.
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {},
            "optional": {
                "any_input": ("*",),  # Accept any input type
                "message": ("STRING", {"default": "Complete", "multiline": False}),
            }
        }
    
    RETURN_TYPES = ("*",)
    RETURN_NAMES = ("passthrough",)
    FUNCTION = "report_end"
    CATEGORY = "Moser/Progress"
    
    def report_end(self, any_input=None, message: str = "Complete"):
        print(f"[MoserProgress] === WORKFLOW END: {message} ===")
        send_progress({
            "event": "workflow_end",
            "message": message,
            "timestamp": time.time(),
        })
        return (any_input,)


class MoserPreviewCapture:
    """
    Captures an image and saves it to the preview folder.
    Place after VAE Decode to capture intermediate results.
    Keeps only the last 9 previews.
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "images": ("IMAGE",),
                "stage_name": ("STRING", {"default": "Preview", "multiline": False}),
            },
            "optional": {
                "quality": ("INT", {"default": 90, "min": 10, "max": 100}),
                "max_size": ("INT", {"default": 1024, "min": 256, "max": 2048}),
            }
        }
    
    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("images",)
    FUNCTION = "capture_preview"
    CATEGORY = "Moser/Progress"
    OUTPUT_NODE = True
    
    def capture_preview(self, images, stage_name: str, quality: int = 90, max_size: int = 1024):
        print(f"[MoserProgress] === PREVIEW CAPTURE: {stage_name} ===")
        try:
            ensure_preview_dir()
            
            # Convert tensor to PIL Image
            # images is [batch, height, width, channels] in 0-1 range
            img_array = images[0].cpu().numpy()
            img_array = (img_array * 255).astype(np.uint8)
            img = Image.fromarray(img_array)
            original_size = f"{img.width}x{img.height}"
            print(f"[MoserProgress] Image size: {original_size}")
            
            # Resize if too large (preserve aspect ratio)
            if img.width > max_size or img.height > max_size:
                ratio = min(max_size / img.width, max_size / img.height)
                new_size = (int(img.width * ratio), int(img.height * ratio))
                img = img.resize(new_size, Image.Resampling.LANCZOS)
                print(f"[MoserProgress] Resized to: {img.width}x{img.height}")
            
            # Generate unique filename with timestamp
            timestamp = int(time.time() * 1000)
            filename = f"preview_{timestamp}_{stage_name.replace(' ', '_')}.jpg"
            filepath = os.path.join(PREVIEW_DIR, filename)
            
            # Save the image
            img.save(filepath, format='JPEG', quality=quality)
            print(f"[MoserProgress] Saved preview: {filename}")
            
            # Clean up old previews
            cleanup_old_previews()
            
            # Notify the viewer about the new preview
            send_progress({
                "event": "preview",
                "stage_name": stage_name,
                "filename": filename,
                "width": img.width,
                "height": img.height,
                "timestamp": time.time(),
            })
            print(f"[MoserProgress] Preview notification sent")
            
        except Exception as e:
            print(f"[MoserProgress] ERROR capturing preview: {e}")
            import traceback
            traceback.print_exc()
        
        return (images,)


# Node mappings for ComfyUI
NODE_CLASS_MAPPINGS = {
    "MoserProgressStart": MoserProgressStart,
    "MoserProgressStage": MoserProgressStage,
    "MoserProgressEnd": MoserProgressEnd,
    "MoserPreviewCapture": MoserPreviewCapture,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "MoserProgressStart": "Moser Progress Start",
    "MoserProgressStage": "Moser Progress Stage",
    "MoserProgressEnd": "Moser Progress End",
    "MoserPreviewCapture": "Moser Preview Capture",
}
