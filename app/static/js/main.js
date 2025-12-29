/**
 * PetSocial Core Engine
 * Стійкий до збоїв, швидкий та інтерактивний
 */

const API_URL = window.location.origin;
let isDegradedMode = false;

// === 1. SMART FETCH ENGINE (Стійкість до збоїв) ===

async function smartFetch(url, options = {}) {
    const { retries = 3, backoff = 500, ...fetchOptions } = options;
    const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content');

    const headers = new Headers(fetchOptions.headers || {});
    if (csrfToken) headers.set('X-CSRFToken', csrfToken);
    if (!headers.has('Content-Type')) headers.set('Content-Type', 'application/json');

    for (let i = 0; i < retries; i++) {
        try {
            const response = await fetch(url, { ...fetchOptions, headers });

            if (response.status === 429) { // Rate limit
                const wait = (i + 1) * 2000;
                console.warn(`🐾 Забагато запитів. Лапки відпочивають ${wait}ms...`);
                await new Promise(r => setTimeout(r, wait));
                continue;
            }

            if (!response.ok) throw new Error(`HTTP Error: ${response.status}`);
            
            return await response.json();
        } catch (err) {
            if (i === retries - 1) {
                showToast('Помилка зв\'язку. Спробуйте пізніше.', 'danger');
                throw err;
            }
            const delay = backoff * Math.pow(2, i);
            await new Promise(r => setTimeout(r, delay));
        }
    }
}

// === 2. AI ТРАНСЛЯТОР (Логіка Завдання №3) ===

async function translatePetLanguage() {
    const inputField = document.getElementById('user-speech');
    const resultArea = document.getElementById('ai-thoughts');
    const btn = event.target;

    if (!inputField.value.trim()) {
        animateElement(inputField, 'shake');
        return;
    }

    // Візуальний фідбек
    btn.disabled = true;
    btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Розшифровую...';
    resultArea.style.opacity = '0.5';

    try {
        const data = await smartFetch('/ai-translator', {
            method: 'POST',
            body: JSON.stringify({ text: inputField.value })
        });

        // Плавна поява перекладу
        resultArea.style.opacity = '1';
        resultArea.innerHTML = `<span class="text-dark">"${data.translation}"</span>`;
        inputField.value = '';
        showToast('AI успішно розшифрував думки!', 'warning');
    } catch (err) {
        resultArea.innerText = "Мяу! Схоже, перекладач заснув.";
    } finally {
        btn.disabled = false;
        btn.innerHTML = 'Запитати у пухнастика';
    }
}

// === 3. ДИНАМІЧНІ ПОСТИ ТА ВЗАЄМОДІЯ ===

function handleLike(btn) {
    const postId = btn.getAttribute('data-post-id');
    const icon = btn.querySelector('i');
    
    // Візуальне перемикання класів
    if (icon.classList.contains('far')) {
        icon.classList.replace('far', 'fas');
        icon.style.color = '#e74c3c'; // Насичений червоний
        btn.classList.add('text-danger', 'fw-bold');
        animateElement(icon, 'heartBeat');
        showToast('Вам сподобався цей пост! ❤️', 'success');
        
        // Опційно: відправка на бекенд (якщо ви додали маршрут у routers.py)
        /*
        fetch(`/like/${postId}`, { method: 'POST', headers: {'X-CSRFToken': document.querySelector('input[name="csrf_token"]').value} });
        */
    } else {
        icon.classList.replace('fas', 'far');
        icon.style.color = '';
        btn.classList.remove('text-danger', 'fw-bold');
    }
}

// === 4. UI HELPER FUNCTIONS ===

function showToast(message, type = 'success') {
    const toastContainer = document.getElementById('flash-container') || createToastContainer();
    const id = Date.now();
    
    const toastHTML = `
        <div id="toast-${id}" class="alert alert-${type} shadow-lg border-0 rounded-pill animate-fade-in mb-2" style="pointer-events: auto;">
            <i class="fas fa-paw me-2"></i> ${message}
        </div>
    `;
    
    toastContainer.insertAdjacentHTML('beforeend', toastHTML);
    
    setTimeout(() => {
        const el = document.getElementById(`toast-${id}`);
        if (el) el.style.opacity = '0';
        setTimeout(() => el?.remove(), 500);
    }, 3000);
}

function createToastContainer() {
    const div = document.createElement('div');
    div.id = 'flash-container';
    div.style = "position: fixed; bottom: 20px; right: 20px; z-index: 9999; pointer-events: none;";
    document.body.appendChild(div);
    return div;
}

function animateElement(el, animationName) {
    el.style.animation = 'none';
    el.offsetHeight; // trigger reflow
    if (animationName === 'shake') {
        el.style.animation = 'shake 0.5s ease-in-out';
    } else if (animationName === 'heartBeat') {
        el.style.animation = 'heartBeat 0.8s ease-in-out';
    }
}

// === 5. ІНІЦІАЛІЗАЦІЯ ПРИ ЗАВАНТАЖЕННІ ===

document.addEventListener('DOMContentLoaded', () => {
    console.log("🐾 PetSocial JS Engine Active");

    // Плавний скрол для навігації
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            document.querySelector(this.getAttribute('href')).scrollIntoView({
                behavior: 'smooth'
            });
        });
    });

    // Авто-ініціалізація тултипів Bootstrap
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'))
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl)
    });
});

// Додай це в кінець файлу main.js
function toggleReplyForm(commentId) {
    const form = document.getElementById(`reply-form-${commentId}`);
    if (form.classList.contains('d-none')) {
        // Закриваємо всі інші відкриті форми відповідей перед відкриттям нової
        document.querySelectorAll('[id^="reply-form-"]').forEach(el => el.classList.add('d-none'));
        form.classList.remove('d-none');
        form.querySelector('input').focus();
    } else {
        form.classList.add('d-none');
    }
}

function toggleReplyForm(commentId) {
    // Спочатку сховаємо всі відкриті форми відповідей, щоб не було хаосу
    // (опціонально, якщо хочеш щоб була відкрита тільки одна)
    
    const form = document.getElementById('reply-form-' + commentId);
    if (form) {
        form.classList.toggle('d-none');
        // Фокусуємося на полі вводу
        if (!form.classList.contains('d-none')) {
            form.querySelector('input').focus();
        }
    }
}