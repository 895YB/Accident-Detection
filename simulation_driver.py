import cv2
import os
import json
import time
import threading
from ultralytics import YOLO
from dotenv import load_dotenv

# Internal modules
from backend.accident_logic import AccidentDetector
from backend.email_sender import send_accident_alert

load_dotenv()

class AccidentSimulator:
    def __init__(self, video_path, camera_id="CAM_001"):
        self.video_path = video_path
        self.camera_id = camera_id
        self.config = self._load_config()
        self.camera_data = self.config.get(camera_id, {})
        
        print(f"--- SIMULATION INITIALIZED ---")
        print(f"Camera: {self.camera_data.get('name', 'Unknown')}")
        print(f"Video Source: {video_path}")
        
        # Load models
        self.model = YOLO("yolov8n.pt")
        self.logic_engine = AccidentDetector()
        
        self.is_running = False
        self.cooldown = 0
        self.accident_frames_buffer = [] # Store frames for clip saving

    def _load_config(self):
        config_path = os.path.join(os.getcwd(), "camera_config.json")
        if os.path.exists(config_path):
            with open(config_path, "r") as f:
                return json.load(f)
        return {}

    def save_incident_clip(self, frames, timestamp):
        if not frames:
            return
        
        if not os.path.exists("detected_accidents"):
            os.makedirs("detected_accidents")
            
        filename = f"detected_accidents/incident_{timestamp.replace(':', '-')}.mp4"
        h, w, _ = frames[0].shape
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(filename, fourcc, 20.0, (w, h))
        
        for frame in frames:
            out.write(frame)
        out.release()
        print(f"[SIMULATION] Incident clip saved: {filename}")
        return filename

    def run(self, auto_trigger=False):
        cap = cv2.VideoCapture(self.video_path)
        if not cap.isOpened():
            print(f"Error: Could not open {self.video_path}")
            return

        frame_count = 0
        self.is_running = True
        
        print("\n[SIMULATION] Starting video processing... Press 'q' to quit.")
        
        while cap.isOpened() and self.is_running:
            ret, frame = cap.read()
            if not ret:
                print("[SIMULATION] End of video reached.")
                break
                
            frame_count += 1
            
            # 1. Object Tracking
            results = self.model.track(
                frame, 
                persist=True, 
                classes=[2, 3, 5, 7], 
                conf=0.4, 
                verbose=False
            )
            
            annotated_frame = results[0].plot()
            
            # 2. Extract tracks for logic engine
            tracks = []
            if results[0].boxes.id is not None:
                boxes = results[0].boxes.xyxy.cpu().numpy()
                ids = results[0].boxes.id.int().cpu().tolist()
                for box, track_id in zip(boxes, ids):
                    tracks.append({"id": track_id, "box": box})
            
            # 3. Detect Accident
            is_accident = self.logic_engine.update(frame_count, tracks)
            
            # Manual trigger simulation (shortcut for testing)
            if auto_trigger and frame_count == 100: # Force an accident at frame 100 for testing
                 is_accident = True
            
            if is_accident:
                # Visual Alert
                cv2.rectangle(annotated_frame, (0, 0), (annotated_frame.shape[1], annotated_frame.shape[0]), (0, 0, 255), 10)
                cv2.putText(annotated_frame, "ACCIDENT DETECTED", (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 2, (0, 0, 255), 5)
                
                if self.cooldown == 0:
                    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
                    print(f"\n[!!!] ACCIDENT DETECTED AT {timestamp}")
                    
                    # Encode image for email
                    _, buffer = cv2.imencode('.jpg', annotated_frame)
                    
                    # Save a clip of the last 60 frames (approx 3 seconds)
                    # For simulation simplicity, we just save the current frame + next 30 in a thread
                    clip_thread = threading.Thread(target=self.save_incident_clip, args=(self.accident_frames_buffer[-60:], timestamp))
                    clip_thread.start()
                    
                    # Send alert with location data
                    threading.Thread(target=send_accident_alert, args=(buffer.tobytes(), self.camera_data, None, timestamp)).start()
                    
                    self.cooldown = 200 # prevent multiple alerts for the same incident
            else:
                self.cooldown = max(0, self.cooldown - 1)
                cv2.putText(annotated_frame, "SCANNING: SAFE", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

            # Circular buffer for clip saving
            self.accident_frames_buffer.append(frame.copy())
            if len(self.accident_frames_buffer) > 100:
                self.accident_frames_buffer.pop(0)

            # Show window
            cv2.imshow('Accident Detection Simulation', annotated_frame)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                self.is_running = False
                break

        cap.release()
        cv2.destroyAllWindows()
        print("[SIMULATION] Stopped.")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", type=str, default="sample_traffic.mp4")
    parser.add_argument("--cam", type=str, default="CAM_001")
    parser.add_argument("--trigger", action="store_true", help="Force trigger at frame 100")
    args = parser.parse_args()
    
    sim = AccidentSimulator(args.video, args.cam)
    sim.run(auto_trigger=args.trigger)
