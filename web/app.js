/**
 * app.js — CYS MediaConverter Modern Web-Desktop UI
 * Connects frontend controls to Flask backend & MediaConverter engine.
 * Restored 1:1 previous layout with modern CSS styling.
 */

// ── App State ──────────────────────────────────────────────────
const state = {
  currentMode: 'video', // 'video' | 'audio' | 'image' | 'extract'
  queue: [], // array of { path, name, size, type, status, resultSize, savings, error }
  isConverting: false,
  autoSubfolder: true,
  customOutputDir: null,
  lastOutputDir: null,
  eventSource: null,
  logs: []
};

// ── Preset Definitions ─────────────────────────────────────────
// "Auto" = constant quality (CRF, near-lossless, file size follows the content).
// "Original" = keep the source untouched when nothing else changes (no re-encode), else match its bitrate.
// Fixed numbers are capped at the source bitrate by the engine, so they never bloat a file.
const VIDEO_BITRATE_AUTO = "Auto (Kualitas Terjaga - Rekomendasi)";
const VIDEO_BITRATE_ORIGINAL = "Original (Sesuai Sumber, Tanpa Kompres)";
const VIDEO_BITRATES = {
  "720p": [VIDEO_BITRATE_AUTO, VIDEO_BITRATE_ORIGINAL, "2500k (Standar YouTube)", "1500k (Hemat)", "4000k (Tinggi)"],
  "1080p": [VIDEO_BITRATE_AUTO, VIDEO_BITRATE_ORIGINAL, "4000k (Standar YouTube)", "2500k (Hemat)", "6000k (Tinggi)", "8000k (Sangat Tinggi)", "12000k (Maksimal)"],
  "4K": [VIDEO_BITRATE_AUTO, VIDEO_BITRATE_ORIGINAL, "15000k (Standar 4K)", "25000k (Tinggi)", "35000k (Maksimal / Pro)"],
  "Original": [VIDEO_BITRATE_ORIGINAL, VIDEO_BITRATE_AUTO]
};

const AUDIO_PROFILES = {
  "music_hq": {
    name: "🎧 Musik Kualitas Tinggi (192k - Jernih)",
    bitrate: "192k",
    channels: "Stereo",
    clarity: false,
    normalize: false
  },
  "music_balanced": {
    name: "🎵 Musik Standar (128k - Hemat)",
    bitrate: "128k",
    channels: "Stereo",
    clarity: false,
    normalize: false
  },
  "voice_clear": {
    name: "🎙️ Rekaman Suara / Voice Note (96k)",
    bitrate: "96k",
    channels: "Mono (Hemat Ukuran 50%)",
    clarity: true,
    normalize: true
  },
  "voice_balanced": {
    name: "🎙️ Podcast / Presentasi Suara (128k)",
    bitrate: "128k",
    channels: "Stereo",
    clarity: true,
    normalize: true
  },
  "audio_master": {
    name: "💎 Studio Audio Master (320k - Maksimal)",
    bitrate: "320k",
    channels: "Stereo",
    clarity: false,
    normalize: false
  },
  "audio_minimal": {
    name: "📦 Audio Minimalis (64k - Super Hemat)",
    bitrate: "64k",
    channels: "Mono (Hemat Ukuran 50%)",
    clarity: true,
    normalize: true
  },
  "custom": {
    name: "⚙️ Kustom / Manual",
    bitrate: "192k",
    channels: "Stereo",
    clarity: false,
    normalize: false
  }
};

// ── DOM Elements ───────────────────────────────────────────────
const DOM = {
  // Mode selection
  tabButtons: document.querySelectorAll('.tab-btn'),
  lblModeBadge: document.getElementById('lblModeBadge'),
  btnStartConvert: document.getElementById('btnStartConvert'),
  colHeaderResult: document.getElementById('colHeaderResult'),
  dropzoneIcon: document.getElementById('dropzoneIcon'),
  lblEmptyTitle: document.getElementById('lblEmptyTitle'),

  // Panels
  panelVideo: document.getElementById('panelVideo'),
  panelAudio: document.getElementById('panelAudio'),
  panelImage: document.getElementById('panelImage'),
  panelExtract: document.getElementById('panelExtract'),

  // Video Inputs
  selVideoRes: document.getElementById('selVideoRes'),
  selVideoFps: document.getElementById('selVideoFps'),
  selVideoCodec: document.getElementById('selVideoCodec'),
  selVideoBitrate: document.getElementById('selVideoBitrate'),
  txtCustomNameVideo: document.getElementById('txtCustomNameVideo'),

  // Audio Inputs
  selAudioPreset: document.getElementById('selAudioPreset'),
  selAudioBitrate: document.getElementById('selAudioBitrate'),
  selAudioChannels: document.getElementById('selAudioChannels'),
  switchClarity: document.getElementById('switchClarity'),
  switchNormalize: document.getElementById('switchNormalize'),

  // Image Inputs
  selImgTargetSize: document.getElementById('selImgTargetSize'),
  selImgRes: document.getElementById('selImgRes'),
  chkImgCrop: document.getElementById('chkImgCrop'),
  lblImgCropBadge: document.getElementById('lblImgCropBadge'),
  txtImgCropBadge: document.getElementById('txtImgCropBadge'),
  selImgFmt: document.getElementById('selImgFmt'),
  selImgQuality: document.getElementById('selImgQuality'),
  txtCustomNameImg: document.getElementById('txtCustomNameImg'),

  // Extract Inputs
  selExtractBitrate: document.getElementById('selExtractBitrate'),
  switchExtractClarity: document.getElementById('switchExtractClarity'),
  switchExtractNormalize: document.getElementById('switchExtractNormalize'),

  // Output Controls
  chkAutoSubfolder: document.getElementById('chkAutoSubfolder'),
  destDisplays: [
    document.getElementById('lblOutputDirDisplay'),
    document.getElementById('lblOutputDirDisplayAudio'),
    document.getElementById('lblOutputDirDisplayImg'),
    document.getElementById('lblOutputDirDisplayExtract')
  ].filter(Boolean),
  destButtons: [
    document.getElementById('btnChangeFolder'),
    document.getElementById('btnChangeFolderAudio'),
    document.getElementById('btnChangeFolderImg'),
    document.getElementById('btnChangeFolderExtract')
  ].filter(Boolean),

  // Action Buttons
  btnAddFiles: document.getElementById('btnAddFiles'),
  btnAddFolder: document.getElementById('btnAddFolder'),
  btnClearQueue: document.getElementById('btnClearQueue'),
  lblQueueCount: document.getElementById('lblQueueCount'),

  // Queue View
  queueList: document.getElementById('queueList'),
  dropzoneEmpty: document.getElementById('dropzoneEmpty'),

  // Footer & Status
  statusDot: document.getElementById('statusDot'),
  lblStatusText: document.getElementById('lblStatusText'),
  lblTotalSavings: document.getElementById('lblTotalSavings'),
  progressBarFill: document.getElementById('progressBarFill'),
  btnOpenOutputFolder: document.getElementById('btnOpenOutputFolder'),
  btnCancel: document.getElementById('btnCancel'),

  // Logs & Modals
  btnNavLogs: document.getElementById('btnNavLogs'),
  modalLogs: document.getElementById('modalLogs'),
  modalLogBody: document.getElementById('modalLogBody'),
  btnCloseLogs: document.getElementById('btnCloseLogs')
};

// ── Initialize App ─────────────────────────────────────────────
function init() {
  setupModeSwitching();
  populateAudioPresets();
  updateVideoBitrateOptions('720p');
  DOM.selVideoRes.value = '720p';
  DOM.selVideoFps.value = '30';
  setupSwitches();
  setupImageCropControls();
  setupOutputFolder();
  setupQueueActions();
  setupDragAndDrop();
  setupLogModal();
  setupConversionEvents();
  log("[SYSTEM] MediaConverter Web UI terhubung & siap digunakan.");
}

// ── Mode Switching ─────────────────────────────────────────────
function setupModeSwitching() {
  DOM.tabButtons.forEach(btn => {
    btn.addEventListener('click', () => {
      const mode = btn.dataset.mode;
      if (!mode || mode === state.currentMode) return;
      setMode(mode);
    });
  });

  DOM.selVideoRes.addEventListener('change', (e) => {
    updateVideoBitrateOptions(e.target.value);
  });
}

function setMode(mode) {
  state.currentMode = mode;

  // Update button active classes
  DOM.tabButtons.forEach(b => {
    b.classList.toggle('active', b.dataset.mode === mode);
  });

  // Hide all panels
  DOM.panelVideo.style.display = 'none';
  DOM.panelAudio.style.display = 'none';
  DOM.panelImage.style.display = 'none';
  DOM.panelExtract.style.display = 'none';

  if (mode === 'video') {
    DOM.panelVideo.style.display = 'grid';
    DOM.lblModeBadge.textContent = 'Mode: Video MP4';
    DOM.btnStartConvert.innerHTML = '<span>▶</span> Mulai Konversi ke MP4';
    DOM.colHeaderResult.textContent = 'Ukuran MP4';
    DOM.dropzoneIcon.textContent = '🎬';
  } else if (mode === 'audio') {
    DOM.panelAudio.style.display = 'grid';
    DOM.lblModeBadge.textContent = 'Mode: Audio MP3';
    DOM.btnStartConvert.innerHTML = '<span>▶</span> Mulai Konversi ke MP3';
    DOM.colHeaderResult.textContent = 'Ukuran MP3';
    DOM.dropzoneIcon.textContent = '🎵';
  } else if (mode === 'image') {
    DOM.panelImage.style.display = 'grid';
    DOM.lblModeBadge.textContent = 'Mode: Kompres Gambar';
    DOM.btnStartConvert.innerHTML = '<span>▶</span> Mulai Kompres Gambar';
    DOM.colHeaderResult.textContent = 'Ukuran Gambar';
    DOM.dropzoneIcon.textContent = '🖼️';
  } else if (mode === 'extract') {
    DOM.panelExtract.style.display = 'grid';
    DOM.lblModeBadge.textContent = 'Mode: Ekstrak Audio';
    DOM.btnStartConvert.innerHTML = '<span>▶</span> Mulai Ekstrak Audio';
    DOM.colHeaderResult.textContent = 'Ukuran MP3';
    DOM.dropzoneIcon.textContent = '🎙️';
  }

  log(`[MODE] Beralih ke mode: ${mode.toUpperCase()}`);
}

function updateVideoBitrateOptions(res, defaultVal) {
  const bitrates = VIDEO_BITRATES[res] || VIDEO_BITRATES["720p"];
  DOM.selVideoBitrate.innerHTML = '';
  bitrates.forEach(b => {
    const opt = document.createElement('option');
    opt.value = b;
    opt.textContent = b;
    DOM.selVideoBitrate.appendChild(opt);
  });
  DOM.selVideoBitrate.value = defaultVal || bitrates[0];
}

// ── Audio Presets & Switches ───────────────────────────────────
function populateAudioPresets() {
  DOM.selAudioPreset.innerHTML = '';
  Object.keys(AUDIO_PROFILES).forEach(key => {
    const p = AUDIO_PROFILES[key];
    const opt = document.createElement('option');
    opt.value = key;
    opt.textContent = p.name;
    DOM.selAudioPreset.appendChild(opt);
  });

  // Default: Music HQ (192k)
  DOM.selAudioPreset.value = 'music_hq';
  DOM.selAudioBitrate.value = '192k';

  DOM.selAudioPreset.addEventListener('change', (e) => {
    const key = e.target.value;
    if (key === 'custom') return;
    const p = AUDIO_PROFILES[key];
    if (p) {
      DOM.selAudioBitrate.value = p.bitrate;
      DOM.selAudioChannels.value = p.channels;
      setSwitchState(DOM.switchClarity, p.clarity);
      setSwitchState(DOM.switchNormalize, p.normalize);
    }
  });

  // Manual change marks preset as custom
  [DOM.selAudioBitrate, DOM.selAudioChannels].forEach(el => {
    el.addEventListener('change', () => {
      DOM.selAudioPreset.value = 'custom';
    });
  });
}

function setupSwitches() {
  const switchList = [
    { el: DOM.switchClarity, onToggle: () => DOM.selAudioPreset.value = 'custom' },
    { el: DOM.switchNormalize, onToggle: () => DOM.selAudioPreset.value = 'custom' },
    { el: DOM.switchExtractClarity, onToggle: null },
    { el: DOM.switchExtractNormalize, onToggle: null }
  ];

  switchList.forEach(item => {
    if (!item.el) return;
    item.el.addEventListener('click', () => {
      const active = item.el.classList.toggle('active');
      if (item.onToggle) item.onToggle(active);
    });
  });
}

function setSwitchState(el, active) {
  if (el) el.classList.toggle('active', !!active);
}

function isSwitchActive(el) {
  return el ? el.classList.contains('active') : false;
}

function setupImageCropControls() {
  if (!DOM.chkImgCrop || !DOM.selImgRes) return;

  DOM.chkImgCrop.addEventListener('change', () => {
    if (DOM.lblImgCropBadge) {
      DOM.lblImgCropBadge.classList.toggle('active', DOM.chkImgCrop.checked);
    }
  });

  DOM.selImgRes.addEventListener('change', () => {
    const val = DOM.selImgRes.value;
    if (!DOM.txtImgCropBadge) return;
    if (val.includes('16:9')) {
      DOM.txtImgCropBadge.textContent = 'Crop Pas 16:9';
    } else if (val.includes('1:1')) {
      DOM.txtImgCropBadge.textContent = 'Crop Pas 1:1';
    } else if (val.includes('4:3')) {
      DOM.txtImgCropBadge.textContent = 'Crop Pas 4:3';
    } else {
      DOM.txtImgCropBadge.textContent = 'Crop Pas 16:9';
    }
  });
}

// ── Output Folder Setup ────────────────────────────────────────
function setupOutputFolder() {
  DOM.destButtons.forEach(btn => {
    btn.addEventListener('click', selectCustomOutputFolder);
  });

  DOM.btnOpenOutputFolder.addEventListener('click', () => {
    openOutputFolderInExplorer();
  });
}

function updateDestDisplay(text, color) {
  DOM.destDisplays.forEach(d => {
    d.textContent = text;
    if (color) d.style.color = color;
  });
}

async function selectCustomOutputFolder() {
  try {
    const res = await fetch('/api/select_output_dir', { method: 'POST' });
    const data = await res.json();
    if (data && data.folder) {
      state.customOutputDir = data.folder;
      state.autoSubfolder = false;
      if (DOM.chkAutoSubfolder) DOM.chkAutoSubfolder.checked = false;
      updateDestDisplay(data.folder, 'var(--text-primary)');
      log(`[CONFIG] Folder output dipilih: ${data.folder}`);
    }
  } catch (err) {
    console.error(err);
  }
}

async function openOutputFolderInExplorer() {
  try {
    await fetch('/api/open_folder', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ folder: state.lastOutputDir || state.customOutputDir || "" })
    });
  } catch (err) {
    console.error(err);
  }
}

// ── Queue Management & Actions ─────────────────────────────────
function setupQueueActions() {
  DOM.btnAddFiles.addEventListener('click', async () => {
    try {
      const res = await fetch('/api/browse_files', { method: 'POST' });
      const data = await res.json();
      if (data && data.files && data.files.length > 0) {
        addFilesToQueue(data.files);
      }
    } catch (err) {
      console.error(err);
    }
  });

  DOM.btnAddFolder.addEventListener('click', async () => {
    try {
      const res = await fetch('/api/browse_folder', { method: 'POST' });
      const data = await res.json();
      if (data && data.files && data.files.length > 0) {
        addFilesToQueue(data.files);
      }
    } catch (err) {
      console.error(err);
    }
  });

  DOM.btnClearQueue.addEventListener('click', () => {
    if (state.isConverting) return;
    state.queue = [];
    renderQueue();
    updateQueueStats();
    DOM.lblTotalSavings.style.display = 'none';
    DOM.progressBarFill.style.width = '0%';
    DOM.lblStatusText.textContent = 'Daftar antrean dibersihkan.';
    log('[QUEUE] Seluruh antrean file telah dibersihkan.');
  });
}

function addFilesToQueue(files) {
  const existingPaths = new Set(state.queue.map(f => f.path));
  let addedCount = 0;

  files.forEach(f => {
    if (!existingPaths.has(f.path)) {
      state.queue.push({
        path: f.path,
        name: f.name,
        size: f.size || 0,
        type: f.type || 'media',
        status: 'waiting', // waiting, processing, done, error
        resultSize: null,
        savings: null,
        error: null
      });
      existingPaths.add(f.path);
      addedCount++;
    }
  });

  if (addedCount > 0) {
    renderQueue();
    updateQueueStats();
    DOM.lblStatusText.textContent = `Menambahkan ${addedCount} berkas ke antrean.`;
    log(`[QUEUE] Menambahkan ${addedCount} berkas baru ke antrean.`);
  }
}

function renderQueue() {
  if (state.queue.length === 0) {
    DOM.queueList.innerHTML = '';
    DOM.queueList.appendChild(DOM.dropzoneEmpty);
    return;
  }

  DOM.queueList.innerHTML = '';

  state.queue.forEach((item, index) => {
    const row = document.createElement('div');
    row.className = 'queue-row';
    row.id = `queue-row-${index}`;

    // Icon & Type
    let iconClass = 'video';
    let iconSymbol = '🎬';
    if (item.type === 'audio') {
      iconClass = 'audio';
      iconSymbol = '🎵';
    } else if (item.type === 'image') {
      iconClass = 'image';
      iconSymbol = '🖼️';
    }

    // Status Pill
    let statusClass = 'waiting';
    let statusText = 'Menunggu';
    if (item.status === 'processing') {
      statusClass = 'processing';
      statusText = '<span class="spinner"></span> Proses...';
    } else if (item.status === 'done') {
      statusClass = 'done';
      statusText = '✓ Selesai';
    } else if (item.status === 'error') {
      statusClass = 'error';
      statusText = '✕ Gagal';
    }

    // Result Size & Savings
    const resultSizeText = item.resultSize ? formatBytes(item.resultSize) : '—';
    const savingsText = item.savings !== null ? item.savings : '—';

    row.innerHTML = `
      <div class="file-info-cell">
        <div class="file-icon ${iconClass}">${iconSymbol}</div>
        <div class="file-meta">
          <div class="file-title" title="${escapeHtml(item.path)}">${escapeHtml(item.name)}</div>
          <div class="file-sub">${escapeHtml(item.path)}</div>
        </div>
      </div>
      <div class="cell-center">${formatBytes(item.size)}</div>
      <div style="text-align: center;">
        <span class="status-pill ${statusClass}" id="row-status-${index}">${statusText}</span>
      </div>
      <div class="cell-center" id="row-result-${index}">${resultSizeText}</div>
      <div class="savings-label" id="row-savings-${index}">${savingsText}</div>
      <div>
        <button class="btn-row-del" data-index="${index}" title="Hapus dari antrean" ${state.isConverting ? 'disabled' : ''}>
          🗑️
        </button>
      </div>
    `;

    const removeBtn = row.querySelector('.btn-row-del');
    removeBtn.addEventListener('click', (e) => {
      const idx = parseInt(e.currentTarget.dataset.index, 10);
      removeFromQueue(idx);
    });

    DOM.queueList.appendChild(row);
  });
}

function removeFromQueue(index) {
  if (state.isConverting) return;
  const removed = state.queue.splice(index, 1);
  renderQueue();
  updateQueueStats();
  if (removed && removed[0]) {
    log(`[QUEUE] Menghapus: ${removed[0].name}`);
  }
}

function updateQueueStats() {
  const count = state.queue.length;
  let totalBytes = 0;
  state.queue.forEach(f => totalBytes += (f.size || 0));
  DOM.lblQueueCount.textContent = `Antrean: ${count} file (${formatBytes(totalBytes)})`;
}

// ── Drag & Drop ────────────────────────────────────────────────
function setupDragAndDrop() {
  const target = document.body;

  ['dragenter', 'dragover'].forEach(eventName => {
    target.addEventListener(eventName, (e) => {
      e.preventDefault();
      e.stopPropagation();
      DOM.dropzoneEmpty.classList.add('dragover');
    }, false);
  });

  ['dragleave', 'drop'].forEach(eventName => {
    target.addEventListener(eventName, (e) => {
      e.preventDefault();
      e.stopPropagation();
      DOM.dropzoneEmpty.classList.remove('dragover');
    }, false);
  });

  target.addEventListener('drop', async (e) => {
    const dt = e.dataTransfer;
    if (!dt) return;

    const files = dt.files;
    if (!files || files.length === 0) return;

    // In the app window, full paths come from main.py (pywebview) via window.handleNativeDrop.
    // Only Electron-style File.path or pywebviewFullPath are usable here.
    const paths = [];
    for (let i = 0; i < files.length; i++) {
      const p = files[i].pywebviewFullPath || files[i].path;
      if (p) paths.push(p);
    }

    if (paths.length > 0) {
      await inspectAndQueue(paths);
    } else if (!window.pywebview) {
      DOM.lblStatusText.textContent = 'Drag & drop hanya didukung di jendela aplikasi. Gunakan tombol Tambah File.';
    }
  });

  DOM.dropzoneEmpty.addEventListener('click', () => {
    DOM.btnAddFiles.click();
  });
}

async function inspectAndQueue(paths) {
  try {
    const res = await fetch('/api/inspect_files', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ paths })
    });
    const data = await res.json();
    if (data && data.files) {
      addFilesToQueue(data.files);
    }
  } catch (err) {
    console.error(err);
  }
}

// Called from main.py when files are dropped on the native app window.
window.handleNativeDrop = (paths) => {
  if (Array.isArray(paths) && paths.length > 0) inspectAndQueue(paths);
};

// ── Log Modal ──────────────────────────────────────────────────
function setupLogModal() {
  DOM.btnNavLogs.addEventListener('click', () => {
    DOM.modalLogs.classList.add('open');
  });

  DOM.btnCloseLogs.addEventListener('click', () => {
    DOM.modalLogs.classList.remove('open');
  });

  DOM.modalLogs.addEventListener('click', (e) => {
    if (e.target === DOM.modalLogs) {
      DOM.modalLogs.classList.remove('open');
    }
  });
}

function log(text) {
  const now = new Date().toTimeString().split(' ')[0];
  const line = `[${now}] ${text}`;
  state.logs.push(line);
  DOM.modalLogBody.textContent = state.logs.join('\n');
  DOM.modalLogBody.scrollTop = DOM.modalLogBody.scrollHeight;
}

// ── Conversion Execution & Real-time Progress (SSE) ────────────
function setupConversionEvents() {
  DOM.btnStartConvert.addEventListener('click', startConversion);
  DOM.btnCancel.addEventListener('click', cancelConversion);
}

async function startConversion() {
  if (state.queue.length === 0) {
    alert("Antrean file masih kosong. Silakan tambahkan file terlebih dahulu.");
    return;
  }
  if (state.isConverting) return;

  state.isConverting = true;
  DOM.statusDot.classList.add('active');
  DOM.btnStartConvert.disabled = true;
  DOM.btnCancel.style.display = 'block';
  DOM.btnOpenOutputFolder.disabled = true;
  DOM.lblTotalSavings.style.display = 'none';

  let settings = {};
  if (state.currentMode === 'video') {
    settings = {
      resolution: DOM.selVideoRes.value,
      fps: DOM.selVideoFps.value,
      codec: DOM.selVideoCodec.value,
      bitrate: DOM.selVideoBitrate.value,
      custom_name: DOM.txtCustomNameVideo.value.trim()
    };
  } else if (state.currentMode === 'audio') {
    settings = {
      preset: DOM.selAudioPreset.value,
      bitrate: DOM.selAudioBitrate.value,
      channels: DOM.selAudioChannels.value,
      clarity: isSwitchActive(DOM.switchClarity),
      normalize: isSwitchActive(DOM.switchNormalize)
    };
  } else if (state.currentMode === 'image') {
    settings = {
      target_size: DOM.selImgTargetSize.value,
      resolution: DOM.selImgRes.value,
      format: DOM.selImgFmt.value,
      quality: DOM.selImgQuality.value,
      custom_name: DOM.txtCustomNameImg.value.trim(),
      crop_16_9: DOM.chkImgCrop ? DOM.chkImgCrop.checked : false
    };
  } else if (state.currentMode === 'extract') {
    settings = {
      bitrate: DOM.selExtractBitrate.value,
      clarity: isSwitchActive(DOM.switchExtractClarity),
      normalize: isSwitchActive(DOM.switchExtractNormalize)
    };
  }

  // Reset row statuses
  state.queue.forEach((item, idx) => {
    item.status = 'waiting';
    item.resultSize = null;
    item.savings = null;
    const rowStatus = document.getElementById(`row-status-${idx}`);
    if (rowStatus) {
      rowStatus.className = 'status-pill waiting';
      rowStatus.textContent = 'Menunggu';
    }
  });

  log(`[CONVERT] Memulai proses batch (${state.queue.length} file) - Mode: ${state.currentMode.toUpperCase()}`);

  listenToProgress();

  try {
    const res = await fetch('/api/convert', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        mode: state.currentMode,
        files: state.queue.map(f => f.path),
        settings: settings,
        auto_subfolder: state.autoSubfolder,
        custom_output_dir: state.customOutputDir
      })
    });

    const data = await res.json();
    if (data.error) {
      alert(`Error: ${data.error}`);
      finishConversion();
    }
  } catch (err) {
    console.error(err);
    alert(`Terjadi kesalahan koneksi server: ${err}`);
    finishConversion();
  }
}

function listenToProgress() {
  if (state.eventSource) {
    state.eventSource.close();
  }

  state.eventSource = new EventSource('/api/progress');

  state.eventSource.onmessage = (event) => {
    try {
      const msg = JSON.parse(event.data);

      if (msg.log) {
        log(msg.log);
      }

      if (msg.status_text) {
        DOM.lblStatusText.textContent = msg.status_text;
      }

      if (typeof msg.percent === 'number') {
        DOM.progressBarFill.style.width = `${Math.min(100, Math.max(0, msg.percent))}%`;
      }

      // Update per-item row status
      if (typeof msg.item_index === 'number') {
        const idx = msg.item_index;
        const rowStatus = document.getElementById(`row-status-${idx}`);
        const rowResult = document.getElementById(`row-result-${idx}`);
        const rowSavings = document.getElementById(`row-savings-${idx}`);

        if (msg.item_status === 'processing' && rowStatus) {
          rowStatus.className = 'status-pill processing';
          rowStatus.innerHTML = '<span class="spinner"></span> Proses...';
        } else if (msg.item_status === 'done') {
          if (rowStatus) {
            rowStatus.className = 'status-pill done';
            rowStatus.textContent = '✓ Selesai';
          }
          if (rowResult && msg.result_size) {
            rowResult.textContent = formatBytes(msg.result_size);
          }
          if (rowSavings && msg.savings_str) {
            rowSavings.textContent = msg.savings_str;
          }
        } else if (msg.item_status === 'error') {
          if (rowStatus) {
            rowStatus.className = 'status-pill error';
            rowStatus.textContent = '✕ Gagal';
          }
        }
      }

      if (msg.last_output_dir) {
        state.lastOutputDir = msg.last_output_dir;
      }

      if (msg.done) {
        if (msg.total_savings_str) {
          DOM.lblTotalSavings.textContent = `🎉 ${msg.total_savings_str}`;
          DOM.lblTotalSavings.style.display = 'inline-block';
        }
        finishConversion();
      }
    } catch (err) {
      console.error(err);
    }
  };

  state.eventSource.onerror = () => {
    if (state.eventSource) {
      state.eventSource.close();
      state.eventSource = null;
    }
  };
}

async function cancelConversion() {
  try {
    await fetch('/api/cancel', { method: 'POST' });
    DOM.lblStatusText.textContent = 'Membatalkan konversi...';
    log('[CANCEL] Perintah pembatalan dikirim ke mesin.');
  } catch (err) {
    console.error(err);
  }
}

function finishConversion() {
  state.isConverting = false;
  DOM.statusDot.classList.remove('active');
  DOM.btnStartConvert.disabled = false;
  DOM.btnCancel.style.display = 'none';
  DOM.btnOpenOutputFolder.disabled = false;

  if (state.eventSource) {
    state.eventSource.close();
    state.eventSource = null;
  }

  log('[CONVERT] Siklus konversi selesai.');
}

// ── Utilities ──────────────────────────────────────────────────
function formatBytes(bytes) {
  if (bytes === 0 || !bytes) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(1))} ${sizes[i]}`;
}

function escapeHtml(str) {
  if (!str) return '';
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}

document.addEventListener('DOMContentLoaded', init);
