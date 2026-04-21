import cv2
import argparse
from ultralytics import YOLO

def process_detection(video_path, output_path="tracked_output.mp4", conf_thresh=0.5):
    print("Initializing YOLOv8 Object Detection Tracking model...")
    # Loading the standard pre-trained detection model (yolov8n.pt)
    # This automatically downloads if you don't already have it cached locally
    model = YOLO("yolov8n.pt")
    
    # Initialize OpenCV specific video capture
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"Error: Cannot open video file {video_path}")
        return

    # Video properties for writing out
    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

    # COCO dataset class indices: 2=Car, 3=Motorcycle, 5=Bus, 7=Truck
    target_classes = [2, 3, 5, 7]
    frame_count = 0

    print(f"Tracking Vehicles in {video_path}...")
    while True:
        ret, frame = cap.read()
        if not ret:
            break
            
        frame_count += 1
        
        # We process the frame using model.track() to assign unique SORT tracking IDs natively
        # filter specific classes and drop any weak detections below the confidence bounding logic
        results = model.track(
            frame, 
            persist=True, 
            classes=target_classes, 
            conf=conf_thresh, 
            verbose=False,
            tracker="bytetrack.yaml" # ByteTrack is an optimized powerful YOLOv8 integrated tracking algo
        )
        
        # Use YOLO's built-in plotting mechanism to draw the heavy lifting of bounding boxes, 
        # labels, confidence scores, and IDs straight onto the OpenCV frame tensor!
        annotated_frame = results[0].plot()
        
        # Write out to the final encoded mp4
        out.write(annotated_frame)
        
        # Real-time console update per 100 frames so user knows it hasn't frozen
        if frame_count % 100 == 0:
            print(f"Processed {frame_count} frames...")

    cap.release()
    out.release()
    cv2.destroyAllWindows()
    
    print("\\n" + "="*40)
    print("      TRACKING INFERENCE COMPLETE     ")
    print("="*40)
    print(f"Total Frames Processed: {frame_count}")
    print(f"Vehicle tracked output saved securely to: {output_path}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="YOLOv8 Object Detection and Tracking for CCTV")
    parser.add_argument("video_path", type=str, help="Path to input video file (e.g., traffic.mp4)")
    parser.add_argument("--out", type=str, default="tracked_output.mp4", help="Path to output video file")
    parser.add_argument("--thresh", type=float, default=0.5, help="Confidence threshold for bounding box detection")
    args = parser.parse_args()
    
    process_detection(args.video_path, args.out, args.thresh)
