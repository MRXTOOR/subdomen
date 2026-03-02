# Утилита поиска поддоменов (Subdomain Finder)

Ищет поддомены указанного домена с помощью:

- **Certificate Transparency** — запрос к [crt.sh](https://crt.sh), откуда собираются домены из выданных TLS-сертификатов.
- **Перебор по словарю** — опционально подстановка списка поддоменов (свой файл или встроенный список частых имён).

## Использование

```bash
# Только crt.sh
python subdomain_finder.py example.com

# Сохранить результат в файл
python subdomain_finder.py example.com -o subdomains.txt

# Добавить перебор по встроенному списку частых поддоменов (www, mail, api, ...)
python subdomain_finder.py example.com --common

# Использовать свой словарь (один поддомен на строку)
python subdomain_finder.py example.com -w wordlist.txt -o out.txt

# Тихий режим — только список поддоменов в stdout
python subdomain_finder.py example.com -q
```

## Параметры

| Параметр | Описание |
|----------|----------|
| `DOMAIN` | Домен для поиска (например `example.com`) |
| `-o`, `--output FILE` | Файл для сохранения списка поддоменов |
| `-w`, `--wordlist FILE` | Файл со списком поддоменов для перебора |
| `--common` | Добавить встроенный список частых поддоменов |
| `-q`, `--quiet` | Выводить только поддомены, без пояснений в stderr |

## Пример вывода

```
Домен: example.com
Запрос к crt.sh...
Найдено поддоменов: 12
api.example.com
blog.example.com
www.example.com
...
```

При `-q` в stdout попадают только строки с поддоменами, по одной на строку.
