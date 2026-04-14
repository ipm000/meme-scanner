let refreshTimer = null;

async function loadTokens() {
    const chain = document.getElementById('chainFilter').value;
    const sort = document.getElementById('sortBy').value;
    const flagged = document.getElementById('flaggedOnly').checked;

    let url = `/api/tokens?limit=100&sort=${sort}`;
    if (chain) url += `&chain=${chain}`;
    if (flagged) url += `&flagged=true`;

    try {
        const resp = await fetch(url);
        const tokens = await resp.json();
        renderTable(tokens);
    } catch (e) {
        console.error('Failed to load tokens:', e);
    }
}

function renderTable(tokens) {
    const tbody = document.getElementById('tokenBody');
    if (!tokens.length) {
        tbody.innerHTML = '<tr><td colspan="11" class="loading">No tokens found yet. Scanning in progress...</td></tr>';
        return;
    }

    tbody.innerHTML = tokens.map(t => {
        const scoreClass = t.risk_score >= 70 ? 'score-high' : t.risk_score >= 40 ? 'score-mid' : 'score-low';
        const chainClass = `chain-${t.chain}`;
        const pChange = t.price_change_h1 || 0;
        const pClass = pChange > 0 ? 'price-up' : pChange < 0 ? 'price-down' : '';
        const pSign = pChange > 0 ? '+' : '';
        const timeAgo = timeSince(t.discovered_at);
        const links = parseLinks(t.social_links);
        const flagIcon = t.flagged ? '⭐' : '☆';

        return `<tr>
            <td class="${scoreClass}">${t.risk_score} ${escapeHtml(t.risk_label || '')}</td>
            <td><span class="chain-badge ${chainClass}">${t.chain.toUpperCase()}</span></td>
            <td><b>${escapeHtml(t.name || 'Unknown')}</b></td>
            <td>$${formatNum(t.price_usd)}</td>
            <td>$${formatNum(t.volume_h1)}</td>
            <td>
                <span class="price-up">${t.buys_h1 || 0}</span> /
                <span class="price-down">${t.sells_h1 || 0}</span>
            </td>
            <td>$${formatNum(t.liquidity_usd)}</td>
            <td class="${pClass}">${pSign}${pChange.toFixed(1)}%</td>
            <td>${links}</td>
            <td title="${t.discovered_at || ''}">${timeAgo}</td>
            <td><button class="flag-btn" onclick="toggleFlag('${t.pool_address}', ${t.flagged ? 0 : 1})">${flagIcon}</button></td>
        </tr>`;
    }).join('');
}

function parseLinks(socialLinks) {
    if (!socialLinks) return '-';
    return socialLinks.split('|').map(l => {
        l = l.trim();
        if (l.startsWith('twitter:')) return `<a class="link-a" href="${l.slice(8).trim()}" target="_blank">🐦</a>`;
        if (l.startsWith('telegram:')) return `<a class="link-a" href="${l.slice(9).trim()}" target="_blank">✈️</a>`;
        if (l.startsWith('web:')) return `<a class="link-a" href="${l.slice(4).trim()}" target="_blank">🌐</a>`;
        return '';
    }).join('');
}

function formatNum(n) {
    if (!n || n === 0) return '0';
    if (n >= 1e6) return (n / 1e6).toFixed(2) + 'M';
    if (n >= 1e3) return (n / 1e3).toFixed(1) + 'K';
    if (n < 0.00001) return n.toExponential(2);
    return n.toFixed(n < 1 ? 6 : 2);
}

function timeSince(dateStr) {
    if (!dateStr) return '?';
    const d = new Date(dateStr.endsWith('Z') ? dateStr : dateStr + 'Z');
    const diff = (Date.now() - d.getTime()) / 1000;
    if (diff < 60) return Math.floor(diff) + 's';
    if (diff < 3600) return Math.floor(diff / 60) + 'm';
    if (diff < 86400) return Math.floor(diff / 3600) + 'h';
    return Math.floor(diff / 86400) + 'd';
}

function escapeHtml(s) {
    const d = document.createElement('div');
    d.textContent = s;
    return d.innerHTML;
}

async function toggleFlag(poolAddress, flagged) {
    await fetch(`/api/flag/${poolAddress}`, {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({flagged: !!flagged})
    });
    loadTokens();
}

async function manualScan() {
    const btn = document.querySelector('.scan-btn');
    const status = document.getElementById('scan-status');
    btn.disabled = true;
    status.textContent = '⏳ Scanning...';
    try {
        await fetch('/api/scan', {method: 'POST'});
        setTimeout(() => {
            loadTokens();
            updateStats();
            status.textContent = '✅ Done!';
            setTimeout(() => status.textContent = '', 3000);
        }, 8000);
    } catch(e) {
        status.textContent = '❌ Error';
    }
    btn.disabled = false;
}

async function updateStats() {
    try {
        const resp = await fetch('/api/stats');
        const stats = await resp.json();
        document.getElementById('stat-solana').textContent = stats.solana || 0;
        document.getElementById('stat-base').textContent = stats.base || 0;
        document.getElementById('stat-ethereum').textContent = stats.ethereum || 0;
        document.getElementById('stat-bsc').textContent = stats.bsc || 0;
        document.getElementById('stat-total').textContent = stats.total || 0;
    } catch(e) {}
}

// Event listeners
document.getElementById('chainFilter').addEventListener('change', loadTokens);
document.getElementById('sortBy').addEventListener('change', loadTokens);
document.getElementById('flaggedOnly').addEventListener('change', loadTokens);

// Auto refresh every 30s
loadTokens();
updateStats();
refreshTimer = setInterval(() => { loadTokens(); updateStats(); }, 30000);
