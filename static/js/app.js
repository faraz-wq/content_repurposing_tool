// API Configuration
const API_BASE_URL = window.location.origin;

// State
let selectedContentType = 'auto';
let selectedFile = null;
let activeTab = 'text'; // 'text' or 'file'

// DOM Elements
const queryInput = document.getElementById('queryInput');
const charCount = document.getElementById('charCount');
const sourceContentInput = document.getElementById('sourceContentInput');
const contentTypeButtons = document.querySelectorAll('.content-type-btn');
const generateBtn = document.getElementById('generateBtn');
const statusIndicator = document.getElementById('statusIndicator');
const statusText = statusIndicator.querySelector('.status-text');

// Tab elements
const tabButtons = document.querySelectorAll('.tab-btn');
const textTab = document.getElementById('textTab');
const fileTab = document.getElementById('fileTab');

// File upload elements
const fileUploadArea = document.getElementById('fileUploadArea');
const fileInput = document.getElementById('fileInput');
const uploadPlaceholder = document.querySelector('.upload-placeholder');
const fileInfo = document.getElementById('fileInfo');
const fileName = document.getElementById('fileName');
const removeFileBtn = document.getElementById('removeFileBtn');

// Section elements
const inputSection = document.querySelector('.input-section');
const outputSection = document.getElementById('outputSection');
const loadingSection = document.getElementById('loadingSection');
const errorSection = document.getElementById('errorSection');

const outputContent = document.getElementById('outputContent');
const contentTypeBadge = document.getElementById('contentTypeBadge');
const sourcesList = document.getElementById('sourcesList');
const sourcesSection = document.getElementById('sourcesSection');

const copyBtn = document.getElementById('copyBtn');
const newGenerationBtn = document.getElementById('newGenerationBtn');
const retryBtn = document.getElementById('retryBtn');

const loadingText = document.getElementById('loadingText');
const loadingSteps = [
    document.getElementById('step1'),
    document.getElementById('step2'),
    document.getElementById('step3')
];

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    checkHealth();
    setupEventListeners();
    updateGenerateButton();
});

// Event Listeners
function setupEventListeners() {
    // Query input
    queryInput.addEventListener('input', () => {
        const length = queryInput.value.length;
        charCount.textContent = length;
        updateGenerateButton();
    });

    // Source content input
    sourceContentInput.addEventListener('input', updateGenerateButton);

    // Content type selection
    contentTypeButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            contentTypeButtons.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            selectedContentType = btn.dataset.type;
        });
    });

    // Tab switching
    tabButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            const tab = btn.dataset.tab;
            switchTab(tab);
        });
    });

    // File upload area click
    fileUploadArea.addEventListener('click', (e) => {
        if (e.target !== removeFileBtn && !removeFileBtn.contains(e.target)) {
            fileInput.click();
        }
    });

    // File input change
    fileInput.addEventListener('change', handleFileSelect);

    // Remove file button
    removeFileBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        removeFile();
    });

    // Drag and drop
    fileUploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        fileUploadArea.style.borderColor = 'var(--primary)';
    });

    fileUploadArea.addEventListener('dragleave', () => {
        fileUploadArea.style.borderColor = '';
    });

    fileUploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        fileUploadArea.style.borderColor = '';
        
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleFile(files[0]);
        }
    });

    // Generate button
    generateBtn.addEventListener('click', handleGenerate);

    // Copy button
    copyBtn.addEventListener('click', handleCopy);

    // New generation button
    newGenerationBtn.addEventListener('click', resetForm);

    // Retry button
    retryBtn.addEventListener('click', handleGenerate);

    // Enter key in textarea
    queryInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && e.ctrlKey && !generateBtn.disabled) {
            handleGenerate();
        }
    });
}

// Tab Switching
function switchTab(tab) {
    activeTab = tab;
    
    // Update tab buttons
    tabButtons.forEach(btn => {
        if (btn.dataset.tab === tab) {
            btn.classList.add('active');
        } else {
            btn.classList.remove('active');
        }
    });
    
    // Update tab content
    if (tab === 'text') {
        textTab.classList.add('active');
        fileTab.classList.remove('active');
    } else {
        textTab.classList.remove('active');
        fileTab.classList.add('active');
    }
    
    updateGenerateButton();
}

// File Handling
function handleFileSelect(e) {
    const file = e.target.files[0];
    if (file) {
        handleFile(file);
    }
}

function handleFile(file) {
    // Validate file type
    const allowedTypes = ['.pdf', '.docx', '.txt'];
    const fileExt = '.' + file.name.split('.').pop().toLowerCase();
    
    if (!allowedTypes.includes(fileExt)) {
        alert(`Unsupported file type. Please upload PDF, DOCX, or TXT files.`);
        return;
    }
    
    // Validate file size (10MB max)
    const maxSize = 10 * 1024 * 1024;
    if (file.size > maxSize) {
        alert('File size exceeds 10MB limit.');
        return;
    }
    
    selectedFile = file;
    
    // Update UI
    if (uploadPlaceholder) {
        uploadPlaceholder.style.display = 'none';
    }
    if (fileInfo) {
        fileInfo.style.display = 'flex';
        fileName.textContent = file.name;
    }
    
    updateGenerateButton();
}

function removeFile() {
    selectedFile = null;
    fileInput.value = '';
    
    // Update UI
    if (uploadPlaceholder) {
        uploadPlaceholder.style.display = 'flex';
    }
    if (fileInfo) {
        fileInfo.style.display = 'none';
        fileName.textContent = '';
    }
    
    updateGenerateButton();
}

// Update Generate Button State
function updateGenerateButton() {
    const hasQuery = queryInput.value.trim().length > 0;
    let hasSource = false;
    
    if (activeTab === 'text') {
        hasSource = sourceContentInput.value.trim().length > 0;
    } else {
        hasSource = selectedFile !== null;
    }
    
    generateBtn.disabled = !(hasQuery && hasSource);
}

// Check API Health
async function checkHealth() {
    try {
        const response = await fetch(`${API_BASE_URL}/health`);
        const data = await response.json();
        
        if (data.status === 'healthy') {
            statusIndicator.classList.add('healthy');
            statusText.textContent = 'Ready';
        } else {
            statusIndicator.classList.add('error');
            statusText.textContent = 'Not Ready';
        }
    } catch (error) {
        statusIndicator.classList.add('error');
        statusText.textContent = 'Offline';
        console.error('Health check failed:', error);
    }
}

// Handle Generate
async function handleGenerate() {
    const query = queryInput.value.trim();
    
    if (!query) {
        return;
    }

    // Show loading state
    showLoading();

    try {
        // Simulate loading steps
        animateLoadingSteps();

        let response;
        
        if (activeTab === 'text') {
            // Text input mode
            const sourceContent = sourceContentInput.value.trim();
            
            if (!sourceContent) {
                throw new Error('Please provide source content');
            }
            
            const payload = {
                query: query,
                source_content: sourceContent
            };

            if (selectedContentType !== 'auto') {
                payload.content_type = selectedContentType;
            }

            response = await fetch(`${API_BASE_URL}/api/v1/generate`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(payload)
            });
        } else {
            // File upload mode
            if (!selectedFile) {
                throw new Error('Please select a file');
            }
            
            const formData = new FormData();
            formData.append('file', selectedFile);
            formData.append('query', query);
            
            if (selectedContentType !== 'auto') {
                formData.append('content_type', selectedContentType);
            }

            response = await fetch(`${API_BASE_URL}/api/v1/generate-from-file`, {
                method: 'POST',
                body: formData
            });
        }

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.detail || 'Generation failed');
        }

        const data = await response.json();
        
        if (data.success) {
            showOutput(data);
        } else {
            throw new Error(data.error || 'Unknown error');
        }

    } catch (error) {
        showError(error.message);
    }
}

// Show Loading State
function showLoading() {
    inputSection.style.display = 'none';
    outputSection.style.display = 'none';
    errorSection.style.display = 'none';
    loadingSection.style.display = 'block';
}

// Animate Loading Steps
function animateLoadingSteps() {
    const messages = [
        'Processing content...',
        'Selecting best template...',
        'Generating content...'
    ];

    loadingSteps.forEach(step => step.classList.remove('active'));

    let currentStep = 0;
    const interval = setInterval(() => {
        if (currentStep < loadingSteps.length) {
            loadingSteps[currentStep].classList.add('active');
            loadingText.textContent = messages[currentStep];
            currentStep++;
        } else {
            clearInterval(interval);
        }
    }, 1500);
}

// Show Output
function showOutput(data) {
    loadingSection.style.display = 'none';
    outputSection.style.display = 'block';

    // Set content
    outputContent.textContent = data.generated_content;
    contentTypeBadge.textContent = data.content_type.replace('_', ' ');

    // Set sources
    if (data.sources && data.sources.length > 0) {
        sourcesSection.style.display = 'block';
        sourcesList.innerHTML = data.sources.map((source, index) => `
            <div class="source-item">
                <span class="source-name">[${index + 1}]</span>
                ${source.source} ${source.page > 0 ? `(Page ${source.page})` : ''}
            </div>
        `).join('');
    } else {
        sourcesSection.style.display = 'none';
    }

    // Scroll to output
    outputSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// Show Error
function showError(message) {
    loadingSection.style.display = 'none';
    errorSection.style.display = 'block';
    
    const errorMessage = document.getElementById('errorMessage');
    errorMessage.textContent = message;

    errorSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// Handle Copy
async function handleCopy() {
    try {
        await navigator.clipboard.writeText(outputContent.textContent);
        
        // Visual feedback
        const originalText = copyBtn.innerHTML;
        copyBtn.innerHTML = '<span class="copy-icon">✓</span> Copied!';
        copyBtn.style.background = 'var(--success)';
        
        setTimeout(() => {
            copyBtn.innerHTML = originalText;
            copyBtn.style.background = '';
        }, 2000);
    } catch (error) {
        console.error('Copy failed:', error);
    }
}

// Reset Form
function resetForm() {
    queryInput.value = '';
    sourceContentInput.value = '';
    charCount.textContent = '0';
    removeFile();
    generateBtn.disabled = true;
    
    outputSection.style.display = 'none';
    errorSection.style.display = 'none';
    loadingSection.style.display = 'none';
    inputSection.style.display = 'block';

    // Reset to auto-select
    contentTypeButtons.forEach(btn => {
        if (btn.dataset.type === 'auto') {
            btn.classList.add('active');
        } else {
            btn.classList.remove('active');
        }
    });
    selectedContentType = 'auto';

    // Reset to text tab
    switchTab('text');

    // Scroll to top
    window.scrollTo({ top: 0, behavior: 'smooth' });
}
