// app.js

// Global State
let currentTasks = [];

document.addEventListener('DOMContentLoaded', () => {
    initLogStream();
});

// === API Interactions ===

function analyzeUrl() {
    const url = document.getElementById('url-input').value.trim();
    if (!url) return alert('請輸入網址');

    setLoading(true);

    // Get settings
    const browser = document.getElementById('browser-select').value;
    const client = 'auto'; // Simplified: always 'auto' since Node.js handles everything

    fetch('/api/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            url: url,
            browser: browser,
            client: client
        })
    })
        .then(res => res.json())
        .then(data => {
            setLoading(false);
            if (data.status === 'success') {
                renderResults(data.data);
            } else {
                logError(data.message);
                alert('分析失敗: ' + data.message);
            }
        })
        .catch(err => {
            setLoading(false);
            logError(err);
        });
}

function startDownload() {
    const path = document.getElementById('dl-path').value;
    const browser = document.getElementById('browser-select').value;
    const client = 'auto'; // Simplified: always 'auto' since Node.js handles everything
    const merge = true;
    const audioOnly = document.getElementById('audio-only').checked;

    // Iterate over displayed cards to get checked status and custom titles simple version, we assume all displayed are targets or we grab IDs
    // But for simplicity, we send the original list or just the url if single.
    // Ideally we iterate DOM to see what's checked.

    const tasks = currentTasks.map(item => ({
        url: item.webpage_url || item.url,
        title: item.title
    }));

    if (tasks.length === 0) return alert('沒有可下載的任務');

    fetch('/api/download', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            tasks: tasks,
            options: {
                path: path,
                browser: browser,
                merge: merge,
                audio_only: audioOnly,
                client: client // Pass selected client (auto/android/ios/tv)
            }
        })
    })
        .then(res => res.json())
        .then(data => {
            logSystem('下載任務已發送...');
        });
}

// === UI Rendering ===

function renderResults(data) {
    const container = document.getElementById('cards-grid');
    const wrapper = document.getElementById('results-container');
    const empty = document.getElementById('empty-state');
    const header = document.getElementById('playlist-header');

    container.innerHTML = '';
    empty.classList.add('hidden');
    wrapper.classList.remove('hidden');

    let items = [];
    if (data._type === 'playlist') {
        header.classList.remove('hidden');
        document.getElementById('playlist-title').innerText = data.title;
        items = data.entries;
    } else {
        header.classList.add('hidden');
        items = [data];
    }

    currentTasks = items; // Store for download

    items.forEach((video, index) => {
        const card = document.createElement('div');
        card.className = "glass p-4 rounded-lg flex gap-4 hover:bg-white/5 transition group items-start";
        card.innerHTML = `
            <div class="flex items-center pt-2">
                <input type="checkbox" checked class="w-5 h-5 accent-indigo-500 cursor-pointer video-check" data-index="${index}">
            </div>
            <div class="w-32 h-20 bg-gray-800 rounded overflow-hidden shrink-0 relative group-hover:ring-1 ring-white/20">
                <img src="${video.thumbnail || ''}" class="w-full h-full object-cover opacity-80 group-hover:opacity-100 transition">
                <div class="absolute bottom-1 right-1 bg-black/80 text-xs px-1 rounded text-white font-mono">
                    ${formatDuration(video.duration)}
                </div>
            </div>
            <div class="flex-1 min-w-0 flex flex-col gap-2">
                <div class="flex flex-col">
                    <label class="text-[10px] text-gray-500 uppercase font-bold tracking-wider">FILENAME (RENAME)</label>
                    <input type="text" value="${video.title.replace(/"/g, '&quot;')}" 
                        class="bg-transparent border-b border-gray-600 focus:border-blue-500 text-white text-sm font-medium focus:outline-none py-1 w-full transition placeholder-gray-600 video-title-input">
                </div>
                <div class="flex items-center gap-2">
                    <span class="text-xs text-gray-400 bg-white/10 px-2 py-0.5 rounded border border-white/5">${video.uploader || 'YouTube'}</span>
                    ${video.view_count ? `<span class="text-xs text-gray-500">${formatViews(video.view_count)} views</span>` : ''}
                </div>
            </div>
        `;
        container.appendChild(card);
    });
}

function browseFolder() {
    fetch('/api/browse_folder', { method: 'POST' })
        .then(res => res.json())
        .then(data => {
            if (data.status === 'success') {
                document.getElementById('dl-path').value = data.path;
            }
        })
        .catch(logError);
}

// === Utils & Console ===

function setLoading(isLoading) {
    const btn = document.getElementById('analyze-btn');
    const txt = document.getElementById('analyze-text');
    if (isLoading) {
        btn.disabled = true;
        btn.classList.add('opacity-50', 'cursor-not-allowed');
        txt.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i> 用力分析中...';
    } else {
        btn.disabled = false;
        btn.classList.remove('opacity-50', 'cursor-not-allowed');
        txt.innerText = '分析';
    }
}

function initLogStream() {
    const eventSource = new EventSource('/api/stream_logs');
    eventSource.onmessage = function (e) {
        if (!e.data) return;
        const msg = e.data;
        logSystem(msg);
    };
}

function logSystem(msg) {
    const consoleDiv = document.getElementById('console-output');
    const line = document.createElement('div');

    // Style coloring
    if (msg.includes('ERROR') || msg.includes('錯誤')) line.className = "text-red-400 font-bold";
    else if (msg.includes('WARNING')) line.className = "text-yellow-400";
    else if (msg.includes('[PROGRESS]')) line.className = "text-blue-300"; // Progress specific
    else line.className = "text-gray-300";

    line.innerText = `> ${msg}`;
    consoleDiv.appendChild(line);
    consoleDiv.scrollTop = consoleDiv.scrollHeight;
}

function logError(msg) {
    logSystem(`ERROR: ${msg}`);
}

function clearConsole() {
    document.getElementById('console-output').innerHTML = '';
}

function formatDuration(seconds) {
    if (!seconds) return "--:--";
    const min = Math.floor(seconds / 60);
    const sec = seconds % 60;
    return `${min}:${sec.toString().padStart(2, '0')}`;
}

function formatViews(num) {
    if (num >= 1000000) return (num / 1000000).toFixed(1) + 'M';
    if (num >= 1000) return (num / 1000).toFixed(1) + 'K';
    return num;
}
