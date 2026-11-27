# Uzbek Text Workbench

O‘zbekcha matnni lotin va kirill yozuvlari orasida o‘girish uchun veb-interfeys va JSON API. Сервис для транслитерации узбекского текста между кириллицей и латиницей 1995 года.

## Ishga tushirish / Запуск

```bash
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Интерфейс доступен по адресу http://127.0.0.1:8000, документация OpenAPI — на /docs.

`POST /api/transliterate` принимает JSON с полями `text`, `source` и `target`. Скрипты: `latin_1995` и `cyrillic`. Максимум 10 000 символов.

## Manba / Источник

[AkademTranslit](https://github.com/AkademTech/akademtranslit) — библиотека транслитерации (MIT), устанавливается как зависимость.
