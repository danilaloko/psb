# План внедрения RAG системы в проект

## Обзор

Добавление RAG (Retrieval-Augmented Generation) системы для использования корпоративных документов при генерации деловых писем. Система позволит загружать файлы с информацией о компании и автоматически использовать их как контекст для более точных и соответствующих корпоративным стандартам ответов.

---

## Текущее состояние проекта

- **Backend**: FastAPI приложение с Ollama для генерации текста
- **Frontend**: Простой HTML/CSS/JS интерфейс
- **Архитектура**: Монолитное приложение с разделением на модули
- **Хранение**: Нет постоянного хранилища данных
- **Документы**: Нет системы работы с документами

---

## Цели внедрения RAG

1. ✅ Загрузка файлов с информацией о компании (PDF, DOCX, TXT)
2. ✅ Автоматический поиск релевантных фрагментов документов по запросу
3. ✅ Использование найденных фрагментов как контекста для генерации ответов
4. ✅ Улучшение качества и соответствия корпоративным стандартам генерируемых писем

---

## Архитектура решения

```
┌─────────────────────────────────────────────────────────┐
│                    Frontend                             │
│  - Загрузка файлов через форму                         │
│  - Генерация с RAG контекстом                          │
│  - Отображение источников (опционально)                │
└──────────────────┬──────────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────────┐
│                 FastAPI Backend                         │
│  POST /api/documents/upload    # Загрузка файлов       │
│  POST /api/documents/index     # Индексация            │
│  GET  /api/rag/status          # Статус RAG             │
│  POST /api/generate            # Генерация с RAG        │
└──────────────────┬──────────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────────┐
│              RAG Pipeline                               │
│                                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │ Document     │  │ Embedding    │  │ Vector       │ │
│  │ Processor    │→ │ Generator    │→ │ Store        │ │
│  │ (PDF/DOCX)   │  │ (Ollama)     │  │ (ChromaDB)   │ │
│  └──────────────┘  └──────────────┘  └──────────────┘ │
│                                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │ Query        │  │ Similarity   │  │ Context      │ │
│  │ Embedding    │→ │ Search       │→ │ Builder      │ │
│  └──────────────┘  └──────────────┘  └──────────────┘ │
└──────────────────┬──────────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────────┐
│              Storage Layer                              │
│  - documents/          # Загруженные файлы             │
│  - data/chroma_db/     # Векторная БД                  │
└─────────────────────────────────────────────────────────┘
```

---

## Технологический стек

### Выбранные технологии

1. **Векторная БД**: **ChromaDB**
   - Легковесная, встроенная в Python
   - Не требует отдельного сервиса
   - Персистентное хранение
   - Хорошая производительность для средних объемов

2. **Эмбеддинги**: **Ollama Embeddings API**
   - Используем существующий Ollama сервис
   - Локальная обработка (без облачных API)
   - Модель: `nomic-embed-text` или `llama2` (если поддерживает)

3. **Обработка документов**:
   - **pypdf** - для PDF файлов
   - **python-docx** - для Word документов
   - **Встроенная обработка** - для TXT файлов

4. **Дополнительно**:
   - **python-multipart** - для загрузки файлов в FastAPI

---

## Структура проекта после внедрения

```
psb/
├── app/
│   ├── rag/                          # Новый модуль RAG
│   │   ├── __init__.py
│   │   ├── document_processor.py     # Обработка и разбиение документов
│   │   ├── embedding_generator.py    # Генерация эмбеддингов через Ollama
│   │   ├── vector_store.py           # Работа с ChromaDB
│   │   ├── retriever.py              # Поиск релевантных документов
│   │   └── context_builder.py        # Построение контекста для промпта
│   ├── main.py                       # Обновить: новые endpoints
│   ├── prompt_builder.py             # Обновить: поддержка контекста
│   ├── config.py                     # Обновить: настройки RAG
│   └── ... (существующие файлы)
├── documents/                        # Новый: хранилище документов
│   ├── .gitignore
│   └── README.md
├── data/                             # Новый: данные RAG
│   └── chroma_db/                    # Векторная БД
├── config/
│   ├── prompts.yaml                  # Обновить: добавить {context}
│   └── rag_settings.yaml             # Новый: настройки RAG
├── requirements.txt                  # Обновить: новые зависимости
└── ... (существующие файлы)
```

---

## Этап 1: Подготовка инфраструктуры

### 1.1 Обновление зависимостей

**Файл: `requirements.txt`**

Добавить:
```txt
# RAG компоненты
chromadb==0.4.22
pypdf==3.17.4
python-docx==1.1.0
python-multipart==0.0.6
```

### 1.2 Создание структуры директорий

```bash
mkdir -p app/rag
mkdir -p documents
mkdir -p data/chroma_db
touch documents/.gitignore
```

**Файл: `documents/.gitignore`**
```
*
!.gitignore
!README.md
```

### 1.3 Обновление конфигурации

**Файл: `app/config.py`**

Добавить настройки RAG:
```python
# RAG настройки
rag_enabled: bool = Field(default=True, description="Включить RAG")
rag_persist_directory: Path = Field(
    default=Path("./data/chroma_db"),
    description="Директория для хранения ChromaDB"
)
rag_documents_directory: Path = Field(
    default=Path("./documents"),
    description="Директория с документами"
)
rag_collection_name: str = Field(
    default="corporate_documents",
    description="Имя коллекции в ChromaDB"
)
rag_chunk_size: int = Field(
    default=800,
    ge=100,
    le=2000,
    description="Размер чанка для разбиения документов"
)
rag_chunk_overlap: int = Field(
    default=100,
    ge=0,
    le=500,
    description="Перекрытие между чанками"
)
rag_top_k: int = Field(
    default=5,
    ge=1,
    le=20,
    description="Количество релевантных документов для поиска"
)
rag_embedding_model: str = Field(
    default="nomic-embed-text",
    description="Модель для генерации эмбеддингов"
)
rag_context_max_length: int = Field(
    default=2000,
    ge=500,
    le=5000,
    description="Максимальная длина контекста"
)
```

---

## Этап 2: Реализация компонентов RAG

### 2.1 Document Processor

**Файл: `app/rag/document_processor.py`**

**Функциональность:**
- Загрузка документов разных форматов (PDF, DOCX, TXT)
- Извлечение текста
- Разбиение на чанки с перекрытием
- Извлечение метаданных

**Основные методы:**
```python
class DocumentProcessor:
    def load_document(self, file_path: Path) -> str
    def split_text(self, text: str) -> List[Dict[str, Any]]
    def process_file(self, file_path: Path) -> List[Dict[str, Any]]
    def extract_metadata(self, file_path: Path) -> Dict[str, Any]
```

**Параметры разбиения:**
- `chunk_size`: 800 символов (настраиваемо)
- `chunk_overlap`: 100 символов (для сохранения контекста)

### 2.2 Embedding Generator

**Файл: `app/rag/embedding_generator.py`**

**Функциональность:**
- Генерация эмбеддингов через Ollama API
- Батчинг для эффективности
- Обработка ошибок

**Основные методы:**
```python
class EmbeddingGenerator:
    def __init__(self, ollama_host: str, model: str)
    def generate(self, text: str) -> List[float]
    def generate_batch(self, texts: List[str]) -> List[List[float]]
```

**Интеграция с Ollama:**
- Использовать `/api/embeddings` endpoint
- Модель по умолчанию: `nomic-embed-text`
- Fallback на `llama2` если первая недоступна

### 2.3 Vector Store

**Файл: `app/rag/vector_store.py`**

**Функциональность:**
- Инициализация ChromaDB
- Сохранение эмбеддингов с метаданными
- Поиск по схожести
- Управление коллекциями

**Основные методы:**
```python
class VectorStore:
    def __init__(self, persist_directory: Path, collection_name: str)
    def add_documents(self, chunks: List[Dict], embeddings: List[List[float]])
    def search(self, query_embedding: List[float], top_k: int) -> List[Dict]
    def get_stats(self) -> Dict[str, Any]
    def clear(self) -> bool
```

**Структура метаданных:**
```python
{
    "source": "documents/policy.pdf",
    "chunk_index": 0,
    "file_name": "policy.pdf",
    "file_type": "pdf",
    "total_chunks": 15
}
```

### 2.4 Retriever

**Файл: `app/rag/retriever.py`**

**Функциональность:**
- Поиск релевантных документов по запросу
- Фильтрация результатов
- Ранжирование по релевантности

**Основные методы:**
```python
class Retriever:
    def __init__(self, vector_store: VectorStore, embedding_generator: EmbeddingGenerator)
    def retrieve(self, query: str, top_k: int = 5) -> List[Dict]
    def retrieve_for_letter_type(self, query: str, letter_type: str) -> List[Dict]
```

### 2.5 Context Builder

**Файл: `app/rag/context_builder.py`**

**Функциональность:**
- Построение контекста из найденных документов
- Форматирование для промпта
- Ограничение длины контекста
- Добавление ссылок на источники

**Основные методы:**
```python
class ContextBuilder:
    def __init__(self, max_length: int = 2000)
    def build_context(self, retrieved_chunks: List[Dict]) -> str
    def format_chunk(self, chunk: Dict) -> str
```

**Формат контекста:**
```
Релевантные корпоративные документы:

[Документ 1: policy.pdf, фрагмент 3]
Текст релевантного фрагмента...

[Документ 2: agreement.docx, фрагмент 7]
Текст релевантного фрагмента...

---
```

---

## Этап 3: Интеграция с существующей системой

### 3.1 Обновление PromptBuilder

**Файл: `app/prompt_builder.py`**

**Изменения:**
- Добавить параметр `context: Optional[str]` в `build_prompt()`
- Включить контекст в промпт, если он предоставлен

**Новый формат промпта:**
```
Ты - помощник для составления [тип письма] от банка.

{context}

Входящее письмо:
{incoming_letter}

Составь ответ на основе корпоративных документов и стандартов банка...
```

**Обновить шаблоны в `config/prompts.yaml`:**
```yaml
government:
  template: |
    Ты - помощник для составления официальных ответов от банка государственным органам.
    
    {context}Входящее письмо:
    {incoming_letter}
    
    Составь официальный ответ в корпоративном стиле банка на основе предоставленного корпоративного контекста...
```

### 3.2 Обновление main.py

**Новые endpoints:**

1. **Загрузка документов**
```python
@app.post("/api/documents/upload")
async def upload_document(file: UploadFile):
    """Загрузить и проиндексировать документ."""
```

2. **Индексация директории**
```python
@app.post("/api/documents/index")
async def index_documents():
    """Проиндексировать все документы в директории."""
```

3. **Статус RAG**
```python
@app.get("/api/rag/status")
async def rag_status():
    """Получить статус RAG системы."""
```

4. **Очистка индекса**
```python
@app.delete("/api/rag/clear")
async def clear_rag():
    """Очистить векторную базу данных."""
```

5. **Обновление Generate endpoint**
```python
@app.post("/api/generate")
async def generate(request: GenerateRequest):
    # Добавить параметр use_rag: bool = True
    # Получить контекст из RAG, если включено
    # Передать контекст в prompt_builder
```

**Обновление модели GenerateRequest:**
```python
class GenerateRequest(BaseModel):
    incoming_letter: str
    letter_type: str
    tone: str = "neutral"
    urgency: str = "normal"
    use_rag: bool = Field(default=True, description="Использовать RAG")
```

### 3.3 Инициализация RAG компонентов

**В `app/main.py` при startup:**
```python
rag_service = None

@app.on_event("startup")
async def startup_event():
    global rag_service
    
    # ... существующий код ...
    
    # Инициализация RAG
    if settings.rag_enabled:
        try:
            from app.rag.rag_service import RAGService
            rag_service = RAGService()
            logger.info("RAG система инициализирована")
        except Exception as e:
            logger.error(f"Ошибка инициализации RAG: {e}")
            rag_service = None
```

---

## Этап 4: Frontend обновления

### 4.1 Обновление HTML формы

**Файл: `static/index.html`**

**Добавить:**
- Секцию загрузки файлов
- Чекбокс "Использовать RAG" (по умолчанию включен)
- Индикатор статуса RAG
- Отображение источников в ответе (опционально)

### 4.2 Обновление JavaScript

**Файл: `static/script.js`**

**Добавить:**
- Функцию загрузки файлов
- Параметр `use_rag` в запросе генерации
- Отображение статуса RAG
- Обработку ошибок RAG

### 4.3 Обновление стилей

**Файл: `static/style.css`**

**Добавить стили для:**
- Формы загрузки файлов
- Индикатора статуса RAG
- Отображения источников

---

## Этап 5: Docker и инфраструктура

### 5.1 Обновление Dockerfile

**Добавить:**
- Создание директорий для документов и данных
- Настройка прав доступа

### 5.2 Обновление docker-compose.yml

**Добавить volumes:**
```yaml
volumes:
  - ./documents:/app/documents
  - rag-data:/app/data/chroma_db

volumes:
  ollama-data:
  rag-data:
```

**Добавить переменные окружения:**
```yaml
environment:
  - RAG_ENABLED=true
  - RAG_COLLECTION_NAME=corporate_documents
  - RAG_EMBEDDING_MODEL=nomic-embed-text
```

---

## Этап 6: Тестирование

### 6.1 Unit тесты

- DocumentProcessor (разбиение текста, извлечение метаданных)
- EmbeddingGenerator (генерация эмбеддингов)
- VectorStore (добавление, поиск)
- Retriever (поиск релевантных документов)
- ContextBuilder (форматирование контекста)

### 6.2 Интеграционные тесты

- Полный цикл RAG (загрузка → индексация → поиск → генерация)
- API endpoints
- Обработка различных форматов документов

### 6.3 Тестирование производительности

- Время индексации документа
- Время поиска релевантных документов
- Общее время генерации ответа с RAG

---

## План реализации по этапам

### Фаза 1: Базовая инфраструктура (1-2 дня)
- [ ] Установка зависимостей
- [ ] Создание структуры директорий
- [ ] Обновление конфигурации
- [ ] Базовая реализация DocumentProcessor
- [ ] Базовая реализация EmbeddingGenerator
- [ ] Базовая реализация VectorStore

### Фаза 2: RAG Pipeline (2-3 дня)
- [ ] Реализация Retriever
- [ ] Реализация ContextBuilder
- [ ] Создание RAGService для координации компонентов
- [ ] Интеграция с PromptBuilder
- [ ] Обновление main.py с новыми endpoints

### Фаза 3: Интеграция и тестирование (2-3 дня)
- [ ] Обновление Docker конфигурации
- [ ] Тестирование на реальных документах
- [ ] Исправление багов
- [ ] Оптимизация производительности
- [ ] Обработка edge cases

### Фаза 4: UI и документация (1-2 дня)
- [ ] Обновление frontend
- [ ] Написание документации
- [ ] Создание примеров документов
- [ ] Финальное тестирование

**Общее время: 6-10 дней**

---

## Риски и митигация

### Риск 1: Производительность Ollama Embeddings
**Митигация:**
- Использовать специализированную модель эмбеддингов (`nomic-embed-text`)
- Кэшировать эмбеддинги для одинаковых текстов
- Использовать батчинг для множественных запросов

### Риск 2: Размер векторной базы данных
**Митигация:**
- Ограничить размер чанков (800 символов)
- Регулярная очистка старых/неактуальных документов
- Мониторинг размера БД

### Риск 3: Качество поиска
**Митигация:**
- Настройка параметров поиска (top_k, минимальный score)
- Тестирование на реальных данных
- Возможность ручной настройки параметров

### Риск 4: Поддержка форматов документов
**Митигация:**
- Начать с простых форматов (TXT, PDF, DOCX)
- Обработка ошибок парсинга
- Fallback на текстовое представление при ошибках

---

## Метрики успеха

1. **Функциональность:**
   - ✅ RAG успешно находит релевантные документы
   - ✅ Генерируемые ответы соответствуют корпоративным стандартам
   - ✅ Система работает стабильно

2. **Производительность:**
   - Время генерации ответа с RAG < 60 секунд
   - Индексация документа < 30 секунд
   - Поиск релевантных документов < 2 секунд

3. **Качество:**
   - Релевантность найденных документов > 70%
   - Улучшение качества ответов (субъективная оценка)
   - Отсутствие критических ошибок

---

## Примеры использования

### Пример 1: Загрузка документа

```bash
curl -X POST http://localhost:8000/api/documents/upload \
  -F "file=@company_policy.pdf"
```

### Пример 2: Индексация всех документов

```bash
curl -X POST http://localhost:8000/api/documents/index
```

### Пример 3: Генерация с RAG

```bash
curl -X POST http://localhost:8000/api/generate \
  -H "Content-Type: application/json" \
  -d '{
    "incoming_letter": "Просим предоставить информацию о...",
    "letter_type": "government",
    "tone": "formal",
    "urgency": "normal",
    "use_rag": true
  }'
```

### Пример 4: Проверка статуса RAG

```bash
curl http://localhost:8000/api/rag/status
```

---

## Следующие шаги

1. **Немедленно:**
   - Утвердить план
   - Подготовить тестовые корпоративные документы
   - Начать с Фазы 1

2. **После базовой реализации:**
   - Тестирование на реальных данных
   - Сбор обратной связи
   - Итеративное улучшение

3. **Долгосрочно:**
   - Расширение функциональности (множественные БД, версионирование)
   - Оптимизация производительности
   - Добавление новых форматов документов
   - Мониторинг и аналитика

---

## Заключение

План предусматривает поэтапное внедрение RAG с минимальными изменениями в существующую архитектуру. Система будет использовать локальные технологии (Ollama, ChromaDB) для полной изоляции и простоты развертывания. Основной фокус - на простоте использования и интеграции с существующим кодом.

