const { ipcRenderer } = require('electron');

// DOM Elements
const dropZone = document.getElementById('drop-zone');
const fileInfo = document.getElementById('file-info');
const fileNameDisplay = document.getElementById('file-name');
const clearFileBtn = document.getElementById('clear-file');
const convertBtn = document.getElementById('convert-btn');
const logContainer = document.getElementById('log-container');
const processingIndicator = document.getElementById('processing-indicator');
const modelSelect = document.getElementById('model-select');
const maxCharsInput = document.getElementById('max-chars');
const maxDurationInput = document.getElementById('max-duration');

let selectedFilePath = null;

// Logger
function log(message, type = 'info') {
    const line = document.createElement('div');
    line.classList.add('log-line');
    if (type === 'error') line.style.color = '#ef4444';
    if (type === 'success') line.style.color = '#22c55e';
    
    // Add timestamp
    const time = new Date().toLocaleTimeString([], { hour12: false, hour: '2-digit', minute:'2-digit', second:'2-digit' });
    line.textContent = `[${time}] ${message}`;
    
    logContainer.appendChild(line);
    logContainer.scrollTop = logContainer.scrollHeight;
}

// Reset UI state
function resetUI() {
    selectedFilePath = null;
    fileNameDisplay.textContent = '';
    fileInfo.classList.add('hidden');
    convertBtn.disabled = true;
    convertBtn.innerHTML = '<span class="btn-text">Initialize Conversion</span><span class="btn-icon">→</span>';
    processingIndicator.classList.add('hidden');
}

// File Selection Handling
function handleFileSelection(filePath) {
    if (!filePath) return;
    
    selectedFilePath = filePath;
    const name = filePath.split(/[/\\]/).pop();
    
    fileNameDisplay.textContent = name;
    fileInfo.classList.remove('hidden');
    convertBtn.disabled = false;
    log(`File mounted: ${name}`, 'success');
}

// Event Listeners
dropZone.addEventListener('click', async (e) => {
    // Prevent triggering if clicking the clear button area inside the dropzone (if it overlaps)
    if (e.target.closest('#clear-file')) return;
    
    const filePath = await ipcRenderer.invoke('select-file');
    handleFileSelection(filePath);
});

clearFileBtn.addEventListener('click', (e) => {
    e.stopPropagation();
    resetUI();
    log('File unmounted.');
});

dropZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    e.stopPropagation();
    dropZone.classList.add('active');
});

dropZone.addEventListener('dragleave', (e) => {
    e.preventDefault();
    e.stopPropagation();
    dropZone.classList.remove('active');
});

dropZone.addEventListener('drop', (e) => {
    e.preventDefault();
    e.stopPropagation();
    dropZone.classList.remove('active');
    
    const files = e.dataTransfer.files;
    if (files.length > 0) {
        handleFileSelection(files[0].path);
    }
});

// Conversion Logic
convertBtn.addEventListener('click', () => {
    if (!selectedFilePath) return;

    // UI Updates
    convertBtn.disabled = true;
    convertBtn.innerHTML = '<span class="btn-text">Converting...</span>';
    processingIndicator.classList.remove('hidden');
    
    // Clear previous logs except system init
    logContainer.innerHTML = ''; 
    log('Process initialized...', 'info');

    const options = {
        filePath: selectedFilePath,
        model: modelSelect.value,
        maxChars: parseInt(maxCharsInput.value),
        maxDuration: parseFloat(maxDurationInput.value)
    };

    ipcRenderer.send('convert-audio', options);
});

// IPC Listeners
ipcRenderer.on('conversion-log', (event, message) => {
    log(message.trim());
});

ipcRenderer.on('conversion-complete', (event, message) => {
    log('Process completed successfully.', 'success');
    convertBtn.innerHTML = '<span class="btn-text">Convert Another</span><span class="btn-icon">↻</span>';
    convertBtn.disabled = false;
    processingIndicator.classList.add('hidden');
});

ipcRenderer.on('conversion-error', (event, message) => {
    log(`Error: ${message}`, 'error');
    convertBtn.innerHTML = '<span class="btn-text">Retry</span><span class="btn-icon">⚠</span>';
    convertBtn.disabled = false;
    processingIndicator.classList.add('hidden');
});
