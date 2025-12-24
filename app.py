"""
Flask web application for vehicle detection and classification
"""
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import os
import sys
import subprocess
import threading
import shutil
from werkzeug.utils import secure_filename
from vehicle_classifier import VehicleClassifier
from training_data_manager import TrainingDataManager
import traceback

app = Flask(__name__)
CORS(app)

# Configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
MAX_FILE_SIZE = 16 * 1024 * 1024  # 16MB

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE

# Create upload folder if it doesn't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Initialize classifier
# Try to load trained models if they exist
make_model_path = None
generation_model_path = None
make_model_size = 'b0'
generation_model_size = 'b0'

# Check for trained models (try different sizes)
for size in ['b3', 'b2', 'b1', 'b0']:
    if os.path.exists(f'models/make_model_{size}_best.pth'):
        make_model_path = f'models/make_model_{size}_best.pth'
        make_model_size = size
        print(f"Found trained make/model model: {make_model_path}")
        break

for size in ['b3', 'b2', 'b1', 'b0']:
    if os.path.exists(f'models/generation_{size}_best.pth'):
        generation_model_path = f'models/generation_{size}_best.pth'
        generation_model_size = size
        print(f"Found trained generation model: {generation_model_path}")
        break

classifier = VehicleClassifier(
    make_model_path=make_model_path,
    generation_model_path=generation_model_path,
    make_model_size=make_model_size,
    generation_model_size=generation_model_size
)

# Initialize training data manager
training_manager = TrainingDataManager()

# Training status
training_status = {
    'is_training': False,
    'task': None,
    'progress': 0,
    'status': 'idle',
    'error': None
}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/dataset/<path:filename>')
def serve_dataset_image(filename):
    """Serve training dataset images"""
    from flask import send_from_directory, abort
    try:
        # Split path to get directory and file
        parts = filename.split('/')
        if len(parts) >= 2:
            directory = '/'.join(parts[:-1])
            file = parts[-1]
            return send_from_directory(os.path.join('dataset', directory), file)
        else:
            return send_from_directory('dataset', filename)
    except Exception as e:
        abort(404)

@app.route('/api/classify', methods=['POST'])
def classify_vehicle():
    """Classify vehicle from uploaded image"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'Invalid file type. Please upload an image.'}), 400
        
        # Save uploaded file
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Classify vehicle
        result = classifier.classify(filepath)
        
        # Clean up uploaded file
        try:
            os.remove(filepath)
        except:
            pass
        
        return jsonify(result)
    
    except Exception as e:
        error_msg = str(e)
        traceback.print_exc()
        return jsonify({'error': f'Classification failed: {error_msg}'}), 500

@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({'status': 'healthy', 'models_loaded': classifier.models_loaded()})

@app.route('/train')
def train_page():
    """Training data collection page"""
    return render_template('train.html')

@app.route('/api/training/add', methods=['POST'])
def add_training_image():
    """Add a training image with metadata"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'Invalid file type'}), 400
        
        # Get metadata
        make = request.form.get('make', '').strip()
        model = request.form.get('model', '').strip()
        generation = request.form.get('generation', '').strip() or None
        year = request.form.get('year', '').strip() or None
        
        if not make or not model:
            return jsonify({'error': 'Make and Model are required'}), 400
        
        # Add training image
        result = training_manager.add_training_image(
            file, make, model, generation, year
        )
        
        if result['success']:
            return jsonify(result)
        else:
            return jsonify(result), 400
    
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/training/statistics', methods=['GET'])
def get_training_statistics():
    """Get training data statistics"""
    try:
        stats = training_manager.get_statistics()
        response = jsonify(stats)
        # Disable caching for dynamic data
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
        return response
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/training/recent', methods=['GET'])
def get_recent_images():
    """Get recently uploaded training images"""
    try:
        limit = int(request.args.get('limit', 10))
        recent = training_manager.get_recent_images(limit)
        response = jsonify({'images': recent})
        # Disable caching for dynamic data
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
        return response
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/training/delete', methods=['POST'])
def delete_training_image():
    """Delete a training image"""
    try:
        data = request.get_json()
        filename = data.get('filename')
        if not filename:
            return jsonify({'error': 'Filename required'}), 400
        
        result = training_manager.delete_image(filename)
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/training/start', methods=['POST'])
def start_training():
    """Start training the models"""
    global training_status
    
    if training_status['is_training']:
        return jsonify({'error': 'Training already in progress'}), 400
    
    try:
        data = request.get_json() or {}
        task = data.get('task', 'both')  # 'make_model', 'generation', or 'both'
        epochs = int(data.get('epochs', 50))
        batch_size = int(data.get('batch_size', 32))
        model_size = data.get('model_size', 'b0')
        
        # Check if we have enough data
        stats = training_manager.get_statistics()
        if stats['total_images'] < 10:
            return jsonify({
                'error': f'Not enough training data. Need at least 10 images, have {stats["total_images"]}'
            }), 400
        
        # Start training in background thread
        training_status['is_training'] = True
        training_status['task'] = task
        training_status['status'] = 'starting'
        training_status['progress'] = 0
        training_status['error'] = None
        
        thread = threading.Thread(
            target=run_training,
            args=(task, epochs, batch_size, model_size)
        )
        thread.daemon = True
        thread.start()
        
        return jsonify({
            'success': True,
            'message': 'Training started',
            'task': task
        })
    
    except Exception as e:
        training_status['is_training'] = False
        training_status['error'] = str(e)
        return jsonify({'error': str(e)}), 500

@app.route('/api/training/status', methods=['GET'])
def get_training_status():
    """Get current training status"""
    response = jsonify(training_status)
    # Disable caching for dynamic status
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response

def get_python_executable():
    """Get the correct Python executable"""
    # Try to use the same Python that's running this script
    python_exe = sys.executable
    
    # Fallback: try common Python commands
    if not python_exe or not os.path.exists(python_exe):
        for cmd in ['python3', 'python', 'py']:
            if shutil.which(cmd):
                return cmd
    
    return python_exe or 'python3'

def run_training(task, epochs, batch_size, model_size):
    """Run training in background"""
    global training_status
    
    try:
        training_status['status'] = 'training'
        training_status['progress'] = 10
        
        # Get Python executable
        python_exe = get_python_executable()
        training_script = os.path.join(os.getcwd(), 'train_models_improved.py')
        
        if not os.path.exists(training_script):
            raise Exception(f"Training script not found: {training_script}")
        
        tasks = []
        if task in ['make_model', 'both']:
            tasks.append(('make_model', epochs, batch_size, model_size))
        if task in ['generation', 'both']:
            tasks.append(('generation', epochs, batch_size, model_size))
        
        for i, (t, e, b, m) in enumerate(tasks):
            training_status['status'] = f'training_{t}'
            training_status['progress'] = 20 + (i * 40)
            
            # Run training script
            cmd = [
                python_exe, training_script,
                '--task', t,
                '--data_dir', 'dataset',
                '--epochs', str(e),
                '--batch_size', str(b),
                '--model_size', m
            ]
            
            print(f"Running training command: {' '.join(cmd)}")
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                cwd=os.getcwd()
            )
            
            # Print output for debugging
            if result.stdout:
                print("Training stdout:", result.stdout)
            if result.stderr:
                print("Training stderr:", result.stderr)
            
            if result.returncode != 0:
                error_msg = result.stderr or result.stdout or "Unknown error"
                raise Exception(f"Training failed: {error_msg}")
        
        training_status['status'] = 'completed'
        training_status['progress'] = 100
        
        # Reload classifier with new models
        reload_classifier()
        
    except Exception as e:
        training_status['status'] = 'error'
        training_status['error'] = str(e)
        traceback.print_exc()
    finally:
        training_status['is_training'] = False

def reload_classifier():
    """Reload classifier with newly trained models"""
    global classifier, make_model_path, generation_model_path, make_model_size, generation_model_size
    
    # Find new models
    for size in ['b3', 'b2', 'b1', 'b0']:
        if os.path.exists(f'models/make_model_{size}_best.pth'):
            make_model_path = f'models/make_model_{size}_best.pth'
            make_model_size = size
            break
    
    for size in ['b3', 'b2', 'b1', 'b0']:
        if os.path.exists(f'models/generation_{size}_best.pth'):
            generation_model_path = f'models/generation_{size}_best.pth'
            generation_model_size = size
            break
    
    # Reinitialize classifier
    classifier = VehicleClassifier(
        make_model_path=make_model_path,
        generation_model_path=generation_model_path,
        make_model_size=make_model_size,
        generation_model_size=generation_model_size
    )

if __name__ == '__main__':
    # Get port from environment variable or use default
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=True, host='0.0.0.0', port=port)

