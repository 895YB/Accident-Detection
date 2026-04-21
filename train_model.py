import os
from ultralytics import YOLO

def main():
    print("Initializing YOLOv8 classification model...")
    # Load the pretrained classification model
    model = YOLO("yolov8n-cls.pt")
    
    # Define dataset path using absolute path
    dataset_path = os.path.abspath("yolo_dataset")
    print(f"Dataset path: {dataset_path}")
    
    # Train the model
    # Note: image size 224, epochs 50 as requested
    print("Starting training...")
    results = model.train(
        data=dataset_path,
        epochs=50,
        imgsz=224,
        project="runs",
        name="accident_detection",
        exist_ok=True
    )
    
    print("Training finished. Best model saved in 'runs/accident_detection/weights/best.pt'.")
    
if __name__ == "__main__":
    main()
