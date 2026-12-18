(() => {
    'use strict';

    const themeToggle = document.getElementById('themeToggle');
    const bgDiv = document.getElementById('bg');
    const chatBody = document.getElementById('chatBody');
    const audioForm = document.getElementById('audioForm');
    const promptInput = document.getElementById('prompt');
    const sendButton = document.getElementById('sendButton');
    const recordButton = document.getElementById('recordButton');

    const modeButtons = document.querySelectorAll('.mode-btn');
    const voiceOptions = document.getElementById('voiceOptions');
    const voiceDescriptionInput = document.getElementById('voiceDescription');
    const guidanceScaleInput = document.getElementById('guidanceScale');
    const loudnessInput = document.getElementById('loudness');
    const qualityInput = document.getElementById('quality');
    const guidanceValue = document.getElementById('guidanceValue');
    const loudnessValue = document.getElementById('loudnessValue');
    const qualityValue = document.getElementById('qualityValue');

    const outputsToggle = document.getElementById('outputsToggle');
    const outputsDrawer = document.getElementById('outputsDrawer');
    const outputsList = document.getElementById('outputsList');

    let currentMode = 'sound';
    let isSubmitting = false;

    // Theme management
    function setTheme(isDark) {
        document.documentElement.setAttribute('data-theme', isDark ? 'dark' : 'light');
        themeToggle.textContent = isDark ? '☀️' : '🌓';
        localStorage.setItem('hearme-theme', isDark ? 'dark' : 'light');
    }

    function initTheme() {
        const saved = localStorage.getItem('hearme-theme');
        if (saved === 'dark' || saved === null && window.matchMedia('(prefers-color-scheme: dark)').matches) {
            setTheme(true);
        } else {
            setTheme(false);
        }

        themeToggle.addEventListener('click', () => {
            const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
            setTheme(!isDark);
        });
    }

    // Background image cycling
    function initBackground() {
        let images = [];
        try {
            images = JSON.parse(bgDiv.dataset.images || '[]');
        } catch {
            images = [];
        }
        if (!images.length) return;

        let bgIndex = 0;
        const applyBackground = () => {
            bgDiv.style.backgroundImage = `url('${encodeURI(images[bgIndex])}')`;
            bgIndex = (bgIndex + 1) % images.length;
        };
        applyBackground();
        setInterval(applyBackground, 5000);
    }

    // Chat bubbles (safe DOM creation, no XSS)
    function appendBubble(text, sender, options = {}) {
        const bubble = document.createElement('div');
        bubble.className = `bubble ${sender}${options.isError ? ' error' : ''}`;

        const messageText = document.createElement('div');
        messageText.textContent = text;
        bubble.appendChild(messageText);

        if (options.audioUrl) {
            const audio = document.createElement('audio');
            audio.controls = true;
            audio.preload = 'metadata';
            const source = document.createElement('source');
            source.src = options.audioUrl;
            source.type = 'audio/mpeg';
            audio.appendChild(source);
            bubble.appendChild(audio);

            const actions = document.createElement('div');
            actions.className = 'audio-actions';
            const link = document.createElement('a');
            link.className = 'download-link';
            link.href = options.audioUrl;
            link.download = options.filename || 'output.mp3';
            link.textContent = '⬇ Download MP3';
            actions.appendChild(link);
            bubble.appendChild(actions);
        }

        chatBody.appendChild(bubble);
        chatBody.scrollTop = chatBody.scrollHeight;
        return bubble;
    }

    // Mode switching
    function initModeSwitch() {
        modeButtons.forEach((button) => {
            button.addEventListener('click', () => {
                modeButtons.forEach((btn) => btn.classList.remove('active'));
                button.classList.add('active');
                currentMode = button.dataset.mode;
                voiceOptions.classList.toggle('active', currentMode === 'voice');
                promptInput.placeholder =
                    currentMode === 'voice'
                        ? 'Enter the text you want the voice to speak...'
                        : 'Describe the sound effect to generate...';
            });
        });

        const bindSlider = (input, output) => {
            const update = () => {
                output.textContent = input.value;
            };
            input.addEventListener('input', update);
            update();
        };

        bindSlider(guidanceScaleInput, guidanceValue);
        bindSlider(loudnessInput, loudnessValue);
        bindSlider(qualityInput, qualityValue);
    }

    // Saved outputs drawer
    async function loadOutputs() {
        outputsList.textContent = 'Loading saved outputs...';
        try {
            const response = await fetch('/api/outputs');
            const data = await response.json();
            if (!response.ok) {
                throw new Error(data.error || 'Failed to load outputs.');
            }

            outputsList.textContent = '';
            if (!data.outputs || !data.outputs.length) {
                outputsList.textContent = 'No saved audio files yet.';
                return;
            }

            data.outputs.forEach((item) => {
                const row = document.createElement('div');
                row.className = 'output-item';

                const name = document.createElement('span');
                name.className = 'output-name';
                name.textContent = item.filename;
                name.title = item.filename;

                const audio = document.createElement('audio');
                audio.controls = true;
                audio.preload = 'none';
                audio.src = item.audio_url;

                const link = document.createElement('a');
                link.className = 'download-link';
                link.style.background = 'var(--primary)';
                link.href = item.audio_url;
                link.download = item.filename;
                link.textContent = '⬇';
                link.title = `Download ${item.filename}`;

                row.append(name, audio, link);
                outputsList.appendChild(row);
            });
        } catch (error) {
            outputsList.textContent = error.message;
        }
    }

    function initOutputsDrawer() {
        outputsToggle.addEventListener('click', () => {
            const isOpen = outputsDrawer.classList.toggle('active');
            outputsToggle.classList.toggle('active', isOpen);
            if (isOpen) {
                loadOutputs();
            }
        });
    }

    // Form submission
    async function handleSubmit(event) {
        event.preventDefault();
        if (isSubmitting) return;

        const prompt = promptInput.value.trim();
        if (!prompt) return;

        appendBubble(prompt, 'user');
        promptInput.value = '';
        isSubmitting = true;
        sendButton.disabled = true;

        const loadingMessage =
            currentMode === 'sound' ? 'Generating sound effect...' : 'Creating voice preview...';
        const loadingBubble = appendBubble(loadingMessage, 'bot');

        try {
            const endpoint =
                currentMode === 'sound' ? '/api/sound-effects' : '/api/text-to-voice';
            const payload =
                currentMode === 'sound'
                    ? { prompt }
                    : {
                          text: prompt,
                          voice_description: voiceDescriptionInput.value.trim() || prompt,
                          guidance_scale: parseFloat(guidanceScaleInput.value),
                          loudness: parseFloat(loudnessInput.value),
                          quality: parseFloat(qualityInput.value),
                      };

            const response = await fetch(endpoint, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload),
            });

            const data = await response.json();
            loadingBubble.remove();

            if (!response.ok) {
                throw new Error(data.error || 'Request failed.');
            }

            const label =
                currentMode === 'sound'
                    ? `Here is your generated sound (${data.filename}):`
                    : `Here is your generated voice (${data.filename}):`;

            appendBubble(label, 'bot', {
                audioUrl: data.audio_url,
                filename: data.filename,
            });

            if (outputsDrawer.classList.contains('active')) {
                loadOutputs();
            }
        } catch (error) {
            loadingBubble.remove();
            appendBubble(`Error: ${error.message}`, 'bot', { isError: true });
        } finally {
            isSubmitting = false;
            sendButton.disabled = false;
            promptInput.focus();
        }
    }

    // Browser speech recognition (with continuous transcript fix)
    function initSpeechRecognition() {
        const SpeechRecognition =
            window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SpeechRecognition) {
            recordButton.title = 'Speech recognition is not supported in this browser';
            recordButton.addEventListener('click', () => {
                appendBubble(
                    'Speech recognition is not supported in this browser. Please type your prompt.',
                    'bot',
                    { isError: true }
                );
            });
            return;
        }

        let recognition = null;
        let isListening = false;
        let finalizedText = '';

        const setup = () => {
            recognition = new SpeechRecognition();
            recognition.continuous = true;
            recognition.interimResults = true;
            recognition.lang = 'en-US';

            recognition.onstart = () => {
                isListening = true;
                finalizedText = promptInput.value ? `${promptInput.value.trim()} ` : '';
                recordButton.classList.add('recording');
                recordButton.innerHTML = '<span>⏺</span>';
                promptInput.placeholder = 'Listening...';
            };

            recognition.onend = () => {
                isListening = false;
                recordButton.classList.remove('recording');
                recordButton.innerHTML = '<span>🎤</span>';
                promptInput.placeholder =
                    currentMode === 'voice'
                        ? 'Enter the text you want the voice to speak...'
                        : 'Describe the sound effect to generate...';
            };

            recognition.onresult = (event) => {
                let interim = '';
                for (let i = event.resultIndex; i < event.results.length; i += 1) {
                    const transcript = event.results[i][0].transcript;
                    if (event.results[i].isFinal) {
                        finalizedText += `${transcript} `;
                    } else {
                        interim += transcript;
                    }
                }
                promptInput.value = `${finalizedText}${interim}`.trimStart();
            };

            recognition.onerror = (event) => {
                if (event.error === 'not-allowed') {
                    appendBubble(
                        'Microphone access denied. Please allow microphone permission.',
                        'bot',
                        { isError: true }
                    );
                }
            };
        };

        recordButton.addEventListener('click', () => {
            if (!recognition) setup();
            if (!isListening) {
                recognition.start();
            } else {
                recognition.stop();
            }
        });
    }

    document.addEventListener('DOMContentLoaded', () => {
        initTheme();
        initBackground();
        initModeSwitch();
        initOutputsDrawer();
        initSpeechRecognition();
        audioForm.addEventListener('submit', handleSubmit);
    });
})();
