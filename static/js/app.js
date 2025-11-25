// API Configuration
const API_BASE_URL = window.location.origin;

// State
let selectedFile = null;
let sourceContent = '';
let activeTab = 'text'; // 'text' or 'file'
let selectedContentType = 'auto'; // Track selected content type
let generatedContentTypes = new Set(); // Track which content types have been generated
let messageCount = 0;
const MAX_MESSAGES = 10; // Limit on chat messages

// DOM Elements
const statusIndicator = document.getElementById('statusIndicator');
const statusText = statusIndicator.querySelector('.status-text');

// Upload section
const uploadSection = document.getElementById('uploadSection');
const sourceContentInput = document.getElementById('sourceContentInput');
const startChatBtn = document.getElementById('startChatBtn');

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

// Chat section
const chatSection = document.getElementById('chatSection');
const sourceBadge = document.getElementById('sourceBadge');
const changeSourceBtn = document.getElementById('changeSourceBtn');
const chatMessages = document.getElementById('chatMessages');
const chatInput = document.getElementById('chatInput');
const tokenCount = document.getElementById('tokenCount');
const sendBtn = document.getElementById('sendBtn');

// Loading & Error
const loadingIndicator = document.getElementById('loadingIndicator');
const errorToast = document.getElementById('errorToast');
const errorText = document.getElementById('errorText');
const closeToastBtn = document.getElementById('closeToastBtn');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    checkHealth();
    setupEventListeners();
});

// Event Listeners
function setupEventListeners() {
    // Source content input
    sourceContentInput.addEventListener('input', updateStartChatButton);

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

    // Start chat button
    startChatBtn.addEventListener('click', startChat);

    // Chat input
    chatInput.addEventListener('input', () => {
        const length = chatInput.value.length;
        tokenCount.textContent = length;
        sendBtn.disabled = chatInput.value.trim().length === 0;
    });

    // Send button
    sendBtn.addEventListener('click', handleSendMessage);

    // Enter key in chat input
    chatInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey && !sendBtn.disabled) {
            e.preventDefault();
            handleSendMessage();
        }
    });

    // Change source button
    changeSourceBtn.addEventListener('click', resetToUpload);

    // Close error toast
    closeToastBtn.addEventListener('click', hideError);

    // Quick action buttons (delegated event)
    chatMessages.addEventListener('click', (e) => {
        const btn = e.target.closest('.content-type-btn');
        if (btn && !btn.disabled) {
            const contentType = btn.dataset.type;
            selectContentType(contentType);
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

    updateStartChatButton();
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
        showError(`Unsupported file type. Please upload PDF, DOCX, or TXT files.`);
        return;
    }

    // Validate file size (10MB max)
    const maxSize = 10 * 1024 * 1024;
    if (file.size > maxSize) {
        showError('File size exceeds 10MB limit.');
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

    updateStartChatButton();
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

    updateStartChatButton();
}

// Update Start Chat Button State
function updateStartChatButton() {
    let hasSource = false;

    if (activeTab === 'text') {
        hasSource = sourceContentInput.value.trim().length > 0;
    } else {
        hasSource = selectedFile !== null;
    }

    startChatBtn.disabled = !hasSource;
}

// Start Chat
function startChat() {
    // Store source content
    if (activeTab === 'text') {
        sourceContent = sourceContentInput.value.trim();
    }

    // Update source badge
    if (activeTab === 'text') {
        sourceBadge.textContent = '📝 Text Source';
    } else {
        sourceBadge.textContent = `📄 ${selectedFile.name}`;
    }

    // Hide upload section, show chat section
    uploadSection.style.display = 'none';
    chatSection.style.display = 'block';

    // Reset chat state
    generatedContentTypes.clear();
    messageCount = 0;
    selectedContentType = 'auto';

    // Reset quick action buttons
    const quickActionBtns = document.querySelectorAll('.content-type-btn');
    quickActionBtns.forEach(btn => {
        btn.classList.remove('active');
        btn.disabled = false;
    });

    // Scroll to top
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

// Reset to Upload
function resetToUpload() {
    // Clear chat messages (keep initial message)
    const systemMessage = chatMessages.querySelector('.system-message');
    chatMessages.innerHTML = '';
    if (systemMessage) {
        chatMessages.appendChild(systemMessage);
    }

    // Reset quick action buttons
    selectedContentType = 'auto';
    updateQuickActionButtons();

    // Show upload section, hide chat section
    chatSection.style.display = 'none';
    uploadSection.style.display = 'block';

    // Reset state
    generatedContentTypes.clear();
    messageCount = 0;
    chatInput.value = '';
    tokenCount.textContent = '0';
    sendBtn.disabled = true;
}

// Select Content Type
function selectContentType(contentType) {
    // Update selected content type
    selectedContentType = contentType;

    // Update button states
    const quickActionBtns = document.querySelectorAll('.content-type-btn');
    quickActionBtns.forEach(btn => {
        if (btn.dataset.type === contentType) {
            btn.classList.add('active');
        } else {
            btn.classList.remove('active');
        }
    });
}

// Handle Send Message
async function handleSendMessage() {
    const message = chatInput.value.trim();

    if (!message || messageCount >= MAX_MESSAGES) {
        if (messageCount >= MAX_MESSAGES) {
            showError(`You've reached the maximum of ${MAX_MESSAGES} messages per session. Please start a new session.`);
        }
        return;
    }

    // Check if this content type was already generated
    if (selectedContentType !== 'auto' && generatedContentTypes.has(selectedContentType)) {
        showError(`You've already generated ${formatContentType(selectedContentType)}. Please select a different type.`);
        return;
    }

    // Add user message to chat
    addUserMessage(message);

    // Clear input
    chatInput.value = '';
    tokenCount.textContent = '0';
    sendBtn.disabled = true;

    // Increment message count
    messageCount++;

    // Show loading
    showLoadingInChat();

    try {
        // Generate content with selected content type
        const result = await generateContent(message, selectedContentType !== 'auto' ? selectedContentType : null);

        // Hide loading
        hideLoadingInChat();

        // Add AI response
        addAIMessage(result.content_type, result.generated_content);

        // Mark content type as generated
        generatedContentTypes.add(result.content_type);
        updateQuickActionButtons();

    } catch (error) {
        hideLoadingInChat();
        showError(error.message);
    }
}

// Generate Content
async function generateContent(query = null, contentType = null) {
    let response;

    if (activeTab === 'text') {
        // Text input mode
        const payload = {
            query: query || `Create ${formatContentType(contentType)}`,
            source_content: sourceContent
        };

        if (contentType) {
            payload.content_type = contentType;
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
        const formData = new FormData();
        formData.append('file', selectedFile);
        formData.append('query', query || `Create ${formatContentType(contentType)}`);

        if (contentType) {
            formData.append('content_type', contentType);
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

    if (!data.success) {
        throw new Error(data.error || 'Unknown error');
    }

    return {
        content_type: data.content_type,
        generated_content: data.generated_content
    };
}

// Add User Message
function addUserMessage(message) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'user-message';
    messageDiv.innerHTML = `
        <div class="user-message-content">${escapeHtml(message)}</div>
    `;
    chatMessages.appendChild(messageDiv);
    scrollToBottom();
}

// Add AI Message
function addAIMessage(contentType, content) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'ai-message';
    messageDiv.innerHTML = `
        <div class="ai-message-content">
            <span class="content-type-badge">${formatContentType(contentType)}</span>
            <div class="generated-content">${escapeHtml(content)}</div>
            <div class="message-actions">
                <button class="copy-btn-small" onclick="copyContent(this)">
                    <span>📋</span> Copy
                </button>
            </div>
        </div>
    `;
    chatMessages.appendChild(messageDiv);
    scrollToBottom();
}

// Copy Content
window.copyContent = async function(button) {
    const messageContent = button.closest('.ai-message-content');
    const content = messageContent.querySelector('.generated-content').textContent;

    try {
        await navigator.clipboard.writeText(content);

        // Visual feedback
        const originalHTML = button.innerHTML;
        button.innerHTML = '<span>✓</span> Copied!';
        button.style.background = 'var(--success)';
        button.style.color = 'white';

        setTimeout(() => {
            button.innerHTML = originalHTML;
            button.style.background = '';
            button.style.color = '';
        }, 2000);
    } catch (error) {
        console.error('Copy failed:', error);
        showError('Failed to copy content');
    }
};

// Update Quick Action Buttons
function updateQuickActionButtons() {
    const quickActionBtns = document.querySelectorAll('.content-type-btn');
    quickActionBtns.forEach(btn => {
        const type = btn.dataset.type;
        if (generatedContentTypes.has(type)) {
            btn.disabled = true;
            btn.classList.remove('active');
        } else {
            btn.disabled = false;
        }
    });
}

// Show Loading in Chat
function showLoadingInChat() {
    loadingIndicator.style.display = 'flex';
    chatMessages.appendChild(loadingIndicator);
    scrollToBottom();
}

// Hide Loading in Chat
function hideLoadingInChat() {
    loadingIndicator.style.display = 'none';
}

// Show Error
function showError(message) {
    errorText.textContent = message;
    errorToast.style.display = 'flex';

    // Auto-hide after 5 seconds
    setTimeout(() => {
        hideError();
    }, 5000);
}

// Hide Error
function hideError() {
    errorToast.style.display = 'none';
}

// Scroll to Bottom
function scrollToBottom() {
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// Format Content Type
function formatContentType(type) {
    return type.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
}

// Escape HTML
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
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
