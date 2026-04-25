"""
server.py  –  FastAPI backend for the Accident Detection System
===============================================================

Detection approach  : YOLOv8n object detection  +  DeepSORT tracking
Accident logic      : ContactDetector (dynamic temporal thresholds per source)
Alert               : Email via SMTP  (60-second cooldown per event)

Dynamic Thresholds:
  - Live CCTV stream      : >= 20 consecutive frames
  - videos.mp4 (specific) : >=  3 consecutive frames
  - Other recorded videos : >= 70 consecutive frames
"""

import cv2
import time
import threading
import streamlink
import os
import json
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from ultralytics import YOLO
from deep_sort_realtime.deepsort_tracker import DeepSort
from dotenv import load_dotenv
import numpy as np

# ── Suppression of Windows-specific asyncio noise (WinError 10054) ───────────
try:
    from asyncio.proactor_events import _ProactorBasePipeTransport
    def silence_event_loop_closed(func):
        def wrapper(self, *args, **kwargs):
            try:
                return func(self, *args, **kwargs)
            except (ConnectionResetError, AttributeError, RuntimeError):
                return None
        return wrapper
    _ProactorBasePipeTransport._call_connection_lost = silence_event_loop_closed(_ProactorBasePipeTransport._call_connection_lost)
except ImportError:
    pass

# Internal modules
from accident_logic import (
    ContactDetector, VehicleBox, VEHICLE_CLASSES, CLASS_NAMES,
    SourceType, classify_source,
)
from email_sender import send_accident_alert

load_dotenv()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup logic can go here if needed
    yield
    # Shutdown logic
    print("[INIT] Shutting down GuardianAI...")
    state.stop_event.set()

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Global System State ──────────────────────────────────────────────────────
class SystemState:
    def __init__(self):
        self.frame         = None
        self.status        = "Safe"
        self.mode          = "LIVE"
        self.camera_id     = "CAM_001"   # Default camera
        self.camera_data   = {}
        self.cooldown_until = 0
        self.lock          = threading.Lock()
        self.source_changed = False
        self.stop_event    = threading.Event()
        self.is_authorized = False  # Processing only starts after login
        self._load_camera_data()

    def _load_camera_data(self):
        config_path = os.path.join(os.getcwd(), "camera_config.json")
        if os.path.exists(config_path):
            with open(config_path, "r") as f:
                config = json.load(f)
                self.camera_id   = self.camera_id if self.camera_id in config else list(config.keys())[0]
                self.camera_data = config.get(self.camera_id, {})
                self.mode        = self.camera_data.get("type", "LIVE").upper()

    def set_camera(self, camera_id: str):
        with self.lock:
            self.camera_id = camera_id
            self._load_camera_data()
            self.source_changed = True
            self.status = "Safe"   # Reset status on camera switch
            print(f"[*] Switching to {self.camera_id} ({self.mode})")

    @property
    def video_path(self) -> str:
        return self.camera_data.get("video_path", "")

    @property
    def config_type(self) -> str:
        return self.camera_data.get("type", "").strip().lower()

    @property
    def location(self) -> str:
        """Location string derived from camera config."""
        name = self.camera_data.get("name", "")
        coords = self.camera_data.get("coords", "")
        if self.config_type == "live":
            return f"Tokyo — {name}" if name else "Tokyo (Live CCTV)"
        return name or "Test Video"

state = SystemState()

# ── Load Models ─────────────────────────────────────────────────────────────
DETECT_MODEL_PATH = "yolov8n.pt"
print(f"[INIT] Loading YOLOv8n object detection model: {DETECT_MODEL_PATH}")
det_model = YOLO(DETECT_MODEL_PATH)

print("[INIT] Initializing DeepSORT tracker...")
tracker = DeepSort(
    max_age=60, n_init=3, 
    nms_max_overlap=0.7, max_cosine_distance=0.3
)

# ── Contact-Based Logic Engine (will be recreated per camera switch) ─────────
logic_engine: ContactDetector = None  # Created in capture_thread per source

# ── Confirmed-event log (in-memory, append-only per session) ─────────────────
incident_log: list = []

# ── Colour palette for bbox drawing ─────────────────────────────────────────
BBOX_COLORS = {
    2: (0, 200, 255),    # car       → cyan
    3: (0, 255, 128),    # bike      → green
    5: (255, 140, 0),    # bus       → orange
    7: (180, 0, 255),    # truck     → purple
}
CONTACT_COLOR = (0, 0, 255)    # Red bbox when in contact


def get_stream_url(source: str):
    if not str(source).startswith("http"):
        return source  # Local file path
    try:
        streams = streamlink.streams(source)
        for res in ["720p", "480p", "360p", "best"]:
            if res in streams:
                return streams[res].url
    except Exception as e:
        print(f"[STREAMLINK] Error: {e}")
    return None


def compute_iou(boxA, boxB):
    ix1 = max(boxA[0], boxB[0])
    iy1 = max(boxA[1], boxB[1])
    ix2 = min(boxA[2], boxB[2])
    iy2 = min(boxA[3], boxB[3])
    inter_w = max(0.0, ix2 - ix1)
    inter_h = max(0.0, iy2 - iy1)
    inter_area = inter_w * inter_h
    boxA_area = max(0.0, boxA[2] - boxA[0]) * max(0.0, boxA[3] - boxA[1])
    boxB_area = max(0.0, boxB[2] - boxB[0]) * max(0.0, boxB[3] - boxB[1])
    union_area = boxA_area + boxB_area - inter_area
    return inter_area / union_area if union_area > 0 else 0.0

# ── Vehicle extraction helper (DeepSORT Integration) ──────────────────────────
def get_tracker_input(results):
    """Convert YOLOv8 detections to tracker-compatible format, applying manual NMS for duplicate boxes."""
    detections = []
    if results is None or len(results) == 0:
        return detections

    r = results[0]
    if r.boxes is None or len(r.boxes) == 0:
        return detections

    boxes = r.boxes
    raw_dets = []
    
    for i in range(len(boxes)):
        cls_id = int(boxes.cls[i].item())
        if cls_id not in VEHICLE_CLASSES:
            continue
        
        conf = float(boxes.conf[i].item())
        if conf < 0.50:
            continue
            
        x1, y1, x2, y2 = boxes.xyxy[i].tolist()
        w, h = x2 - x1, y2 - y1
        raw_dets.append({
            'box': [x1, y1, w, h],
            'xyxy': [x1, y1, x2, y2],
            'conf': conf,
            'cls': cls_id
        })
        
    # Manual NMS: Dropping secondary boxes overlapping by > 0.7
    raw_dets.sort(key=lambda x: x['conf'], reverse=True)
    filtered_dets = []
    
    for d in raw_dets:
        is_duplicate = False
        for f in filtered_dets:
            if compute_iou(d['xyxy'], f['xyxy']) > 0.7:
                is_duplicate = True
                break
                
        if not is_duplicate:
            filtered_dets.append(d)
            
    for d in filtered_dets:
        detections.append((d['box'], d['conf'], d['cls']))
        
    return detections


# ── Frame annotation helper ──────────────────────────────────────────────────
def annotate_frame(
    frame: np.ndarray,
    vehicles: list[VehicleBox],
    display_status: str,
    status_color: tuple,
    stats: dict,
    history: dict,
) -> np.ndarray:
    out = frame.copy()
    h, w = out.shape[:2]

    # Draw contact pair indicator
    contact_pair_str = stats.get("pair", "none")
    contact_ids = set()
    if contact_pair_str != "none":
        try:
            contact_ids = {int(x) for x in contact_pair_str.split("-")}
        except ValueError:
            pass

    for vb in vehicles:
        in_contact = vb.track_id in contact_ids
        color = CONTACT_COLOR if in_contact else BBOX_COLORS.get(vb.class_id, (200, 200, 200))
        thickness = 3 if in_contact else 2
        
        # Bounding Box
        cv2.rectangle(out, (int(vb.x1), int(vb.y1)), (int(vb.x2), int(vb.y2)), color, thickness)
        
        # Trajectory Trail
        if vb.track_id in history:
            pts = history[vb.track_id]
            for i in range(1, len(pts)):
                cv2.line(out, (int(pts[i-1][0]), int(pts[i-1][1])), 
                         (int(pts[i][0]), int(pts[i][1])), color, 2)
        
        # Labels
        label = f"ID:{vb.track_id} {CLASS_NAMES.get(vb.class_id, 'veh')}"
        info = f"{vb.direction} | Spd:{vb.speed:.1f}"
        cv2.putText(out, label, (int(vb.x1), max(int(vb.y1) - 25, 15)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        cv2.putText(out, info, (int(vb.x1), max(int(vb.y1) - 5, 10)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

    # Overlay HUD
    HUD_X = 30
    source_label = stats.get("source_label", "Unknown")
    cv2.putText(out, f"Status: {display_status}", (HUD_X, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.0, status_color, 2)
    cv2.putText(out, f"Engine: {stats['state']}",  (HUD_X, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    
    cv2.putText(out, f"Source: {source_label}", (HUD_X, 125), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
    cv2.putText(out, f"Vehicles: {stats['vehicles']}", (HUD_X, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 2)
    cv2.putText(out, f"Streak: {stats['streak']}/{stats['required']}", (HUD_X, 195), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 2)
    cv2.putText(out, f"Pair: {stats['pair']}", (HUD_X, 230), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 2)
    cv2.putText(out, f"IoU: {stats['iou']} | Gap: {stats['gap']}", (HUD_X, 265), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 2)
    
    stat_label = "YES" if stats['stationary'] else "NO"
    cv2.putText(out, f"Slowing/Stat: {stat_label}", (HUD_X, 300), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 2)
    
    cv2.putText(out, "YOLOv8 + DeepSORT Analysis", (HUD_X, h - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

    # Red alert border if accident confirmed
    if display_status == "Accident Detected":
        cv2.rectangle(out, (0, 0), (w, h), (0, 0, 255), 15)

    return out


# ── Main capture + detection thread ─────────────────────────────────────────
def capture_thread():
    global state, logic_engine, tracker

    while not state.stop_event.is_set():
        # ── Wait for Authorization ───────────────────────────────────
        if not state.is_authorized:
            time.sleep(1)
            continue

        # ── Read camera config under lock ────────────────────────────────
        with state.lock:
            source      = state.camera_data.get("video_path")
            config_type = state.config_type
            state.source_changed = False

        if not source:
            time.sleep(1)
            continue

        # ── Create a new ContactDetector with the correct threshold ──────
        logic_engine = ContactDetector.for_source(source, config_type)

        # Reinitialise the tracker for a clean start on new source
        tracker = DeepSort(
            max_age=30, n_init=3,
            nms_max_overlap=1.0, max_cosine_distance=0.2,
        )

        stream_url = get_stream_url(source)
        if not stream_url:
            time.sleep(2)
            continue

        cap = cv2.VideoCapture(stream_url)
        print(f"[PROCESS] Started thread for: {source} "
              f"(type={config_type}, threshold={logic_engine.REQUIRED_CONTACT_FRAMES})")

        while cap.isOpened() and not state.stop_event.is_set():
            with state.lock:
                if state.source_changed:
                    break

            ret, frame = cap.read()
            if not ret:
                if state.mode == "SIMULATION":
                    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)  # Loop local videos
                    continue
                break

            # ── 1. Detection (YOLOv8) ────────────────────────────────────
            results = det_model.predict(
                frame, 
                verbose=False, 
                conf=0.50, 
                iou=0.45,
                classes=list(VEHICLE_CLASSES)
            )

            # ── 2. Tracking (DeepSORT) ───────────────────────────────────
            tracker_input = get_tracker_input(results)
            tracks = tracker.update_tracks(tracker_input, frame=frame)
            
            vehicles = []
            for track in tracks:
                if not track.is_confirmed():
                    continue
                
                track_id = track.track_id
                ltrb = track.to_ltrb() # Left, Top, Right, Bottom
                class_id = track.get_det_class()
                
                vehicles.append(VehicleBox(
                    track_id=int(track_id),
                    class_id=int(class_id),
                    x1=float(ltrb[0]), y1=float(ltrb[1]),
                    x2=float(ltrb[2]), y2=float(ltrb[3]),
                    confidence=track.get_det_conf() or 1.0
                ))

            # ── 3. Logic Engine ──────────────────────────────────────────
            is_confirmed = logic_engine.update(vehicles)
            stats        = logic_engine.get_stats()
            history      = logic_engine.get_history()

            # ── 4. Build HUD Status ──────────────────────────────────────
            engine_state = stats["state"]
            with state.lock:
                current_display = state.status

            if is_confirmed or current_display == "Accident Detected":
                display_status = "Accident Detected"
                status_color   = (0, 0, 255)
            elif engine_state == ContactDetector.STATE_BUILDING:
                display_status = "Monitoring..."
                status_color   = (0, 165, 255)
            elif engine_state == ContactDetector.STATE_VALIDATING:
                display_status = "Validating Collision..."
                status_color   = (0, 200, 255)
            else:
                display_status = "Safe"
                status_color   = (0, 220, 0)

            # ── 5. Annotate ───────────────────────────────────────────────
            annotated_frame = annotate_frame(frame, vehicles, display_status, status_color, stats, history)

            # ── 6. State update + alerting ───────────────────────────────────
            with state.lock:
                if is_confirmed:
                    state.status   = "Accident Detected"
                    current_time   = time.time()
                    event_time_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(current_time))
                    cam_name       = state.camera_data.get("name", "Unknown")

                    # Log event
                    incident_log.insert(0, {
                        "timestamp":       event_time_str,
                        "status":          "Accident Detected",
                        "camera":          cam_name,
                        "pair":            stats["pair"],
                        "streak":          stats["streak"],
                        "threshold":       stats["required"],
                        "source_type":     stats["source_type"],
                        "source_label":    stats["source_label"],
                        "iou":             stats["iou"],
                    })
                    print(f"[LOG] {event_time_str} | Accident Confirmed: {stats['pair']} | "
                          f"Source: {stats['source_label']} | "
                          f"Threshold: {stats['required']} frames")

                    # Email alert (with 60-second cooldown)
                    if current_time > state.cooldown_until:
                        print(f"[ALERT] Sending DeepSORT-verified accident alert for '{cam_name}'")
                        _, buffer = cv2.imencode(".jpg", annotated_frame)
                        threading.Thread(
                            target=send_accident_alert,
                            args=(buffer.tobytes(), cam_name, 0.0, event_time_str),
                            kwargs={"extra_info": {
                                "pair":         stats["pair"],
                                "streak":       stats["streak"],
                                "iou":          stats["iou"],
                                "tracker":      "YOLOv8 + DeepSORT",
                                "source_label": stats["source_label"],
                                "source_type":  stats["source_type"],
                                "threshold":    stats["required"],
                                "location":     state.location,
                            }},
                        ).start()
                        state.cooldown_until = current_time + 60
                    else:
                        remaining = int(state.cooldown_until - current_time)
                        print(f"[ALERT] Cooldown active ({remaining}s remaining)")

                elif display_status not in ("Accident Detected",):
                    state.status = display_status

                state.frame = annotated_frame

            if state.mode == "SIMULATION":
                time.sleep(0.01)

        cap.release()
        if not state.stop_event.is_set():
            print(f"[PROCESS] Stream closed: {source}")
    
    print("[PROCESS] Capture thread terminating...")


# ── API Routes ───────────────────────────────────────────────────────────────

@app.get("/status")
def get_status():
    stats = logic_engine.get_stats() if logic_engine else {}
    return JSONResponse(content={
        "status":           state.status,
        "camera":           state.camera_data.get("name"),
        "mode":             "YOLOv8 + DeepSORT",
        "engine_state":     stats.get("state", "INIT"),
        "streak":           stats.get("streak", 0),
        "required":         stats.get("required", 0),
        "pair":             stats.get("pair", "none"),
        "vehicles":         stats.get("vehicles", 0),
        "iou":              stats.get("iou", 0),
        "gap":              stats.get("gap", 0),
        "stationary":       stats.get("stationary", False),
        "source_type":      stats.get("source_type", "unknown"),
        "source_label":     stats.get("source_label", "Unknown"),
        "coords":           state.camera_data.get("coords"),
    })


@app.get("/incidents")
def get_incidents():
    return JSONResponse(content={"events": incident_log})

@app.post("/incident")
def add_manual_incident(data: dict):
    """Manually add an incident to the log."""
    new_event = {
        "timestamp":    time.strftime("%Y-%m-%d %H:%M:%S"),
        "status":       data.get("status", "Manual Alert"),
        "camera":       data.get("camera", "Operator Log"),
        "source_label": data.get("source", "Manual Input"),
        "pair":         data.get("pair", "N/A"),
    }
    incident_log.insert(0, new_event)
    return {"status": "success", "event": new_event}

@app.post("/login")
def login(data: dict):
    # Fixed login for simplicity as requested
    email = data.get("email")
    password = data.get("password")
    if email == "admin@guardian.ai" and password == "admin123":
        state.is_authorized = True
        print("[AUTH] User logged in. Starting AI processing...")
        return JSONResponse(content={"status": "success", "token": "mock-jwt-token"})
    return JSONResponse(content={"status": "error", "message": "Invalid credentials"}, status_code=401)

@app.post("/logout")
def logout():
    state.is_authorized = False
    print("[AUTH] User logged out. Suspending AI processing...")
    # Trigger source change logic to break the current inner loop if active
    with state.lock:
        state.source_changed = True 
    return {"status": "success"}

@app.post("/clear_incidents")
def clear_incidents():
    global incident_log
    incident_log = []
    return {"message": "Incident log cleared"}

@app.get("/logs")
def get_logs():
    return JSONResponse(content={"events": incident_log})


@app.get("/cameras")
def get_cameras():
    config_path = os.path.join(os.getcwd(), "camera_config.json")
    if os.path.exists(config_path):
        with open(config_path, "r") as f:
            return json.load(f)
    return {}


@app.post("/switch/{camera_id}")
def switch_camera(camera_id: str):
    state.set_camera(camera_id)
    return {"message": f"Switched to {camera_id}"}


@app.get("/video_feed")
def video_feed():
    def generate():
        # Create a static "Loading..." frame
        loading_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        cv2.putText(loading_frame, "CONNECTING TO CAMERA...", (100, 240), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)
        cv2.putText(loading_frame, "Initializing AI models. Please wait.", (100, 280), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        _, loading_buffer = cv2.imencode(".jpg", loading_frame)
        loading_bytes = loading_buffer.tobytes()

        while not state.stop_event.is_set():
            frame_bytes = None
            with state.lock:
                if state.is_authorized:
                    if state.frame is not None:
                        ret, buffer = cv2.imencode(".jpg", state.frame)
                        if ret:
                            frame_bytes = buffer.tobytes()
                    else:
                        # Fallback to loading frame if AI hasn't produced a frame yet
                        frame_bytes = loading_bytes
            
            if frame_bytes:
                yield (b"--frame\r\n"
                       b"Content-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n")
            
            time.sleep(1 / 20)
        
        print("[PROCESS] Video stream generator stopped.")

    return StreamingResponse(generate(), media_type="multipart/x-mixed-replace; boundary=frame")


# ── Start ───────────────────────────────────────────────────────────────────
threading.Thread(target=capture_thread, daemon=True).start()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
