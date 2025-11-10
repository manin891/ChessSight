// static/js/app.js - OPTIMALIZOVANÁ VERZIA
let progressInterval;
let isAnalyzing = false;
let currentRequestController = null; // 🚀 Pre abort requestov

// 🚀 DEBOUNCE PRE INPUT EVENTY
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// 🚀 OPTIMALIZOVANÉ EVENT LISTENERS
document.getElementById('castling').addEventListener('change', debounce(function() {
    const customGroup = document.getElementById('custom-castling-group');
    customGroup.style.display = this.value === 'custom' ? 'block' : 'none';
}, 150));

document.getElementById('en_passant').addEventListener('change', debounce(function() {
    const customGroup = document.getElementById('custom-en-passant-group');
    customGroup.style.display = this.value === 'custom' ? 'block' : 'none';
}, 150));

document.getElementById('analyze-btn').addEventListener('click', startAnalysis);
document.getElementById('stop-btn').addEventListener('click', stopAnalysis);

// 🚀 MEMOIZÁCIA PRE BOARD COORDINATES
const coordinatesCache = {};
function drawBoardCoordinates(orientation) {
    // Skontroluj cache
    const cacheKey = `coords_${orientation}`;
    if (coordinatesCache[cacheKey]) {
        document.getElementById('board-files').innerHTML = coordinatesCache[cacheKey].files;
        document.getElementById('board-ranks').innerHTML = coordinatesCache[cacheKey].ranks;
        return;
    }

    // Súbory (písmená)
    const filesContainer = document.getElementById('board-files');
    let filesHtml = '';
    const files = orientation === 'white_bottom' ? ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h'] : ['h', 'g', 'f', 'e', 'd', 'c', 'b', 'a'];
    
    files.forEach(file => {
        filesHtml += `<div class="board-file">${file}</div>`;
    });
    
    filesContainer.innerHTML = filesHtml;
    
    // Radky (čísla)
    const ranksContainer = document.getElementById('board-ranks');
    let ranksHtml = '';
    const ranks = orientation === 'white_bottom' ? ['8', '7', '6', '5', '4', '3', '2', '1'] : ['1', '2', '3', '4', '5', '6', '7', '8'];
    
    ranks.forEach(rank => {
        ranksHtml += `<div class="board-rank">${rank}</div>`;
    });
    
    ranksContainer.innerHTML = ranksHtml;
    
    // Ulož do cache
    coordinatesCache[cacheKey] = { files: filesHtml, ranks: ranksHtml };
}

// 🚀 OPTIMALIZOVANÁ PROGRESS SIMULÁCIA
function simulateProgress() {
    const progressFill = document.getElementById('progress-fill');
    const progressText = document.getElementById('progress-text');
    
    // Zastav existujúci progress
    if (progressInterval) {
        clearInterval(progressInterval);
    }
    
    const steps = [
        {percent: 20, message: "📸 Capturing screenshot..."},
        {percent: 40, message: "🎯 Detecting chessboard..."},
        {percent: 60, message: "♟️ Detecting pieces..."},
        {percent: 80, message: "📝 Converting to FEN..."},
        {percent: 95, message: "🤖 Analyzing with Stockfish..."},
        {percent: 100, message: "✅ Analysis complete"}
    ];
    
    let currentStep = 0;
    
    progressInterval = setInterval(() => {
        if (currentStep < steps.length) {
            progressFill.style.width = steps[currentStep].percent + '%';
            progressText.textContent = steps[currentStep].message;
            currentStep++;
        } else {
            clearInterval(progressInterval);
        }
    }, 800); // 🚀 Kratšie intervaly pre plynulejší progress
}

// 🚀 RÝCHLEJŠIE DOM MANIPULÁCIE
function resetToDefaultState() {
    // Zastaviť progress
    if (progressInterval) {
        clearInterval(progressInterval);
    }
    
    // 🚀 Batch DOM updates
    const elementsToUpdate = {
        'analysis-state': { display: 'flex' },
        'pre-analysis-board': { class: 'remove', value: 'hidden' },
        'progress-section': { class: 'add', value: 'hidden' },
        'post-analysis-board': { class: 'add', value: 'hidden' },
        'results': { class: 'add', value: 'hidden' },
        'variants-section': { class: 'add', value: 'hidden' }
    };
    
    Object.keys(elementsToUpdate).forEach(id => {
        const element = document.getElementById(id);
        const action = elementsToUpdate[id];
        
        if (action.class === 'add') {
            element.classList.add(action.value);
        } else if (action.class === 'remove') {
            element.classList.remove(action.value);
        } else if (action.display) {
            element.style.display = action.display;
        }
    });
    
    document.getElementById('board-status').textContent = 'Ready';
    document.getElementById('analyze-btn').disabled = false;
    document.getElementById('stop-btn').disabled = true;
    document.getElementById('loading').classList.add('hidden');
    
    isAnalyzing = false;
}

// 🚀 OPTIMALIZOVANÁ ANALÝZA S ABORT CONTROLLER
async function startAnalysis() {
    if (isAnalyzing) return;

    console.log('🚀 Starting analysis...');
    
    // 🚀 Vytvor nový AbortController pre tento request
    currentRequestController = new AbortController();
    
    const btn = document.getElementById('analyze-btn');
    const stopBtn = document.getElementById('stop-btn');
    const loading = document.getElementById('loading');
    
    // 🚀 Rýchlejšie získavanie hodnôt
    const formData = {
        orientation: document.getElementById('orientation').value,
        stockfish_time_ms: parseInt(parseFloat(document.getElementById('stockfish_time').value) * 1000),
        side_to_move: document.getElementById('side_to_move').value,
        castling: getCastlingValue(),
        en_passant: getEnPassantValue()
    };
    
    // 🚀 Okamžité UI updates
    isAnalyzing = true;
    btn.disabled = true;
    stopBtn.disabled = false;
    loading.classList.remove('hidden');
    document.getElementById('board-status').textContent = 'Analyzing...';
    
    // 🚀 Batch DOM updates
    document.getElementById('analysis-state').style.display = 'flex';
    document.getElementById('pre-analysis-board').classList.remove('hidden');
    document.getElementById('progress-section').classList.remove('hidden');
    document.getElementById('post-analysis-board').classList.add('hidden');
    document.getElementById('results').classList.add('hidden');
    document.getElementById('variants-section').classList.add('hidden');
    
    simulateProgress();
    
    try {
        const response = await fetch('/analyze-fast', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(formData),
            signal: currentRequestController.signal // 🚀 Pripoj abort signal
        });
        
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        
        const data = await response.json();
        
        clearInterval(progressInterval);
        
        if (data.success) {
            showResults(data, formData.orientation);
        } else {
            if (data.error && data.error.includes('stopped')) {
                resetToDefaultState();
            } else {
                showError(data.error);
            }
        }
        
    } catch (error) {
        if (error.name === 'AbortError') {
            console.log('🛑 Request aborted');
            resetToDefaultState();
        } else {
            clearInterval(progressInterval);
            showError('Connection failed: ' + error.message);
        }
    } finally {
        currentRequestController = null;
    }
}

// 🚀 POMOCNÉ FUNKCIE PRE RÝCHLEJŠIE ZÍSKAVANIE HODNÔT
function getCastlingValue() {
    const castling = document.getElementById('castling').value;
    return castling === 'custom' ? 
        (document.getElementById('custom_castling').value.trim() || 'KQkq') : 
        castling;
}

function getEnPassantValue() {
    const enPassant = document.getElementById('en_passant').value;
    return enPassant === 'custom' ? 
        (document.getElementById('custom_en_passant').value.trim() || '-') : 
        enPassant;
}

// 🚀 OPTIMALIZOVANÉ ZASTAVENIE ANALÝZY
async function stopAnalysis() {
    if (!isAnalyzing) return;
    
    console.log('🛑 Stopping analysis...');
    
    // 🚀 Okamžité UI update
    document.getElementById('stop-btn').disabled = true;
    document.getElementById('board-status').textContent = 'Stopping...';
    
    // 🚀 Zruš aktuálny request
    if (currentRequestController) {
        currentRequestController.abort();
    }
    
    try {
        const response = await fetch('/stop-analysis', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });
        
        if (response.ok) {
            resetToDefaultState();
        }
        
    } catch (error) {
        console.log('Stop request failed:', error);
        resetToDefaultState(); // 🚀 Fallback - reset UI anyway
    }
}

// 🚀 OPTIMALIZOVANÉ ZOBRAZOVANIE VÝSLEDKOV
function showResults(data, orientation) {
    // 🚀 Batch DOM updates
    document.getElementById('analysis-state').style.display = 'none';
    document.getElementById('post-analysis-board').classList.remove('hidden');
    
    // 🚀 Paralelné vykreslovanie
    Promise.all([
        drawChessBoard(data.fen, orientation),
        updateResultsContainer(data),
        showVariants(data.variants || [])
    ]).then(() => {
        document.getElementById('results').classList.remove('hidden');
        document.getElementById('board-status').textContent = 'Analysis complete';
        
        // 🚀 Reset buttons
        document.getElementById('analyze-btn').disabled = false;
        document.getElementById('stop-btn').disabled = true;
        document.getElementById('loading').classList.add('hidden');
        isAnalyzing = false;
    });
}

// 🚀 OPTIMALIZOVANÉ VYKRESLENIE ŠACHOVNICE
const boardCache = {};
function drawChessBoard(fen, orientation) {
    return new Promise(resolve => {
        // 🚀 Skontroluj cache
        const cacheKey = `board_${fen}_${orientation}`;
        if (boardCache[cacheKey]) {
            document.getElementById('chess-board-inner').innerHTML = boardCache[cacheKey];
            resolve();
            return;
        }

        const pieces = {
            'r': '♜', 'n': '♞', 'b': '♝', 'q': '♛', 'k': '♚', 'p': '♟',
            'R': '♖', 'N': '♘', 'B': '♗', 'Q': '♕', 'K': '♔', 'P': '♙'
        };
        
        let ranks = fen.split(' ')[0].split('/');
        if (orientation === 'black_bottom') {
            ranks = ranks.reverse();
        }
        
        drawBoardCoordinates(orientation);
        
        const boardInner = document.getElementById('chess-board-inner');
        let html = '';
        
        for (let row = 0; row < 8; row++) {
            for (let col = 0; col < 8; col++) {
                const isLight = (row + col) % 2 === 0;
                let piece = ' ';
                let pieceType = '';
                
                const rank = ranks[row];
                let fileIndex = 0;
                
                for (let char of rank) {
                    if (isNaN(char)) {
                        if (fileIndex === col) {
                            piece = pieces[char] || ' ';
                            pieceType = char === char.toUpperCase() ? 'white-piece' : 'black-piece';
                            break;
                        }
                        fileIndex++;
                    } else {
                        fileIndex += parseInt(char);
                    }
                }
                
                html += `<div class="board-square ${isLight ? 'square-light' : 'square-dark'} ${pieceType}">${piece}</div>`;
            }
        }
        
        boardInner.innerHTML = html;
        boardCache[cacheKey] = html; // 🚀 Ulož do cache
        resolve();
    });
}

// 🚀 OPTIMALIZOVANÉ ZOBRAZOVANIE VARIANT
function showVariants(variants) {
    return new Promise(resolve => {
        const variantsContainer = document.getElementById('variants-container');
        
        if (!variants || variants.length === 0) {
            document.getElementById('variants-section').classList.add('hidden');
            resolve();
            return;
        }
        
        let variantsHtml = '';
        variants.forEach(variant => {
            const scoreClass = variant.score.startsWith('-') ? 'score-negative' : 
                             variant.score.startsWith('M') ? 'score-mate' : 'score-positive';
            
            variantsHtml += `
                <div class="variant-item">
                    <div class="variant-moves">
                        <strong>${variant.depth}.</strong> ${variant.moves}
                    </div>
                    <div class="variant-score ${scoreClass}">
                        ${variant.score}
                    </div>
                </div>
            `;
        });
        
        variantsContainer.innerHTML = variantsHtml;
        document.getElementById('variants-section').classList.remove('hidden');
        resolve();
    });
}

// 🚀 OPTIMALIZOVANÉ ZOBRAZOVANIE VÝSLEDKOV
function updateResultsContainer(data) {
    return new Promise(resolve => {
        const resultsContainer = document.getElementById('results-container');
        resultsContainer.innerHTML = `
            <div class="result-card full-width">
                <div class="result-label">FEN</div>
                <div class="result-value fen-display">${data.fen}</div>
            </div>
            <div class="result-card">
                <div class="result-label">Best Move</div>
                <div class="result-value">${data.best_move || 'N/A'}</div>
            </div>
            <div class="result-card">
                <div class="result-label">Score</div>
                <div class="result-value">${data.score || 'N/A'}</div>
            </div>
            <div class="result-card">
                <div class="result-label">Pieces</div>
                <div class="result-value">${data.pieces_detected}</div>
            </div>
            <div class="result-card">
                <div class="result-label">Castling</div>
                <div class="result-value">${data.castling || 'KQkq'}</div>
            </div>
            <div class="result-card">
                <div class="result-label">En Passant</div>
                <div class="result-value">${data.en_passant || '-'}</div>
            </div>
        `;
        resolve();
    });
}

function showError(error) {
    document.getElementById('board-status').textContent = 'Error: ' + error;
    resetToDefaultState();
    clearInterval(progressInterval);
}

// Initialize
document.addEventListener('DOMContentLoaded', function() {
    console.log('♟️ ChessSight ready - OPTIMIZED UI');
    resetToDefaultState();
});