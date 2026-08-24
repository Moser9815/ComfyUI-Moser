/**
 * Moser Styles Full - Frontend Widget Controller
 * 
 * DIAGNOSTIC VERSION - Check browser console (F12) for [MoserStylesFull] messages
 */

import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

console.log("%c[MoserStylesFull] ===== SCRIPT LOADED =====", "color: green; font-weight: bold");
console.log("[MoserStylesFull] app object:", app);
console.log("[MoserStylesFull] api object:", api);

const RANDOM_HISTORY_SIZE = 30;

/**
 * Generate a random integer between min and max (inclusive),
 * avoiding recently used values tracked in the history array.
 */
function randomInRange(min, max, history) {
    if (min >= max) return min;

    const range = max - min + 1;

    if (history) {
        const effectiveBuffer = Math.min(RANDOM_HISTORY_SIZE, range - 1);
        const avoid = new Set(history.slice(-effectiveBuffer));
        let result, attempts = 0;
        do {
            result = Math.floor(Math.random() * range) + min;
            attempts++;
        } while (avoid.has(result) && attempts < 100);

        history.push(result);
        if (history.length > RANDOM_HISTORY_SIZE) {
            history.splice(0, history.length - RANDOM_HISTORY_SIZE);
        }
        return result;
    }

    return Math.floor(Math.random() * range) + min;
}

/**
 * Calculate the next prompt number based on mode
 */
function calculateNextNumber(mode, current, min, max, history) {
    console.log(`[MoserStylesFull] calculateNextNumber: mode=${mode}, current=${current}, min=${min}, max=${max}`);
    let result;
    switch (mode) {
        case "Random":
            result = randomInRange(min, max, history);
            break;
        case "Increment":
            result = current >= max ? min : current + 1;
            break;
        case "Decrement":
            result = current <= min ? max : current - 1;
            break;
        case "Manual":
        default:
            result = current;
    }
    console.log(`[MoserStylesFull] calculateNextNumber result: ${result}`);
    return result;
}

// Register the extension
app.registerExtension({
    name: "Moser.StylesFull",
    
    async beforeRegisterNodeDef(nodeType, nodeData, app) {
        console.log(`[MoserStylesFull] beforeRegisterNodeDef called for: ${nodeData?.name}`);
        
        // Handle the Display variant
        if (nodeData.name === "MoserStylesFullDisplay") {
            console.log("%c[MoserStylesFull] Found Display variant, setting up text display...", "color: blue; font-weight: bold");
            
            // Add onExecuted handler to show text
            const onExecuted = nodeType.prototype.onExecuted;
            nodeType.prototype.onExecuted = function(message) {
                onExecuted?.apply(this, arguments);
                
                if (message?.text) {
                    const text = Array.isArray(message.text) ? message.text[0] : message.text;
                    console.log("[MoserStylesFullDisplay] Received text to display:", text?.substring(0, 100));
                    
                    // Find or create the display widget
                    let displayWidget = this.widgets?.find(w => w.name === "display_text");
                    
                    if (!displayWidget) {
                        // Create a multiline text display widget
                        displayWidget = this.addCustomWidget({
                            name: "display_text",
                            type: "customtext",
                            value: text,
                            draw: function(ctx, node, width, y, height) {
                                // Background
                                ctx.fillStyle = "#1a1a1a";
                                ctx.fillRect(10, y, width - 20, this.computedHeight || 100);
                                
                                // Text
                                ctx.fillStyle = "#ccc";
                                ctx.font = "12px monospace";
                                
                                const lines = (this.value || "").split("\n");
                                const lineHeight = 16;
                                const padding = 8;
                                let currentY = y + padding + 12;
                                
                                for (let i = 0; i < lines.length && currentY < y + (this.computedHeight || 100) - padding; i++) {
                                    // Word wrap long lines
                                    const maxChars = Math.floor((width - 40) / 7);
                                    let line = lines[i];
                                    while (line.length > 0 && currentY < y + (this.computedHeight || 100) - padding) {
                                        ctx.fillText(line.substring(0, maxChars), 15, currentY);
                                        line = line.substring(maxChars);
                                        currentY += lineHeight;
                                    }
                                }
                            },
                            computeSize: function(width) {
                                const lines = (this.value || "").split("\n");
                                const lineHeight = 16;
                                const maxChars = Math.floor((width - 40) / 7);
                                let totalLines = 0;
                                for (const line of lines) {
                                    totalLines += Math.max(1, Math.ceil(line.length / maxChars));
                                }
                                // Minimum height of 80, max of 200
                                this.computedHeight = Math.min(200, Math.max(80, totalLines * lineHeight + 20));
                                return [width, this.computedHeight];
                            },
                            mouse: function() { return false; },
                            options: { serialize: false }
                        });
                    }
                    
                    displayWidget.value = text;
                    
                    // Resize node to fit content
                    const newSize = this.computeSize();
                    this.setSize([Math.max(this.size[0], newSize[0]), newSize[1]]);
                    app.graph.setDirtyCanvas(true, false);
                }
            };
        }
        
        if (nodeData.name !== "MoserStylesFull" && nodeData.name !== "MoserStylesFullDisplay" && nodeData.name !== "MoserStylesPipe") return;
        
        console.log("%c[MoserStylesFull] Found our node! Setting up hooks...", "color: blue; font-weight: bold");
        
        // Hook into node creation
        const origOnNodeCreated = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function() {
            console.log(`%c[MoserStylesFull] onNodeCreated called for node ${this.id}`, "color: purple");
            
            const result = origOnNodeCreated?.apply(this, arguments);
            
            // Log all widgets
            console.log("[MoserStylesFull] Available widgets:", this.widgets?.map(w => w.name));
            
            // Set up the node after a delay to ensure widgets are ready
            const node = this;
            setTimeout(() => {
                setupNodeWidgets(node);
            }, 200);
            
            return result;
        };
        
        // Also hook onConfigure for loaded workflows
        const origOnConfigure = nodeType.prototype.onConfigure;
        nodeType.prototype.onConfigure = function(data) {
            console.log(`%c[MoserStylesFull] onConfigure called for node ${this.id}`, "color: purple");
            
            const result = origOnConfigure?.apply(this, arguments);
            
            const node = this;
            setTimeout(() => {
                setupNodeWidgets(node);
            }, 200);
            
            return result;
        };
    },
    
    async setup() {
        console.log("%c[MoserStylesFull] Extension setup() called", "color: orange; font-weight: bold");

        console.log("[MoserStylesFull] Setting up API event listeners...");

        // Track our nodes that are part of the current execution.
        // We use this because the "executed" event only fires for OUTPUT_NODE nodes,
        // so MoserStylesFull (non-display) never gets it. Instead we use "executing"
        // which fires for ALL nodes, and the null-detail signal for execution complete.
        const pendingNodes = new Set();

        api.addEventListener("execution_start", (e) => {
            console.log("%c[MoserStylesFull] EVENT: execution_start", "color: cyan", e.detail);
            pendingNodes.clear();
        });

        api.addEventListener("executing", (e) => {
            // e.detail may be a raw node ID string/null (older ComfyUI)
            // or an object { node: "id", ... } (newer ComfyUI). Handle both.
            const nodeId = (typeof e.detail === "object" && e.detail !== null)
                ? e.detail.node
                : e.detail;

            if (nodeId) {
                const node = app.graph?.getNodeById(Number(nodeId));
                if (node && (node.type === "MoserStylesFull" || node.type === "MoserStylesFullDisplay" || node.type === "MoserStylesPipe")) {
                    console.log("%c[MoserStylesFull] OUR NODE IS EXECUTING!", "color: red; font-weight: bold", {
                        nodeId: node.id,
                        type: node.type,
                        widgets: getWidgetValues(node)
                    });
                    // Values are already serialized at this point, safe to track
                    pendingNodes.add(node);
                }
            } else {
                // null detail = execution finished - update all our nodes that ran
                console.log(`%c[MoserStylesFull] Execution finished. Pending nodes to update: ${pendingNodes.size}`, "color: lime; font-weight: bold");
                for (const node of pendingNodes) {
                    handleNodeExecuted(node);
                }
                pendingNodes.clear();
            }
        });

        // Also handle cached executions - our node may be cached if IS_CHANGED
        // somehow doesn't force re-execution
        api.addEventListener("execution_cached", (e) => {
            console.log("%c[MoserStylesFull] EVENT: execution_cached", "color: cyan", e.detail);
            const cachedNodes = e.detail?.nodes ?? [];
            for (const nodeId of cachedNodes) {
                const node = app.graph?.getNodeById(Number(nodeId));
                if (node && (node.type === "MoserStylesFull" || node.type === "MoserStylesFullDisplay" || node.type === "MoserStylesPipe")) {
                    console.log(`%c[MoserStylesFull] Our node ${node.id} was cached, adding to pending`, "color: yellow");
                    pendingNodes.add(node);
                }
            }
        });

        console.log("[MoserStylesFull] Extension setup complete!");
    }
});

/**
 * Get all widget values from a node for debugging
 */
function getWidgetValues(node) {
    if (!node?.widgets) return "no widgets";
    const values = {};
    for (const w of node.widgets) {
        values[w.name] = w.value;
    }
    return values;
}

/**
 * Set up widget callbacks for a node
 */
function setupNodeWidgets(node) {
    console.log(`%c[MoserStylesFull] setupNodeWidgets for node ${node.id}`, "color: magenta");
    
    if (!node.widgets) {
        console.log("[MoserStylesFull] No widgets found!");
        return;
    }
    
    // Check if already set up
    if (node._moserSetupDone) {
        console.log("[MoserStylesFull] Already set up, skipping");
        return;
    }
    node._moserSetupDone = true;
    
    // Find our widgets
    const modeWidget = node.widgets.find(w => w.name === "mode");
    const prevWidget = node.widgets.find(w => w.name === "previous_prompt");
    const nextWidget = node.widgets.find(w => w.name === "next_prompt");
    const minWidget = node.widgets.find(w => w.name === "minimum");
    const maxWidget = node.widgets.find(w => w.name === "maximum");
    
    console.log("[MoserStylesFull] Found widgets:", {
        mode: !!modeWidget,
        previous_prompt: !!prevWidget,
        next_prompt: !!nextWidget,
        minimum: !!minWidget,
        maximum: !!maxWidget
    });
    
    if (!modeWidget || !prevWidget || !nextWidget || !minWidget || !maxWidget) {
        console.log("%c[MoserStylesFull] Missing required widgets!", "color: red");
        return;
    }
    
    // Store widget references on node for easy access
    node._moserWidgets = { modeWidget, prevWidget, nextWidget, minWidget, maxWidget };

    // History buffer to prevent random repeats
    if (!node._moserHistory) {
        node._moserHistory = [];
    }

    // Flag to prevent recursive callbacks
    node._moserUpdating = false;
    
    // Hook mode widget callback
    const origModeCallback = modeWidget.callback;
    modeWidget.callback = function(value) {
        console.log(`%c[MoserStylesFull] MODE CHANGED TO: ${value}`, "color: yellow; font-weight: bold");
        
        if (origModeCallback) {
            origModeCallback.call(this, value);
        }
        
        if (node._moserUpdating) return;
        node._moserUpdating = true;
        
        // Calculate new next_prompt based on mode
        if (value !== "Manual") {
            const current = nextWidget.value;
            const min = minWidget.value;
            const max = maxWidget.value;
            const newValue = calculateNextNumber(value, current, min, max, node._moserHistory);

            console.log(`[MoserStylesFull] Setting next_prompt: ${current} -> ${newValue}`);
            nextWidget.value = newValue;
        }
        
        node._moserUpdating = false;
    };
    
    // Hook next_prompt widget callback to detect manual edits
    const origNextCallback = nextWidget.callback;
    nextWidget.callback = function(value) {
        console.log(`%c[MoserStylesFull] NEXT_PROMPT CHANGED TO: ${value}`, "color: yellow");
        
        if (origNextCallback) {
            origNextCallback.call(this, value);
        }
        
        if (node._moserUpdating) return;
        
        // User manually edited - switch to Manual mode
        if (modeWidget.value !== "Manual") {
            console.log("[MoserStylesFull] User edited next_prompt - switching to Manual");
            node._moserUpdating = true;
            modeWidget.value = "Manual";
            node._moserUpdating = false;
        }
    };
    
    console.log("%c[MoserStylesFull] Widget setup complete!", "color: green");
}

/**
 * Handle node execution complete
 */
function handleNodeExecuted(node) {
    console.log(`%c[MoserStylesFull] handleNodeExecuted for node ${node.id}`, "color: lime; font-weight: bold");
    
    const w = node._moserWidgets;
    if (!w) {
        console.log("[MoserStylesFull] No widget references found!");
        return;
    }
    
    const mode = w.modeWidget.value;
    const usedPrompt = w.nextWidget.value;
    const min = w.minWidget.value;
    const max = w.maxWidget.value;
    
    console.log(`[MoserStylesFull] Execution used prompt: ${usedPrompt}, mode: ${mode}`);
    
    // Update previous_prompt to show what was just used
    node._moserUpdating = true;
    
    console.log(`[MoserStylesFull] Updating previous_prompt: ${w.prevWidget.value} -> ${usedPrompt}`);
    w.prevWidget.value = usedPrompt;
    
    // Calculate new next_prompt for non-Manual modes
    if (mode !== "Manual") {
        // BUG FIX: Add the USED prompt to history before generating new one
        // This prevents the same number from being selected again soon
        if (mode === "Random" && !node._moserHistory.includes(usedPrompt)) {
            node._moserHistory.push(usedPrompt);
            // Trim history if too long
            if (node._moserHistory.length > RANDOM_HISTORY_SIZE) {
                node._moserHistory.splice(0, node._moserHistory.length - RANDOM_HISTORY_SIZE);
            }
            console.log(`[MoserStylesFull] Added used prompt ${usedPrompt} to history. History size: ${node._moserHistory.length}`);
        }
        const newNext = calculateNextNumber(mode, usedPrompt, min, max, node._moserHistory);
        console.log(`[MoserStylesFull] Updating next_prompt: ${usedPrompt} -> ${newNext}`);
        w.nextWidget.value = newNext;
    }
    
    node._moserUpdating = false;
    
    console.log("[MoserStylesFull] Post-execution widget values:", getWidgetValues(node));
}

console.log("%c[MoserStylesFull] ===== SCRIPT INITIALIZATION COMPLETE =====", "color: green; font-weight: bold");
