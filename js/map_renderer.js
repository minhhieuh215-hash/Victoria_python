/**
 * js/map_renderer.js
 * Canvas map rendering for Victoria Web Edition.
 * Reads province pixel data from provinces.png,
 * colors them based on game state (same logic as Python generate_political_map).
 */

class MapRenderer {
    constructor(canvasId) {
        this.canvas = document.getElementById(canvasId);
        this.ctx = this.canvas.getContext('2d');

        // Camera state
        this.camX = 0;
        this.camY = 0;
        this.zoom = 1.0;
        this.ZOOM_MIN = 0.25;
        this.ZOOM_MAX = 6.0;

        // Province data
        this.origImage = null;          // HTMLImageElement provinces.png
        this.origPixels = null;         // Uint8ClampedArray (RGBA) from provinces.png
        this.mapW = 0;
        this.mapH = 0;

        // Color lookup tables
        this.colorToOwner = null;       // Uint32 key → owner string (built from states JSON)
        this.ownerColors = {};          // tag → [r,g,b]

        // Cached rendered map
        this._politicalCache = null;    // ImageData
        this._cacheGameState = null;    // last game state hash for cache invalidation

        this.mapMode = 'political';

        // Drag state
        this._dragging = false;
        this._dragStartX = 0;
        this._dragStartY = 0;
        this._dragCamX = 0;
        this._dragCamY = 0;

        // Tooltip
        this._tooltipEl = document.getElementById('map-tooltip');
        this.needsRedraw = true;

        this._initEvents();
    }

    // ── Load province image ───────────────────────────────────────────────────
    async loadProvincesImage() {
        return new Promise((resolve, reject) => {
            const img = new Image();
            img.onload = () => {
                this.origImage = img;
                this.mapW = img.width;
                this.mapH = img.height;

                // Extract pixels
                const offscreen = new OffscreenCanvas(img.width, img.height);
                const ctx = offscreen.getContext('2d');
                ctx.drawImage(img, 0, 0);
                const imgData = ctx.getImageData(0, 0, img.width, img.height);
                this.origPixels = imgData.data;

                // Set canvas size and initial camera
                this._fitToView();
                resolve();
            };
            img.onerror = reject;
            img.src = 'data/map_data/provinces.png';
        });
    }

    _fitToView() {
        this.resizeMap();
    }

    resizeMap() {
        const container = document.getElementById('map-container');
        if (!container) return;
        const vw = container.clientWidth;
        const vh = container.clientHeight;
        if (vw === 0 || vh === 0) return;

        this.canvas.width = vw;
        this.canvas.height = vh;
        // Fit map to height
        this.zoom = vh / this.mapH;
        this.camX = 0;
        this.camY = 0;
        this.needsRedraw = true;
    }

    // ── Build color→owner lookup from states JSON ─────────────────────────────
    buildColorLookup(statesData) {
        // colorKey (r<<16|g<<8|b) → owner tag string
        this.colorToOwner = new Map();

        for (const [stateName, sData] of Object.entries(statesData)) {
            const isSeaState = sData.is_sea || stateName.includes("_SEA") || stateName.includes("_OCEAN");
            const isLakeState = sData.is_lake || stateName.includes("_LAKE");
            const provinceOwners = sData.province_owners || {};

            for (const hexColor of (sData.provinces || [])) {
                const r = parseInt(hexColor.slice(0, 2), 16);
                const g = parseInt(hexColor.slice(2, 4), 16);
                const b = parseInt(hexColor.slice(4, 6), 16);
                const key = (r << 16) | (g << 8) | b;

                let owner = provinceOwners[hexColor] || sData.owner;
                if (isSeaState || owner === 'SEA') {
                    owner = 'SEA';
                } else if (isLakeState || owner === 'LAKE') {
                    owner = 'LAKE';
                }

                if (owner) {
                    this.colorToOwner.set(key, owner);
                }
            }
        }
    }

    // ── Render political map ──────────────────────────────────────────────────
    renderPolitical(gameState) {
        if (!this.origPixels) return;

        const { mapW, mapH } = this;
        const pixels = this.origPixels;
        const out = new Uint8ClampedArray(mapW * mapH * 4);

        // Sea color (C_SEA = 18,30,43)
        const SEA_R = 18, SEA_G = 30, SEA_B = 43;
        const LAKE_R = 35, LAKE_G = 65, LAKE_B = 85;
        const LAND_EMPTY_R = 180, LAND_EMPTY_G = 175, LAND_EMPTY_B = 160;
        const DECENTRAL_R = 196, DECENTRAL_G = 180, DECENTRAL_B = 148;

        // Build owner→color map from current game state
        const ownerColorMap = {};
        if (gameState && gameState.countries_colors) {
            for (const [tag, rgb] of Object.entries(gameState.countries_colors)) {
                ownerColorMap[tag] = rgb;
            }
        }

        // Build subjects map for overlord coloring
        const subjectToOverlord = {};
        if (gameState && gameState.subjects_map) {
            for (const [overlordTag, subjects] of Object.entries(gameState.subjects_map)) {
                for (const subjTag of subjects) {
                    subjectToOverlord[subjTag] = overlordTag;
                }
            }
        }

        const colorToOwner = this.colorToOwner;
        const countriesFullData = window._countriesFullData || {};

        for (let i = 0; i < mapW * mapH; i++) {
            const si = i * 4;
            const r = pixels[si], g = pixels[si+1], b = pixels[si+2];

            if (r === 0 && g === 0 && b === 0) {
                // Black pixels = border/invalid, keep black
                out[si] = 0; out[si+1] = 0; out[si+2] = 0; out[si+3] = 255;
                continue;
            }

            const key = (r << 16) | (g << 8) | b;
            const owner = colorToOwner ? colorToOwner.get(key) : null;

            let nr, ng, nb;

            if (!owner || owner === 'SEA' || owner === 'LAKE') {
                if (owner === 'LAKE') {
                    nr = LAKE_R; ng = LAKE_G; nb = LAKE_B;
                } else {
                    nr = SEA_R; ng = SEA_G; nb = SEA_B;
                }
            } else if (owner === 'Không có / Đất trống') {
                nr = LAND_EMPTY_R; ng = LAND_EMPTY_G; nb = LAND_EMPTY_B;
            } else {
                const ctype = countriesFullData[owner]?.type || 'recognized';
                if (ctype === 'decentralized') {
                    nr = DECENTRAL_R; ng = DECENTRAL_G; nb = DECENTRAL_B;
                } else {
                    // Use overlord color for subjects
                    const actualOwner = subjectToOverlord[owner] || owner;
                    const color = ownerColorMap[actualOwner] || ownerColorMap[owner];
                    if (color) {
                        nr = color[0]; ng = color[1]; nb = color[2];
                    } else {
                        nr = LAND_EMPTY_R; ng = LAND_EMPTY_G; nb = LAND_EMPTY_B;
                    }
                }
            }

            out[si] = nr; out[si+1] = ng; out[si+2] = nb; out[si+3] = 255;
        }

        this._politicalCache = new ImageData(out, mapW, mapH);
        this.needsRedraw = true;
    }

    // ── Draw frame ────────────────────────────────────────────────────────────
    draw() {
        if (!this.needsRedraw) return;
        if (!this._politicalCache) return;

        const ctx = this.ctx;
        const vw = this.canvas.width;
        const vh = this.canvas.height;

        ctx.clearRect(0, 0, vw, vh);
        ctx.fillStyle = '#121e2b';
        ctx.fillRect(0, 0, vw, vh);

        const mapW = this.mapW;
        const mapH = this.mapH;
        const zoom = this.zoom;
        const scaledW = Math.floor(mapW * zoom);
        const scaledH = Math.floor(mapH * zoom);

        // Draw map tiles (wrap horizontally)
        // Convert ImageData to bitmap for fast drawing
        if (!this._offscreen || this._bitmapVersion !== this._cacheVersion) {
            // Create offscreen canvas with cached data
            const off = new OffscreenCanvas(mapW, mapH);
            off.getContext('2d').putImageData(this._politicalCache, 0, 0);
            this._offscreen = off;
            this._bitmapVersion = this._cacheVersion || 0;
        }

        let drawX = this.camX % scaledW;
        if (drawX > 0) drawX -= scaledW;

        ctx.imageSmoothingEnabled = false;

        while (drawX < vw) {
            ctx.drawImage(this._offscreen, drawX, this.camY, scaledW, scaledH);
            drawX += scaledW;
        }
        this.needsRedraw = false;
    }

    invalidateCache() {
        this._cacheVersion = (this._cacheVersion || 0) + 1;
        this._offscreen = null;
        this.needsRedraw = true;
    }

    // ── Camera controls ───────────────────────────────────────────────────────
    pan(dx, dy) {
        const scaledH = this.mapH * this.zoom;
        this.camY = Math.max(-(scaledH - this.canvas.height), Math.min(0, this.camY + dy));
        this.camX += dx;
        this.needsRedraw = true;
    }

    zoomAt(mx, my, factor) {
        const oldZoom = this.zoom;
        const newZoom = Math.max(this.ZOOM_MIN, Math.min(this.ZOOM_MAX, oldZoom * factor));
        if (newZoom === oldZoom) return;

        // Zoom around mouse point
        const mapX = (mx - this.camX) / oldZoom;
        const mapY = (my - this.camY) / oldZoom;
        this.camX = mx - mapX * newZoom;
        this.camY = my - mapY * newZoom;
        this.zoom = newZoom;

        const scaledH = this.mapH * this.zoom;
        this.camY = Math.max(-(scaledH - this.canvas.height), Math.min(0, this.camY));
        this.needsRedraw = true;
    }

    // ── Province hit test ────────────────────────────────────────────────────
    getOwnerAtScreen(mx, my) {
        if (!this.origPixels) return null;
        const scaledW = this.mapW * this.zoom;
        let mapX = (mx - this.camX) % scaledW;
        if (mapX < 0) mapX += scaledW;
        const mapY = my - this.camY;

        const px = Math.floor(mapX / this.zoom);
        const py = Math.floor(mapY / this.zoom);
        if (px < 0 || py < 0 || px >= this.mapW || py >= this.mapH) return null;

        const i = (py * this.mapW + px) * 4;
        const r = this.origPixels[i], g = this.origPixels[i+1], b = this.origPixels[i+2];
        const key = (r << 16) | (g << 8) | b;
        return this.colorToOwner ? this.colorToOwner.get(key) || null : null;
    }

    getStateAtScreen(mx, my) {
        if (!this.origPixels || !window._statesData) return null;
        const scaledW = this.mapW * this.zoom;
        let mapX = (mx - this.camX) % scaledW;
        if (mapX < 0) mapX += scaledW;
        const mapY = my - this.camY;

        const px = Math.floor(mapX / this.zoom);
        const py = Math.floor(mapY / this.zoom);
        if (px < 0 || py < 0 || px >= this.mapW || py >= this.mapH) return null;

        const i = (py * this.mapW + px) * 4;
        const r = this.origPixels[i], g = this.origPixels[i+1], b = this.origPixels[i+2];
        const hexKey = (r.toString(16).padStart(2,'0') + g.toString(16).padStart(2,'0') + b.toString(16).padStart(2,'0')).toUpperCase();

        for (const [name, sData] of Object.entries(window._statesData)) {
            if (sData.provinces && sData.provinces.includes(hexKey)) {
                return { name, ...sData };
            }
        }
        return null;
    }

    // ── Input events ──────────────────────────────────────────────────────────
    _initEvents() {
        const c = this.canvas;

        c.addEventListener('mousedown', e => {
            this._dragging = true;
            this._dragStartX = e.clientX;
            this._dragStartY = e.clientY;
            this._dragCamX = this.camX;
            this._dragCamY = this.camY;
        });

        window.addEventListener('mousemove', e => {
            if (this._dragging) {
                const dx = e.clientX - this._dragStartX;
                const dy = e.clientY - this._dragStartY;
                const scaledH = this.mapH * this.zoom;
                this.camX = this._dragCamX + dx;
                this.camY = Math.max(-(scaledH - this.canvas.height), Math.min(0, this._dragCamY + dy));
                this.draw();
            } else if (this._tooltipEl) {
                // Tooltip
                const rect = c.getBoundingClientRect();
                const mx = e.clientX - rect.left;
                const my = e.clientY - rect.top;
                this._updateTooltip(mx, my, e.clientX, e.clientY);
            }
        });

        window.addEventListener('mouseup', () => { this._dragging = false; });

        c.addEventListener('wheel', e => {
            e.preventDefault();
            const rect = c.getBoundingClientRect();
            const mx = e.clientX - rect.left;
            const my = e.clientY - rect.top;
            const factor = e.deltaY < 0 ? 1.15 : 0.87;
            this.zoomAt(mx, my, factor);
            this.draw();
        }, { passive: false });

        c.addEventListener('click', e => {
            const rect = c.getBoundingClientRect();
            const mx = e.clientX - rect.left;
            const my = e.clientY - rect.top;
            if (window.onMapClick) window.onMapClick(mx, my);
        });

        // Resize
        window.addEventListener('resize', () => {
            this.resizeMap();
        });
    }

    _updateTooltip(mx, my, clientX, clientY) {
        const owner = this.getOwnerAtScreen(mx, my);
        if (!owner || !this._tooltipEl) {
            this._tooltipEl?.classList.add('hidden');
            return;
        }
        const country = window._countriesData?.[owner];
        if (!country) { this._tooltipEl.classList.add('hidden'); return; }

        this._tooltipEl.innerHTML = `
            <div style="color:#d4af37;font-family:'EB Garamond',serif;font-size:.9rem;font-weight:700;margin-bottom:3px">${country.name || owner}</div>
            <div style="color:#969ba5;font-size:.75rem">${owner}</div>
        `;
        this._tooltipEl.style.left = (clientX + 14) + 'px';
        this._tooltipEl.style.top  = (clientY + 14) + 'px';
        this._tooltipEl.classList.remove('hidden');
    }
}

window.MapRenderer = MapRenderer;
