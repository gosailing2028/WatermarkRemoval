import cv2
import numpy as np
import argparse
import os
import sys


class WatermarkRemover:
    def __init__(self, image_path):
        self.image_path = image_path
        self.img = None
        self.mask = None
        self.display_img = None
        self.drawing = False
        self.pt1 = None
        self.pt2 = None
        self.rois = []
        self.brush_size = 15

    def load_image(self):
        if not os.path.exists(self.image_path):
            print(f"Error: image not found: {self.image_path}")
            return False
        self.img = cv2.imread(self.image_path, cv2.IMREAD_COLOR)
        if self.img is None:
            print(f"Error: could not read image: {self.image_path}")
            return False
        self.display_img = self.img.copy()
        self.mask = np.zeros(self.img.shape[:2], dtype=np.uint8)
        return True

    def mouse_callback(self, event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN:
            self.drawing = True
            self.pt1 = (x, y)
            self.pt2 = (x, y)
        elif event == cv2.EVENT_MOUSEMOVE:
            if self.drawing:
                self.pt2 = (x, y)
                temp = self.display_img.copy()
                cv2.rectangle(temp, self.pt1, self.pt2, (0, 255, 0), 2)
                cv2.imshow("Mark Watermark - Drag to select", temp)
        elif event == cv2.EVENT_LBUTTONUP:
            if self.drawing:
                self.drawing = False
                x1, y1 = min(self.pt1[0], self.pt2[0]), min(self.pt1[1], self.pt2[1])
                x2, y2 = max(self.pt1[0], self.pt2[0]), max(self.pt1[1], self.pt2[1])
                if abs(x2 - x1) > 3 and abs(y2 - y1) > 3:
                    self.rois.append((x1, y1, x2, y2))
                    cv2.rectangle(self.display_img, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    cv2.imshow("Mark Watermark - Drag to select", self.display_img)

    def paint_mask_callback(self, event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN:
            self.drawing = True
            cv2.circle(self.mask, (x, y), self.brush_size, 255, -1)
            cv2.circle(self.display_img, (x, y), self.brush_size, (0, 0, 255), -1)
            cv2.imshow("Paint Watermark Area", self.display_img)
        elif event == cv2.EVENT_MOUSEMOVE:
            if self.drawing:
                cv2.circle(self.mask, (x, y), self.brush_size, 255, -1)
                cv2.circle(self.display_img, (x, y), self.brush_size, (0, 0, 255), -1)
                cv2.imshow("Paint Watermark Area", self.display_img)
        elif event == cv2.EVENT_LBUTTONUP:
            self.drawing = False

    def interactive_select_roi(self):
        print("\n=== Mode 1: Rectangle Selection ===")
        print("Drag to mark watermark areas (you can select multiple)")
        print("Keys: [Enter/Space] Confirm  [c] Clear  [q] Quit")
        window = "Mark Watermark - Drag to select"
        cv2.namedWindow(window, cv2.WINDOW_NORMAL)
        cv2.setMouseCallback(window, self.mouse_callback)
        while True:
            cv2.imshow(window, self.display_img)
            key = cv2.waitKey(20) & 0xFF
            if key in (13, 32):
                break
            elif key == ord('c'):
                self.rois = []
                self.display_img = self.img.copy()
                self.mask = np.zeros(self.img.shape[:2], dtype=np.uint8)
                print("Selections cleared")
            elif key == ord('q'):
                cv2.destroyAllWindows()
                return False
        cv2.destroyAllWindows()
        for x1, y1, x2, y2 in self.rois:
            self.mask[y1:y2, x1:x2] = 255
        return True

    def interactive_paint_mask(self):
        print("\n=== Mode 2: Brush Painting ===")
        print(f"Paint over the watermark (brush size: {self.brush_size})")
        print("Keys: [+/-] Brush size  [Enter/Space] Confirm  [c] Clear  [q] Quit")
        window = "Paint Watermark Area"
        cv2.namedWindow(window, cv2.WINDOW_NORMAL)
        cv2.setMouseCallback(window, self.paint_mask_callback)
        while True:
            cv2.imshow(window, self.display_img)
            key = cv2.waitKey(20) & 0xFF
            if key in (13, 32):
                break
            elif key == ord('c'):
                self.mask = np.zeros(self.img.shape[:2], dtype=np.uint8)
                self.display_img = self.img.copy()
                print("Paint cleared")
            elif key == ord('=') or key == ord('+'):
                self.brush_size = min(self.brush_size + 5, 100)
                print(f"Brush size: {self.brush_size}")
            elif key == ord('-'):
                self.brush_size = max(self.brush_size - 5, 1)
                print(f"Brush size: {self.brush_size}")
            elif key == ord('q'):
                cv2.destroyAllWindows()
                return False
        cv2.destroyAllWindows()
        return True

    def remove_watermark(self, method='telea', radius=3):
        if self.mask is None or np.count_nonzero(self.mask) == 0:
            print("Error: no watermark area was marked")
            return None
        flag = cv2.INPAINT_TELEA if method == 'telea' else cv2.INPAINT_NS
        result = cv2.inpaint(self.img, self.mask, radius, flag)
        return result

    def save_result(self, result, output_path=None):
        if output_path is None:
            base, ext = os.path.splitext(self.image_path)
            output_path = f"{base}_removed{ext}"
        cv2.imwrite(output_path, result)
        print(f"\nSaved to: {output_path}")
        return output_path

    def compare_show(self, result):
        h1, w1 = self.img.shape[:2]
        h2, w2 = result.shape[:2]
        height = max(h1, h2)
        width = w1 + w2 + 20
        canvas = np.ones((height, width, 3), dtype=np.uint8) * 240
        canvas[:h1, :w1] = self.img
        canvas[:h2, w1 + 20:w1 + 20 + w2] = result
        font = cv2.FONT_HERSHEY_SIMPLEX
        cv2.putText(canvas, 'Original', (10, 30), font, 0.8, (0, 0, 255), 2)
        cv2.putText(canvas, 'Removed', (w1 + 30, 30), font, 0.8, (0, 255, 0), 2)
        window = "Compare - Press any key to close"
        cv2.namedWindow(window, cv2.WINDOW_NORMAL)
        cv2.imshow(window, canvas)
        cv2.waitKey(0)
        cv2.destroyAllWindows()


def auto_detect_white_watermark(img, threshold=230):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, mask = cv2.threshold(gray, threshold, 255, cv2.THRESH_BINARY)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    mask = cv2.dilate(mask, kernel, iterations=1)
    return mask


def main():
    parser = argparse.ArgumentParser(description='Simple Image Watermark Remover')
    parser.add_argument('-i', '--input', type=str, help='Input image path')
    parser.add_argument('-o', '--output', type=str, help='Output image path (optional)')
    parser.add_argument('-m', '--method', type=str, choices=['telea', 'ns'], default='telea',
                        help='Inpaint algorithm: telea (default) or ns')
    parser.add_argument('-r', '--radius', type=int, default=5, help='Inpaint radius (default 5)')
    parser.add_argument('-a', '--auto', action='store_true', help='Auto-detect light/white watermark')
    parser.add_argument('-t', '--threshold', type=int, default=230, help='Auto-detect threshold (default 230)')
    parser.add_argument('--roi', type=str,
                        help='ROI as x1,y1,x2,y2 (comma-separated); multiple ROIs separated by semicolons')
    parser.add_argument('--mode', type=int, choices=[1, 2], default=1,
                        help='Interactive mode: 1=Rectangle (default), 2=Brush')
    args = parser.parse_args()

    if args.input is None:
        if len(sys.argv) > 1:
            pass
        print("=== Simple Image Watermark Remover ===")
        args.input = input("Input image path: ").strip().strip('"').strip("'")
        if not args.input:
            print("No path provided, exiting.")
            return

    remover = WatermarkRemover(args.input)
    if not remover.load_image():
        return

    need_interactive = True

    if args.auto:
        print("Auto-detecting light/white watermark...")
        remover.mask = auto_detect_white_watermark(remover.img, args.threshold)
        count = np.count_nonzero(remover.mask)
        print(f"Detected pixels: {count}")
        if count > 0:
            need_interactive = False
        else:
            print("No obvious light/white watermark detected; falling back to manual mode...")
            need_interactive = True

    if args.roi:
        parts = args.roi.split(';')
        for part in parts:
            coords = part.split(',')
            if len(coords) == 4:
                x1, y1, x2, y2 = map(int, coords)
                x1, y1 = max(0, x1), max(0, y1)
                x2 = min(remover.img.shape[1], x2)
                y2 = min(remover.img.shape[0], y2)
                if remover.mask is None:
                    remover.mask = np.zeros(remover.img.shape[:2], dtype=np.uint8)
                remover.mask[y1:y2, x1:x2] = 255
                print(f"ROI added: ({x1},{y1})-({x2},{y2})")
        need_interactive = False

    if need_interactive:
        if args.mode == 1:
            ok = remover.interactive_select_roi()
        else:
            ok = remover.interactive_paint_mask()
        if not ok:
            print("Cancelled by user.")
            return

    print(f"\nRemoving watermark (algorithm: {args.method}, radius: {args.radius})...")
    result = remover.remove_watermark(method=args.method, radius=args.radius)
    if result is None:
        return

    output = remover.save_result(result, args.output)
    remover.compare_show(result)
    print("Done!")


if __name__ == '__main__':
    main()
