// AI Short Video Factory — Review Studio App JS

let currentTab = 'pending';
let allItems = [];
let selectedItem = null;
let isGenerating = false;

// DOM Elements
const itemsListEl = document.getElementById('itemsList');
const searchInputEl = document.getElementById('searchInput');
const mainVideoEl = document.getElementById('mainVideo');
const videoPlaceholderEl = document.getElementById('videoPlaceholder');
const actionBarEl = document.getElementById('actionBar');

const inspectorEmptyEl = document.getElementById('inspectorEmpty');
const inspectorContentEl = document.getElementById('inspectorContent');
const statusBannerEl = document.getElementById('statusBanner');
const statusTextEl = document.getElementById('statusText');

const countPendingEl = document.getElementById('countPending');
const countApprovedEl = document.getElementById('countApproved');
const countRejectedEl = document.getElementById('countRejected');

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
  loadItems();
  checkGenerateStatus();
});

// Switch Tabs
function switchTab(tabName) {
  currentTab = tabName;
  document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.classList.toggle('active', btn.dataset.tab === tabName);
  });
  renderItemsList();
}

// Load items from API
async function loadItems() {
  try {
    const res = await fetch('/api/items');
    if (!res.ok) throw new Error('Không thể tải danh sách video');
    const data = await res.json();
    
    // Update stats counts
    countPendingEl.textContent = data.counts.pending || 0;
    countApprovedEl.textContent = data.counts.approved || 0;
    countRejectedEl.textContent = data.counts.rejected || 0;

    allItems = data.items || [];
    renderItemsList();

    // Re-select currently selected item if still present, or select first item
    if (selectedItem) {
      const stillExists = allItems.find(i => i.id === selectedItem.id && i.status === currentTab);
      if (stillExists) {
        selectItem(stillExists);
      } else {
        selectFirstItemOfTab();
      }
    } else {
      selectFirstItemOfTab();
    }
  } catch (err) {
    showToast('Lỗi: ' + err.message, 'error');
  }
}

function selectFirstItemOfTab() {
  const tabItems = getFilteredItems();
  if (tabItems.length > 0) {
    selectItem(tabItems[0]);
  } else {
    clearSelection();
  }
}

function getFilteredItems() {
  const query = searchInputEl.value.trim().toLowerCase();
  return allItems.filter(item => {
    if (item.status !== currentTab) return false;
    if (!query) return true;
    const titleMatch = (item.title || '').toLowerCase().includes(query);
    const idMatch = (item.id || '').toLowerCase().includes(query);
    const sourceMatch = (item.source || '').toLowerCase().includes(query);
    return titleMatch || idMatch || sourceMatch;
  });
}

function renderItemsList() {
  const items = getFilteredItems();
  
  if (items.length === 0) {
    let emptyMsg = 'Không có video nào trong hàng đợi này.';
    if (currentTab === 'pending') emptyMsg = '🎉 Tuyệt vời! Không còn video nào chờ duyệt.';
    else if (currentTab === 'approved') emptyMsg = 'Chưa có video nào được duyệt.';
    else if (currentTab === 'rejected') emptyMsg = 'Chưa có video nào bị từ chối.';
    
    itemsListEl.innerHTML = `<div class="empty-state">${emptyMsg}</div>`;
    return;
  }

  itemsListEl.innerHTML = items.map(item => {
    const isActive = selectedItem && selectedItem.id === item.id;
    const badgeClass = (item.source || '').toLowerCase().replace(/[^a-z0-9]/g, '');
    const dateFormatted = formatTimestamp(item.id);

    return `
      <div class="item-card ${isActive ? 'active' : ''}" onclick="selectItemById('${item.id}')">
        <div class="item-header">
          <span class="badge ${badgeClass}">${escapeHtml(item.source || 'Tin tức')}</span>
          <span class="item-time">${dateFormatted}</span>
        </div>
        <div class="item-title">${escapeHtml(item.title || item.id)}</div>
        <div class="item-meta">
          <span>⏱️ ${item.duration ? item.duration + 's' : '~35s'}</span>
          <span>📝 ${item.word_count ? item.word_count + ' từ' : ''}</span>
        </div>
      </div>
    `;
  }).join('');
}

function filterItems() {
  renderItemsList();
}

function selectItemById(id) {
  const item = allItems.find(i => i.id === id);
  if (item) selectItem(item);
}

function selectItem(item) {
  selectedItem = item;
  renderItemsList();

  // Load video player
  videoPlaceholderEl.style.display = 'none';
  mainVideoEl.src = `/media/${item.status}/${item.id}/video.mp4`;
  mainVideoEl.load();

  // Show action buttons ONLY for pending tab
  actionBarEl.style.display = (item.status === 'pending') ? 'flex' : 'none';

  // Load inspector details
  inspectorEmptyEl.style.display = 'none';
  inspectorContentEl.style.display = 'flex';

  // Update Status Banner
  statusBannerEl.className = `status-banner ${item.status}`;
  if (item.status === 'pending') statusTextEl.textContent = 'Trạng thái: Đang chờ duyệt (Needs Review)';
  else if (item.status === 'approved') statusTextEl.textContent = 'Trạng thái: ĐÃ DUYỆT (Approved)';
  else if (item.status === 'rejected') statusTextEl.textContent = 'Trạng thái: ĐÃ TỪ CHỐI (Rejected)';

  // Update Source News
  const sourceName = item.source || 'Tin tức';
  const badgeEl = document.getElementById('sourceBadge');
  badgeEl.textContent = sourceName;
  badgeEl.className = 'badge ' + sourceName.toLowerCase().replace(/[^a-z0-9]/g, '');
  
  const sourceLinkEl = document.getElementById('sourceLink');
  if (item.url) {
    sourceLinkEl.href = item.url;
    sourceLinkEl.style.display = 'inline-block';
  } else {
    sourceLinkEl.style.display = 'none';
  }

  document.getElementById('sourceTitle').textContent = item.title || 'Không có tiêu đề';
  document.getElementById('sourceSummary').textContent = item.source_summary || item.summary || 'Không có tóm tắt.';

  // Update AI Script
  document.getElementById('scriptWordsPill').textContent = `${item.word_count || 0} từ`;
  document.getElementById('scriptDurationPill').textContent = `~${item.estimated_duration_sec || 0}s`;

  document.getElementById('scriptHook').textContent = item.hook || 'Không có hook';
  document.getElementById('scriptBody').textContent = item.body || 'Không có body';
  document.getElementById('scriptEnding').textContent = item.ending || 'Không có ending';

  // Update Visual Storyboard Breakdown
  const visualSection = document.getElementById('visualBreakdownSection');
  const visualList = document.getElementById('visualScenesList');
  const storyboard = item.visual_storyboard || (item.scenes ? { scenes: item.scenes } : null);

  if (storyboard && storyboard.scenes && storyboard.scenes.length > 0) {
    visualSection.style.display = 'block';
    visualList.innerHTML = storyboard.scenes.map(s => {
      const visualsHtml = (s.visuals || []).map(v => {
        const prov = (v.style && v.style.provenance) ? v.style.provenance : null;
        let typeBadge = `<span class="badge ${v.type}">${v.type}</span>`;
        let provDetails = '';

        if (prov) {
          const scorePercent = Math.round((prov.score || 0.8) * 100);
          typeBadge = `<span class="badge ${prov.source_type || v.type}">${prov.source_type === 'article_image' ? '📸 Ảnh bài báo' : (prov.source_type === 'article_screenshot' ? '📰 Ảnh chụp bài báo' : '📁 Tư liệu')}</span>`;
          provDetails = `
            <div class="visual-prov">
              <div class="prov-source"><strong>Nguồn:</strong> ${prov.source_name || 'Báo chí'} ${prov.source_url ? `<a href="${prov.source_url}" target="_blank">🔗 Mở link</a>` : ''}</div>
              ${prov.caption ? `<div class="prov-caption"><em>"${prov.caption}"</em></div>` : ''}
              <div class="prov-score">🎯 Độ khớp: <strong>${scorePercent}%</strong> • Intent: <code>${prov.intent || s.visual_intent || 'evidence'}</code></div>
            </div>
          `;
        } else if (v.value) {
          typeBadge = `<span class="badge stat">🎯 Số liệu: ${v.value}</span>`;
        }

        return `
          <div class="visual-card-item">
            <div class="visual-header">
              ${typeBadge}
              <span class="visual-timing">${v.start}s ➔ ${v.end}s</span>
            </div>
            ${provDetails}
          </div>
        `;
      }).join('');

      return `
        <div class="scene-item">
          <div class="scene-header">
            <span class="scene-num">Scene ${s.scene}</span>
            <span class="scene-timing">${s.start}s – ${s.end}s</span>
            <span class="scene-purpose pill">${s.purpose || 'explain'}</span>
          </div>
          <p class="scene-text">"${s.text}"</p>
          <div class="scene-visuals">${visualsHtml || '<span class="no-visual">Chế độ hiển thị: Background + Subtitle Karaoke (No Visual)</span>'}</div>
        </div>
      `;
    }).join('');
  } else {
    visualSection.style.display = 'none';
    visualList.innerHTML = '';
  }

  // Update Asset Links
  document.getElementById('linkRawVideo').href = `/media/${item.status}/${item.id}/video.mp4`;
  document.getElementById('linkRawScript').href = `/media/${item.status}/${item.id}/script.json`;
  document.getElementById('linkRawSub').href = `/media/${item.status}/${item.id}/subtitle.ass`;
  document.getElementById('linkRawVoice').href = `/media/${item.status}/${item.id}/voice.mp3`;
  document.getElementById('linkRawMixed').href = `/media/${item.status}/${item.id}/audio_mixed.m4a`;

  // Review Note Section
  const reviewNoteSection = document.getElementById('reviewNoteSection');
  if (item.review_status === 'approved' && item.reviewer_note) {
    reviewNoteSection.style.display = 'block';
    document.getElementById('reviewNoteText').textContent = '💬 Ghi chú: ' + item.reviewer_note;
    document.getElementById('reviewedAtText').textContent = 'Thời gian duyệt: ' + (item.reviewed_at || '');
  } else if (item.review_status === 'rejected' && item.rejection_reason) {
    reviewNoteSection.style.display = 'block';
    document.getElementById('reviewNoteText').textContent = '⚠️ Lý do từ chối: ' + item.rejection_reason;
    document.getElementById('reviewedAtText').textContent = 'Thời gian từ chối: ' + (item.reviewed_at || '');
  } else {
    reviewNoteSection.style.display = 'none';
  }
}

function clearSelection() {
  selectedItem = null;
  mainVideoEl.pause();
  mainVideoEl.src = '';
  videoPlaceholderEl.style.display = 'flex';
  actionBarEl.style.display = 'none';
  inspectorEmptyEl.style.display = 'flex';
  inspectorContentEl.style.display = 'none';
  renderItemsList();
}

// Modal actions
function openApproveModal() {
  document.getElementById('approveNote').value = '';
  document.getElementById('modalApprove').classList.add('active');
}

function openRejectModal() {
  document.getElementById('rejectReason').value = '';
  document.getElementById('modalReject').classList.add('active');
}

function closeModal(modalId) {
  document.getElementById(modalId).classList.remove('active');
}

// Submit Approve
async function submitApprove() {
  if (!selectedItem) return;
  const note = document.getElementById('approveNote').value.trim();
  closeModal('modalApprove');

  try {
    const res = await fetch(`/api/items/${selectedItem.id}/approve`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ note })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Duyệt video thất bại');

    showToast('✅ Đã phê duyệt video thành công!', 'success');
    await loadItems();
  } catch (err) {
    showToast('Lỗi: ' + err.message, 'error');
  }
}

// Submit Reject
async function submitReject() {
  if (!selectedItem) return;
  const reason = document.getElementById('rejectReason').value.trim();
  closeModal('modalReject');

  try {
    const res = await fetch(`/api/items/${selectedItem.id}/reject`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ reason })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Từ chối video thất bại');

    showToast('🔴 Đã chuyển video sang danh sách từ chối.', 'success');
    await loadItems();
  } catch (err) {
    showToast('Lỗi: ' + err.message, 'error');
  }
}

// Trigger Generate
async function triggerGenerate() {
  if (isGenerating) return;
  
  try {
    const res = await fetch('/api/generate', { method: 'POST' });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Không thể khởi động tiến trình tạo video');

    isGenerating = true;
    showGenOverlay('Đang tạo video mới...', 'Đang crawl tin tức, gọi AI và render video bằng FFmpeg (khoảng 30-45 giây)...');
    pollGenerateStatus();
  } catch (err) {
    showToast('Lỗi: ' + err.message, 'error');
  }
}

async function checkGenerateStatus() {
  try {
    const res = await fetch('/api/generate/status');
    const data = await res.json();
    if (data.is_running) {
      isGenerating = true;
      showGenOverlay('Tiến trình tạo video đang chạy...', 'Vui lòng chờ trong giây lát...');
      pollGenerateStatus();
    }
  } catch (_) {}
}

function pollGenerateStatus() {
  const interval = setInterval(async () => {
    try {
      const res = await fetch('/api/generate/status');
      const data = await res.json();
      if (!data.is_running) {
        clearInterval(interval);
        isGenerating = false;
        hideGenOverlay();

        if (data.last_result === 'success') {
          showToast('🎉 Đã tạo xong video mới và thêm vào hàng chờ duyệt!', 'success');
          await loadItems();
        } else if (data.last_result === 'error') {
          showToast('❌ Quá trình tạo video gặp lỗi: ' + (data.last_error || 'Không rõ'), 'error');
        }
      }
    } catch (_) {
      clearInterval(interval);
      isGenerating = false;
      hideGenOverlay();
    }
  }, 2000);
}

function showGenOverlay(title, detail) {
  document.getElementById('genTitle').textContent = title;
  document.getElementById('genDetail').textContent = detail;
  document.getElementById('genStatusOverlay').style.display = 'flex';
}

function hideGenOverlay() {
  document.getElementById('genStatusOverlay').style.display = 'none';
}

// Helpers
function showToast(message, type = 'success') {
  const container = document.getElementById('toastContainer');
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => {
    toast.remove();
  }, 3500);
}

function formatTimestamp(folderName) {
  // Format: YYYYMMDD_HHMMSS_id
  const parts = folderName.split('_');
  if (parts.length >= 2 && parts[0].length === 8 && parts[1].length === 6) {
    const d = parts[0];
    const t = parts[1];
    return `${t.slice(0,2)}:${t.slice(2,4)} - ${d.slice(6,8)}/${d.slice(4,6)}`;
  }
  return folderName;
}

function escapeHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}
