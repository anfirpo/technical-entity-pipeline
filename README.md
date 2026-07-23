# Pipeline de Extracción de Entidades Técnicas

Pre-entrega 2 — Módulo 2, AI Engineering.

Pipeline con **LangChain (LCEL)** que recibe un párrafo de texto sin procesar
(una descripción de arquitectura, un log de error, etc.) y devuelve un **objeto
validado con Pydantic**. Fuerza el contrato de datos con `with_structured_output`
y reintenta ante fallos con `with_retry`.

Cadena:

```
ChatPromptTemplate (System/Human)  |  modelo.with_structured_output(EntidadesTecnicas).with_retry(...)
```

## ✨ Componentes

- **`schemas.py`** — modelo Pydantic `EntidadesTecnicas`: `tecnologias` (lista no vacía), `nivel_de_criticidad` (enum: `baja`/`media`/`alta`), `resumen_tecnico`.
- **`chain.py`** — la cadena LCEL, la función asíncrona `process_text(text)` con logs, y un mini-script de prueba.
- **Resiliencia** — `.with_retry(stop_after_attempt=3, wait_exponential_jitter=True)` reintenta si el LLM devuelve JSON mal formado/incompleto; `try/except` como red final.
- **Intercambiabilidad** — el proveedor (OpenAI / Anthropic / Gemini) se elige por variable de entorno, sin tocar la cadena.

## 🚀 Cómo ejecutarlo

### 1. Instalar dependencias

```bash
uv venv --python 3.12
uv pip install -r requirements.txt
```

O con pip:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configurar variables de entorno

Copiar `.env.example` a `.env` y completar la key del proveedor a usar:

```bash
cp .env.example .env     # Windows: copy .env.example .env
```

### 3. Ejecutar el mini-script de prueba

```bash
python chain.py
```

Procesa dos ejemplos: un texto técnico claro y un texto ambiguo (prueba de estrés).

## 📤 Ejemplo de salida

Dado un texto como:

> "La API está construida con FastAPI y usa Redis como caché sobre PostgreSQL.
> Bajo carga concurrente aparece un cuello de botella en las conexiones."

El pipeline devuelve un objeto validado:

```json
{
  "tecnologias": ["FastAPI", "Redis", "PostgreSQL"],
  "nivel_de_criticidad": "alta",
  "resumen_tecnico": "API con caché en Redis y persistencia en PostgreSQL; cuello de botella en conexiones concurrentes."
}
```

## 🔑 Variables de entorno

| Variable | Descripción | Requerida |
|---|---|---|
| `LLM_PROVIDER` | Proveedor: `openai`, `anthropic` o `gemini`. | No (default `gemini`) |
| `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` / `GEMINI_API_KEY` | API key del proveedor elegido. | La del proveedor en uso |
| `OPENAI_MODEL` / `ANTHROPIC_MODEL` / `GEMINI_MODEL` | Modelo a usar (opcional). | No |

## ✅ Checklist de entrega cubierto

- [x] `schemas.py` con el modelo Pydantic (lista no vacía, criticidad enum).
- [x] Cadena LCEL: `prompt | model.with_structured_output(Schema)`.
- [x] Reintentos (`.with_retry()`) ante JSON mal formado o incompleto.
- [x] Función async `process_text()` con `.ainvoke()` y logs de validación.
- [x] Mini-script de prueba con un ejemplo técnico y una prueba de estrés.
