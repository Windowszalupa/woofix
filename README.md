![Woofix OS](docs/design/github/out/banner-woofix.png)

# Woofix OS

Woofix OS — дружелюбный дистрибутив Linux на основе [Void Linux](https://voidlinux.org) (glibc, runit): KDE Plasma, свой установщик и снимок системы перед каждым обновлением. Маскот — далматинец Лапа.

Это альфа. Ставь на виртуальную машину или на диск, который не жалко: [как поставить](iso/docs/INSTALL.md).

| Папка | Что внутри |
|---|---|
| [iso/](iso) | сборка live-образа с установщиком |
| [packages/](packages) | пакеты Woofix для xbps (шаблоны xbps-src) |
| [installer/](installer) | графический установщик (Qt 6 / QML + Python) |
| [update/](update) | обновление системы между снимками Snapper |
| [docs/](docs) | план системы, оформление, дизайн |

Загрузчик [DoggeBOOT](https://github.com/Windowszalupa/DoggeBOOT) живёт в своём репозитории.

- Сайт: https://woofix.xyz
- Discord: https://discord.gg/RsvK9VAXt
- Telegram: https://t.me/WoofixOS

## Лицензии

Код и настройки: MIT или Apache-2.0 на выбор ([LICENSE-MIT](LICENSE-MIT), [LICENSE-APACHE](LICENSE-APACHE)). Логотип, обои и текст плана: CC BY-SA 4.0. Подробности — в README каждой папки.

Woofix не связан с проектом Void Linux и не одобрен им.
