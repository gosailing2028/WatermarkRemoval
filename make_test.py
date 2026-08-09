import cv2
import numpy as np

img = np.ones((500, 700, 3), dtype=np.uint8) * 180

for i in range(500):
    img[i, :, 0] = np.clip(180 + 40 * np.sin(i / 30), 0, 255)
    img[i, :, 2] = np.clip(180 + 30 * np.cos(i / 40), 0, 255)

cv2.rectangle(img, (50, 50), (650, 450), (200, 180, 160), -1)
cv2.circle(img, (200, 150), 60, (150, 120, 90), -1)
cv2.circle(img, (500, 300), 90, (100, 80, 60), -1)
pts = np.array([[350, 80], [450, 200], [300, 250]], np.int32)
cv2.fillPoly(img, [pts], (120, 150, 110))

font = cv2.FONT_HERSHEY_SIMPLEX
overlay = img.copy()
cv2.putText(overlay, 'WATERMARK', (180, 260), font, 2.0, (255, 255, 255), 5)
cv2.putText(overlay, 'www.demo.com', (340, 410), font, 0.9, (255, 255, 255), 3)
img = cv2.addWeighted(overlay, 0.7, img, 0.3, 0)

cv2.imwrite('test_sample.jpg', img)
print('Test image generated: test_sample.jpg')
