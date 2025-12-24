# Vehicle Classifier - Make, Model & Generation Detection

A two-stage machine learning system that detects vehicles in images and classifies their make, model, and generation using YOLOv8 and EfficientNet.

## Features

- **Stage 1: Vehicle Detection** - Uses YOLOv8 to detect vehicles in images
- **Stage 2: Make/Model Classification** - Uses EfficientNet to classify vehicle make and model
- **Stage 3: Generation Classification** - Uses EfficientNet to classify vehicle generation
- **Web UI** - Modern Material Design interface for uploading images and viewing results
- **Training Interface** - Web-based UI for collecting training data and training models

## Architecture

```
Image Upload
    ↓
YOLOv8 Detection (Vehicle Detection)
    ↓
EfficientNet Make/Model Classifier
    ↓
EfficientNet Generation Classifier
    ↓
Results Display
```

## Project Structure

```
PriusNotPrius/
├── app.py                      # Flask web application
├── vehicle_classifier.py       # Main classification pipeline
├── training_data_manager.py    # Training data collection manager
├── train_models_improved.py   # Model training script
├── config/                     # Configuration files
│   ├── make_model_classes.json
│   └── generation_classes.json
├── docs/                       # Documentation
│   ├── IMPROVE_ACCURACY.md
│   ├── QUICK_TRAINING_GUIDE.md
│   └── ...
├── scripts/                    # Utility scripts
│   ├── prepare_dataset.py
│   └── train_models.py
├── templates/                  # HTML templates
│   ├── index.html
│   └── train.html
├── static/                     # Static assets
│   ├── css/
│   │   ├── style.css
│   │   └── train.css
│   └── js/
│       ├── main.js
│       └── train.js
├── dataset/                    # Training data
│   ├── make_model/
│   └── generation/
├── models/                     # Trained models
└── uploads/                    # Temporary uploads
```

## Installation

### 1. Clone or navigate to the project directory

```bash
cd PriusNotPrius
```

### 2. Create a virtual environment (recommended)

```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Download YOLOv8 model (automatic)

The YOLOv8 model will be automatically downloaded on first run.

## Usage

### Running the Web Application

```bash
python app.py
```

Then open your browser and navigate to:
```
http://localhost:5000
```

### Using the API

You can also use the API directly:

```bash
curl -X POST -F "file=@your_image.jpg" http://localhost:5000/api/classify
```

## Training Models

### Using the Web Interface

1. Navigate to `/train` or click "Train Model" in the navigation
2. Upload vehicle images with make, model, year, and generation details
3. Once you have enough images (10+ recommended), click "Start Training"
4. Monitor training progress in real-time
5. Models will automatically reload when training completes

### Using the Command Line

```bash
# Train make/model classifier
python train_models_improved.py --task make_model --data_dir dataset --epochs 100 --model_size b1

# Train generation classifier
python train_models_improved.py --task generation --data_dir dataset --epochs 100 --model_size b1
```

## UI Framework

This project uses **Materialize CSS** (Material Design) for the user interface:
- Modern, responsive design
- Mobile-friendly
- Material Design components
- Smooth animations and transitions

## Model Details

### YOLOv8 (Detection)
- **Model**: YOLOv8n (nano version for speed)
- **Purpose**: Detect vehicles in images
- **Classes**: Car, Truck, Bus, Motorcycle (COCO dataset)
- **Confidence Threshold**: 0.25

### EfficientNet (Classification)
- **Model**: EfficientNet-B0/B1/B2/B3
- **Purpose**: Classify make/model and generation
- **Input Size**: 224x224
- **Pretrained**: ImageNet weights (fine-tune on your data)

## Customization

### Adding New Classes

1. **Make/Model Classes:**
   - Edit `config/make_model_classes.json`
   - Or add images through the training UI (auto-updates)

2. **Generation Classes:**
   - Edit `config/generation_classes.json`
   - Or add images through the training UI (auto-updates)

### Using Custom Models

To use your own trained models, they will be automatically detected if placed in the `models/` directory with the naming pattern:
- `models/make_model_{size}_best.pth`
- `models/generation_{size}_best.pth`

## Performance Notes

- **First Run**: Models will be downloaded automatically (may take a few minutes)
- **Inference Speed**: ~1-3 seconds per image on CPU, faster on GPU
- **Memory**: ~2-4GB RAM recommended
- **GPU**: Optional but recommended for faster inference and training

## Troubleshooting

### Model Download Issues
If YOLOv8 fails to download, it will download automatically on first use.

### Out of Memory Errors
- Use smaller YOLOv8 model: `yolov8n.pt` (nano)
- Reduce batch size in training scripts
- Use CPU if GPU memory is limited

### Classification Accuracy
- The pretrained models are generic and may not be accurate for specific vehicles
- Fine-tune on your own dataset for better results
- Use the training UI to collect data and train models

## Documentation

See the `docs/` directory for detailed guides:
- `IMPROVE_ACCURACY.md` - How to improve model accuracy
- `QUICK_TRAINING_GUIDE.md` - Quick start training guide
- `TRAINING_UI_GUIDE.md` - Using the training interface

## License

This project uses:
- YOLOv8 (Ultralytics) - AGPL-3.0
- EfficientNet (timm) - Apache 2.0
- Flask - BSD 3-Clause
- Materialize CSS - MIT

## Contributing

Feel free to submit issues and enhancement requests!
