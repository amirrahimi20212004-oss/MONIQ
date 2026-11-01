import os

# Never let Ultralytics contact the network (analytics, checks) during tests.
os.environ.setdefault("YOLO_OFFLINE", "1")
