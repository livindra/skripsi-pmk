// PMK Diagnosis System - Main JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // Initialize the application
    initApp();
});

// Global variables
let currentSymptoms = [];
let detectedSymptoms = [];
let currentDiagnosis = null;
let isLoading = false;

// Initialize application
function initApp() {
    // Setup tab navigation
    setupTabNavigation();
    
    // Load initial data
    loadSymptoms();
    loadStatistics();
    
    // Setup image upload
    setupImageUpload();
    
    // Setup event listeners
    setupEventListeners();
    
    // Show initial tab
    showTab('home');
    
    console.log('PMK Diagnosis System initialized');
}

// Tab navigation
function setupTabNavigation() {
    const tabLinks = document.querySelectorAll('[data-tab]');
    
    tabLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            const tabId = this.getAttribute('data-tab');
            showTab(tabId);
        });
    });
}

function showTab(tabId) {
    // Hide all tab contents
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.remove('active');
        content.style.display = 'none';
    });
    
    // Remove active class from all tab links
    document.querySelectorAll('[data-tab]').forEach(link => {
        link.classList.remove('active');
    });
    
    // Show selected tab content
    const tabContent = document.getElementById(`${tabId}-tab`);
    if (tabContent) {
        tabContent.style.display = 'block';
        setTimeout(() => {
            tabContent.classList.add('active');
        }, 10);
    }
    
    // Add active class to selected tab link
    const activeLink = document.querySelector(`[data-tab="${tabId}"]`);
    if (activeLink) {
        activeLink.classList.add('active');
    }
    
    // Load data for specific tabs
    switch(tabId) {
        case 'history':
            loadHistory();
            break;
        case 'diagnosis':
            updateDiagnosisButton();
            break;
        case 'home':
            loadStatistics();
            break;
    }
}

// Load symptoms from API
async function loadSymptoms() {
    try {
        showLoading('symptoms-loading', true);
        
        const response = await fetch('/api/symptoms');
        const data = await response.json();
        
        if (data.success) {
            displaySymptoms(data.data);
        } else {
            showAlert('Error loading symptoms: ' + data.error, 'danger');
        }
    } catch (error) {
        console.error('Error loading symptoms:', error);
        showAlert('Failed to load symptoms. Please try again.', 'danger');
    } finally {
        showLoading('symptoms-loading', false);
    }
}

function displaySymptoms(symptoms) {
    const container = document.getElementById('symptoms-container');
    if (!container) return;
    
    container.innerHTML = '';
    
    // Group symptoms by category
    const groupedSymptoms = {};
    symptoms.forEach(symptom => {
        if (!groupedSymptoms[symptom.category]) {
            groupedSymptoms[symptom.category] = [];
        }
        groupedSymptoms[symptom.category].push(symptom);
    });
    
    // Create HTML for each category
    Object.keys(groupedSymptoms).forEach(category => {
        const categoryDiv = document.createElement('div');
        categoryDiv.className = 'symptom-category mb-4';
        
        const categoryName = category === 'spesifik' ? 'Gejala Spesifik PMK' : 'Gejala Umum';
        categoryDiv.innerHTML = `
            <h5 class="mb-3">${categoryName}</h5>
            <div class="row">
                ${groupedSymptoms[category].map(symptom => `
                    <div class="col-md-6 mb-3">
                        <div class="symptom-item">
                            <div class="form-check">
                                <input class="form-check-input symptom-checkbox" 
                                       type="checkbox" 
                                       value="${symptom.id}" 
                                       id="symptom_${symptom.id}"
                                       onchange="updateSelectedSymptoms()">
                                <label class="form-check-label" for="symptom_${symptom.id}">
                                    <strong>${symptom.name}</strong>
                                    ${symptom.description ? `<br><small class="text-muted">${symptom.description}</small>` : ''}
                                    <span class="badge bg-${symptom.category === 'spesifik' ? 'danger' : 'secondary'} float-end">
                                        ${symptom.severity || 1}/5
                                    </span>
                                </label>
                            </div>
                        </div>
                    </div>
                `).join('')}
            </div>
        `;
        
        container.appendChild(categoryDiv);
    });
}

// Image upload handling
function setupImageUpload() {
    const imageInput = document.getElementById('image-input');
    const uploadArea = document.getElementById('upload-area');
    
    if (!imageInput || !uploadArea) return;
    
    // Click on upload area to trigger file input
    uploadArea.addEventListener('click', () => {
        imageInput.click();
    });
    
    // Handle file selection
    imageInput.addEventListener('change', handleImageSelection);
    
    // Drag and drop functionality
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('drag-over');
    });
    
    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('drag-over');
    });
    
    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('drag-over');
        
        if (e.dataTransfer.files.length) {
            handleImageFile(e.dataTransfer.files[0]);
        }
    });
}

function handleImageSelection(e) {
    if (e.target.files.length) {
        handleImageFile(e.target.files[0]);
    }
}

async function handleImageFile(file) {
    try {
        // Validate file
        if (!file.type.match('image.*')) {
            showAlert('Please select an image file (JPG, PNG, GIF, BMP)', 'warning');
            return;
        }
        
        if (file.size > 5 * 1024 * 1024) {
            showAlert('Image size should be less than 5MB', 'warning');
            return;
        }
        
        // Show preview
        const reader = new FileReader();
        reader.onload = function(e) {
            const preview = document.getElementById('image-preview');
            if (preview) {
                preview.src = e.target.result;
                preview.style.display = 'block';
            }
        };
        reader.readAsDataURL(file);
        
        // Process image
        await processImage(file);
        
    } catch (error) {
        console.error('Error handling image file:', error);
        showAlert('Error processing image: ' + error.message, 'danger');
    }
}

async function processImage(file) {
    try {
        showLoading('image-processing', true);
        
        const formData = new FormData();
        formData.append('image', file);
        
        const response = await fetch('/api/process-image', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (data.success) {
            // Show processed image
            const preview = document.getElementById('image-preview');
            if (preview) {
                preview.src = data.data.processed_image;
            }
            
            // Show analysis results
            displayImageAnalysis(data.data);
            
            // Update detected symptoms
            detectedSymptoms = data.data.detected_symptoms;
            updateAutoDetectedSymptoms();
            
            showAlert('Image analysis completed successfully!', 'success');
        } else {
            showAlert('Image analysis failed: ' + data.error, 'danger');
        }
    } catch (error) {
        console.error('Error processing image:', error);
        showAlert('Failed to process image. Please try again.', 'danger');
    } finally {
        showLoading('image-processing', false);
    }
}

function displayImageAnalysis(analysisData) {
    const resultsDiv = document.getElementById('image-analysis-results');
    if (!resultsDiv) return;
    
    resultsDiv.style.display = 'block';
    resultsDiv.innerHTML = `
        <div class="card">
            <div class="card-header bg-info text-white">
                <i class="fas fa-chart-bar me-2"></i> Analysis Results
            </div>
            <div class="card-body">
                <div class="alert alert-info">
                    <i class="fas fa-info-circle me-2"></i>
                    ${analysisData.analysis}
                </div>
                
                <h6>Detected Symptoms:</h6>
                ${analysisData.detected_symptom_names && analysisData.detected_symptom_names.length > 0 
                    ? analysisData.detected_symptom_names.map(name => `
                        <span class="badge bg-success me-2 mb-2">
                            <i class="fas fa-check-circle me-1"></i> ${name}
                        </span>
                      `).join('')
                    : '<p class="text-muted">No specific symptoms detected</p>'
                }
                
                <div class="mt-3">
                    <small class="text-muted">
                        <i class="fas fa-clock me-1"></i>
                        ${analysisData.detected_count || 0} symptoms detected
                    </small>
                </div>
            </div>
        </div>
    `;
}

function updateAutoDetectedSymptoms() {
    const autoSection = document.getElementById('auto-detected-symptoms');
    if (!autoSection) return;
    
    if (detectedSymptoms.length > 0) {
        autoSection.style.display = 'block';
        autoSection.innerHTML = `
            <h6 class="text-success mb-3">
                <i class="fas fa-robot me-2"></i> Automatically Detected Symptoms:
            </h6>
            ${detectedSymptoms.map(symptomId => `
                <div class="form-check mb-2">
                    <input class="form-check-input" 
                           type="checkbox" 
                           value="${symptomId}" 
                           id="auto_${symptomId}" 
                           checked 
                           disabled>
                    <label class="form-check-label" for="auto_${symptomId}">
                        ${getSymptomName(symptomId)}
                        <span class="badge bg-info ms-2">Auto</span>
                    </label>
                </div>
            `).join('')}
        `;
        
        // Auto-check detected symptoms in manual list
        detectedSymptoms.forEach(symptomId => {
            const checkbox = document.getElementById(`symptom_${symptomId}`);
            if (checkbox) {
                checkbox.checked = true;
            }
        });
    } else {
        autoSection.style.display = 'none';
    }
    
    updateSelectedSymptoms();
}

function getSymptomName(symptomId) {
    // This would normally come from the symptoms data
    const symptomMap = {
        'G01': 'Demam tinggi (≥40°C)',
        'G02': 'Lepuh pada mulut/lidah',
        'G03': 'Lepuh pada gusi',
        'G04': 'Lepuh pada moncong',
        'G05': 'Luka pada kuku/teracak',
        'G06': 'Air liur berlebihan',
        'G07': 'Nafsu makan menurun',
        'G08': 'Penurunan produksi susu',
        'G09': 'Kepincangan/enggan berdiri',
        'G10': 'Hewan gemetar',
        'G11': 'Luka pada puting susu',
        'G12': 'Penurunan berat badan'
    };
    
    return symptomMap[symptomId] || symptomId;
}

// Update selected symptoms list
function updateSelectedSymptoms() {
    currentSymptoms = [...detectedSymptoms];
    
    // Add manually selected symptoms
    document.querySelectorAll('.symptom-checkbox:checked').forEach(checkbox => {
        if (!currentSymptoms.includes(checkbox.value)) {
            currentSymptoms.push(checkbox.value);
        }
    });
    
    updateDiagnosisButton();
}

function updateDiagnosisButton() {
    const diagnoseBtn = document.getElementById('diagnose-btn');
    if (!diagnoseBtn) return;
    
    if (currentSymptoms.length > 0) {
        diagnoseBtn.disabled = false;
        diagnoseBtn.innerHTML = `
            <i class="fas fa-stethoscope me-2"></i>
            Start Diagnosis (${currentSymptoms.length} symptoms)
        `;
    } else {
        diagnoseBtn.disabled = true;
        diagnoseBtn.innerHTML = `
            <i class="fas fa-stethoscope me-2"></i>
            Start Diagnosis
        `;
    }
}

// Perform diagnosis
async function performDiagnosis() {
    if (currentSymptoms.length === 0) {
        showAlert('Please select at least one symptom', 'warning');
        return;
    }
    
    try {
        showLoading('diagnosis-loading', true);
        
        const additionalInfo = {
            image_analyzed: detectedSymptoms.length > 0,
            notes: document.getElementById('additional-notes')?.value || '',
            timestamp: new Date().toISOString()
        };
        
        const response = await fetch('/api/diagnose', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                symptoms: currentSymptoms,
                additional_info: additionalInfo
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            currentDiagnosis = data.data;
            displayDiagnosisResult(currentDiagnosis);
            
            // Switch to results view
            showTab('diagnosis');
            
            // Scroll to results
            document.getElementById('diagnosis-results').scrollIntoView({ behavior: 'smooth' });
            
            // Refresh history
            loadHistory();
            loadStatistics();
            
            showAlert('Diagnosis completed successfully!', 'success');
        } else {
            showAlert('Diagnosis failed: ' + data.error, 'danger');
        }
    } catch (error) {
        console.error('Error performing diagnosis:', error);
        showAlert('Failed to perform diagnosis. Please try again.', 'danger');
    } finally {
        showLoading('diagnosis-loading', false);
    }
}

function displayDiagnosisResult(diagnosis) {
    const resultsDiv = document.getElementById('diagnosis-results');
    if (!resultsDiv) return;
    
    // Determine severity badge
    let severityBadge = '';
    let severityColor = 'secondary';
    
    if (diagnosis.confidence >= 90) {
        severityColor = 'danger';
    } else if (diagnosis.confidence >= 70) {
        severityColor = 'warning';
    } else if (diagnosis.confidence >= 50) {
        severityColor = 'info';
    }
    
    severityBadge = `<span class="badge bg-${severityColor} severity-badge">${diagnosis.severity || 'Unknown'}</span>`;
    
    // Create symptoms badges
    const symptomsBadges = diagnosis.matched_symptoms
        ? diagnosis.matched_symptoms.map(symptomId => `
            <span class="badge bg-primary me-2 mb-2">
                <i class="fas fa-check-circle me-1"></i> ${getSymptomName(symptomId)}
            </span>
        `).join('')
        : '<em>No symptoms matched</em>';
    
    // Create recommendations list
    const recommendationsList = diagnosis.recommendations
        ? diagnosis.recommendations.map((rec, index) => `
            <div class="recommendation-item">
                <div class="d-flex">
                    <span class="badge bg-success me-3">${index + 1}</span>
                    <span>${rec}</span>
                </div>
            </div>
        `).join('')
        : '<p>No specific recommendations available</p>';
    
    resultsDiv.innerHTML = `
        <div class="card fade-in">
            <div class="card-header bg-success text-white">
                <h4 class="mb-0"><i class="fas fa-file-medical-alt me-2"></i> Diagnosis Results</h4>
            </div>
            <div class="card-body">
                <div class="row mb-4">
                    <div class="col-md-8">
                        <h3 class="text-primary">${diagnosis.disease}</h3>
                        <p class="text-muted">${diagnosis.description || ''}</p>
                        ${severityBadge}
                    </div>
                    <div class="col-md-4 text-end">
                        <div class="display-4 fw-bold text-primary">${diagnosis.confidence}%</div>
                        <div class="text-muted">Confidence Level</div>
                        <div class="mt-2">
                            <small class="text-muted">${diagnosis.certainty_level || 'Unknown'} Certainty</small>
                        </div>
                    </div>
                </div>
                
                <div class="row mb-4">
                    <div class="col-12">
                        <h5><i class="fas fa-list-check me-2"></i> Matched Symptoms</h5>
                        <div class="p-3 bg-light rounded">
                            ${symptomsBadges}
                        </div>
                        <div class="mt-2 text-muted">
                            <small>${diagnosis.matched_count || 0} of ${diagnosis.total_symptoms || 0} symptoms matched PMK patterns</small>
                        </div>
                    </div>
                </div>
                
                <div class="row mb-4">
                    <div class="col-12">
                        <h5><i class="fas fa-clipboard-list me-2"></i> Recommendations</h5>
                        ${recommendationsList}
                    </div>
                </div>
                
                <div class="row">
                    <div class="col-md-6">
                        <div class="card">
                            <div class="card-header bg-info text-white">
                                <i class="fas fa-info-circle me-2"></i> Case Information
                            </div>
                            <div class="card-body">
                                <p><strong>Case ID:</strong> ${diagnosis.case_id || 'N/A'}</p>
                                <p><strong>Date:</strong> ${diagnosis.date || 'N/A'}</p>
                                <p><strong>Rule Used:</strong> ${diagnosis.rule_used || 'None'}</p>
                                ${diagnosis.additional_factors?.image_analyzed 
                                    ? '<p><i class="fas fa-check text-success me-2"></i>Image analysis performed</p>' 
                                    : ''
                                }
                            </div>
                        </div>
                    </div>
                    <div class="col-md-6">
                        <div class="card">
                            <div class="card-header bg-warning text-white">
                                <i class="fas fa-download me-2"></i> Actions
                            </div>
                            <div class="card-body text-center">
                                <button class="btn btn-primary me-2 mb-2" onclick="saveDiagnosis()">
                                    <i class="fas fa-save me-2"></i> Save
                                </button>
                                <button class="btn btn-success me-2 mb-2" onclick="exportDiagnosis(${diagnosis.id})" ${!diagnosis.id ? 'disabled' : ''}>
                                    <i class="fas fa-file-export me-2"></i> Export
                                </button>
                                <button class="btn btn-outline-secondary mb-2" onclick="printDiagnosis()">
                                    <i class="fas fa-print me-2"></i> Print
                                </button>
                                <div class="mt-2">
                                    <button class="btn btn-sm btn-outline-info" onclick="explainDiagnosis()">
                                        <i class="fas fa-question-circle me-2"></i> Explain
                                    </button>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    resultsDiv.style.display = 'block';
}

// Load diagnosis history
async function loadHistory() {
    try {
        showLoading('history-loading', true);
        
        const response = await fetch('/api/history');
        const data = await response.json();
        
        if (data.success) {
            displayHistory(data.data);
        } else {
            showAlert('Error loading history: ' + data.error, 'danger');
        }
    } catch (error) {
        console.error('Error loading history:', error);
        showAlert('Failed to load history. Please try again.', 'danger');
    } finally {
        showLoading('history-loading', false);
    }
}

function displayHistory(historyItems) {
    const historyList = document.getElementById('history-list');
    if (!historyList) return;
    
    if (historyItems.length === 0) {
        historyList.innerHTML = `
            <div class="text-center py-5">
                <i class="fas fa-history fa-3x text-muted mb-3"></i>
                <p>No diagnosis history found.</p>
                <p class="text-muted">Start by performing a diagnosis.</p>
            </div>
        `;
        return;
    }
    
    historyList.innerHTML = historyItems.map(item => `
        <div class="history-item fade-in" onclick="viewHistoryDetail(${item.id})">
            <div class="d-flex justify-content-between">
                <div>
                    <h6 class="mb-1">${item.disease}</h6>
                    <p class="text-muted mb-0">
                        <small><i class="far fa-calendar me-1"></i> ${item.date}</small>
                        <small class="ms-3"><i class="fas fa-hashtag me-1"></i> ${item.case_id}</small>
                    </p>
                </div>
                <div class="text-end">
                    <span class="badge ${getConfidenceBadgeColor(item.confidence)} confidence-badge">
                        ${item.confidence}%
                    </span>
                    <div class="mt-2">
                        <button class="btn btn-sm btn-outline-primary" onclick="event.stopPropagation(); exportDiagnosis(${item.id})">
                            <i class="fas fa-download"></i>
                        </button>
                    </div>
                </div>
            </div>
        </div>
    `).join('');
}

function getConfidenceBadgeColor(confidence) {
    if (confidence >= 80) return 'bg-success';
    if (confidence >= 60) return 'bg-warning';
    if (confidence > 0) return 'bg-danger';
    return 'bg-secondary';
}

async function viewHistoryDetail(historyId) {
    try {
        showLoading('history-detail-loading', true);
        
        const response = await fetch(`/api/history/${historyId}`);
        const data = await response.json();
        
        if (data.success) {
            currentDiagnosis = data.data;
            displayDiagnosisResult(currentDiagnosis);
            
            // Switch to diagnosis tab
            showTab('diagnosis');
            
            // Scroll to results
            document.getElementById('diagnosis-results').scrollIntoView({ behavior: 'smooth' });
        } else {
            showAlert('Error loading diagnosis details: ' + data.error, 'danger');
        }
    } catch (error) {
        console.error('Error loading history detail:', error);
        showAlert('Failed to load diagnosis details. Please try again.', 'danger');
    } finally {
        showLoading('history-detail-loading', false);
    }
}

// Load statistics
async function loadStatistics() {
    try {
        const response = await fetch('/api/stats');
        const data = await response.json();
        
        if (data.success) {
            displayStatistics(data.data);
        }
    } catch (error) {
        console.error('Error loading statistics:', error);
    }
}

function displayStatistics(stats) {
    // Update stats cards
    const totalEl = document.getElementById('total-diagnoses');
    const todayEl = document.getElementById('today-diagnoses');
    const avgConfidenceEl = document.getElementById('avg-confidence');
    
    if (totalEl) totalEl.textContent = stats.total_diagnoses || 0;
    if (todayEl) todayEl.textContent = stats.today_diagnoses || 0;
    if (avgConfidenceEl) avgConfidenceEl.textContent = (stats.average_confidence || 0) + '%';
    
    // Update disease distribution chart if exists
    updateDiseaseChart(stats.disease_distribution);
}

function updateDiseaseChart(distribution) {
    const chartContainer = document.getElementById('disease-chart');
    if (!chartContainer || !distribution) return;
    
    // Simple text-based chart for now
    const diseases = Object.keys(distribution);
    const counts = Object.values(distribution);
    const total = counts.reduce((a, b) => a + b, 0);
    
    if (total === 0) {
        chartContainer.innerHTML = '<p class="text-muted">No data available</p>';
        return;
    }
    
    chartContainer.innerHTML = diseases.map((disease, index) => {
        const percentage = Math.round((counts[index] / total) * 100);
        return `
            <div class="mb-2">
                <div class="d-flex justify-content-between">
                    <span>${disease}</span>
                    <span class="text-muted">${counts[index]} (${percentage}%)</span>
                </div>
                <div class="progress" style="height: 10px;">
                    <div class="progress-bar" 
                         role="progressbar" 
                         style="width: ${percentage}%; background-color: ${getChartColor(index)}">
                    </div>
                </div>
            </div>
        `;
    }).join('');
}

function getChartColor(index) {
    const colors = [
        '#2c5530', '#73a580', '#f5a623', '#dc3545',
        '#28a745', '#17a2b8', '#6c757d', '#343a40'
    ];
    return colors[index % colors.length];
}

// Export diagnosis report
async function exportDiagnosis(historyId) {
    if (!historyId && currentDiagnosis) {
        historyId = currentDiagnosis.id;
    }
    
    if (!historyId) {
        showAlert('No diagnosis to export', 'warning');
        return;
    }
    
    try {
        window.open(`/api/export/${historyId}`, '_blank');
    } catch (error) {
        console.error('Error exporting diagnosis:', error);
        showAlert('Failed to export diagnosis', 'danger');
    }
}

// Save diagnosis
function saveDiagnosis() {
    if (!currentDiagnosis) {
        showAlert('No diagnosis to save', 'warning');
        return;
    }
    
    // In a real application, this would save to local storage or send to server
    showAlert('Diagnosis saved to history', 'success');
}

// Print diagnosis
function printDiagnosis() {
    window.print();
}

// Explain diagnosis
function explainDiagnosis() {
    if (!currentDiagnosis) {
        showAlert('No diagnosis to explain', 'warning');
        return;
    }
    
    const explanation = `
        Diagnosis Explanation:
        
        • Disease: ${currentDiagnosis.disease}
        • Confidence: ${currentDiagnosis.confidence}%
        • Severity: ${currentDiagnosis.severity || 'Unknown'}
        • Matched Symptoms: ${currentDiagnosis.matched_count || 0} of ${currentDiagnosis.total_symptoms || 0}
        • Rule Used: ${currentDiagnosis.rule_used || 'None'}
        
        This diagnosis was generated using forward chaining inference based on the selected symptoms.
        ${currentDiagnosis.confidence >= 80 ? 'High confidence indicates strong match with PMK patterns.' : 
          currentDiagnosis.confidence >= 60 ? 'Moderate confidence suggests possible PMK infection.' :
          'Low confidence indicates uncertain diagnosis, requiring further examination.'}
    `;
    
    showAlert(explanation, 'info', true);
}

// Clear form
function clearForm() {
    // Clear image
    const imagePreview = document.getElementById('image-preview');
    if (imagePreview) {
        imagePreview.src = '';
        imagePreview.style.display = 'none';
    }
    
    const imageInput = document.getElementById('image-input');
    if (imageInput) {
        imageInput.value = '';
    }
    
    const analysisResults = document.getElementById('image-analysis-results');
    if (analysisResults) {
        analysisResults.style.display = 'none';
    }
    
    // Clear symptoms selection
    document.querySelectorAll('.symptom-checkbox').forEach(checkbox => {
        checkbox.checked = false;
    });
    
    const autoSection = document.getElementById('auto-detected-symptoms');
    if (autoSection) {
        autoSection.style.display = 'none';
    }
    
    // Clear additional notes
    const additionalNotes = document.getElementById('additional-notes');
    if (additionalNotes) {
        additionalNotes.value = '';
    }
    
    // Clear results
    const resultsDiv = document.getElementById('diagnosis-results');
    if (resultsDiv) {
        resultsDiv.style.display = 'none';
    }
    
    // Reset variables
    detectedSymptoms = [];
    currentSymptoms = [];
    currentDiagnosis = null;
    
    // Update button
    updateDiagnosisButton();
    
    showAlert('Form cleared successfully', 'info');
}

// Utility functions
function setupEventListeners() {
    // Search history
    const searchInput = document.getElementById('history-search');
    if (searchInput) {
        searchInput.addEventListener('input', debounce(searchHistory, 300));
    }
    
    // Clear search
    const clearSearchBtn = document.getElementById('clear-search');
    if (clearSearchBtn) {
        clearSearchBtn.addEventListener('click', clearSearch);
    }
}

function searchHistory() {
    const searchTerm = document.getElementById('history-search').value.toLowerCase();
    const historyItems = document.querySelectorAll('.history-item');
    
    historyItems.forEach(item => {
        const text = item.textContent.toLowerCase();
        item.style.display = text.includes(searchTerm) ? 'block' : 'none';
    });
}

function clearSearch() {
    const searchInput = document.getElementById('history-search');
    if (searchInput) {
        searchInput.value = '';
        searchHistory();
    }
}

function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

function showLoading(elementId, show) {
    const element = document.getElementById(elementId);
    if (element) {
        element.style.display = show ? 'block' : 'none';
    }
    isLoading = show;
    
    // Disable buttons while loading
    const buttons = document.querySelectorAll('button');
    buttons.forEach(button => {
        if (show) {
            button.setAttribute('disabled', 'disabled');
        } else {
            button.removeAttribute('disabled');
        }
    });
}

function showAlert(message, type = 'info', long = false) {
    // Remove existing alerts
    const existingAlerts = document.querySelectorAll('.custom-alert');
    existingAlerts.forEach(alert => alert.remove());
    
    // Create alert element
    const alertDiv = document.createElement('div');
    alertDiv.className = `custom-alert alert alert-${type} alert-dismissible fade show`;
    alertDiv.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        z-index: 9999;
        min-width: 300px;
        max-width: 500px;
        box-shadow: 0 5px 15px rgba(0,0,0,0.2);
        animation: slideInRight 0.3s ease-out;
    `;
    
    alertDiv.innerHTML = `
        <div class="d-flex">
            <div class="flex-grow-1">
                <strong>${type.charAt(0).toUpperCase() + type.slice(1)}!</strong>
                ${message}
            </div>
            <button type="button" class="btn-close" onclick="this.parentElement.parentElement.remove()"></button>
        </div>
    `;
    
    // Add to body
    document.body.appendChild(alertDiv);
    
    // Auto-remove after delay
    const delay = long ? 10000 : 5000;
    setTimeout(() => {
        if (alertDiv.parentNode) {
            alertDiv.classList.remove('show');
            setTimeout(() => alertDiv.remove(), 300);
        }
    }, delay);
}

// Add CSS animation
const style = document.createElement('style');
style.textContent = `
    @keyframes slideInRight {
        from {
            transform: translateX(100%);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
`;
document.head.appendChild(style);

// Make functions available globally
window.showTab = showTab;
window.performDiagnosis = performDiagnosis;
window.clearForm = clearForm;
window.viewHistoryDetail = viewHistoryDetail;
window.exportDiagnosis = exportDiagnosis;
window.saveDiagnosis = saveDiagnosis;
window.printDiagnosis = printDiagnosis;
window.explainDiagnosis = explainDiagnosis;
window.updateSelectedSymptoms = updateSelectedSymptoms;