# Quick Migration Guide: Bootstrap 5

This guide shows how to quickly migrate the current UI to Bootstrap 5.

## Step 1: Add Bootstrap to Templates

Add to both `templates/index.html` and `templates/train.html` in the `<head>`:

```html
<!-- Bootstrap CSS -->
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
<!-- Bootstrap Icons (optional) -->
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.0/font/bootstrap-icons.css">
```

Add before closing `</body>`:

```html
<!-- Bootstrap JS -->
<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
```

## Step 2: Update HTML Structure

### Upload Area
```html
<!-- Before -->
<div class="upload-area" id="uploadArea">
  <div class="upload-content">...</div>
</div>

<!-- After -->
<div class="card border-2 border-dashed border-primary" id="uploadArea" style="cursor: pointer;">
  <div class="card-body text-center p-5">
    <i class="bi bi-cloud-upload display-1 text-primary"></i>
    <h3 class="mt-3">Drop your image here</h3>
    <p class="text-muted">or click to browse</p>
  </div>
</div>
```

### Buttons
```html
<!-- Before -->
<button class="classify-btn">Classify Vehicle</button>

<!-- After -->
<button class="btn btn-primary btn-lg w-100" id="classifyBtn">
  <span class="spinner-border spinner-border-sm d-none" role="status"></span>
  Classify Vehicle
</button>
```

### Result Cards
```html
<!-- Before -->
<div class="result-card">
  <h2>Make & Model</h2>
  <div class="prediction-list">...</div>
</div>

<!-- After -->
<div class="card mb-3">
  <div class="card-header bg-primary text-white">
    <h5 class="mb-0">Make & Model</h5>
  </div>
  <div class="card-body">
    <div class="list-group">...</div>
  </div>
</div>
```

### Prediction Items
```html
<!-- Before -->
<div class="prediction-item">
  <span class="prediction-name">Toyota Prius</span>
  <span class="prediction-confidence">85%</span>
</div>

<!-- After -->
<div class="list-group-item d-flex justify-content-between align-items-center">
  <span class="fw-bold">Toyota Prius</span>
  <div class="d-flex align-items-center gap-2">
    <div class="progress" style="width: 150px;">
      <div class="progress-bar" role="progressbar" style="width: 85%">85%</div>
    </div>
    <span class="badge bg-primary">85%</span>
  </div>
</div>
```

## Step 3: Update CSS (Minimal)

You can keep your custom CSS for:
- Background gradients
- Custom colors
- Specific animations

But remove:
- Button styles (use Bootstrap classes)
- Card styles (use Bootstrap classes)
- Grid layouts (use Bootstrap grid)

## Step 4: Update JavaScript

Bootstrap works with vanilla JS, so minimal changes needed:

```javascript
// Loading state
function setLoading(button, loading) {
  const spinner = button.querySelector('.spinner-border');
  if (loading) {
    spinner.classList.remove('d-none');
    button.disabled = true;
  } else {
    spinner.classList.add('d-none');
    button.disabled = false;
  }
}
```

## Benefits After Migration

- ✅ Responsive design out of the box
- ✅ Consistent styling
- ✅ Pre-built components
- ✅ Better mobile experience
- ✅ Less custom CSS to maintain
- ✅ Accessible components

## Example: Complete Button with Loading

```html
<button class="btn btn-primary btn-lg w-100 position-relative" id="classifyBtn">
  <span class="btn-text">Classify Vehicle</span>
  <span class="spinner-border spinner-border-sm position-absolute d-none" role="status">
    <span class="visually-hidden">Loading...</span>
  </span>
</button>
```

```javascript
// In your JS
const btn = document.getElementById('classifyBtn');
const spinner = btn.querySelector('.spinner-border');
const text = btn.querySelector('.btn-text');

// Show loading
spinner.classList.remove('d-none');
text.textContent = 'Classifying...';
btn.disabled = true;

// Hide loading
spinner.classList.add('d-none');
text.textContent = 'Classify Vehicle';
btn.disabled = false;
```

## Quick Start Command

Want me to create a Bootstrap version? I can:
1. Create new template files with Bootstrap
2. Keep your current files as backup
3. Show you the differences

Just ask!

