"""Pipeline de extracción de entidades técnicas con LCEL.

Compone una cadena de LangChain que recibe un texto sin procesar y devuelve un
objeto Pydantic validado (EntidadesTecnicas). Usa `with_structured_output` para
forzar el contrato de datos y `with_retry` para reintentar si el LLM devuelve un
JSON mal formado o incompleto. `process_text` protege la ejecución con logs y
manejo de errores.

Cadena:  ChatPromptTemplate (System/Human) | modelo.with_structured_output(Schema).with_retry(...)
"""

from __future__ import annotations

import asyncio
import logging
import os

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable

from schemas import EntidadesTecnicas

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("pipeline")


def build_model(provider: str, temperature: float = 0.0) -> Runnable:
    """Carga dinámica del modelo según proveedor (lógica reutilizada del Módulo 1).

    Los tres exponen la misma interfaz Runnable, así que la cadena es idéntica
    sin importar cuál se use. temperature=0 para extracción determinista.
    """
    if provider == "openai":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(model=os.getenv("OPENAI_MODEL", "gpt-4o"), temperature=temperature)
    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(
            model=os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-latest"),
            temperature=temperature,
            max_tokens=1024,
        )
    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
            temperature=temperature,
            max_output_tokens=1024,
            google_api_key=os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"),
        )
    raise ValueError(f"Proveedor no soportado: {provider!r}")


def build_pipeline(provider: str | None = None) -> Runnable:
    """Ensambla la cadena LCEL: prompt modular + salida estructurada + reintentos."""
    provider = provider or os.getenv("LLM_PROVIDER", "gemini")

    # Prompt modular con roles (no hardcodeamos con f-strings).
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "Sos un analista técnico. Extraé del texto las tecnologías "
                "mencionadas, el nivel de criticidad (baja, media o alta) y un "
                "resumen técnico breve. Respondé solo con la estructura pedida.",
            ),
            ("human", "{texto}"),
        ]
    )

    model = build_model(provider)

    # Contrato de datos: el modelo debe devolver un EntidadesTecnicas válido.
    structured_model = model.with_structured_output(EntidadesTecnicas)

    # Resiliencia: reintenta ante JSON mal formado / incompleto o fallos de red,
    # con backoff exponencial + jitter, hasta 3 intentos.
    resilient_model = structured_model.with_retry(
        stop_after_attempt=3,
        wait_exponential_jitter=True,
    )

    return prompt | resilient_model


async def process_text(text: str, provider: str | None = None) -> EntidadesTecnicas | None:
    """Procesa un texto y devuelve el objeto validado, o None si falla.

    Incluye logs para observar el proceso de validación y posibles reintentos.
    """
    log.info("Procesando texto (%d caracteres)...", len(text))
    chain = build_pipeline(provider)

    try:
        result: EntidadesTecnicas = await chain.ainvoke({"texto": text})
    except Exception as e:  # noqa: BLE001 - fallo de API o de validación tras los reintentos
        log.error("Falló la extracción: %s: %s", type(e).__name__, e)
        return None

    log.info(
        "Validación OK -> %d tecnología(s), criticidad=%s",
        len(result.tecnologias),
        result.nivel_de_criticidad.value,
    )
    return result


# ---------------------------------------------------------------------------
# Mini-script de prueba asíncrono
# ---------------------------------------------------------------------------
EJEMPLOS = [
    # Caso técnico claro
    "La API está construida con FastAPI y usa Redis como caché sobre una base "
    "PostgreSQL. Bajo carga concurrente aparece un cuello de botella en las "
    "conexiones, provocando timeouts intermitentes en producción.",
    # Prueba de estrés: texto ambiguo, sin tecnologías evidentes
    "Ayer fui a comprar pan y el clima estaba lindo para caminar por el parque.",
]


async def main() -> None:
    load_dotenv()
    for i, texto in enumerate(EJEMPLOS, start=1):
        print("\n" + "=" * 70)
        print(f"EJEMPLO {i}: {texto[:60]}...")
        print("=" * 70)
        resultado = await process_text(texto)
        if resultado is not None:
            print(resultado.model_dump_json(indent=2))
        else:
            print("(sin resultado: ver logs de error arriba)")


if __name__ == "__main__":
    asyncio.run(main())
