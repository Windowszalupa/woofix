# woofix-packages

Пакеты Woofix OS для xbps: шаблоны xbps-src поверх [void-packages](https://github.com/void-linux/void-packages). Из этих пакетов собирается ISO ([woofix-iso](https://github.com/Windowszalupa/woofix-iso)) и ставится система.

| Пакет | Что внутри |
|---|---|
| `woofix-base` | `os-release` Woofix, файрвол nftables, настройки ядра (sysctl), политики Firefox без телеметрии, Flathub, закрытие заставки перед экраном входа |
| `woofix-artwork` | логотип, обои Woofix и Woofix-Light, шрифты Onest и JetBrains Mono, заставка Plymouth |
| `woofix-kde` | KDE Plasma с темой Woofix Ночь: цвета, шрифты, значки Papirus, раскладка us/ru по Alt+Shift, экран входа SDDM |

## Сборка

Нужен Void Linux (или контейнер `ghcr.io/void-linux/void-glibc-full`) и обычный пользователь в группе `xbuilder`. От root xbps-src не работает.

```sh
./build.sh out                  # все пакеты
./build.sh out woofix-base      # один пакет
```

Скрипт берёт void-packages с коммита из `sources.sh`, кладёт туда наши шаблоны и собирает. В `out/` получается локальный репозиторий: `.xbps` и `x86_64-repodata`. Подключить его можно так: `xbps-install -R out woofix-kde`.

Быстрые проверки перед сборкой: `tests/check.sh` (нужны xtools, nft, python3).

## Как устроен os-release

`/usr/lib/os-release` принадлежит пакету Void `base-files`. `woofix-base` кладёт свой файл в `/usr/share/woofix/os-release` и копирует его поверх при установке. Строка `preserve=/usr/lib/os-release` в `/usr/share/xbps.d/10-woofix.conf` не даёт обновлению `base-files` вернуть файл Void. Если удалить `woofix-base`, файл Void возвращается командой `xbps-install -f base-files`.

## Лицензии

Скрипты, настройки и тема Plymouth: MIT или Apache-2.0 на выбор (`LICENSE-MIT`, `LICENSE-APACHE`). Логотип и обои Woofix: CC BY-SA 4.0. Шрифты Onest и JetBrains Mono: SIL Open Font License 1.1, берутся из [google/fonts](https://github.com/google/fonts) с проверкой sha256. Основа: [Void Linux](https://voidlinux.org).
