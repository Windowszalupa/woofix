# Райсы: варианты оформления рабочих столов

Подборка на 07.12.2026. Звёзды и лицензии сверены через GitHub API. Скриншоты смотреть по ссылкам.

Правило для Woofix: берём **код и конфиги только со свободной лицензией** и указываем авторов. **Обои и арт из чужих райсов не берём**, у нас свои (Лапа от lapalilpup, обои Woofix). Репозитории без лицензии смотрим только ради идей.

## niri

| Что | Звёзды | Лицензия | В Void | Зачем |
|---|---|---|---|---|
| [Noctalia](https://github.com/noctalia-dev/noctalia) | 12 500 | MIT | нет, соберём | Готовая оболочка в одном пакете: панель, док, запуск программ, центр управления, уведомления, обои, экран блокировки. Поддерживает niri, настраивается через TOML |
| [Dux Shell (бывший DankMaterialShell)](https://github.com/duxlabs-dev/dux-shell) | 9 300 | MIT | нет | То же на Quickshell + Go, в стиле Material, сделан под niri |
| [Caelestia](https://github.com/caelestia-dots/shell) | 13 700 | GPL-3.0 | нет | Самый эффектный («перетекающие» панели), но сделан под Hyprland |
| [saatvik333/niri-dotfiles](https://github.com/saatvik333/niri-dotfiles) | 237 | MIT | — | Аккуратный конфиг niri + Waybar, удобный образец |

Моё предложение: **niri + Noctalia**. Одна оболочка вместо шести отдельных программ (Waybar, fuzzel, mako, swaylock, swayidle, swaybg), поэтому меньше конфигов и меньше поломок. Плюс есть палитры, так что зелёную тему Woofix сделать просто. Минус: Noctalia придётся упаковать для Void самим. Если не выйдет — запасной вариант из плана: Waybar + fuzzel + mako по образцу saatvik333.

## KDE Plasma

| Что | Звёзды | Лицензия | Зачем |
|---|---|---|---|
| [Orchis](https://github.com/vinceliuice/Orchis-theme) (GTK) + [Colloid-kde](https://github.com/vinceliuice/Colloid-kde) | 4 200 / 130 | GPL-3.0 | Спокойный современный вид, скруглённые углы, есть зелёные варианты |
| [WhiteSur-kde](https://github.com/vinceliuice/WhiteSur-kde) | 1 300 | GPL-3.0 | Похож на macOS, очень популярен у новичков |
| [Layan-kde](https://github.com/vinceliuice/Layan-kde) | 540 | GPL-3.0 | Мягкие градиенты, прозрачность |
| [Catppuccin KDE](https://github.com/catppuccin/kde) | 1 100 | MIT | Пастельные цвета; хороший образец, как устроена цветовая схема |
| [Caelestia для KDE](https://github.com/caelestia-kde/caelestia) | 1 160 | не указана точно | Только идеи |
| Sweet KDE | 260 | **без лицензии** | Только идеи, брать нельзя |

Моё предложение: своя глобальная тема **Woofix** на основе Colloid/Orchis (GPL-3.0, с указанием автора vinceliuice): наши цвета (лес #2F6041, шалфей #96B999, трава #E6EEDF), значки Papirus (есть в Void), курсор и обои свои. Светлый и тёмный варианты.

## XFCE

| Что | Звёзды | Лицензия | Зачем |
|---|---|---|---|
| [Miserable_Xfce](https://github.com/mehedirm6244/Miserable_Xfce) | 550 | **без лицензии** | Самый красивый из найденных (Tokyonight). Только идеи |
| [xfce-modern-rice](https://github.com/HAMM3REXTREME/xfce-modern-rice) | 12 | без лицензии | Простой рецепт: Colloid или adw-gtk3 + Whisker Menu + Papirus |
| [adw-gtk3](https://github.com/lassekongo83/adw-gtk3) | 2 100 | LGPL-2.1 | Тема GTK3 в стиле libadwaita, в Void нет |
| [Papirus](https://github.com/PapirusDevelopmentTeam/papirus-icon-theme) | 8 300 | GPL-3.0 | Значки, есть в Void (`papirus-icon-theme`) |

Моё предложение: тот же Orchis/Colloid, что и в KDE, чтобы все три стола выглядели одной семьёй. Панель снизу с Whisker Menu, док не нужен, лёгкие эффекты, чтобы XFCE оставался быстрым на слабых ПК.

## Что нужно от тебя

1. Посмотреть скриншоты по ссылкам и сказать, что нравится.
2. Для niri: Noctalia или классическая сборка на Waybar.
3. Для KDE: спокойный Colloid/Orchis или что-то ярче (Layan, WhiteSur).
