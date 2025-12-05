import cv2
import sys
from tracker import PingPongTracker

def main():
    video_path = "synthetic_ping_pong.mp4"
    if len(sys.argv) > 1:
        video_path = sys.argv[1]

    tracker = PingPongTracker(video_path)

    # 1. Calibration
    print("Starting calibration...")
    if not tracker.select_calibration_points():
        print("Calibration failed or cancelled.")
        return

    print("Calibration complete. Press 'q' to quit.")

    # 2. Main Loop
    while True:
        original, analysis = tracker.process_frame()
        if original is None:
            break

        # Resize original to match height of analysis for side-by-side
        h, w = analysis.shape[:2]
        orig_resized = cv2.resize(original, (int(original.shape[1] * h / original.shape[0]), h))

        # Combine
        combined = cv2.hconcat([orig_resized, analysis])

        cv2.imshow("Ping Pong Counter", combined)

        key = cv2.waitKey(30) & 0xFF
        if key == ord('q'):
            break

    tracker.cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
