# Training UI Guide

## Overview

The training UI allows you to build your vehicle classification dataset and train models directly through the web interface - no coding required!

## Accessing the Training Page

1. Start the application: `python app.py`
2. Navigate to `http://localhost:5000/train`
3. Or click the "🎓 Train Model" button on the main page

## Adding Training Images

### Step 1: Upload Image
- Click the upload area or drag and drop a vehicle image
- Supported formats: JPG, PNG, GIF, WebP
- Maximum file size: 16MB

### Step 2: Fill in Vehicle Details

**Required Fields:**
- **Make**: Vehicle manufacturer (e.g., "Toyota", "Honda", "Ford")
- **Model**: Vehicle model name (e.g., "Prius", "Civic", "F150")

**Optional Fields:**
- **Year**: Vehicle year (e.g., 2015, 2020)
- **Generation**: Generation name (e.g., "3rd Generation", "Pre-Facelift")

### Step 3: Submit
- Click "Add Training Image"
- The image will be automatically organized into the correct folders
- Class mappings will be updated automatically

## Training Data Statistics

The statistics section shows:
- **Total Images**: Number of training images collected
- **Make/Model Classes**: Number of unique make/model combinations
- **Generation Classes**: Number of unique generations
- **Class Distribution**: Breakdown of images per class

## Training the Models

### Step 1: Configure Training Parameters

- **Task**: Choose what to train
  - "Both" - Train both make/model and generation models
  - "Make/Model Only" - Train only make/model classifier
  - "Generation Only" - Train only generation classifier

- **Epochs**: Number of training iterations (10-200)
  - More epochs = better accuracy but longer training time
  - Recommended: 50-100 for initial training

- **Batch Size**: Images processed at once (8-128)
  - Larger = faster but needs more memory
  - Recommended: 32

- **Model Size**: Model complexity
  - B0: Fastest, least accurate
  - B1: Recommended balance
  - B2: Better accuracy
  - B3: Best accuracy, slowest

### Step 2: Start Training
- Click "Start Training"
- Confirm the training parameters
- Monitor progress in the status section

### Step 3: Wait for Completion
- Training progress is shown in real-time
- The models will automatically reload when training completes
- You'll see a success message when done

## Viewing Recent Images

The "Recent Training Images" section shows:
- Thumbnails of recently uploaded images
- Vehicle details (make, model, year, generation)
- Option to delete images if needed

## Tips for Best Results

1. **Collect Diverse Images**
   - Different angles (front, side, back)
   - Various lighting conditions
   - Different backgrounds
   - Multiple examples per vehicle type

2. **Minimum Requirements**
   - At least 10 images per class to start
   - 50-100+ images per class for good accuracy
   - More data = better results

3. **Consistent Labeling**
   - Use consistent naming (e.g., always "Toyota_Prius" not "Toyota Prius")
   - Be consistent with generation naming
   - Include year when available

4. **Quality Images**
   - Clear, well-lit images
   - Vehicle should be clearly visible
   - Avoid heavily edited or filtered images

5. **Balanced Dataset**
   - Try to have similar number of images per class
   - Avoid having one class with 1000 images and others with 10

## Workflow Example

1. **Collect 20-30 images** of different vehicles
2. **Upload them** through the training UI with correct labels
3. **Check statistics** to see your dataset distribution
4. **Start training** with default settings (50 epochs, B1 model)
5. **Test the model** on the main classifier page
6. **Add more images** for classes with low accuracy
7. **Retrain** with more epochs or larger model

## Troubleshooting

**Training won't start:**
- Check that you have at least 10 images
- Verify images are valid (not corrupted)
- Check console for error messages

**Low accuracy after training:**
- Add more training images (especially for misclassified classes)
- Train for more epochs
- Use a larger model (B2 or B3)
- Ensure images are properly labeled

**Images not showing in recent:**
- Refresh the page
- Check that images were saved correctly
- Verify file permissions

**Training takes too long:**
- Reduce number of epochs
- Use smaller model (B0 or B1)
- Reduce batch size if out of memory

## Next Steps

After training:
1. Test your model on the main classifier page
2. Identify classes with low accuracy
3. Add more training images for those classes
4. Retrain the model
5. Repeat until satisfied with accuracy

The more you train, the better your model gets!

