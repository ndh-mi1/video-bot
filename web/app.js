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

  const captionEl = document.getElementById('postCaptionText');
  const tagsEl = document.getElementById('postHashtags');
  const caption = item.post_caption || '';
  const tags = Array.isArray(item.hashtags) ? item.hashtags : [];
  if (captionEl) captionEl.value = caption;
  if (tagsEl) {
    tagsEl.innerHTML = tags.map(t => `<span class="hashtag-pill">${escapeHtml(t)}</span>`).join('');
  }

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
          const scorePercent = Math.round((prov.score || 0) * 100);
          typeBadge = `<span class="badge ${prov.source_type || v.type}">${prov.source_type || v.type}</span>`;
          provDetails = `
            <div class="prov-info">
              <div class="prov-source">📰 Nguồn: <strong>${prov.source_name || 'Báo chí'}</strong></div>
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
            <span class="scene-intent pill-outline">${s.visual_intent || 'none'}</span>
            <span class="scene-evidence pill-outline">EVD: ${s.evidence_value || 'low'}</span>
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

  // Render Interactive Scene Editor
  renderSceneEditor(item);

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

function copyPostCaption() {
  const captionEl = document.getElementById('postCaptionText');
  const tagsEl = document.getElementById('postHashtags');
  const caption = (captionEl && captionEl.value || '').trim();
  const tags = tagsEl
    ? Array.from(tagsEl.querySelectorAll('.hashtag-pill')).map(el => el.textContent.trim()).filter(Boolean)
    : [];
  const payload = [caption, tags.join(' ')].filter(Boolean).join('\n\n');
  if (!payload) {
    showToast('Chưa có caption để copy.', 'error');
    return;
  }
  navigator.clipboard.writeText(payload).then(() => {
    showToast('Đã copy caption + hashtag.', 'success');
  }).catch(() => {
    if (captionEl) {
      captionEl.select();
      document.execCommand('copy');
      showToast('Đã copy caption.', 'success');
    }
  });
}

// ==========================================
// SCENE & ELEMENT EDITOR FUNCTIONS
// ==========================================

function renderSceneEditor(item) {
  const editorListEl = document.getElementById('sceneEditorList');
  if (!editorListEl) return;

  const scenes = (item.scenes && item.scenes.length > 0) ? item.scenes :
                 (item.visual_storyboard && item.visual_storyboard.scenes && item.visual_storyboard.scenes.length > 0) ? item.visual_storyboard.scenes : [
    { scene: 1, purpose: 'hook', text: item.hook || '', layout_type: 'HOOK', visuals: [] },
    { scene: 2, purpose: 'explain', text: item.body || '', layout_type: 'C', visuals: [] },
    { scene: 3, purpose: 'cta', text: item.ending || '', layout_type: 'CTA', visuals: [] }
  ];

  editorListEl.innerHTML = scenes.map((s, idx) => {
    const layout = s.layout_type || (s.purpose === 'hook' ? 'HOOK' : (s.purpose === 'cta' ? 'CTA' : 'C'));
    const enableImg = s.enable_image !== false;
    
    // Tìm stat value/label nếu có
    let statVal = s.stat_value || (s.stat_data && s.stat_data.value) || '';
    let statLbl = s.stat_label || (s.stat_data && s.stat_data.label) || '';
    if (!statVal && s.visuals) {
      const statVis = s.visuals.find(v => v.type === 'stat' || v.value);
      if (statVis) {
        statVal = statVis.value || '';
        statLbl = statVis.text || '';
      }
    }

    // Tìm quote text/author nếu có
    let quoteText = (s.quote_data && s.quote_data.quote) || '';
    let quoteAuthor = (s.quote_data && s.quote_data.author) || '';

    // Tìm compare data nếu có
    let compTitle = (s.compare_data && s.compare_data.title) || '';
    let compLeftVal = (s.compare_data && s.compare_data.left_val) || '';
    let compLeftLbl = (s.compare_data && s.compare_data.left_lbl) || '';
    let compRightVal = (s.compare_data && s.compare_data.right_val) || '';
    let compRightLbl = (s.compare_data && s.compare_data.right_lbl) || '';

    const steps = (s.steps_data && s.steps_data.items) || [];
    const stepsTitle = (s.steps_data && s.steps_data.title) || '';
    const step1 = (steps[0] && (steps[0].text || steps[0])) || '';
    const step2 = (steps[1] && (steps[1].text || steps[1])) || '';
    const step3 = (steps[2] && (steps[2].text || steps[2])) || '';
    const step4 = (steps[3] && (steps[3].text || steps[3])) || '';
    const listTitle = (s.list_data && s.list_data.title) || '';
    const listItems = ((s.list_data && s.list_data.items) || []).join('\n');
    const rankVal = (s.rank_data && s.rank_data.value) || '';
    const rankLbl = (s.rank_data && s.rank_data.label) || '';
    const rankSub = (s.rank_data && s.rank_data.sub) || '';
    const noteBadge = (s.note_data && s.note_data.badge) || '';
    const noteText = (s.note_data && s.note_data.text) || '';
    const placeName = (s.place_data && s.place_data.place) || '';
    const placeFact = (s.place_data && s.place_data.fact) || '';

    // Tìm image path/url nếu có
    let imgPath = s.image_path || '';
    let imgUrl = s.image_url || '';
    if (!imgPath && !imgUrl && s.visuals) {
      const imgVis = s.visuals.find(v => v.asset_path && (v.type === 'article_image' || v.type === 'web_image' || v.type === 'image' || v.type === 'article_screenshot' || v.type === 'curated_local'));
      if (imgVis) {
        imgPath = imgVis.asset_path || '';
        const provUrl = (imgVis.style && imgVis.style.provenance && imgVis.style.provenance.original_asset_url) || '';
        if (provUrl && !provUrl.includes('.html') && !/vnexpress\.net|dantri\.com\.vn|tuoitre\.vn|vietnamnet\.vn|thanhnien\.vn/.test(provUrl)) {
          imgUrl = provUrl;
        }
      }
    }

    // Lấy giá trị chuỗi hiển thị trong ô input: ưu tiên imgPath thực tế nếu imgUrl là link bài báo
    let currentInputVal = imgPath || imgUrl || '';
    if (currentInputVal.includes('.html') || (currentInputVal.startsWith('http') && !/\.(jpg|jpeg|png|webp|avif)/i.test(currentInputVal) && imgPath)) {
      currentInputVal = imgPath;
    }

    const previewSrc = imgPath ? (imgPath.startsWith('http') ? imgPath : `/${imgPath}`) : (imgUrl && imgUrl.startsWith('http') ? imgUrl : '');
    const candidates = s.candidates || [];

    return `
      <div class="scene-editor-card" data-idx="${idx}">
        <div class="scene-card-header">
          <div class="scene-card-title">
            <span class="scene-badge">Scene ${idx + 1}</span>
            <span class="scene-purpose-tag">${s.purpose || 'explain'}</span>
          </div>
          <div class="scene-card-controls">
            <label>Bố cục (Layout):</label>
            <select class="form-select layout-select" onchange="onLayoutChange(${idx}, this.value)">
              <option value="HOOK" ${layout === 'HOOK' ? 'selected' : ''}>💡 HOOK (Mở đầu)</option>
              <option value="A" ${layout === 'A' ? 'selected' : ''}>🖼️ Layout A (Ảnh lớn + Caption)</option>
              <option value="B" ${layout === 'B' ? 'selected' : ''}>🔥 Layout B (Số liệu phóng to)</option>
              <option value="C" ${layout === 'C' ? 'selected' : ''}>📝 Layout C (Kinetic Text Cards)</option>
              <option value="D" ${layout === 'D' ? 'selected' : ''}>📜 Layout D (Trích dẫn nổi bật)</option>
              <option value="E" ${layout === 'E' ? 'selected' : ''}>⚖️ Layout E (So sánh / Trước-Sau)</option>
              <option value="F" ${layout === 'F' ? 'selected' : ''}>🧭 Layout F (Timeline / Các bước)</option>
              <option value="G" ${layout === 'G' ? 'selected' : ''}>📋 Layout G (Danh sách nổi bật)</option>
              <option value="H" ${layout === 'H' ? 'selected' : ''}>🏆 Layout H (Xếp hạng / Podium)</option>
              <option value="I" ${layout === 'I' ? 'selected' : ''}>⚠️ Layout I (Lưu ý / Cần nhớ)</option>
              <option value="J" ${layout === 'J' ? 'selected' : ''}>📍 Layout J (Địa danh)</option>
              <option value="CTA" ${layout === 'CTA' ? 'selected' : ''}>🏁 CTA (Kêu gọi kết bài)</option>
            </select>
            <button class="btn-icon btn-delete-scene" title="Xóa phân cảnh này" onclick="removeScene(${idx})">🗑️</button>
          </div>
        </div>

        <div class="scene-card-body">
          <div class="text-inputs-grid" style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 12px;">
            <div class="form-group" style="margin-bottom: 0;">
              <label style="display: flex; align-items: center; justify-content: space-between;">
                <span>🎙️ Lời thoại đọc (Voice Script):</span>
                <span style="font-size: 10px; color: var(--text-muted);">Giọng AI & Phụ đề đáy</span>
              </label>
              <textarea class="form-input scene-text-input" rows="2" placeholder="Nhập lời thoại của scene...">${escapeHtml(s.text || '')}</textarea>
            </div>
            <div class="form-group" style="margin-bottom: 0;">
              <label style="display: flex; align-items: center; justify-content: space-between;">
                <span>🖥️ Chữ trên màn hình (On-Screen):</span>
                <span style="font-size: 10px; color: var(--accent);">Hiện trên thẻ Card</span>
              </label>
              <textarea class="form-input scene-card-text-input" rows="2" placeholder="Tùy chọn: chữ giật tít trên Card (trống = lấy Voice Script)...">${escapeHtml(s.card_text || '')}</textarea>
            </div>
          </div>

          <!-- Section riêng cho Layout B (Số liệu phóng to) -->
          <div class="layout-specific-fields layout-b-fields" id="layoutB_${idx}" style="display: ${layout === 'B' ? 'grid' : 'none'};">
            <div class="form-group">
              <label>🔢 Giá trị số liệu phóng to:</label>
              <input type="text" class="form-input scene-stat-val" value="${escapeHtml(statVal)}" placeholder="VD: 3,4 TỶ USD, 28,63, 100%, TOP 1...">
            </div>
            <div class="form-group">
              <label>🏷️ Nhãn số liệu (Label):</label>
              <input type="text" class="form-input scene-stat-lbl" value="${escapeHtml(statLbl)}" placeholder="VD: THIỆT HẠI KINH TẾ, ĐIỂM XÉT TUYỂN...">
            </div>
          </div>

          <!-- Section riêng cho Layout D (Trích dẫn nổi bật) -->
          <div class="layout-specific-fields layout-d-fields" id="layoutD_${idx}" style="display: ${layout === 'D' ? 'grid' : 'none'};">
            <div class="form-group">
              <label>💬 Câu trích dẫn (Quote Text):</label>
              <input type="text" class="form-input scene-quote-text" value="${escapeHtml(quoteText)}" placeholder="VD: Đây là bước ngoặt quan trọng của ngành giáo dục...">
            </div>
            <div class="form-group">
              <label>👤 Tác giả / Nguồn trích dẫn (Author Chip):</label>
              <input type="text" class="form-input scene-quote-author" value="${escapeHtml(quoteAuthor)}" placeholder="VD: BỘ TRƯỞNG NGUYỄN KIM SƠN, THEO VNEXPRESS...">
            </div>
          </div>

          <!-- Section riêng cho Layout E (So sánh / Trước-Sau) -->
          <div class="layout-specific-fields layout-e-fields" id="layoutE_${idx}" style="display: ${layout === 'E' ? 'grid' : 'none'};">
            <div class="form-group" style="grid-column: 1 / -1;">
              <label>🏷️ Tiêu đề so sánh (Title Card):</label>
              <input type="text" class="form-input scene-comp-title" value="${escapeHtml(compTitle)}" placeholder="VD: SO SÁNH QUY ĐỊNH, KẾT QUẢ THAY ĐỔI...">
            </div>
            <div class="form-group">
              <label>⬅️ Vế trước - Giá trị (Trái):</label>
              <input type="text" class="form-input scene-comp-left-val" value="${escapeHtml(compLeftVal)}" placeholder="VD: 40.000, 2025, 100...">
            </div>
            <div class="form-group">
              <label>⬅️ Vế trước - Nhãn:</label>
              <input type="text" class="form-input scene-comp-left-lbl" value="${escapeHtml(compLeftLbl)}" placeholder="VD: TRƯỚC ĐÂY, NĂM CŨ...">
            </div>
            <div class="form-group">
              <label>➡️ Vế nay - Giá trị (Phải):</label>
              <input type="text" class="form-input scene-comp-right-val" value="${escapeHtml(compRightVal)}" placeholder="VD: 15.000, 2026, 300...">
            </div>
            <div class="form-group">
              <label>➡️ Vế nay - Nhãn:</label>
              <input type="text" class="form-input scene-comp-right-lbl" value="${escapeHtml(compRightLbl)}" placeholder="VD: HIỆN NAY, NĂM MỚI...">
            </div>
          </div>

          <div class="layout-specific-fields layout-f-fields" id="layoutF_${idx}" style="display: ${layout === 'F' ? 'grid' : 'none'};">
            <div class="form-group" style="grid-column: 1 / -1;">
              <label>🧭 Tiêu đề timeline:</label>
              <input type="text" class="form-input scene-steps-title" value="${escapeHtml(stepsTitle)}" placeholder="VD: CÁC BƯỚC NỘP HỒ SƠ">
            </div>
            <div class="form-group"><label>Bước 1:</label><input type="text" class="form-input scene-step-1" value="${escapeHtml(typeof step1 === 'string' ? step1 : '')}" placeholder="Nộp hồ sơ"></div>
            <div class="form-group"><label>Bước 2:</label><input type="text" class="form-input scene-step-2" value="${escapeHtml(typeof step2 === 'string' ? step2 : '')}" placeholder="Dự thi"></div>
            <div class="form-group"><label>Bước 3:</label><input type="text" class="form-input scene-step-3" value="${escapeHtml(typeof step3 === 'string' ? step3 : '')}" placeholder="Công bố kết quả"></div>
            <div class="form-group"><label>Bước 4:</label><input type="text" class="form-input scene-step-4" value="${escapeHtml(typeof step4 === 'string' ? step4 : '')}" placeholder="(tuỳ chọn)"></div>
          </div>

          <div class="layout-specific-fields layout-g-fields" id="layoutG_${idx}" style="display: ${layout === 'G' ? 'grid' : 'none'};">
            <div class="form-group" style="grid-column: 1 / -1;">
              <label>📋 Tiêu đề danh sách:</label>
              <input type="text" class="form-input scene-list-title" value="${escapeHtml(listTitle)}" placeholder="VD: MÔN THI, CÁC TRƯỜNG">
            </div>
            <div class="form-group" style="grid-column: 1 / -1;">
              <label>Các mục (mỗi dòng 1 mục, 2–4 mục):</label>
              <textarea class="form-input scene-list-items" rows="3" placeholder="Toán&#10;Ngữ văn&#10;Tiếng Anh">${escapeHtml(listItems)}</textarea>
            </div>
          </div>

          <div class="layout-specific-fields layout-h-fields" id="layoutH_${idx}" style="display: ${layout === 'H' ? 'grid' : 'none'};">
            <div class="form-group">
              <label>🏆 Hạng / giá trị:</label>
              <input type="text" class="form-input scene-rank-val" value="${escapeHtml(rankVal)}" placeholder="VD: TOP 8, HẠNG 3, VÀNG">
            </div>
            <div class="form-group">
              <label>🏷️ Nhãn:</label>
              <input type="text" class="form-input scene-rank-lbl" value="${escapeHtml(rankLbl)}" placeholder="VD: XẾP HẠNG, HUY CHƯƠNG">
            </div>
            <div class="form-group" style="grid-column: 1 / -1;">
              <label>Dòng phụ (tuỳ chọn):</label>
              <input type="text" class="form-input scene-rank-sub" value="${escapeHtml(rankSub)}" placeholder="VD: TOÀN QUỐC, THPT">
            </div>
          </div>

          <div class="layout-specific-fields layout-i-fields" id="layoutI_${idx}" style="display: ${layout === 'I' ? 'grid' : 'none'};">
            <div class="form-group">
              <label>⚠️ Chip:</label>
              <input type="text" class="form-input scene-note-badge" value="${escapeHtml(noteBadge)}" placeholder="VD: LƯU Ý, CHƯA CHỐT, CẦN NHỚ">
            </div>
            <div class="form-group" style="grid-column: 1 / -1;">
              <label>Câu nhấn mạnh:</label>
              <textarea class="form-input scene-note-text" rows="2" placeholder="Đây chưa phải quyết định cuối cùng...">${escapeHtml(noteText)}</textarea>
            </div>
          </div>

          <div class="layout-specific-fields layout-j-fields" id="layoutJ_${idx}" style="display: ${layout === 'J' ? 'grid' : 'none'};">
            <div class="form-group">
              <label>📍 Địa danh:</label>
              <input type="text" class="form-input scene-place-name" value="${escapeHtml(placeName)}" placeholder="VD: Hà Nội, TP.HCM, Đà Nẵng">
            </div>
            <div class="form-group" style="grid-column: 1 / -1;">
              <label>Fact ngắn:</label>
              <input type="text" class="form-input scene-place-fact" value="${escapeHtml(placeFact)}" placeholder="VD: công bố điểm chuẩn đợt 1">
            </div>
          </div>

          <!-- Controls Bật/Tắt ảnh & Tầng nguồn -->
          <div class="scene-toggle-row">
            <label class="toggle-switch-label">
              <input type="checkbox" class="toggle-checkbox scene-enable-img" ${enableImg ? 'checked' : ''} onchange="onToggleImage(${idx}, this.checked)">
              <span>🖼️ Bật hình ảnh cho slide này</span>
            </label>
            
            <div style="display: flex; align-items: center; gap: 6px;">
              <label style="font-size: 10px; color: var(--text-muted);">Ưu tiên nguồn:</label>
              <select class="form-select scene-source-type-select" style="font-size: 11px; padding: 2px 6px;">
                <option value="auto">Tự động (Multi-signal)</option>
                <option value="article_image">Ảnh bài báo</option>
                <option value="article_screenshot">Screenshot trích dẫn</option>
                <option value="web_image">Tìm Wikipedia</option>
                <option value="curated_local">Kho nội bộ</option>
              </select>
            </div>
          </div>

          <!-- Section riêng cho Ảnh minh họa -->
          <div class="layout-img-fields" id="layoutImg_${idx}" style="display: ${enableImg ? 'flex' : 'none'};">
            <div class="img-preview-box" id="imgPreviewBox_${idx}">
              ${previewSrc ? `<img src="${previewSrc}" alt="Preview" class="img-thumb" onerror="this.style.display='none'">` : '<div class="no-img-box">Chưa có ảnh</div>'}
            </div>
            <div class="img-input-group">
              <label>🖼️ Đường dẫn / URL ảnh được gán vào video:</label>
              <input type="text" class="form-input scene-img-url" value="${escapeHtml(currentInputVal)}" placeholder="Dán link ảnh từ mạng hoặc click chọn ứng viên bên dưới..." oninput="updateImgPreview(${idx}, this.value)">
              <small class="help-text">Dán link ảnh hoặc bấm vào 1 trong các ứng viên đề xuất bên dưới để chọn nhanh</small>
            </div>
          </div>

          <!-- Candidates Gallery (Top 3-5 Ứng viên hình ảnh) -->
          ${candidates && candidates.length > 0 ? `
            <div class="candidates-gallery" id="candidatesGallery_${idx}" style="display: ${enableImg ? 'block' : 'none'};">
              <div class="candidates-header">
                <span>💡 Ứng viên hình ảnh đề xuất (${candidates.length}) — Click để chọn nhanh:</span>
              </div>
              <div class="candidates-list">
                ${candidates.map((c, cIdx) => {
                  const cSrc = c.asset_path ? (c.asset_path.startsWith('http') ? c.asset_path : `/${c.asset_path}`) : c.asset_url;
                  const isActive = (imgPath && c.asset_path && imgPath.includes(c.asset_path)) || (imgUrl && c.asset_url && imgUrl === c.asset_url);
                  return `
                    <div class="candidate-card ${isActive ? 'active' : ''}" 
                         title="${escapeHtml(c.caption || c.title || '')}"
                         onclick="selectCandidate(${idx}, '${escapeHtml(c.asset_path || '')}', '${escapeHtml(c.asset_url || '')}', this)">
                      <img src="${cSrc}" alt="${escapeHtml(c.title || '')}" onerror="this.parentElement.style.display='none'">
                      <span class="cand-badge">${escapeHtml(c.title || c.source_name || 'Ảnh')}</span>
                    </div>
                  `;
                }).join('')}
              </div>
            </div>
          ` : ''}
        </div>
      </div>
    `;
  }).join('');
}

function onLayoutChange(idx, newLayout) {
  const layoutB = document.getElementById(`layoutB_${idx}`);
  const layoutD = document.getElementById(`layoutD_${idx}`);
  const layoutE = document.getElementById(`layoutE_${idx}`);
  const layoutF = document.getElementById(`layoutF_${idx}`);
  const layoutG = document.getElementById(`layoutG_${idx}`);
  const layoutH = document.getElementById(`layoutH_${idx}`);
  const layoutI = document.getElementById(`layoutI_${idx}`);
  const layoutJ = document.getElementById(`layoutJ_${idx}`);
  if (layoutB) layoutB.style.display = (newLayout === 'B') ? 'grid' : 'none';
  if (layoutD) layoutD.style.display = (newLayout === 'D') ? 'grid' : 'none';
  if (layoutE) layoutE.style.display = (newLayout === 'E') ? 'grid' : 'none';
  if (layoutF) layoutF.style.display = (newLayout === 'F') ? 'grid' : 'none';
  if (layoutG) layoutG.style.display = (newLayout === 'G') ? 'grid' : 'none';
  if (layoutH) layoutH.style.display = (newLayout === 'H') ? 'grid' : 'none';
  if (layoutI) layoutI.style.display = (newLayout === 'I') ? 'grid' : 'none';
  if (layoutJ) layoutJ.style.display = (newLayout === 'J') ? 'grid' : 'none';
}

function onToggleImage(idx, isChecked) {
  const layoutImg = document.getElementById(`layoutImg_${idx}`);
  const gallery = document.getElementById(`candidatesGallery_${idx}`);
  if (layoutImg) layoutImg.style.display = isChecked ? 'flex' : 'none';
  if (gallery) gallery.style.display = isChecked ? 'block' : 'none';
}

function selectCandidate(sceneIdx, assetPath, assetUrl, cardEl) {
  const card = document.querySelector(`.scene-editor-card[data-idx="${sceneIdx}"]`);
  if (!card) return;
  const input = card.querySelector('.scene-img-url');
  if (input) {
    const isHtmlUrl = assetUrl && (assetUrl.includes('.html') || (!assetUrl.startsWith('/') && !/\.(jpg|jpeg|png|webp|avif)/i.test(assetUrl)));
    input.value = (isHtmlUrl && assetPath) ? assetPath : (assetPath || assetUrl);
    updateImgPreview(sceneIdx, input.value);
  }
  // Toggle active class on cards
  const allCandCards = card.querySelectorAll('.candidate-card');
  allCandCards.forEach(c => c.classList.remove('active'));
  if (cardEl) cardEl.classList.add('active');
  showToast('✅ Đã chọn ảnh ứng viên cho Scene ' + (sceneIdx + 1), 'success');
}

let resolveDebounceTimer = null;

function updateImgPreview(idx, val) {
  const box = document.getElementById(`imgPreviewBox_${idx}`);
  if (!box) return;
  const rawVal = val.trim();
  
  if (!rawVal) {
    box.innerHTML = `<div class="no-img-box">Chưa có ảnh</div>`;
    return;
  }

  // Nếu người dùng dán link bài báo HTML (e.g. .html hoặc domain tin tức)
  const isArticleUrl = rawVal.startsWith('http') && (rawVal.includes('.html') || /vnexpress\.net|dantri\.com\.vn|tuoitre\.vn|vietnamnet\.vn|thanhnien\.vn/.test(rawVal));

  if (isArticleUrl) {
    box.innerHTML = `<div class="no-img-box" style="color: #fbbf24; font-size: 8px;">🔄 Đang bóc tách ảnh...</div>`;
    clearTimeout(resolveDebounceTimer);
    resolveDebounceTimer = setTimeout(async () => {
      try {
        const res = await fetch(`/api/resolve_image?url=${encodeURIComponent(rawVal)}`);
        const data = await res.json();
        if (res.ok && data.resolved_url) {
          const card = document.querySelector(`.scene-editor-card[data-idx="${idx}"]`);
          if (card) {
            const input = card.querySelector('.scene-img-url');
            if (input && input.value.trim() === rawVal) {
              input.value = data.resolved_url;
            }
          }
          box.innerHTML = `<img src="${data.resolved_url}" alt="Preview" class="img-thumb" onerror="this.parentElement.innerHTML='<div class=\\'no-img-box\\'>Ảnh lỗi</div>'">`;
          showToast('✅ Đã tự động bóc tách ảnh từ bài viết!', 'success');
        } else {
          box.innerHTML = `<div class="no-img-box">Không tìm thấy ảnh</div>`;
        }
      } catch (err) {
        box.innerHTML = `<div class="no-img-box">Lỗi bóc tách ảnh</div>`;
      }
    }, 400);
    return;
  }

  const src = rawVal.startsWith('http') ? rawVal : `/${rawVal.replace(/^\//, '')}`;
  box.innerHTML = `<img src="${src}" alt="Preview" class="img-thumb" onerror="this.parentElement.innerHTML='<div class=\\'no-img-box\\'>Ảnh lỗi</div>'">`;
}

function addNewScene() {
  const editorListEl = document.getElementById('sceneEditorList');
  if (!editorListEl) return;
  const count = editorListEl.querySelectorAll('.scene-editor-card').length;
  const newIdx = count;

  const cardHtml = `
    <div class="scene-editor-card" data-idx="${newIdx}">
      <div class="scene-card-header">
        <div class="scene-card-title">
          <span class="scene-badge">Scene ${newIdx + 1}</span>
          <span class="scene-purpose-tag">explain</span>
        </div>
        <div class="scene-card-controls">
          <label>Bố cục (Layout):</label>
          <select class="form-select layout-select" onchange="onLayoutChange(${newIdx}, this.value)">
            <option value="HOOK">💡 HOOK (Mở đầu)</option>
            <option value="A">🖼️ Layout A (Ảnh lớn + Caption)</option>
            <option value="B">🔥 Layout B (Số liệu phóng to)</option>
            <option value="C" selected>📝 Layout C (Kinetic Text Cards)</option>
            <option value="D">📜 Layout D (Trích dẫn nổi bật)</option>
            <option value="E">⚖️ Layout E (So sánh / Trước-Sau)</option>
            <option value="F">🧭 Layout F (Timeline / Các bước)</option>
            <option value="G">📋 Layout G (Danh sách nổi bật)</option>
            <option value="H">🏆 Layout H (Xếp hạng / Podium)</option>
            <option value="I">⚠️ Layout I (Lưu ý / Cần nhớ)</option>
            <option value="J">📍 Layout J (Địa danh)</option>
            <option value="CTA">🏁 CTA (Kêu gọi kết bài)</option>
          </select>
          <button class="btn-icon btn-delete-scene" title="Xóa phân cảnh này" onclick="removeScene(${newIdx})">🗑️</button>
        </div>
      </div>

      <div class="scene-card-body">
        <div class="text-inputs-grid" style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 12px;">
          <div class="form-group" style="margin-bottom: 0;">
            <label style="display: flex; align-items: center; justify-content: space-between;">
              <span>🎙️ Lời thoại đọc (Voice Script):</span>
              <span style="font-size: 10px; color: var(--text-muted);">Giọng AI & Phụ đề</span>
            </label>
            <textarea class="form-input scene-text-input" rows="2" placeholder="Nhập lời thoại của scene mới..."></textarea>
          </div>
          <div class="form-group" style="margin-bottom: 0;">
            <label style="display: flex; align-items: center; justify-content: space-between;">
              <span>🖥️ Chữ trên màn hình (On-Screen):</span>
              <span style="font-size: 10px; color: var(--accent);">Hiện trên thẻ Card</span>
            </label>
            <textarea class="form-input scene-card-text-input" rows="2" placeholder="Tùy chọn: chữ giật tít trên Card (trống = lấy Voice Script)..."></textarea>
          </div>
        </div>

        <!-- Section riêng cho Layout B (Số liệu phóng to) -->
        <div class="layout-specific-fields layout-b-fields" id="layoutB_${newIdx}" style="display: none;">
          <div class="form-group">
            <label>🔢 Giá trị số liệu phóng to:</label>
            <input type="text" class="form-input scene-stat-val" placeholder="VD: 3,4 TỶ USD, 28,63, 100%, TOP 1...">
          </div>
          <div class="form-group">
            <label>🏷️ Nhãn số liệu (Label):</label>
            <input type="text" class="form-input scene-stat-lbl" placeholder="VD: THIỆT HẠI KINH TẾ, ĐIỂM XÉT TUYỂN...">
          </div>
        </div>

        <!-- Section riêng cho Layout D (Trích dẫn nổi bật) -->
        <div class="layout-specific-fields layout-d-fields" id="layoutD_${newIdx}" style="display: none;">
          <div class="form-group">
            <label>💬 Câu trích dẫn (Quote Text):</label>
            <input type="text" class="form-input scene-quote-text" placeholder="VD: Đây là bước ngoặt quan trọng của ngành giáo dục...">
          </div>
          <div class="form-group">
            <label>👤 Tác giả / Nguồn trích dẫn (Author Chip):</label>
            <input type="text" class="form-input scene-quote-author" placeholder="VD: BỘ TRƯỞNG NGUYỄN KIM SƠN, THEO VNEXPRESS...">
          </div>
        </div>

        <!-- Section riêng cho Layout E (So sánh / Trước-Sau) -->
        <div class="layout-specific-fields layout-e-fields" id="layoutE_${newIdx}" style="display: none;">
          <div class="form-group" style="grid-column: 1 / -1;">
            <label>🏷️ Tiêu đề so sánh (Title Card):</label>
            <input type="text" class="form-input scene-comp-title" placeholder="VD: SO SÁNH QUY ĐỊNH, KẾT QUẢ THAY ĐỔI...">
          </div>
          <div class="form-group">
            <label>⬅️ Vế trước - Giá trị (Trái):</label>
            <input type="text" class="form-input scene-comp-left-val" placeholder="VD: 40.000, 2025, 100...">
          </div>
          <div class="form-group">
            <label>⬅️ Vế trước - Nhãn:</label>
            <input type="text" class="form-input scene-comp-left-lbl" placeholder="VD: TRƯỚC ĐÂY, NĂM CŨ...">
          </div>
          <div class="form-group">
            <label>➡️ Vế nay - Giá trị (Phải):</label>
            <input type="text" class="form-input scene-comp-right-val" placeholder="VD: 15.000, 2026, 300...">
          </div>
          <div class="form-group">
            <label>➡️ Vế nay - Nhãn:</label>
            <input type="text" class="form-input scene-comp-right-lbl" placeholder="VD: HIỆN NAY, NĂM MỚI...">
          </div>
        </div>

        <div class="layout-specific-fields layout-f-fields" id="layoutF_${newIdx}" style="display: none;">
          <div class="form-group" style="grid-column: 1 / -1;">
            <label>🧭 Tiêu đề timeline:</label>
            <input type="text" class="form-input scene-steps-title" placeholder="VD: CÁC BƯỚC NỘP HỒ SƠ">
          </div>
          <div class="form-group"><label>Bước 1:</label><input type="text" class="form-input scene-step-1" placeholder="Nộp hồ sơ"></div>
          <div class="form-group"><label>Bước 2:</label><input type="text" class="form-input scene-step-2" placeholder="Dự thi"></div>
          <div class="form-group"><label>Bước 3:</label><input type="text" class="form-input scene-step-3" placeholder="Công bố kết quả"></div>
          <div class="form-group"><label>Bước 4:</label><input type="text" class="form-input scene-step-4" placeholder="(tuỳ chọn)"></div>
        </div>

        <div class="layout-specific-fields layout-g-fields" id="layoutG_${newIdx}" style="display: none;">
          <div class="form-group" style="grid-column: 1 / -1;">
            <label>📋 Tiêu đề danh sách:</label>
            <input type="text" class="form-input scene-list-title" placeholder="VD: MÔN THI">
          </div>
          <div class="form-group" style="grid-column: 1 / -1;">
            <label>Các mục (mỗi dòng 1 mục):</label>
            <textarea class="form-input scene-list-items" rows="3" placeholder="Toán&#10;Ngữ văn"></textarea>
          </div>
        </div>

        <div class="layout-specific-fields layout-h-fields" id="layoutH_${newIdx}" style="display: none;">
          <div class="form-group">
            <label>🏆 Hạng / giá trị:</label>
            <input type="text" class="form-input scene-rank-val" placeholder="VD: TOP 8, HẠNG 3, VÀNG">
          </div>
          <div class="form-group">
            <label>🏷️ Nhãn:</label>
            <input type="text" class="form-input scene-rank-lbl" placeholder="VD: XẾP HẠNG, HUY CHƯƠNG">
          </div>
          <div class="form-group" style="grid-column: 1 / -1;">
            <label>Dòng phụ (tuỳ chọn):</label>
            <input type="text" class="form-input scene-rank-sub" placeholder="VD: TOÀN QUỐC">
          </div>
        </div>

        <div class="layout-specific-fields layout-i-fields" id="layoutI_${newIdx}" style="display: none;">
          <div class="form-group">
            <label>⚠️ Chip:</label>
            <input type="text" class="form-input scene-note-badge" placeholder="VD: LƯU Ý, CHƯA CHỐT">
          </div>
          <div class="form-group" style="grid-column: 1 / -1;">
            <label>Câu nhấn mạnh:</label>
            <textarea class="form-input scene-note-text" rows="2" placeholder="Đây chưa phải quyết định cuối cùng..."></textarea>
          </div>
        </div>

        <div class="layout-specific-fields layout-j-fields" id="layoutJ_${newIdx}" style="display: none;">
          <div class="form-group">
            <label>📍 Địa danh:</label>
            <input type="text" class="form-input scene-place-name" placeholder="VD: Hà Nội, TP.HCM">
          </div>
          <div class="form-group" style="grid-column: 1 / -1;">
            <label>Fact ngắn:</label>
            <input type="text" class="form-input scene-place-fact" placeholder="VD: công bố điểm chuẩn đợt 1">
          </div>
        </div>

        <div class="scene-toggle-row">
          <label class="toggle-switch-label">
            <input type="checkbox" class="toggle-checkbox scene-enable-img" checked onchange="onToggleImage(${newIdx}, this.checked)">
            <span>🖼️ Bật hình ảnh cho slide này</span>
          </label>
        </div>

        <div class="layout-img-fields" id="layoutImg_${newIdx}" style="display: flex;">
          <div class="img-preview-box" id="imgPreviewBox_${newIdx}">
            <div class="no-img-box">Chưa có ảnh</div>
          </div>
          <div class="img-input-group">
            <label>🖼️ Đường dẫn / URL ảnh minh họa (hoặc ảnh mạng):</label>
            <input type="text" class="form-input scene-img-url" placeholder="Dán link ảnh từ mạng hoặc đường dẫn local..." oninput="updateImgPreview(${newIdx}, this.value)">
            <small class="help-text">Dán URL ảnh trường/nhân vật từ mạng hoặc đường dẫn local trong data/image_cache</small>
          </div>
        </div>
      </div>
    </div>
  `;

  editorListEl.insertAdjacentHTML('beforeend', cardHtml);
  showToast('➕ Đã thêm phân cảnh mới!', 'success');
}

function removeScene(idx) {
  const card = document.querySelector(`.scene-editor-card[data-idx="${idx}"]`);
  if (card) {
    card.remove();
    // Re-index all cards
    const cards = document.querySelectorAll('.scene-editor-card');
    cards.forEach((c, i) => {
      c.setAttribute('data-idx', i);
      const badge = c.querySelector('.scene-badge');
      if (badge) badge.textContent = `Scene ${i + 1}`;
    });
    showToast('🗑️ Đã xóa phân cảnh.', 'success');
  }
}

async function submitRerender() {
  if (!selectedItem) return;
  const cards = document.querySelectorAll('.scene-editor-card');
  if (cards.length === 0) {
    showToast('Danh sách phân cảnh trống!', 'error');
    return;
  }

  const editedScenes = [];
  cards.forEach((card, idx) => {
    const layout = card.querySelector('.layout-select').value;
    const text = card.querySelector('.scene-text-input').value.trim();
    const cardText = card.querySelector('.scene-card-text-input') ? card.querySelector('.scene-card-text-input').value.trim() : '';
    
    // Layout B fields
    const statVal = card.querySelector('.scene-stat-val') ? card.querySelector('.scene-stat-val').value.trim() : '';
    const statLbl = card.querySelector('.scene-stat-lbl') ? card.querySelector('.scene-stat-lbl').value.trim() : '';
    
    // Layout D fields
    const quoteText = card.querySelector('.scene-quote-text') ? card.querySelector('.scene-quote-text').value.trim() : '';
    const quoteAuthor = card.querySelector('.scene-quote-author') ? card.querySelector('.scene-quote-author').value.trim() : '';

    // Layout E fields
    const compTitle = card.querySelector('.scene-comp-title') ? card.querySelector('.scene-comp-title').value.trim() : '';
    const compLeftVal = card.querySelector('.scene-comp-left-val') ? card.querySelector('.scene-comp-left-val').value.trim() : '';
    const compLeftLbl = card.querySelector('.scene-comp-left-lbl') ? card.querySelector('.scene-comp-left-lbl').value.trim() : '';
    const compRightVal = card.querySelector('.scene-comp-right-val') ? card.querySelector('.scene-comp-right-val').value.trim() : '';
    const compRightLbl = card.querySelector('.scene-comp-right-lbl') ? card.querySelector('.scene-comp-right-lbl').value.trim() : '';

    const stepsTitle = card.querySelector('.scene-steps-title') ? card.querySelector('.scene-steps-title').value.trim() : '';
    const stepTexts = [1, 2, 3, 4].map(n => {
      const el = card.querySelector(`.scene-step-${n}`);
      return el ? el.value.trim() : '';
    }).filter(Boolean);
    const listTitle = card.querySelector('.scene-list-title') ? card.querySelector('.scene-list-title').value.trim() : '';
    const listRaw = card.querySelector('.scene-list-items') ? card.querySelector('.scene-list-items').value : '';
    const listItems = listRaw.split('\n').map(x => x.trim()).filter(Boolean);
    const rankVal = card.querySelector('.scene-rank-val') ? card.querySelector('.scene-rank-val').value.trim() : '';
    const rankLbl = card.querySelector('.scene-rank-lbl') ? card.querySelector('.scene-rank-lbl').value.trim() : '';
    const rankSub = card.querySelector('.scene-rank-sub') ? card.querySelector('.scene-rank-sub').value.trim() : '';
    const noteBadge = card.querySelector('.scene-note-badge') ? card.querySelector('.scene-note-badge').value.trim() : '';
    const noteText = card.querySelector('.scene-note-text') ? card.querySelector('.scene-note-text').value.trim() : '';
    const placeName = card.querySelector('.scene-place-name') ? card.querySelector('.scene-place-name').value.trim() : '';
    const placeFact = card.querySelector('.scene-place-fact') ? card.querySelector('.scene-place-fact').value.trim() : '';

    // Image fields
    const imgInput = card.querySelector('.scene-img-url') ? card.querySelector('.scene-img-url').value.trim() : '';
    const enableImgCheckbox = card.querySelector('.scene-enable-img');
    const enableImg = enableImgCheckbox ? enableImgCheckbox.checked : true;
    const sourceTypeSelect = card.querySelector('.scene-source-type-select');
    const sourceType = sourceTypeSelect ? sourceTypeSelect.value : 'auto';

    let imgUrl = '';
    let imgPath = '';
    if (imgInput.startsWith('http')) {
      imgUrl = imgInput;
    } else if (imgInput) {
      imgPath = imgInput.replace(/^\//, '');
    }

    let purpose = 'explain';
    if (layout === 'HOOK' || idx === 0) purpose = 'hook';
    else if (layout === 'CTA' || idx === cards.length - 1) purpose = 'cta';

    editedScenes.push({
      scene: idx + 1,
      purpose: purpose,
      layout_type: layout,
      enable_image: enableImg,
      source_type_override: sourceType,
      text: text,
      card_text: cardText,
      stat_value: statVal,
      stat_label: statLbl,
      stat_data: { value: statVal, label: statLbl },
      quote_data: { quote: quoteText, author: quoteAuthor },
      compare_data: {
        title: compTitle,
        left_val: compLeftVal,
        left_lbl: compLeftLbl,
        right_val: compRightVal,
        right_lbl: compRightLbl
      },
      steps_data: {
        title: stepsTitle,
        items: stepTexts.map((text, i) => ({ n: String(i + 1), text }))
      },
      list_data: {
        title: listTitle,
        items: listItems
      },
      rank_data: { value: rankVal, label: rankLbl, sub: rankSub },
      note_data: { badge: noteBadge, text: noteText },
      place_data: { place: placeName, fact: placeFact },
      image_url: imgUrl,
      image_path: imgPath
    });
  });

  const btn = document.getElementById('btnRerenderSubmit');
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = '<span class="icon">⏳</span> ĐANG RENDER LẠI VIDEO (0 TOKEN)...';
  }
  showGenOverlay('Đang render lại video...', 'Đang cập nhật audio, đồ họa chuyển động và render video qua FFmpeg...');

  try {
    const res = await fetch(`/api/items/${selectedItem.id}/rerender`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scenes: editedScenes })
    });

    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Re-render video thất bại');

    hideGenOverlay();
    const newId = (data.item && (data.item.new_item_id || data.item.id)) || data.new_item_id || selectedItem.id;
    showToast(`🎉 Đã tạo video mới trong hàng chờ: ${newId}`, 'success');
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = '<span class="icon">⚡</span> RENDER LẠI VIDEO (0 TOKEN GEMINI)';
    }

    // Reload item list and automatically select and play the newly created pending item
    await loadItems();
    const newItem = allItems.find(i => i.id === newId) || allItems.find(i => i.id === selectedItem.id);
    if (newItem) {
      selectItem(newItem);
      const cacheBuster = Date.now();
      mainVideoEl.src = `/media/${newItem.status}/${newItem.id}/video.mp4?t=${cacheBuster}`;
      mainVideoEl.load();
      mainVideoEl.play().catch(() => {});
    }
  } catch (err) {
    hideGenOverlay();
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = '<span class="icon">⚡</span> RENDER LẠI VIDEO (0 TOKEN GEMINI)';
    }
    showToast('Lỗi: ' + err.message, 'error');
  }
}
