// Document Hub - Main App JS
// Cache-busted via timestamp in script src

// ===== State =====
let currentFolder = 'all';
let isSearching = false;
let expandedSections = {};
let openMode = localStorage.getItem('openMode') || 'browser';
let currentFile = null;
let currentFileList = [];
let zoomLevel = 100;
let thumbSize = localStorage.getItem('thumbSize') || 'md';

// ===== DOM =====
const searchInput = document.getElementById('search-input');
const searchBtn = document.getElementById('search-btn');
const clearSearchBtn = document.getElementById('clear-search');
const fileGrid = document.getElementById('file-grid');
const searchResults = document.getElementById('search-results');
const searchInfo = document.getElementById('search-info');
const searchResultsCount = document.getElementById('search-results-count');
const searchQueryDisplay = document.getElementById('search-query-display');
const headerStats = document.getElementById('total-files');
const navBtns = document.querySelectorAll('.nav-btn');
const openModeToggle = document.getElementById('open-mode-toggle');
const viewerPanel = document.getElementById('viewer-panel');
const viewerLoading = document.getElementById('viewer-loading');
const viewerFrame = document.getElementById('viewer-frame');
const pdfViewer = document.getElementById('pdf-viewer');
const viewerFileName = document.getElementById('viewer-file-name');
const viewerFileMeta = document.getElementById('viewer-file-meta');
const mainLayout = document.getElementById('main-layout');

// ===== Init =====
(function init() {
    headerStats.textContent = document.querySelectorAll('.file-card').length;

    document.querySelectorAll('.folder-contents').forEach(el => {
        expandedSections[el.id.replace('contents-', '')] = true;
    });

    updateOpenModeToggle();
    loadThumbnails();
    rebuildFileList();
    applyThumbSize(thumbSize);
})();

// ===== Thumbnail Size Toggle =====
function applyThumbSize(size) {
    thumbSize = size;
    localStorage.setItem('thumbSize', size);
    document.body.classList.remove('size-sm', 'size-md', 'size-lg');
    document.body.classList.add('size-' + size);
    document.querySelectorAll('.size-btn').forEach(b => {
        b.classList.toggle('active', b.dataset.size === size);
    });
}
document.querySelectorAll('.size-btn').forEach(btn => {
    btn.addEventListener('click', () => applyThumbSize(btn.dataset.size));
});

// ===== Open Mode Toggle =====
function updateOpenModeToggle() {
    openModeToggle.querySelectorAll('.mode-label').forEach(l => {
        l.classList.toggle('active', l.dataset.mode === openMode);
    });
}
openModeToggle.querySelectorAll('.mode-label').forEach(l => {
    l.addEventListener('click', () => {
        openMode = l.dataset.mode;
        localStorage.setItem('openMode', openMode);
        updateOpenModeToggle();
    });
});

// ===== Section Toggle =====
function toggleSection(folder) {
    const contents = document.getElementById('contents-' + folder);
    const icon = document.getElementById('toggle-' + folder);
    if (!contents) return;
    if (expandedSections[folder]) {
        contents.classList.add('collapsed');
        icon.classList.replace('fa-chevron-down', 'fa-chevron-right');
        expandedSections[folder] = false;
    } else {
        contents.classList.remove('collapsed');
        icon.classList.replace('fa-chevron-right', 'fa-chevron-down');
        expandedSections[folder] = true;
    }
}

// ===== Thumbnails =====
function loadThumbnails() {
    document.querySelectorAll('.file-card').forEach(card => {
        const path = card.dataset.path;
        if (!path) return;
        const thumbEl = card.querySelector('.card-thumb');
        fetch(`/thumb_for_path?path=${encodeURIComponent(path)}`)
            .then(r => r.json())
            .then(data => {
                thumbEl.innerHTML = data.url
                    ? `<img src="${data.url}" alt="" loading="lazy">`
                    : `<div class="thumb-placeholder"><i class="fas fa-file"></i></div>`;
            })
            .catch(() => { thumbEl.innerHTML = `<div class="thumb-placeholder"><i class="fas fa-file"></i></div>`; });
    });
}

// ===== Folder Nav =====
navBtns.forEach(btn => {
    btn.addEventListener('click', () => {
        navBtns.forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        currentFolder = btn.dataset.folder;
        if (isSearching) clearSearch();
        filterByFolder(currentFolder);
        rebuildFileList();
    });
});

function filterByFolder(folder) {
    document.querySelectorAll('.folder-section').forEach(s => {
        s.style.display = (folder === 'all' || s.dataset.folder === folder) ? '' : 'none';
    });
}

// ===== File List =====
function rebuildFileList() {
    currentFileList = [];
    const container = isSearching ? searchResults : fileGrid;
    container.querySelectorAll('.file-card').forEach(card => {
        const section = card.closest('.folder-section');
        if (!section || section.style.display !== 'none') currentFileList.push(card);
    });
}

// ===== File Click =====
function handleFileClick(card) {
    document.querySelectorAll('.file-card').forEach(c => c.classList.remove('selected'));
    card.classList.add('selected');

    if (openMode === 'device') {
        fetch(`/open?path=${encodeURIComponent(card.dataset.path)}`);
    } else {
        openInViewer(card.dataset.path, card.dataset.name, card.dataset.ext);
    }
}

// ===== Viewer =====
function openInViewer(path, name, ext) {
    currentFile = { path, name, ext };
    mainLayout.classList.add('viewer-open');
    viewerFileName.textContent = name;
    viewerFileMeta.textContent = ext;

    if (ext.toLowerCase() === 'pdf') { showPdf(path); return; }

    viewerLoading.style.display = 'flex';
    viewerFrame.style.display = 'none';

    fetch(`/api/convert_status?path=${encodeURIComponent(path)}`)
        .then(r => r.json())
        .then(data => {
            if (data.status === 'ready' && data.path) showPdf(data.path);
            else if (data.status === 'converting') pollConversion(path);
            else startConversion(path);
        })
        .catch(() => { viewerLoading.style.display = 'none'; showViewerError('Connection error'); });
}

function startConversion(path) {
    simulateLoadingBar();
    fetch('/api/convert', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ path })
    })
    .then(r => r.json())
    .then(data => {
        if (data.status === 'ready' && data.path) { hideLoadingBar(); showPdf(data.path); }
        else if (data.status === 'converting') pollConversion(path);
        else { hideLoadingBar(); showViewerError(data.message || 'Conversion failed'); }
    })
    .catch(() => { hideLoadingBar(); showViewerError('Request failed'); });
}

function pollConversion(path) {
    simulateLoadingBar();
    const iv = setInterval(() => {
        fetch(`/api/convert_status?path=${encodeURIComponent(path)}`)
            .then(r => r.json())
            .then(data => {
                if (data.status === 'ready' && data.path) { clearInterval(iv); hideLoadingBar(); showPdf(data.path); }
                else if (data.status === 'error') { clearInterval(iv); hideLoadingBar(); showViewerError(data.message); }
            })
            .catch(() => { clearInterval(iv); hideLoadingBar(); showViewerError('Lost connection'); });
    }, 2000);
}

function showPdf(pdfPath) {
    viewerLoading.style.display = 'none';
    viewerFrame.style.display = 'block';
    pdfViewer.src = `/view?path=${encodeURIComponent(pdfPath)}#zoom=page-fit`;
}

function showViewerError(msg) {
    viewerLoading.innerHTML = `<div class="viewer-error"><i class="fas fa-exclamation-circle"></i><p>${msg}</p><button onclick="resetLoading()">Dismiss</button></div>`;
}

function resetLoading() {
    viewerLoading.innerHTML = `<div class="loading-spinner"><i class="fas fa-circle-notch fa-spin"></i><span>Preparing document...</span></div><div class="loading-bar"><div class="loading-bar-fill" id="loading-bar-fill"></div></div>`;
    viewerLoading.style.display = 'none';
}

function closeViewer() {
    currentFile = null;
    pdfViewer.src = '';
    mainLayout.classList.remove('viewer-open');
    resetLoading();
    document.querySelectorAll('.file-card').forEach(c => c.classList.remove('selected'));
}

function simulateLoadingBar() {
    const f = document.getElementById('loading-bar-fill');
    if (!f) return;
    f.style.width = '0%'; f.style.transition = 'none';
    setTimeout(() => { f.style.transition = 'width 8s ease-in-out'; f.style.width = '85%'; }, 50);
}

function hideLoadingBar() {
    const f = document.getElementById('loading-bar-fill');
    if (!f) return;
    f.style.transition = 'width 0.3s'; f.style.width = '100%';
    setTimeout(() => { f.style.width = '0%'; }, 400);
}

// ===== Toolbar =====
document.getElementById('viewer-close').addEventListener('click', closeViewer);
document.getElementById('viewer-open-external').addEventListener('click', () => {
    if (currentFile) fetch(`/open?path=${encodeURIComponent(currentFile.path)}`);
});
document.getElementById('viewer-zoom-in').addEventListener('click', () => {
    zoomLevel = Math.min(zoomLevel + 25, 300);
    pdfViewer.src = pdfViewer.src.replace(/zoom=[^#]*/, `zoom=${zoomLevel}`);
});
document.getElementById('viewer-zoom-out').addEventListener('click', () => {
    zoomLevel = Math.max(zoomLevel - 25, 50);
    pdfViewer.src = pdfViewer.src.replace(/zoom=[^#]*/, `zoom=${zoomLevel}`);
});

// ===== Prev / Next =====
document.getElementById('viewer-prev').addEventListener('click', () => navigateFile(-1));
document.getElementById('viewer-next').addEventListener('click', () => navigateFile(1));

function navigateFile(dir) {
    if (!currentFile || !currentFileList.length) return;
    const idx = currentFileList.findIndex(c => c.dataset.path === currentFile.path);
    if (idx === -1) return;
    const next = idx + dir;
    if (next >= 0 && next < currentFileList.length) handleFileClick(currentFileList[next]);
}

// ===== Keyboard =====
document.addEventListener('keydown', e => {
    if (e.target.tagName === 'INPUT') return;
    if (e.key === 'ArrowLeft') navigateFile(-1);
    if (e.key === 'ArrowRight') navigateFile(1);
    if (e.key === 'Escape') closeViewer();
});

// ===== Swipe Gestures on Viewer =====
let touchStartX = 0, touchStartY = 0;
viewerPanel.addEventListener('touchstart', e => {
    touchStartX = e.touches[0].clientX;
    touchStartY = e.touches[0].clientY;
}, { passive: true });

viewerPanel.addEventListener('touchend', e => {
    const dx = e.changedTouches[0].clientX - touchStartX;
    const dy = e.changedTouches[0].clientY - touchStartY;
    if (Math.abs(dx) > Math.abs(dy) && Math.abs(dx) > 60) {
        if (dx < 0) navigateFile(1);
        else navigateFile(-1);
    }
}, { passive: true });

// ===== Search =====
searchBtn.addEventListener('click', doSearch);
searchInput.addEventListener('keypress', e => { if (e.key === 'Enter') doSearch(); });
searchInput.addEventListener('input', () => {
    clearSearchBtn.style.display = searchInput.value ? 'flex' : 'none';
});
clearSearchBtn.addEventListener('click', clearSearch);

function doSearch() {
    const query = searchInput.value.trim();
    if (!query) return;
    isSearching = true;
    searchInfo.style.display = 'flex';
    searchQueryDisplay.textContent = `"${query}"`;
    searchResults.style.display = '';
    fileGrid.style.display = 'none';
    searchResults.innerHTML = '<div class="loading-spinner"><i class="fas fa-spinner fa-spin"></i> Searching...</div>';

    fetch(`/search?q=${encodeURIComponent(query)}`)
        .then(r => r.json())
        .then(data => {
            searchResultsCount.textContent = `${data.length} result${data.length !== 1 ? 's' : ''}`;
            renderSearchResults(data);
            rebuildFileList();
        })
        .catch(() => { searchResults.innerHTML = '<p class="error-msg">Search failed.</p>'; });
}

function renderSearchResults(results) {
    if (!results.length) {
        searchResults.innerHTML = '<div class="no-results"><i class="fas fa-search"></i><h3>No results found</h3></div>';
        return;
    }
    const grouped = {};
    results.forEach(f => {
        if (!grouped[f.folder]) grouped[f.folder] = {};
        if (!grouped[f.folder][f.subfolder]) grouped[f.folder][f.subfolder] = [];
        grouped[f.folder][f.subfolder].push(f);
    });

    let html = '';
    for (const folder in grouped) {
        const color = getFolderColor(folder);
        const title = folder.replace(/[-_]/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
        const total = Object.values(grouped[folder]).reduce((s, a) => s + a.length, 0);

        html += `<div class="folder-section" data-folder="${folder}">
            <div class="folder-header-main" style="border-left-color:${color}">
                <h2><span class="folder-dot" style="background:${color}"></span>${title}
                <span class="file-count">(${total})</span></h2></div>`;

        for (const sub in grouped[folder]) {
            const files = grouped[folder][sub];
            if (sub) {
                const subTitle = sub.replace(/[-_]/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
                html += `<div class="subfolder-header" style="--folder-color:${color}">
                    <i class="fas fa-angle-right subfolder-arrow"></i>
                    <span class="subfolder-label">${subTitle}</span>
                    <span class="subfolder-count">${files.length}</span></div>`;
            }
            html += '<div class="file-grid-inner">';
            files.forEach(f => {
                const match = f.match_type === 'content'
                    ? '<span class="match-badge content-match"><i class="fas fa-file-alt"></i> Content</span>'
                    : '<span class="match-badge name-match"><i class="fas fa-font"></i> Name</span>';
                html += `<div class="file-card" data-path="${f.path}" data-name="${f.name}"
                    data-folder="${folder}" data-subfolder="${f.subfolder}" data-ext="${f.ext}"
                    onclick="handleFileClick(this)">
                    <div class="card-thumb"><div class="thumb-loading"><i class="fas fa-spinner fa-spin"></i></div></div>
                    <div class="card-body">
                        <div class="card-name" title="${f.name}">${f.name}</div>
                        <div class="card-meta">
                            <span class="badge ext-${f.ext.toLowerCase()}">${f.ext}</span>
                            <span class="file-size">${(f.size / 1024).toFixed(1)} KB</span>${match}
                        </div>
                    </div></div>`;
            });
            html += '</div>';
        }
        html += '</div>';
    }
    searchResults.innerHTML = html;

    searchResults.querySelectorAll('.file-card').forEach(card => {
        const path = card.dataset.path;
        fetch(`/thumb_for_path?path=${encodeURIComponent(path)}`)
            .then(r => r.json())
            .then(data => {
                card.querySelector('.card-thumb').innerHTML = data.url
                    ? `<img src="${data.url}" alt="" loading="lazy">`
                    : `<div class="thumb-placeholder"><i class="fas fa-file"></i></div>`;
            })
            .catch(() => { card.querySelector('.card-thumb').innerHTML = `<div class="thumb-placeholder"><i class="fas fa-file"></i></div>`; });
    });
}

function clearSearch() {
    isSearching = false;
    searchInput.value = '';
    clearSearchBtn.style.display = 'none';
    searchInfo.style.display = 'none';
    searchResults.style.display = 'none';
    fileGrid.style.display = '';
    filterByFolder(currentFolder);
    rebuildFileList();
}

function getFolderColor(folder) {
    const btn = document.querySelector(`.nav-btn[data-folder="${folder}"]`);
    return (btn && btn.dataset.color) ? btn.dataset.color : '#3b82f6';
}

// ===== Power Off =====
const powerOffBtn = document.getElementById('power-off-btn');
if (powerOffBtn) {
    powerOffBtn.addEventListener('click', () => {
        const pwd = prompt('Enter power off password:');
        if (pwd === 'aninit') {
            if (confirm('Do you actually want to power off the PC?')) {
                fetch('/api/poweroff', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ password: pwd })
                })
                .then(r => r.json())
                .then(data => {
                    if (data.status === 'ok') {
                        alert('Powering off PC...');
                    } else {
                        alert('Failed to power off: ' + data.message);
                    }
                })
                .catch(() => alert('Network error during power off request.'));
            }
        } else if (pwd !== null) {
            alert('Incorrect password.');
        }
    });
}
