// 抖音博主新视频监控 - 前端逻辑

let currentPage = 'dashboard';
let currentVideoPage = 1;
let currentLogPage = 1;
let currentChannel = null;
let notifierConfig = {};

// 页面初始化
document.addEventListener('DOMContentLoaded', function() {
    initNavigation();
    loadDashboard();
    loadBloggers();
    loadChannels();
    loadPushLogs();
    loadSettings();

    // 定时刷新状态
    setInterval(refreshStatus, 30000);
});

// ============ 导航 ============
function initNavigation() {
    document.querySelectorAll('.nav-item').forEach(item => {
        item.addEventListener('click', function() {
            const page = this.dataset.page;
            switchPage(page);
        });
    });
}

function switchPage(page) {
    currentPage = page;

    // 更新导航状态
    document.querySelectorAll('.nav-item').forEach(item => {
        item.classList.toggle('active', item.dataset.page === page);
    });

    // 更新页面标题
    const titles = {
        'dashboard': '仪表盘',
        'bloggers': '博主管理',
        'videos': '视频记录',
        'push-config': '推送配置',
        'push-logs': '推送日志',
        'settings': '系统设置'
    };
    document.getElementById('page-title').textContent = titles[page] || '仪表盘';

    // 切换页面
    document.querySelectorAll('.page').forEach(p => {
        p.classList.remove('active');
    });
    document.getElementById('page-' + page).classList.add('active');

    // 加载对应页面数据
    if (page === 'dashboard') loadDashboard();
    if (page === 'bloggers') loadBloggers();
    if (page === 'videos') {
        loadVideoFilter();
        loadVideos();
    }
    if (page === 'push-config') loadChannels();
    if (page === 'push-logs') loadPushLogs();
    if (page === 'settings') loadSettings();
}

// ============ API 请求 ============
async function api(url, options = {}) {
    const defaultOptions = {
        headers: {
            'Content-Type': 'application/json',
        },
    };

    const mergedOptions = { ...defaultOptions, ...options };
    if (mergedOptions.body && typeof mergedOptions.body !== 'string') {
        mergedOptions.body = JSON.stringify(mergedOptions.body);
    }

    try {
        const response = await fetch(url, mergedOptions);
        const data = await response.json();
        return data;
    } catch (error) {
        console.error('API请求失败:', error);
        return { code: -1, msg: '网络错误' };
    }
}

// ============ Toast 提示 ============
function showToast(message, type = 'default') {
    const toast = document.getElementById('toast');
    toast.textContent = message;
    toast.className = 'toast show ' + type;

    setTimeout(() => {
        toast.classList.remove('show');
    }, 3000);
}

// ============ 仪表盘 ============
async function loadDashboard() {
    // 加载博主数量
    const bloggerRes = await api('/api/bloggers');
    if (bloggerRes.code === 0) {
        const importantCount = bloggerRes.data.filter(b => b.is_important && b.enabled).length;
        document.getElementById('stat-bloggers').textContent = importantCount;
    }

    // 加载视频数量
    const videoRes = await api('/api/videos?page_size=1');
    if (videoRes.code === 0) {
        document.getElementById('stat-videos').textContent = videoRes.data.total;
    }

    // 加载推送日志数量
    const logRes = await api('/api/push-logs?page_size=1');
    if (logRes.code === 0) {
        document.getElementById('stat-pushes').textContent = logRes.data.total;
    }

    // 加载渠道数量
    const channelRes = await api('/api/notifier/channels');
    if (channelRes.code === 0) {
        const enabledCount = channelRes.data.filter(c => c.enabled).length;
        document.getElementById('stat-channels').textContent = enabledCount;
    }

    // 加载监控状态
    refreshStatus();

    // 加载最近视频
    loadRecentVideos();
}

async function refreshStatus() {
    const res = await api('/api/monitor/status');
    if (res.code === 0) {
        const status = res.data;
        updateMonitorUI(status.running, status.interval_minutes, status.next_run_time);
    }
}

function updateMonitorUI(running, interval, nextRun) {
    const statusDot = document.querySelector('.status-dot');
    const statusText = document.getElementById('status-text');
    const infoRunning = document.getElementById('info-running');
    const infoInterval = document.getElementById('info-interval');
    const infoNextRun = document.getElementById('info-next-run');
    const monitorBtnText = document.getElementById('monitor-btn-text');

    if (running) {
        statusDot.className = 'status-dot running';
        statusText.textContent = '运行中';
        infoRunning.textContent = '运行中';
        infoRunning.style.color = 'var(--success-color)';
        monitorBtnText.textContent = '停止监控';
    } else:
        statusDot.className = 'status-dot stopped';
        statusText.textContent = '已停止';
        infoRunning.textContent = '已停止';
        infoRunning.style.color = 'var(--error-color)';
        monitorBtnText.textContent = '启动监控';
    }

    infoInterval.textContent = interval + ' 分钟';
    infoNextRun.textContent = nextRun || '-';
}

async function loadRecentVideos() {
    const res = await api('/api/videos?page=1&page_size=5');
    const container = document.getElementById('recent-videos');

    if (res.code !== 0 || res.data.list.length === 0) {
        container.innerHTML = '<div class="empty-state">暂无视频记录</div>';
        return;
    }

    container.innerHTML = res.data.list.map(video => `
        <div class="recent-video-item" onclick="window.open('${video.share_url}', '_blank')">
            <img class="recent-video-cover" src="${video.cover_url || ''}" alt="" onerror="this.style.background='#f0f0f0'">
            <div class="recent-video-info">
                <div class="recent-video-title">${escapeHtml(video.title)}</div>
                <div class="recent-video-meta">
                    ${video.blogger_nickname} · ${formatTime(video.create_time)}
                </div>
            </div>
        </div>
    `).join('');
}

async function toggleMonitor() {
    const statusRes = await api('/api/monitor/status');
    if (statusRes.code !== 0) return;

    const running = statusRes.data.running;
    let res;

    if (running) {
        res = await api('/api/monitor/stop', { method: 'POST' });
    } else {
        res = await api('/api/monitor/start', { method: 'POST' });
    }

    if (res.code === 0) {
        showToast(res.msg, 'success');
        refreshStatus();
    } else {
        showToast(res.msg, 'error');
    }
}

async function checkNow() {
    showToast('开始检查...');
    const res = await api('/api/monitor/check-now', { method: 'POST' });
    if (res.code === 0) {
        showToast('检查完成', 'success');
        loadDashboard();
        loadVideos();
    } else {
        showToast(res.msg, 'error');
    }
}

// ============ 博主管理 ============
async function loadBloggers() {
    const res = await api('/api/bloggers');
    const tbody = document.getElementById('blogger-table-body');

    if (res.code !== 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center">加载失败</td></tr>';
        return;
    }

    if (res.data.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center">暂无博主，点击"添加博主"开始监控</td></tr>';
        return;
    }

    tbody.innerHTML = res.data.map(blogger => `
        <tr>
            <td>
                <div class="blogger-info">
                    <img class="blogger-avatar" src="${blogger.avatar || ''}" alt="" onerror="this.style.background='#f0f0f0'">
                    <div>
                        <div class="blogger-name">${escapeHtml(blogger.nickname)}</div>
                        <div class="blogger-uid">${blogger.sec_uid.substring(0, 20)}...</div>
                    </div>
                </div>
            </td>
            <td style="max-width: 200px; color: var(--text-secondary);">
                ${escapeHtml(blogger.signature || '暂无简介')}
            </td>
            <td>
                <span class="badge ${blogger.is_important ? 'badge-primary' : 'badge-default'}">
                    ${blogger.is_important ? '重要' : '普通'}
                </span>
            </td>
            <td>
                <span class="badge ${blogger.enabled ? 'badge-success' : 'badge-default'}">
                    ${blogger.enabled ? '监控中' : '已停用'}
                </span>
            </td>
            <td style="max-width: 200px;">
                ${blogger.latest_video_title ? escapeHtml(blogger.latest_video_title.substring(0, 30)) + '...' : '暂无视频'}
            </td>
            <td>
                <div class="action-buttons">
                    <span class="action-btn" onclick="toggleImportant(${blogger.id}, ${!blogger.is_important})">
                        ${blogger.is_important ? '取消重要' : '设为重要'}
                    </span>
                    <span class="action-btn" onclick="toggleEnabled(${blogger.id}, ${!blogger.enabled})">
                        ${blogger.enabled ? '停用' : '启用'}
                    </span>
                    <span class="action-btn" onclick="refreshBlogger(${blogger.id})">刷新</span>
                    <span class="action-btn btn-danger" onclick="deleteBlogger(${blogger.id})">删除</span>
                </div>
            </td>
        </tr>
    `).join('');
}

function showAddBloggerModal() {
    document.getElementById('add-blogger-modal').classList.add('active');
}

function closeAddBloggerModal() {
    document.getElementById('add-blogger-modal').classList.remove('active');
    document.getElementById('blogger-share-url').value = '';
    document.getElementById('blogger-sec-uid').value = '';
}

function switchAddTab(tab) {
    document.querySelectorAll('.tab').forEach(t => {
        t.classList.toggle('active', t.dataset.tab === tab);
    });
    document.querySelectorAll('.tab-content').forEach(c => {
        c.classList.toggle('active', c.id === 'tab-' + tab);
    });
}

async function addBlogger() {
    const isImportant = document.getElementById('blogger-important').checked;
    const activeTab = document.querySelector('.tab.active').dataset.tab;

    let res;

    if (activeTab === 'url') {
        const shareUrl = document.getElementById('blogger-share-url').value.trim();
        if (!shareUrl) {
            showToast('请输入分享链接', 'error');
            return;
        }
        res = await api('/api/bloggers/add-by-url', {
            method: 'POST',
            body: { share_url: shareUrl, is_important: isImportant }
        });
    } else {
        const secUid = document.getElementById('blogger-sec-uid').value.trim();
        if (!secUid) {
            showToast('请输入sec_uid', 'error');
            return;
        }
        res = await api('/api/bloggers', {
            method: 'POST',
            body: { sec_uid: secUid, is_important: isImportant }
        });
    }

    if (res.code === 0) {
        showToast('添加成功', 'success');
        closeAddBloggerModal();
        loadBloggers();
        loadDashboard();
    } else {
        showToast(res.msg || '添加失败', 'error');
    }
}

async function toggleImportant(id, isImportant) {
    const res = await api('/api/bloggers/' + id, {
        method: 'PUT',
        body: { is_important: isImportant }
    });

    if (res.code === 0) {
        showToast('操作成功', 'success');
        loadBloggers();
        loadDashboard();
    } else {
        showToast(res.msg || '操作失败', 'error');
    }
}

async function toggleEnabled(id, enabled) {
    const res = await api('/api/bloggers/' + id, {
        method: 'PUT',
        body: { enabled: enabled }
    });

    if (res.code === 0) {
        showToast('操作成功', 'success');
        loadBloggers();
        loadDashboard();
    } else {
        showToast(res.msg || '操作失败', 'error');
    }
}

async function refreshBlogger(id) {
    showToast('正在刷新...');
    const res = await api('/api/bloggers/' + id + '/refresh', { method: 'POST' });

    if (res.code === 0) {
        showToast('刷新成功', 'success');
        loadBloggers();
    } else {
        showToast(res.msg || '刷新失败', 'error');
    }
}

async function deleteBlogger(id) {
    if (!confirm('确定要删除这个博主吗？相关视频记录也会被删除。')) {
        return;
    }

    const res = await api('/api/bloggers/' + id, { method: 'DELETE' });

    if (res.code === 0) {
        showToast('删除成功', 'success');
        loadBloggers();
        loadDashboard();
    } else {
        showToast(res.msg || '删除失败', 'error');
    }
}

// ============ 视频记录 ============
async function loadVideoFilter() {
    const res = await api('/api/bloggers');
    const select = document.getElementById('video-blogger-filter');
    const currentValue = select.value;

    if (res.code === 0) {
        select.innerHTML = '<option value="">全部博主</option>' +
            res.data.map(b => `<option value="${b.id}">${escapeHtml(b.nickname)}</option>`).join('');
        select.value = currentValue;
    }
}

async function loadVideos(page = 1) {
    currentVideoPage = page;
    const bloggerId = document.getElementById('video-blogger-filter').value;
    const pageSize = 20;

    let url = `/api/videos?page=${page}&page_size=${pageSize}`;
    if (bloggerId) {
        url += `&blogger_id=${bloggerId}`;
    }

    const res = await api(url);
    const grid = document.getElementById('video-grid');
    const totalEl = document.getElementById('video-total');

    if (res.code !== 0) {
        grid.innerHTML = '<div class="empty-state">加载失败</div>';
        return;
    }

    const data = res.data;
    totalEl.textContent = `共 ${data.total} 条`;

    if (data.list.length === 0) {
        grid.innerHTML = '<div class="empty-state">暂无视频记录</div>';
        document.getElementById('video-pagination').innerHTML = '';
        return;
    }

    grid.innerHTML = data.list.map(video => `
        <div class="video-card" onclick="window.open('${video.share_url}', '_blank')">
            <div style="position: relative;">
                <img class="video-cover" src="${video.cover_url || ''}" alt="" onerror="this.style.background='#f0f0f0'">
                ${video.duration ? `<span class="video-duration">${formatDuration(video.duration)}</span>` : ''}
            </div>
            <div class="video-info">
                <div class="video-title">${escapeHtml(video.title)}</div>
                <div class="video-meta">
                    <span>${escapeHtml(video.blogger_nickname)}</span>
                    <span class="${video.is_pushed ? 'video-pushed' : ''}">
                        ${video.is_pushed ? '已推送' : '未推送'}
                    </span>
                </div>
            </div>
        </div>
    `).join('');

    // 分页
    renderPagination('video-pagination', data.total, pageSize, page, loadVideos);
}

// ============ 推送配置 ============
async function loadChannels() {
    const res = await api('/api/notifier/config');
    if (res.code === 0) {
        notifierConfig = res.data;
    }

    const channelRes = await api('/api/notifier/channels');
    const container = document.getElementById('channel-list');

    if (channelRes.code !== 0) {
        container.innerHTML = '<div class="empty-state">加载失败</div>';
        return;
    }

    const channelInfo = {
        serverchan: { icon: '📱', desc: '通过Server酱推送到微信，支持多设备同步' },
        pushplus: { icon: '💬', desc: 'PushPlus推送加，支持微信、邮件等多渠道' },
        wecom: { icon: '🏢', desc: '企业微信群机器人Webhook推送' },
        feishu: { icon: '🚀', desc: '飞书群自定义机器人Webhook推送' },
        bark: { icon: '🍎', desc: 'Bark iOS推送，轻量高效' },
        telegram: { icon: '✈️', desc: 'Telegram Bot推送' },
    };

    container.innerHTML = channelRes.data.map(channel => {
        const info = channelInfo[channel.name] || { icon: '📡', desc: '' };
        return `
            <div class="channel-item">
                <div class="channel-icon">${info.icon}</div>
                <div class="channel-info">
                    <div class="channel-name">${channel.label}</div>
                    <div class="channel-desc">${info.desc}</div>
                </div>
                <div class="channel-actions">
                    <button class="btn btn-sm" onclick="openChannelConfig('${channel.name}')">配置</button>
                    <label class="switch">
                        <input type="checkbox" ${channel.enabled ? 'checked' : ''} 
                               onchange="toggleChannel('${channel.name}', this.checked)">
                        <span class="slider"></span>
                    </label>
                </div>
            </div>
        `;
    }).join('');
}

async function toggleChannel(name, enabled) {
    if (!notifierConfig[name]) {
        notifierConfig[name] = {};
    }
    notifierConfig[name].enabled = enabled;

    const res = await api('/api/notifier/config', {
        method: 'PUT',
        body: notifierConfig
    });

    if (res.code === 0) {
        showToast(enabled ? '已启用' : '已停用', 'success');
    } else {
        showToast('操作失败', 'error');
        loadChannels();
    }
}

function openChannelConfig(channel) {
    currentChannel = channel;
    const labels = {
        serverchan: 'Server酱配置',
        pushplus: 'PushPlus配置',
        wecom: '企业微信配置',
        feishu: '飞书配置',
        bark: 'Bark配置',
        telegram: 'Telegram配置',
    };

    document.getElementById('channel-modal-title').textContent = labels[channel] || '渠道配置';
    const body = document.getElementById('channel-modal-body');

    const config = notifierConfig[channel] || {};

    let formHtml = '';

    if (channel === 'serverchan') {
        formHtml = `
            <div class="form-group">
                <label>SendKey</label>
                <input type="text" class="form-input" id="channel-send-key" 
                       value="${config.send_key || ''}" 
                       placeholder="请输入Server酱的SendKey">
                <small class="text-muted">在 sct.ftqq.com 注册后获取</small>
            </div>
        `;
    } else if (channel === 'pushplus') {
        formHtml = `
            <div class="form-group">
                <label>Token</label>
                <input type="text" class="form-input" id="channel-token" 
                       value="${config.token || ''}" 
                       placeholder="请输入PushPlus的Token">
                <small class="text-muted">在 www.pushplus.plus 注册后获取</small>
            </div>
        `;
    } else if (channel === 'wecom') {
        formHtml = `
            <div class="form-group">
                <label>Webhook地址</label>
                <input type="text" class="form-input" id="channel-webhook" 
                       value="${config.webhook_url || ''}" 
                       placeholder="请输入企业微信群机器人Webhook地址">
                <small class="text-muted">在企业微信群中添加机器人获取</small>
            </div>
        `;
    } else if (channel === 'feishu') {
        formHtml = `
            <div class="form-group">
                <label>Webhook地址</label>
                <input type="text" class="form-input" id="channel-webhook" 
                       value="${config.webhook_url || ''}" 
                       placeholder="请输入飞书群机器人Webhook地址">
                <small class="text-muted">在飞书群中添加自定义机器人获取</small>
            </div>
        `;
    } else if (channel === 'bark') {
        formHtml = `
            <div class="form-group">
                <label>服务器地址</label>
                <input type="text" class="form-input" id="channel-server-url" 
                       value="${config.server_url || 'https://api.day.app'}" 
                       placeholder="请输入Bark服务器地址">
                <small class="text-muted">默认使用官方服务器，可自建</small>
            </div>
            <div class="form-group">
                <label>设备Key</label>
                <input type="text" class="form-input" id="channel-device-key" 
                       value="${config.device_key || ''}" 
                       placeholder="请输入Bark设备Key">
                <small class="text-muted">在Bark App中查看</small>
            </div>
        `;
    } else if (channel === 'telegram') {
        formHtml = `
            <div class="form-group">
                <label>Bot Token</label>
                <input type="text" class="form-input" id="channel-bot-token" 
                       value="${config.bot_token || ''}" 
                       placeholder="请输入Telegram Bot Token">
                <small class="text-muted">通过 @BotFather 创建机器人获取</small>
            </div>
            <div class="form-group">
                <label>Chat ID</label>
                <input type="text" class="form-input" id="channel-chat-id" 
                       value="${config.chat_id || ''}" 
                       placeholder="请输入Chat ID">
                <small class="text-muted">你的用户ID或群组ID</small>
            </div>
        `;
    }

    body.innerHTML = formHtml;
    document.getElementById('channel-modal').classList.add('active');
}

function closeChannelModal() {
    document.getElementById('channel-modal').classList.remove('active');
    currentChannel = null;
}

async function saveChannelConfig() {
    if (!currentChannel) return;

    const config = notifierConfig[currentChannel] || {};

    if (currentChannel === 'serverchan') {
        config.send_key = document.getElementById('channel-send-key').value.trim();
    } else if (currentChannel === 'pushplus') {
        config.token = document.getElementById('channel-token').value.trim();
    } else if (currentChannel === 'wecom' || currentChannel === 'feishu') {
        config.webhook_url = document.getElementById('channel-webhook').value.trim();
    } else if (currentChannel === 'bark') {
        config.server_url = document.getElementById('channel-server-url').value.trim();
        config.device_key = document.getElementById('channel-device-key').value.trim();
    } else if (currentChannel === 'telegram') {
        config.bot_token = document.getElementById('channel-bot-token').value.trim();
        config.chat_id = document.getElementById('channel-chat-id').value.trim();
    }

    notifierConfig[currentChannel] = config;

    const res = await api('/api/notifier/config', {
        method: 'PUT',
        body: notifierConfig
    });

    if (res.code === 0) {
        showToast('保存成功', 'success');
        closeChannelModal();
        loadChannels();
    } else {
        showToast('保存失败', 'error');
    }
}

async function testCurrentChannel() {
    if (!currentChannel) return;

    // 先保存配置
    await saveChannelConfig();

    showToast('正在发送测试消息...');
    const res = await api('/api/notifier/test', {
        method: 'POST',
        body: { channel: currentChannel }
    });

    if (res.code === 0) {
        showToast('测试成功，请检查推送', 'success');
    } else {
        showToast('测试失败: ' + res.msg, 'error');
    }
}

// ============ 推送日志 ============
async function loadPushLogs(page = 1) {
    currentLogPage = page;
    const pageSize = 20;

    const res = await api(`/api/push-logs?page=${page}&page_size=${pageSize}`);
    const tbody = document.getElementById('push-log-body');

    if (res.code !== 0) {
        tbody.innerHTML = '<tr><td colspan="5" class="text-center">加载失败</td></tr>';
        return;
    }

    const data = res.data;

    if (data.list.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" class="text-center">暂无推送记录</td></tr>';
        document.getElementById('log-pagination').innerHTML = '';
        return;
    }

    tbody.innerHTML = data.list.map(log => `
        <tr>
            <td>${log.created_at}</td>
            <td><span class="badge badge-default">${log.channel}</span></td>
            <td style="max-width: 300px;">${escapeHtml(log.title)}</td>
            <td>
                <span class="badge ${log.success ? 'badge-success' : 'badge-error'}">
                    ${log.success ? '成功' : '失败'}
                </span>
            </td>
            <td style="max-width: 200px; color: var(--error-color);">
                ${log.error_msg || '-'}
            </td>
        </tr>
    `).join('');

    renderPagination('log-pagination', data.total, pageSize, page, loadPushLogs);
}

// ============ 系统设置 ============
async function loadSettings() {
    const res = await api('/api/config');
    if (res.code === 0) {
        const config = res.data;
        document.getElementById('setting-interval').value = config.scheduler?.check_interval_minutes || 10;
        document.getElementById('setting-auto-start').checked = config.scheduler?.enable_at_startup !== false;
    }
}

async function saveSettings() {
    const interval = parseInt(document.getElementById('setting-interval').value);
    const autoStart = document.getElementById('setting-auto-start').checked;

    if (!interval || interval < 1) {
        showToast('请输入有效的检查间隔', 'error');
        return;
    }

    const res = await api('/api/config/scheduler', {
        method: 'PUT',
        body: {
            check_interval_minutes: interval,
            enable_at_startup: autoStart
        }
    });

    if (res.code === 0) {
        showToast('保存成功', 'success');
        refreshStatus();
    } else {
        showToast('保存失败', 'error');
    }
}

// ============ 工具函数 ============
function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function formatTime(timeStr) {
    if (!timeStr) return '';
    const date = new Date(timeStr);
    const now = new Date();
    const diff = now - date;

    if (diff < 60000) return '刚刚';
    if (diff < 3600000) return Math.floor(diff / 60000) + '分钟前';
    if (diff < 86400000) return Math.floor(diff / 3600000) + '小时前';
    if (diff < 604800000) return Math.floor(diff / 86400000) + '天前';

    return timeStr.substring(0, 10);
}

function formatDuration(seconds) {
    if (!seconds) return '';
    const min = Math.floor(seconds / 60);
    const sec = seconds % 60;
    return `${min}:${sec.toString().padStart(2, '0')}`;
}

function renderPagination(containerId, total, pageSize, currentPage, callback) {
    const container = document.getElementById(containerId);
    const totalPages = Math.ceil(total / pageSize);

    if (totalPages <= 1) {
        container.innerHTML = '';
        return;
    }

    let html = '';

    // 上一页
    html += `<button class="page-btn" ${currentPage === 1 ? 'disabled' : ''} 
            onclick="${callback.name}(${currentPage - 1})">上一页</button>`;

    // 页码
    const maxVisible = 5;
    let startPage = Math.max(1, currentPage - Math.floor(maxVisible / 2));
    let endPage = Math.min(totalPages, startPage + maxVisible - 1);

    if (endPage - startPage < maxVisible - 1) {
        startPage = Math.max(1, endPage - maxVisible + 1);
    }

    if (startPage > 1) {
        html += `<button class="page-btn" onclick="${callback.name}(1)">1</button>`;
        if (startPage > 2) {
            html += '<span style="padding: 0 4px;">...</span>';
        }
    }

    for (let i = startPage; i <= endPage; i++) {
        html += `<button class="page-btn ${i === currentPage ? 'active' : ''}" 
                onclick="${callback.name}(${i})">${i}</button>`;
    }

    if (endPage < totalPages) {
        if (endPage < totalPages - 1) {
            html += '<span style="padding: 0 4px;">...</span>';
        }
        html += `<button class="page-btn" onclick="${callback.name}(${totalPages})">${totalPages}</button>`;
    }

    // 下一页
    html += `<button class="page-btn" ${currentPage === totalPages ? 'disabled' : ''} 
            onclick="${callback.name}(${currentPage + 1})">下一页</button>`;

    container.innerHTML = html;
}
