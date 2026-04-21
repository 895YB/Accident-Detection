import os
import cv2
import argparse
import numpy as np
import collections
from ultralytics import YOLO

def process_video(video_path, output_path="annotated_output.mp4", conf_thresh=0.95, det_thresh=0.5):
    # Path to your optimized classification weights
    model_path = os.path.join("runs", "classify", "runs", "accident_detection", "weights", "best.pt")
    if not os.path.exists(model_path):
        print(f"Error: Model weights not found at {model_path}.")
        return

    print("Loading AI Models (Classification & Tracking)...")
    # Load Accident Classification
    model_cls = YOLO(model_path)
    # Load Object Tracking 
    model_det = YOLO("yolov8n.pt")
    
    # Identify the accident class index
    names = model_cls.names
    accident_idx = next((k for k, v in names.items() if "non" not in v.lower() and "accident" in v.lower()), 0)

    # Initialize video capture
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"Error: Cannot open video file {video_path}")
        return

    # Video properties for writing the output
    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

    # Setup directories
    flagged_dir = "detected_accidents"
    os.makedirs(flagged_dir, exist_ok=True)

    # Statistics tracking
    accident_frames = 0
    non_accident_frames = 0
    frame_count = 0
    
    # Temporal Smoothing Window (approx 1 second of frames)
    window_length = int(fps) if fps > 0 else 30
    prob_history = collections.deque(maxlen=window_length)

    print("Processing video frames...")
    while True:
        ret, frame = cap.read()
        if not ret:
            break
            
        frame_count += 1
        
        # 1. Tracking Engine
        # Trace Car(2), Motorcycle(3), Bus(5), Truck(7)
        results_det = model_det.track(
            frame, 
            persist=True, 
            classes=[2, 3, 5, 7], 
            conf=det_thresh, 
            verbose=False,
            tracker="bytetrack.yaml" 
        )
        # Apply tracking bounding boxes onto the frame
        annotated_frame = results_det[0].plot()
        
        # 2. Classification Engine
        # Analyze the scene context natively behind the bounding boxes
        results_cls = model_cls.predict(frame, verbose=False)
        probs = results_cls[0].probs
        
        # Calculate raw probabilities
        raw_prob_acc = float(probs.data[accident_idx].cpu().numpy())
        
        # Temporal smoothing algorithm
        prob_history.append(raw_prob_acc)
        smooth_prob_acc = sum(prob_history) / len(prob_history)
        smooth_prob_non_acc = 1.0 - smooth_prob_acc
        
        # Classification Thresholding
        if smooth_prob_acc >= conf_thresh:
            label = "Accident"
            color = (0, 0, 255) # Red
            conf = smooth_prob_acc
            accident_frames += 1
            
            # Save the highlighted frame for analysis
            frame_filename = os.path.join(flagged_dir, f"accident_frame_{frame_count}.jpg")
            cv2.imwrite(frame_filename, annotated_frame)
        else:
            label = "Non-Accident"
            color = (0, 255, 0) # Green
            conf = smooth_prob_non_acc
            non_accident_frames += 1

        # Annotate overall accident status over the bounded frame
        text = f"{label} ({conf*100:.1f}%)"
        
        if label == "Accident":
            # Draw a thick prominent red border around the whole screen confirming the crisis
            cv2.rectangle(annotated_frame, (0, 0), (width, height), color, 15)
            
        cv2.putText(annotated_frame, text, (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.5, color, 3, cv2.LINE_AA)
        
        # Write to combined output video
        out.write(annotated_frame)
        
        if frame_count % 100 == 0:
            print(f"Processed {frame_count} frames...")

    cap.release()
    out.release()
    cv2.destroyAllWindows()

    print("\\n" + "="*40)
    print("        VIDEO INFERENCE SUMMARY     ")
    print("="*40)
    print(f"Total Frames Processed: {frame_count}")
    print(f"Frames classified as Accident (>{conf_thresh*100}%): {accident_frames}")
    print(f"Frames classified as Non-Accident: {non_accident_frames}")
    
    # Accident trigger logic
    if accident_frames >= 5:
        final_result = "ACCIDENT DETECTED"
    else:
        final_result = "NON-ACCIDENT"
        
    print(f"\\nFINAL VIDEO CLASSIFICATION: {final_result}")
    print("="*40)
    print(f"Annotated video saved to: {output_path}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Unified YOLOv8 System: Tracking & Classification")
    parser.add_argument("video_path", type=str, help="Path to input video file (e.g., cctv.mp4)")
    parser.add_argument("--out", type=str, default="annotated_output.mp4", help="Path to output video file")
    parser.add_argument("--thresh", type=float, default=0.95, help="Confidence threshold for accident detection")
    parser.add_argument("--det-thresh", type=float, default=0.5, help="Threshold for bounding boxes")
    args = parser.parse_args()
    
    process_video(args.video_path, args.out, args.thresh, args.det_thresh)
