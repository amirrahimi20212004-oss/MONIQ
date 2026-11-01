import cv2
import time
import subprocess
from ultralytics import YOLO

model = YOLO("yolo11n.pt")
camera = cv2.VideoCapture(1, cv2.CAP_AVFOUNDATION)

if not camera.isOpened():
    raise RuntimeError("Cannot access camera")

last_announced = {}
last_seen = {}

COOLDOWN = 12
NEW_OBJECT_GAP = 3
CONFIDENCE = 0.55

print("SECOND SIGHT V0.2 — SPATIAL AWARENESS ACTIVE")
print("Press Q to quit")

def speak(message):
    print("SECOND SIGHT:", message)
    subprocess.Popen(
        ["say", message],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )

try:
    while True:
        success, frame = camera.read()

        if not success:
            print("Camera frame unavailable")
            break

        height, width = frame.shape[:2]

        results = model.track(
            frame,
            persist=True,
            verbose=False,
            conf=CONFIDENCE,
            tracker="bytetrack.yaml"
        )

        now = time.monotonic()

        for result in results:
            for box in result.boxes:

                label = model.names[int(box.cls[0])]

                x1, y1, x2, y2 = map(int, box.xyxy[0])
                centre_x = (x1 + x2) / 2

                if centre_x < width / 3:
                    direction = "left"
                elif centre_x > width * 2 / 3:
                    direction = "right"
                else:
                    direction = "centre"

                if box.id is not None:
                    object_id = int(box.id[0])
                    key = (label, object_id)
                else:
                    key = (label, direction)

                previous_seen = last_seen.get(key)
                previous_announcement = last_announced.get(
                    key, -float("inf")
                )

                is_new = (
                    previous_seen is None
                    or now - previous_seen > NEW_OBJECT_GAP
                )

                if is_new and now - previous_announcement > COOLDOWN:

                    if direction == "centre":
                        message = f"{label} detected ahead"
                    else:
                        message = f"{label} detected on your {direction}"

                    speak(message)
                    last_announced[key] = now

                last_seen[key] = now

        annotated = results[0].plot()

        cv2.imshow(
            "SECOND SIGHT V0.2 — SPATIAL AWARENESS",
            annotated
        )

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

finally:
    camera.release()
    cv2.destroyAllWindows()
