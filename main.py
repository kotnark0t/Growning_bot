import asyncio
import json
import random
import sqlite3
from datetime import datetime, timedelta
from typing import Optional
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiohttp import web
import aiosqlite
import os

# --- КОНФИГУРАЦИЯ ---
BOT_TOKEN = "8642653545:AAHmksB7T1eUKDjmfF45mapoOWao5-Gr1WY"
WEBAPP_HOST = "localhost"
WEBAPP_PORT = 8080
WEBAPP_URL = "https://hydration-large-unthawed.ngrok-free.dev"

# РАСТЕНИЯ
PLANTS = {
    "clover": {"name": "Клевер", "seed_price": 10, "growth_time": 30, "income": 25, "rarity": "common", "emoji": "🍀",
               "type": "plant", "color": "#7CB342", "exp": 5},
    "sunflower": {"name": "Подсолнух", "seed_price": 50, "growth_time": 60, "income": 80, "rarity": "common",
                  "emoji": "🌻", "type": "plant", "color": "#F4B400", "exp": 10},
    "rose": {"name": "Роза", "seed_price": 150, "growth_time": 120, "income": 200, "rarity": "rare", "emoji": "🌹",
             "type": "plant", "color": "#E91E63", "exp": 20},
    "orchid": {"name": "Орхидея", "seed_price": 400, "growth_time": 240, "income": 600, "rarity": "rare", "emoji": "🌸",
               "type": "plant", "color": "#9C27B0", "exp": 30},
    "lotus": {"name": "Лотос", "seed_price": 1200, "growth_time": 480, "income": 1800, "rarity": "epic", "emoji": "🪷",
              "type": "plant", "color": "#03A9F4", "exp": 50},
    "dragonflower": {"name": "Драконий цветок", "seed_price": 5000, "growth_time": 900, "income": 8000,
                     "rarity": "legendary", "emoji": "🐉", "type": "plant", "color": "#FF5722", "exp": 100},
    "moonflower": {"name": "Лунный цветок", "seed_price": 10000, "growth_time": 1200, "income": 15000,
                   "rarity": "mythical", "emoji": "🌙", "type": "plant", "color": "#673AB7", "exp": 200},
}

# ДЕРЕВЬЯ
TREES = {
    "apple": {"name": "Яблоня", "seed_price": 300, "growth_time": 900, "income": 500, "rarity": "common", "emoji": "🍎",
              "type": "tree", "color": "#FF5252", "exp": 30},
    "cherry": {"name": "Вишня", "seed_price": 800, "growth_time": 1500, "income": 1200, "rarity": "rare", "emoji": "🍒",
               "type": "tree", "color": "#D32F2F", "exp": 50},
    "peach": {"name": "Персик", "seed_price": 2000, "growth_time": 2400, "income": 3000, "rarity": "epic", "emoji": "🍑",
              "type": "tree", "color": "#FF9800", "exp": 80},
    "golden": {"name": "Золотая яблоня", "seed_price": 8000, "growth_time": 4200, "income": 15000,
               "rarity": "legendary", "emoji": "✨🍎", "type": "tree", "color": "#FFD700", "exp": 150},
    "dragon": {"name": "Драконье дерево", "seed_price": 20000, "growth_time": 7200, "income": 50000,
               "rarity": "mythical", "emoji": "🐉🌳", "type": "tree", "color": "#FF4444", "exp": 300},
    "wishing": {"name": "Дерево желаний", "seed_price": 50000, "growth_time": 14400, "income": 150000,
                "rarity": "mythical", "emoji": "✨🌳", "type": "tree", "color": "#E040FB", "exp": 500},
}

# ДОСТИЖЕНИЯ
ACHIEVEMENTS = {
    "first_harvest": {"name": "🎉 Первый урожай", "desc": "Собери свой первый урожай", "reward": 50, "target": 1,
                      "type": "harvest"},
    "harvest_10": {"name": "🌾 Опытный фермер", "desc": "Собери 10 урожаев", "reward": 200, "target": 10,
                   "type": "harvest"},
    "harvest_50": {"name": "🏆 Мастер-садовод", "desc": "Собери 50 урожаев", "reward": 1000, "target": 50,
                   "type": "harvest"},
    "tree_lover": {"name": "🌳 Лесничий", "desc": "Собери 5 деревьев", "reward": 500, "target": 5,
                   "type": "tree_harvest"},
    "collector": {"name": "📚 Коллекционер", "desc": "Собери 10 разных растений", "reward": 1500, "target": 10,
                  "type": "collection"},
    "rich": {"name": "💰 Миллионер", "desc": "Накопи 10000 лепестков", "reward": 2000, "target": 10000,
             "type": "wealth"},
    "tree_master": {"name": "✨ Повелитель деревьев", "desc": "Посади мифическое дерево", "reward": 5000, "target": 1,
                    "type": "mythical_tree"},
    "legendary_farmer": {"name": "⭐ Легендарный фермер", "desc": "Собери легендарное растение", "reward": 3000,
                         "target": 1, "type": "legendary_harvest"},
}

# ЕЖЕДНЕВНЫЕ ЗАДАНИЯ
DAILY_QUESTS = [
    {"id": "harvest_3", "name": "🌾 Собери урожай", "target": 3, "reward": 200,
     "desc": "Собери 3 любых растения/дерева"},
    {"id": "plant_3", "name": "🌱 Посади семена", "target": 3, "reward": 150, "desc": "Посади 3 семени"},
    {"id": "spend_500", "name": "💰 Потрать лепестки", "target": 500, "reward": 250, "desc": "Потрать 500 лепестков"},
    {"id": "harvest_tree", "name": "🌳 Собери дерево", "target": 1, "reward": 300, "desc": "Собери урожай с дерева"},
]

# ========== HTML СТРАНИЦА ==========
HTML_PAGE = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no, viewport-fit=cover">
    <title>🌿 Лесная Легенда</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; user-select: none; }

        body {
            background: linear-gradient(135deg, #0a2e1a 0%, #0a1a0a 100%);
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            height: 100vh;
            overflow: hidden;
            color: #e8f0e8;
        }

        .app {
            height: 100vh;
            display: flex;
            flex-direction: column;
            max-width: 500px;
            margin: 0 auto;
            background: rgba(20, 30, 15, 0.92);
            backdrop-filter: blur(16px);
        }

        .header {
            padding: 16px;
            background: rgba(0, 20, 0, 0.7);
            border-bottom: 2px solid #7cb342;
            flex-shrink: 0;
        }

        .stats {
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .balance {
            display: flex;
            align-items: center;
            gap: 8px;
            background: rgba(30, 50, 20, 0.9);
            padding: 8px 20px;
            border-radius: 60px;
            border-left: 3px solid #ffd700;
            box-shadow: 0 2px 8px rgba(0,0,0,0.3);
            animation: glow 2s infinite;
        }

        @keyframes glow {
            0%, 100% { box-shadow: 0 0 5px #ffd700; }
            50% { box-shadow: 0 0 15px #ffd700; }
        }

        .balance span:first-child { font-size: 24px; filter: drop-shadow(0 0 3px gold); }
        .balance span:last-child {
            font-size: 26px;
            font-weight: 800;
            background: linear-gradient(135deg, #fff, #ffd700);
            -webkit-background-clip: text;
            background-clip: text;
            color: transparent;
        }

        .level-badge {
            background: linear-gradient(135deg, #2a4a2a, #1a3a1a);
            padding: 6px 16px;
            border-radius: 40px;
            font-weight: bold;
            font-size: 14px;
            display: flex;
            align-items: center;
            gap: 6px;
            border: 1px solid #ffd700;
        }

        .type-switch {
            display: flex;
            gap: 12px;
            margin: 12px 16px;
            background: rgba(0,20,0,0.6);
            border-radius: 60px;
            padding: 4px;
            flex-shrink: 0;
        }

        .type-btn {
            flex: 1;
            padding: 10px;
            font-size: 14px;
            background: rgba(255,255,255,0.1);
            border: none;
            border-radius: 60px;
            color: #e8f0e8;
            cursor: pointer;
            font-weight: bold;
            transition: all 0.3s;
        }

        .type-btn.active-type {
            background: #7cb342;
            color: #0a2e1a;
            box-shadow: 0 0 10px #7cb342;
        }

        .beds-info {
            display: flex;
            justify-content: space-between;
            padding: 0 16px 12px;
            font-size: 11px;
            color: #a5d6a7;
            flex-shrink: 0;
        }

        .content-panel {
            flex: 1;
            overflow-y: auto;
            padding: 16px;
            display: none;
        }

        .content-panel.active {
            display: block;
            animation: fadeIn 0.3s ease;
        }

        @keyframes fadeIn {
            from { opacity: 0; transform: translateX(20px); }
            to { opacity: 1; transform: translateX(0); }
        }

        .garden-container {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            min-height: 100%;
        }

        .garden-slot {
            background: linear-gradient(135deg, #2d4a2d, #1a3a1a);
            border-radius: 50px;
            padding: 25px 20px;
            text-align: center;
            width: 100%;
            max-width: 320px;
            margin: 0 auto;
            border: 2px solid #7cb342;
            box-shadow: 0 8px 25px rgba(0,0,0,0.4);
        }

        .tree-slot {
            border-color: #ff8f00;
            background: linear-gradient(135deg, #3a2a1a, #2a1a0a);
        }

        .plant-emoji {
            font-size: 100px;
            margin: 15px 0;
            filter: drop-shadow(0 5px 10px rgba(0,0,0,0.3));
            animation: float 3s ease-in-out infinite;
        }

        @keyframes float {
            0%, 100% { transform: translateY(0px); }
            50% { transform: translateY(-10px); }
        }

        .plant-name {
            font-size: 26px;
            font-weight: bold;
            background: linear-gradient(135deg, #fff, #a5d6a7);
            -webkit-background-clip: text;
            background-clip: text;
            color: transparent;
            margin-bottom: 16px;
        }

        .timer-text {
            font-family: monospace;
            font-size: 22px;
            font-weight: bold;
            background: #0a2a0a;
            display: inline-block;
            padding: 8px 20px;
            border-radius: 60px;
            color: #ffd966;
            margin: 12px 0;
            letter-spacing: 2px;
        }

        button {
            background: linear-gradient(95deg, #4a6a3a, #2a4a2a);
            border: none;
            color: white;
            font-weight: bold;
            padding: 12px 24px;
            border-radius: 60px;
            font-size: 18px;
            cursor: pointer;
            border: 1px solid #7cb342;
            transition: all 0.2s;
            width: 100%;
        }

        button:hover { transform: scale(1.02); filter: brightness(1.1); }
        button:active { transform: scale(0.97); }
        button:disabled { opacity: 0.5; cursor: not-allowed; }

        .harvest-btn {
            background: linear-gradient(95deg, #7cb342, #5a8a2a);
            border-color: #ffd966;
        }

        .bottom-nav {
            display: flex;
            background: rgba(0, 15, 0, 0.9);
            border-top: 1px solid #7cb342;
            padding: 6px 0;
            flex-shrink: 0;
        }

        .nav-btn {
            flex: 1;
            background: transparent;
            border: none;
            padding: 12px 0;
            font-size: 12px;
            border-radius: 0;
            margin: 0;
            width: auto;
            transition: all 0.3s;
        }

        .nav-btn.active {
            color: #ffd700;
            border-top: 2px solid #ffd700;
            background: rgba(255,215,0,0.15);
        }

        .shop-category {
            display: flex;
            gap: 8px;
            margin-bottom: 16px;
            background: rgba(0,20,0,0.5);
            border-radius: 60px;
            padding: 4px;
        }

        .category-btn {
            flex: 1;
            padding: 10px;
            font-size: 12px;
            background: rgba(255,255,255,0.1);
            margin: 0;
            border-radius: 60px;
            width: auto;
        }

        .category-btn.active-cat {
            background: #ff9800;
            color: #1a1a1a;
        }

        .shop-grid {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 12px;
            margin-bottom: 20px;
        }

        .shop-item {
            background: rgba(30, 50, 20, 0.95);
            border-radius: 20px;
            padding: 12px;
            text-align: center;
            border: 1px solid #7cb342;
        }

        .item-emoji { font-size: 44px; margin: 5px 0; }
        .item-name { font-weight: bold; font-size: 13px; }
        .item-desc { font-size: 10px; color: #a5d6a7; margin: 4px 0; }
        .item-price { font-size: 15px; font-weight: bold; color: #ffd700; margin: 8px 0; }

        .buy-btn {
            background: #ff9800;
            padding: 6px 12px;
            font-size: 11px;
            width: 100%;
            color: #000;
            border: none;
        }

        .beds-list { display: flex; flex-direction: column; gap: 12px; }

        .bed-item {
            background: rgba(30, 50, 20, 0.95);
            border-radius: 20px;
            padding: 16px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            border: 1px solid #7cb342;
        }

        .achievement-list { display: flex; flex-direction: column; gap: 12px; }

        .achievement-item {
            background: rgba(30, 50, 20, 0.95);
            border-radius: 20px;
            padding: 16px;
            border: 1px solid #ffd700;
            transition: all 0.3s;
        }

        .achievement-item.unlocked {
            background: linear-gradient(135deg, #3a6a3a, #2a5a2a);
            border-color: #ffd700;
            box-shadow: 0 0 10px rgba(255,215,0,0.3);
        }

        .achievement-name { font-weight: bold; font-size: 16px; margin-bottom: 8px; }
        .achievement-desc { font-size: 12px; color: #a5d6a7; margin-bottom: 8px; }
        .achievement-reward { font-size: 12px; color: #ffd700; }

        .quest-list { display: flex; flex-direction: column; gap: 12px; }

        .quest-item {
            background: rgba(30, 50, 20, 0.95);
            border-radius: 20px;
            padding: 16px;
            border: 1px solid #7cb342;
        }

        .quest-name { font-weight: bold; font-size: 16px; margin-bottom: 8px; }
        .quest-desc { font-size: 12px; color: #a5d6a7; margin-bottom: 8px; }
        .quest-progress { font-size: 14px; color: #ffd700; margin: 8px 0; }

        .claim-btn {
            background: #ff9800;
            padding: 8px 16px;
            font-size: 14px;
            margin-top: 8px;
            color: #000;
            width: auto;
        }

        .trader-card {
            background: linear-gradient(135deg, #2a3a1a, #1a2a0a);
            border-radius: 30px;
            padding: 20px;
            text-align: center;
            border: 2px solid #ffd700;
            margin-bottom: 20px;
        }

        .trader-emoji { font-size: 60px; margin: 10px 0; animation: bounce 1s infinite; }

        @keyframes bounce {
            0%, 100% { transform: translateY(0); }
            50% { transform: translateY(-5px); }
        }

        .sell-item {
            background: rgba(50, 70, 30, 0.95);
            border-radius: 20px;
            padding: 15px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 10px;
        }

        .modal {
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0,0,0,0.95);
            z-index: 2000;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 20px;
        }

        .modal-content {
            background: linear-gradient(135deg, #1a3a1a, #0a2a0a);
            border-radius: 40px;
            padding: 24px;
            width: 100%;
            max-width: 320px;
            border: 2px solid #7cb342;
            max-height: 80vh;
            overflow-y: auto;
        }

        .modal-title { font-size: 22px; text-align: center; margin-bottom: 20px; }

        .plant-option {
            background: #2a4a2a;
            margin: 10px 0;
            padding: 15px;
            border-radius: 60px;
            display: flex;
            align-items: center;
            gap: 12px;
            cursor: pointer;
        }

        .close-modal { background: #333; margin-top: 20px; }

        .progress-bar {
            width: 100%;
            height: 6px;
            background: #1a3a1a;
            border-radius: 3px;
            overflow: hidden;
            margin-top: 10px;
        }

        .progress-fill {
            height: 100%;
            background: linear-gradient(90deg, #7cb342, #ffd700);
            border-radius: 3px;
            transition: width 0.3s ease;
        }

        .toast {
            position: fixed;
            bottom: 80px;
            left: 50%;
            transform: translateX(-50%);
            background: rgba(30, 50, 20, 0.95);
            backdrop-filter: blur(12px);
            border: 1px solid #ffd700;
            border-radius: 60px;
            padding: 12px 24px;
            color: #ffd700;
            font-weight: bold;
            display: none;
            z-index: 1000;
            font-size: 14px;
            white-space: nowrap;
        }

        ::-webkit-scrollbar { width: 4px; }
        ::-webkit-scrollbar-track { background: #1a3a1a; border-radius: 4px; }
        ::-webkit-scrollbar-thumb { background: #7cb342; border-radius: 4px; }

        .rarity-title {
            font-size: 14px;
            font-weight: bold;
            padding: 6px 12px;
            border-radius: 30px;
            display: inline-block;
            margin-bottom: 12px;
        }
        .rarity-common { background: #7cb342; color: #1a3a1a; }
        .rarity-rare { background: #2196f3; }
        .rarity-epic { background: #9c27b0; }
        .rarity-legendary { background: #ff9800; }
        .rarity-mythical { background: #f44336; }
    </style>
</head>
<body>
<div class="app">
    <div class="header">
        <div class="stats">
            <div class="balance"><span>🍃</span><span id="petals">100</span></div>
            <div class="level-badge">🌟 ур. <span id="level">1</span></div>
        </div>
    </div>

    <div class="type-switch">
        <button class="type-btn" data-type="plant">🌱 Растения</button>
        <button class="type-btn" data-type="tree">🌳 Деревья</button>
    </div>

    <div class="beds-info">
        <span>🌿 Грядок: <span id="bedsCountPlant">0</span>/4</span>
        <span>🌲 Участков: <span id="bedsCountTree">0</span>/4</span>
        <span>🎒 Семян: <span id="seedCount">0</span></span>
    </div>

    <div id="gardenPanel" class="content-panel active">
        <div class="garden-container">
            <div class="garden-slot" id="gardenSlot">
                <div class="plant-emoji" id="plantEmoji">🌑</div>
                <div class="plant-name" id="plantName">Пусто</div>
                <div id="timerArea"></div>
                <div class="progress-bar" id="progressBar" style="display:none">
                    <div class="progress-fill" id="progressFill" style="width:0%"></div>
                </div>
                <button id="actionBtn">🌱 ПОСАДИТЬ</button>
            </div>
        </div>
    </div>

    <div id="shopPanel" class="content-panel">
        <div class="shop-category">
            <button class="category-btn" data-cat="beds">🏠 Грядки</button>
            <button class="category-btn" data-cat="plants">🌱 Семена</button>
            <button class="category-btn" data-cat="trees">🌳 Саженцы</button>
        </div>
        <div id="shopList">Загрузка...</div>
    </div>

    <div id="questsPanel" class="content-panel">
        <div id="questsList">Загрузка...</div>
    </div>

    <div id="achievementsPanel" class="content-panel">
        <div id="achievementsList">Загрузка...</div>
    </div>

    <div id="traderPanel" class="content-panel">
        <div class="trader-card">
            <div class="trader-emoji">🦊</div>
            <div class="plant-name">Лесной Скупщик</div>
            <div style="font-size:12px; margin:8px 0">Покупает свежий урожай!</div>
        </div>
        <div id="traderList">Загрузка...</div>
    </div>

    <div class="bottom-nav">
        <button class="nav-btn active" data-view="garden">🌾 Сад</button>
        <button class="nav-btn" data-view="shop">🛒 Магазин</button>
        <button class="nav-btn" data-view="quests">📜 Задания</button>
        <button class="nav-btn" data-view="achievements">🏆 Достиж.</button>
        <button class="nav-btn" data-view="trader">🦊 Скупщик</button>
    </div>
</div>
<div id="toast" class="toast"></div>

<script>
    let userId = 1;
    let currentType = 'plant';
    let currentCategory = 'beds';
    let gameData = { 
        petals: 100, level: 1, exp: 0,
        plant_beds: 1, tree_beds: 1,
        plant_garden: null, tree_garden: null,
        seeds: {},
        quests: {},
        achievements: {},
        current_harvest: {},
        stats: { total_harvest: 0, tree_harvest: 0, total_spent: 0 }
    };

    const plantsCatalog = {
        "clover": { name: "Клевер", emoji: "🍀", seed_price: 10, growth_time: 30, income: 25, rarity: "common", type: "plant", exp: 5 },
        "sunflower": { name: "Подсолнух", emoji: "🌻", seed_price: 50, growth_time: 60, income: 80, rarity: "common", type: "plant", exp: 10 },
        "rose": { name: "Роза", emoji: "🌹", seed_price: 150, growth_time: 120, income: 200, rarity: "rare", type: "plant", exp: 20 },
        "orchid": { name: "Орхидея", emoji: "🌸", seed_price: 400, growth_time: 240, income: 600, rarity: "rare", type: "plant", exp: 30 },
        "lotus": { name: "Лотос", emoji: "🪷", seed_price: 1200, growth_time: 480, income: 1800, rarity: "epic", type: "plant", exp: 50 },
        "dragonflower": { name: "Драконий цветок", emoji: "🐉", seed_price: 5000, growth_time: 900, income: 8000, rarity: "legendary", type: "plant", exp: 100 },
        "moonflower": { name: "Лунный цветок", emoji: "🌙", seed_price: 10000, growth_time: 1200, income: 15000, rarity: "mythical", type: "plant", exp: 200 },
        "apple": { name: "Яблоня", emoji: "🍎", seed_price: 300, growth_time: 900, income: 500, rarity: "common", type: "tree", exp: 30 },
        "cherry": { name: "Вишня", emoji: "🍒", seed_price: 800, growth_time: 1500, income: 1200, rarity: "rare", type: "tree", exp: 50 },
        "peach": { name: "Персик", emoji: "🍑", seed_price: 2000, growth_time: 2400, income: 3000, rarity: "epic", type: "tree", exp: 80 },
        "golden": { name: "Золотая яблоня", emoji: "✨🍎", seed_price: 8000, growth_time: 4200, income: 15000, rarity: "legendary", type: "tree", exp: 150 },
        "dragon": { name: "Драконье дерево", emoji: "🐉🌳", seed_price: 20000, growth_time: 7200, income: 50000, rarity: "mythical", type: "tree", exp: 300 },
        "wishing": { name: "Дерево желаний", emoji: "✨🌳", seed_price: 50000, growth_time: 14400, income: 150000, rarity: "mythical", type: "tree", exp: 500 }
    };

    async function apiCall(action, data = {}) {
        try {
            const response = await fetch('/api', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ user_id: userId, action, ...data })
            });
            return await response.json();
        } catch(e) {
            showToast('⚠️ Ошибка');
            return null;
        }
    }

    async function loadGameData() {
        const result = await apiCall('get_data');
        if (result && !result.error) {
            gameData = result;
            document.getElementById('petals').innerHTML = gameData.petals;
            document.getElementById('level').innerHTML = gameData.level;
            document.getElementById('bedsCountPlant').innerHTML = gameData.plant_beds;
            document.getElementById('bedsCountTree').innerHTML = gameData.tree_beds;

            let totalSeeds = 0;
            for (let count of Object.values(gameData.seeds)) totalSeeds += count;
            document.getElementById('seedCount').innerHTML = totalSeeds;

            updateGardenView();
        }
    }

    function updateGardenView() {
        const slot = currentType === 'plant' ? gameData.plant_garden : gameData.tree_garden;
        const plantEmoji = document.getElementById('plantEmoji');
        const plantName = document.getElementById('plantName');
        const timerArea = document.getElementById('timerArea');
        const actionBtn = document.getElementById('actionBtn');
        const gardenSlot = document.getElementById('gardenSlot');
        const progressBar = document.getElementById('progressBar');
        const progressFill = document.getElementById('progressFill');

        if (currentType === 'tree') {
            gardenSlot.classList.add('tree-slot');
        } else {
            gardenSlot.classList.remove('tree-slot');
        }

        if (slot && slot.item_id) {
            const plant = plantsCatalog[slot.item_id];
            plantEmoji.innerHTML = plant.emoji;
            plantName.innerHTML = plant.name;

            if (slot.remaining_time > 0) {
                let hours = Math.floor(slot.remaining_time / 3600);
                let mins = Math.floor((slot.remaining_time % 3600) / 60);
                let secs = slot.remaining_time % 60;
                let timeStr = hours > 0 ? `${hours}ч ${mins}м` : mins > 0 ? `${mins}м ${secs}с` : `${secs}с`;
                timerArea.innerHTML = `<div class="timer-text">⏰ ${timeStr}</div>`;

                let totalTime = plant.growth_time;
                let elapsed = totalTime - slot.remaining_time;
                let percent = (elapsed / totalTime) * 100;
                progressBar.style.display = 'block';
                progressFill.style.width = percent + '%';

                actionBtn.innerHTML = '🌿 РАСТЕТ';
                actionBtn.disabled = true;
                actionBtn.classList.remove('harvest-btn');
            } else {
                timerArea.innerHTML = `<div class="timer-text">✨ СОЗРЕЛО!</div>`;
                progressBar.style.display = 'none';
                actionBtn.innerHTML = '🍃 СОБРАТЬ';
                actionBtn.disabled = false;
                actionBtn.classList.add('harvest-btn');
                actionBtn.onclick = () => harvestPlant();
            }
        } else {
            plantEmoji.innerHTML = currentType === 'plant' ? '🌱' : '🌲';
            plantName.innerHTML = currentType === 'plant' ? 'Пустая грядка' : 'Пустой участок';
            timerArea.innerHTML = '';
            progressBar.style.display = 'none';
            actionBtn.innerHTML = currentType === 'plant' ? '🌱 ПОСАДИТЬ' : '🌳 ПОСАДИТЬ';
            actionBtn.disabled = false;
            actionBtn.classList.remove('harvest-btn');
            actionBtn.onclick = () => showSeedModal();
        }
    }

    function showSeedModal() {
        const seeds = [];
        for (const [id, count] of Object.entries(gameData.seeds)) {
            const plant = plantsCatalog[id];
            if (plant && plant.type === currentType && count > 0) {
                seeds.push({id, name: plant.name, emoji: plant.emoji});
            }
        }

        const modal = document.createElement('div');
        modal.className = 'modal';
        let seedsHtml = seeds.length === 0 ? '<div style="text-align:center;padding:20px;">🏪 Нет семян! Купите в магазине</div>' : '';

        for (let seed of seeds) {
            seedsHtml += `<div class="plant-option" data-seed="${seed.id}">
                <span style="font-size:32px">${seed.emoji}</span>
                <span style="font-size:16px">${seed.name}</span>
            </div>`;
        }

        modal.innerHTML = `
            <div class="modal-content">
                <div class="modal-title">🎒 Выбери семена</div>
                ${seedsHtml}
                <button class="close-modal">❌ Отмена</button>
            </div>
        `;

        modal.querySelectorAll('.plant-option').forEach(opt => {
            opt.onclick = () => {
                const seedId = opt.dataset.seed;
                modal.remove();
                plantSeed(seedId);
            };
        });
        modal.querySelector('.close-modal').onclick = () => modal.remove();
        document.body.appendChild(modal);
    }

    async function plantSeed(itemId) {
        const result = await apiCall('plant', { item_id: itemId, type: currentType });
        if (result && result.success) {
            showToast(currentType === 'plant' ? '🌱 Семя посажено!' : '🌳 Саженец посажен!');
            loadGameData();
        } else {
            showToast(result?.error || 'Ошибка');
        }
    }

    async function harvestPlant() {
        const result = await apiCall('harvest', { type: currentType });
        if (result && result.success) {
            showToast(`🍃 +${result.income} лепестков! ${result.exp_reward ? `+${result.exp_reward} опыта` : ''}`);
            if (result.achievement) showToast(`🏆 Достижение: ${result.achievement}!`);
            loadGameData();
            renderAchievements();
        } else {
            showToast(result?.error || 'Ошибка');
        }
    }

    async function buyBedForType(type) {
        const result = await apiCall('buy_bed', { type: type });
        if (result && result.success) {
            showToast(type === 'plant' ? '🌿 Новая грядка!' : '🌲 Новый участок!');
            loadGameData();
            if (currentCategory === 'beds') renderShop();
        } else {
            showToast(result?.error || 'Не хватает лепестков');
        }
    }

    async function buySeed(itemId, type) {
        const result = await apiCall('buy_seed', { item_id: itemId, type: type });
        if (result && result.success) {
            showToast(`🎒 Куплено: ${plantsCatalog[itemId].name}`);
            loadGameData();
            if (type === 'plant' && currentCategory === 'plants') renderShop();
            if (type === 'tree' && currentCategory === 'trees') renderShop();
        } else {
            showToast(result?.error || 'Не хватает лепестков');
        }
    }

    async function claimQuest(questId) {
        const result = await apiCall('claim_quest', { quest_id: questId });
        if (result && result.success) {
            showToast(`📜 +${result.reward} лепестков!`);
            loadGameData();
            renderQuests();
        } else {
            showToast(result?.error || 'Задание ещё не выполнено');
        }
    }

    async function claimAchievement(achievementId) {
        const result = await apiCall('claim_achievement', { achievement_id: achievementId });
        if (result && result.success) {
            showToast(`🏆 +${result.reward} лепестков! Достижение получено!`);
            loadGameData();
            renderAchievements();
        } else {
            showToast(result?.error || 'Достижение ещё не открыто');
        }
    }

    async function sellToTrader() {
        const result = await apiCall('sell_all');
        if (result && result.success) {
            showToast(`🦊 +${result.total} лепестков!`);
            loadGameData();
            renderTrader();
        } else {
            showToast(result?.error || 'Нет урожая');
        }
    }

    async function renderShop() {
        const shopList = document.getElementById('shopList');
        if (currentCategory === 'beds') {
            const plantBedsNeeded = 4 - gameData.plant_beds;
            const treeBedsNeeded = 4 - gameData.tree_beds;
            let html = '<div class="beds-list">';
            if (plantBedsNeeded > 0) {
                html += `<div class="bed-item"><div><div class="item-name">🌱 Грядка</div><div class="item-desc">+1 место | ${gameData.plant_beds}/4</div></div><button class="buy-btn" onclick="buyBedForType('plant')">1000 🍃</button></div>`;
            }
            if (treeBedsNeeded > 0) {
                html += `<div class="bed-item"><div><div class="item-name">🌳 Участок</div><div class="item-desc">+1 место | ${gameData.tree_beds}/4</div></div><button class="buy-btn" onclick="buyBedForType('tree')">1000 🍃</button></div>`;
            }
            if (plantBedsNeeded === 0 && treeBedsNeeded === 0) html = '<div style="text-align:center;padding:40px;">✨ Всё куплено! ✨</div>';
            else html += '</div>';
            shopList.innerHTML = html;
        } else if (currentCategory === 'plants') {
            const plants = Object.entries(plantsCatalog).filter(([id, p]) => p.type === 'plant');
            let html = '<div class="shop-grid">';
            for (const [id, plant] of plants) {
                let mins = Math.floor(plant.growth_time / 60);
                let secs = plant.growth_time % 60;
                html += `<div class="shop-item"><div class="item-emoji">${plant.emoji}</div><div class="item-name">${plant.name}</div><div class="item-desc">💰 ${plant.income} 🍃 | ⏱️ ${mins}м ${secs}с</div><div class="item-price">${plant.seed_price} 🍃</div><button class="buy-btn" onclick="buySeed('${id}', 'plant')">КУПИТЬ</button></div>`;
            }
            html += '</div>';
            shopList.innerHTML = html;
        } else if (currentCategory === 'trees') {
            const trees = Object.entries(plantsCatalog).filter(([id, p]) => p.type === 'tree');
            let html = '<div class="shop-grid">';
            for (const [id, tree] of trees) {
                let hours = Math.floor(tree.growth_time / 3600);
                let mins = Math.floor((tree.growth_time % 3600) / 60);
                html += `<div class="shop-item"><div class="item-emoji">${tree.emoji}</div><div class="item-name">${tree.name}</div><div class="item-desc">💰 ${tree.income} 🍃 | ⏱️ ${hours}ч ${mins}м</div><div class="item-price">${tree.seed_price} 🍃</div><button class="buy-btn" onclick="buySeed('${id}', 'tree')">КУПИТЬ</button></div>`;
            }
            html += '</div>';
            shopList.innerHTML = html;
        }
    }

    async function renderQuests() {
        const questsList = document.getElementById('questsList');
        const quests = gameData.quests || {};
        let html = '<div class="quest-list">';
        for (const [id, quest] of Object.entries(quests)) {
            const isCompleted = quest.progress >= quest.target;
            const percent = (quest.progress / quest.target) * 100;
            html += `<div class="quest-item">
                <div class="quest-name">${quest.name}</div>
                <div class="quest-desc">${quest.desc}</div>
                <div class="quest-progress">📊 ${quest.progress}/${quest.target}</div>
                <div class="progress-bar"><div class="progress-fill" style="width:${percent}%"></div></div>
                ${!quest.claimed && isCompleted ? `<button class="claim-btn" onclick="claimQuest('${id}')">🎁 ЗАБРАТЬ (${quest.reward}🍃)</button>` : ''}
                ${quest.claimed ? '<div style="color:#7cb342; margin-top:8px;">✅ Выполнено</div>' : ''}
            </div>`;
        }
        html += '</div>';
        questsList.innerHTML = html;
    }

    async function renderAchievements() {
        const achievementsList = document.getElementById('achievementsList');
        const achievements = gameData.achievements || {};
        let html = '<div class="achievement-list">';
        for (const [id, ach] of Object.entries(achievements)) {
            html += `<div class="achievement-item ${ach.unlocked ? 'unlocked' : ''}">
                <div class="achievement-name">${ach.name}</div>
                <div class="achievement-desc">${ach.desc}</div>
                <div class="achievement-reward">🎁 Награда: ${ach.reward} 🍃</div>
                ${!ach.unlocked && ach.progress >= ach.target ? `<button class="claim-btn" onclick="claimAchievement('${id}')">🏆 ПОЛУЧИТЬ</button>` : ''}
                ${ach.unlocked ? '<div style="color:#ffd700; margin-top:8px;">✨ ПОЛУЧЕНО!</div>' : `<div class="progress-bar" style="margin-top:12px;"><div class="progress-fill" style="width:${(ach.progress/ach.target)*100}%"></div></div>`}
            </div>`;
        }
        html += '</div>';
        achievementsList.innerHTML = html;
    }

    async function renderTrader() {
        const traderList = document.getElementById('traderList');
        const harvest = gameData.current_harvest || {};
        if (Object.keys(harvest).length === 0) {
            traderList.innerHTML = '<div style="text-align:center;padding:40px;">🌾 Нет урожая для продажи<br><br>🌱 Собери растения и приходи!</div>';
        } else {
            let totalValue = 0;
            let items = '';
            for (const [id, count] of Object.entries(harvest)) {
                const plant = plantsCatalog[id];
                const value = plant.income * count;
                totalValue += value;
                items += `<div class="sell-item"><span>${plant.emoji} ${plant.name} x${count}</span><span style="color:#ffd700;">${value} 🍃</span></div>`;
            }
            traderList.innerHTML = `<div class="sell-item" style="background:#3a5a2a; justify-content:center;"><span>💰 ОБЩАЯ СТОИМОСТЬ</span><span style="font-size:28px;color:#ffd700;">${totalValue} 🍃</span></div>${items}<button class="buy-btn" style="margin-top:20px;background:#7cb342;" onclick="sellToTrader()">🦊 ПРОДАТЬ ВСЁ</button>`;
        }
    }

    function showToast(msg) {
        const toast = document.getElementById('toast');
        toast.innerText = msg;
        toast.style.display = 'block';
        setTimeout(() => toast.style.display = 'none', 2000);
    }

    window.buyBedForType = buyBedForType;
    window.buySeed = buySeed;
    window.claimQuest = claimQuest;
    window.claimAchievement = claimAchievement;
    window.sellToTrader = sellToTrader;

    const typeBtns = document.querySelectorAll('.type-btn');
    typeBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            typeBtns.forEach(b => b.classList.remove('active-type'));
            btn.classList.add('active-type');
            currentType = btn.dataset.type;
            updateGardenView();
        });
    });
    document.querySelector('.type-btn[data-type="plant"]').classList.add('active-type');

    const panels = {
        garden: document.getElementById('gardenPanel'),
        shop: document.getElementById('shopPanel'),
        quests: document.getElementById('questsPanel'),
        achievements: document.getElementById('achievementsPanel'),
        trader: document.getElementById('traderPanel')
    };

    const navBtns = document.querySelectorAll('.nav-btn');
    navBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            navBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            const view = btn.dataset.view;
            for (const key in panels) panels[key].classList.remove('active');
            panels[view].classList.add('active');
            if (view === 'shop') renderShop();
            if (view === 'quests') renderQuests();
            if (view === 'achievements') renderAchievements();
            if (view === 'trader') renderTrader();
        });
    });

    const categoryBtns = document.querySelectorAll('.category-btn');
    categoryBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            categoryBtns.forEach(b => b.classList.remove('active-cat'));
            btn.classList.add('active-cat');
            currentCategory = btn.dataset.cat;
            renderShop();
        });
    });
    if (categoryBtns.length) categoryBtns[0].classList.add('active-cat');

    const tg = window.Telegram?.WebApp;
    if (tg) {
        tg.expand();
        userId = tg.initDataUnsafe?.user?.id || 1;
        tg.ready();
    }

    loadGameData();
    setInterval(() => {
        if (panels.garden.classList.contains('active')) loadGameData();
    }, 3000);
</script>
</body>
</html>
"""


# ========== БАЗА ДАННЫХ ==========
async def init_db():
    async with aiosqlite.connect("garden.db") as db:
        await db.execute('''CREATE TABLE IF NOT EXISTS users
            (user_id INTEGER PRIMARY KEY, 
             petals INTEGER DEFAULT 100,
             level INTEGER DEFAULT 1, 
             exp INTEGER DEFAULT 0, 
             last_daily TEXT,
             plant_beds INTEGER DEFAULT 1,
             tree_beds INTEGER DEFAULT 1,
             last_quest_reset TEXT,
             total_harvest INTEGER DEFAULT 0,
             tree_harvest INTEGER DEFAULT 0,
             total_spent INTEGER DEFAULT 0)''')
        await db.execute('''CREATE TABLE IF NOT EXISTS seeds
            (user_id INTEGER, item_id TEXT, type TEXT, count INTEGER,
             PRIMARY KEY (user_id, item_id))''')
        await db.execute('''CREATE TABLE IF NOT EXISTS garden
            (user_id INTEGER, type TEXT, item_id TEXT, planted_at INTEGER,
             PRIMARY KEY (user_id, type))''')
        await db.execute('''CREATE TABLE IF NOT EXISTS harvest
            (user_id INTEGER, item_id TEXT, count INTEGER,
             PRIMARY KEY (user_id, item_id))''')
        await db.execute('''CREATE TABLE IF NOT EXISTS quests
            (user_id INTEGER, quest_id TEXT, progress INTEGER DEFAULT 0, claimed INTEGER DEFAULT 0,
             PRIMARY KEY (user_id, quest_id))''')
        await db.execute('''CREATE TABLE IF NOT EXISTS achievements
            (user_id INTEGER, ach_id TEXT, progress INTEGER DEFAULT 0, claimed INTEGER DEFAULT 0,
             PRIMARY KEY (user_id, ach_id))''')
        await db.execute('''CREATE TABLE IF NOT EXISTS owned_items
            (user_id INTEGER, item_id TEXT, PRIMARY KEY (user_id, item_id))''')
        await db.commit()


async def check_achievements(user_id: int, db, ach_type: str, value: int = 1, item_id: str = None):
    # Получаем текущие достижения
    cursor = await db.execute("SELECT ach_id, progress, claimed FROM achievements WHERE user_id = ?", (user_id,))
    achievements = {row[0]: {"progress": row[1], "claimed": row[2]} for row in await cursor.fetchall()}

    new_unlocks = []

    for ach_id, ach_data in ACHIEVEMENTS.items():
        if ach_id in achievements and achievements[ach_id]["claimed"]:
            continue

        current_progress = achievements.get(ach_id, {}).get("progress", 0)

        if ach_data["type"] == "harvest" and ach_type == "harvest":
            new_progress = current_progress + value
        elif ach_data["type"] == "tree_harvest" and ach_type == "tree_harvest":
            new_progress = current_progress + value
        elif ach_data["type"] == "collection" and ach_type == "collection":
            new_progress = len(
                await (await db.execute("SELECT item_id FROM owned_items WHERE user_id = ?", (user_id,))).fetchall())
        elif ach_data["type"] == "wealth" and ach_type == "spend":
            new_progress = current_progress + value
        elif ach_data["type"] == "mythical_tree" and ach_type == "plant" and item_id in ["dragon", "wishing"]:
            new_progress = 1
        elif ach_data["type"] == "legendary_harvest" and ach_type == "harvest" and item_id in ["dragonflower",
                                                                                               "golden"]:
            new_progress = 1
        else:
            continue

        if ach_id not in achievements:
            await db.execute("INSERT INTO achievements VALUES (?, ?, ?, 0)", (user_id, ach_id, new_progress))
        else:
            await db.execute("UPDATE achievements SET progress = ? WHERE user_id = ? AND ach_id = ?",
                             (new_progress, user_id, ach_id))

        if new_progress >= ach_data["target"] and (ach_id not in achievements or not achievements[ach_id]["claimed"]):
            new_unlocks.append(ach_id)

    return new_unlocks


async def get_user_data(user_id: int):
    async with aiosqlite.connect("garden.db") as db:
        cursor = await db.execute(
            "SELECT petals, level, exp, last_daily, plant_beds, tree_beds, last_quest_reset, total_harvest, tree_harvest, total_spent FROM users WHERE user_id = ?",
            (user_id,))
        user = await cursor.fetchone()
        if not user:
            await db.execute("INSERT INTO users (user_id, petals, plant_beds, tree_beds) VALUES (?, 100, 1, 1)",
                             (user_id,))
            await db.execute("INSERT INTO seeds VALUES (?, ?, ?, ?)", (user_id, "clover", "plant", 1))
            for q in DAILY_QUESTS:
                await db.execute("INSERT INTO quests VALUES (?, ?, 0, 0)", (user_id, q["id"]))
            for ach_id in ACHIEVEMENTS:
                await db.execute("INSERT INTO achievements VALUES (?, ?, 0, 0)", (user_id, ach_id))
            await db.commit()
            petals, level, exp, last_daily, plant_beds, tree_beds, last_quest_reset, total_harvest, tree_harvest, total_spent = 100, 1, 0, None, 1, 1, None, 0, 0, 0
        else:
            petals, level, exp, last_daily, plant_beds, tree_beds, last_quest_reset, total_harvest, tree_harvest, total_spent = user

        # Семена
        cursor = await db.execute("SELECT item_id, count FROM seeds WHERE user_id = ?", (user_id,))
        seeds = {row[0]: row[1] for row in await cursor.fetchall()}

        # Грядки
        cursor = await db.execute("SELECT type, item_id, planted_at FROM garden WHERE user_id = ?", (user_id,))
        garden_data = await cursor.fetchall()
        plant_garden = None
        tree_garden = None
        for row in garden_data:
            g_type, item_id, planted_at = row
            if g_type == "plant":
                plant_garden = {"item_id": item_id, "planted_at": planted_at}
            else:
                tree_garden = {"item_id": item_id, "planted_at": planted_at}

        # Урожай
        cursor = await db.execute("SELECT item_id, count FROM harvest WHERE user_id = ?", (user_id,))
        harvest = {row[0]: row[1] for row in await cursor.fetchall()}

        # Квесты
        cursor = await db.execute("SELECT quest_id, progress, claimed FROM quests WHERE user_id = ?", (user_id,))
        quests_data = await cursor.fetchall()
        quests = {}
        for row in quests_data:
            q_id, progress, claimed = row
            quest_data = next((q for q in DAILY_QUESTS if q["id"] == q_id), None)
            if quest_data:
                quests[q_id] = {"name": quest_data["name"], "desc": quest_data["desc"],
                                "target": quest_data["target"], "reward": quest_data["reward"],
                                "progress": progress, "claimed": claimed}

        # Достижения
        cursor = await db.execute("SELECT ach_id, progress, claimed FROM achievements WHERE user_id = ?", (user_id,))
        ach_data = await cursor.fetchall()
        achievements = {}
        for row in ach_data:
            ach_id, progress, claimed = row
            ach_info = ACHIEVEMENTS.get(ach_id, {})
            achievements[ach_id] = {"name": ach_info.get("name", ach_id), "desc": ach_info.get("desc", ""),
                                    "reward": ach_info.get("reward", 0), "target": ach_info.get("target", 1),
                                    "progress": progress, "unlocked": claimed == 1}

        return {"petals": petals, "level": level, "exp": exp, "last_daily": last_daily,
                "plant_beds": plant_beds, "tree_beds": tree_beds, "last_quest_reset": last_quest_reset,
                "seeds": seeds, "plant_garden": plant_garden, "tree_garden": tree_garden,
                "current_harvest": harvest, "quests": quests, "achievements": achievements,
                "stats": {"total_harvest": total_harvest, "tree_harvest": tree_harvest, "total_spent": total_spent}}


# ========== API ==========
async def handle_root(request):
    return web.Response(text=HTML_PAGE, content_type="text/html")


async def handle_api(request):
    try:
        data = await request.json()
        user_id = data.get("user_id")
        action = data.get("action")
        user_data = await get_user_data(user_id)

        if action == "get_data":
            plant_with_time = None
            if user_data["plant_garden"]:
                item_id = user_data["plant_garden"]["item_id"]
                planted_at = user_data["plant_garden"]["planted_at"]
                growth_time = PLANTS.get(item_id, {}).get("growth_time", 60)
                elapsed = datetime.now().timestamp() - planted_at
                remaining = max(0, int(growth_time - elapsed))
                plant_with_time = {"item_id": item_id, "planted_at": planted_at, "remaining_time": remaining}

            tree_with_time = None
            if user_data["tree_garden"]:
                item_id = user_data["tree_garden"]["item_id"]
                planted_at = user_data["tree_garden"]["planted_at"]
                growth_time = TREES.get(item_id, {}).get("growth_time", 900)
                elapsed = datetime.now().timestamp() - planted_at
                remaining = max(0, int(growth_time - elapsed))
                tree_with_time = {"item_id": item_id, "planted_at": planted_at, "remaining_time": remaining}

            return web.json_response({
                "petals": user_data["petals"], "level": user_data["level"], "exp": user_data["exp"],
                "plant_beds": user_data["plant_beds"], "tree_beds": user_data["tree_beds"],
                "seeds": user_data["seeds"], "current_harvest": user_data["current_harvest"],
                "plant_garden": plant_with_time, "tree_garden": tree_with_time,
                "quests": user_data["quests"], "achievements": user_data["achievements"],
                "stats": user_data["stats"]
            })

        elif action == "buy_bed":
            bed_type = data.get("type")
            price = 1000
            if bed_type == "plant":
                if user_data["plant_beds"] >= 4:
                    return web.json_response({"success": False, "error": "Максимум грядок"})
                if user_data["petals"] < price:
                    return web.json_response({"success": False, "error": "Недостаточно лепестков"})
                async with aiosqlite.connect("garden.db") as db:
                    await db.execute(
                        "UPDATE users SET petals = petals - ?, plant_beds = plant_beds + 1, total_spent = total_spent + ? WHERE user_id = ?",
                        (price, price, user_id))
                    await db.commit()
            else:
                if user_data["tree_beds"] >= 4:
                    return web.json_response({"success": False, "error": "Максимум участков"})
                if user_data["petals"] < price:
                    return web.json_response({"success": False, "error": "Недостаточно лепестков"})
                async with aiosqlite.connect("garden.db") as db:
                    await db.execute(
                        "UPDATE users SET petals = petals - ?, tree_beds = tree_beds + 1, total_spent = total_spent + ? WHERE user_id = ?",
                        (price, price, user_id))
                    await db.commit()
            return web.json_response({"success": True})

        elif action == "buy_seed":
            item_id = data.get("item_id")
            item_type = data.get("type")
            price = PLANTS.get(item_id, {}).get("seed_price", 0) if item_type == "plant" else TREES.get(item_id,
                                                                                                        {}).get(
                "seed_price", 0)

            if user_data["petals"] < price:
                return web.json_response({"success": False, "error": "Недостаточно лепестков"})

            async with aiosqlite.connect("garden.db") as db:
                await db.execute(
                    "UPDATE users SET petals = petals - ?, total_spent = total_spent + ? WHERE user_id = ?",
                    (price, price, user_id))
                cursor = await db.execute("SELECT count FROM seeds WHERE user_id = ? AND item_id = ?",
                                          (user_id, item_id))
                exists = await cursor.fetchone()
                if exists:
                    await db.execute("UPDATE seeds SET count = count + 1 WHERE user_id = ? AND item_id = ?",
                                     (user_id, item_id))
                else:
                    await db.execute("INSERT INTO seeds VALUES (?, ?, ?, 1)", (user_id, item_id, item_type))
                await db.commit()

            # Прогресс квеста на траты
            async with aiosqlite.connect("garden.db") as db:
                await db.execute(
                    "UPDATE quests SET progress = progress + ? WHERE user_id = ? AND quest_id = 'spend_500'",
                    (price, user_id))
                await db.commit()

            return web.json_response({"success": True})

        elif action == "plant":
            item_id = data.get("item_id")
            plant_type = data.get("type")

            if user_data["seeds"].get(item_id, 0) < 1:
                return web.json_response({"success": False, "error": "Нет семян"})

            if plant_type == "plant":
                if user_data["plant_garden"]:
                    return web.json_response({"success": False, "error": "Грядка занята"})
                async with aiosqlite.connect("garden.db") as db:
                    await db.execute("DELETE FROM seeds WHERE user_id = ? AND item_id = ?", (user_id, item_id))
                    await db.execute("INSERT OR REPLACE INTO garden VALUES (?, ?, ?, ?)",
                                     (user_id, "plant", item_id, int(datetime.now().timestamp())))
                    await db.execute(
                        "UPDATE quests SET progress = progress + 1 WHERE user_id = ? AND quest_id = 'plant_3'",
                        (user_id,))
                    await db.commit()
            else:
                if user_data["tree_garden"]:
                    return web.json_response({"success": False, "error": "Участок занят"})
                async with aiosqlite.connect("garden.db") as db:
                    await db.execute("DELETE FROM seeds WHERE user_id = ? AND item_id = ?", (user_id, item_id))
                    await db.execute("INSERT OR REPLACE INTO garden VALUES (?, ?, ?, ?)",
                                     (user_id, "tree", item_id, int(datetime.now().timestamp())))
                    await db.execute(
                        "UPDATE quests SET progress = progress + 1 WHERE user_id = ? AND quest_id = 'plant_3'",
                        (user_id,))
                    await db.commit()
            return web.json_response({"success": True})

        elif action == "harvest":
            plant_type = data.get("type")
            item_id = None
            exp_reward = 0

            async with aiosqlite.connect("garden.db") as db:
                if plant_type == "plant":
                    if not user_data["plant_garden"]:
                        return web.json_response({"success": False, "error": "Здесь ничего нет"})
                    item_id = user_data["plant_garden"]["item_id"]
                    planted_at = user_data["plant_garden"]["planted_at"]
                    growth_time = PLANTS[item_id]["growth_time"]
                    if datetime.now().timestamp() - planted_at < growth_time:
                        return web.json_response({"success": False, "error": "Еще не выросло"})
                    income = PLANTS[item_id]["income"]
                    exp_reward = PLANTS[item_id].get("exp", 10)

                    await db.execute("DELETE FROM garden WHERE user_id = ? AND type = 'plant'", (user_id,))
                    cursor = await db.execute("SELECT count FROM harvest WHERE user_id = ? AND item_id = ?",
                                              (user_id, item_id))
                    exists = await cursor.fetchone()
                    if exists:
                        await db.execute("UPDATE harvest SET count = count + 1 WHERE user_id = ? AND item_id = ?",
                                         (user_id, item_id))
                    else:
                        await db.execute("INSERT INTO harvest VALUES (?, ?, 1)", (user_id, item_id))
                    await db.execute(
                        "UPDATE users SET total_harvest = total_harvest + 1, exp = exp + ? WHERE user_id = ?",
                        (exp_reward, user_id))
                    await db.execute(
                        "UPDATE quests SET progress = progress + 1 WHERE user_id = ? AND quest_id = 'harvest_3'",
                        (user_id,))
                else:
                    if not user_data["tree_garden"]:
                        return web.json_response({"success": False, "error": "Здесь ничего нет"})
                    item_id = user_data["tree_garden"]["item_id"]
                    planted_at = user_data["tree_garden"]["planted_at"]
                    growth_time = TREES[item_id]["growth_time"]
                    if datetime.now().timestamp() - planted_at < growth_time:
                        return web.json_response({"success": False, "error": "Еще не выросло"})
                    income = TREES[item_id]["income"]
                    exp_reward = TREES[item_id].get("exp", 30)

                    await db.execute("DELETE FROM garden WHERE user_id = ? AND type = 'tree'", (user_id,))
                    cursor = await db.execute("SELECT count FROM harvest WHERE user_id = ? AND item_id = ?",
                                              (user_id, item_id))
                    exists = await cursor.fetchone()
                    if exists:
                        await db.execute("UPDATE harvest SET count = count + 1 WHERE user_id = ? AND item_id = ?",
                                         (user_id, item_id))
                    else:
                        await db.execute("INSERT INTO harvest VALUES (?, ?, 1)", (user_id, item_id))
                    await db.execute(
                        "UPDATE users SET total_harvest = total_harvest + 1, tree_harvest = tree_harvest + 1, exp = exp + ? WHERE user_id = ?",
                        (exp_reward, user_id))
                    await db.execute(
                        "UPDATE quests SET progress = progress + 1 WHERE user_id = ? AND quest_id = 'harvest_3'",
                        (user_id,))
                    await db.execute(
                        "UPDATE quests SET progress = progress + 1 WHERE user_id = ? AND quest_id = 'harvest_tree'",
                        (user_id,))

                # Проверка уровня
                cursor = await db.execute("SELECT level, exp FROM users WHERE user_id = ?", (user_id,))
                level, exp = await cursor.fetchone()
                new_level = level
                while exp >= new_level * 100:
                    exp -= new_level * 100
                    new_level += 1
                if new_level > level:
                    await db.execute("UPDATE users SET level = ?, exp = ? WHERE user_id = ?", (new_level, exp, user_id))

                # Проверка достижений
                new_achievements = await check_achievements(user_id, db, "harvest", 1, item_id)
                if plant_type == "tree":
                    await check_achievements(user_id, db, "tree_harvest", 1, item_id)
                if item_id in ["dragon", "wishing"]:
                    await check_achievements(user_id, db, "plant", 1, item_id)
                if item_id in ["dragonflower", "golden"]:
                    await check_achievements(user_id, db, "legendary_harvest", 1, item_id)

                await db.commit()

            return web.json_response({"success": True, "income": income, "exp_reward": exp_reward})

        elif action == "sell_all":
            harvest = user_data["current_harvest"]
            if not harvest:
                return web.json_response({"success": False, "error": "Нет урожая"})

            total = 0
            async with aiosqlite.connect("garden.db") as db:
                for item_id, count in harvest.items():
                    plant = PLANTS.get(item_id) or TREES.get(item_id)
                    if plant:
                        total += plant["income"] * count
                await db.execute("DELETE FROM harvest WHERE user_id = ?", (user_id,))
                await db.execute(
                    "UPDATE users SET petals = petals + ?, total_spent = total_spent + ? WHERE user_id = ?",
                    (total, total, user_id))
                await check_achievements(user_id, db, "spend", total)
                await db.commit()
            return web.json_response({"success": True, "total": total})

        elif action == "claim_quest":
            quest_id = data.get("quest_id")
            quest_data = next((q for q in DAILY_QUESTS if q["id"] == quest_id), None)
            if not quest_data:
                return web.json_response({"success": False, "error": "Квест не найден"})

            async with aiosqlite.connect("garden.db") as db:
                cursor = await db.execute("SELECT progress, claimed FROM quests WHERE user_id = ? AND quest_id = ?",
                                          (user_id, quest_id))
                progress, claimed = await cursor.fetchone()
                if claimed:
                    return web.json_response({"success": False, "error": "Уже забрано"})
                if progress < quest_data["target"]:
                    return web.json_response({"success": False, "error": "Задание не выполнено"})
                await db.execute("UPDATE quests SET claimed = 1 WHERE user_id = ? AND quest_id = ?",
                                 (user_id, quest_id))
                await db.execute(
                    "UPDATE users SET petals = petals + ?, total_spent = total_spent + ? WHERE user_id = ?",
                    (quest_data["reward"], quest_data["reward"], user_id))
                await db.commit()
            return web.json_response({"success": True, "reward": quest_data["reward"]})

        elif action == "claim_achievement":
            ach_id = data.get("achievement_id")
            ach_data = ACHIEVEMENTS.get(ach_id)
            if not ach_data:
                return web.json_response({"success": False, "error": "Достижение не найдено"})

            async with aiosqlite.connect("garden.db") as db:
                cursor = await db.execute("SELECT progress, claimed FROM achievements WHERE user_id = ? AND ach_id = ?",
                                          (user_id, ach_id))
                progress, claimed = await cursor.fetchone()
                if claimed:
                    return web.json_response({"success": False, "error": "Уже получено"})
                if progress < ach_data["target"]:
                    return web.json_response({"success": False, "error": "Достижение ещё не открыто"})
                await db.execute("UPDATE achievements SET claimed = 1 WHERE user_id = ? AND ach_id = ?",
                                 (user_id, ach_id))
                await db.execute(
                    "UPDATE users SET petals = petals + ?, total_spent = total_spent + ? WHERE user_id = ?",
                    (ach_data["reward"], ach_data["reward"], user_id))
                await db.commit()
            return web.json_response({"success": True, "reward": ach_data["reward"]})

        return web.json_response({"success": False, "error": "Неизвестное действие"})
    except Exception as e:
        return web.json_response({"success": False, "error": str(e)})


# ========== ТЕЛЕГРАМ БОТ ==========
bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()


@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    user_id = message.from_user.id
    await get_user_data(user_id)
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🌱 Открыть Лесную Легенду", web_app=WebAppInfo(url=f"{WEBAPP_URL}"))]
    ])
    await message.answer(
        "🍃 <b>Добро пожаловать в Лесную Легенду!</b>\n\n"
        "🌿 У тебя есть 1 грядка и 1 участок для деревьев!\n"
        "🌱 Покупай семена (на 1 раз), сажай, собирай урожай!\n"
        "🦊 Продавай урожай Скупщику и выполняй ежедневные задания!\n"
        "🏆 Открывай достижения и получай награды!\n\n"
        "<i>Растения растут даже когда ты не в игре! Возвращайся и собирай урожай!</i>\n"
        "<i>🎁 Новые фишки: система уровней, достижения, коллекционирование!</i>",
        reply_markup=keyboard)


async def start_webapp():
    app = web.Application()
    app.router.add_get('/', handle_root)
    app.router.add_get('/app', handle_root)
    app.router.add_post('/api', handle_api)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, WEBAPP_HOST, WEBAPP_PORT)
    await site.start()
    print(f"✅ Веб-сервер запущен на http://{WEBAPP_HOST}:{WEBAPP_PORT}")


async def main():
    if os.path.exists("garden.db"):
        os.remove("garden.db")
    await init_db()
    await start_webapp()
    print("✅ Бот запущен!")
    print("📱 Открой Telegram и отправь /start")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())