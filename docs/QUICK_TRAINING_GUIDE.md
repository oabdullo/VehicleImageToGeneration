# Quick Training Guide - Improve Model Accuracy

## The Problem

Your models are using **pretrained ImageNet weights** which are NOT trained for vehicle classification. This is why accuracy is poor.

## Solution: Fine-tune on Vehicle Data

### Step 1: Collect Vehicle Images

You need images organized by class. Minimum recommendations:
- **Make/Model**: 50-100+ images per vehicle type
- **Generation**: 30-50+ images per generation

**Where to get images:**
- Web scraping (with permission)
- Public datasets (Stanford Cars, CompCars)
- Your own photos
- Image search APIs

### Step 2: Organize Your Dataset

Create this structure:

```
dataset/
├── make_model/
│   ├── Toyota_Prius/
│   │   ├── img1.jpg
│   │   ├── img2.jpg
│   │   └── ...
│   ├── Honda_Civic/
│   │   └── ...
│   └── ...
└── generation/
    ├── 1st_Generation/
    ├── 2nd_Generation/
    └── ...
```

**Use the helper script:**
```bash
# If your images are already organized
python prepare_dataset.py --source_dir my_images --output_dir dataset --task make_model

# Analyze your dataset
python prepare_dataset.py --analyze dataset/make_model

# Create class mapping automatically
python prepare_dataset.py --create_mapping dataset/make_model --task make_model
```

### Step 3: Update Class Mappings

Edit `make_model_classes.json` and `generation_classes.json` to match your actual classes, or let the script create them automatically.

### Step 4: Train the Models

**Basic training:**
```bash
python train_models_improved.py --task make_model --data_dir dataset --epochs 100
python train_models_improved.py --task generation --data_dir dataset --epochs 100
```

**Advanced training (better accuracy):**
```bash
# Use larger model (B1, B2, B3 for better accuracy)
python train_models_improved.py \
    --task make_model \
    --data_dir dataset \
    --epochs 150 \
    --batch_size 32 \
    --model_size b1 \
    --lr 0.0005
```

**Training options:**
- `--model_size`: b0 (fastest), b1, b2, b3, b4 (most accurate)
- `--epochs`: More epochs = better (but watch for overfitting)
- `--batch_size`: Adjust based on GPU memory (16, 32, 64)
- `--lr`: Learning rate (0.001 default, lower for fine-tuning)

### Step 5: Use Your Trained Models

Update `app.py`:

```python
classifier = VehicleClassifier(
    make_model_path='models/make_model_b1_best.pth',
    generation_model_path='models/generation_b1_best.pth',
    make_model_size='b1',
    generation_model_size='b1'
)
```

Or keep it flexible - the app will auto-detect trained models if they exist.

### Step 6: Test Your Models

```bash
python app.py
```

Upload test images and check the accuracy!

## Expected Results

| Dataset Size | Expected Accuracy |
|-------------|-------------------|
| 20-50 images/class | 40-60% |
| 50-100 images/class | 60-75% |
| 100-200 images/class | 75-85% |
| 200+ images/class | 85-95% |

## Tips for Better Accuracy

1. **More data = better accuracy** (most important!)
2. **Balanced classes** - similar number of images per class
3. **Quality images** - clear, well-lit, centered vehicles
4. **Diverse angles** - front, side, back, various angles
5. **Different conditions** - day, night, different weather
6. **Larger models** - Use B1, B2, or B3 instead of B0
7. **More epochs** - Train for 100-200 epochs
8. **Proper validation** - Use validation set to prevent overfitting

## Troubleshooting

**Low accuracy after training:**
- Check if you have enough data per class
- Verify class mappings are correct
- Try larger model (B1, B2, B3)
- Train for more epochs
- Check if images are properly labeled

**Out of memory:**
- Reduce batch size (--batch_size 16)
- Use smaller model (--model_size b0)
- Use CPU instead of GPU

**Model not loading:**
- Check model path is correct
- Verify model_size matches training size
- Ensure class mappings match training data

## Quick Start Example

```bash
# 1. Organize your images
python prepare_dataset.py --source_dir my_car_images --output_dir dataset --task make_model

# 2. Create class mapping
python prepare_dataset.py --create_mapping dataset/make_model --task make_model

# 3. Train
python train_models_improved.py --task make_model --data_dir dataset --epochs 100 --model_size b1

# 4. Run app (will auto-detect trained models)
python app.py
```

That's it! Your models should now be much more accurate.

