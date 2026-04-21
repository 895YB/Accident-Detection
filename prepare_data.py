import os
import shutil
import random
import kagglehub
import cv2
import albumentations as A
import glob

def setup_yolo_dirs(base_dir):
    for split in ['train', 'val']:
        for cls in ['accident', 'non_accident']:
            os.makedirs(os.path.join(base_dir, split, cls), exist_ok=True)

def apply_augmentations(image_path, save_dir, img_name):
    # Read the image
    img = cv2.imread(image_path)
    if img is None:
        return
        
    # Copy original to save_dir
    cv2.imwrite(os.path.join(save_dir, img_name), img)
    
    # Define augmentations as per user request
    # Horizontal flipping, brightness adjustment, contrast variation, Gaussian blur, noise addition
    transform_flip = A.HorizontalFlip(p=1.0)
    transform_bright_cont = A.RandomBrightnessContrast(brightness_limit=0.3, contrast_limit=0.3, p=1.0)
    transform_blur = A.GaussianBlur(blur_limit=(3, 7), p=1.0)
    transform_noise = A.GaussNoise(var_limit=(10.0, 50.0), p=1.0)
    
    # Apply and save individual augmentations
    base_name, ext = os.path.splitext(img_name)
    
    try:
        # Flip
        res_flip = transform_flip(image=img)
        cv2.imwrite(os.path.join(save_dir, f"{base_name}_flip{ext}"), res_flip['image'])
        
        # Brightness/Contrast
        res_bc = transform_bright_cont(image=img)
        cv2.imwrite(os.path.join(save_dir, f"{base_name}_bc{ext}"), res_bc['image'])
        
        # Blur
        res_blur = transform_blur(image=img)
        cv2.imwrite(os.path.join(save_dir, f"{base_name}_blur{ext}"), res_blur['image'])
        
        # Noise
        res_noise = transform_noise(image=img)
        cv2.imwrite(os.path.join(save_dir, f"{base_name}_noise{ext}"), res_noise['image'])
    except Exception as e:
        print(f"Error augmenting {image_path}: {e}")

def main():
    print("Downloading dataset...")
    path = kagglehub.dataset_download("ckay16/accident-detection-from-cctv-footage")
    print("Dataset downloaded to:", path)
    
    # Locate all images
    all_images = glob.glob(os.path.join(path, '**', '*.*'), recursive=True)
    valid_exts = {'.jpg', '.png', '.jpeg'}
    
    accident_imgs = []
    non_accident_imgs = []
    
    for img_path in all_images:
        if os.path.splitext(img_path)[1].lower() not in valid_exts:
            continue
            
        # Parse the directory name to determine class
        # Dataset typically has 'Accident' and 'Non Accident' folders
        parent_dir = os.path.basename(os.path.dirname(img_path)).lower()
        if 'non' in parent_dir:
            non_accident_imgs.append(img_path)
        elif 'accident' in parent_dir:
            accident_imgs.append(img_path)
            
    print(f"Found {len(accident_imgs)} accident images.")
    print(f"Found {len(non_accident_imgs)} non-accident images.")
    
    # Shuffle and split 80/20
    random.seed(42)
    random.shuffle(accident_imgs)
    random.shuffle(non_accident_imgs)
    
    split_acc = int(0.8 * len(accident_imgs))
    split_non_acc = int(0.8 * len(non_accident_imgs))
    
    train_acc = accident_imgs[:split_acc]
    val_acc = accident_imgs[split_acc:]
    
    train_non_acc = non_accident_imgs[:split_non_acc]
    val_non_acc = non_accident_imgs[split_non_acc:]
    
    target_base = "yolo_dataset"
    setup_yolo_dirs(target_base)
    
    print("Preparing training set (with augmentations)...")
    for idx, img_path in enumerate(train_acc):
        save_dir = os.path.join(target_base, 'train', 'accident')
        apply_augmentations(img_path, save_dir, f"acc_{idx}.jpg")
        
    for idx, img_path in enumerate(train_non_acc):
        save_dir = os.path.join(target_base, 'train', 'non_accident')
        apply_augmentations(img_path, save_dir, f"nonacc_{idx}.jpg")
        
    print("Preparing validation set (NO augmentations)...")
    for idx, img_path in enumerate(val_acc):
        save_dir = os.path.join(target_base, 'val', 'accident')
        img = cv2.imread(img_path)
        if img is not None:
            cv2.imwrite(os.path.join(save_dir, f"acc_{idx}.jpg"), img)
            
    for idx, img_path in enumerate(val_non_acc):
        save_dir = os.path.join(target_base, 'val', 'non_accident')
        img = cv2.imread(img_path)
        if img is not None:
            cv2.imwrite(os.path.join(save_dir, f"nonacc_{idx}.jpg"), img)
            
    print("Dataset preparation complete.")
    
if __name__ == "__main__":
    main()
