"""
Training script for fine-tuning EfficientNet models
for vehicle make/model and generation classification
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

class VehicleDataset(Dataset):
    """Dataset for vehicle classification"""
    def __init__(self, data_dir, class_mapping_file, transform=None):
        self.data_dir = data_dir
        self.transform = transform
        
        # Load class mappings
        with open(class_mapping_file, 'r') as f:
            self.class_to_idx = json.load(f)
        
        # Create reverse mapping
        self.idx_to_class = {v: k for k, v in self.class_to_idx.items()}
        
        # Load images and labels
        self.samples = []
        for class_name, class_idx in self.class_to_idx.items():
            class_dir = os.path.join(data_dir, class_name)
            if os.path.isdir(class_dir):
                for img_name in os.listdir(class_dir):
                    if img_name.lower().endswith(('.png', '.jpg', '.jpeg')):
                        img_path = os.path.join(class_dir, img_name)
                        self.samples.append((img_path, int(class_idx)))
        
        print(f"Loaded {len(self.samples)} images from {len(self.class_to_idx)} classes")
    
    def __len__(self):
        return len(self.samples)
    
    def __getitem__(self, idx):
        img_path, label = self.samples[idx]
        image = Image.open(img_path).convert('RGB')
        
        if self.transform:
            image = self.transform(image)
        
        return image, label

def train_model(task='make_model', data_dir='dataset', epochs=50, batch_size=32, lr=0.001):
    """
    Train EfficientNet model for vehicle classification
    
    Args:
        task: 'make_model' or 'generation'
        data_dir: Root directory containing class folders
        epochs: Number of training epochs
        batch_size: Batch size for training
        lr: Learning rate
    """
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"Using device: {device}")
    
    # Determine paths
    if task == 'make_model':
        class_mapping_file = 'make_model_classes.json'
        model_save_path = 'models/make_model_best.pth'
        task_data_dir = os.path.join(data_dir, 'make_model')
    else:
        class_mapping_file = 'generation_classes.json'
        model_save_path = 'models/generation_best.pth'
        task_data_dir = os.path.join(data_dir, 'generation')
    
    # Load class mappings
    with open(class_mapping_file, 'r') as f:
        class_mapping = json.load(f)
    
    num_classes = len(class_mapping)
    print(f"Number of classes: {num_classes}")
    
    # Data transforms
    train_transform = transforms.Compose([
        transforms.RandomResizedCrop(224),
        transforms.RandomHorizontalFlip(),
        transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2, hue=0.1),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])
    
    val_transform = transforms.Compose([
        transforms.Resize(256),
        transforms.CenterCrop(224),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])
    
    # Create datasets (split train/val if needed)
    # For simplicity, using same directory for train/val
    # In production, split your data into train/val folders
    train_dataset = VehicleDataset(task_data_dir, class_mapping_file, train_transform)
    
    # Split dataset (80/20)
    train_size = int(0.8 * len(train_dataset))
    val_size = len(train_dataset) - train_size
    train_dataset, val_dataset = torch.utils.data.random_split(
        train_dataset, [train_size, val_size]
    )
    
    # Update val dataset transform
    val_dataset.dataset.transform = val_transform
    
    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True, num_workers=4)
    val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False, num_workers=4)
    
    # Create model
    model = timm.create_model('efficientnet_b0', pretrained=True, num_classes=num_classes)
    model.to(device)
    
    # Loss and optimizer
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)
    
    # Training loop
    best_val_acc = 0.0
    
    for epoch in range(epochs):
        # Train
        model.train()
        train_loss = 0.0
        train_correct = 0
        train_total = 0
        
        pbar = tqdm(train_loader, desc=f'Epoch {epoch+1}/{epochs} [Train]')
        for images, labels in pbar:
            images, labels = images.to(device), labels.to(device)
            
            optimizer.zero_grad()
            outputs = model(images)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()
            
            train_loss += loss.item()
            _, predicted = torch.max(outputs.data, 1)
            train_total += labels.size(0)
            train_correct += (predicted == labels).sum().item()
            
            pbar.set_postfix({
                'loss': f'{loss.item():.4f}',
                'acc': f'{100*train_correct/train_total:.2f}%'
            })
        
        # Validate
        model.eval()
        val_loss = 0.0
        val_correct = 0
        val_total = 0
        
        with torch.no_grad():
            for images, labels in tqdm(val_loader, desc=f'Epoch {epoch+1}/{epochs} [Val]'):
                images, labels = images.to(device), labels.to(device)
                outputs = model(images)
                loss = criterion(outputs, labels)
                
                val_loss += loss.item()
                _, predicted = torch.max(outputs.data, 1)
                val_total += labels.size(0)
                val_correct += (predicted == labels).sum().item()
        
        val_acc = 100 * val_correct / val_total
        train_acc = 100 * train_correct / train_total
        
        print(f'Epoch {epoch+1}/{epochs}:')
        print(f'  Train Loss: {train_loss/len(train_loader):.4f}, Train Acc: {train_acc:.2f}%')
        print(f'  Val Loss: {val_loss/len(val_loader):.4f}, Val Acc: {val_acc:.2f}%')
        
        # Save best model
        if val_acc > best_val_acc:
            best_val_acc = val_acc
            os.makedirs('models', exist_ok=True)
            torch.save(model.state_dict(), model_save_path)
            print(f'  ✓ Saved best model (Val Acc: {val_acc:.2f}%)')
        
        scheduler.step()
    
    print(f'\nTraining complete! Best validation accuracy: {best_val_acc:.2f}%')
    print(f'Model saved to: {model_save_path}')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Train vehicle classification models')
    parser.add_argument('--task', type=str, choices=['make_model', 'generation'], 
                       default='make_model', help='Task to train')
    parser.add_argument('--data_dir', type=str, default='dataset',
                       help='Root directory containing class folders')
    parser.add_argument('--epochs', type=int, default=50, help='Number of epochs')
    parser.add_argument('--batch_size', type=int, default=32, help='Batch size')
    parser.add_argument('--lr', type=float, default=0.001, help='Learning rate')
    
    args = parser.parse_args()
    
    train_model(
        task=args.task,
        data_dir=args.data_dir,
        epochs=args.epochs,
        batch_size=args.batch_size,
        lr=args.lr
    )

