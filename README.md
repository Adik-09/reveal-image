# 🕹️ REVEAL BATTLE

![Vibe Coded](https://img.shields.io/badge/Vibe-Coded-blueviolet?style=for-the-badge&logo=visual-studio-code)
![Multiplayer](https://img.shields.io/badge/Multiplayer-Realtime-orange?style=for-the-badge)
![Tech Stack](https://img.shields.io/badge/Stack-Django_%7C_React-green?style=for-the-badge)

**Reveal Battle** is a high-octane, real-time multiplayer image guessing game. Players battle across multiple rounds to identify a hidden image revealed tile-by-tile. It’s not just about speed—it’s about strategy, sabotage, and survival.

> [!NOTE]
> This project was **vibe coded** with precision, blending modern web modularity with a retro-arcade aesthetic.

---

## 🚀 Key Features

- **Real-time Arena**: Powered by Django Channels and WebSockets for sub-100ms latency.
- **The Marketplace**: Earn points by guessing correctly, then spend them in the shop.
- **Sabotage System**: Deploy power-ups like **Rotate**, **Blur**, **Flash**, or **1 Chance** to disrupt your opponents.
- **Arcade Aesthetic**: A custom-built UI with vibrant "funky" colors, smooth transitions, and modular CSS architecture.
- **Adaptive Difficulty**: The game revealed tiles and provides hints dynamically based on player performance.

---

## 🛠️ Tech Stack

### Backend
- **Framework**: Django 5.1
- **Real-time**: Django Channels (WebSockets)
- **State Engine**: Redis (Single source of truth for game state)
- **Database**: PostgreSQL (Persistent player data/images)
- **Processing**: Pillow & Cloudinary (Dynamic image tiling)

### Frontend
- **Library**: React 18
- **Build Tool**: Vite
- **Styling**: Modular Vanilla CSS (Arcade Design System)
- **State Management**: React Context + Reducers

---

## 📦 Getting Started

The easiest way to run the battlezone is using **Docker**.

### Prerequisites
- Docker & Docker Compose
- A Cloudinary account (for image hosting)

### 1. Configure Environment
Create a `.env` file in the `backend/` directory:

```env
DJANGO_SECRET_KEY=your-secret-key
DJANGO_ENV=local
DATABASE_URL=postgres://admin:adminpass@postgres:5432/revealdb
REDIS_URL=redis://redis:6379/0
CLOUDINARY_URL=cloudinary://your_api_key:your_api_secret@your_cloud_name
```

### 2. Launch the Battle
From the root directory:

```bash
docker-compose up --build
```

- **Frontend**: `http://localhost:5173`
- **Backend API**: `http://localhost:8000`
- **Admin Panel**: `http://localhost:8000/admin` (Default: `admin` / `adminpass`)

---

## 🎨 Modular Architecture

The project follows a strict modular philosophy. The frontend's monolithic CSS was refactored into component-scoped modules:

- `HomePage.css`
- `Game.css`
- `Lobby.css`
- `TileGrid.css`
- ... and more.

This ensures the "vibe" remains consistent while making the UI extremely easy to extend.

---

## 📜 License

Handcrafted with chaos. Feel free to fork and build your own battlezone.
