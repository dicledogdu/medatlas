/**
 * AŞAMA 5: WEB ARAYÜZÜ - JAVASCRIPT
 * Frontend mantığı ve API entegrasyonu
 */

// ============================================================================
// KONFIGÜRASYON
// ============================================================================

const API_BASE_URL = 'http://localhost:8000';
const DEFAULT_RESULT_COUNT = 10;

// ============================================================================
// GLOBAL STATE
// ============================================================================

let appState = {
    currentTab: 'search',
    systemStats: null,
    themes: null,
    isLoading: false
};

// ============================================================================
// BAŞLATMA VE EVENT LISTENERS
// ============================================================================

document.addEventListener('DOMContentLoaded', () => {
    console.log('🚀 Uygulama başlatılıyor...');
    
    // Initialize tab navigation
    initializeTabs();
    
    // Initialize search
    initializeSearch();
    
    // Load initial data
    loadSystemStatus();
    loadThemes();
    loadResearchGaps();
    loadStatistics();
});

// ============================================================================
// TAB NAVIGATION
// ============================================================================

function initializeTabs() {
    const tabButtons = document.querySelectorAll('.tab-button');
    
    tabButtons.forEach(button => {
        button.addEventListener('click', (e) => {
            const tabName = e.target.dataset.tab;
            switchTab(tabName);
        });
    });
}

function switchTab(tabName) {
    // Update active tab button
    document.querySelectorAll('.tab-button').forEach(btn => {
        btn.classList.remove('active');
    });
    event.target.classList.add('active');
    
    // Update active tab content
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.remove('active');
    });
    document.getElementById(tabName).classList.add('active');
    
    appState.currentTab = tabName;
    console.log(`📑 Tab değiştirildi: ${tabName}`);
}

// ============================================================================
// SEARCH FUNCTIONALITY
// ============================================================================

function initializeSearch() {
    const searchButton = document.getElementById('search-button');
    const reportButton = document.getElementById('report-button');
    const searchInput = document.getElementById('search-input');
    
    if (searchButton) {
        searchButton.addEventListener('click', performSearch);
    }
    
    if (reportButton) {
        reportButton.addEventListener('click', generateAIReport);
    }
    
    if (searchInput) {
        searchInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                performSearch();
            }
        });
    }
}

async function performSearch() {
    const query = document.getElementById('search-input').value.trim();
    const resultCount = parseInt(document.getElementById('result-count').value);
    const resultsContainer = document.getElementById('search-results');
    
    if (!query) {
        showMessage('Lütfen bir arama sorgusu girin', 'error', resultsContainer);
        return;
    }
    
    try {
        setLoading(true);
        showMessage('Aranıyor...', 'loading', resultsContainer);
        
        console.log(`🔍 Arama yapılıyor: "${query}" (${resultCount} sonuç)`);
        
        const response = await fetch(`${API_BASE_URL}/api/search`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                query: query,
                n_results: resultCount
            })
        });
        
        if (!response.ok) {
            throw new Error(`API hatası: ${response.status}`);
        }
        
        const data = await response.json();
        displaySearchResults(data);
        
    } catch (error) {
        console.error('❌ Arama hatası:', error);
        showMessage(`Arama hatası: ${error.message}`, 'error', resultsContainer);
    } finally {
        setLoading(false);
    }
}

function displaySearchResults(data) {
    const resultsContainer = document.getElementById('search-results');
    resultsContainer.innerHTML = '';
    
    if (!data.results || data.results.length === 0) {
        showMessage('Sonuç bulunamadı', 'error', resultsContainer);
        return;
    }
    
    const resultHTML = data.results.map(result => `
        <div class="result-card">
            <div class="result-header">
                <div>
                    <span class="result-rank">${result.rank}</span>
                    <span class="result-similarity">📊 ${result.similarity}%</span>
                </div>
            </div>
            <p class="result-abstract">
                "${result.abstract}"
            </p>
            <div class="result-meta">
                <div class="meta-item">
                    <strong>📚 Kaynak:</strong>
                    <span>${result.source}</span>
                </div>
                <div class="meta-item">
                    <strong>📅 Yıl:</strong>
                    <span>${result.year}</span>
                </div>
                <div class="meta-item">
                    <strong>👤 Yazar:</strong>
                    <span>${result.authors.substring(0, 50)}${result.authors.length > 50 ? '...' : ''}</span>
                </div>
            </div>
        </div>
    `).join('');
    
    resultsContainer.innerHTML = `
        <div class="success-message">
            ✅ ${data.total} makale bulundu
        </div>
        ${resultHTML}
    `;
    
    console.log(`✅ ${data.total} sonuç gösterildi`);
}

// ============================================================================
// AI REPORT GENERATION
// ============================================================================

async function generateAIReport() {
    const query = document.getElementById('search-input').value.trim();
    const reportContainer = document.getElementById('ai-report');
    const searchResults = document.getElementById('search-results');
    
    if (!query) {
        showMessage('Lütfen bir konu girin', 'error', reportContainer);
        return;
    }
    
    try {
        setLoading(true);
        reportContainer.style.display = 'block';
        searchResults.innerHTML = '';
        showMessage('🤖 AI rapor oluşturuluyor, lütfen bekleyin (30-60 saniye)...', 'loading', reportContainer);
        
        console.log(`🤖 AI Rapor oluşturuluyor: "${query}"`);
        
        const response = await fetch(`${API_BASE_URL}/api/generate-report`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                topic: query,
                n_papers: 20
            })
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || `API hatası: ${response.status}`);
        }
        
        const data = await response.json();
        displayAIReport(data);
        
    } catch (error) {
        console.error('❌ AI rapor hatası:', error);
        showMessage(`Hata: ${error.message}`, 'error', reportContainer);
    } finally {
        setLoading(false);
    }
}

function displayAIReport(data) {
    const reportContainer = document.getElementById('ai-report');
    
    if (!data || !data.report) {
        showMessage('Rapor oluşturulamadı', 'error', reportContainer);
        return;
    }
    
    // Markdown-like formatı HTML'e çevir
    let reportHTML = data.report
        .replace(/## (.*?)\\n/g, '<h3>$1</h3>')
        .replace(/\\*\\*(.*?)\\*\\*/g, '<strong>$1</strong>')
        .replace(/- (.*?)\\n/g, '<li>$1</li>')
        .replace(/\\n\\n/g, '<br><br>')
        .replace(/\\n/g, '<br>');
    
    reportContainer.innerHTML = `
        <div class="ai-report-card">
            <div class="ai-report-header">
                <h2>🤖 AI Araştırma Raporu</h2>
                <div class="ai-report-meta">
                    <span class="meta-badge">📚 ${data.related_papers} makale analiz edildi</span>
                    <span class="meta-badge">🎯 ${data.themes_found.length} tema bulundu</span>
                </div>
            </div>
            <div class="ai-report-topic">
                <strong>Konu:</strong> ${data.topic}
            </div>
            ${data.themes_found.length > 0 ? `
                <div class="ai-report-themes">
                    <strong>İlgili Temalar:</strong>
                    ${data.themes_found.map(theme => `<span class="theme-badge">${theme}</span>`).join('')}
                </div>
            ` : ''}
            <div class="ai-report-content">
                ${reportHTML}
            </div>
            <div class="ai-report-footer">
                <small>⚠️ Bu rapor AI tarafından oluşturulmuştur. Bilimsel doğruluğu kontrol edilmelidir.</small>
            </div>
        </div>
    `;
    
    reportContainer.style.display = 'block';
    console.log(`✅ ${data.total} sonuç gösterildi`);
}

// ============================================================================
// AI REPORT GENERATION
// ============================================================================

async function generateAIReport() {
    const topic = document.getElementById('search-input').value.trim();
    const reportContainer = document.getElementById('ai-report');
    const searchResults = document.getElementById('search-results');
    
    if (!topic) {
        showMessage('Lütfen bir konu girin', 'error', reportContainer);
        return;
    }
    
    try {
        setLoading(true);
        
        // Rapor alanını göster ve yükleme mesajı
        reportContainer.style.display = 'block';
        searchResults.style.display = 'none';
        reportContainer.innerHTML = `
            <div class="loading">
                <div class="loading-spinner"></div>
                <p>🤖 AI rapor oluşturuluyor... (Bu işlem 10-30 saniye sürebilir)</p>
            </div>
        `;
        
        console.log(`🤖 AI rapor oluşturuluyor: "${topic}"`);
        
        const response = await fetch(`${API_BASE_URL}/api/generate-report`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                topic: topic,
                n_papers: 20
            })
        });
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.detail || `API hatası: ${response.status}`);
        }
        
        const data = await response.json();
        displayAIReport(data);
        
    } catch (error) {
        console.error('❌ AI rapor hatası:', error);
        showMessage(`Hata: ${error.message}`, 'error', reportContainer);
    } finally {
        setLoading(false);
    }
}

function displayAIReport(data) {
    const reportContainer = document.getElementById('ai-report');
    
    if (!data || !data.report) {
        showMessage('Rapor oluşturulamadı', 'error', reportContainer);
        return;
    }
    
    // Markdown-like raporu HTML'e çevir (basit)
    let reportHTML = data.report
        .replace(/## (.*)/g, '<h3>$1</h3>')
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/- (.*)/g, '<li>$1</li>')
        .replace(/\n\n/g, '</p><p>')
        .replace(/(\d+)\. (.*)/g, '<div class="report-item">$1. $2</div>');
    
    reportHTML = `<p>${reportHTML}</p>`;
    
    const themesHTML = data.themes_found && data.themes_found.length > 0
        ? data.themes_found.map(theme => `<span class="keyword-tag">${theme}</span>`).join('')
        : '<span class="keyword-tag">Tema bulunamadı</span>';
    
    reportContainer.innerHTML = `
        <div class="ai-report-card">
            <div class="report-header">
                <h3>🤖 AI Araştırma Boşluğu Raporu</h3>
                <div class="report-meta">
                    <span class="meta-badge">📊 ${data.related_papers} makale analiz edildi</span>
                    <span class="meta-badge">🎯 Konu: ${data.topic}</span>
                </div>
            </div>
            
            <div class="report-themes">
                <strong>İlgili Temalar:</strong>
                ${themesHTML}
            </div>
            
            <div class="report-content">
                ${reportHTML}
            </div>
            
            <div class="report-footer">
                <button class="btn btn-secondary" onclick="document.getElementById('ai-report').style.display='none'; document.getElementById('search-results').style.display='block';">
                    ← Arama Sonuçlarına Dön
                </button>
                <button class="btn btn-primary" onclick="(function(){ document.getElementById('search-input').value='${data.topic}'; document.getElementById('ai-report').style.display='none'; document.getElementById('search-results').style.display='block'; performSearch(); })();">
                    🔍 İlgili Makaleleri Göster
                </button>
            </div>
        </div>
    `;
    
    console.log(`✅ AI rapor gösterildi: ${data.related_papers} makale`);
}

// ============================================================================
// RESEARCH GAPS FUNCTIONALITY
// ============================================================================

async function loadResearchGaps() {
    try {
        console.log('⚠️  Araştırma boşlukları yükleniyor...');
        
        const response = await fetch(`${API_BASE_URL}/api/research-gaps`);
        
        if (!response.ok) {
            throw new Error(`API hatası: ${response.status}`);
        }
        
        const data = await response.json();
        displayResearchGaps(data);
        
    } catch (error) {
        console.error('❌ Gap yükleme hatası:', error);
        const container = document.getElementById('gaps-overview');
        if (container) {
            showMessage(`Boşluklar yüklenemedi: ${error.message}`, 'error', container);
        }
    }
}

function displayResearchGaps(data) {
    // Display overview
    const overview = document.getElementById('gaps-overview');
    const overviewHTML = `
        <div class="gap-overview-card critical">
            <div class="gap-overview-label">🔴 Kritik Boşluklar</div>
            <div class="gap-overview-number">${data.critical_gaps.length}</div>
        </div>
        <div class="gap-overview-card high">
            <div class="gap-overview-label">🟡 Yüksek Öncelikli</div>
            <div class="gap-overview-number">${data.high_gaps.length}</div>
        </div>
        <div class="gap-overview-card strong">
            <div class="gap-overview-label">🟢 İyi Araştırılmış</div>
            <div class="gap-overview-number">${data.strong_research_areas.length}</div>
        </div>
    `;
    overview.innerHTML = overviewHTML;
    
    // Display critical gaps
    const criticalContainer = document.getElementById('critical-gaps');
    const criticalHTML = data.critical_gaps.map(gap => `
        <div class="gap-item critical">
            <div class="gap-item-name">${gap.theme}</div>
            <div class="gap-item-count">📚 ${gap.papers} makale</div>
            <span class="gap-item-badge critical">${gap.urgency}</span>
        </div>
    `).join('') || '<p style="color: var(--text-light);">Kritik boşluk bulunamadı</p>';
    criticalContainer.innerHTML = criticalHTML;
    
    // Display high priority gaps
    const highContainer = document.getElementById('high-gaps');
    const highHTML = data.high_gaps.map(gap => `
        <div class="gap-item high">
            <div class="gap-item-name">${gap.theme}</div>
            <div class="gap-item-count">📚 ${gap.papers} makale</div>
            <span class="gap-item-badge high">${gap.urgency}</span>
        </div>
    `).join('') || '<p style="color: var(--text-light);">Yüksek öncelikli boşluk bulunamadı</p>';
    highContainer.innerHTML = highHTML;
    
    // Display strong areas
    const strongContainer = document.getElementById('strong-areas');
    const strongHTML = data.strong_research_areas.map(area => `
        <div class="gap-item strong">
            <div class="gap-item-name">${area.theme}</div>
            <div class="gap-item-count">📚 ${area.papers} makale</div>
            <span class="gap-item-badge strong">${area.status}</span>
        </div>
    `).join('') || '<p style="color: var(--text-light);">İyi araştırılmış alan bulunamadı</p>';
    strongContainer.innerHTML = strongHTML;
    
    // Display chart
    displayGapsChart(data);
    
    console.log(`✅ ${data.total_gaps} boşluk gösterildi`);
}

function displayGapsChart(data) {
    const chartContainer = document.getElementById('gaps-chart-container');
    
    const strongPercentage = data.analysis.coverage_percentage;
    const gapPercentage = data.analysis.gap_percentage;
    
    // Calculate heights based on percentages
    const strongHeight = Math.max(strongPercentage * 2, 20); // minimum 20px
    const gapHeight = Math.max(gapPercentage * 2, 20);
    
    const chartHTML = `
        <div class="gap-coverage-chart">
            <div class="gap-bar">
                <div class="gap-bar-fill strong" style="height: ${strongHeight}px;">
                    ${Math.round(strongPercentage)}%
                </div>
                <div class="gap-bar-label">İyi Araştırılmış<br>Alanlar</div>
            </div>
            <div class="gap-bar">
                <div class="gap-bar-fill" style="height: ${gapHeight}px;">
                    ${Math.round(gapPercentage)}%
                </div>
                <div class="gap-bar-label">Araştırma<br>Boşlukları</div>
            </div>
        </div>
        <div style="margin-top: 2rem; padding: 1rem; background: var(--light-bg); border-radius: 6px;">
            <p style="margin: 0.5rem 0;"><strong>📊 Analiz:</strong></p>
            <p style="margin: 0.5rem 0;">🟢 <strong>${data.strong_research_areas.length}</strong> tema iyi araştırılmış</p>
            <p style="margin: 0.5rem 0;">🔴 <strong>${data.critical_gaps.length}</strong> kritik boşluk tespit edildi</p>
            <p style="margin: 0.5rem 0;">🟡 <strong>${data.high_gaps.length}</strong> alanda yüksek öncelik gerekli</p>
            <p style="margin: 0.5rem 0; color: var(--text-light); font-size: 0.9rem;">Minimum araştırma eşiği: ${data.threshold} makale</p>
        </div>
    `;
    
    chartContainer.innerHTML = chartHTML;
}

// ============================================================================
// THEMES FUNCTIONALITY
// ============================================================================

async function loadThemes() {
    try {
        console.log('🎯 Temalar yükleniyor...');
        
        const response = await fetch(`${API_BASE_URL}/api/themes`);
        
        if (!response.ok) {
            throw new Error(`API hatası: ${response.status}`);
        }
        
        const data = await response.json();
        appState.themes = data;
        displayThemes(data);
        
    } catch (error) {
        console.error('❌ Tema yükleme hatası:', error);
        const container = document.getElementById('themes-container');
        if (container) {
            showMessage(`Temalar yüklenemedi: ${error.message}`, 'error', container);
        }
    }
}

function displayThemes(data) {
    const container = document.getElementById('themes-container');
    
    if (!data.themes || !data.themes.items || data.themes.items.length === 0) {
        showMessage('Tema verileri bulunamadı', 'error', container);
        return;
    }
    
    const themesHTML = data.themes.items.map(theme => `
        <div class="theme-card">
            <div class="theme-title">
                🎯 ${theme.name}
            </div>
            <div class="theme-keywords">
                ${theme.keywords.map(kw => `<span class="keyword-tag">${kw}</span>`).join('')}
            </div>
            <div class="theme-stats">
                <div class="stat">
                    <div class="stat-number">${theme.paper_count}</div>
                    <div class="stat-label">Makale</div>
                </div>
                <div class="stat">
                    <div class="stat-number">${theme.percentage}%</div>
                    <div class="stat-label">Oranı</div>
                </div>
            </div>
        </div>
    `).join('');
    
    container.innerHTML = themesHTML;
    console.log(`✅ ${data.total_themes} tema gösterildi`);
}

// ============================================================================
// STATISTICS FUNCTIONALITY
// ============================================================================

async function loadSystemStatus() {
    try {
        console.log('🏥 Sistem durumu kontrol ediliyor...');
        
        const response = await fetch(`${API_BASE_URL}/api/health`);
        
        if (!response.ok) {
            throw new Error(`API hatası: ${response.status}`);
        }
        
        const data = await response.json();
        updateStatus(data);
        
    } catch (error) {
        console.error('❌ Sistem durumu hatası:', error);
        updateStatus(null, error);
    }
}

function updateStatus(data, error) {
    const statusIndicator = document.getElementById('status-indicator');
    const statusText = document.getElementById('status-text');
    
    if (error) {
        statusIndicator.classList.remove('loading');
        statusIndicator.style.background = '#dc2626';
        statusText.textContent = '🔴 Bağlantı başarısız';
    } else {
        statusIndicator.classList.remove('loading');
        statusIndicator.style.background = '#10b981';
        statusText.textContent = `✅ ${data.papers} makale hazır`;
    }
}

async function loadStatistics() {
    try {
        console.log('📊 İstatistikler yükleniyor...');
        
        const response = await fetch(`${API_BASE_URL}/api/statistics`);
        
        if (!response.ok) {
            throw new Error(`API hatası: ${response.status}`);
        }
        
        const stats = await response.json();
        appState.systemStats = stats;
        displayStatistics(stats);
        
    } catch (error) {
        console.error('❌ İstatistik yükleme hatası:', error);
    }
}

function displayStatistics(stats) {
    // Update stat cards
    document.getElementById('stat-papers').textContent = stats.total_papers.toLocaleString('tr-TR');
    document.getElementById('stat-themes').textContent = stats.total_themes;
    document.getElementById('stat-embedding').textContent = `${stats.embedding_dimension}-dim`;
    document.getElementById('stat-database').textContent = stats.database;
    
    // Update distribution
    if (stats.theme_distribution) {
        displayDistribution(stats.theme_distribution);
        displayCharts(stats.theme_distribution);
    }
    
    // Yeni grafikler
    loadTimelineChart();
    loadSourceChart();
    
    console.log('✅ İstatistikler gösterildi');
}

function displayDistribution(distribution) {
    const distributionContainer = document.getElementById('distribution');
    
    // Sort by count descending
    const sorted = Object.entries(distribution)
        .sort((a, b) => b[1] - a[1])
        .slice(0, 15);
    
    const maxCount = Math.max(...sorted.map(([_, count]) => count));
    
    const distributionHTML = `
        <h3>📊 Tema Dağılımı (Tablo)</h3>
        <div class="distribution-list">
            ${sorted.map(([name, count]) => {
                const percentage = Math.round((count / maxCount) * 100);
                return `
                    <div class="distribution-item">
                        <div class="distribution-name">${name}</div>
                        <div class="distribution-bar">
                            <div class="distribution-fill" style="width: ${percentage}%">
                                ${count}
                            </div>
                        </div>
                    </div>
                `;
            }).join('')}
        </div>
    `;
    
    distributionContainer.innerHTML = distributionHTML;
}

// ============================================================================
// CHARTS VISUALIZATION
// ============================================================================

function displayCharts(distribution) {
    displayPieChart(distribution);
    displayBarChart(distribution);
}

function displayPieChart(distribution) {
    const container = document.getElementById('pie-chart');
    
    const entries = Object.entries(distribution)
        .sort((a, b) => b[1] - a[1])
        .slice(0, 10);
    
    const total = entries.reduce((sum, [_, count]) => sum + count, 0);
    
    // Renkler
    const colors = [
        '#2563eb', '#dc2626', '#ea580c', '#16a34a', '#9333ea',
        '#0891b2', '#7c2d12', '#1e40af', '#7e22ce', '#831843'
    ];
    
    // SVG boyutları
    const width = 280;
    const height = 280;
    const radius = 100;
    const centerX = width / 2;
    const centerY = height / 2;
    
    let startAngle = -Math.PI / 2;
    let slices = '';
    let labels = '';
    
    entries.forEach(([name, count], index) => {
        const percentage = (count / total) * 100;
        const sliceAngle = (count / total) * 2 * Math.PI;
        const endAngle = startAngle + sliceAngle;
        
        // Arc
        const x1 = centerX + radius * Math.cos(startAngle);
        const y1 = centerY + radius * Math.sin(startAngle);
        const x2 = centerX + radius * Math.cos(endAngle);
        const y2 = centerY + radius * Math.sin(endAngle);
        
        const largeArc = sliceAngle > Math.PI ? 1 : 0;
        
        const pathData = `
            M ${centerX} ${centerY}
            L ${x1} ${y1}
            A ${radius} ${radius} 0 ${largeArc} 1 ${x2} ${y2}
            Z
        `;
        
        slices += `
            <path d="${pathData}" 
                  fill="${colors[index % colors.length]}" 
                  stroke="white" 
                  stroke-width="2" 
                  style="cursor: pointer; transition: opacity 0.3s;"
                  onmouseover="this.style.opacity='0.8'"
                  onmouseout="this.style.opacity='1'"/>
        `;
        
        // Label
        const labelAngle = startAngle + sliceAngle / 2;
        const labelRadius = radius * 0.65;
        const labelX = centerX + labelRadius * Math.cos(labelAngle);
        const labelY = centerY + labelRadius * Math.sin(labelAngle);
        
        labels += `
            <text x="${labelX}" y="${labelY}" 
                  text-anchor="middle" 
                  dy="0.3em" 
                  font-size="12" 
                  font-weight="bold" 
                  fill="white"
                  pointer-events="none">
                ${percentage.toFixed(0)}%
            </text>
        `;
        
        startAngle = endAngle;
    });
    
    const svg = `
        <svg width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" class="pie-chart-svg" style="margin-bottom: 0.5rem;">
            ${slices}
            ${labels}
        </svg>
        <div class="chart-legend">
            ${entries.map(([name, count], i) => {
                const percentage = ((count / total) * 100).toFixed(1);
                return `
                    <div class="legend-item">
                        <div class="legend-color" style="background-color: ${colors[i % colors.length]}"></div>
                        <span><strong>${name}</strong><br>${count} makale (${percentage}%)</span>
                    </div>
                `;
            }).join('')}
        </div>
    `;
    
    container.innerHTML = svg;
    console.log('✅ Pasta grafik oluşturuldu');
}

function displayBarChart(distribution) {
    const container = document.getElementById('bar-chart');
    
    const entries = Object.entries(distribution)
        .sort((a, b) => b[1] - a[1])
        .slice(0, 10);
    
    const maxCount = Math.max(...entries.map(([_, count]) => count));
    
    const colors = [
        '#2563eb', '#dc2626', '#ea580c', '#16a34a', '#9333ea',
        '#0891b2', '#7c2d12', '#1e40af', '#7e22ce', '#831843'
    ];
    
    const barsHTML = entries.map(([name, count], index) => {
        const percentage = (count / maxCount) * 100;
        const height = Math.max(percentage * 2, 20); // minimum 20px
        return `
            <div class="bar-item" title="${name}: ${count} makale">
                <div class="bar-fill" style="height: ${height}px; background: linear-gradient(180deg, ${colors[index % colors.length]}, ${adjustColor(colors[index % colors.length], -20)});">
                    <span style="font-size: 0.7rem; white-space: nowrap;">${count}</span>
                </div>
                <div class="bar-label">${name.substring(0, 15)}</div>
            </div>
        `;
    }).join('');
    
    container.innerHTML = `
        <div class="bar-chart-container">
            ${barsHTML}
        </div>
    `;
    
    console.log('✅ Bar grafik oluşturuldu');
}

// Yardımcı fonksiyon: renk ayarla
function adjustColor(hex, percent) {
    const num = parseInt(hex.replace("#", ""), 16);
    const amt = Math.round(2.55 * percent);
    const R = (num >> 16) + amt;
    const G = (num >> 8 & 0x00FF) + amt;
    const B = (num & 0x0000FF) + amt;
    return "#" + (0x1000000 + Math.max(0, Math.min(255, R)) * 0x10000 +
        Math.max(0, Math.min(255, G)) * 0x100 +
        Math.max(0, Math.min(255, B)))
        .toString(16).slice(1);
}

// ============================================================================
// YENİ GRAFİKLER: ZAMAN SERİSİ VE KAYNAK DAĞILIMI
// ============================================================================

async function loadTimelineChart() {
    try {
        console.log('📅 Zaman serisi yükleniyor...');
        
        const response = await fetch(`${API_BASE_URL}/api/timeline`);
        if (!response.ok) throw new Error('Timeline API hatası');
        
        const data = await response.json();
        displayTimelineChart(data.timeline);
    } catch (error) {
        console.error('❌ Timeline yükleme hatası:', error);
    }
}

function displayTimelineChart(timeline) {
    const container = document.getElementById('timeline-chart');
    
    if (!timeline || Object.keys(timeline).length === 0) {
        container.innerHTML = '<p style="color: var(--text-light);">Zaman serisi verisi bulunamadı</p>';
        return;
    }
    
    const years = Object.keys(timeline).sort();
    const values = years.map(year => timeline[year]);
    const maxValue = Math.max(...values);
    
    const barsHTML = years.map(year => {
        const count = timeline[year];
        const height = Math.max((count / maxValue) * 250, 5);
        const opacity = 0.5 + (count / maxValue) * 0.5;
        
        return `
            <div class="timeline-bar" title="${year}: ${count} makale">
                <div class="timeline-bar-fill" 
                     style="height: ${height}px; opacity: ${opacity};">
                </div>
                <div class="timeline-bar-label">${year}</div>
                <div class="timeline-bar-value">${count}</div>
            </div>
        `;
    }).join('');
    
    container.innerHTML = `<div class="timeline-chart">${barsHTML}</div>`;
    console.log('✅ Zaman serisi grafik oluşturuldu');
}

async function loadSourceChart() {
    try {
        console.log('📊 Kaynak dağılımı yükleniyor...');
        
        const response = await fetch(`${API_BASE_URL}/api/sources`);
        if (!response.ok) throw new Error('Sources API hatası');
        
        const data = await response.json();
        displaySourceChart(data);
    } catch (error) {
        console.error('❌ Kaynak yükleme hatası:', error);
    }
}

function displaySourceChart(sources) {
    const container = document.getElementById('source-chart');
    
    if (!sources || Object.keys(sources).length === 0) {
        container.innerHTML = '<p style="color: var(--text-light);">Kaynak verisi bulunamadı</p>';
        return;
    }
    
    const colors = {
        "PubMed": "#2563eb",
        "arXiv": "#ea580c",
        "CrossRef": "#16a34a"
    };
    
    const sourceIcons = {
        "PubMed": "🔬",
        "arXiv": "📚",
        "CrossRef": "🔗"
    };
    
    const total = Object.values(sources).reduce((sum, s) => sum + s.count, 0);
    
    const cardsHTML = Object.entries(sources).map(([source, data]) => {
        const barWidth = (data.count / total) * 100;
        
        return `
            <div class="source-card">
                <div class="source-header">
                    ${sourceIcons[source] || '📊'} ${source}
                </div>
                <div class="source-content">
                    <div class="source-stat">
                        <span>Makale Sayısı:</span>
                        <span class="source-value">${data.count.toLocaleString('tr-TR')}</span>
                    </div>
                    <div class="source-stat">
                        <span>Oran:</span>
                        <span class="source-percentage">${data.percentage}%</span>
                    </div>
                    <div class="source-bar">
                        <div class="source-bar-fill" style="width: ${barWidth}%;"></div>
                    </div>
                </div>
            </div>
        `;
    }).join('');
    
    container.innerHTML = `<div class="source-distribution">${cardsHTML}</div>`;
    console.log('✅ Kaynak dağılımı grafik oluşturuldu');
}

// ============================================================================
// UTILITY FUNCTIONS
// ============================================================================

function setLoading(state) {
    appState.isLoading = state;
    const searchButton = document.getElementById('search-button');
    if (searchButton) {
        searchButton.disabled = state;
        searchButton.textContent = state ? '⏳ Aranıyor...' : 'ARA';
    }
}

function showMessage(message, type = 'info', container = null) {
    if (!container) {
        container = document.getElementById('search-results');
    }
    
    if (!container) return;
    
    const messageClass = {
        'error': 'error-message',
        'success': 'success-message',
        'loading': 'loading',
        'info': 'success-message'
    }[type];
    
    let messageHTML = '';
    
    if (type === 'loading') {
        messageHTML = `
            <div class="loading">
                <div class="loading-spinner"></div>
                <p>${message}</p>
            </div>
        `;
    } else {
        messageHTML = `<div class="${messageClass}">${message}</div>`;
    }
    
    container.innerHTML = messageHTML;
}

// ============================================================================
// HATA YAKALAMA
// ============================================================================

window.addEventListener('error', (event) => {
    console.error('❌ Global hata:', event.error);
});

// ============================================================================
// BAŞLANGIC MESAJLARI
// ============================================================================

console.log('%c🏥 Sağlık Araştırması AI Sistemi', 'font-size: 16px; font-weight: bold; color: #2563eb;');
console.log('%c✅ AŞAMA 1: 8.999 makale toplandı', 'color: #16a34a;');
console.log('%c✅ AŞAMA 2: Vectorleştirme tamamlandı', 'color: #16a34a;');
console.log('%c✅ AŞAMA 3: RAG + LLM hazırlandı', 'color: #16a34a;');
console.log('%c✅ AŞAMA 4: 15 tema tespit edildi', 'color: #16a34a;');
console.log('%c✅ AŞAMA 5: Web Arayüzü aktif', 'color: #16a34a;');
console.log('%cFastAPI Backend: http://localhost:8000', 'font-size: 12px; color: #2563eb;');
