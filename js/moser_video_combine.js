import { app } from '../../../scripts/app.js'
import { api } from '../../../scripts/api.js'
import { setWidgetConfig } from '../../../extensions/core/widgetInputs.js'

function chainCallback(object, property, callback) {
    if (object == undefined) {
        console.error("Tried to add callback to non-existant object")
        return;
    }
    if (property in object && object[property]) {
        const callback_orig = object[property]
        object[property] = function () {
            const r = callback_orig.apply(this, arguments);
            return callback.apply(this, arguments) ?? r
        };
    } else {
        object[property] = callback;
    }
}

function fitHeight(node) {
    node.setSize([node.size[0], node.computeSize([node.size[0], node.size[1]])[1]])
    node?.graph?.setDirtyCanvas(true);
}

function addFormatWidgets(nodeType, nodeData) {
    chainCallback(nodeType.prototype, "onNodeCreated", function() {
        var formatWidget = null;
        var formatWidgetIndex = -1;
        for(let i = 0; i < this.widgets.length; i++) {
            if (this.widgets[i].name === "format"){
                formatWidget = this.widgets[i];
                formatWidgetIndex = i+1;
                break
            }
        }
        if (!formatWidget) return;
        
        let formatWidgetsCount = 0;
        chainCallback(formatWidget, "callback", (value) => {
            const formats = (LiteGraph.registered_node_types[this.type]
                ?.nodeData?.input?.required?.format?.[1]?.formats)
            let newWidgets = [];
            if (formats?.[value]) {
                let formatWidgets = formats[value]
                for (let wDef of formatWidgets) {
                    let type = wDef[2]?.widgetType ?? wDef[1]
                    if (Array.isArray(type)) {
                        type = "COMBO"
                    }
                    app.widgets[type](this, wDef[0], wDef.slice(1), app)
                    let w = this.widgets.pop()
                    w.config = wDef.slice(1)
                    newWidgets.push(w)
                }
            }
            let removed = this.widgets.splice(formatWidgetIndex,
                                            formatWidgetsCount, ...newWidgets);
            let newNames = new Set(newWidgets.map((w) => w.name))
            for (let w of removed) {
                w?.onRemove?.()
                if (newNames.has(w.name)) {
                    continue
                }
                let slot = this.inputs?.findIndex((i) => i.name == w.name)
                if (slot >= 0) {
                    this.removeInput(slot)
                }
            }
            for (let w of newWidgets) {
                let existingInput = this.inputs?.find((i) => i.name == w.name)
                if (existingInput) {
                    setWidgetConfig(existingInput, w.config)
                } else {
                    this.addInput(w.name, w.config[0], {widget: {name: w.name}})
                }
            }
            fitHeight(this);
            formatWidgetsCount = newWidgets.length;
        });
    });
}

function addVideoPreview(nodeType) {
    chainCallback(nodeType.prototype, "onNodeCreated", function() {
        const previewNode = this;
        var element = document.createElement("div");
        
        var previewWidget = this.addDOMWidget("videopreview", "preview", element, {
            serialize: false,
            hideOnZoom: false,
            getValue() {
                return element.value;
            },
            setValue(v) {
                element.value = v;
            },
        });
        
        previewWidget.computeSize = function(width) {
            if (this.aspectRatio && this.parentEl && !this.parentEl.hidden) {
                let height = (previewNode.size[0]-20) / this.aspectRatio + 10;
                if (!(height > 0)) {
                    height = 0;
                }
                this.computedHeight = height + 10;
                return [width, height];
            }
            return [width, -4];
        }
        
        previewWidget.value = {hidden: true, paused: false, params: {}}
        
        previewWidget.parentEl = document.createElement("div");
        previewWidget.parentEl.className = "moser_preview";
        previewWidget.parentEl.style['width'] = "100%"
        previewWidget.parentEl.hidden = true;
        element.appendChild(previewWidget.parentEl);
        
        previewWidget.videoEl = document.createElement("video");
        previewWidget.videoEl.controls = false;
        previewWidget.videoEl.loop = true;
        previewWidget.videoEl.muted = true;
        previewWidget.videoEl.playsInline = true;  // Better embedded playback
        previewWidget.videoEl.preload = "auto";    // Buffer video for smoother playback
        previewWidget.videoEl.style['width'] = "100%"
        previewWidget.videoEl.style['object-fit'] = "contain";
        
        // Use canplaythrough for smoother start (waits for enough buffer)
        previewWidget.videoEl.addEventListener("canplaythrough", () => {
            if (!previewWidget.value.paused && !previewWidget.value.hidden) {
                previewWidget.videoEl.play().catch(() => {});
            }
        });
        
        previewWidget.videoEl.addEventListener("loadedmetadata", () => {
            previewWidget.aspectRatio = previewWidget.videoEl.videoWidth / previewWidget.videoEl.videoHeight;
            fitHeight(previewNode);
        });
        previewWidget.videoEl.addEventListener("error", (e) => {
            console.log("Video preview error:", e);
            previewWidget.parentEl.hidden = true;
            fitHeight(previewNode);
        });
        
        previewWidget.imgEl = document.createElement("img");
        previewWidget.imgEl.style['width'] = "100%"
        previewWidget.imgEl.hidden = true;
        previewWidget.imgEl.onload = () => {
            previewWidget.aspectRatio = previewWidget.imgEl.naturalWidth / previewWidget.imgEl.naturalHeight;
            fitHeight(previewNode);
        };
        
        previewWidget.parentEl.appendChild(previewWidget.videoEl)
        previewWidget.parentEl.appendChild(previewWidget.imgEl)
        
        // Method to update the preview source
        previewWidget.updateSource = function(params) {
            if (!params || !params.filename) {
                this.parentEl.hidden = true;
                this.value.hidden = true;
                return;
            }
            
            try {
                this.value.params = params;
                this.value.hidden = false;
                this.parentEl.hidden = false;
                
                const urlParams = new URLSearchParams({
                    filename: params.filename,
                    subfolder: params.subfolder || '',
                    type: params.type || 'output',
                });
                
                const url = api.apiURL('/view?' + urlParams.toString());
                
                if (params.format?.startsWith('image/')) {
                    this.videoEl.hidden = true;
                    this.videoEl.pause();
                    this.videoEl.removeAttribute('src');
                    this.imgEl.hidden = false;
                    this.imgEl.src = url;
                } else {
                    this.imgEl.hidden = true;
                    this.imgEl.removeAttribute('src');
                    this.videoEl.hidden = false;
                    this.videoEl.src = url;
                    this.videoEl.play().catch(() => {});
                }
            } catch (e) {
                console.error("Error updating preview:", e);
                this.parentEl.hidden = true;
                this.value.hidden = true;
            }
        }
    });
}

function addPreviewOptions(nodeType) {
    chainCallback(nodeType.prototype, "getExtraMenuOptions", function(_, options) {
        const previewWidget = this.widgets?.find((w) => w.name === "videopreview");
        if (!previewWidget) return;
        
        let url = null;
        if (previewWidget.videoEl && !previewWidget.videoEl.hidden && previewWidget.videoEl.src) {
            url = previewWidget.videoEl.src;
        } else if (previewWidget.imgEl && !previewWidget.imgEl.hidden && previewWidget.imgEl.src) {
            url = previewWidget.imgEl.src;
        }
        
        if (!url) return;
        
        let optNew = [
            {
                content: "Open preview",
                callback: () => {
                    window.open(url, "_blank")
                },
            },
            {
                content: "Save preview",
                callback: () => {
                    const a = document.createElement("a");
                    a.href = url;
                    a.setAttribute("download", new URL(url).pathname.split("/").pop());
                    document.body.append(a);
                    a.click();
                    requestAnimationFrame(() => a.remove());
                },
            },
            null
        ];
        options.unshift(...optNew);
    });
}

app.registerExtension({
    name: "Moser.VideoCombine",
    async beforeRegisterNodeDef(nodeType, nodeData, app) {
        if (nodeData.name === "MoserVideoCombine") {
            addFormatWidgets(nodeType, nodeData);
            addVideoPreview(nodeType);
            addPreviewOptions(nodeType);
            
            // Handle execution results
            chainCallback(nodeType.prototype, "onExecuted", function(message) {
                if (message?.gifs && message.gifs.length > 0) {
                    const previewWidget = this.widgets?.find((w) => w.name === "videopreview");
                    if (previewWidget?.updateSource) {
                        previewWidget.updateSource(message.gifs[0]);
                    }
                }
            });
        }
    },
});
