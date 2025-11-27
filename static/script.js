// Обработка формы генерации ответа

document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('generateForm');
    const generateBtn = document.getElementById('generateBtn');
    const btnText = document.getElementById('btnText');
    const btnLoader = document.getElementById('btnLoader');
    const resultContainer = document.getElementById('resultContainer');
    const resultText = document.getElementById('resultText');
    const resultMeta = document.getElementById('resultMeta');
    const errorContainer = document.getElementById('errorContainer');
    const errorMessage = document.getElementById('errorMessage');
    const copyBtn = document.getElementById('copyBtn');

    // Обработка отправки формы
    form.addEventListener('submit', async function(e) {
        e.preventDefault();
        
        // Скрыть предыдущие результаты и ошибки
        resultContainer.style.display = 'none';
        errorContainer.style.display = 'none';

        // Получить данные формы
        const formData = {
            incoming_letter: document.getElementById('incomingLetter').value.trim(),
            letter_type: document.getElementById('letterType').value,
            tone: document.getElementById('tone').value,
            urgency: document.getElementById('urgency').value
        };

        // Валидация
        if (!formData.incoming_letter || formData.incoming_letter.length < 10) {
            showError('Пожалуйста, введите текст входящего письма (минимум 10 символов)');
            return;
        }

        if (!formData.letter_type) {
            showError('Пожалуйста, выберите тип ответа');
            return;
        }

        // Показать индикатор загрузки
        setLoading(true);

        try {
            // Отправить запрос
            const response = await fetch('/api/generate', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(formData)
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.detail || 'Ошибка генерации ответа');
            }

            // Показать результат
            showResult(data.generated_response, data.processing_time);

        } catch (error) {
            console.error('Ошибка:', error);
            showError(error.message || 'Произошла ошибка при генерации ответа. Проверьте доступность модели Hugging Face.');
        } finally {
            setLoading(false);
        }
    });

    // Копирование результата
    copyBtn.addEventListener('click', function() {
        const text = resultText.textContent;
        navigator.clipboard.writeText(text).then(function() {
            const originalText = copyBtn.textContent;
            copyBtn.textContent = '✓ Скопировано';
            copyBtn.style.background = '#4caf50';
            copyBtn.style.color = 'white';
            
            setTimeout(function() {
                copyBtn.textContent = originalText;
                copyBtn.style.background = '';
                copyBtn.style.color = '';
            }, 2000);
        }).catch(function(err) {
            console.error('Ошибка копирования:', err);
            alert('Не удалось скопировать текст');
        });
    });

    function setLoading(loading) {
        generateBtn.disabled = loading;
        if (loading) {
            btnText.style.display = 'none';
            btnLoader.style.display = 'block';
        } else {
            btnText.style.display = 'inline';
            btnLoader.style.display = 'none';
        }
    }

    function showResult(text, processingTime) {
        resultText.textContent = text;
        resultMeta.textContent = `Время обработки: ${processingTime} сек.`;
        resultContainer.style.display = 'block';
        
        // Прокрутить к результату
        resultContainer.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }

    function showError(message) {
        errorMessage.textContent = message;
        errorContainer.style.display = 'flex';
        
        // Прокрутить к ошибке
        errorContainer.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
});


