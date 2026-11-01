"""Observe Ultralytics detector output before ByteTrack, and ByteTrack's output.

How it works (verified against ultralytics 8.4.192):

- `model.track()` registers the tracker's `on_predict_postprocess_end`
  callback on the model's shared callback dict, replacing it in place on
  later calls. A callback added *before* the first `track()` call therefore
  runs before the tracker on every frame, and sees the post-NMS detections
  that are about to be handed to ByteTrack.
- The tracker's `update()` is wrapped to copy its return value, which carries
  the index of the detection each output track was associated with.

The wrapper returns ByteTrack's result object unchanged, so tracking
behaviour is identical with or without the probe (verified by test).

Detections are only those that survived NMS at the configured confidence;
sub-threshold confidences need an offline pass (tools/detect_trace.py).
"""

from __future__ import annotations

from typing import Any, Optional

from .trace import _r, bbox_list

_MARK = "_second_sight_probe"


def _to_list(values) -> list:
    if hasattr(values, "cpu"):
        values = values.cpu()
    if hasattr(values, "numpy"):
        values = values.numpy()
    return values.tolist() if hasattr(values, "tolist") else list(values)


class UltralyticsProbe:
    def __init__(self) -> None:
        self._detections: Optional[list[dict]] = None
        self._tracks: Optional[list[list[float]]] = None
        self._state: Optional[dict[str, int]] = None
        self._names: dict = {}
        self.attached = False

    def attach(self, model: Any) -> None:
        predictor = getattr(model, "predictor", None)
        if predictor is not None and hasattr(predictor, "trackers"):
            raise RuntimeError("attach the probe before the first track() call")
        model.add_callback("on_predict_postprocess_end", self._on_postprocess_end)
        self.attached = True

    # Called by Ultralytics before the tracker callback.
    def _on_postprocess_end(self, predictor: Any) -> None:
        if getattr(predictor.args, "mode", None) != "track":
            return
        detections: list[dict] = []
        for result in predictor.results[:1]:  # single camera stream
            self._names = getattr(result, "names", None) or self._names
            boxes = getattr(result, "boxes", None)
            if boxes is None or len(boxes) == 0:
                continue
            classes = _to_list(boxes.cls)
            scores = _to_list(boxes.conf)
            coords = _to_list(boxes.xyxy)
            for index, (cls, conf, xyxy) in enumerate(zip(classes, scores, coords)):
                detections.append(
                    {
                        "det_index": index,
                        "cls": int(cls),
                        "label": str(self._names.get(int(cls), cls)),
                        "conf": _r(conf),
                        "bbox": bbox_list(xyxy),
                    }
                )
        self._detections = detections
        for tracker in getattr(predictor, "trackers", []) or []:
            self._wrap(tracker)

    def _wrap(self, tracker: Any) -> None:
        if getattr(tracker.update, _MARK, False):
            return
        original = tracker.update

        def update(*args: Any, **kwargs: Any):
            output = original(*args, **kwargs)
            self._tracks = _to_list(output)
            self._state = _tracker_state(tracker)
            return output

        setattr(update, _MARK, True)
        tracker.update = update

    def take(self) -> dict[str, Any]:
        """Return and clear what was observed for the latest frame."""
        tracks = self._tracks
        outputs = []
        for row in tracks or []:
            # ByteTrack rows: x1, y1, x2, y2, track_id, score, cls, det_index
            x1, y1, x2, y2, track_id, score, cls, det_index = row[:8]
            outputs.append(
                {
                    "track_id": int(track_id),
                    "det_index": int(det_index),
                    "cls": int(cls),
                    "label": str(self._names.get(int(cls), cls)),
                    "conf": _r(score),
                    "bbox": bbox_list((x1, y1, x2, y2)),
                }
            )
        observed = {
            "available": self._detections is not None,
            "detector": self._detections or [],
            "tracker_ran": tracks is not None,
            "tracker_outputs": outputs,
            "tracker_state": self._state,
        }
        self._detections = None
        self._tracks = None
        self._state = None
        return observed


def _tracker_state(tracker: Any) -> dict[str, int]:
    tracked = list(getattr(tracker, "tracked_stracks", []) or [])
    return {
        "frame_id": int(getattr(tracker, "frame_id", -1)),
        "tracked_confirmed": sum(1 for t in tracked if getattr(t, "is_activated", False)),
        "tracked_unconfirmed": sum(1 for t in tracked if not getattr(t, "is_activated", False)),
        "lost": len(getattr(tracker, "lost_stracks", []) or []),
    }
