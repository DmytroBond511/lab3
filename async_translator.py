"""
Лабораторна робота №3
Асинхронний переклад тексту з googletrans (версія 4.x)

Функції:
    TransLate(str, lang)  - асинхронний переклад тексту на мову lang
    LangDetect(txt)       - асинхронне визначення мови тексту та confidence
    CodeLang(lang)        - перетворення "код мови" <-> "назва мови" (синхронна, без мережі)
"""

import asyncio
import re
import time
from googletrans import Translator, LANGUAGES

SOURCE_FILE = "steve_jobs.txt"
TARGET_LANG = "Estonian"   # мова перекладу за варіантом


# ---------- Допоміжні / базові функції завдання ----------

def _resolve_code(lang: str):
    """Приймає код або назву мови -> повертає нижньорегістровий ISO-код, або None."""
    if not lang:
        return None
    lang_norm = lang.strip().lower()
    if lang_norm in LANGUAGES:
        return lang_norm
    for code, name in LANGUAGES.items():
        if name.lower() == lang_norm:
            return code
    return None


def CodeLang(lang):
    """Код -> назва мови, або назва -> код."""
    if not lang:
        return "Помилка: порожній параметр"
    lang_norm = lang.strip().lower()
    if lang_norm in LANGUAGES:
        return LANGUAGES[lang_norm]
    for code, name in LANGUAGES.items():
        if name.lower() == lang_norm:
            return code
    return f"Мову/код '{lang}' не розпізнано"


async def TransLate(text, lang):
    """Асинхронний переклад text на мову lang."""
    code = _resolve_code(lang)
    if code is None:
        return f"Помилка: мову '{lang}' не розпізнано."
    try:
        async with Translator() as translator:
            result = await translator.translate(text, dest=code)
            return result.text
    except Exception as e:
        return f"Помилка перекладу: {e}"


async def LangDetect(txt):
    """Асинхронне визначення мови тексту txt. Повертає (мова, confidence)."""
    try:
        async with Translator() as translator:
            detection = await translator.detect(txt)
            return detection.lang, detection.confidence
    except Exception as e:
        return f"Помилка визначення мови: {e}", None


# ---------- Розбиття тексту на речення ----------

def split_sentences(text):
    """Розбиває текст на список речень (TxtList)."""
    parts = re.split(r'(?<=[.!?])\s+', text.strip())
    return [p for p in parts if p]


# ---------- Обробка одного речення (детект + переклад) ----------

async def process_sentence(translator, sentence, target_code):
    detection = await translator.detect(sentence)
    translation = await translator.translate(sentence, dest=target_code)
    return {
        "original": sentence,
        "lang": detection.lang,
        "confidence": detection.confidence,
        "translated": translation.text,
    }


# ---------- 3.4.1 Синхронний (послідовний) режим ----------

async def run_sequential(sentences, target_code):
    results = []
    async with Translator() as translator:
        for s in sentences:
            r = await process_sentence(translator, s, target_code)
            results.append(r)
    return results


# ---------- 3.4.2 Асинхронний (конкурентний) режим ----------

async def run_concurrent(sentences, target_code):
    async with Translator() as translator:
        tasks = [process_sentence(translator, s, target_code) for s in sentences]
        results = await asyncio.gather(*tasks)
    return results


# ---------- Основна програма ----------

async def main():
    # 1. Читання файлу
    print(f"Файл: {SOURCE_FILE}")
    try:
        with open(SOURCE_FILE, "r", encoding="utf-8") as f:
            text = f.read().strip()
    except Exception as e:
        print(f"Помилка читання файлу: {e}")
        return

    TxtList = split_sentences(text)

    print(f"Кількість символів: {len(text)}")
    print(f"Кількість речень: {len(TxtList)}")

    # Визначення мови оригіналу (весь текст)
    orig_lang, orig_conf = await LangDetect(text)
    orig_lang_name = CodeLang(orig_lang) if isinstance(orig_lang, str) else orig_lang
    print(f"\nМова оригіналу: {orig_lang_name} (код: {orig_lang}), confidence = {orig_conf}")
    print(f"\nОригінальний текст:\n{text}")

    target_code = _resolve_code(TARGET_LANG)
    print(f"\nМова перекладу: {CodeLang(target_code)} (код: {target_code})")

    # ---- 3.4.1 Послідовний режим ----
    start = time.perf_counter()
    seq_results = await run_sequential(TxtList, target_code)
    seq_time = time.perf_counter() - start

    seq_translation = " ".join(r["translated"] for r in seq_results)
    print(f"\n[Послідовний режим] Переклад тексту:\n{seq_translation}")
    print(f"[Послідовний режим] Витрачений час: {seq_time:.3f} с")

    # ---- 3.4.2 Асинхронний (конкурентний) режим ----
    start = time.perf_counter()
    async_results = await run_concurrent(TxtList, target_code)
    async_time = time.perf_counter() - start

    async_translation = " ".join(r["translated"] for r in async_results)
    print(f"\n[Асинхронний режим] Переклад тексту:\n{async_translation}")
    print(f"[Асинхронний режим] Витрачений час: {async_time:.3f} с")

    print(f"\n=== Підсумок ===")
    print(f"Послідовний режим:  {seq_time:.3f} с")
    print(f"Асинхронний режим:  {async_time:.3f} с")
    if async_time > 0:
        print(f"Прискорення: {seq_time / async_time:.2f}x")


if __name__ == "__main__":
    asyncio.run(main())
