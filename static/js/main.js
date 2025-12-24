// DOM elements
const uploadArea = document.getElementById('uploadArea');
const fileInput = document.getElementById('fileInput');
const previewSection = document.getElementById('previewSection');
const previewImage = document.getElementById('previewImage');
const removeBtn = document.getElementById('removeBtn');
const classifyBtn = document.getElementById('classifyBtn');
const resultsSection = document.getElementById('resultsSection');
const errorMessage = document.getElementById('errorMessage');

// Initialize Materialize components
document.addEventListener('DOMContentLoaded', function() {
    M.AutoInit();
});

// Event listeners
uploadArea.addEventListener('click', () => fileInput.click());
uploadArea.addEventListener('dragover', handleDragOver);
uploadArea.addEventListener('dragleave', handleDragLeave);
uploadArea.addEventListener('drop', handleDrop);
fileInput.addEventListener('change', handleFileSelect);
removeBtn.addEventListener('click', removeImage);
classifyBtn.addEventListener('click', classifyImage);

function handleDragOver(e) {
    e.preventDefault();
    uploadArea.classList.add('dragover');
}

function handleDragLeave(e) {
    e.preventDefault();
    uploadArea.classList.remove('dragover');
}

function handleDrop(e) {
    e.preventDefault();
    uploadArea.classList.remove('dragover');
    
    const files = e.dataTransfer.files;
    if (files.length > 0) {
        handleFile(files[0]);
    }
}

function handleFileSelect(e) {
    const file = e.target.files[0];
    if (file) {
        handleFile(file);
    }
}

function handleFile(file) {
    // Validate file type
    if (!file.type.startsWith('image/')) {
        M.toast({html: 'Please select an image file.', classes: 'red'});
        return;
    }
    
    // Validate file size (16MB max)
    if (file.size > 16 * 1024 * 1024) {
        M.toast({html: 'File size must be less than 16MB.', classes: 'red'});
        return;
    }
    
    // Hide error
    hideError();
    
    // Show preview
    const reader = new FileReader();
    reader.onload = (e) => {
        previewImage.src = e.target.result;
        previewSection.style.display = 'block';
        resultsSection.style.display = 'none';
        // Reinitialize materialbox for image zoom
        M.Materialbox.init(previewImage);
    };
    reader.readAsDataURL(file);
}

function removeImage() {
    previewSection.style.display = 'none';
    resultsSection.style.display = 'none';
    fileInput.value = '';
    previewImage.src = '';
    hideError();
}

function classifyImage() {
    const file = fileInput.files[0];
    if (!file) {
        M.toast({html: 'Please select an image first.', classes: 'orange'});
        return;
    }
    
    // Show loading state
    classifyBtn.disabled = true;
    const btnText = classifyBtn.querySelector('.btn-text');
    const loader = classifyBtn.querySelector('.preloader-wrapper');
    if (btnText) btnText.textContent = 'Classifying...';
    if (loader) loader.style.display = 'inline-block';
    hideError();
    resultsSection.style.display = 'none';
    
    // Create form data
    const formData = new FormData();
    formData.append('file', file);
    
    // Send request
    fetch('/api/classify', {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        // Hide loading state
        classifyBtn.disabled = false;
        if (btnText) btnText.textContent = 'Classify Vehicle';
        if (loader) loader.style.display = 'none';
        
        if (data.error) {
            showError(data.error);
        } else if (data.success) {
            displayResults(data);
        } else {
            showError('Classification failed. Please try again.');
        }
    })
    .catch(error => {
        // Hide loading state
        classifyBtn.disabled = false;
        if (btnText) btnText.textContent = 'Classify Vehicle';
        if (loader) loader.style.display = 'none';
        
        showError('Network error: ' + error.message);
    });
}

function displayResults(data) {
    // Display detection confidence
    const detectionConf = document.getElementById('detectionConf');
    if (detectionConf) {
        detectionConf.textContent = (data.detection_confidence * 100).toFixed(1) + '%';
    }
    
    // Display make/model results
    const makeModelResults = document.getElementById('makeModelResults');
    if (makeModelResults) {
        makeModelResults.innerHTML = '';
        
        if (data.make_model && data.make_model.all_predictions) {
            data.make_model.all_predictions.forEach((pred, index) => {
                const item = createPredictionItem(
                    pred.make_model,
                    pred.confidence,
                    index === 0
                );
                makeModelResults.appendChild(item);
            });
        }
    }
    
    // Display generation results
    const generationResults = document.getElementById('generationResults');
    if (generationResults) {
        generationResults.innerHTML = '';
        
        if (data.generation && data.generation.all_predictions) {
            data.generation.all_predictions.forEach((pred, index) => {
                const item = createPredictionItem(
                    pred.generation,
                    pred.confidence,
                    index === 0
                );
                generationResults.appendChild(item);
            });
        }
    }
    
    // Show results section
    if (resultsSection) {
        resultsSection.style.display = 'block';
        resultsSection.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
}

function createPredictionItem(name, confidence, isTop) {
    const item = document.createElement('li');
    item.className = 'collection-item' + (isTop ? ' blue lighten-5' : '');
    
    const nameSpan = document.createElement('span');
    nameSpan.className = 'title';
    nameSpan.textContent = name.replace(/_/g, ' ');
    if (isTop) {
        const badge = document.createElement('span');
        badge.className = 'badge blue white-text';
        badge.textContent = 'Top';
        nameSpan.appendChild(badge);
    }
    
    const confidenceDiv = document.createElement('div');
    confidenceDiv.style.display = 'flex';
    confidenceDiv.style.alignItems = 'center';
    confidenceDiv.style.gap = '10px';
    confidenceDiv.style.marginTop = '5px';
    
    const barContainer = document.createElement('div');
    barContainer.className = 'confidence-bar';
    barContainer.style.width = '150px';
    barContainer.style.height = '8px';
    barContainer.style.background = '#e0e0e0';
    barContainer.style.borderRadius = '4px';
    barContainer.style.overflow = 'hidden';
    
    const barFill = document.createElement('div');
    barFill.className = 'confidence-fill';
    barFill.style.width = (confidence * 100) + '%';
    barFill.style.height = '100%';
    barFill.style.background = '#2196F3';
    barFill.style.borderRadius = '4px';
    barFill.style.transition = 'width 0.5s ease';
    
    const confidenceText = document.createElement('span');
    confidenceText.className = 'badge blue';
    confidenceText.textContent = (confidence * 100).toFixed(1) + '%';
    
    barContainer.appendChild(barFill);
    confidenceDiv.appendChild(barContainer);
    confidenceDiv.appendChild(confidenceText);
    
    item.appendChild(nameSpan);
    item.appendChild(confidenceDiv);
    
    return item;
}

function showError(message) {
    if (errorMessage) {
        const errorText = document.getElementById('errorText');
        if (errorText) errorText.textContent = message;
        errorMessage.style.display = 'block';
    }
    M.toast({html: message, classes: 'red', displayLength: 5000});
}

function hideError() {
    if (errorMessage) {
        errorMessage.style.display = 'none';
    }
}
