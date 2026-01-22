/**
 * Moser Power LoRA Loader
 * Standalone implementation with random strength support
 * Does not depend on rgthree's JavaScript modules
 */

import { app } from "../../../scripts/app.js";
import { api } from "../../../scripts/api.js";

console.log("[MoserPowerLoraLoader] Script loading...");

const NODE_TYPE = "MoserPowerLoraLoader";

// ============================================================================
// Utility Functions
// ============================================================================

function fitString(ctx, str, maxWidth) {
  let width = ctx.measureText(str).width;
  if (width <= maxWidth) return str;
  
  const ellipsis = "...";
  const ellipsisWidth = ctx.measureText(ellipsis).width;
  
  let len = str.length;
  while (width > maxWidth - ellipsisWidth && len > 0) {
    len--;
    str = str.substring(0, len);
    width = ctx.measureText(str).width;
  }
  return str + ellipsis;
}

// Cache for loras list
let lorasCache = null;
let lorasCachePromise = null;

async function getLoras(force = false) {
  if (lorasCache && !force) {
    return lorasCache;
  }
  if (lorasCachePromise && !force) {
    return lorasCachePromise;
  }
  
  lorasCachePromise = api.fetchApi("/object_info/LoraLoader")
    .then(response => response.json())
    .then(data => {
      const loraInput = data?.LoraLoader?.input?.required?.lora_name;
      if (loraInput && Array.isArray(loraInput[0])) {
        lorasCache = loraInput[0];
        return lorasCache;
      }
      return [];
    })
    .catch(err => {
      console.error("[MoserPowerLoraLoader] Failed to fetch loras:", err);
      return [];
    });
  
  return lorasCachePromise;
}

// ============================================================================
// Register Extension
// ============================================================================

app.registerExtension({
  name: "moser.PowerLoraLoader",
  
  async beforeRegisterNodeDef(nodeType, nodeData, app) {
    if (nodeData.name !== NODE_TYPE) return;
    
    console.log("[MoserPowerLoraLoader] Setting up node:", nodeData.name);
    
    // Store original methods
    const onNodeCreated = nodeType.prototype.onNodeCreated;
    const onConfigure = nodeType.prototype.onConfigure;
    
    nodeType.prototype.onNodeCreated = function() {
      const result = onNodeCreated?.apply(this, arguments);
      
      this.loraWidgets = [];
      this.serialize_widgets = true;
      
      // Add the "Add Lora" button
      this.addLoraButton();
      
      return result;
    };
    
    nodeType.prototype.onConfigure = function(info) {
      const result = onConfigure?.apply(this, arguments);
      
      // Restore lora widgets from saved data
      if (info.widgets_values) {
        // Remove existing lora widgets first
        this.widgets = this.widgets?.filter(w => !w.name?.startsWith("lora_")) || [];
        this.loraWidgets = [];
        
        for (const value of info.widgets_values) {
          if (value && typeof value === "object" && value.lora !== undefined) {
            this.addLoraWidget(value);
          }
        }
      }
      
      return result;
    };
    
    nodeType.prototype.addLoraButton = function() {
      // Check if button already exists
      if (this.widgets?.find(w => w.name === "add_lora_btn")) return;
      
      const node = this;
      
      // Create custom button widget
      const button = {
        name: "add_lora_btn",
        type: "custom",
        value: "Add LoRA",
        serialize: false,
        
        draw: function(ctx, nodeRef, width, posY, height) {
          const margin = 15;
          const midY = posY + height / 2;
          
          ctx.save();
          
          // Button background
          ctx.fillStyle = LiteGraph.WIDGET_BGCOLOR;
          ctx.strokeStyle = LiteGraph.WIDGET_OUTLINE_COLOR;
          ctx.beginPath();
          ctx.roundRect(margin, posY, width - margin * 2, height, height * 0.4);
          ctx.fill();
          ctx.stroke();
          
          // Button text
          ctx.font = "11px sans-serif";
          ctx.fillStyle = LiteGraph.WIDGET_TEXT_COLOR;
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillText("Add LoRA", width / 2, midY);
          
          ctx.restore();
        },
        
        mouse: function(event, pos, nodeRef) {
          if (event.type === "pointerdown" && event.button === 0) {
            node.showLoraMenu();
            return true;
          }
          return false;
        },
        
        computeSize: function() {
          return [200, 22];
        }
      };
      
      this.widgets = this.widgets || [];
      this.widgets.push(button);
    };
    
    nodeType.prototype.showLoraMenu = async function() {
      const loras = await getLoras();
      
      if (!loras || loras.length === 0) {
        alert("No LoRAs found!");
        return;
      }
      
      // Build hierarchical menu from lora paths
      const menuItems = this.buildLoraMenu(loras);
      
      new LiteGraph.ContextMenu(menuItems, {
        event: window.event,
        callback: null,
        title: "Select LoRA"
      });
    };
    
    nodeType.prototype.buildLoraMenu = function(loras) {
      // Group loras by folder
      const folders = {};
      const rootLoras = [];
      
      for (const lora of loras) {
        const parts = lora.split(/[\/\\]/);
        if (parts.length === 1) {
          rootLoras.push(lora);
        } else {
          const folder = parts[0];
          if (!folders[folder]) folders[folder] = [];
          folders[folder].push(lora);
        }
      }
      
      const items = [];
      
      // Add folders as submenus
      for (const [folder, folderLoras] of Object.entries(folders).sort()) {
        items.push({
          content: `📁 ${folder}`,
          has_submenu: true,
          callback: () => {},
          submenu: {
            options: folderLoras.map(lora => ({
              content: lora.split(/[\/\\]/).pop(),
              callback: () => this.addLoraWidget({ lora })
            }))
          }
        });
      }
      
      // Add root loras
      for (const lora of rootLoras.sort()) {
        items.push({
          content: lora,
          callback: () => this.addLoraWidget({ lora })
        });
      }
      
      return items;
    };
    
    nodeType.prototype.addLoraWidget = function(config = {}) {
      const defaults = {
        on: true,
        lora: null,
        strength: 1.0,
        random: false,
        strengthMin: 0.5,
        strengthMax: 1.0,
      };
      
      const value = { ...defaults, ...config };
      const index = this.loraWidgets?.length || 0;
      const widgetName = `lora_${index}`;
      
      // Create a custom widget
      const widget = {
        name: widgetName,
        type: "custom",
        value: value,
        
        draw: (ctx, node, width, posY, height) => {
          this.drawLoraWidget(ctx, widget, width, posY, height);
        },
        
        mouse: (event, pos, node) => {
          return this.handleLoraWidgetMouse(event, pos, widget);
        },
        
        computeSize: () => {
          return [200, 22];
        },
        
        serializeValue: () => {
          return { ...widget.value };
        }
      };
      
      // Insert before the button
      const buttonIndex = this.widgets?.findIndex(w => w.name === "add_lora_btn") ?? -1;
      if (buttonIndex >= 0) {
        this.widgets.splice(buttonIndex, 0, widget);
      } else {
        this.widgets = this.widgets || [];
        this.widgets.push(widget);
      }
      
      this.loraWidgets = this.loraWidgets || [];
      this.loraWidgets.push(widget);
      
      // Resize node
      this.setSize(this.computeSize());
      this.setDirtyCanvas(true, true);
      
      return widget;
    };
    
    nodeType.prototype.drawLoraWidget = function(ctx, widget, width, posY, height) {
      const margin = 15;
      const value = widget.value;
      const midY = posY + height / 2;
      
      ctx.save();
      
      // Row background - with gradient for random mode
      if (value.random) {
        // Random mode: gradient from transparent left to purple-ish right
        const grad = ctx.createLinearGradient(margin, 0, width - margin, 0);
        grad.addColorStop(0, LiteGraph.WIDGET_BGCOLOR);
        grad.addColorStop(0.5, LiteGraph.WIDGET_BGCOLOR);
        grad.addColorStop(1, value.on ? "rgba(130, 100, 180, 0.35)" : "rgba(90, 80, 110, 0.25)");
        ctx.fillStyle = grad;
      } else {
        ctx.fillStyle = LiteGraph.WIDGET_BGCOLOR;
      }
      ctx.strokeStyle = LiteGraph.WIDGET_OUTLINE_COLOR;
      ctx.beginPath();
      ctx.roundRect(margin, posY, width - margin * 2, height, height * 0.4);
      ctx.fill();
      ctx.stroke();
      
      // === TOGGLE SWITCH ===
      const toggleHeight = height * 0.55;
      const toggleWidth = height * 1.1;
      const toggleX = margin + 5;
      const toggleY = midY - toggleHeight / 2;
      const toggleRadius = toggleHeight * 0.5;
      
      // Toggle track background
      ctx.beginPath();
      ctx.roundRect(toggleX, toggleY, toggleWidth, toggleHeight, toggleRadius);
      ctx.fillStyle = value.on ? "rgba(100, 160, 100, 0.4)" : "rgba(80, 80, 80, 0.4)";
      ctx.fill();
      
      // Toggle knob
      const knobRadius = toggleHeight * 0.38;
      const knobX = value.on ? toggleX + toggleWidth - knobRadius - 2 : toggleX + knobRadius + 2;
      ctx.beginPath();
      ctx.arc(knobX, midY, knobRadius, 0, Math.PI * 2);
      ctx.fillStyle = value.on ? "#8B8" : "#888";
      ctx.fill();
      
      // === GEAR ICON (after toggle) ===
      const gearSize = 10;
      const gearX = toggleX + toggleWidth + 8;
      this.drawGearIcon(ctx, gearX, midY, gearSize * 0.5, value.on ? "#777" : "#555");
      
      let posX = gearX + gearSize + 6;
      
      // === LAYOUT CALCULATIONS ===
      const strengthWidth = 72; // Fixed width for both modes
      const strengthX = width - margin - strengthWidth - 4;
      const loraWidth = strengthX - posX - 8;
      
      // === LORA NAME ===
      ctx.font = "11px sans-serif";
      ctx.textBaseline = "middle";
      ctx.textAlign = "left";
      ctx.fillStyle = value.on ? LiteGraph.WIDGET_TEXT_COLOR : "#666";
      
      const loraName = value.lora ? value.lora.split(/[\/\\]/).pop().replace('.safetensors', '') : "None";
      ctx.fillText(fitString(ctx, loraName, loraWidth), posX, midY);
      
      // === STRENGTH DISPLAY ===
      ctx.font = "10px monospace";
      ctx.textAlign = "center";
      
      if (value.random) {
        // Random mode - range display
        ctx.fillStyle = value.on ? "#c8b8e8" : "#807090";
        ctx.fillText(`${value.strengthMin.toFixed(2)}-${value.strengthMax.toFixed(2)}`, strengthX + strengthWidth/2, midY);
      } else {
        // Fixed mode - single value
        ctx.fillStyle = value.on ? LiteGraph.WIDGET_TEXT_COLOR : "#666";
        ctx.fillText(value.strength.toFixed(2), strengthX + strengthWidth/2, midY);
      }
      
      ctx.restore();
    };
    
    // Helper to draw a gear icon
    nodeType.prototype.drawGearIcon = function(ctx, x, y, radius, color) {
      ctx.save();
      ctx.fillStyle = color;
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.5;
      
      const teeth = 6;
      const innerRadius = radius * 0.5;
      const outerRadius = radius;
      
      ctx.beginPath();
      for (let i = 0; i < teeth * 2; i++) {
        const angle = (i * Math.PI) / teeth;
        const r = i % 2 === 0 ? outerRadius : innerRadius * 1.3;
        const px = x + Math.cos(angle) * r;
        const py = y + Math.sin(angle) * r;
        if (i === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      ctx.closePath();
      ctx.fill();
      
      // Center hole
      ctx.beginPath();
      ctx.arc(x, y, innerRadius * 0.5, 0, Math.PI * 2);
      ctx.fillStyle = LiteGraph.WIDGET_BGCOLOR;
      ctx.fill();
      
      ctx.restore();
    };
    
    nodeType.prototype.handleLoraWidgetMouse = function(event, pos, widget) {
      const margin = 15;
      const width = this.size[0];
      const height = 22; // widget height
      const toggleWidth = height * 1.1;
      const gearSize = 10;
      const strengthWidth = 72;
      
      const localX = pos[0];
      const toggleX = margin + 5;
      const toggleEnd = toggleX + toggleWidth;
      const gearX = toggleEnd + 8;
      const gearEnd = gearX + gearSize;
      const strengthX = width - margin - strengthWidth - 4;
      
      // Handle right-click for context menu
      if (event.type === "pointerdown" && event.button === 2) {
        this.showLoraWidgetMenu(widget, event);
        return true;
      }
      
      // Handle left-click
      if (event.type !== "pointerdown" || event.button !== 0) return false;
      
      // Check toggle click
      if (localX >= toggleX && localX < toggleEnd) {
        widget.value.on = !widget.value.on;
        this.setDirtyCanvas(true, true);
        return true;
      }
      
      // Check gear icon click
      if (localX >= gearX - 2 && localX < gearEnd + 2) {
        this.showLoraWidgetMenu(widget, event);
        return true;
      }
      
      // Check strength area click - prompt for value
      if (localX >= strengthX && localX < strengthX + strengthWidth) {
        if (widget.value.random) {
          // Prompt for range
          const range = prompt("Enter min-max range (e.g., 0.5-1.0):", 
            `${widget.value.strengthMin}-${widget.value.strengthMax}`);
          if (range) {
            const parts = range.split("-").map(s => parseFloat(s.trim()));
            if (parts.length === 2 && !isNaN(parts[0]) && !isNaN(parts[1])) {
              widget.value.strengthMin = Math.min(parts[0], parts[1]);
              widget.value.strengthMax = Math.max(parts[0], parts[1]);
              this.setDirtyCanvas(true, true);
            }
          }
        } else {
          // Prompt for single value
          const val = prompt("Enter strength:", widget.value.strength);
          if (val !== null && !isNaN(parseFloat(val))) {
            widget.value.strength = parseFloat(val);
            this.setDirtyCanvas(true, true);
          }
        }
        return true;
      }
      
      // Check lora name click (for changing lora)
      if (localX >= gearEnd + 2 && localX < strengthX - 4) {
        this.showLoraMenuForWidget(widget);
        return true;
      }
      
      return false;
    };
    
    nodeType.prototype.showLoraWidgetMenu = function(widget, event) {
      const menuItems = [
        {
          content: widget.value.on ? "⚫ Disable" : "🟢 Enable",
          callback: () => {
            widget.value.on = !widget.value.on;
            this.setDirtyCanvas(true, true);
          }
        },
        {
          content: widget.value.random ? "📊 Use Fixed Strength" : "🎲 Use Random Strength",
          callback: () => {
            widget.value.random = !widget.value.random;
            this.setDirtyCanvas(true, true);
          }
        },
        null,
        {
          content: "🗑️ Remove",
          callback: () => {
            const idx = this.widgets.indexOf(widget);
            if (idx >= 0) {
              this.widgets.splice(idx, 1);
            }
            const loraIdx = this.loraWidgets.indexOf(widget);
            if (loraIdx >= 0) {
              this.loraWidgets.splice(loraIdx, 1);
            }
            this.setSize(this.computeSize());
            this.setDirtyCanvas(true, true);
          }
        }
      ];
      
      new LiteGraph.ContextMenu(menuItems, {
        event: event,
        title: "LoRA Options"
      });
    };
    
    nodeType.prototype.showLoraMenuForWidget = async function(widget) {
      const loras = await getLoras();
      const menuItems = this.buildLoraMenu(loras);
      
      // Override callbacks to update this widget instead of adding new
      const updateCallbacks = (items) => {
        for (const item of items) {
          if (item.submenu?.options) {
            updateCallbacks(item.submenu.options);
          } else if (item.callback) {
            const lora = item.content;
            item.callback = () => {
              // Find the full lora path
              const fullPath = loras.find(l => l.endsWith(lora) || l === lora);
              if (fullPath) {
                widget.value.lora = fullPath;
                this.setDirtyCanvas(true, true);
              }
            };
          }
        }
      };
      updateCallbacks(menuItems);
      
      new LiteGraph.ContextMenu(menuItems, {
        event: window.event,
        title: "Change LoRA"
      });
    };
    
  }
});

console.log("[MoserPowerLoraLoader] Script loaded successfully!");
