"""
Two-stage vehicle classification system:
1. YOLOv8 for vehicle detection
2. EfficientNet for make/model classification
3. Generation classification
"""
import cv2
import numpy as np
from ultralytics import YOLO
import torch
import torch.nn as nn
from torchvision import transforms
import timm
from PIL import Image
import os
import json

class VehicleClassifier:
    def __init__(self, yolo_model_path='yolov8n.pt', make_model_path=None, generation_model_path=None,
                 make_model_size='b0', generation_model_size='b0'):
        """
        Initialize the vehicle classifier
        
        Args:
            yolo_model_path: Path to YOLOv8 model (will download if not exists)
            make_model_path: Path to fine-tuned make/model EfficientNet (optional)
            generation_model_path: Path to fine-tuned generation EfficientNet (optional)
            make_model_size: EfficientNet size for make/model ('b0', 'b1', 'b2', etc.)
            generation_model_size: EfficientNet size for generation ('b0', 'b1', 'b2', etc.)
        """
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        print(f"Using device: {self.device}")
        
        # Store model sizes
        self.make_model_size = make_model_size
        self.generation_model_size = generation_model_size
        
        # Load class mappings first (needed for model initialization)
        self.make_model_classes = self._load_class_mapping('config/make_model_classes.json')
        self.generation_classes = self._load_class_mapping('config/generation_classes.json')
        
        # Create reverse mappings (index -> class_name) for lookup
        self.make_model_idx_to_name = {int(v): k for k, v in self.make_model_classes.items()} if self.make_model_classes else {}
        self.generation_idx_to_name = {int(v): k for k, v in self.generation_classes.items()} if self.generation_classes else {}
        
        # Load YOLOv8 for vehicle detection
        print("Loading YOLOv8 detection model...")
        self.detector = YOLO(yolo_model_path)
        
        # Load or create make/model classifier
        print("Loading make/model classifier...")
        self.make_model_classifier = self._load_make_model_classifier(make_model_path)
        
        # Load or create generation classifier
        print("Loading generation classifier...")
        self.generation_classifier = self._load_generation_classifier(generation_model_path)
        
        # Image preprocessing
        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        ])
        
    def _load_make_model_classifier(self, model_path):
        """Load or create make/model EfficientNet classifier"""
        num_classes = len(self.make_model_classes) if self.make_model_classes else 100
        model_name = f'efficientnet_{self.make_model_size}'
        
        if model_path and os.path.exists(model_path):
            model = timm.create_model(model_name, pretrained=False, num_classes=num_classes)
            model.load_state_dict(torch.load(model_path, map_location=self.device))
            print(f"Loaded make/model model from {model_path}")
        else:
            # Use pretrained EfficientNet as base (will need fine-tuning)
            model = timm.create_model(model_name, pretrained=True, num_classes=num_classes)
            print(f"⚠️  Using pretrained EfficientNet-{self.make_model_size} for make/model (needs fine-tuning)")
            print("   Accuracy will be low. Train with train_models_improved.py for better results.")
        
        model.to(self.device)
        model.eval()
        return model
    
    def _load_generation_classifier(self, model_path):
        """Load or create generation EfficientNet classifier"""
        num_classes = len(self.generation_classes) if self.generation_classes else 20
        model_name = f'efficientnet_{self.generation_model_size}'
        
        if model_path and os.path.exists(model_path):
            model = timm.create_model(model_name, pretrained=False, num_classes=num_classes)
            model.load_state_dict(torch.load(model_path, map_location=self.device))
            print(f"Loaded generation model from {model_path}")
        else:
            # Use pretrained EfficientNet as base
            model = timm.create_model(model_name, pretrained=True, num_classes=num_classes)
            print(f"⚠️  Using pretrained EfficientNet-{self.generation_model_size} for generation (needs fine-tuning)")
            print("   Accuracy will be low. Train with train_models_improved.py for better results.")
        
        model.to(self.device)
        model.eval()
        return model
    
    def _load_class_mapping(self, filename, default=None):
        """Load class name mappings from JSON file"""
        if os.path.exists(filename):
            with open(filename, 'r') as f:
                return json.load(f)
        else:
            # Return default mappings if file doesn't exist
            if default:
                return {str(i): f"Class_{i}" for i in range(default)}
            return {}
    
    def detect_vehicle(self, image_path):
        """
        Stage 1: Detect vehicle in image using YOLOv8
        
        Returns:
            cropped vehicle image or None if no vehicle detected
        """
        results = self.detector(image_path, conf=0.25)
        
        # Filter for vehicle classes (COCO classes: car=2, truck=7, bus=5, motorcycle=3)
        vehicle_classes = [2, 3, 5, 7]
        
        for result in results:
            boxes = result.boxes
            for box in boxes:
                cls = int(box.cls[0])
                if cls in vehicle_classes:
                    # Extract bounding box
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    conf = float(box.conf[0])
                    
                    # Crop vehicle from image
                    img = cv2.imread(image_path)
                    if img is None:
                        img = Image.open(image_path)
                        img = np.array(img)
                        if len(img.shape) == 3 and img.shape[2] == 4:
                            img = cv2.cvtColor(img, cv2.COLOR_RGBA2RGB)
                        else:
                            img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
                    
                    h, w = img.shape[:2]
                    x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
                    x1, y1 = max(0, x1), max(0, y1)
                    x2, y2 = min(w, x2), min(h, y2)
                    
                    vehicle_crop = img[y1:y2, x1:x2]
                    
                    if vehicle_crop.size > 0:
                        return vehicle_crop, conf
        
        return None, 0.0
    
    def classify_make_model(self, vehicle_image):
        """
        Stage 2: Classify vehicle make and model using EfficientNet
        """
        # Convert to PIL Image
        if isinstance(vehicle_image, np.ndarray):
            vehicle_image = Image.fromarray(cv2.cvtColor(vehicle_image, cv2.COLOR_BGR2RGB))
        
        # Preprocess
        input_tensor = self.transform(vehicle_image).unsqueeze(0).to(self.device)
        
        # Predict
        with torch.no_grad():
            outputs = self.make_model_classifier(input_tensor)
            probabilities = torch.nn.functional.softmax(outputs[0], dim=0)
            top_prob, top_idx = torch.topk(probabilities, k=min(5, len(probabilities)))
        
        # Get class names
        results = []
        for prob, idx in zip(top_prob, top_idx):
            idx_val = idx.item()
            # Use reverse mapping to get class name from index
            class_name = self.make_model_idx_to_name.get(idx_val, f"Class_{idx_val}")
            results.append({
                'make_model': class_name,
                'confidence': float(prob.item())
            })
        
        return results
    
    def classify_generation(self, vehicle_image, make_model):
        """
        Stage 3: Classify vehicle generation using EfficientNet
        """
        # Convert to PIL Image
        if isinstance(vehicle_image, np.ndarray):
            vehicle_image = Image.fromarray(cv2.cvtColor(vehicle_image, cv2.COLOR_BGR2RGB))
        
        # Preprocess
        input_tensor = self.transform(vehicle_image).unsqueeze(0).to(self.device)
        
        # Predict
        with torch.no_grad():
            outputs = self.generation_classifier(input_tensor)
            probabilities = torch.nn.functional.softmax(outputs[0], dim=0)
            top_prob, top_idx = torch.topk(probabilities, k=min(3, len(probabilities)))
        
        # Get class names
        results = []
        for prob, idx in zip(top_prob, top_idx):
            idx_val = idx.item()
            # Use reverse mapping to get class name from index
            class_name = self.generation_idx_to_name.get(idx_val, f"Generation_{idx_val}")
            results.append({
                'generation': class_name,
                'confidence': float(prob.item())
            })
        
        return results
    
    def classify(self, image_path):
        """
        Complete pipeline: Detect -> Classify Make/Model -> Classify Generation
        
        Returns:
            Dictionary with detection and classification results
        """
        # Stage 1: Detect vehicle
        vehicle_crop, detection_conf = self.detect_vehicle(image_path)
        
        if vehicle_crop is None:
            return {
                'success': False,
                'error': 'No vehicle detected in image',
                'detection_confidence': 0.0
            }
        
        # Stage 2: Classify make/model
        make_model_results = self.classify_make_model(vehicle_crop)
        top_make_model = make_model_results[0] if make_model_results else None
        
        # Stage 3: Classify generation
        generation_results = self.classify_generation(vehicle_crop, top_make_model['make_model'] if top_make_model else None)
        top_generation = generation_results[0] if generation_results else None
        
        return {
            'success': True,
            'detection_confidence': float(detection_conf),
            'make_model': {
                'top_prediction': top_make_model,
                'all_predictions': make_model_results
            },
            'generation': {
                'top_prediction': top_generation,
                'all_predictions': generation_results
            }
        }
    
    def models_loaded(self):
        """Check if all models are loaded"""
        return {
            'detector': self.detector is not None,
            'make_model_classifier': self.make_model_classifier is not None,
            'generation_classifier': self.generation_classifier is not None
        }

