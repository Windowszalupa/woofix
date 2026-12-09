# woofix-iso

Сборка live-образа **Woofix OS** с KDE Plasma. Woofix: дружелюбный дистрибутив на основе [Void Linux](https://voidlinux.org). План системы: [woofix-plan](https://github.com/Windowszalupa/woofix/tree/main/docs).

Первый ISO, этап 2 плана. В образе:

- KDE Plasma на Wayland, тема «Ночь»: цветовая схема WoofixNight, иконки Papirus, шрифты Onest и JetBrains Mono, обои Woofix;
- заставка загрузки Plymouth и экран входа SDDM в цветах Woofix;
- русский язык, раскладки us/ru с переключением Alt+Shift;
- файрвол nftables: входящие закрыты;
- дополнительные настройки ядра поверх настроек Void;
- zram и earlyoom, чтобы компьютер не зависал при нехватке памяти;
- Firefox без телеметрии, Flathub в Discover;
- sshd не включён.

Оформление и настройки Woofix приходят пакетами из [woofix-packages](https://github.com/Windowszalupa/woofix/tree/main/packages). Удалённого репозитория с обновлениями этих пакетов пока нет. Систему ставит графический установщик [woofix-installer](https://github.com/Windowszalupa/woofix/tree/main/installer), ярлык «Установить Woofix» лежит на рабочем столе. Альфа: пробуй на виртуальной машине или на диске, который не жалко. Текстовый `void-installer` остался запасным вариантом, см. [docs/INSTALL.md](docs/INSTALL.md).

## Сборка

Нужен Void Linux. Сначала обычным пользователем собери пакеты woofix-packages на коммите `WOOFIX_PACKAGES_REV` из `sources.sh`, потом от root собери образ, как официальные образы Void:

```
WOOFIX_REPO=/путь/к/woofix-packages/out ./build.sh out
```

Скрипт берёт [void-mklive](https://github.com/void-linux/void-mklive) на закреплённом коммите, ставит пакеты из `packages.txt` (woofix-* из `WOOFIX_REPO`) и кладёт поверх системы файлы live-режима из `rootfs/`. На выходе ISO и файл `.sha256`.

GitHub Actions гоняет проверки (`tests/check.sh`, shellcheck) на каждый push. ISO собирается по кнопке «Run workflow» или для тега версии.

## Что где лежит

| Путь | Что это |
|---|---|
| `packages.txt`, `services.txt` | пакеты и сервисы runit в образе |
| `rootfs/` | файлы только для live-режима: текст на консоли, без блокировки экрана и сна, ярлык установщика; установщик их удаляет |
| `postsetup.sh` | шаг перед сборкой initramfs: PipeWire, кэш шрифтов |
| `sources.sh` | закреплённые коммиты void-mklive и woofix-packages |
| `artwork/splash.png` | фон меню загрузки ISO |
| `patches/mklive-woofix.patch` | правки void-mklive: имя Woofix в установщике и в имени хоста live, удаление live-настроек при установке |
| `tools/sign-iso.sh`, `docs/SIGNING.md` | подпись образа minisign и её проверка |

## Сообщество

Discord: https://discord.gg/RsvK9VAXt · Telegram: https://t.me/WoofixOS

## Лицензии

Скрипты и настройки: MIT или Apache-2.0 на выбор. Логотип и обои Woofix: CC BY-SA 4.0. Шрифты Onest и JetBrains Mono: SIL OFL 1.1, текст лицензии лежит в образе. void-mklive и `void-installer`: BSD-2-Clause, проект Void Linux.

Woofix не связан с проектом Void Linux и не одобрен им.
