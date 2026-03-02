#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Утилита поиска поддоменов (subdomain enumeration).
Использует Certificate Transparency (crt.sh) и опционально перебор по словарю.
"""

import argparse
import json
import re
import ssl
import sys
import urllib.request
from urllib.parse import urlparse

CRTSH_URL = "https://crt.sh/?q=%25.{domain}&output=json"
REQUEST_TIMEOUT = 30
USER_AGENT = "SubdomainFinder/1.0"

# Частые поддомены для опционального перебора
COMMON_SUBDOMAINS = [
    "www", "mail", "ftp", "localhost", "webmail", "smtp", "pop", "ns1", "ns2",
    "admin", "dev", "api", "blog", "shop", "cdn", "static", "img", "images",
    "test", "stage", "staging", "beta", "alpha", "app", "m", "mobile",
    "support", "help", "docs", "git", "vpn", "remote", "portal", "secure",
    "login", "auth", "dashboard", "panel", "cpanel", "webdisk", "whm",
    "mx", "mx1", "mx2", "imap", "pop3", "relay", "email", "web",
    "cloud", "storage", "backup", "db", "database", "redis", "cache",
    "monitor", "status", "grafana", "prometheus", "jenkins", "gitlab",
]


def normalize_domain(domain: str) -> str:
    """Убирает протокол и путь, оставляет только домен."""
    domain = domain.strip().lower()
    if "://" in domain:
        parsed = urlparse(domain if domain.startswith("http") else "https://" + domain)
        domain = parsed.netloc or parsed.path
    if "/" in domain:
        domain = domain.split("/")[0]
    # Убираем порт
    if ":" in domain:
        domain = domain.split(":")[0]
    return domain


def is_subdomain_of(name: str, base_domain: str) -> bool:
    """Проверяет, что name — поддомен base_domain или сам base_domain."""
    name = name.strip().lower()
    base = base_domain.lower()
    if name == base:
        return True
    return name.endswith("." + base)


def fetch_from_crtsh(domain: str) -> set[str]:
    """Получает поддомены через Certificate Transparency (crt.sh)."""
    url = CRTSH_URL.format(domain=domain)
    found = set()

    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        ctx = ssl.create_default_context()
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT, context=ctx) as resp:
            data = json.loads(resp.read().decode())
    except urllib.error.URLError as e:
        print(f"Ошибка запроса к crt.sh: {e}", file=sys.stderr)
        return found
    except (ValueError, json.JSONDecodeError) as e:
        print(f"Ошибка разбора JSON от crt.sh: {e}", file=sys.stderr)
        return found

    if not isinstance(data, list):
        return found

    for entry in data:
        if not isinstance(entry, dict):
            continue
        raw = entry.get("name_value") or ""
        for part in raw.replace("\n", " ").split():
            part = part.strip().lower()
            if not part:
                continue
            if part.startswith("*."):
                part = part[2:]
            if not re.match(r"^[a-z0-9]([a-z0-9.-]*[a-z0-9])?$", part, re.I):
                continue
            if is_subdomain_of(part, domain):
                found.add(part)

    return found


def load_wordlist(path: str) -> list[str]:
    """Загружает словарь поддоменов из файла (по одному на строку)."""
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return [line.strip().lower() for line in f if line.strip()]
    except OSError as e:
        print(f"Не удалось прочитать словарь {path}: {e}", file=sys.stderr)
        return []


def main():
    parser = argparse.ArgumentParser(
        description="Поиск поддоменов через crt.sh и опционально по словарю."
    )
    parser.add_argument(
        "domain",
        metavar="DOMAIN",
        help="Домен для поиска поддоменов (например example.com)",
    )
    parser.add_argument(
        "-o", "--output",
        metavar="FILE",
        help="Файл для сохранения списка поддоменов",
    )
    parser.add_argument(
        "-w", "--wordlist",
        metavar="FILE",
        help="Файл со списком поддоменов для перебора (по одному на строку)",
    )
    parser.add_argument(
        "--common",
        action="store_true",
        help="Добавить перебор по встроенному списку частых поддоменов",
    )
    parser.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="Только вывод поддоменов, без сообщений в stderr",
    )
    args = parser.parse_args()

    domain = normalize_domain(args.domain)
    if not domain or "." not in domain:
        print("Укажите корректный домен.", file=sys.stderr)
        sys.exit(1)

    found = set()

    if not args.quiet:
        print(f"Домен: {domain}", file=sys.stderr)
        print("Запрос к crt.sh...", file=sys.stderr)

    found |= fetch_from_crtsh(domain)

    subdomains_for_bruteforce = []
    if args.wordlist:
        subdomains_for_bruteforce.extend(load_wordlist(args.wordlist))
    if args.common:
        subdomains_for_bruteforce.extend(COMMON_SUBDOMAINS)

    if subdomains_for_bruteforce:
        seen_brute = set(subdomains_for_bruteforce)
        subdomains_for_bruteforce = list(seen_brute)
        for sub in subdomains_for_bruteforce:
            name = f"{sub}.{domain}" if sub else domain
            if is_subdomain_of(name, domain):
                found.add(name)

    result = sorted(found)

    if not args.quiet:
        print(f"Найдено поддоменов: {len(result)}", file=sys.stderr)

    for name in result:
        print(name)

    if args.output and result:
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write("\n".join(result) + "\n")
            if not args.quiet:
                print(f"Список записан в {args.output}", file=sys.stderr)
        except OSError as e:
            print(f"Ошибка записи в файл: {e}", file=sys.stderr)
            sys.exit(1)


if __name__ == "__main__":
    main()
