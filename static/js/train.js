// Training page JavaScript with Materialize
const uploadArea = document.getElementById('uploadArea');
const fileInput = document.getElementById('fileInput');
const previewSection = document.getElementById('previewSection');
const previewImage = document.getElementById('previewImage');
const removeBtn = document.getElementById('removeBtn');
const trainingForm = document.getElementById('trainingForm');
const submitBtn = document.getElementById('submitBtn');
const message = document.getElementById('message');

// Initialize Materialize on load
document.addEventListener('DOMContentLoaded', function() {
    M.AutoInit();
    loadStatistics();
    loadRecentImages();
    
    // Check training status if page is refreshed during training
    fetch('/api/training/status', {
        cache: 'no-cache',
        headers: {
            'Cache-Control': 'no-cache',
            'Pragma': 'no-cache'
        }
    })
    .then(response => {
        if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
        return response.json();
    })
    .then(data => {
        if (data.is_training) {
            document.getElementById('trainingStatus').style.display = 'block';
            document.getElementById('trainBtn').disabled = true;
            pollTrainingStatus();
        }
    })
    .catch(error => console.error('Error checking training status:', error));
});

// Event listeners
uploadArea.addEventListener('click', () => fileInput.click());
uploadArea.addEventListener('dragover', handleDragOver);
uploadArea.addEventListener('dragleave', handleDragLeave);
uploadArea.addEventListener('drop', handleDrop);
fileInput.addEventListener('change', handleFileSelect);
removeBtn.addEventListener('click', removeImage);
trainingForm.addEventListener('submit', handleSubmit);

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
    if (!file.type.startsWith('image/')) {
        M.toast({html: 'Please select an image file.', classes: 'red'});
        return;
    }
    
    if (file.size > 16 * 1024 * 1024) {
        M.toast({html: 'File size must be less than 16MB.', classes: 'red'});
        return;
    }
    
    const reader = new FileReader();
    reader.onload = (e) => {
        previewImage.src = e.target.result;
        previewSection.style.display = 'block';
        M.Materialbox.init(previewImage);
    };
    reader.readAsDataURL(file);
}

function removeImage() {
    previewSection.style.display = 'none';
    fileInput.value = '';
    previewImage.src = '';
}

function handleSubmit(e) {
    e.preventDefault();
    
    if (!fileInput.files[0]) {
        M.toast({html: 'Please select an image first.', classes: 'orange'});
        return;
    }
    
    const formData = new FormData(trainingForm);
    
    submitBtn.disabled = true;
    const btnText = submitBtn.querySelector('.btn-text');
    const loader = submitBtn.querySelector('.preloader-wrapper');
    if (btnText) btnText.textContent = 'Uploading...';
    if (loader) loader.style.display = 'inline-block';
    hideMessage();
    
    fetch('/api/training/add', {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        submitBtn.disabled = false;
        if (btnText) btnText.textContent = 'Add Training Image';
        if (loader) loader.style.display = 'none';
        
        if (data.error) {
            showMessage(data.error, 'error');
        } else {
            showMessage(data.message + ` (Total: ${data.total_images} images)`, 'success');
            trainingForm.reset();
            M.updateTextFields(); // Update Materialize labels
            removeImage();
            loadStatistics();
            loadRecentImages();
        }
    })
    .catch(error => {
        submitBtn.disabled = false;
        if (btnText) btnText.textContent = 'Add Training Image';
        if (loader) loader.style.display = 'none';
        showMessage('Error: ' + error.message, 'error');
    });
}

function showMessage(text, type) {
    if (message) {
        message.className = `card-panel ${type === 'success' ? 'green lighten-4 green-text' : 'red lighten-4 red-text'}`;
        message.innerHTML = `<strong>${type === 'success' ? 'Success' : 'Error'}:</strong> ${text}`;
        message.style.display = 'block';
        setTimeout(() => hideMessage(), 5000);
    }
    M.toast({
        html: text,
        classes: type === 'success' ? 'green' : 'red',
        displayLength: 3000
    });
}

function hideMessage() {
    if (message) message.style.display = 'none';
}

function loadStatistics() {
    fetch('/api/training/statistics', {
        cache: 'no-cache',
        headers: {
            'Cache-Control': 'no-cache',
            'Pragma': 'no-cache'
        }
    })
        .then(response => {
            if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
            return response.json();
        })
        .then(data => {
            const totalEl = document.getElementById('totalImages');
            const makeModelEl = document.getElementById('makeModelClasses');
            const genEl = document.getElementById('generationClasses');
            
            if (totalEl) totalEl.textContent = data.total_images || 0;
            if (makeModelEl) makeModelEl.textContent = data.make_model_classes || 0;
            if (genEl) genEl.textContent = data.generation_classes || 0;
            
            // Show class breakdown
            const breakdown = document.getElementById('classBreakdown');
            if (breakdown) {
                breakdown.innerHTML = '';
                
                if (data.make_model_counts && Object.keys(data.make_model_counts).length > 0) {
                    const h5 = document.createElement('h5');
                    h5.textContent = 'Make/Model Distribution';
                    h5.style.marginTop = '2rem';
                    breakdown.appendChild(h5);
                    
                    const collection = document.createElement('ul');
                    collection.className = 'collection';
                    
                    Object.entries(data.make_model_counts)
                        .sort((a, b) => b[1] - a[1])
                        .forEach(([className, count]) => {
                            const item = document.createElement('li');
                            item.className = 'collection-item';
                            item.innerHTML = `
                                <span>${className.replace(/_/g, ' ')}</span>
                                <span class="badge blue">${count}</span>
                            `;
                            collection.appendChild(item);
                        });
                    
                    breakdown.appendChild(collection);
                }
            }
        })
        .catch(error => {
            console.error('Error loading statistics:', error);
        });
}

function loadRecentImages() {
    fetch('/api/training/recent?limit=12', {
        cache: 'no-cache',
        headers: {
            'Cache-Control': 'no-cache',
            'Pragma': 'no-cache'
        }
    })
        .then(response => {
            if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
            return response.json();
        })
        .then(data => {
            const container = document.getElementById('recentImages');
            if (!container) return;
            
            container.innerHTML = '';
            
            if (data.images && data.images.length > 0) {
                data.images.forEach(img => {
                    const col = document.createElement('div');
                    col.className = 'col s12 m6 l4';
                    
                    const card = document.createElement('div');
                    card.className = 'card';
                    
                    const imgPath = `dataset/make_model/${img.make_model_class}/${img.filename}`;
                    card.innerHTML = `
                        <div class="card-image">
                            <img src="/${imgPath}" alt="${img.make_model_class}" 
                                 onerror="this.src='data:image/svg+xml,%3Csvg xmlns=\\'http://www.w3.org/2000/svg\\' width=\\'200\\' height=\\'150\\'%3E%3Crect fill=\\'%23ddd\\' width=\\'200\\' height=\\'150\\'/%3E%3Ctext x=\\'50%25\\' y=\\'50%25\\' text-anchor=\\'middle\\' dy=\\'.3em\\' fill=\\'%23999\\'%3EImage%3C/text%3E%3C/svg%3E'">
                        </div>
                        <div class="card-content">
                            <span class="card-title">${img.make} ${img.model}</span>
                            ${img.year ? `<p>Year: ${img.year}</p>` : ''}
                            ${img.generation ? `<p>Gen: ${img.generation}</p>` : ''}
                        </div>
                        <div class="card-action">
                            <a href="#" class="red-text" onclick="deleteImage('${img.filename}'); return false;">
                                <i class="material-icons tiny">delete</i> Delete
                            </a>
                        </div>
                    `;
                    
                    col.appendChild(card);
                    container.appendChild(col);
                });
            } else {
                container.innerHTML = '<div class="col s12"><p class="grey-text center-align">No training images yet. Upload some to get started!</p></div>';
            }
        })
        .catch(error => {
            console.error('Error loading recent images:', error);
        });
}

function deleteImage(filename) {
    if (!confirm('Are you sure you want to delete this training image?')) {
        return;
    }
    
    fetch('/api/training/delete', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ filename })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            M.toast({html: 'Image deleted successfully', classes: 'green'});
            loadStatistics();
            loadRecentImages();
        } else {
            M.toast({html: 'Error deleting image: ' + (data.error || 'Unknown error'), classes: 'red'});
        }
    })
    .catch(error => {
        M.toast({html: 'Error: ' + error.message, classes: 'red'});
    });
}

function startTraining() {
    const task = document.getElementById('trainTask').value;
    const epochs = parseInt(document.getElementById('trainEpochs').value);
    const batchSize = parseInt(document.getElementById('trainBatchSize').value);
    const modelSize = document.getElementById('trainModelSize').value;
    
    if (!confirm(`Start training ${task} model with ${epochs} epochs? This may take a while.`)) {
        return;
    }
    
    const trainBtn = document.getElementById('trainBtn');
    const statusDiv = document.getElementById('trainingStatus');
    
    trainBtn.disabled = true;
    statusDiv.style.display = 'block';
    updateTrainingStatus('starting', 0, 'Starting training...');
    
    fetch('/api/training/start', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            task,
            epochs,
            batch_size: batchSize,
            model_size: modelSize
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.error) {
            updateTrainingStatus('error', 0, data.error);
            trainBtn.disabled = false;
            M.toast({html: data.error, classes: 'red'});
        } else {
            M.toast({html: 'Training started!', classes: 'green'});
            pollTrainingStatus();
        }
    })
    .catch(error => {
        updateTrainingStatus('error', 0, 'Error: ' + error.message);
        trainBtn.disabled = false;
        M.toast({html: 'Error starting training: ' + error.message, classes: 'red'});
    });
}

function pollTrainingStatus() {
    const interval = setInterval(() => {
        fetch('/api/training/status', {
            cache: 'no-cache',
            headers: {
                'Cache-Control': 'no-cache',
                'Pragma': 'no-cache'
            }
        })
            .then(response => {
                if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
                return response.json();
            })
            .then(data => {
                updateTrainingStatus(data.status, data.progress, data.error || '');
                
                if (!data.is_training) {
                    clearInterval(interval);
                    document.getElementById('trainBtn').disabled = false;
                    
                    if (data.status === 'completed') {
                        M.toast({html: 'Training completed successfully! The models have been reloaded.', classes: 'green', displayLength: 5000});
                    } else if (data.status === 'error') {
                        M.toast({html: 'Training failed: ' + (data.error || 'Unknown error'), classes: 'red', displayLength: 5000});
                    }
                }
            })
            .catch(error => {
                console.error('Error polling status:', error);
                clearInterval(interval);
            });
    }, 2000);
}

function updateTrainingStatus(status, progress, message) {
    const statusText = document.getElementById('statusText');
    const statusMessage = document.getElementById('statusMessage');
    const progressFill = document.getElementById('progressFill');
    
    if (statusText) {
        statusText.textContent = 
            status === 'starting' ? 'Starting...' :
            status === 'training' ? 'Training...' :
            status === 'training_make_model' ? 'Training Make/Model...' :
            status === 'training_generation' ? 'Training Generation...' :
            status === 'completed' ? 'Completed!' :
            status === 'error' ? 'Error' : 'Unknown';
    }
    
    if (progressFill) {
        progressFill.style.width = progress + '%';
    }
    
    if (statusMessage) {
        statusMessage.textContent = message || '';
    }
}
