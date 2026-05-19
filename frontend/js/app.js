// ────────────────────────────────────────────────────
    //  STATE
    // ────────────────────────────────────────────────────
    let sessionId = null;
    let totalQuestions = 0;
    let answeredCount = 0;
    let isBusy = false;
    let recorder = null;
    let recording = false;
    let chunks = [];
    let mouthAudioCtx = null;
    let mouthAnimFrame = null;
    let currentSpriteIndex = 0;

    // Süre sayacı
    let timerInterval = null;
    let timerSeconds = 0;
    let questionStartTime = null;
    let questionTimes = []; // her sorunun cevap süresi (saniye)

    // Double buffer
    let bufferA = null, bufferB = null, activeBuffer = 'A';

    // Sprites — Gerçek kapalılık/açıklık sırasına göre sıralandı
    const MOUTH_SPRITES = [
      '/assets/avatar_mouth_0.png',
      '/assets/avatar_mouth_3.png',
      '/assets/avatar_mouth_1.png',
      '/assets/avatar_mouth_5.png',
      '/assets/avatar_mouth_4.png',
      '/assets/avatar_mouth_2.png',
      '/assets/avatar_mouth_7.png',
      '/assets/avatar_mouth_9.png',
      '/assets/avatar_mouth_6.png',
      '/assets/avatar_mouth_8.png',
      '/assets/avatar_mouth_11.png',
      '/assets/avatar_mouth_10.png',
      '/assets/avatar_mouth_14.png',
      '/assets/avatar_mouth_12.png',
      '/assets/avatar_mouth_13.png',
      '/assets/avatar_mouth_15.png',
    ];
    const spriteImgs = MOUTH_SPRITES.map(src => {
      const img = new Image(); img.src = src; return img;
    });

    // ────────────────────────────────────────────────────
    //  DOUBLE BUFFER (flash-free sprite)
    // ────────────────────────────────────────────────────
    function initDoubleBuffer() {
      const wrap = document.getElementById('aylin-wrap');
      bufferA = document.getElementById('aylin-photo');
      bufferA.style.transition = 'opacity 40ms ease';

      bufferB = new Image();
      bufferB.src = MOUTH_SPRITES[0];
      bufferB.style.cssText = `
        position:absolute;top:0;left:0;width:100%;height:100%;
        object-fit:cover;border-radius:16px;opacity:0;
        transition:opacity 40ms ease;
      `;
      wrap.appendChild(bufferB);
    }

    function setMouthSprite(index) {
      if (index === currentSpriteIndex) return;
      currentSpriteIndex = index;
      const newSrc = spriteImgs[index].src;
      if (activeBuffer === 'A') {
        bufferB.src = newSrc;
        bufferB.style.opacity = '1';
        bufferA.style.opacity = '0';
        activeBuffer = 'B';
      } else {
        bufferA.src = newSrc;
        bufferA.style.opacity = '1';
        bufferB.style.opacity = '0';
        activeBuffer = 'A';
      }
    }

    function resetMouth() {
      currentSpriteIndex = -1;
      setMouthSprite(0);
    }

    // ────────────────────────────────────────────────────
    //  SÜRe SAYACI
    // ────────────────────────────────────────────────────
    function startTimer() {
      stopTimer();
      timerSeconds = 0;
      questionStartTime = Date.now();
      const el = document.getElementById('timer-display');
      el.classList.add('ticking');
      timerInterval = setInterval(() => {
        timerSeconds++;
        const m = String(Math.floor(timerSeconds / 60)).padStart(2, '0');
        const s = String(timerSeconds % 60).padStart(2, '0');
        el.textContent = `${m}:${s}`;
      }, 1000);
    }

    function stopTimer() {
      if (timerInterval) { clearInterval(timerInterval); timerInterval = null; }
      const el = document.getElementById('timer-display');
      el.classList.remove('ticking');
      if (questionStartTime) {
        const elapsed = Math.round((Date.now() - questionStartTime) / 1000);
        questionTimes.push(elapsed);
        questionStartTime = null;
      }
    }

    function resetTimerDisplay() {
      const el = document.getElementById('timer-display');
      el.textContent = '00:00';
      el.classList.remove('ticking');
    }

    // ────────────────────────────────────────────────────
    //  MOUTH ANIMATION
    // ────────────────────────────────────────────────────
    function startMouthAnimation(analyser) {
      const dataArray = new Uint8Array(analyser.frequencyBinCount);
      const MAX_FRAMES = MOUTH_SPRITES.length - 1; // 14

      // Asimetrik smoothing — açılma hızlı, kapanma yavaş
      let smoothedRms = 0;
      const SMOOTH_UP = 0.12;       // 0.22 -> 0.12
      const SMOOTH_DOWN = 0.04;     // 0.06 -> 0.04

      // Float-level momentum ile easing
      let displayedLevel = 0;
      const EASE_UP = 0.08;         // 0.15 -> 0.08
      const EASE_DOWN = 0.05;       // 0.10 -> 0.05

      // Mikro titreme
      let jitterPhase = 0;
      const JITTER_AMP = 0.2;       // 0.6 -> 0.2

      // Min frame süresi — ~16fps max sprite değişimi
      let lastFrameTime = 0;
      const MIN_FRAME_MS = 30;      // 60 -> 30 (Daha sık kontrol)
      let lastFrameIdx = -1;

      let peakRms = 40;

      function tick(timestamp) {
        analyser.getByteFrequencyData(dataArray);
        const band = dataArray.slice(12, 163);
        const rawRms = Math.sqrt(band.reduce((s, v) => s + v * v, 0) / band.length);

        if (rawRms > peakRms) peakRms = rawRms;
        else peakRms = Math.max(peakRms * 0.998, 20);

        const normalizedRms = Math.min((rawRms / peakRms) * 100, 100);

        const factor = normalizedRms > smoothedRms ? SMOOTH_UP : SMOOTH_DOWN;
        smoothedRms += factor * (normalizedRms - smoothedRms);

        // sqrt ile alt seviyelere daha fazla hassasiyet
        const targetLevel = Math.sqrt(smoothedRms / 100) * MAX_FRAMES;

        const ease = targetLevel > displayedLevel ? EASE_UP : EASE_DOWN;
        displayedLevel += ease * (targetLevel - displayedLevel);

        // Mikro titreme — sadece ağız açıkken
        jitterPhase += 0.18;
        const jitter = displayedLevel > 1
          ? Math.sin(jitterPhase) * JITTER_AMP * (displayedLevel / MAX_FRAMES)
          : 0;

        const finalLevel = Math.max(0, Math.min(MAX_FRAMES, displayedLevel + jitter));
        const frameIdx = Math.round(finalLevel);

        if (timestamp - lastFrameTime >= MIN_FRAME_MS && frameIdx !== lastFrameIdx) {
          setMouthSprite(frameIdx);
          lastFrameTime = timestamp;
          lastFrameIdx = frameIdx;
        }

        mouthAnimFrame = requestAnimationFrame(tick);
      }
      requestAnimationFrame(tick);
    }

    function stopMouthAnimation() {
      if (mouthAnimFrame) { cancelAnimationFrame(mouthAnimFrame); mouthAnimFrame = null; }
      resetMouth();
    }

    // ────────────────────────────────────────────────────
    //  ZORLUK BADGE
    // ────────────────────────────────────────────────────
    function updateDiffBadge() {
      const val = document.getElementById('diff-select').value.toLowerCase();
      const labels = { easy: 'Kolay', medium: 'Orta', hard: 'Zor' };
      const wrap = document.getElementById('diff-badge-wrap');
      wrap.innerHTML = val
        ? `<span class="diff-badge ${val}">${labels[val] || val}</span>`
        : '';
    }

    // ────────────────────────────────────────────────────
    //  GEÇMİŞ (localStorage)
    // ────────────────────────────────────────────────────
    function loadHistory() {
      try {
        const data = JSON.parse(localStorage.getItem('mulakat_history') || '[]');
        if (!data.length) return;
        const sec = document.getElementById('history-section');
        const list = document.getElementById('history-list');
        sec.style.display = 'block';
        list.innerHTML = data.slice(-5).reverse().map(h => `
          <div class="history-item">
            <div>
              <div class="hi-role">${h.role} <span class="diff-badge ${h.difficulty}" style="font-size:10px">${h.difficulty}</span></div>
              <div class="hi-date">${h.date}</div>
            </div>
            <div class="hi-score">${h.grade} · ${h.score}/10</div>
          </div>
        `).join('');
        
        // Stats
        document.getElementById('stats-card').style.display = 'block';
        document.getElementById('stat-total').textContent = data.length;
        const sum = data.reduce((a, b) => a + (parseFloat(b.score)||0), 0);
        document.getElementById('stat-avg').textContent = (sum / data.length).toFixed(1) + '/10';
        const max = Math.max(...data.map(d => parseFloat(d.score)||0));
        document.getElementById('stat-high').textContent = max + '/10';
      } catch (_) { }
    }
    
    function setQCount(val, el) {
      document.getElementById('q-count').value = val;
      document.querySelectorAll('.q-preset').forEach(p => p.classList.remove('active'));
      el.classList.add('active');
    }
    document.getElementById('q-count').addEventListener('input', (e) => {
      const v = e.target.value;
      document.querySelectorAll('.q-preset').forEach(p => {
        p.classList.toggle('active', p.textContent === v);
      });
    });

    function saveHistory(report, role, difficulty) {
      try {
        const data = JSON.parse(localStorage.getItem('mulakat_history') || '[]');
        data.push({
          role, difficulty,
          grade: report.grade,
          score: report.average_score,
          date: new Date().toLocaleDateString('tr-TR', { day: '2-digit', month: 'short', year: 'numeric' })
        });
        localStorage.setItem('mulakat_history', JSON.stringify(data.slice(-20)));
      } catch (_) { }
    }

    // ────────────────────────────────────────────────────
    //  STEP INDICATOR
    // ────────────────────────────────────────────────────
    function initStepIndicator(total) {
      const container = document.getElementById('step-indicator');
      // Remove old dots
      container.querySelectorAll('.step-dot').forEach(d => d.remove());
      for (let i = 0; i < total; i++) {
        const dot = document.createElement('div');
        dot.className = 'step-dot' + (i === 0 ? ' current' : '');
        dot.id = `step-${i}`;
        container.insertBefore(dot, document.getElementById('step-label'));
      }
      document.getElementById('step-label').textContent = `0 / ${total}`;
    }

    function updateStepIndicator(answered, total) {
      for (let i = 0; i < total; i++) {
        const dot = document.getElementById(`step-${i}`);
        if (!dot) continue;
        dot.className = 'step-dot';
        if (i < answered) dot.classList.add('answered');
        else if (i === answered) dot.classList.add('current');
      }
      document.getElementById('step-label').textContent = `${answered} / ${total}`;
    }

    // ────────────────────────────────────────────────────
    //  COUNTDOWN
    // ────────────────────────────────────────────────────
    function runCountdown(tips) {
      return new Promise(resolve => {
        const overlay = document.getElementById('countdown-overlay');
        const numEl = document.getElementById('countdown-number');
        const tipEl = document.getElementById('countdown-tip');
        if (tips) tipEl.innerHTML = tips;
        overlay.classList.add('active');
        let count = 3;

        const tick = () => {
          numEl.style.animation = 'none';
          numEl.offsetHeight; // reflow
          numEl.style.animation = 'countPulse 1s ease-in-out';
          numEl.textContent = count;
          if (count === 0) {
            setTimeout(() => {
              overlay.classList.remove('active');
              resolve();
            }, 800);
            return;
          }
          count--;
          setTimeout(tick, 1000);
        };
        tick();
      });
    }

    // ────────────────────────────────────────────────────
    //  ROLLER YÜKLE
    // ────────────────────────────────────────────────────
    async function loadRoles() {
      try {
        const res = await fetch('/api/roles');
        const data = await res.json();
        const diffLabels = { easy: 'Kolay', medium: 'Orta', hard: 'Zor' };
        document.getElementById('role-select').innerHTML =
          data.roles.map(r => `<option>${r}</option>`).join('');
        document.getElementById('diff-select').innerHTML =
          data.difficulties.map(d => `<option value="${d}">${diffLabels[d] || d}</option>`).join('');
        updateDiffBadge();
      } catch (e) { console.error('Roller yüklenemedi:', e); }
    }

    // ────────────────────────────────────────────────────
    //  POLLING
    // ────────────────────────────────────────────────────
    async function pollUntilDone(url, intervalMs = 2000, timeoutMs = 180000) {
      const start = Date.now();
      while (Date.now() - start < timeoutMs) {
        await new Promise(r => setTimeout(r, intervalMs));
        const res = await fetch(url);
        const job = await res.json();
        if (job.status === 'done') return job.data;
        if (job.status === 'error') throw new Error(job.error || 'Backend hatası');
      }
      throw new Error('Zaman aşımı (3 dakika)');
    }

    // ────────────────────────────────────────────────────
    //  MÜLAKATı BAŞLAT
    // ────────────────────────────────────────────────────
    let interviewRole = '';
    let interviewDiff = '';

    async function startInterview() {
      event.preventDefault();
      interviewRole = document.getElementById('role-select').value;
      interviewDiff = document.getElementById('diff-select').value;
      const count = parseInt(document.getElementById('q-count').value) || 5;

      document.getElementById('start-btn').disabled = true;

      const diffTips = {
        easy: '💡 <strong>Kolay seviye:</strong> Temel kavramları net açıkla.',
        medium: '💡 <strong>Orta seviye:</strong> Örneklerle destekle, derinlemesine anlat.',
        hard: '💡 <strong>Zor seviye:</strong> Edge case\'leri ve trade-off\'ları unutma!',
      };
      await runCountdown(diffTips[interviewDiff] || diffTips.easy);

      setStatus('Başlatılıyor...');

      try {
        const res = await fetch('/api/start', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ role: interviewRole, difficulty: interviewDiff, question_count: count })
        });
        if (!res.ok) { const err = await res.json(); throw new Error(err.detail || 'Başlatma hatası'); }
        const init = await res.json();

        sessionId = init.session_id;
        totalQuestions = init.total_questions;
        answeredCount = 0;
        questionTimes = [];

        document.querySelector('.setup-scroll-wrap').style.display = 'none';
        document.getElementById('interview-screen').style.display = 'flex';

        initStepIndicator(totalQuestions);
        updateProgress();

        document.getElementById('live-badge').style.display = 'flex';
        setStatus('Aylin hazırlanıyor... 🎬');
        const data = await pollUntilDone(`/api/status/${sessionId}`);
        addMessage('aylin', data.text);
        startTimer();
        await playAudio(data.video_url);

      } catch (e) {
        console.error('startInterview HATA:', e);
        setStatus('Hata: ' + e.message);
        document.getElementById('start-btn').disabled = false;
      }
    }

    // ────────────────────────────────────────────────────
    //  CEVAP GÖNDER
    // ────────────────────────────────────────────────────
    async function sendText() {
      if (isBusy) return;
      const inp = document.getElementById('text-input');
      const text = inp.value.trim();
      if (!text) return;
      inp.value = '';

      stopTimer();
      addMessage('user', text);
      isBusy = true;
      setStatus('Aylin düşünüyor... 🤔');

      try {
        const res = await fetch('/api/message', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ session_id: sessionId, message: text, use_avatar: true })
        });
        if (!res.ok) throw new Error('Mesaj gönderilemedi');
        const { job_key } = await res.json();

        setStatus('Aylin hazırlanıyor... 🎬');
        const data = await pollUntilDone(`/api/job/${job_key}`);

        if (data.type === 'report') {
          saveHistory(data.report, interviewRole, interviewDiff);
          showReport(data.report);
        } else {
          answeredCount++;
          updateProgress();
          addMessage('aylin', data.text);
          startTimer();
          await playAudio(data.video_url);
          setStatus('Sizin sıranız...');
        }
      } catch (e) {
        console.error('sendText HATA:', e);
        setStatus('Hata: ' + e.message);
      } finally {
        isBusy = false;
      }
    }

    // ────────────────────────────────────────────────────
    //  SESİ OYNAT
    // ────────────────────────────────────────────────────
    function playAudio(url) {
      return new Promise(async resolve => {
        if (!url) { resolve(); return; }
        setSpeaking(true);
        setStatus('Aylin konuşuyor...');
        const isVideo = url.endsWith('.mp4');

        if (isVideo) {
          let videoEl = document.getElementById('aylin-video');
          if (!videoEl) {
            videoEl = document.createElement('video');
            videoEl.id = 'aylin-video';
            videoEl.style.cssText = 'position:absolute;top:0;left:0;width:100%;height:100%;object-fit:cover;border-radius:16px;z-index:2;';
            document.getElementById('aylin-wrap').appendChild(videoEl);
          }
          videoEl.src = url;
          videoEl.style.display = 'block';
          videoEl.onended = () => { videoEl.style.display = 'none'; setSpeaking(false); stopMouthAnimation(); setStatus('Sizin sıranız...'); resolve(); };
          videoEl.onerror = () => { setSpeaking(false); stopMouthAnimation(); resolve(); };
          try { await videoEl.play(); } catch (e) { setSpeaking(false); stopMouthAnimation(); resolve(); }

        } else {
          try {
            if (mouthAudioCtx) { try { mouthAudioCtx.close(); } catch (_) { } }
            stopMouthAnimation();
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            mouthAudioCtx = ctx;
            const resp = await fetch(url);
            const buffer = await resp.arrayBuffer();
            const decoded = await ctx.decodeAudioData(buffer);
            const source = ctx.createBufferSource();
            const analyser = ctx.createAnalyser();
            analyser.fftSize = 2048;
            analyser.smoothingTimeConstant = 0.0;
            source.buffer = decoded;
            source.connect(analyser);
            analyser.connect(ctx.destination);
            startMouthAnimation(analyser);
            source.onended = () => { stopMouthAnimation(); setSpeaking(false); setStatus('Sizin sıranız...'); ctx.close(); resolve(); };
            source.start(0);
          } catch (e) {
            stopMouthAnimation();
            const audio = document.getElementById('aylin-audio');
            audio.src = url;
            let fakeFrame = 0;
            // Doğal konuşma eğrisi — açıl, titre, kapat
            const fakePattern = [0, 2, 5, 8, 11, 13, 14, 13, 10, 7, 11, 13, 9, 6, 3, 1, 0, 1, 4, 7, 10, 12, 14, 12, 9, 6, 2, 0];
            const fakeTimer = setInterval(() => {
              fakeFrame = (fakeFrame + 1) % fakePattern.length;
              setMouthSprite(fakePattern[fakeFrame]);
            }, 100);
            audio.onended = () => { clearInterval(fakeTimer); stopMouthAnimation(); setSpeaking(false); setStatus('Sizin sıranız...'); resolve(); };
            audio.onerror = () => { clearInterval(fakeTimer); stopMouthAnimation(); setSpeaking(false); resolve(); };
            audio.play().catch(() => { clearInterval(fakeTimer); stopMouthAnimation(); setSpeaking(false); resolve(); });
          }
        }
      });
    }

    // ────────────────────────────────────────────────────
    //  MİKROFON
    // ────────────────────────────────────────────────────
    async function toggleRecording() {
      if (isBusy) return;
      const btn = document.getElementById('mic-btn');
      const micWave = document.getElementById('mic-wave');

      if (!recording) {
        try {
          const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
          chunks = [];
          recorder = new MediaRecorder(stream);
          recorder.ondataavailable = e => { if (e.data?.size) chunks.push(e.data); };
          recorder.onstop = async () => {
            recording = false;
            btn.textContent = '🎤';
            btn.classList.remove('recording');
            micWave.classList.remove('active');
            stream.getTracks().forEach(t => t.stop());
            setStatus('Ses tanınıyor...');
            const blob = new Blob(chunks, { type: 'audio/webm' });
            const formData = new FormData();
            formData.append('file', blob, 'speech.webm');
            try {
              const res = await fetch('/api/transcribe', { method: 'POST', body: formData });
              const data = await res.json();
              if (!res.ok) throw new Error(data.detail || 'Transcribe başarısız');
              const inp = document.getElementById('text-input');
              inp.value = (inp.value + ' ' + (data.text || '')).trim();
              setStatus('Ses tanındı. Gönder butonuna basın.');
            } catch (err) { setStatus('Ses çözümlenemedi: ' + err.message); }
          };
          recorder.start();
          recording = true;
          btn.textContent = '⏹';
          btn.classList.add('recording');
          micWave.classList.add('active');
          setStatus('🔴 Dinleniyor...');
        } catch { setStatus('Mikrofon erişimi reddedildi.'); }
      } else {
        recorder.stop();
      }
    }

    // ────────────────────────────────────────────────────
    //  YARDIMCILAR
    // ────────────────────────────────────────────────────
    function setSpeaking(active) {
      document.getElementById('aylin-wrap').classList.toggle('speaking', active);
      document.querySelectorAll('.wave-bar').forEach(b => b.classList.toggle('speaking', active));
    }

    function setStatus(msg) {
      document.getElementById('status-text').textContent = msg;
    }

    function updateProgress() {
      const pct = totalQuestions > 0 ? (answeredCount / totalQuestions) * 100 : 0;
      document.getElementById('progress-bar').style.width = pct + '%';
      updateStepIndicator(answeredCount, totalQuestions);
    }

    function addMessage(sender, text) {
      const box = document.getElementById('chat-box');
      const div = document.createElement('div');
      div.className = `msg ${sender}`;
      div.innerHTML = `<div class="sender">${sender === 'aylin' ? 'Aylin' : 'Sen'}</div>${escHtml(text)}`;
      box.appendChild(div);
      box.scrollTop = box.scrollHeight;
    }

    function escHtml(str) {
      return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    }

    // ────────────────────────────────────────────────────
    //  RAPOR
    // ────────────────────────────────────────────────────
    function showReport(report) {
      document.getElementById('interview-screen').style.display = 'none';
      resetTimerDisplay();
      const sec = document.getElementById('report-section');
      sec.style.display = 'block';

      const gradeColors = { A: '#10b981', B: '#3b82f6', C: '#f59e0b', D: '#f97316', F: '#ef4444' };
      const gradeBg = { A: '#052e1a', B: '#0c1f3e', C: '#2d1b00', D: '#2d1200', F: '#2d0a0a' };
      const color = gradeColors[report.grade] || '#a78bfa';
      const bg = gradeBg[report.grade] || '#1a1d27';

      const scores = (report.evaluations || []).map(e => parseInt(e.score) || 0);
      const avgTime = questionTimes.length
        ? Math.round(questionTimes.reduce((a, b) => a + b, 0) / questionTimes.length)
        : 0;
      const fastestTime = questionTimes.length ? Math.min(...questionTimes) : 0;

      // Bar chart
      const chartHtml = scores.map((s, i) => {
        const pct = (s / 10) * 100;
        const barColor = s >= 7 ? '#10b981' : s >= 5 ? '#f59e0b' : '#ef4444';
        return `
          <div class="chart-row">
            <div class="chart-label">S${i + 1}</div>
            <div class="chart-bar-wrap">
              <div class="chart-bar" data-pct="${pct}" style="background:${barColor};"></div>
            </div>
            <div class="chart-score" style="color:${barColor}">${s}/10</div>
          </div>
        `;
      }).join('');

      // Eval cards
      const evHtml = (report.evaluations || []).map((e, i) => {
        const sc = parseInt(e.score) || 0;
        const pillColor = sc >= 7 ? '#10b981' : sc >= 5 ? '#f59e0b' : '#ef4444';
        const t = questionTimes[i];
        const timeStr = t ? `⏱ ${Math.floor(t / 60)}:${String(t % 60).padStart(2, '0')}` : '';
        return `
          <div class="eval-card">
            <div class="q-text">❓ ${escHtml(e.question)}</div>
            <div class="score-row">
              <span class="score-pill" style="background:${pillColor}">${e.score}/10</span>
              <span class="eval-feedback">${escHtml(e.feedback)}</span>
            </div>
            ${e.expected_answer ? `
              <div class="expected-answer">
                <strong>✅ Beklenen Cevap</strong>
                ${escHtml(e.expected_answer)}
              </div>` : ''}
            <div class="tag-list">
              ${(e.strong_points || []).map(p => `<span class="tag strong">✓ ${escHtml(p)}</span>`).join('')}
              ${(e.missed_points || []).map(p => `<span class="tag missed">✗ ${escHtml(p)}</span>`).join('')}
            </div>
            ${timeStr ? `<div class="msg-timer">${timeStr}</div>` : ''}
          </div>
        `;
      }).join('');

      const gradeLabels = { A: 'Mükemmel', B: 'İyi', C: 'Orta', D: 'Geliştirilmeli', F: 'Yetersiz' };

      sec.innerHTML = `
        <div class="report-card">
          <div class="report-top" style="justify-content: space-between;">
            <div style="display:flex; align-items:center; gap:24px;">
              <div class="grade-circle" style="background:${bg};color:${color};box-shadow: 0 0 0 4px ${bg.replace(')', ', 0.3)')}">${report.grade}</div>
              <div class="report-meta">
                <h2>${gradeLabels[report.grade] || 'Tamamlandı'}</h2>
                <p>Ortalama Puan: <strong style="color:${color}">${report.average_score} / 10</strong></p>
                <div style="margin-top:8px; display:flex; align-items:center; gap:8px;">
                  <span style="font-size:14px;">${interviewRole}</span>
                  <span style="color:var(--text3)">·</span>
                  <span class="diff-badge ${interviewDiff}">${interviewDiff}</span>
                </div>
              </div>
            </div>
            
            <div class="report-actions" style="margin-top:0;">
              <button class="btn-secondary" onclick="downloadPDF()">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>
                PDF İndir
              </button>
              <button class="btn-primary" onclick="location.reload()">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/></svg>
                Yeni Mülakat
              </button>
            </div>
          </div>

          <div class="report-stats">
            <div class="stat-box">
              <div class="stat-label">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>
                Ortalama Puan
              </div>
              <div class="stat-val" style="color:var(--accent2)">${report.average_score}</div>
            </div>
            <div class="stat-box">
              <div class="stat-label">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M7 20l4-16m2 16l4-16M6 9h14M4 15h14"/></svg>
                Soru Sayısı
              </div>
              <div class="stat-val" style="color:var(--text)">${scores.length}</div>
            </div>
            <div class="stat-box">
              <div class="stat-label">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>
                Ort. Süre
              </div>
              <div class="stat-val" style="color:var(--green)">${Math.floor(avgTime / 60)}:${String(avgTime % 60).padStart(2, '0')}</div>
            </div>
            <div class="stat-box">
              <div class="stat-label">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/></svg>
                En Hızlı
              </div>
              <div class="stat-val" style="color:var(--green)">${Math.floor(fastestTime / 60)}:${String(fastestTime % 60).padStart(2, '0')}</div>
            </div>
          </div>

          <div class="score-chart">
            <div class="chart-title">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 20V10M12 20V4M6 20v-6"/></svg>
              Soru Bazlı Performans
            </div>
            ${chartHtml}
          </div>

          ${evHtml}

        </div>
      `;

      // Bar animasyonları
      setTimeout(() => {
        document.querySelectorAll('.chart-bar').forEach(bar => {
          bar.style.width = bar.dataset.pct + '%';
        });
      }, 100);
    }

    function downloadPDF() {
      if (sessionId) {
        window.open('/api/report/' + sessionId + '/pdf', '_blank');
      }
    }

    // ────────────────────────────────────────────────────
    //  BAŞLAT
    // ────────────────────────────────────────────────────
    document.getElementById('diff-select').addEventListener('change', updateDiffBadge);
    initDoubleBuffer();
    loadRoles();
    loadHistory();