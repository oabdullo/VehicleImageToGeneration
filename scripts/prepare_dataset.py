"""
Script to help prepare and organize vehicle dataset
"""
import os
import shutil
import argparse
from pathlib import Path
from PIL import Image
import json

def validate_image(img_path):
    """Check if image is valid"""
    try:
        img = Image.open(img_path)
        img.verify()
        return True
    except:
        return False

def organize_dataset(source_dir, output_dir, task='make_model'):
    """
    Organize images into class folders
    
    Expected source structure:
    source_dir/
        Toyota_Prius/
            image1.jpg
            image2.jpg
        Honda_Civic/
            ...
    """
    source_path = Path(source_dir)
    output_path = Path(output_dir) / task
    
    if not source_path.exists():
        print(f"Error: Source directory {source_dir} does not exist")
        return
    
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Find all class folders
    class_folders = [d for d in source_path.iterdir() if d.is_dir()]
    
    if not class_folders:
        print(f"No class folders found in {source_dir}")
        print("Expected structure: source_dir/ClassName/image1.jpg")
        return
    
    total_images = 0
    valid_images = 0
    
    for class_folder in class_folders:
        class_name = class_folder.name
        dest_folder = output_path / class_name
        dest_folder.mkdir(exist_ok=True)
        
        # Copy images
        images = list(class_folder.glob('*.jpg')) + \
                 list(class_folder.glob('*.jpeg')) + \
                 list(class_folder.glob('*.png')) + \
                 list(class_folder.glob('*.webp'))
        
        for img_path in images:
            total_images += 1
            if validate_image(img_path):
                shutil.copy2(img_path, dest_folder / img_path.name)
                valid_images += 1
            else:
                print(f"Warning: Skipping invalid image {img_path}")
        
        print(f"Processed {class_name}: {len([i for i in images if validate_image(i)])} images")
    
    print(f"\nTotal: {valid_images}/{total_images} valid images copied")
    print(f"Dataset organized in: {output_path}")

def create_class_mapping(data_dir, output_file):
    """Create class mapping JSON from dataset structure"""
    data_path = Path(data_dir)
    
    if not data_path.exists():
        print(f"Error: Directory {data_dir} does not exist")
        return
    
    classes = sorted([d.name for d in data_path.iterdir() if d.is_dir()])
    class_mapping = {class_name: str(idx) for idx, class_name in enumerate(classes)}
    
    with open(output_file, 'w') as f:
        json.dump(class_mapping, f, indent=2)
    
    print(f"Created class mapping with {len(classes)} classes:")
    for class_name, idx in class_mapping.items():
        print(f"  {idx}: {class_name}")
    print(f"\nSaved to: {output_file}")

def analyze_dataset(data_dir):
    """Analyze dataset and show statistics"""
    data_path = Path(data_dir)
    
    if not data_path.exists():
        print(f"Error: Directory {data_dir} does not exist")
        return
    
    classes = [d for d in data_path.iterdir() if d.is_dir()]
    
    print(f"\nDataset Analysis: {data_dir}")
    print("=" * 50)
    
    total_images = 0
    class_stats = []
    
    for class_dir in classes:
        images = list(class_dir.glob('*.jpg')) + \
                 list(class_dir.glob('*.jpeg')) + \
                 list(class_dir.glob('*.png')) + \
                 list(class_dir.glob('*.webp'))
        
        valid_count = sum(1 for img in images if validate_image(img))
        total_images += valid_count
        class_stats.append((class_dir.name, valid_count))
    
    class_stats.sort(key=lambda x: x[1], reverse=True)
    
    print(f"Total classes: {len(class_stats)}")
    print(f"Total images: {total_images}")
    print(f"\nClass distribution:")
    for class_name, count in class_stats:
        print(f"  {class_name}: {count} images")
    
    if class_stats:
        min_count = min(count for _, count in class_stats)
        max_count = max(count for _, count in class_stats)
        avg_count = total_images / len(class_stats)
        print(f"\nStatistics:")
        print(f"  Min: {min_count} images/class")
        print(f"  Max: {max_count} images/class")
        print(f"  Avg: {avg_count:.1f} images/class")
        
        if min_count < 30:
            print(f"\n⚠️  Warning: Some classes have very few images (<30)")
            print("   Consider collecting more data for better accuracy")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Prepare vehicle classification dataset')
    parser.add_argument('--source_dir', type=str, help='Source directory with class folders')
    parser.add_argument('--output_dir', type=str, default='dataset', help='Output directory')
    parser.add_argument('--task', type=str, choices=['make_model', 'generation'], 
                       default='make_model', help='Task type')
    parser.add_argument('--create_mapping', type=str, help='Create class mapping for directory')
    parser.add_argument('--analyze', type=str, help='Analyze dataset directory')
    
    args = parser.parse_args()
    
    if args.analyze:
        analyze_dataset(args.analyze)
    elif args.create_mapping:
        output_file = 'make_model_classes.json' if args.task == 'make_model' else 'generation_classes.json'
        create_class_mapping(args.create_mapping, output_file)
    elif args.source_dir:
        organize_dataset(args.source_dir, args.output_dir, args.task)
    else:
        print("Please specify --source_dir, --create_mapping, or --analyze")
        print("\nExamples:")
        print("  # Organize dataset")
        print("  python prepare_dataset.py --source_dir raw_images --output_dir dataset --task make_model")
        print("\n  # Create class mapping")
        print("  python prepare_dataset.py --create_mapping dataset/make_model --task make_model")
        print("\n  # Analyze dataset")
        print("  python prepare_dataset.py --analyze dataset/make_model")

