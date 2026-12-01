import cv2
import numpy as np

img = cv2.imread('frame0.jpg')
h, w = img.shape[:2]

# Let's find white lines
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
# Threshold bright white court lines
_, thresh = cv2.threshold(gray, 210, 255, cv2.THRESH_BINARY)

# Restrict to court area (avoid ceiling lights and side walkway)
court_mask = np.zeros_like(thresh)
# Trapezoid covering court
trapezoid = np.array([
    [int(w * 0.40), int(h * 0.35)],
    [int(w * 0.65), int(h * 0.35)],
    [int(w * 0.85), int(h * 0.95)],
    [int(w * 0.20), int(h * 0.95)]
], np.int32)
cv2.fillPoly(court_mask, [trapezoid], 255)
thresh = cv2.bitwise_and(thresh, court_mask)

# Find contours of lines
contours, _ = cv2.findContours(thresh, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
points = []
for c in contours:
    if cv2.contourArea(c) > 20:
        for pt in c:
            points.append(pt[0])
points = np.array(points)

if len(points) > 0:
    print(f"Total line points: {len(points)}")
    # Near baseline (largest y)
    near_pts = points[points[:, 1] > int(h * 0.80)]
    if len(near_pts) > 0:
        near_left = near_pts[np.argmin(near_pts[:, 0] - near_pts[:, 1])] # bottom left
        near_right = near_pts[np.argmax(near_pts[:, 0] + near_pts[:, 1])] # bottom right
        print("Near Left Candidate:", near_left)
        print("Near Right Candidate:", near_right)

    # Far baseline (smallest y)
    far_pts = points[points[:, 1] < int(h * 0.50)]
    if len(far_pts) > 0:
        far_left = far_pts[np.argmin(far_pts[:, 0])]
        far_right = far_pts[np.argmax(far_pts[:, 0])]
        print("Far Left Candidate:", far_left)
        print("Far Right Candidate:", far_right)
