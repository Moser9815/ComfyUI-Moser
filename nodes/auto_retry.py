"""
Moser Auto Retry - Automatically re-queues the last prompt on execution error.

Runs as a background websocket listener when ComfyUI loads this extension.
Toggle on/off via API endpoints on the ComfyUI server:
  POST /api/moser-autoretry/enable
  POST /api/moser-autoretry/disable
  GET  /api/moser-autoretry/status
"""

import json
import threading
import time
import logging

logger = logging.getLogger(__name__)

# Retry settings
RETRY_DELAY = 10  # seconds to wait before retrying
COMFY_URL = "http://127.0.0.1:8188"
COMFY_WS = "ws://127.0.0.1:8188/ws"
VIEWER_URL = "http://127.0.0.1:3001/api/comfy-progress"

# Global state
_enabled = True
_retry_thread = None
_listener_thread = None
_last_prompt_id = None
_stop_event = threading.Event()


def _notify_viewer_error(message: str):
    """Notify the Viewer app about an execution error."""
    try:
        import urllib.request
        data = json.dumps({"event": "workflow_error", "message": message}).encode("utf-8")
        req = urllib.request.Request(
            VIEWER_URL,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=2) as resp:
            pass
    except Exception as e:
        logger.warning(f"[MoserAutoRetry] Error notifying viewer: {e}")


def _get_last_prompt():
    """Fetch the last prompt data from ComfyUI history."""
    try:
        import urllib.request
        req = urllib.request.Request(f"{COMFY_URL}/history?max_items=1")
        with urllib.request.urlopen(req, timeout=5) as resp:
            history = json.loads(resp.read())
            if not history:
                return None
            # History is a dict keyed by prompt_id
            prompt_id = list(history.keys())[0]
            entry = history[prompt_id]
            prompt_data = entry.get("prompt", [])
            # prompt_data is [number, prompt_id, prompt_dict, extra_data, output_nodes]
            if len(prompt_data) >= 3:
                return prompt_data[2]  # The actual prompt/workflow dict
    except Exception as e:
        logger.warning(f"[MoserAutoRetry] Error fetching history: {e}")
    return None


def _queue_prompt(prompt):
    """Queue a prompt via ComfyUI's API."""
    try:
        import urllib.request
        data = json.dumps({"prompt": prompt}).encode("utf-8")
        req = urllib.request.Request(
            f"{COMFY_URL}/prompt",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            result = json.loads(resp.read())
            logger.info(f"[MoserAutoRetry] Re-queued prompt: {result.get('prompt_id', '?')}")
            return True
    except Exception as e:
        logger.warning(f"[MoserAutoRetry] Error queuing prompt: {e}")
    return False


def _retry_after_delay():
    """Wait then re-queue the last prompt."""
    global _last_prompt_id
    logger.info(f"[MoserAutoRetry] Waiting {RETRY_DELAY}s before retry...")
    print(f"[MoserAutoRetry] Waiting {RETRY_DELAY}s before retry...")

    if _stop_event.wait(RETRY_DELAY):
        return  # Stopped

    if not _enabled:
        logger.info("[MoserAutoRetry] Disabled during wait, skipping retry")
        return

    prompt = _get_last_prompt()
    if prompt:
        print(f"[MoserAutoRetry] Re-queuing last prompt...")
        _queue_prompt(prompt)
    else:
        print(f"[MoserAutoRetry] Could not retrieve last prompt from history")


def _ws_listener():
    """Background thread that listens to ComfyUI's websocket for execution errors."""
    global _retry_thread

    try:
        import websocket
    except ImportError:
        logger.warning("[MoserAutoRetry] websocket-client not installed, trying pip install...")
        try:
            import subprocess
            import sys
            subprocess.check_call([sys.executable, "-m", "pip", "install", "websocket-client"])
            import websocket
        except Exception as e:
            logger.error(f"[MoserAutoRetry] Cannot install websocket-client: {e}")
            print(f"[MoserAutoRetry] Cannot start - websocket-client not available")
            return

    while not _stop_event.is_set():
        try:
            ws = websocket.WebSocket()
            ws.settimeout(5)
            ws.connect(COMFY_WS, timeout=10)
            logger.info("[MoserAutoRetry] Connected to ComfyUI websocket")
            print("[MoserAutoRetry] Connected to ComfyUI websocket")

            while not _stop_event.is_set():
                try:
                    msg = ws.recv()
                    if not msg:
                        continue

                    data = json.loads(msg)
                    event_type = data.get("type", "")

                    if event_type == "execution_error":
                        error_data = data.get("data", {})
                        node_type = error_data.get("node_type", "unknown")
                        exception_message = error_data.get("exception_message", "Unknown error")
                        error_msg = f"Error in {node_type}: {exception_message}"
                        print(f"[MoserAutoRetry] {error_msg}")
                        logger.info(f"[MoserAutoRetry] {error_msg}")

                        # Notify viewer about the error
                        _notify_viewer_error(error_msg)

                        if not _enabled:
                            continue

                        # Start retry in a separate thread so we don't block the listener
                        if _retry_thread is None or not _retry_thread.is_alive():
                            _retry_thread = threading.Thread(target=_retry_after_delay, daemon=True)
                            _retry_thread.start()
                        else:
                            print("[MoserAutoRetry] Retry already pending, skipping")

                except websocket.WebSocketTimeoutException:
                    continue
                except websocket.WebSocketConnectionClosedException:
                    logger.info("[MoserAutoRetry] WebSocket closed, reconnecting...")
                    break
                except json.JSONDecodeError:
                    continue

            ws.close()

        except Exception as e:
            if not _stop_event.is_set():
                logger.warning(f"[MoserAutoRetry] WebSocket error: {e}, reconnecting in 5s...")
                _stop_event.wait(5)


def start_listener():
    """Start the background websocket listener."""
    global _listener_thread
    if _listener_thread is not None and _listener_thread.is_alive():
        return

    _stop_event.clear()
    _listener_thread = threading.Thread(target=_ws_listener, daemon=True)
    _listener_thread.start()
    print("[MoserAutoRetry] Background listener started")


def setup_routes():
    """Register API routes on the ComfyUI server for toggling auto-retry."""
    global _enabled
    try:
        from server import PromptServer
        from aiohttp import web

        @PromptServer.instance.routes.post("/api/moser-autoretry/enable")
        async def enable_autoretry(request):
            global _enabled
            _enabled = True
            print("[MoserAutoRetry] Enabled")
            return web.json_response({"enabled": True})

        @PromptServer.instance.routes.post("/api/moser-autoretry/disable")
        async def disable_autoretry(request):
            global _enabled
            _enabled = False
            print("[MoserAutoRetry] Disabled")
            return web.json_response({"enabled": False})

        @PromptServer.instance.routes.get("/api/moser-autoretry/status")
        async def autoretry_status(request):
            return web.json_response({
                "enabled": _enabled,
                "listener_alive": _listener_thread is not None and _listener_thread.is_alive(),
                "retry_pending": _retry_thread is not None and _retry_thread.is_alive(),
            })

        logger.info("[MoserAutoRetry] API routes registered")
    except Exception as e:
        logger.warning(f"[MoserAutoRetry] Could not register routes: {e}")


# Initialize on import
setup_routes()
start_listener()

# No nodes to register — this is a pure background extension
NODE_CLASS_MAPPINGS = {}
NODE_DISPLAY_NAME_MAPPINGS = {}
