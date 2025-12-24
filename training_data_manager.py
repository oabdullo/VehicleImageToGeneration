"""
Manages training data collection and organization
"""
import os
import json
import shutil
from pathlib import Path
from PIL import Image
from datetime import datetime

class TrainingDataManager:
    def __init__(self, base_dir='dataset'):
        self.base_dir = Path(base_dir)
        self.make_model_dir = self.base_dir / 'make_model'
        self.generation_dir = self.base_dir / 'generation'
        self.metadata_file = self.base_dir / 'training_metadata.json'
        
        # Create directories
        self.make_model_dir.mkdir(parents=True, exist_ok=True)
        self.generation_dir.mkdir(parents=True, exist_ok=True)
        
        # Load metadata
        self.metadata = self._load_metadata()
    
    def _load_metadata(self):
        """Load training metadata"""
        if self.metadata_file.exists():
            with open(self.metadata_file, 'r') as f:
                return json.load(f)
        return {
            'images': [],
            'class_counts': {},
            'last_updated': None
        }
    
    def _save_metadata(self):
        """Save training metadata"""
        self.metadata['last_updated'] = datetime.now().isoformat()
        with open(self.metadata_file, 'w') as f:
            json.dump(self.metadata, f, indent=2)
    
    def add_training_image(self, image_file, make, model, generation=None, year=None):
        """
        Add a training image with metadata
        
        Args:
            image_file: Uploaded file object
            make: Vehicle make (e.g., "Toyota")
            model: Vehicle model (e.g., "Prius")
            generation: Generation (e.g., "3rd_Generation")
            year: Year (e.g., "2015")
        
        Returns:
            dict with status and info
        """
        try:
            # Validate image
            img = Image.open(image_file)
            img.verify()
            image_file.seek(0)  # Reset file pointer
            
            # Create make_model class name
            make_model_class = f"{make}_{model}"
            if year:
                make_model_class = f"{make}_{model}_{year}"
            
            # Create generation class name
            generation_class = generation or "Unknown"
            if year and not generation:
                # Try to infer generation from year if not provided
                generation_class = f"{year}_Year"
            
            # Save make/model image
            make_model_class_dir = self.make_model_dir / make_model_class
            make_model_class_dir.mkdir(exist_ok=True)
            
            # Generate unique filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            # Get original extension or use jpg
            original_ext = os.path.splitext(image_file.filename)[1].lower() if hasattr(image_file, 'filename') else '.jpg'
            if original_ext not in ['.jpg', '.jpeg', '.png']:
                original_ext = '.jpg'
            filename = f"{timestamp}{original_ext}"
            make_model_path = make_model_class_dir / filename
            
            # Save image
            img = Image.open(image_file)
            img = img.convert('RGB')  # Ensure RGB
            img.save(make_model_path, 'JPEG', quality=95)
            image_file.seek(0)  # Reset for second save
            
            # Save generation image
            generation_class_dir = self.generation_dir / generation_class
            generation_class_dir.mkdir(exist_ok=True)
            generation_path = generation_class_dir / filename
            img.save(generation_path, 'JPEG', quality=95)
            
            # Update metadata
            image_record = {
                'filename': filename,
                'make': make,
                'model': model,
                'generation': generation,
                'year': year,
                'make_model_class': make_model_class,
                'generation_class': generation_class,
                'uploaded_at': datetime.now().isoformat()
            }
            self.metadata['images'].append(image_record)
            
            # Update class counts
            if make_model_class not in self.metadata['class_counts']:
                self.metadata['class_counts'][make_model_class] = 0
            self.metadata['class_counts'][make_model_class] += 1
            
            if generation_class not in self.metadata['class_counts']:
                self.metadata['class_counts'][generation_class] = 0
            self.metadata['class_counts'][generation_class] += 1
            
            self._save_metadata()
            
            # Update class mapping files
            self._update_class_mappings()
            
            return {
                'success': True,
                'message': 'Image added successfully',
                'make_model_class': make_model_class,
                'generation_class': generation_class,
                'total_images': len(self.metadata['images'])
            }
        
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def _update_class_mappings(self):
        """Update class mapping JSON files based on collected data"""
        # Update make_model_classes.json
        make_model_classes = {}
        idx = 0
        
        # Get unique make_model classes
        unique_classes = set()
        for img in self.metadata['images']:
            unique_classes.add(img['make_model_class'])
        
        for class_name in sorted(unique_classes):
            make_model_classes[class_name] = str(idx)
            idx += 1
        
        # Add "Other" class
        make_model_classes['Other'] = str(idx)
        
        os.makedirs('config', exist_ok=True)
        with open('config/make_model_classes.json', 'w') as f:
            json.dump(make_model_classes, f, indent=2)
        
        # Update generation_classes.json
        generation_classes = {}
        idx = 0
        
        # Get unique generation classes
        unique_gen_classes = set()
        for img in self.metadata['images']:
            unique_gen_classes.add(img['generation_class'])
        
        for class_name in sorted(unique_gen_classes):
            generation_classes[class_name] = str(idx)
            idx += 1
        
        # Add "Unknown" class
        generation_classes['Unknown'] = str(idx)
        
        with open('config/generation_classes.json', 'w') as f:
            json.dump(generation_classes, f, indent=2)
    
    def get_statistics(self):
        """Get training data statistics"""
        make_model_counts = {}
        generation_counts = {}
        
        for img in self.metadata['images']:
            mm_class = img['make_model_class']
            gen_class = img['generation_class']
            
            make_model_counts[mm_class] = make_model_counts.get(mm_class, 0) + 1
            generation_counts[gen_class] = generation_counts.get(gen_class, 0) + 1
        
        return {
            'total_images': len(self.metadata['images']),
            'make_model_classes': len(set(img['make_model_class'] for img in self.metadata['images'])),
            'generation_classes': len(set(img['generation_class'] for img in self.metadata['images'])),
            'make_model_counts': make_model_counts,
            'generation_counts': generation_counts,
            'last_updated': self.metadata.get('last_updated')
        }
    
    def get_recent_images(self, limit=10):
        """Get recently uploaded images"""
        recent = sorted(self.metadata['images'], 
                       key=lambda x: x['uploaded_at'], 
                       reverse=True)[:limit]
        return recent
    
    def delete_image(self, filename):
        """Delete a training image"""
        # Find and remove from metadata
        self.metadata['images'] = [img for img in self.metadata['images'] 
                                   if img['filename'] != filename]
        
        # Delete files
        for class_dir in [self.make_model_dir, self.generation_dir]:
            for subdir in class_dir.iterdir():
                if subdir.is_dir():
                    file_path = subdir / filename
                    if file_path.exists():
                        file_path.unlink()
        
        self._save_metadata()
        self._update_class_mappings()
        return {'success': True}

