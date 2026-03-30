# 📌 BoardHub Bot

<div align="center">

**Telegram-бот для приёма и модерации объявлений в группе**

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![aiogram](https://img.shields.io/badge/aiogram-3.x-26A5E4?style=for-the-badge&logo=telegram&logoColor=white)](https://aiogram.dev)
[![SQLite](https://img.shields.io/badge/SQLite-3-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://sqlite.org)
[![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)](LICENSE)

</div>

---

## 🚀 Возможности

| Функция | Описание |
|---------|----------|
| 📝 **Многошаговое создание** | Город → тип → категория → медиа → текст → телефон |
| 📞 **Контакт** | Поделиться номером, ввести вручную или пропустить |
| 🖼 **Медиагруппы** | До 10 фото/видео в одном объявлении |
| 👀 **Предпросмотр** | Показ готового объявления перед отправкой |
| ✅ **Модерация** | Админ принимает / отклоняет / банит автора |
| 📢 **Публикация** | В группу или тему форума с кнопкой «Разместить объявление» |
| 🛡 **Антиспам** | Кулдаун 5 мин + детект дублей по хэшу |
| 📊 **Статистика** | Для админов: всего / одобрено / на модерации / отклонено |

## 📋 Команды

<details>
<summary><b>Для пользователей</b></summary>

| Команда | Описание |
|---------|----------|
| `/start` | Приветствие и меню |
| `/new` | Создать новое объявление |
| `/my` | Мои объявления и их статус |
| `/help` | Инструкция по использованию |
| `/cancel` | Отменить создание |

</details>

<details>
<summary><b>Для админов</b></summary>

| Команда | Описание |
|---------|----------|
| `/setgroup` | Выбрать группу для публикации |
| `/settopic` | Установить тему (писать в нужной теме) |
| `/pending` | Объявления на модерации |
| `/stats` | Статистика |
| `/ban <id>` | Забанить пользователя |
| `/unban <id>` | Разбанить пользователя |

</details>

## ⚡ Быстрый старт

```bash
# Клонировать репозиторий
git clone https://github.com/chika497111-cloud/boardhub-bot.git
cd boardhub-bot

# Установить зависимости
pip install -r requirements.txt

# Настроить
cp .env.example .env
# Отредактировать .env — вписать токен и ID админа

# Запустить
python bot.py
```

## ⚙️ Настройка

Создайте файл `.env`:

```env
BOT_TOKEN=your_bot_token_here
ADMIN_IDS=123456789
```

| Переменная | Описание |
|-----------|----------|
| `BOT_TOKEN` | Токен от [@BotFather](https://t.me/BotFather) |
| `ADMIN_IDS` | Telegram ID админов через запятую |

> **Группа и тема** настраиваются через бота: добавьте бота в группу → `/setgroup` → `/settopic`

## 🏗 Структура

```
boardhub-bot/
├── bot.py                 # Точка входа
├── config.py              # Конфигурация
├── database.py            # SQLite (aiosqlite)
├── handlers/
│   ├── start.py           # /start, /help, /stats
│   ├── create_ad.py       # Создание объявления (FSM)
│   ├── moderation.py      # Модерация объявлений
│   └── setup.py           # Настройка группы и темы
├── keyboards/
│   ├── inline.py          # Inline-клавиатуры
│   └── reply.py           # Reply-клавиатуры
├── requirements.txt
└── .env.example
```

## 🔄 Как это работает

```
Пользователь          Бот                    Админ              Группа
     │                  │                      │                  │
     │── /new ─────────>│                      │                  │
     │<── город? ───────│                      │                  │
     │── выбор ────────>│                      │                  │
     │<── тип? ─────────│                      │                  │
     │── выбор ────────>│                      │                  │
     │     ...          │                      │                  │
     │<── превью ───────│                      │                  │
     │── подтвердить ──>│                      │                  │
     │<── на модерации──│── уведомление ──────>│                  │
     │                  │<── ✅ принять ───────│                  │
     │<── одобрено! ────│── публикация ───────────────────────────>│
```

## 📄 Лицензия

MIT
