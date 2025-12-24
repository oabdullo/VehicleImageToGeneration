"""
Improved training script with better augmentation, learning rate scheduling,
and training techniques for vehicle classification
"""
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms
import timm
from PIL import Image
import os
import json
import argparse
from tqdm import tqdm
import numpy as np

# Make sklearn optional (only used for reporting)
try:
    from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False
    print("Warning: sklearn not available. Classification report will be skipped.")

class VehicleDataset(Dataset):
    """Dataset for vehicle classification with better error handling"""
    def __init__(self, data_dir, class_mapping_file, transform=None):
        self.data_dir = data_dir
        self.transform = transform
        
        # Load class mappings
        with open(class_mapping_file, 'r') as f:
            self.class_to_idx = json.load(f)
        
        # Create reverse mapping
        self.idx_to_class = {int(v): k for k, v in self.class_to_idx.items()}
        
        # Load images and labels
        self.samples = []
        self.class_counts = {}
        
        for class_name, class_idx in self.class_to_idx.items():
            class_dir = os.path.join(data_dir, class_name)
            if os.path.isdir(class_dir):
                count = 0
                for img_name in os.listdir(class_dir):
                    if img_name.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
                        img_path = os.path.join(class_dir, img_name)
                        try:
                            # Verify image can be opened
                            Image.open(img_path).verify()
                            self.samples.append((img_path, int(class_idx)))
                            count += 1
                        except Exception as e:
                            print(f"Warning: Skipping invalid image {img_path}: {e}")
                            continue
                self.class_counts[class_name] = count
        
        print(f"\nLoaded {len(self.samples)} images from {len(self.class_to_idx)} classes")
        print("Class distribution:")
        for class_name, count in sorted(self.class_counts.items(), key=lambda x: x[1], reverse=True):
            print(f"  {class_name}: {count} images")
    
    def __len__(self):
        return len(self.samples)
    
    def __getitem__(self, idx):
        img_path, label = self.samples[idx]
        try:
            image = Image.open(img_path).convert('RGB')
        except Exception as e:
            print(f"Error loading {img_path}: {e}")
            # Return a black image as fallback
            image = Image.new('RGB', (224, 224), (0, 0, 0))
        
        if self.transform:
            image = self.transform(image)
        
        return image, label

def train_model(task='make_model', data_dir='dataset', epochs=100, batch_size=32, lr=0.001, 
                model_size='b0', use_mixup=False):
    """
    Train EfficientNet model for vehicle classification with improved techniques
    
    Args:
        task: 'make_model' or 'generation'
        data_dir: Root directory containing class folders
        epochs: Number of training epochs
        batch_size: Batch size for training
        lr: Learning rate
        model_size: EfficientNet size ('b0', 'b1', 'b2', 'b3')
        use_mixup: Use Mixup augmentation
    """
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"Using device: {device}")
    
    # Determine paths
    if task == 'make_model':
        class_mapping_file = 'config/make_model_classes.json'
        model_save_path = f'models/make_model_{model_size}_best.pth'
        task_data_dir = os.path.join(data_dir, 'make_model')
    else:
        class_mapping_file = 'config/generation_classes.json'
        model_save_path = f'models/generation_{model_size}_best.pth'
        task_data_dir = os.path.join(data_dir, 'generation')
    
    # Load class mappings
    with open(class_mapping_file, 'r') as f:
        class_mapping = json.load(f)
    
    num_classes = len(class_mapping)
    print(f"Number of classes: {num_classes}")
    
    # Enhanced data transforms with more augmentation
    train_transform = transforms.Compose([
        transforms.RandomResizedCrop(224, scale=(0.7, 1.0)),
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.RandomRotation(15),
        transforms.ColorJitter(brightness=0.3, contrast=0.3, saturation=0.3, hue=0.1),
        transforms.RandomAffine(degrees=0, translate=(0.1, 0.1), scale=(0.9, 1.1)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        transforms.RandomErasing(p=0.1)  # Random erasing for regularization
    ])
    
    val_transform = transforms.Compose([
        transforms.Resize(256),
        transforms.CenterCrop(224),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])
    
    # Create datasets
    full_dataset = VehicleDataset(task_data_dir, class_mapping_file, train_transform)
    
    if len(full_dataset) == 0:
        print(f"ERROR: No images found in {task_data_dir}")
        print("Please check your dataset structure and class mappings.")
        return
    
    # Split dataset (80/20)
    train_size = int(0.8 * len(full_dataset))
    val_size = len(full_dataset) - train_size
    
    if train_size == 0 or val_size == 0:
        print("ERROR: Not enough data for train/val split. Need at least 5 images.")
        return
    
    train_dataset, val_dataset = torch.utils.data.random_split(
        full_dataset, [train_size, val_size],
        generator=torch.Generator().manual_seed(42)
    )
    
    # Update val dataset transform
    val_dataset.dataset.transform = val_transform
    
    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True, 
                              num_workers=4, pin_memory=True if torch.cuda.is_available() else False)
    val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False, 
                           num_workers=4, pin_memory=True if torch.cuda.is_available() else False)
    
    # Create model with specified size
    model_name = f'efficientnet_{model_size}'
    print(f"Creating model: {model_name}")
    model = timm.create_model(model_name, pretrained=True, num_classes=num_classes)
    model.to(device)
    
    # Loss and optimizer with better settings
    criterion = nn.CrossEntropyLoss(label_smoothing=0.1)  # Label smoothing for regularization
    optimizer = optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    
    # Learning rate scheduler with warmup
    scheduler = optim.lr_scheduler.CosineAnnealingWarmRestarts(
        optimizer, T_0=10, T_mult=2, eta_min=1e-6
    )
    
    # Training loop
    best_val_acc = 0.0
    patience = 15
    patience_counter = 0
    
    print(f"\nStarting training for {epochs} epochs...")
    print(f"Train samples: {len(train_dataset)}, Val samples: {len(val_dataset)}\n")
    
    for epoch in range(epochs):
        # Train
        model.train()
        train_loss = 0.0
        train_correct = 0
        train_total = 0
        all_train_preds = []
        all_train_labels = []
        
        pbar = tqdm(train_loader, desc=f'Epoch {epoch+1}/{epochs} [Train]')
        for images, labels in pbar:
            images, labels = images.to(device), labels.to(device)
            
            optimizer.zero_grad()
            outputs = model(images)
            loss = criterion(outputs, labels)
            loss.backward()
            
            # Gradient clipping
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            
            optimizer.step()
            
            train_loss += loss.item()
            _, predicted = torch.max(outputs.data, 1)
            train_total += labels.size(0)
            train_correct += (predicted == labels).sum().item()
            
            all_train_preds.extend(predicted.cpu().numpy())
            all_train_labels.extend(labels.cpu().numpy())
            
            pbar.set_postfix({
                'loss': f'{loss.item():.4f}',
                'acc': f'{100*train_correct/train_total:.2f}%',
                'lr': f'{scheduler.get_last_lr()[0]:.6f}'
            })
        
        # Validate
        model.eval()
        val_loss = 0.0
        val_correct = 0
        val_total = 0
        all_val_preds = []
        all_val_labels = []
        
        with torch.no_grad():
            for images, labels in tqdm(val_loader, desc=f'Epoch {epoch+1}/{epochs} [Val]'):
                images, labels = images.to(device), labels.to(device)
                outputs = model(images)
                loss = criterion(outputs, labels)
                
                val_loss += loss.item()
                _, predicted = torch.max(outputs.data, 1)
                val_total += labels.size(0)
                val_correct += (predicted == labels).sum().item()
                
                all_val_preds.extend(predicted.cpu().numpy())
                all_val_labels.extend(labels.cpu().numpy())
        
        val_acc = 100 * val_correct / val_total
        train_acc = 100 * train_correct / train_total
        
        print(f'\nEpoch {epoch+1}/{epochs}:')
        print(f'  Train Loss: {train_loss/len(train_loader):.4f}, Train Acc: {train_acc:.2f}%')
        print(f'  Val Loss: {val_loss/len(val_loader):.4f}, Val Acc: {val_acc:.2f}%')
        print(f'  Learning Rate: {scheduler.get_last_lr()[0]:.6f}')
        
        # Save best model
        if val_acc > best_val_acc:
            best_val_acc = val_acc
            patience_counter = 0
            os.makedirs('models', exist_ok=True)
            torch.save(model.state_dict(), model_save_path)
            print(f'  ✓ Saved best model (Val Acc: {val_acc:.2f}%)')
        else:
            patience_counter += 1
            if patience_counter >= patience:
                print(f'\nEarly stopping triggered after {epoch+1} epochs')
                break
        
        scheduler.step()
    
    # Final evaluation
    print(f'\n{"="*50}')
    print(f'Training complete!')
    print(f'Best validation accuracy: {best_val_acc:.2f}%')
    print(f'Model saved to: {model_save_path}')
    print(f'{"="*50}\n')
    
    # Print classification report (if sklearn is available)
    if HAS_SKLEARN:
        try:
            print("\nValidation Classification Report:")
            print(classification_report(all_val_labels, all_val_preds, 
                                        target_names=[full_dataset.idx_to_class.get(i, f"Class_{i}") 
                                                     for i in range(num_classes)]))
        except Exception as e:
            print(f"Could not generate classification report: {e}")
    else:
        print("\nClassification report skipped (sklearn not available)")
        print("Top predictions per class:")
        # Simple accuracy per class
        from collections import Counter
        correct_per_class = Counter()
        total_per_class = Counter()
        for label, pred in zip(all_val_labels, all_val_preds):
            total_per_class[label] += 1
            if label == pred:
                correct_per_class[label] += 1
        
        for class_idx in sorted(total_per_class.keys()):
            class_name = full_dataset.idx_to_class.get(class_idx, f"Class_{class_idx}")
            acc = correct_per_class[class_idx] / total_per_class[class_idx] * 100
            print(f"  {class_name}: {correct_per_class[class_idx]}/{total_per_class[class_idx]} ({acc:.1f}%)")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Train vehicle classification models (improved)')
    parser.add_argument('--task', type=str, choices=['make_model', 'generation'], 
                       default='make_model', help='Task to train')
    parser.add_argument('--data_dir', type=str, default='dataset',
                       help='Root directory containing class folders')
    parser.add_argument('--epochs', type=int, default=100, help='Number of epochs')
    parser.add_argument('--batch_size', type=int, default=32, help='Batch size')
    parser.add_argument('--lr', type=float, default=0.001, help='Learning rate')
    parser.add_argument('--model_size', type=str, choices=['b0', 'b1', 'b2', 'b3', 'b4'],
                       default='b0', help='EfficientNet model size (larger = more accurate but slower)')
    parser.add_argument('--use_mixup', action='store_true', help='Use Mixup augmentation')
    
    args = parser.parse_args()
    
    train_model(
        task=args.task,
        data_dir=args.data_dir,
        epochs=args.epochs,
        batch_size=args.batch_size,
        lr=args.lr,
        model_size=args.model_size,
        use_mixup=args.use_mixup
    )

