import cv2
import time
import subprocess
from ultralytics import YOLO

# Load the AI object detection model
model = YOLO("yolo11n.pt")

# Start MacBook camera
camera = cv2.VideoCapture(1, cv2.CAP_AVFOUNDATION)

if not camera.isOpened():
    raise RuntimeError("Cannot access camera")

last_announced = {}
COOLDOWN = 15

print("SECOND SIGHT — AI VISION ACTIVE")
print("Press Q to quit")

try:
    while True:
        success, frame = camera.read()

        if not success:
            break

        results = model(frame, verbose=False, conf=0.5)

        detected_objects = set()

        for result in results:
            for box in result.boxes:
                label = model.names[int(box.cls[0])]
                detected_objects.add(label)

        now = time.monotonic()

        for label in sorted(detected_objects):
            if now - last_announced.get(label, -float("inf")) >= COOLDOWN:

                print(f"Detected: {label}")

                subprocess.Popen(
                    ["say", f"I can see a {label}"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )

                last_announced[label] = now

        annotated = results[0].plot()

        cv2.imshow("SECOND SIGHT — LIVE VISION", annotated)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

finally:
    camera.release()
    cv2.destroyAllWindows()
