# План реализации RAG с поддержкой множественных баз данных

## Обзор изменений

Добавление функциональности выбора RAG базы данных из существующих на фронтенде. Система будет поддерживать несколько независимых коллекций документов (RAG БД), каждая из которых может содержать документы для разных целей или отделов.

---

## Архитектура множественных RAG БД

```
┌─────────────────────────────────────────────────────────┐
│                    Frontend Layer                       │
│  - Выбор RAG БД из списка                               │
│  - Отображение статистики БД                           │
│  - Управление БД (создание/удаление)                   │
│  - Генерация с выбранной RAG БД                        │
└──────────────────┬──────────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────────┐
│                 Backend API Layer                        │
│  GET  /api/rag/databases          # Список всех БД      │
│  GET  /api/rag/databases/{name}   # Инфо о БД          │
│  POST /api/rag/databases          # Создать БД         │
│  DELETE /api/rag/databases/{name} # Удалить БД          │
│  POST /api/rag/databases/{name}/index  # Индексация    │
│  POST /api/generate               # Генерация с БД       │
└──────────────────┬──────────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────────┐
│              RAG Manager Layer                          │
│  ┌──────────────────────────────────────────────────┐   │
│  │  RAGDatabaseManager                             │   │
│  │  - Управление коллекциями ChromaDB              │   │
│  │  - Создание/удаление БД                         │   │
│  │  - Получение списка БД                          │   │
│  │  - Переключение между БД                        │   │
│  └──────────────────────────────────────────────────┘   │
│                                                          │
│  ┌──────────────────────────────────────────────────┐   │
│  │  RAG Pipeline (для каждой БД отдельно)          │   │
│  │  - Document Processor                           │   │
│  │  - Embedding Generator                          │   │
│  │  - Vector Store (ChromaDB Collection)           │   │
│  │  - Retriever                                    │   │
│  │  - Context Builder                              │   │
│  └──────────────────────────────────────────────────┘   │
└──────────────────┬──────────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────────┐
│              Storage Layer                               │
│  ChromaDB с множественными коллекциями:                 │
│  - corporate_documents (по умолчанию)                    │
│  - legal_documents                                      │
│  - client_communications                                │
│  - partner_agreements                                   │
│  - и т.д.                                               │
└─────────────────────────────────────────────────────────┘
```

---

## Этап 1: Backend - Управление множественными БД

### 1.1 Новый компонент: RAG Database Manager

**Файл: `app/rag/database_manager.py`**

**Функциональность:**
- Управление множественными коллекциями ChromaDB
- Создание/удаление RAG БД
- Получение списка доступных БД
- Получение статистики по БД
- Валидация имен БД

**Класс:**
```python
class RAGDatabaseManager:
    """Менеджер для управления множественными RAG базами данных."""
    
    def __init__(self, persist_directory: Path):
        """
        Инициализация менеджера БД.
        
        Args:
            persist_directory: Директория для хранения ChromaDB
        """
        self.persist_directory = persist_directory
        self.client = chromadb.PersistentClient(path=str(persist_directory))
        self._ensure_default_database()
    
    def _ensure_default_database(self):
        """Создать БД по умолчанию, если её нет."""
        if "corporate_documents" not in self.list_databases():
            self.create_database("corporate_documents", "Корпоративные документы")
    
    def list_databases(self) -> List[Dict[str, Any]]:
        """
        Получить список всех доступных RAG БД.
        
        Returns:
            Список словарей с информацией о БД:
            [
                {
                    "name": "corporate_documents",
                    "display_name": "Корпоративные документы",
                    "document_count": 150,
                    "created_at": "2024-01-15T10:00:00",
                    "description": "Основная база корпоративных документов"
                },
                ...
            ]
        """
        databases = []
        collections = self.client.list_collections()
        
        for collection in collections:
            db_info = self.get_database_info(collection.name)
            databases.append(db_info)
        
        return databases
    
    def get_database_info(self, db_name: str) -> Dict[str, Any]:
        """
        Получить информацию о конкретной БД.
        
        Args:
            db_name: Имя БД
            
        Returns:
            Словарь с информацией о БД
        """
        try:
            collection = self.client.get_collection(db_name)
            count = collection.count()
            
            # Получить метаданные коллекции (если есть)
            metadata = collection.metadata or {}
            
            return {
                "name": db_name,
                "display_name": metadata.get("display_name", db_name),
                "description": metadata.get("description", ""),
                "document_count": count,
                "created_at": metadata.get("created_at", ""),
                "last_updated": metadata.get("last_updated", "")
            }
        except Exception as e:
            raise ValueError(f"База данных '{db_name}' не найдена: {e}")
    
    def create_database(
        self, 
        db_name: str, 
        display_name: str = None,
        description: str = ""
    ) -> Dict[str, Any]:
        """
        Создать новую RAG БД.
        
        Args:
            db_name: Уникальное имя БД (только латиница, цифры, _)
            display_name: Отображаемое имя (для UI)
            description: Описание БД
            
        Returns:
            Информация о созданной БД
        """
        # Валидация имени
        if not self._validate_db_name(db_name):
            raise ValueError(
                "Имя БД может содержать только латинские буквы, "
                "цифры и подчеркивания"
            )
        
        # Проверка существования
        if db_name in [c.name for c in self.client.list_collections()]:
            raise ValueError(f"База данных '{db_name}' уже существует")
        
        # Создание коллекции
        collection = self.client.create_collection(
            name=db_name,
            metadata={
                "display_name": display_name or db_name,
                "description": description,
                "created_at": datetime.now().isoformat(),
                "last_updated": datetime.now().isoformat()
            }
        )
        
        logger.info(f"Создана RAG БД: {db_name}")
        
        return self.get_database_info(db_name)
    
    def delete_database(self, db_name: str) -> bool:
        """
        Удалить RAG БД.
        
        Args:
            db_name: Имя БД для удаления
            
        Returns:
            True если удалено успешно
        """
        # Защита от удаления БД по умолчанию
        if db_name == "corporate_documents":
            raise ValueError("Нельзя удалить базовую БД 'corporate_documents'")
        
        try:
            self.client.delete_collection(db_name)
            logger.info(f"Удалена RAG БД: {db_name}")
            return True
        except Exception as e:
            logger.error(f"Ошибка удаления БД '{db_name}': {e}")
            raise
    
    def _validate_db_name(self, name: str) -> bool:
        """Валидация имени БД."""
        import re
        pattern = r'^[a-zA-Z0-9_]+$'
        return bool(re.match(pattern, name))
    
    def get_collection(self, db_name: str):
        """
        Получить коллекцию ChromaDB по имени БД.
        
        Args:
            db_name: Имя БД
            
        Returns:
            Объект коллекции ChromaDB
        """
        try:
            return self.client.get_collection(db_name)
        except Exception as e:
            raise ValueError(f"База данных '{db_name}' не найдена: {e}")
```

### 1.2 Обновление Vector Store

**Файл: `app/rag/vector_store.py`**

**Изменения:**
- Принимать коллекцию ChromaDB в конструкторе (вместо создания)
- Работа с переданной коллекцией

```python
class VectorStore:
    """Хранилище векторов для RAG."""
    
    def __init__(self, collection):
        """
        Инициализация хранилища векторов.
        
        Args:
            collection: Объект коллекции ChromaDB
        """
        self.collection = collection
    
    @classmethod
    def from_database(cls, db_manager: RAGDatabaseManager, db_name: str):
        """
        Создать VectorStore из существующей БД.
        
        Args:
            db_manager: Менеджер БД
            db_name: Имя БД
        """
        collection = db_manager.get_collection(db_name)
        return cls(collection)
    
    # Остальные методы без изменений
    def add_documents(self, chunks: List[Chunk], embeddings: List[List[float]]):
        """Добавить документы в хранилище."""
        # Реализация
        pass
    
    def search(self, query_embedding: List[float], top_k: int = 5) -> List[Document]:
        """Поиск релевантных документов."""
        # Реализация
        pass
```

### 1.3 Обновление RAG Service

**Файл: `app/rag/rag_service.py` (новый)**

**Функциональность:**
- Централизованный сервис для работы с RAG
- Управление экземплярами RAG для разных БД
- Кэширование компонентов RAG

```python
class RAGService:
    """Централизованный сервис для работы с RAG."""
    
    def __init__(
        self,
        db_manager: RAGDatabaseManager,
        embedding_generator: EmbeddingGenerator,
        rag_settings: Dict
    ):
        """
        Инициализация RAG сервиса.
        
        Args:
            db_manager: Менеджер БД
            embedding_generator: Генератор эмбеддингов
            rag_settings: Настройки RAG
        """
        self.db_manager = db_manager
        self.embedding_generator = embedding_generator
        self.settings = rag_settings
        self._rag_instances = {}  # Кэш экземпляров RAG
    
    def get_rag_pipeline(self, db_name: str) -> RAGPipeline:
        """
        Получить RAG pipeline для конкретной БД.
        
        Args:
            db_name: Имя БД
            
        Returns:
            Экземпляр RAGPipeline
        """
        # Кэширование для производительности
        if db_name not in self._rag_instances:
            vector_store = VectorStore.from_database(self.db_manager, db_name)
            retriever = Retriever(vector_store, self.embedding_generator)
            context_builder = ContextBuilder(self.settings)
            
            self._rag_instances[db_name] = RAGPipeline(
                retriever=retriever,
                context_builder=context_builder
            )
        
        return self._rag_instances[db_name]
    
    def retrieve_context(
        self,
        query: str,
        db_name: str,
        letter_type: str = None,
        top_k: int = 5
    ) -> str:
        """
        Получить контекст из указанной БД.
        
        Args:
            query: Поисковый запрос
            db_name: Имя БД
            letter_type: Тип письма (для фильтрации)
            top_k: Количество документов
            
        Returns:
            Сформированный контекст
        """
        pipeline = self.get_rag_pipeline(db_name)
        return pipeline.retrieve_context(query, letter_type, top_k)
    
    def index_documents(
        self,
        db_name: str,
        documents_path: Path
    ) -> Dict[str, Any]:
        """
        Проиндексировать документы в указанную БД.
        
        Args:
            db_name: Имя БД
            documents_path: Путь к документам
            
        Returns:
            Статистика индексации
        """
        # Реализация индексации
        pass
```

### 1.4 Новые API Endpoints

**Файл: `app/main.py`**

**Добавить endpoints:**

```python
from app.rag.database_manager import RAGDatabaseManager
from app.rag.rag_service import RAGService

# Инициализация в startup
rag_db_manager = None
rag_service = None

@app.on_event("startup")
async def startup_event():
    global rag_db_manager, rag_service
    
    # Инициализация RAG компонентов
    if settings.rag_enabled:
        rag_db_manager = RAGDatabaseManager(
            persist_directory=Path(settings.rag_persist_directory)
        )
        embedding_generator = EmbeddingGenerator(...)
        rag_service = RAGService(rag_db_manager, embedding_generator, ...)

# ========== RAG Database Management Endpoints ==========

@app.get("/api/rag/databases", response_model=List[DatabaseInfo])
async def list_databases():
    """
    Получить список всех доступных RAG баз данных.
    
    Returns:
        Список информации о БД
    """
    if not rag_db_manager:
        raise HTTPException(status_code=503, detail="RAG не включен")
    
    databases = rag_db_manager.list_databases()
    return databases

@app.get("/api/rag/databases/{db_name}", response_model=DatabaseInfo)
async def get_database_info(db_name: str):
    """
    Получить информацию о конкретной RAG БД.
    
    Args:
        db_name: Имя БД
    """
    if not rag_db_manager:
        raise HTTPException(status_code=503, detail="RAG не включен")
    
    try:
        info = rag_db_manager.get_database_info(db_name)
        return info
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.post("/api/rag/databases", response_model=DatabaseInfo)
async def create_database(request: CreateDatabaseRequest):
    """
    Создать новую RAG базу данных.
    
    Body:
        {
            "name": "legal_documents",
            "display_name": "Юридические документы",
            "description": "База юридических документов и нормативов"
        }
    """
    if not rag_db_manager:
        raise HTTPException(status_code=503, detail="RAG не включен")
    
    try:
        db_info = rag_db_manager.create_database(
            db_name=request.name,
            display_name=request.display_name,
            description=request.description
        )
        return db_info
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.delete("/api/rag/databases/{db_name}")
async def delete_database(db_name: str):
    """
    Удалить RAG базу данных.
    
    Args:
        db_name: Имя БД для удаления
    """
    if not rag_db_manager:
        raise HTTPException(status_code=503, detail="RAG не включен")
    
    try:
        rag_db_manager.delete_database(db_name)
        return {"status": "deleted", "db_name": db_name}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/rag/databases/{db_name}/index")
async def index_documents(db_name: str, request: IndexDocumentsRequest):
    """
    Проиндексировать документы в указанную БД.
    
    Args:
        db_name: Имя БД
        request: Путь к документам или файлы для загрузки
    """
    if not rag_service:
        raise HTTPException(status_code=503, detail="RAG не включен")
    
    try:
        result = rag_service.index_documents(db_name, request.documents_path)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ========== Обновленный Generate Endpoint ==========

@app.post("/api/generate", response_model=GenerateResponse)
async def generate(request: GenerateRequest):
    """
    Генерация ответа с опциональным использованием RAG.
    
    Body:
        {
            "incoming_letter": "...",
            "letter_type": "government",
            "tone": "formal",
            "urgency": "normal",
            "use_rag": true,              # Новое поле
            "rag_database": "corporate_documents"  # Новое поле
        }
    """
    start_time = time.time()
    
    # Получение контекста из RAG (если включено)
    context = ""
    if request.use_rag and rag_service:
        try:
            context = rag_service.retrieve_context(
                query=request.incoming_letter,
                db_name=request.rag_database or "corporate_documents",
                letter_type=request.letter_type,
                top_k=settings.rag_top_k
            )
        except Exception as e:
            logger.warning(f"Ошибка получения RAG контекста: {e}")
            # Продолжаем без RAG контекста
    
    # Построение промпта с контекстом
    prompt = prompt_builder.build_prompt(
        incoming_letter=request.incoming_letter,
        letter_type=request.letter_type,
        tone=request.tone,
        urgency=request.urgency,
        context=context if context else None  # Новый параметр
    )
    
    # Генерация ответа
    generated_text = ollama_client.generate(prompt, ...)
    
    return GenerateResponse(
        generated_response=generated_text,
        processing_time=time.time() - start_time
    )
```

### 1.5 Обновление моделей данных

**Файл: `app/main.py`**

**Добавить модели:**

```python
class DatabaseInfo(BaseModel):
    """Информация о RAG базе данных."""
    name: str
    display_name: str
    description: str = ""
    document_count: int
    created_at: str = ""
    last_updated: str = ""

class CreateDatabaseRequest(BaseModel):
    """Запрос на создание БД."""
    name: str = Field(..., min_length=1, max_length=50)
    display_name: str = Field(default="", max_length=100)
    description: str = Field(default="", max_length=500)

class IndexDocumentsRequest(BaseModel):
    """Запрос на индексацию документов."""
    documents_path: str = Field(..., description="Путь к директории с документами")

class GenerateRequest(BaseModel):
    """Запрос на генерацию ответа."""
    incoming_letter: str
    letter_type: str
    tone: str = "neutral"
    urgency: str = "normal"
    use_rag: bool = Field(default=True, description="Использовать RAG")
    rag_database: str = Field(
        default="corporate_documents",
        description="Имя RAG базы данных"
    )
```

### 1.6 Обновление PromptBuilder

**Файл: `app/prompt_builder.py`**

**Изменения:**

```python
def build_prompt(
    self,
    incoming_letter: str,
    letter_type: str,
    tone: str = "neutral",
    urgency: str = "normal",
    context: Optional[str] = None  # Новый параметр
) -> str:
    """
    Построение промпта с опциональным RAG контекстом.
    
    Args:
        context: Контекст из RAG (если есть)
    """
    template = self.templates[letter_type]
    
    # Добавить контекст в промпт, если он есть
    if context:
        context_section = f"""
КОРПОРАТИВНЫЙ КОНТЕКСТ:
{context}

"""
    else:
        context_section = ""
    
    prompt = template.format(
        context=context_section,  # Новое поле
        incoming_letter=incoming_letter.strip(),
        tone=self._translate_tone(tone),
        urgency=self._translate_urgency(urgency)
    )
    
    return prompt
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

---

## Этап 2: Frontend - Выбор RAG БД

### 2.1 Обновление HTML

**Файл: `static/index.html`**

**Добавить секцию выбора RAG БД:**

```html
<div class="form-row">
    <div class="form-group">
        <label for="ragDatabase">RAG База данных:</label>
        <select id="ragDatabase" name="ragDatabase">
            <option value="">Загрузка...</option>
        </select>
        <small class="form-hint" id="ragDbHint">
            Выберите базу знаний для генерации ответа
        </small>
    </div>
    
    <div class="form-group">
        <label class="checkbox-label">
            <input type="checkbox" id="useRag" name="useRag" checked>
            <span>Использовать RAG</span>
        </label>
        <small class="form-hint">
            Использовать корпоративные документы для контекста
        </small>
    </div>
</div>

<!-- Информация о выбранной БД -->
<div id="ragDbInfo" class="rag-db-info" style="display: none;">
    <div class="rag-db-stats">
        <span id="ragDbDocCount">0</span> документов
    </div>
    <div class="rag-db-description" id="ragDbDescription"></div>
</div>
```

### 2.2 Обновление JavaScript

**Файл: `static/script.js`**

**Добавить функциональность:**

```javascript
// Глобальные переменные
let availableDatabases = [];
let currentDatabase = null;

// Инициализация при загрузке страницы
document.addEventListener('DOMContentLoaded', function() {
    // ... существующий код ...
    
    // Загрузить список RAG БД
    loadRAGDatabases();
    
    // Обработчики для RAG
    const ragDatabaseSelect = document.getElementById('ragDatabase');
    const useRagCheckbox = document.getElementById('useRag');
    
    ragDatabaseSelect.addEventListener('change', function() {
        updateRAGDatabaseInfo(this.value);
    });
    
    useRagCheckbox.addEventListener('change', function() {
        toggleRAGControls(this.checked);
    });
    
    // Инициализация
    toggleRAGControls(useRagCheckbox.checked);
});

// Загрузка списка RAG БД
async function loadRAGDatabases() {
    const select = document.getElementById('ragDatabase');
    const hint = document.getElementById('ragDbHint');
    
    try {
        select.innerHTML = '<option value="">Загрузка...</option>';
        select.disabled = true;
        
        const response = await fetch('/api/rag/databases');
        
        if (!response.ok) {
            throw new Error('Не удалось загрузить список БД');
        }
        
        availableDatabases = await response.json();
        
        // Заполнить select
        select.innerHTML = '';
        
        if (availableDatabases.length === 0) {
            select.innerHTML = '<option value="">Нет доступных БД</option>';
            hint.textContent = 'Создайте RAG базу данных для использования';
        } else {
            availableDatabases.forEach(db => {
                const option = document.createElement('option');
                option.value = db.name;
                option.textContent = db.display_name || db.name;
                option.dataset.count = db.document_count;
                option.dataset.description = db.description || '';
                select.appendChild(option);
            });
            
            // Выбрать первую БД по умолчанию
            if (availableDatabases.length > 0) {
                select.value = availableDatabases[0].name;
                updateRAGDatabaseInfo(select.value);
            }
        }
        
        select.disabled = false;
        
    } catch (error) {
        console.error('Ошибка загрузки RAG БД:', error);
        select.innerHTML = '<option value="">Ошибка загрузки</option>';
        hint.textContent = 'Не удалось загрузить список баз данных';
    }
}

// Обновить информацию о выбранной БД
function updateRAGDatabaseInfo(dbName) {
    const dbInfo = availableDatabases.find(db => db.name === dbName);
    const infoContainer = document.getElementById('ragDbInfo');
    const docCount = document.getElementById('ragDbDocCount');
    const description = document.getElementById('ragDbDescription');
    
    if (dbInfo) {
        currentDatabase = dbInfo;
        docCount.textContent = dbInfo.document_count || 0;
        description.textContent = dbInfo.description || 'Нет описания';
        infoContainer.style.display = 'block';
    } else {
        infoContainer.style.display = 'none';
        currentDatabase = null;
    }
}

// Переключение видимости RAG контролов
function toggleRAGControls(enabled) {
    const ragDatabaseSelect = document.getElementById('ragDatabase');
    const ragDbInfo = document.getElementById('ragDbInfo');
    
    ragDatabaseSelect.disabled = !enabled;
    
    if (!enabled) {
        ragDbInfo.style.display = 'none';
    } else if (currentDatabase) {
        ragDbInfo.style.display = 'block';
    }
}

// Обновить обработчик формы
form.addEventListener('submit', async function(e) {
    e.preventDefault();
    
    // ... существующая валидация ...
    
    // Получить данные формы
    const formData = {
        incoming_letter: document.getElementById('incomingLetter').value.trim(),
        letter_type: document.getElementById('letterType').value,
        tone: document.getElementById('tone').value,
        urgency: document.getElementById('urgency').value,
        use_rag: document.getElementById('useRag').checked,  // Новое поле
        rag_database: document.getElementById('ragDatabase').value || null  // Новое поле
    };
    
    // ... остальной код отправки ...
    
    const response = await fetch('/api/generate', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(formData)
    });
    
    // ... обработка ответа ...
});
```

### 2.3 Обновление стилей

**Файл: `static/style.css`**

**Добавить стили:**

```css
/* RAG Database Info */
.rag-db-info {
    margin-top: 10px;
    padding: 12px;
    background-color: #f5f5f5;
    border-radius: 4px;
    border-left: 3px solid #2196F3;
}

.rag-db-stats {
    font-weight: 600;
    color: #2196F3;
    margin-bottom: 5px;
}

.rag-db-description {
    font-size: 0.9em;
    color: #666;
}

.checkbox-label {
    display: flex;
    align-items: center;
    gap: 8px;
    cursor: pointer;
}

.checkbox-label input[type="checkbox"] {
    width: 18px;
    height: 18px;
    cursor: pointer;
}

.form-hint {
    display: block;
    margin-top: 4px;
    font-size: 0.85em;
    color: #666;
    font-style: italic;
}

/* Disabled state */
select:disabled {
    background-color: #e0e0e0;
    cursor: not-allowed;
    opacity: 0.6;
}
```

---

## Этап 3: Конфигурация

### 3.1 Обновление настроек

**Файл: `app/config.py`**

**Добавить настройки RAG:**

```python
class Settings(BaseSettings):
    # ... существующие настройки ...
    
    # RAG настройки
    rag_enabled: bool = Field(default=True, description="Включить RAG")
    rag_persist_directory: str = Field(
        default="./data/chroma_db",
        description="Директория для хранения ChromaDB"
    )
    rag_default_database: str = Field(
        default="corporate_documents",
        description="База данных по умолчанию"
    )
    rag_top_k: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Количество релевантных документов для поиска"
    )
```

### 3.2 Обновление docker-compose.yml

**Добавить volume для данных RAG:**

```yaml
services:
  ai-assistant:
    # ... существующие настройки ...
    volumes:
      - ./config:/app/config:ro
      - ./documents:/app/documents:ro
      - rag-data:/app/data/chroma_db  # Новый volume
    
volumes:
  ollama-data:
  rag-data:  # Новый volume для RAG БД
```

---

## Этап 4: Инициализация и миграция

### 4.1 Скрипт инициализации

**Файл: `scripts/init-rag-databases.sh`**

```bash
#!/bin/bash
# Инициализация RAG баз данных

python3 << EOF
from app.rag.database_manager import RAGDatabaseManager
from pathlib import Path

manager = RAGDatabaseManager(
    persist_directory=Path("./data/chroma_db")
)

# Создать базовые БД, если их нет
databases = [
    {
        "name": "corporate_documents",
        "display_name": "Корпоративные документы",
        "description": "Основная база корпоративных документов и политик"
    },
    {
        "name": "legal_documents",
        "display_name": "Юридические документы",
        "description": "Нормативные акты и юридические документы"
    }
]

for db in databases:
    try:
        manager.create_database(**db)
        print(f"✓ Создана БД: {db['name']}")
    except ValueError as e:
        print(f"⚠ БД {db['name']} уже существует")
EOF
```

---

## Этап 5: Тестирование

### 5.1 Тесты для Database Manager

**Файл: `tests/test_database_manager.py`**

```python
def test_create_database():
    """Тест создания БД."""
    manager = RAGDatabaseManager(...)
    db_info = manager.create_database("test_db", "Test DB")
    assert db_info["name"] == "test_db"
    assert db_info["document_count"] == 0

def test_list_databases():
    """Тест получения списка БД."""
    manager = RAGDatabaseManager(...)
    databases = manager.list_databases()
    assert len(databases) > 0
    assert any(db["name"] == "corporate_documents" for db in databases)

def test_delete_database():
    """Тест удаления БД."""
    manager = RAGDatabaseManager(...)
    manager.create_database("temp_db")
    manager.delete_database("temp_db")
    databases = manager.list_databases()
    assert not any(db["name"] == "temp_db" for db in databases)
```

### 5.2 Интеграционные тесты

**Тесты для:**
- Создание БД через API
- Получение списка БД через API
- Генерация с использованием разных БД
- Переключение между БД на фронтенде

---

## Этап 6: Документация

### 6.1 Обновление README.md

**Добавить раздел:**

```markdown
## Управление RAG базами данных

Система поддерживает множественные RAG базы данных для организации документов.

### Создание новой БД

Через API:
```bash
curl -X POST http://localhost:8000/api/rag/databases \
  -H "Content-Type: application/json" \
  -d '{
    "name": "legal_documents",
    "display_name": "Юридические документы",
    "description": "База юридических документов"
  }'
```

### Список доступных БД

```bash
curl http://localhost:8000/api/rag/databases
```

### Индексация документов в БД

```bash
curl -X POST http://localhost:8000/api/rag/databases/legal_documents/index \
  -H "Content-Type: application/json" \
  -d '{
    "documents_path": "/app/documents/legal"
  }'
```
```

---

## План реализации по этапам

### Фаза 1: Backend - Управление БД (2-3 дня)
- [ ] Реализация RAGDatabaseManager
- [ ] Обновление VectorStore для работы с коллекциями
- [ ] Создание RAGService
- [ ] API endpoints для управления БД
- [ ] Обновление Generate endpoint

### Фаза 2: Backend - Интеграция (1-2 дня)
- [ ] Обновление PromptBuilder для контекста
- [ ] Обновление моделей данных
- [ ] Тестирование API endpoints
- [ ] Обработка ошибок

### Фаза 3: Frontend - Выбор БД (1-2 дня)
- [ ] Обновление HTML формы
- [ ] JavaScript для загрузки списка БД
- [ ] JavaScript для выбора БД
- [ ] Отображение информации о БД
- [ ] Обновление стилей

### Фаза 4: Тестирование и документация (1 день)
- [ ] Unit тесты
- [ ] Интеграционные тесты
- [ ] Обновление документации
- [ ] Финальное тестирование

**Общее время: 5-8 дней**

---

## Примеры использования

### Пример 1: Создание специализированной БД

```python
# Создать БД для юридических документов
POST /api/rag/databases
{
    "name": "legal_documents",
    "display_name": "Юридические документы",
    "description": "Нормативные акты и юридические документы"
}

# Индексировать документы
POST /api/rag/databases/legal_documents/index
{
    "documents_path": "/app/documents/legal"
}
```

### Пример 2: Генерация с выбором БД

```javascript
// На фронтенде пользователь выбирает БД
const formData = {
    incoming_letter: "Просим предоставить информацию...",
    letter_type: "government",
    use_rag: true,
    rag_database: "legal_documents"  // Выбранная БД
};

// Backend использует выбранную БД для поиска контекста
```

---

## Заключение

Реализация поддержки множественных RAG баз данных позволит:
- Организовать документы по тематикам/отделам
- Выбирать релевантную БД для каждого типа письма
- Масштабировать систему добавлением новых БД
- Улучшить качество генерации за счет специализированных БД

