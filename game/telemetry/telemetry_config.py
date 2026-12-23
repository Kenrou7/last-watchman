"""Configuración de las métricas anónimas (game/telemetry/)."""

from pathlib import Path

# Host de ingesta de PostHog. Los proyectos de la región EU usan https://eu.i.posthog.com
POSTHOG_HOST = "https://us.i.posthog.com"
# La clave pública del proyecto la escribe el CI desde la variable POSTHOG_KEY (ignorado
# por git). Sin el archivo no se envía nada.
KEY_FILE = "posthog_key.txt"
KEY_PATH = Path(__file__).with_name(KEY_FILE)
# Clave de localStorage del id anónimo. Lleva el nombre del juego: en itch.io comparte
# origen con otros juegos (ver SAVE_KEY en game/core/config.py).
ANON_ID_KEY = "last-watchman:anon-id"
BATCH_SIZE = 10  # eventos en cola que fuerzan el envío
FLUSH_SECONDS = 30.0  # s desde el primer evento en cola hasta enviarlo aunque falten
