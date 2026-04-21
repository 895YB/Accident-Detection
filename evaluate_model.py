import os
import glob
import cv2
import numpy as np
from ultralytics import YOLO
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix

def evaluate_with_threshold():
    model_path = os.path.join("runs", "classify", "runs", "accident_detection", "weights", "best.pt")
    if not os.path.exists(model_path):
        print(f"Model not found at {model_path}!")
        return
        
    print(f"Loading model: {model_path}")
    model = YOLO(model_path)
    
    # Identify indices
    # model.names is typically something like {0: 'accident', 1: 'non_accident'}
    # It depends on how the directories were read. Since 'accident' is first alphabetically, it's usually 0.
    names = model.names
    print("Class names:", names)
    
    accident_idx = -1
    for k, v in names.items():
        if "non" not in v.lower() and "accident" in v.lower():
            accident_idx = k
            break
            
    if accident_idx == -1:
        # Fallback if names are confusing
        accident_idx = 0
        
    print(f"Index for 'accident' class is assumed to be: {accident_idx}")

    # Load validation data
    val_dir = os.path.join("yolo_dataset", "val")
    val_images = glob.glob(os.path.join(val_dir, "**", "*.*"), recursive=True)
    
    y_true = []
    y_prob_accident = []
    
    print(f"Evaluating on {len(val_images)} validation images...")
    
    for img_path in val_images:
        parent_dir = os.path.basename(os.path.dirname(img_path)).lower()
        
        # Ground truth
        is_accident = 1 if 'non' not in parent_dir and 'accident' in parent_dir else 0
        y_true.append(is_accident)
        
        # Inference
        results = model.predict(img_path, verbose=False)
        probs = results[0].probs
        
        # Get probability of 'accident' class
        prob_acc = float(probs.data[accident_idx].cpu().numpy())
        y_prob_accident.append(prob_acc)
        
    # We want HIGH RECALL for accidents. 
    # That means we want to detect as many accidents as possible, which implies a lower threshold for predicting 'accident'.
    # Default is 0.5. Let's evaluate at a few thresholds and print metrics.
    
    thresholds = [0.1, 0.3, 0.5, 0.7]
    y_true_arr = np.array(y_true)
    y_prob_arr = np.array(y_prob_accident)
    
    for thresh in thresholds:
        print(f"\\n--- Evaluation with Decision Threshold: {thresh} ---")
        y_pred = (y_prob_arr >= thresh).astype(int)
        
        acc = accuracy_score(y_true_arr, y_pred)
        prec = precision_score(y_true_arr, y_pred, zero_division=0)
        rec = recall_score(y_true_arr, y_pred, zero_division=0)
        f1 = f1_score(y_true_arr, y_pred, zero_division=0)
        cm = confusion_matrix(y_true_arr, y_pred)
        
        print(f"Accuracy:  {acc:.4f}")
        print(f"Precision: {prec:.4f}")
        print(f"Recall:    {rec:.4f}  <-- Optimization Focus")
        print(f"F1-score:  {f1:.4f}")
        print("Confusion Matrix:")
        print(cm)
        print("  (Row: True Class [0=Non-Acc, 1=Acc], Col: Pred Class)")
        
    print("\\nRecommended parameters for high recall in real-time inference:")
    print("Use threshold=0.3 to bias prediction towards accident when processing CCTV frames.")

if __name__ == "__main__":
    evaluate_with_threshold()
