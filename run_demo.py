import cv2
import numpy as np
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from watermark_remover import WatermarkRemover

TARGET = 'test_sample.jpg'

remover = WatermarkRemover(TARGET)
if not remover.load_image():
    sys.exit(1)

print("=== Demo: CLI ROI-based watermark removal ===")
h, w = remover.img.shape[:2]
print(f"Image size: {w}x{h}")

roi1 = (150, 210, 560, 310)
roi2 = (320, 370, 600, 445)
print(f"ROI1 (covers 'WATERMARK' text): {roi1}")
print(f"ROI2 (covers 'www.demo.com' text): {roi2}")

remover.mask[roi1[1]:roi1[3], roi1[0]:roi1[2]] = 255
remover.mask[roi2[1]:roi2[3], roi2[0]:roi2[2]] = 255

print("\nApplying TELEA algorithm (radius=5)...")
res1 = remover.remove_watermark(method='telea', radius=5)
out1 = 'test_telea.jpg'
cv2.imwrite(out1, res1)
print(f"Output written: {out1}")

print("\nApplying NS algorithm (radius=7)...")
res2 = remover.remove_watermark(method='ns', radius=7)
out2 = 'test_ns.jpg'
cv2.imwrite(out2, res2)
print(f"Output written: {out2}")

h1, w1 = remover.img.shape[:2]
pad = 20
canvas_h = h1 * 2 + pad * 3
canvas_w = w1 * 2 + pad * 3
canvas = np.ones((canvas_h, canvas_w, 3), dtype=np.uint8) * 250

font = cv2.FONT_HERSHEY_SIMPLEX

def place(img, x, y, label):
    ih, iw = img.shape[:2]
    canvas[y:y+ih, x:x+iw] = img
    cv2.putText(canvas, label, (x + 10, y + 30), font, 0.8, (0, 0, 255), 2)

place(remover.img, pad, pad, 'Original (with watermark)')
place(res1, pad + w1 + pad, pad, 'TELEA result')
place(res2, pad, pad + h1 + pad, 'NS result')

mask_color = cv2.cvtColor(remover.mask, cv2.COLOR_GRAY2BGR)
if mask_color.shape[:2] != (h1, w1):
    mask_color = cv2.resize(mask_color, (w1, h1))
place(mask_color, pad + w1 + pad, pad + h1 + pad, 'Mask (white=marked area)')

compare = 'test_compare.jpg'
cv2.imwrite(compare, canvas)
print(f"\nComparison grid written: {compare}")
print("\nDone. The following files are in the working directory:")
print(f"  - test_sample.jpg      (original with watermark)")
print(f"  - test_telea.jpg       (TELEA algorithm result)")
print(f"  - test_ns.jpg          (NS algorithm result)")
print(f"  - test_compare.jpg     (4-grid comparison)")

try:
    window = "Watermark Remove Demo - Press any key to close"
    cv2.namedWindow(window, cv2.WINDOW_NORMAL)
    scale_h = 900
    ratio = scale_h / canvas_h
    disp = cv2.resize(canvas, (int(canvas_w * ratio), scale_h))
    cv2.imshow(window, disp)
    print("\nComparison window opened. Press any key to close.")
    cv2.waitKey(0)
    cv2.destroyAllWindows()
except Exception as e:
    print(f"(No display available, skipped popup: {e})")
