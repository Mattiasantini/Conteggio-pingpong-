import cv2
import numpy as np

class PingPongTracker:
    def __init__(self, video_path):
        self.cap = cv2.VideoCapture(video_path)
        self.roi_points = []
        self.net_line = []
        self.ball_color_lower = None
        self.ball_color_upper = None

        # Stabilization variables
        self.prev_gray = None
        self.p0 = None # Points to track
        self.ref_points = None # Initial reference points (destination for warp)
        self.homography = None

        # Background subtractor
        self.fgbg = cv2.createBackgroundSubtractorMOG2(history=50, varThreshold=50, detectShadows=False)

        # Counting logic
        self.ball_positions = []
        self.count = 0
        self.cooldown = 0

        # Calibration state
        self.calibrated = False

    def select_calibration_points(self):
        """Interactive calibration: User selects 4 corners and net line."""
        ret, frame = self.cap.read()
        if not ret:
            print("Error reading video")
            return False

        print("calibration instructions:\n1. Click 4 corners of the table.\n2. Click the ball to sample color.\n3. Click 2 points for the net line.\nPress 'c' when done.")

        clone = frame.copy()

        def mouse_callback(event, x, y, flags, param):
            if event == cv2.EVENT_LBUTTONDOWN:
                if len(self.roi_points) < 4:
                    self.roi_points.append((x, y))
                    cv2.circle(clone, (x, y), 5, (0, 0, 255), -1)
                    cv2.putText(clone, str(len(self.roi_points)), (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,0,255), 2)
                elif self.ball_color_lower is None:
                    # Sample color
                    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
                    # Cast to int to avoid uint8 overflow
                    pixel = hsv[y, x].astype(int)

                    print(f"Color sampled (HSV): {pixel}")

                    # Logic for White/Low Saturation
                    if pixel[1] < 50: # Low Saturation
                        print("Low saturation detected (White/Gray). Using full Hue range.")
                        # Hue: 0-180 (All colors)
                        # Sat: 0 - (pixel[1] + 50)
                        # Val: (pixel[2] - 50) - 255
                        self.ball_color_lower = np.array([0, max(0, pixel[1]-50), max(0, pixel[2]-50)])
                        self.ball_color_upper = np.array([180, min(255, pixel[1]+50), 255])
                    else:
                        # Standard Color Logic
                        self.ball_color_lower = np.array([max(0, pixel[0]-20), max(0, pixel[1]-50), max(0, pixel[2]-50)])
                        self.ball_color_upper = np.array([min(180, pixel[0]+20), min(255, pixel[1]+50), 255])

                    print(f"Lower Bound: {self.ball_color_lower}")
                    print(f"Upper Bound: {self.ball_color_upper}")

                    cv2.circle(clone, (x, y), 5, (0, 255, 255), -1)
                elif len(self.net_line) < 2:
                    self.net_line.append((x, y))
                    cv2.circle(clone, (x, y), 5, (255, 0, 0), -1)
                    if len(self.net_line) == 2:
                         cv2.line(clone, self.net_line[0], self.net_line[1], (255, 0, 0), 2)

                cv2.imshow("Calibration", clone)

        cv2.imshow("Calibration", clone)
        cv2.setMouseCallback("Calibration", mouse_callback)

        while True:
            key = cv2.waitKey(1) & 0xFF
            if key == ord("c"):
                if len(self.roi_points) == 4 and self.ball_color_lower is not None and len(self.net_line) == 2:
                    break
                else:
                    print("Incomplete calibration. Need 4 corners, 1 color sample, 2 net points.")

        cv2.destroyWindow("Calibration")

        # Initialize tracking points for Optical Flow
        self.roi_points = np.array(self.roi_points, dtype=np.float32)
        self.p0 = self.roi_points.reshape(-1, 1, 2)

        # Define reference points (canonical view) - e.g., a rectangle
        # We'll map the selected quad to a fixed 400x300 rect
        self.ref_points = np.array([
            [0, 0],
            [400, 0],
            [400, 300],
            [0, 300]
        ], dtype=np.float32)

        # Calculate initial homography to find where the net line ends up in the warped view
        M = cv2.getPerspectiveTransform(self.roi_points, self.ref_points)

        # Transform net line points to warped space
        net_pts = np.array([self.net_line], dtype=np.float32)
        net_pts_warped = cv2.perspectiveTransform(net_pts, M)
        self.net_line_warped = net_pts_warped[0]

        self.prev_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        self.calibrated = True
        return True

    def process_frame(self):
        if not self.calibrated:
            return None, None

        ret, frame = self.cap.read()
        if not ret:
            return None, None

        frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # 1. Stabilization: Track the 4 corners
        p1, st, err = cv2.calcOpticalFlowPyrLK(self.prev_gray, frame_gray, self.p0, None, winSize=(21, 21), maxLevel=3)

        # Select good points
        if p1 is not None:
            good_new = p1[st == 1]
        else:
            good_new = []

        # If we lost points, we might need to re-detect or fail gracefully
        if len(good_new) < 4:
            # Fallback: Just use previous points if tracking fails
            good_new = self.p0.reshape(-1, 2)

        # Update p0 for next frame
        self.p0 = good_new.reshape(-1, 1, 2)
        self.prev_gray = frame_gray.copy()

        # Compute Homography to warp current frame to reference view
        if len(good_new) >= 4:
            M, _ = cv2.findHomography(good_new, self.ref_points, cv2.RANSAC, 5.0)
            warped_frame = cv2.warpPerspective(frame, M, (400, 300))
        else:
             warped_frame = cv2.resize(frame, (400, 300)) # Fallback

        # 2. Detection
        # A. Background Subtraction (Motion)
        fgmask = self.fgbg.apply(warped_frame)
        # Remove shadows (gray pixels)
        _, fgmask = cv2.threshold(fgmask, 250, 255, cv2.THRESH_BINARY)

        # B. Color Segmentation (HSV)
        hsv_warped = cv2.cvtColor(warped_frame, cv2.COLOR_BGR2HSV)
        color_mask = cv2.inRange(hsv_warped, self.ball_color_lower, self.ball_color_upper)

        # Combine masks
        # We want regions that are MOVING AND (optionally) WHITE-ish
        combined_mask = cv2.bitwise_and(fgmask, color_mask)

        # Morphological ops to clean noise
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        combined_mask = cv2.morphologyEx(combined_mask, cv2.MORPH_OPEN, kernel)
        combined_mask = cv2.morphologyEx(combined_mask, cv2.MORPH_CLOSE, kernel)

        # Find ball centroid
        contours, _ = cv2.findContours(combined_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        ball_center = None

        if contours:
            largest_c = max(contours, key=cv2.contourArea)
            if cv2.contourArea(largest_c) > 10: # Min Area
                ((x, y), radius) = cv2.minEnclosingCircle(largest_c)
                ball_center = (int(x), int(y))
                cv2.circle(warped_frame, ball_center, int(radius), (0, 255, 0), 2)

        # 3. Counting Logic
        if ball_center:
            self.ball_positions.append(ball_center)
            if len(self.ball_positions) > 2:
                # Check crossing
                p1 = self.ball_positions[-2]
                p2 = self.ball_positions[-1]

                # Check if segment p1-p2 intersects net line (self.net_line_warped)
                if self.check_intersection(p1, p2, self.net_line_warped[0], self.net_line_warped[1]):
                    if self.cooldown == 0:
                        self.count += 1
                        self.cooldown = 10 # Frames to wait
                        print(f"Pass detected! Count: {self.count}")

        if self.cooldown > 0:
            self.cooldown -= 1

        # Draw net line on warped
        cv2.line(warped_frame, (int(self.net_line_warped[0][0]), int(self.net_line_warped[0][1])),
                               (int(self.net_line_warped[1][0]), int(self.net_line_warped[1][1])), (255, 0, 0), 2)

        cv2.putText(warped_frame, f"Count: {self.count}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

        return frame, warped_frame

    def check_intersection(self, p1, p2, p3, p4):
        # ccw function
        def ccw(A, B, C):
            return (C[1]-A[1]) * (B[0]-A[0]) > (B[1]-A[1]) * (C[0]-A[0])

        # Check if line segments AB and CD intersect
        A, B = p1, p2
        C, D = p3, p4
        return ccw(A,C,D) != ccw(B,C,D) and ccw(A,B,C) != ccw(A,B,D)
