# Improving Vehicle Classification Accuracy

## Why Current Models Are Inaccurate

The current implementation uses **pretrained ImageNet weights** which are trained for general object classification (1000 classes like cats, dogs, objects), NOT for vehicle make/model/generation. This is why you're getting poor results.

## Solutions to Improve Accuracy

### Option 1: Fine-tune on Vehicle Dataset (Recommended)

This is the most effective approach. You need to train the models on actual vehicle images.

#### Step 1: Prepare Your Dataset

Organize your images in this structure:

```
dataset/
├── make_model/
│   ├── Toyota_Prius/
│   │   ├── image1.jpg
│   │   ├── image2.jpg
│   │   └── ...
│   ├── Honda_Civic/
│   │   ├── image1.jpg
│   │   └── ...
│   └── ...
└── generation/
    ├── 1st_Generation/
    │   ├── image1.jpg
    │   └── ...
    ├── 2nd_Generation/
    │   └── ...
    └── ...
```

**Minimum Requirements:**
- At least 50-100 images per class for make/model
- At least 30-50 images per class for generation
- More data = better accuracy

#### Step 2: Update Class Mappings

Edit `make_model_classes.json` and `generation_classes.json` to match your actual classes.

#### Step 3: Train the Models

```bash
# Train make/model classifier
python train_models.py --task make_model --data_dir dataset --epochs 100 --batch_size 32

# Train generation classifier
python train_models.py --task generation --data_dir dataset --epochs 100 --batch_size 32
```

#### Step 4: Use Trained Models

Update `app.py` to load your trained models:

```python
classifier = VehicleClassifier(
    make_model_path='models/make_model_best.pth',
    generation_model_path='models/generation_best.pth'
)
```

### Option 2: Use Public Vehicle Datasets

#### Stanford Cars Dataset
- **196 classes** of cars
- Download: http://ai.stanford.edu/~jkrause/cars/car_dataset.html
- Use script: `download_stanford_cars.py` (see below)

#### CompCars Dataset
- Large-scale car dataset with make/model/year
- Download: http://mmlab.ie.cuhk.edu.hk/datasets/comp_cars/

#### Kaggle Datasets
- Search for "vehicle classification" or "car make model"
- Many free datasets available

### Option 3: Use Pre-trained Vehicle Models

Some pre-trained models exist on HuggingFace or other platforms. You can adapt them to your use case.

### Option 4: Data Augmentation

The training script already includes augmentation, but you can enhance it:
- More aggressive augmentation
- Mixup/CutMix techniques
- Advanced augmentation libraries (albumentations)

### Option 5: Better Model Architecture

- Use larger EfficientNet (B1, B2, B3) for better accuracy
- Use Vision Transformer (ViT) models
- Ensemble multiple models

## Quick Start: Training with Your Own Data

1. **Collect Images:**
   - Use web scraping (with permission)
   - Use public datasets
   - Take your own photos
   - Use image search APIs

2. **Organize Dataset:**
   ```bash
   python prepare_dataset.py --source_dir raw_images --output_dir dataset
   ```

3. **Train:**
   ```bash
   python train_models.py --task make_model --data_dir dataset --epochs 100
   ```

4. **Test:**
   ```bash
   python test_model.py --model_path models/make_model_best.pth --test_dir test_images
   ```

## Expected Results

- **Without fine-tuning:** ~5-10% accuracy (random guessing level)
- **With fine-tuning (100 images/class):** ~60-75% accuracy
- **With fine-tuning (500+ images/class):** ~85-95% accuracy
- **With large dataset + augmentation:** ~90-98% accuracy

## Tips for Better Accuracy

1. **More Data:** The single most important factor
2. **Balanced Classes:** Similar number of images per class
3. **Quality Images:** Clear, well-lit, centered vehicles
4. **Diverse Angles:** Front, side, back, various angles
5. **Different Conditions:** Day, night, different weather
6. **Proper Preprocessing:** Crop to vehicle, normalize properly
7. **Longer Training:** More epochs with proper learning rate schedule
8. **Validation:** Use validation set to prevent overfitting

