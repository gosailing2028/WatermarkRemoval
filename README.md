# Image Watermark Remover

<div align="right">
  <sub>Author · <b>Smith</b> &nbsp;|&nbsp; 2026 &nbsp;|&nbsp; MIT License</sub>
</div>

<div align="center">
  <img src="images/12.png" alt="Watermark Remover Demo" width="800" style="border-radius: 12px; box-shadow: 0 4px 12px rgba(0,0,0,0.15);">
</div>

<br>

A learning-oriented image watermark remover built on top of **OpenCV Inpaint**, offering both a **Web UI** and a **CLI tool**. Just mark the watermark area — one click to remove it.

> 💡 This project is intended as a **learning demo** that demonstrates the basics of image inpainting. Great for students of computer vision who want to study or extend it. For complex watermarks on detailed textures, consider deep-learning based solutions such as LaMa or Stable Diffusion Inpainting.
>
> 🌐 For more practical image tools, visit **[imagetool.io](https://imagetool.io)** — the all-in-one online image-processing platform.

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🎯 **Three mark-up tools** | Rectangle, freehand brush, and eraser — covers both regular and irregular watermarks |
| ⚡ **Auto-detect** | One-click detection of white / light-colored text watermarks, no manual marking |
| 🌐 **Web UI** | Flask + Canvas, side-by-side live comparison of original vs. result |
| 🖥️ **Command-line tool** | Scriptable, headless operation via explicit ROI coordinates |
| 🧪 **Two inpaint algorithms** | Choose between TELEA (Fast Marching) and NS (Navier-Stokes) |
| 📥 **One-click download** | Download the cleaned image immediately after processing |

---

## 🛠️ Tech Stack

### Backend
- **Python 3.10+**
- **Flask 3.x** — Web framework, HTTP API + template rendering
- **OpenCV (cv2)** — Core image processing, via `cv2.inpaint()`
- **NumPy** — Pixel-array math and mask construction

### Frontend
- **Vanilla HTML5 + CSS3 + JavaScript** — zero dependencies, no build step
- **Canvas 2D API** — Client-side watermark markup (rectangle / brush / eraser)
- **Fetch API** — JSON communication with the backend
- **Dark theme UI** — Clean, compact, and professional; no frontend bundler required

---

## 📁 Project Structure

```
watermark_remove/
├── app.py                      # Flask backend (upload / mask / remove / download)
├── watermark_remover.py        # CLI tool + core WatermarkRemover class
├── make_test.py                # Generate a test image with a watermark (optional)
├── run_demo.py                 # One-shot CLI demo runner (optional)
├── requirements.txt            # Python dependencies
├── LICENSE                     # MIT License
├── .gitignore
│
├── templates/
│   └── index.html              # Web UI (upload + canvas + side-by-side result)
│
├── static/                     # (reserved for static assets)
│
└── uploads/                    # Runtime user uploads (not committed)
```

---

## 🚀 Quick Start

### 1. Requirements

- Python **3.10** or later
- pip

### 2. Install Dependencies

```bash
# Clone and enter the project directory
cd watermark_remove

# Install dependencies
pip install -r requirements.txt
```

### 3. Start the Web Server (Recommended)

```bash
python app.py
```

On success the terminal shows:

```
 * Running on http://127.0.0.1:5000
 * Running on http://0.0.0.0:5000
```

Open **[http://127.0.0.1:5000/](http://127.0.0.1:5000/)** in your browser.

### 4. Using the CLI

```bash
# Interactive mode (popup rectangle selection)
python watermark_remover.py -i your_image.jpg

# Brush-paint mode
python watermark_remover.py -i your_image.jpg --mode 2

# Auto-detect light/white watermarks
python watermark_remover.py -i your_image.jpg -a -t 230

# Headless run with explicit ROI coordinates (scriptable)
python watermark_remover.py -i your_image.jpg \
    --roi "100,50,300,120;400,200,600,280" \
    -m telea -r 5
```

Output defaults to `{original_basename}_removed.{ext}`; override with `-o`.

---

## 📖 Web UI Walkthrough

Three simple steps.

### Step 1 · Upload an image

- Click the dashed card or **drag & drop** an image
- Supported formats: `JPG / PNG / WEBP / BMP`, max 20 MB

### Step 2 · Mark the watermark area

Pick one or combine them:

| Tool | How it works | Best for |
|------|--------------|----------|
| 🔲 **Rectangle** | Click + drag to draw rectangular boxes; multi-select supported | Rectangular logos, straight subtitle/date text |
| 🖌 **Brush** | Hold mouse button and paint; slider adjusts size (2–80) | Irregular shapes, skewed text, diagonal stamps |
| 🧹 **Eraser** | Remove parts of a previous mark | Fixing accidental marks |
| ⚡ **Auto-detect light watermarks** | One click; higher threshold = stricter | White, light, semi-transparent overlays |

- The badge in the top-right of the panel shows how many marks you've made
- Click **✕ Clear marks** any time to start over

### Step 3 · Remove the watermark

1. Click the blue **[✨ Remove Watermark]** button (top right)
2. The right panel updates with the processed result
3. A **⬇ Download** button appears next to the result badge

### 💡 Advanced options (bottom of the page)

- **Inpaint Algorithm**:
  - `TELEA` — Fastest; great for small, regular watermarks (default)
  - `NS` — Smoother; better for large areas or continuous-toned backgrounds
- **Inpaint Radius**: `3 / 5 / 8 / 12` — larger = wider coverage, slower

Adjust then click **[Remove Watermark]** again to reprocess without re-marking.

---

## 🧠 Algorithm Notes (for learners)

### Core API

```python
result = cv2.inpaint(src_img, mask, radius, flags)
```

| Parameter | Meaning |
|-----------|---------|
| `src_img` | Input 3-channel BGR image |
| `mask`    | Single-channel 8-bit mask; **non-zero pixels are repaired** |
| `radius`  | Search radius (in pixels) around each pixel to be inpainted |
| `flags`   | `cv2.INPAINT_TELEA` or `cv2.INPAINT_NS` |

### TELEA — Fast Marching Method (FMM)

Published by A. Telea, 2004. High-level idea:

1. Treat the boundary of the target mask as a propagating "wave front", marching inward pixel-by-pixel
2. Each unknown pixel is filled by a weighted average of known pixels inside the radius window
3. Weights combine distance, intensity similarity, and gradient direction

> Pros: **fast**, conceptually simple, runs well on CPU
> Cons: Large repairs can look "smudgy" / low-detail

### NS — Navier-Stokes Fluid Flow

Published by Bertalmio et al., 2001. Analogous to fluid dynamics:

1. Treat image intensity as a **fluid velocity field**, and iso-intensity contours as streamlines
2. Solve Navier-Stokes equations to **flow** textures / contours from outside the mask smoothly into it
3. In practice a PDE-driven anisotropic diffusion

> Pros: **better continuity of texture and edges**, visually smoother on large repairs
> Cons: Iterative PDE solver — slower than TELEA

### Auto-detecting light watermarks

```python
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
_, mask = cv2.threshold(gray, 230, 255, cv2.THRESH_BINARY)
mask = cv2.dilate(mask, np.ones((3,3), np.uint8), iterations=1)
```

- Convert to grayscale → threshold high-brightness pixels (> 230)
- Dilate once with a 3×3 kernel to avoid thin edge artifacts near the watermark

### Known limitations

Classical inpainting is fundamentally an **interpolation from surrounding pixels**, so:

✅ **Works well on**: small watermarks on flat / gradient backgrounds, date stamps, corner logos, hard subtitles  
❌ **Works poorly on**: watermarks over faces or high-detail textures, large semi-transparent overlays — use a deep-learning solution instead (LaMa, SD Inpaint, ZITS, etc.)

---

## 🔌 API Reference (for integrators)

| Method | Endpoint          | Description |
|--------|-------------------|-------------|
| GET    | `/`               | Render the Web UI |
| POST   | `/api/upload`    | Upload an image; returns `fid`, `width`, `height` |
| POST   | `/api/mask`      | Submit frontend drawings; backend builds mask |
| POST   | `/api/auto_mask` | Auto-generate mask from bright pixels |
| POST   | `/api/remove`    | Run inpainting; returns result & download URLs |
| GET    | `/img/<fid>/src`    | Stream source image (PNG) |
| GET    | `/img/<fid>/mask`   | Stream mask preview (PNG) |
| GET    | `/img/<fid>/result` | Stream result image |
| GET    | `/download/<fid>`   | Download result as attachment |

For request/response details, read the Flask routes directly in [app.py](file:///e:/web_saas/pro/watermark_remove/app.py).

---

## 🧪 Self-test / Demo

Two scripts are included for quick validation:

```bash
# 1) Generate test_sample.jpg with a synthetic white watermark
python make_test.py

# 2) Run a headless demo — mark ROI, run both algorithms, produce 4-grid compare
python run_demo.py
```

Then inspect the working directory:
- `test_sample.jpg` — source
- `test_telea.jpg` — TELEA result
- `test_ns.jpg` — NS result
- `test_compare.jpg` — 2×2 comparison montage

---

## ⚠️ Caveats

1. **Use legally / ethically**: Only run on images you own or have explicit permission to edit — respect creators.
2. **Privacy & temp files**: Uploaded images live under the `uploads/` directory on disk. If exposing publicly you MUST add:
   - Periodic cleanup job for `uploads/`
   - Auth, HTTPS, and file magic-number validation (not just extension)
3. **Not supported**: Animated GIF, video watermarks, multi-layer watermarks — all doable but out of scope for this learning project.
4. **Production deployment**: Flask's built-in Werkzeug server is dev-only; for production use `gunicorn` / `uwsgi` behind Nginx.

---

## 🛤️ Suggested extensions (study ideas)

| Direction | Keywords / References |
|-----------|------------------------|
| Higher-quality inpainting | Integrate [LaMa](https://github.com/advimman/lama) / ZITS / [Stable Diffusion Inpaint](https://huggingface.co/docs/diffusers/using-diffusers/inpaint) |
| Auto-locate text watermarks | PaddleOCR / EasyOCR text-box detection → feed as mask |
| Batch processing | Folder traversal + fixed ROI or OCR-driven mask generation |
| Desktop / mobile app | Wrap in PySide6, Electron, Tauri, or port to OpenCV.js for a pure browser experience |
| Video watermark removal | `ffmpeg` frame splitting → per-frame inpaint → remux + copy audio track |

---

## 🔗 More Tools

Looking for a richer set of online image utilities? Check out the author's live tool suite:

🌐 **[https://imagetool.io](https://imagetool.io)** — One-stop image toolkit (compress / convert / crop / remove background / OCR / watermark, and more).

---

## � License

[MIT](LICENSE) — do almost anything. Forks & Stars are always welcome ⭐
