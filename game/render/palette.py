"""Paleta del juego: necrópolis de noche a la luz de un farol (ver docs/estetica.md).

Única fuente de colores: el render, el HUD, los menús y las definiciones de
enemigos los toman de acá. Reglas: lo que da puntos es cian (almas) u oro
(monedas); el peligro está en tonos fríos (hueso, violeta, verde espectral); lo
cálido (ámbar del farol) es del jugador.
"""

Color = tuple[int, int, int]
ColorA = tuple[int, int, int, int]

# Noche y suelo
NIGHT: Color = (9, 14, 18)  # fuera del mapa y fondo de menús
GROUND: Color = (20, 30, 32)  # base del suelo, azul-verdoso muy oscuro
GRASS: Color = (24, 40, 34)
GRASS_DARK: Color = (16, 26, 24)
STONE: Color = (62, 58, 74)  # piedra gris-violácea
STONE_DARK: Color = (40, 37, 50)
STONE_LIGHT: Color = (88, 82, 102)
CRACK: Color = (12, 16, 20)
DEAD_FLOWER: Color = (96, 72, 92)

# Luz del farol (multiplica la escena: 255 = sin cambio, menos = más oscuro)
LAMP_CORE: Color = (255, 238, 205)  # centro, levemente ámbar
FOG: Color = (64, 76, 102)  # lo lejano: oscuro y frío, pero legible

# Jugador: el sereno (tonos cálidos para separarlo de los enemigos)
COAT: Color = (92, 62, 44)
COAT_DARK: Color = (58, 38, 28)
CAP: Color = (30, 34, 44)
SKIN: Color = (226, 184, 148)
LAMP_FRAME: Color = (44, 36, 30)
LAMP_GLOW: Color = (255, 186, 72)
LAMP_HOT: Color = (255, 244, 196)
OUTLINE: Color = (6, 8, 10)

# Enemigos (fríos)
BONE: Color = (214, 210, 190)
BONE_SHADE: Color = (150, 146, 132)
BAT_VIOLET: Color = (122, 74, 160)
BAT_WING: Color = (78, 46, 108)
GOLEM_STONE: Color = (110, 104, 124)
WOLF_SPECTRAL: Color = (120, 150, 172)  # lobo espectral: gris azulado translúcido
WOLF_DARK: Color = (64, 82, 100)
LICH_ROBE: Color = (70, 36, 96)
LICH_CROWN: Color = (176, 150, 70)
# Túnicas de los jefes por categoría (game/bosses/boss_defs.py): fríos y oscuros, sin cian ni oro.
BOSS_ROBES: tuple[Color, ...] = (LICH_ROBE, (48, 58, 92), (74, 70, 82))
BOSS_ROBES_SUPER: tuple[Color, ...] = ((96, 32, 44), (88, 48, 100), (40, 66, 52))
BOSS_ROBES_MEGA: tuple[Color, ...] = ((28, 28, 40), (110, 40, 60), (60, 30, 110))
BOSS_ROBES_DIVINE: tuple[Color, ...] = ((200, 196, 214), (24, 20, 30), (130, 24, 40))
BOSS_WING: Color = BONE_SHADE
BOSS_HALO: ColorA = (110, 240, 170, 170)  # verde espectral, como el aura
SPECTRAL: Color = (110, 240, 170)  # ojos y auras
SPECTRAL_AURA: ColorA = (110, 240, 170, 46)
# Jefes (carta 38): rasgos que no dependen del color de cada jefe
EYE_GLOW: ColorA = (110, 240, 170, 90)  # halo alrededor de los ojos
EYE_SOCKET: Color = (14, 10, 18)  # cuencas y fauces
GASH: Color = (86, 22, 30)  # tajos: sangre seca, nunca magenta
BANDAGE: Color = (168, 156, 124)  # vendas de momia
UNDEAD_SKIN: Color = (122, 132, 118)  # piel de necrófago, gris verdosa
PALE_SKIN: Color = (196, 200, 210)  # vampiro
SPECTRAL_CORE: Color = (220, 255, 236)  # centro de las llamas espectrales
GOO_ALPHA = 175  # cieno translúcido: los huesos de adentro se ven
MEMBRANE_ALPHA = 150  # membranas rotas del dracolich
# Ataques enemigos: magenta maldito, el único tono que no aparece en el suelo ni en los enemigos
CURSE: Color = (255, 64, 170)
CURSE_CORE: Color = (255, 225, 245)
CURSE_GLOW: ColorA = (255, 64, 170, 110)
CURSE_WARN: ColorA = (255, 64, 170, 150)  # aviso antes del disparo
CURSE_GLOW_FAINT: ColorA = (255, 64, 170, 40)  # relleno del aviso de zona del jefe
HIT_FLASH: Color = (255, 252, 240)  # parpadeo de impacto (enemigos y jugador)

# Afijos de élite (game/entities/affix_defs.py): un anillo de este color por afijo
AFFIX_ARMORED: Color = (176, 190, 214)  # acero
AFFIX_SWIFT: Color = (250, 226, 80)  # amarillo
AFFIX_EXPLOSIVE: Color = (255, 116, 36)  # naranja fuego
AFFIX_REGEN: Color = (96, 226, 112)  # verde
AFFIX_SPLITTER: Color = (186, 120, 255)  # lila
AFFIX_VAMPIRIC: Color = (220, 28, 56)  # carmesí

# Botín y disparos
SPARK_CORE: Color = (255, 250, 214)
SPARK_GLOW: ColorA = (255, 170, 60, 150)
SOUL: Color = (90, 230, 245)  # gema de XP
SOUL_LIGHT: Color = (210, 252, 255)
SOUL_BIG: Color = (70, 120, 255)  # gemas fusionadas (valor > 1)
SOUL_BIG_LIGHT: Color = (180, 205, 255)
SOUL_EDGE: Color = (12, 40, 70)
GOLD: Color = (214, 168, 64)  # oro viejo
GOLD_LIGHT: Color = (250, 222, 140)
GOLD_DARK: Color = (110, 78, 26)

# Habilidades del sereno (game/render/skills.py)
COIL_ARC: Color = (150, 210, 255)  # descarga eléctrica: azul frío
COIL_CORE: Color = (240, 250, 255)
OIL_FLASK: Color = (120, 84, 40)  # frasco de aceite
OIL_FLAME: ColorA = (255, 132, 36, 110)  # charco de fuego
OIL_BLAST: ColorA = (255, 186, 72, 80)
SHADOW: ColorA = (0, 0, 0, 140)  # sombra del frasco en el suelo
BELL_WAVE: Color = GOLD_LIGHT  # onda de la campana: bronce
SKILL_COOLDOWN: ColorA = (6, 8, 12, 170)  # tapa el ícono mientras recarga
OIL_ICON: Color = (255, 132, 36)

# Consumibles y cofres (game/items/, game/render/art/consumables.py)
FLARE: Color = (255, 92, 60)  # bengala: rojo anaranjado
FLARE_WAVE: Color = (255, 150, 80)  # onda de la bengala: cálida, como el farol
HOLY_WATER: Color = (140, 210, 255)  # agua bendita: celeste claro
HOLY_PUDDLE: ColorA = (150, 214, 255, 100)  # charco bendito
TONIC: Color = (226, 72, 120)  # tónico: rosa carmín
CHEST_WOOD: Color = (112, 76, 40)
CHEST_WOOD_LIGHT: Color = (150, 106, 58)
CHEST_ARROW: Color = GOLD_LIGHT  # flecha que apunta al cofre

# Interfaz
TEXT: Color = (232, 226, 210)  # hueso cálido
TEXT_DIM: Color = (160, 157, 168)  # texto secundario: >= 4.5:1 sobre paneles y suelo
TEXT_LOCKED: Color = (222, 128, 112)  # costo que no alcanza: rojo apagado, >= 4.5:1 sobre PANEL
ACCENT: Color = LAMP_GLOW  # selección, título
PANEL: Color = (38, 36, 50)  # piedra oscura de botones y cartas
PANEL_EDGE: Color = (74, 70, 90)
OVERLAY: ColorA = (6, 8, 12, 170)
CHOICE_OVERLAY: ColorA = (6, 8, 12, 150)
HP_BAR_BG: Color = (52, 18, 20)
HP_BAR_FG: Color = (196, 64, 52)
XP_BAR_BG: Color = (16, 34, 44)
XP_BAR_FG: Color = SOUL
BOSS_BAR_BG: Color = (24, 44, 34)
BOSS_BAR_FG: Color = SPECTRAL
LEVEL_BAR_BG: Color = STONE_DARK  # nivel de juego: qué tan adentro de la necrópolis
LEVEL_BAR_FG: Color = BONE
MAP_BORDER: Color = STONE_DARK
# Historia de los jefes (game/render/story.py)
LANTERN_UNLIT: Color = (58, 60, 74)  # gran farol todavía apagado
DAWN: Color = (56, 26, 14)  # se suma al fondo: el alba del final y del menú completado
PAGE: Color = (44, 40, 52)  # papel del libro de guardia, a la luz del farol
HURT_VIGNETTE: Color = (150, 14, 18)  # borde de la pantalla al recibir un golpe
LEVEL_UP_RING: Color = SOUL  # anillo al subir de nivel: el color de las almas que lo llenaron
LEVEL_UP_TEXT: Color = SOUL_LIGHT  # "¡Nivel N!" sobre el jugador
