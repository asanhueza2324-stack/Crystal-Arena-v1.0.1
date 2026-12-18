import json
import os
import random
import sys

import pygame

ANCHO, ALTO = 800, 500
FPS = 30
MAX_EQUIPO = 4

POS_JUGADOR = (180, 265)
POS_RIVAL = (560, 150)

NIVEL_MAX = 13
PUNTOS_POR_NIVEL = {
    1: 5, 2: 10, 3: 25, 4: 50, 5: 100, 6: 200,
    7: 250, 8: 290, 9: 500, 10: 750, 11: 850, 12: 1000,
}

BONUS_MISMO_TIPO = 1.15   # +15% si el ataque es del mismo tipo que quien lo usa
PODER_BASICO = 40         # ataque básico (el único disponible en el tutorial)
PODER_TIPO = 45           # ataques de tipo (se desbloquean fuera del tutorial)
VERSION_GUARDADO = 1
MAX_MOVS = 4              # máximo de ataques que puede conocer un Pokémon (incluye el básico)
FRAMES_ATAQUE = 18        # duración de la animación de cada ataque

# ---------------------------------------------------------------- tipos

# id: (nombre a mostrar, color)
TIPOS = {
    "normal": ("Normal", (168, 168, 120)),
    "fuego": ("Fuego", (240, 128, 48)),
    "agua": ("Agua", (104, 144, 240)),
    "planta": ("Planta", (120, 200, 80)),
    "electrico": ("Eléctrico", (248, 208, 48)),
    "tierra": ("Tierra", (224, 192, 104)),
    "volador": ("Volador", (168, 144, 240)),
    "bicho": ("Bicho", (168, 184, 32)),
    "roca": ("Roca", (184, 160, 56)),
    "veneno": ("Veneno", (160, 64, 160)),
    "siniestro": ("Siniestro", (150, 122, 100)),
    "samurai": ("Samurái", (214, 80, 96)),
    "guerrero": ("Guerrero", (205, 140, 70)),
}

# Tabla de Pokémon Crystal (Gen 2) solo con los tipos incluidos.
# Solo se guardan las relaciones distintas de x1. Samurái y Guerrero son neutros (como Normal):
# no son fuertes ni débiles contra nadie. Faltan a propósito: dragón, psíquico, hielo, lucha,
# fantasma, hada y acero.
TABLA_TIPOS = {
    "normal": {"roca": 0.5},
    "fuego": {"planta": 2, "bicho": 2, "fuego": 0.5, "agua": 0.5, "roca": 0.5},
    "agua": {"fuego": 2, "tierra": 2, "roca": 2, "agua": 0.5, "planta": 0.5},
    "planta": {"agua": 2, "tierra": 2, "roca": 2, "fuego": 0.5, "planta": 0.5,
               "veneno": 0.5, "volador": 0.5, "bicho": 0.5},
    "electrico": {"agua": 2, "volador": 2, "electrico": 0.5, "planta": 0.5, "tierra": 0},
    "tierra": {"fuego": 2, "electrico": 2, "veneno": 2, "roca": 2, "planta": 0.5, "bicho": 0.5, "volador": 0},
    "volador": {"planta": 2, "bicho": 2, "electrico": 0.5, "roca": 0.5},
    "bicho": {"planta": 2, "siniestro": 2, "fuego": 0.5, "veneno": 0.5, "volador": 0.5},
    "roca": {"fuego": 2, "volador": 2, "bicho": 2, "tierra": 0.5},
    "veneno": {"planta": 2, "veneno": 0.5, "tierra": 0.5, "roca": 0.5},
    "siniestro": {"siniestro": 0.5},
    "samurai": {},
    "guerrero": {},
}


def efectividad(tipo_ataque: str, tipo_defensor: str) -> float:
    return TABLA_TIPOS.get(tipo_ataque, {}).get(tipo_defensor, 1.0)


# ---------------------------------------------------------------- movimientos

MOVIMIENTOS = {
    "basico": {"id": "basico", "nombre": "Ataque básico", "tipo": "normal", "poder": PODER_BASICO},
    "ascuas": {"id": "ascuas", "nombre": "Ascuas", "tipo": "fuego", "poder": PODER_TIPO},
    "pistola_agua": {"id": "pistola_agua", "nombre": "Pistola Agua", "tipo": "agua", "poder": PODER_TIPO},
    "hoja_afilada": {"id": "hoja_afilada", "nombre": "Hoja Afilada", "tipo": "planta", "poder": PODER_TIPO},
    "finta": {"id": "finta", "nombre": "Finta", "tipo": "siniestro", "poder": PODER_TIPO},
    "tajo": {"id": "tajo", "nombre": "Tajo", "tipo": "samurai", "poder": PODER_TIPO},
    "cortar": {"id": "cortar", "nombre": "Cortar", "tipo": "guerrero", "poder": PODER_TIPO},
    "flechazo": {"id": "flechazo", "nombre": "Flechazo", "tipo": "normal", "poder": PODER_TIPO},
}

# ---------------------------------------------------------------- criaturas

# "inicial": disponible desde el principio y en el tutorial. Los demás se desbloquean al terminarlo.
# "aprende": ataques de tipo que puede usar fuera del tutorial (el básico lo tienen todos).
COLECCION_BASE = [
    {"id": "croconaw", "nombre": "Croconaw", "tipo": "agua", "hp_base": 65, "atk_base": 37, "def_base": 34, "vel_base": 28,
     "color": (56, 152, 255), "inicial": True, "aprende": ["finta", "pistola_agua"]},
    {"id": "quilava", "nombre": "Quilava", "tipo": "fuego", "hp_base": 58, "atk_base": 34, "def_base": 32, "vel_base": 40,
     "color": (255, 112, 67), "inicial": True, "aprende": ["cortar", "ascuas"]},
    {"id": "bayleef", "nombre": "Bayleef", "tipo": "planta", "hp_base": 60, "atk_base": 30, "def_base": 37, "vel_base": 32,
     "color": (102, 187, 106), "inicial": True, "aprende": ["hoja_afilada", "flechazo"]},
    {"id": "umbreon", "nombre": "Umbreon", "tipo": "siniestro", "hp_base": 75, "atk_base": 35, "def_base": 50, "vel_base": 35,
     "color": (120, 144, 156), "inicial": True, "aprende": ["finta", "tajo"]},
    # Samurái y Fuego: priorizan ataque. Guerrero: mucha vida y daño, defensa media.
    {"id": "master_yi", "nombre": "Master Yi", "tipo": "samurai", "hp_base": 58, "atk_base": 46, "def_base": 34, "vel_base": 44,
     "color": (38, 198, 184), "inicial": False, "aprende": ["tajo", "cortar"]},
    {"id": "garen", "nombre": "Garen", "tipo": "guerrero", "hp_base": 74, "atk_base": 40, "def_base": 40, "vel_base": 32,
     "color": (236, 200, 64), "inicial": False, "aprende": ["tajo", "cortar"]},
    {"id": "dark_knight", "nombre": "Dark Knight", "tipo": "guerrero", "hp_base": 78, "atk_base": 42, "def_base": 36, "vel_base": 33,
     "color": (118, 82, 168), "inicial": False, "aprende": ["flechazo", "cortar"]},
    {"id": "elf", "nombre": "Elf", "tipo": "normal", "hp_base": 65, "atk_base": 36, "def_base": 36, "vel_base": 40,
     "color": (240, 150, 200), "inicial": False, "aprende": ["flechazo", "hoja_afilada"]},
    {"id": "dark_lord", "nombre": "Dark Lord", "tipo": "fuego", "hp_base": 62, "atk_base": 44, "def_base": 32, "vel_base": 37,
     "color": (192, 40, 48), "inicial": False, "aprende": ["ascuas", "cortar"]},
]
for _p in COLECCION_BASE:
    _p["movs"] = (["basico"] + _p["aprende"])[:MAX_MOVS]
INICIALES_IDS = [p["id"] for p in COLECCION_BASE if p["inicial"]]


# Sprites: assets/sprites/<id>.png (112x112 con transparencia). Si falta el PNG de un personaje,
# se dibuja un cuadro de su color. Para agregar uno nuevo basta con guardar el PNG con el id del personaje.
TAM_SPRITE = 112
# Personajes cuyo dibujo original mira hacia la IZQUIERDA (se voltea al ponerlos de tu lado).
MIRA_IZQ = {"croconaw", "master_yi"}

DIR_BASE = os.path.dirname(os.path.abspath(__file__))
_CACHE_SPRITES: dict = {}


def _norm(nombre: str) -> str:
    return "".join(c for c in os.path.splitext(nombre)[0].lower() if c.isalnum())


_INDICE_PNG: dict = {}


def _indexar_pngs() -> dict:
    """Todos los PNG de assets/ (en cualquier subcarpeta, p. ej. sprites/front) y de la carpeta del juego."""
    if _INDICE_PNG:
        return _INDICE_PNG
    carpetas = [os.path.join(DIR_BASE, "assets")]
    try:
        for raiz, _, archivos in os.walk(carpetas[0]):
            for f in sorted(archivos):
                if f.lower().endswith(".png"):
                    _INDICE_PNG.setdefault(_norm(f), os.path.join(raiz, f))
        for f in sorted(os.listdir(DIR_BASE)):
            if f.lower().endswith(".png"):
                _INDICE_PNG.setdefault(_norm(f), os.path.join(DIR_BASE, f))
    except OSError:
        pass
    return _INDICE_PNG


def ruta_sprite(pk_id: str):
    """PNG del personaje: nombre igual al id (master_yi, Master Yi, masteryi...) o que empiece con él."""
    idx = _indexar_pngs()
    clave = _norm(pk_id)
    if clave in idx:
        return idx[clave]
    for k, ruta in idx.items():
        if k.startswith(clave):
            return ruta
    return None


def buscar_recurso(archivo: str, sub: str) -> str:
    """Busca en assets/<sub>/ y, si no está, junto a menu.py (por si los archivos se subieron sueltos)."""
    for ruta in (os.path.join(DIR_BASE, "assets", sub, archivo), os.path.join(DIR_BASE, archivo)):
        if os.path.exists(ruta):
            return ruta
    return os.path.join(DIR_BASE, "assets", sub, archivo)


def cargar_sprite(pk_id: str, tam: int = TAM_SPRITE, espejo: bool = False):
    """Imagen (Surface) del personaje o None si no existe su PNG (se usa el cuadro de color)."""
    clave = (pk_id, tam, espejo)
    if clave in _CACHE_SPRITES:
        return _CACHE_SPRITES[clave]
    img = None
    try:
        ruta = ruta_sprite(pk_id)
        if ruta:
            orig = pygame.image.load(ruta).convert_alpha()
            ancho, alto = orig.get_size()
            if (ancho, alto) != (tam, tam):
                # encajar sin deformar, centrado y apoyado abajo
                esc = min(tam / ancho, tam / alto)
                nw, nh = max(1, round(ancho * esc)), max(1, round(alto * esc))
                orig = pygame.transform.smoothscale(orig, (nw, nh))
                lienzo = pygame.Surface((tam, tam), pygame.SRCALPHA)
                lienzo.blit(orig, ((tam - nw) // 2, tam - nh))
                orig = lienzo
            img = pygame.transform.flip(orig, True, False) if espejo else orig
    except (pygame.error, FileNotFoundError, OSError):
        img = None
    _CACHE_SPRITES[clave] = img
    return img


def personajes_desbloqueados(tutorial_completo: bool) -> list[dict]:
    return [p for p in COLECCION_BASE if tutorial_completo or p["inicial"]]


# Cada entrenador tiene un id único: sirve para guardar progreso, no repetir rival y futuras ligas.
TUTORIAL_IDS = ["tut_01", "tut_02", "tut_03", "tut_04", "tut_05", "tut_06"]

ENTRENADORES = {
    # --- tutorial: equipo fijo [(id_pokemon, nivel)], recompensa en puntos que van a tu cartera
    "tut_01": {"id": "tut_01", "nombre": "Práctica", "titulo": "Práctica 1 vs 1", "max_equipo": 1, "recompensa": 5,
               "equipo": [("quilava", 1)],
               "desc": "Ataca con el botón Atacar o con ESPACIO. Un Pokémon por lado."},
    "tut_02": {"id": "tut_02", "nombre": "Entrenador Teo", "titulo": "Tu primer entrenador", "max_equipo": 4, "recompensa": 10,
               "equipo": [("bayleef", 1), ("umbreon", 1), ("croconaw", 1)],
               "desc": "Arma un equipo de hasta 4. Si uno cae, debes elegir al siguiente sin perder turno."},
    "tut_03": {"id": "tut_03", "nombre": "Entrenadora Lía", "titulo": "Cambiar de Pokémon", "max_equipo": 4, "recompensa": 15,
               "equipo": [("quilava", 2), ("bayleef", 2)],
               "desc": "'Cambiar' gasta tu turno: el rival ataca al que entra. Úsalo con cabeza."},
    "tut_04": {"id": "tut_04", "nombre": "Entrenador Ian", "titulo": "Sube de nivel tus slots", "max_equipo": 4, "recompensa": 20,
               "equipo": [("croconaw", 2), ("umbreon", 2), ("quilava", 2)],
               "desc": "Ganas puntos por batalla: gástalos en Colección. Cada nivel de slot da +10% de stats."},
    "tut_05": {"id": "tut_05", "nombre": "Entrenadora Noa", "titulo": "Equipo completo", "max_equipo": 4, "recompensa": 25,
               "equipo": [("bayleef", 2), ("croconaw", 2), ("quilava", 2), ("umbreon", 2)],
               "desc": "Usa 4 Pokémon. Gasta tus puntos en Colección antes de pelear."},
    "tut_06": {"id": "tut_06", "nombre": "Líder Rex", "titulo": "Examen final", "max_equipo": 4, "recompensa": 30,
               "equipo": [("quilava", 2), ("bayleef", 2), ("croconaw", 3), ("umbreon", 3)],
               "desc": "Último nivel. Al superarlo se desbloquean 5 personajes nuevos y los ataques de tipo."},
    # --- bots para partidas normales: solo identidad; su equipo se sortea en cada partida
    "bot_01": {"id": "bot_01", "nombre": "Mateo"},
    "bot_02": {"id": "bot_02", "nombre": "Camila"},
    "bot_03": {"id": "bot_03", "nombre": "Joaquín"},
    "bot_04": {"id": "bot_04", "nombre": "Valentina"},
    "bot_05": {"id": "bot_05", "nombre": "Benja"},
}
BOT_IDS = [k for k in ENTRENADORES if k.startswith("bot_")]

PUNTOS_VICTORIA = 30          # puntos que guardas al ganar una partida normal
REQUERIR_TUTORIAL = True      # False = Jugar disponible desde el inicio


# ---------------------------------------------------------------- datos y reglas

def buscar_personaje(pkmn_id: str) -> dict:
    for pk in COLECCION_BASE:
        if pk["id"] == pkmn_id:
            return pk
    return COLECCION_BASE[0]


def agregar_puntos_slot(slot: dict, cantidad: int):
    if slot["nivel"] >= NIVEL_MAX or cantidad <= 0:
        return
    slot["puntos"] += cantidad
    while slot["nivel"] < NIVEL_MAX:
        costo = PUNTOS_POR_NIVEL[slot["nivel"]]
        if slot["puntos"] < costo:
            break
        slot["puntos"] -= costo
        slot["nivel"] += 1
    if slot["nivel"] == NIVEL_MAX:
        slot["puntos"] = 0


def stat_en_nivel(stat_base: int, nivel_slot: int) -> int:
    return max(1, int(round(stat_base * (1.0 + 0.10 * (nivel_slot - 1)))))


def velocidad(p: dict) -> int:
    return stat_en_nivel(p["vel_base"], p["nivel_slot"])


def orden_ronda(jug: dict, riv: dict, rng=random) -> tuple[list[str], bool]:
    """Quién ataca primero: el más rápido. Con velocidad igual, 50% y 50%. Devuelve (orden, hubo_empate)."""
    vj, vr = velocidad(jug), velocidad(riv)
    if vj > vr:
        return ["jugador", "rival"], False
    if vr > vj:
        return ["rival", "jugador"], False
    return (["jugador", "rival"] if rng.random() < 0.5 else ["rival", "jugador"]), True


def calcular_golpe(atacante: dict, defensor: dict, mov: dict) -> tuple[int, float, bool]:
    """Devuelve (daño, multiplicador de tipo, bonus por mismo tipo)."""
    atk = stat_en_nivel(atacante["atk_base"], atacante["nivel_slot"])
    dfn = stat_en_nivel(defensor["def_base"], defensor["nivel_slot"])
    base = ((atk * mov["poder"]) / max(1, dfn)) * 0.4
    mult = efectividad(mov["tipo"], defensor["tipo"])
    stab = mov["tipo"] == atacante["tipo"]
    if mult == 0:
        return 0, 0.0, stab
    daño = int(base * (BONUS_MISMO_TIPO if stab else 1.0) * mult)
    return max(1, daño), mult, stab


def texto_efecto(mult: float, stab: bool, defensor: dict) -> str:
    partes = []
    if mult == 0:
        partes.append(f"No afecta a {defensor['nombre']}...")
    elif mult > 1:
        partes.append("¡Es muy eficaz!")
    elif mult < 1:
        partes.append("No es muy eficaz...")
    if stab and mult != 0:
        partes.append("Bonus mismo tipo +15%")
    return " · ".join(partes)


def armar_combatiente(pkmn_base: dict, nivel_slot: int, pos_base: tuple[int, int], solo_basico: bool = False) -> dict:
    hp_max = stat_en_nivel(pkmn_base["hp_base"], nivel_slot)
    return {
        "id": pkmn_base["id"],
        "nombre": pkmn_base["nombre"],
        "tipo": pkmn_base["tipo"],
        "movs": ["basico"] if solo_basico else list(pkmn_base["movs"]),
        "hp_base": pkmn_base["hp_base"],
        "atk_base": pkmn_base["atk_base"],
        "def_base": pkmn_base["def_base"],
        "vel_base": pkmn_base["vel_base"],
        "nivel_slot": nivel_slot,
        "hp_max": hp_max,
        "hp_actual": hp_max,
        "color": pkmn_base["color"],
        "pos_base": pos_base,
        "offset_x": 0,
        "parpadeo": 0,
    }


def construir_equipo_jugador(slots: list[dict], solo_basico: bool = False) -> list[dict]:
    """Un combatiente por cada slot ocupado, con el nivel de ese slot."""
    equipo = [
        armar_combatiente(sl["personaje"], sl["nivel"], POS_JUGADOR, solo_basico)
        for sl in slots if sl["personaje"] is not None
    ]
    if not equipo:
        equipo.append(armar_combatiente(COLECCION_BASE[0], 1, POS_JUGADOR, solo_basico))
    return equipo


def hay_reserva_viva(equipo: list[dict], activo: dict) -> bool:
    return any(p["hp_actual"] > 0 for p in equipo if p is not activo)


# ---------------------------------------------------------------- guardado automático

def ruta_guardado() -> str:
    ruta = os.environ.get("CRYSTAL_SAVE_PATH")
    if ruta:
        return ruta
    base = os.environ.get("ANDROID_PRIVATE") or os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "guardado.json")


def guardar_partida(slots: list[dict], cartera: dict, tutorial_progreso: int, ruta: str | None = None) -> bool:
    ruta = ruta or ruta_guardado()
    datos = {
        "version": VERSION_GUARDADO,
        "tutorial_progreso": tutorial_progreso,
        "puntos": cartera["puntos"],
        "slots": [
            {"personaje": sl["personaje"]["id"] if sl["personaje"] else None,
             "nivel": sl["nivel"], "puntos": sl["puntos"]}
            for sl in slots
        ],
    }
    try:
        tmp = ruta + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)
        os.replace(tmp, ruta)   # reemplazo atómico: un corte a medias no corrompe el guardado
        return True
    except OSError:
        return False


def _entero(v, minimo: int, maximo: int | None = None) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and v >= minimo and (maximo is None or v <= maximo)


def cargar_partida(ruta: str | None = None) -> dict | None:
    """Devuelve {'slots', 'cartera', 'tutorial_progreso'} o None si no hay guardado válido."""
    ruta = ruta or ruta_guardado()
    if not os.path.exists(ruta):
        return None
    try:
        with open(ruta, encoding="utf-8") as f:
            d = json.load(f)
        ids = {p["id"] for p in COLECCION_BASE}
        iniciales = set(INICIALES_IDS)
        assert isinstance(d, dict) and d.get("version") == VERSION_GUARDADO
        assert _entero(d["tutorial_progreso"], 0, len(TUTORIAL_IDS)) and _entero(d["puntos"], 0)
        assert isinstance(d["slots"], list) and len(d["slots"]) == MAX_EQUIPO
        slots = []
        for s in d["slots"]:
            assert s["personaje"] is None or s["personaje"] in ids
            assert s["personaje"] is None or s["personaje"] in iniciales or d["tutorial_progreso"] >= len(TUTORIAL_IDS)
            assert _entero(s["nivel"], 1, NIVEL_MAX) and _entero(s["puntos"], 0)
            if s["nivel"] < NIVEL_MAX:
                assert s["puntos"] < PUNTOS_POR_NIVEL[s["nivel"]]
            else:
                assert s["puntos"] == 0
            slots.append({"personaje": buscar_personaje(s["personaje"]) if s["personaje"] else None,
                          "nivel": s["nivel"], "puntos": s["puntos"]})
        return {"slots": slots, "cartera": {"puntos": d["puntos"]}, "tutorial_progreso": d["tutorial_progreso"]}
    except (OSError, ValueError, KeyError, TypeError, AssertionError):
        try:   # guardado dañado: lo aparto para no perderlo y empiezo de cero
            os.replace(ruta, ruta + ".dañado")
        except OSError:
            pass
        return None


# ---------------------------------------------------------------- combate

MSG_TURNO = "Tu turno: elige un ataque."


def iniciar_ronda(cb: dict, rng=random):
    """Nueva ronda: se decide el orden por velocidad antes de que elijas tu acción."""
    cb["orden"], cb["empate"] = orden_ronda(cb["jugador"], cb["rival"], rng)
    cb["cola"] = []
    cb["estado"] = "listo"
    cb["cambio_voluntario"] = False


def nuevo_combate(contexto: dict, entrenador: dict, equipo_jugador: list[dict], equipo_rival: list[dict],
                  mensaje: str, recompensa: int) -> dict:
    cb = {
        "contexto": contexto,  # {"tipo": "tutorial", "idx": n} | {"tipo": "normal"}
        "entrenador": entrenador,
        "recompensa": recompensa,
        "recompensa_dada": False,
        "equipo_jugador": equipo_jugador,
        "indice_jugador": 0,
        "jugador": equipo_jugador[0],
        "equipo_rival": equipo_rival,
        "indice_rival": 0,
        "rival": equipo_rival[0],
        # "listo", "animando_ataque", "elegir_cambio", "fin"
        "estado": "listo",
        "orden": [],          # ["jugador", "rival"] o ["rival", "jugador"] en esta ronda
        "empate": False,      # True si la velocidad fue igual y se sorteó
        "cola": [],           # acciones que faltan por ejecutar en la ronda
        "mov_jugador": 0,
        "cambio_voluntario": False,
        "resultado": None,    # "victoria" | "derrota"
        "timer_anim": 0,
        "mensaje": mensaje,
        "submensaje": "",
    }
    iniciar_ronda(cb)
    return cb


def nivel_equipo(slots: list[dict], n: int) -> int:
    """Nivel de matchmaking: promedio (redondeado) de los slots que usarás."""
    usados = slots[:max(1, n)]
    return max(1, int(sum(sl["nivel"] for sl in usados) / len(usados) + 0.5))


def equipo_tutorial(slots: list[dict], ids: list[str] | None = None) -> list[tuple[dict, int]]:
    """En el tutorial solo se usan los 4 iniciales (aunque tengas más desbloqueados). Devuelve [(criatura, nivel)]."""
    if ids is None:
        pares = [(sl["personaje"], sl["nivel"]) for sl in slots if sl["personaje"] and sl["personaje"]["inicial"]]
    else:
        pares = [(buscar_personaje(i), slots[k]["nivel"]) for k, i in enumerate(ids[:MAX_EQUIPO])]
    return pares or [(COLECCION_BASE[0], slots[0]["nivel"])]


def crear_combate_tutorial(idx: int, slots: list[dict], ids: list[str] | None = None) -> dict:
    """En el tutorial solo existe el ataque básico (poder 40) para ambos lados."""
    ent = ENTRENADORES[TUTORIAL_IDS[idx]]
    pares = equipo_tutorial(slots, ids)[:ent["max_equipo"]]
    equipo_j = [armar_combatiente(pk, niv, POS_JUGADOR, solo_basico=True) for pk, niv in pares]
    equipo_r = [armar_combatiente(buscar_personaje(pid), niv, POS_RIVAL, solo_basico=True) for pid, niv in ent["equipo"]]
    if len(equipo_r) == 1:
        msg = f"{ent['titulo']}: {equipo_j[0]['nombre']} (Nv.{equipo_j[0]['nivel_slot']}) vs {equipo_r[0]['nombre']} (Nv.{equipo_r[0]['nivel_slot']}). ¡Ataca!"
    else:
        msg = f"¡{ent['nombre']} envió a {equipo_r[0]['nombre']} (Nv.{equipo_r[0]['nivel_slot']}) [1/{len(equipo_r)}]! ¡Ataca!"
    cb = nuevo_combate({"tipo": "tutorial", "idx": idx}, ent, equipo_j, equipo_r, msg, ent["recompensa"])
    cb["submensaje"] = ent["desc"]
    return cb


def armar_equipo_aleatorio(cantidad: int, nivel: int, pool: list[dict], solo_basico: bool, rng=random) -> list[dict]:
    """Rival aleatorio: criaturas distintas sorteadas del pool disponible."""
    elegidos = rng.sample(pool, min(cantidad, len(pool)))
    while len(elegidos) < cantidad:
        elegidos.append(rng.choice(pool))
    return [armar_combatiente(pk, nivel, POS_RIVAL, solo_basico) for pk in elegidos]


def crear_combate_normal(slots: list[dict], evitar_id: str | None = None, rng=random,
                         tutorial_completo: bool = True) -> dict:
    """Matchmaking: rival aleatorio con tu mismo nivel o como máximo uno menos, y tantos Pokémon como tú.
    Los ataques de tipo y los personajes nuevos solo existen si ya terminaste el tutorial."""
    solo_basico = not tutorial_completo
    equipo_j = construir_equipo_jugador(slots, solo_basico)
    nivel_j = nivel_equipo(slots, len(equipo_j))
    nivel_r = rng.choice([nivel_j, max(1, nivel_j - 1)])
    candidatos = [b for b in BOT_IDS if b != evitar_id] or BOT_IDS
    bot = ENTRENADORES[rng.choice(candidatos)]
    equipo_r = armar_equipo_aleatorio(len(equipo_j), nivel_r, personajes_desbloqueados(tutorial_completo), solo_basico, rng)
    msg = f"¡{bot['nombre']} te desafía! Envió a {equipo_r[0]['nombre']} (Nv.{nivel_r}) [1/{len(equipo_r)}]."
    cb = nuevo_combate({"tipo": "normal"}, bot, equipo_j, equipo_r, msg, PUNTOS_VICTORIA)
    cb["submensaje"] = f"Tu nivel: {nivel_j}. Rival: Nv.{nivel_r}."
    return cb


def aplicar_recompensa(cb: dict, cartera: dict):
    """Guarda los puntos de la victoria en la cartera (una sola vez). El jugador decide en qué slot gastarlos."""
    if cb["recompensa_dada"] or cb["resultado"] != "victoria":
        return
    cb["recompensa_dada"] = True
    cartera["puntos"] += cb["recompensa"]
    cb["submensaje"] = f"+{cb['recompensa']} pts guardados (total: {cartera['puntos']}). Gástalos en Colección."


def puntos_para_max(slot: dict) -> int:
    """Puntos que aún admite el slot hasta llegar al nivel máximo."""
    if slot["nivel"] >= NIVEL_MAX:
        return 0
    return sum(PUNTOS_POR_NIVEL[n] for n in range(slot["nivel"], NIVEL_MAX)) - slot["puntos"]


def gastar_puntos(slot: dict, cartera: dict, cantidad: int) -> tuple[int, int]:
    """Pasa puntos de la cartera a un slot. Devuelve (puntos gastados, niveles subidos)."""
    cantidad = min(cantidad, cartera["puntos"], puntos_para_max(slot))
    if cantidad <= 0:
        return 0, 0
    antes = slot["nivel"]
    agregar_puntos_slot(slot, cantidad)
    cartera["puntos"] -= cantidad
    return cantidad, slot["nivel"] - antes


def _golpe_jugador(cb: dict):
    jug, riv = cb["jugador"], cb["rival"]
    mov = MOVIMIENTOS[jug["movs"][cb["mov_jugador"]]]
    daño, mult, stab = calcular_golpe(jug, riv, mov)
    riv["hp_actual"] = max(0, riv["hp_actual"] - daño)
    riv["parpadeo"] = FRAMES_ATAQUE
    jug["offset_x"] = 35
    cb["timer_anim"] = FRAMES_ATAQUE
    cb["estado"] = "animando_ataque"
    if daño > 0:
        cb["mensaje"] = f"¡{jug['nombre']} usó {mov['nombre']} e hizo {daño} de daño a {riv['nombre']}!"
    else:
        cb["mensaje"] = f"¡{jug['nombre']} usó {mov['nombre']}!"
    cb["submensaje"] = texto_efecto(mult, stab, riv)


def elegir_mov_rival(atacante: dict, defensor: dict) -> int:
    """El bot elige el ataque que más daño hace contra el Pokémon actual del jugador."""
    mejor, mejor_daño = 0, -1
    for i, mid in enumerate(atacante["movs"]):
        d = calcular_golpe(atacante, defensor, MOVIMIENTOS[mid])[0]
        if d > mejor_daño:
            mejor, mejor_daño = i, d
    return mejor


def ataque_rival(cb: dict) -> tuple[str, str]:
    """El rival golpea al jugador activo y arranca la animación. Devuelve (mensaje, efecto)."""
    jug, riv = cb["jugador"], cb["rival"]
    mov = MOVIMIENTOS[riv["movs"][elegir_mov_rival(riv, jug)]]
    daño, mult, stab = calcular_golpe(riv, jug, mov)
    jug["hp_actual"] = max(0, jug["hp_actual"] - daño)
    jug["parpadeo"] = FRAMES_ATAQUE
    riv["offset_x"] = -35
    cb["timer_anim"] = FRAMES_ATAQUE
    cb["estado"] = "animando_ataque"
    if daño > 0:
        msg = f"¡{riv['nombre']} usó {mov['nombre']} e hizo {daño} de daño!"
    else:
        msg = f"¡{riv['nombre']} usó {mov['nombre']}!"
    cb["mensaje"], cb["submensaje"] = msg, texto_efecto(mult, stab, jug)
    return cb["mensaje"], cb["submensaje"]


def _siguiente_accion(cb: dict):
    """Ejecuta la siguiente acción de la ronda; si ya no quedan (o alguien cayó), empieza una ronda nueva."""
    while cb["cola"]:
        actor = cb["cola"].pop(0)
        if cb["jugador"]["hp_actual"] <= 0 or cb["rival"]["hp_actual"] <= 0:
            continue
        if actor == "jugador":
            _golpe_jugador(cb)
        else:
            ataque_rival(cb)
        return
    _fin_ronda(cb)


def _fin_ronda(cb: dict):
    iniciar_ronda(cb)
    # El mensaje del último ataque se queda; si no hay efecto que mostrar, avisa que es tu turno.
    if not cb["submensaje"] or cb["submensaje"].startswith("Tu turno"):
        cb["submensaje"] = MSG_TURNO


def ejecutar_ataque_jugador(cb: dict, idx: int = 0):
    """Eliges tu ataque; la ronda se resuelve en el orden de velocidad (cb['orden'])."""
    if cb["estado"] != "listo":
        return
    if idx >= len(cb["jugador"]["movs"]):
        return
    cb["mov_jugador"] = idx
    cb["cola"] = list(cb["orden"])
    _siguiente_accion(cb)


def pedir_cambio(cb: dict, voluntario: bool):
    cb["estado"] = "elegir_cambio"
    cb["cambio_voluntario"] = voluntario


def cancelar_cambio(cb: dict):
    if cb["estado"] == "elegir_cambio" and cb["cambio_voluntario"]:
        cb["estado"] = "listo"
        cb["mensaje"] = "Tu turno: elige un ataque o Cambiar."
        cb["submensaje"] = ""


def elegir_cambio(cb: dict, idx: int) -> bool:
    equipo = cb["equipo_jugador"]
    if idx >= len(equipo):
        return False
    nuevo = equipo[idx]
    if nuevo is cb["jugador"] or nuevo["hp_actual"] <= 0:
        return False
    voluntario = cb["cambio_voluntario"]
    cb["indice_jugador"] = idx
    cb["jugador"] = nuevo
    nuevo["offset_x"] = 0
    nuevo["parpadeo"] = 0
    cb["cambio_voluntario"] = False
    if voluntario:
        # Cambiar gasta tu acción y va primero: el rival ataca al que entra, y luego empieza otra ronda.
        cb["cola"] = ["rival"]
        _siguiente_accion(cb)
        cb["submensaje"] = f"{cb['mensaje']} {cb['submensaje']}".strip()
        cb["mensaje"] = f"¡Adelante, {nuevo['nombre']}!"
    else:
        # Cambio forzado por debilitarse: no gasta acción y empieza una ronda nueva.
        iniciar_ronda(cb)
        cb["mensaje"] = f"¡Adelante, {nuevo['nombre']}!"
        cb["submensaje"] = MSG_TURNO
    return True


def _rival_derrotado(cb: dict):
    sig = cb["indice_rival"] + 1
    if sig < len(cb["equipo_rival"]):
        cb["indice_rival"] = sig
        cb["rival"] = cb["equipo_rival"][sig]
        iniciar_ronda(cb)
        cb["mensaje"] = (f"¡{cb['entrenador']['nombre']} envió a {cb['rival']['nombre']} "
                         f"(Nv.{cb['rival']['nivel_slot']}) [{sig + 1}/{len(cb['equipo_rival'])}]!")
        cb["submensaje"] = MSG_TURNO
        return
    cb["estado"] = "fin"
    cb["resultado"] = "victoria"
    if cb["contexto"]["tipo"] == "tutorial":
        cb["mensaje"] = f"¡Nivel superado: {cb['entrenador']['titulo']}!"
    else:
        cb["mensaje"] = f"¡Ganaste la partida contra {cb['entrenador']['nombre']}!"


def _jugador_derrotado(cb: dict):
    jug = cb["jugador"]
    if hay_reserva_viva(cb["equipo_jugador"], jug):
        pedir_cambio(cb, False)
        cb["mensaje"] = f"¡{jug['nombre']} fue debilitado!"
        cb["submensaje"] = "Elige a tu siguiente Pokémon."
    else:
        cb["estado"] = "fin"
        cb["resultado"] = "derrota"
        cb["mensaje"] = f"¡{jug['nombre']} fue debilitado!" if len(cb["equipo_jugador"]) == 1 \
            else "¡Todo tu equipo fue debilitado!"
        cb["submensaje"] = "Sube el nivel de tus slots en Colección o pulsa Reintentar."


def actualizar_combate(cb: dict):
    if cb["estado"] != "animando_ataque":
        return
    jug, riv = cb["jugador"], cb["rival"]
    cb["timer_anim"] -= 1
    for p in (jug, riv):
        if p["parpadeo"] > 0:
            p["parpadeo"] -= 1
    if cb["timer_anim"] > 0:
        return

    jug["offset_x"] = 0
    riv["offset_x"] = 0

    if riv["hp_actual"] <= 0:
        cb["cola"] = []
        _rival_derrotado(cb)
    elif jug["hp_actual"] <= 0:
        cb["cola"] = []
        _jugador_derrotado(cb)
    else:
        _siguiente_accion(cb)


# ---------------------------------------------------------------- dibujo

def dibujar_boton(pantalla, fuente, rect, texto, activo=True, color_base=(55, 65, 85), color_hover=(85, 105, 140)):
    sobre = rect.collidepoint(pygame.mouse.get_pos())
    color = (38, 42, 50) if not activo else (color_hover if sobre else color_base)
    pygame.draw.rect(pantalla, color, rect, border_radius=8)
    pygame.draw.rect(pantalla, (160, 175, 200), rect, 2, border_radius=8)
    txt = fuente.render(texto, True, (245, 245, 245) if activo else (130, 135, 145))
    pantalla.blit(txt, txt.get_rect(center=rect.center))


def dibujar_boton_mov(pantalla, fuente, fuente_mini, rect, mov, activo, stab, mult=1.0):
    sobre = rect.collidepoint(pygame.mouse.get_pos())
    nombre_t, color_t = TIPOS[mov["tipo"]]
    base = tuple(int(c * 0.40) for c in color_t)
    hover = tuple(int(c * 0.60) for c in color_t)
    pygame.draw.rect(pantalla, (38, 42, 50) if not activo else (hover if sobre else base), rect, border_radius=8)
    pygame.draw.rect(pantalla, color_t if activo else (80, 85, 95), rect, 2, border_radius=8)
    col = (245, 245, 245) if activo else (130, 135, 145)
    n = fuente.render(mov["nombre"], True, col)
    pantalla.blit(n, n.get_rect(center=(rect.centerx, rect.y + 15)))
    detalle = f"{nombre_t} {mov['poder']}" + (" +15%" if stab else "")
    d = fuente_mini.render(detalle, True, (210, 215, 225) if activo else (110, 115, 125))
    pantalla.blit(d, d.get_rect(center=(rect.centerx, rect.y + 34)))
    if mult != 1.0:   # etiqueta de efectividad contra el rival actual
        txt = "x0" if mult == 0 else ("x2" if mult > 1 else "x0.5")
        col = (70, 160, 85) if mult > 1 else (190, 70, 70) if mult > 0 else (110, 110, 120)
        tag = pygame.Rect(rect.right - 36, rect.y - 9, 34, 16)
        pygame.draw.rect(pantalla, col if activo else (80, 85, 95), tag, border_radius=8)
        t = fuente_mini.render(txt, True, (255, 255, 255))
        pantalla.blit(t, t.get_rect(center=tag.center))


def dibujar_chip_tipo(pantalla, fuente_mini, x_der, y, tipo):
    nombre, color = TIPOS[tipo]
    txt = fuente_mini.render(nombre, True, (20, 20, 20))
    r = pygame.Rect(0, 0, txt.get_width() + 14, 18)
    r.topright = (x_der, y)
    pygame.draw.rect(pantalla, color, r, border_radius=9)
    pantalla.blit(txt, txt.get_rect(center=r.center))


def dibujar_barra_simple(pantalla, x, y, w, h, hp_actual, hp_max):
    pygame.draw.rect(pantalla, (70, 70, 70), (x, y, w, h), border_radius=5)
    prop = max(0.0, min(1.0, hp_actual / max(1, hp_max)))
    color = (76, 175, 80) if prop > 0.5 else (255, 193, 7) if prop > 0.2 else (244, 67, 54)
    if prop > 0:
        pygame.draw.rect(pantalla, color, (x, y, max(4, int(w * prop)), h), border_radius=5)


def dibujar_panel_pokemon(pantalla, fuente, fuente_mini, x, y, ancho, p, extra=""):
    pygame.draw.rect(pantalla, (40, 44, 52), (x, y, ancho, 68), border_radius=8)
    pygame.draw.rect(pantalla, (120, 130, 145), (x, y, ancho, 68), 2, border_radius=8)
    pantalla.blit(fuente.render(f"{p['nombre']}  Nv.{p['nivel_slot']}{extra}", True, (245, 245, 245)), (x + 12, y + 7))
    dibujar_chip_tipo(pantalla, fuente_mini, x + ancho - 12, y + 8, p["tipo"])
    dibujar_barra_simple(pantalla, x + 12, y + 30, ancho - 24, 14, p["hp_actual"], p["hp_max"])
    pantalla.blit(fuente_mini.render(f"HP {p['hp_actual']}/{p['hp_max']}", True, (200, 208, 220)), (x + 12, y + 48))


def dibujar_panel_orden(pantalla, fuente_mini, cb):
    """Quién ataca primero en esta ronda (según velocidad; con empate se sortea)."""
    x, y, w, h = 470, 40, 310, 68
    pygame.draw.rect(pantalla, (40, 44, 52), (x, y, w, h), border_radius=8)
    pygame.draw.rect(pantalla, (120, 130, 145), (x, y, w, h), 2, border_radius=8)
    pantalla.blit(fuente_mini.render("Orden del turno (velocidad)", True, (170, 180, 200)), (x + 12, y + 7))
    if cb["empate"]:
        t = fuente_mini.render("Empate: sorteo 50/50", True, (255, 215, 90))
        pantalla.blit(t, (x + w - t.get_width() - 12, y + 7))
    jug, riv = cb["jugador"], cb["rival"]
    nombres = {"jugador": f"Tú · {jug['nombre']} (Vel {velocidad(jug)})",
               "rival": f"Rival · {riv['nombre']} (Vel {velocidad(riv)})"}
    for i, quien in enumerate(cb["orden"]):
        col = (120, 205, 140) if quien == "jugador" else (240, 150, 120)
        pantalla.blit(fuente_mini.render(f"{i + 1}.º {nombres[quien]}", True, col), (x + 12, y + 26 + i * 18))


def dibujar_indicadores_equipo(pantalla, x, y, equipo, activo):
    """Un círculo por Pokémon: verde = en pie, rojo oscuro = debilitado, borde blanco = activo."""
    for i, p in enumerate(equipo):
        cx = x + i * 18
        pygame.draw.circle(pantalla, (76, 175, 80) if p["hp_actual"] > 0 else (120, 50, 50), (cx, y), 6)
        pygame.draw.circle(pantalla, (255, 255, 255) if p is activo else (20, 20, 20), (cx, y), 6, 2)


def dibujar_escena_combate(pantalla, cb, fuente_texto, fuente_peq, fuente_mini):
    jug, riv = cb["jugador"], cb["rival"]

    pantalla.fill((92, 168, 92))
    pygame.draw.rect(pantalla, (124, 196, 110), (0, 220, ANCHO, 280))
    pygame.draw.rect(pantalla, (32, 35, 42), (0, 380, ANCHO, 120))
    pygame.draw.line(pantalla, (110, 120, 135), (0, 380), (ANCHO, 380), 3)

    for p in (jug, riv):
        pygame.draw.ellipse(pantalla, (72, 138, 72), (p["pos_base"][0] - 25, p["pos_base"][1] + 55, 130, 32))

    for p in (riv, jug):
        if p["hp_actual"] > 0 and (p["parpadeo"] % 4 < 2 or p["parpadeo"] == 0):
            img = cargar_sprite(p["id"], TAM_SPRITE, espejo=((p is riv) != (p["id"] in MIRA_IZQ)))
            x0, y0 = p["pos_base"][0] + p["offset_x"], p["pos_base"][1]
            if img:
                pantalla.blit(img, (x0 - 16, y0 - 34))          # centrado sobre la plataforma
            else:
                pygame.draw.rect(pantalla, p["color"], (x0 - 10, y0 - 12, 100, 90), border_radius=14)

    es_entrenador = len(cb["equipo_rival"]) > 1
    extra_riv = f" [{cb['indice_rival'] + 1}/{len(cb['equipo_rival'])}]" if es_entrenador else ""

    # Rival arriba a la izquierda, jugador abajo a la derecha: ninguna barra tapa un sprite.
    dibujar_panel_pokemon(pantalla, fuente_peq, fuente_mini, 20, 40, 310, riv, extra_riv)
    dibujar_panel_pokemon(pantalla, fuente_peq, fuente_mini, 470, 286, 310, jug)
    if cb["estado"] != "fin":
        dibujar_panel_orden(pantalla, fuente_mini, cb)

    if es_entrenador:
        dibujar_indicadores_equipo(pantalla, 32, 120, cb["equipo_rival"], riv)
    if len(cb["equipo_jugador"]) > 1:
        dibujar_indicadores_equipo(pantalla, 482, 368, cb["equipo_jugador"], jug)

    pantalla.blit(fuente_texto.render(cb["mensaje"], True, (255, 255, 255)), (25, 388))
    if cb["submensaje"]:
        pantalla.blit(fuente_peq.render(cb["submensaje"], True, (255, 225, 120)), (25, 414))


def dibujar_overlay_cambio(pantalla, cb, fuente_btn, fuente_texto, fuente_peq, rects):
    velo = pygame.Surface((ANCHO, 380), pygame.SRCALPHA)
    velo.fill((10, 12, 16, 190))
    pantalla.blit(velo, (0, 0))
    pygame.draw.rect(pantalla, (30, 35, 46), (20, 50, 760, 300), border_radius=10)
    pygame.draw.rect(pantalla, (120, 130, 145), (20, 50, 760, 300), 2, border_radius=10)
    if cb["cambio_voluntario"]:
        pantalla.blit(fuente_btn.render("Elige a tu Pokémon", True, (250, 250, 250)), (40, 70))
    else:
        pantalla.blit(fuente_btn.render(f"¡{cb['jugador']['nombre']} fue debilitado!", True, (244, 120, 110)), (40, 62))
        pantalla.blit(fuente_texto.render("Debes elegir a otro Pokémon para continuar.", True, (255, 225, 120)), (40, 94))

    pos_mouse = pygame.mouse.get_pos()
    for i, p in enumerate(cb["equipo_jugador"]):
        r = rects[i]
        activo = p is cb["jugador"]
        caido = p["hp_actual"] <= 0
        disponible = not activo and not caido
        borde = (255, 215, 90) if activo else (76, 175, 80) if (disponible and r.collidepoint(pos_mouse)) else (95, 110, 135)
        pygame.draw.rect(pantalla, (26, 30, 38) if caido else (42, 48, 62), r, border_radius=8)
        pygame.draw.rect(pantalla, borde, r, 3 if borde != (95, 110, 135) else 2, border_radius=8)
        mini = cargar_sprite(p["id"], 30)
        if mini and not caido:
            pantalla.blit(mini, (r.x + 10, r.y + 10))
        else:
            pygame.draw.rect(pantalla, (70, 70, 70) if caido else p["color"], (r.x + 12, r.y + 12, 26, 26), border_radius=6)
        pantalla.blit(fuente_texto.render(p["nombre"], True, (130, 135, 145) if caido else (245, 245, 245)), (r.x + 46, r.y + 14))
        nombre_t, color_t = TIPOS[p["tipo"]]
        pantalla.blit(fuente_peq.render(f"{nombre_t} · Nv.{p['nivel_slot']}", True, (130, 135, 145) if caido else color_t), (r.x + 12, r.y + 42))
        pantalla.blit(fuente_peq.render(f"HP {p['hp_actual']}/{p['hp_max']}", True, (190, 200, 215)), (r.x + 12, r.y + 60))
        dibujar_barra_simple(pantalla, r.x + 12, r.y + 82, r.w - 24, 10, p["hp_actual"], p["hp_max"])
        estado = "Debilitado" if caido else "En combate" if activo else "Pulsa para elegir"
        pantalla.blit(fuente_peq.render(estado, True, (244, 120, 110) if caido else (255, 225, 120) if activo else (175, 220, 180)), (r.x + 12, r.y + 100))


def dibujar_carta(pantalla, r, pk, seleccionada, fuente_nom, fuente_mini, bloqueada=None):
    """bloqueada: None = disponible; texto = motivo (la carta se ve apagada y no se puede elegir)."""
    pygame.draw.rect(pantalla, (30, 34, 44) if bloqueada else (42, 48, 62), r, border_radius=8)
    pygame.draw.rect(pantalla, (70, 76, 90) if bloqueada else (255, 215, 90) if seleccionada else (95, 110, 135), r,
                     3 if seleccionada and not bloqueada else 2, border_radius=8)
    mini = None if bloqueada else cargar_sprite(pk["id"], 22)
    if mini:
        pantalla.blit(mini, (r.x + 5, r.y + 4))
    else:
        pygame.draw.rect(pantalla, (80, 84, 94) if bloqueada else pk["color"], (r.x + 8, r.y + 8, 16, 16), border_radius=4)
    pantalla.blit(fuente_nom.render(pk["nombre"], True, (120, 125, 135) if bloqueada else (245, 245, 245)), (r.x + 30, r.y + 6))
    nombre_t, color_t = TIPOS[pk["tipo"]]
    if bloqueada:
        pantalla.blit(fuente_mini.render(bloqueada, True, (150, 155, 165)), (r.x + 8, r.y + 27))
        pantalla.blit(fuente_mini.render("???", True, (100, 105, 115)), (r.x + 8, r.y + 43))
        return
    pantalla.blit(fuente_mini.render(nombre_t, True, color_t), (r.x + 8, r.y + 27))
    vel = fuente_mini.render(f"Vel {pk['vel_base']}", True, (255, 215, 90))
    pantalla.blit(vel, (r.right - vel.get_width() - 8, r.y + 27))
    pantalla.blit(fuente_mini.render(f"HP{pk['hp_base']} AT{pk['atk_base']} DF{pk['def_base']}", True, (190, 200, 215)), (r.x + 8, r.y + 43))


# ---------------------------------------------------------------- programa

def etiqueta_boton_fin(cb: dict, n_tutorial: int) -> str:
    ctx = cb["contexto"]
    if cb["resultado"] == "derrota":
        return "Reintentar"
    if ctx["tipo"] == "tutorial":
        return "Siguiente nivel" if ctx["idx"] + 1 < n_tutorial else "¡A jugar!"
    return "Otra partida"


def crear_fuente(tam: int, negrita: bool = False):
    """Fuente incluida en assets/fonts (igual en Windows y Android); si falta, usa la del sistema."""
    archivo = "LiberationSans-Bold.ttf" if negrita else "LiberationSans-Regular.ttf"
    try:
        return pygame.font.Font(buscar_recurso(archivo, "fonts"), tam)
    except (pygame.error, FileNotFoundError, OSError):
        return pygame.font.SysFont("arial", tam, bold=negrita)


def crear_ventana():
    """SCALED: la pantalla lógica de 800x500 se ajusta sola a la del dispositivo (y el toque se traduce solo)."""
    try:
        return pygame.display.set_mode((ANCHO, ALTO), pygame.SCALED | pygame.RESIZABLE)
    except pygame.error:
        return pygame.display.set_mode((ANCHO, ALTO))


def main():
    pygame.init()
    pantalla = crear_ventana()
    pygame.display.set_caption("Crystal Arena")
    reloj = pygame.time.Clock()

    fuente_titulo = crear_fuente(34, True)
    fuente_btn = crear_fuente(21, True)
    fuente_texto = crear_fuente(17, True)
    fuente_nom = crear_fuente(15, True)
    fuente_peq = crear_fuente(15)
    fuente_mini = crear_fuente(13)

    slots = [
        {"personaje": COLECCION_BASE[0], "nivel": 1, "puntos": 0},
        {"personaje": None, "nivel": 1, "puntos": 0},
        {"personaje": None, "nivel": 1, "puntos": 0},
        {"personaje": None, "nivel": 1, "puntos": 0},
    ]
    tutorial_progreso = 0  # niveles de tutorial superados
    cartera = {"puntos": 0}  # puntos ganados y aún sin gastar
    aviso = "Elige una opción para comenzar."

    datos = cargar_partida()
    if datos:
        slots, cartera, tutorial_progreso = datos["slots"], datos["cartera"], datos["tutorial_progreso"]
        aviso = "Progreso cargado."

    pantalla_actual = "menu"  # "menu", "tutorial", "coleccion", "equipo", "combate"
    slot_seleccionado = 0
    personaje_seleccionado = COLECCION_BASE[0]
    seleccion_equipo: list[str] = []
    contexto_equipo = {"tipo": "normal"}
    combate = None
    n_tut = len(TUTORIAL_IDS)

    def guardar():
        guardar_partida(slots, cartera, tutorial_progreso)

    def tutorial_completo() -> bool:
        return tutorial_progreso >= n_tut

    def motivo_bloqueo(pk: dict, en_tutorial: bool) -> str | None:
        """None si puedes usarlo. En el tutorial solo valen los 4 iniciales."""
        if pk["inicial"]:
            return None
        if not tutorial_completo():
            return "Bloqueado"
        return "Solo fuera del tutorial" if en_tutorial else None

    def jugar_desbloqueado() -> bool:
        return (not REQUERIR_TUTORIAL) or tutorial_progreso >= n_tut

    def abrir_equipo(contexto: dict):
        nonlocal pantalla_actual, seleccion_equipo, aviso, contexto_equipo
        contexto_equipo = contexto
        en_tut = contexto["tipo"] == "tutorial"
        seleccion_equipo = [sl["personaje"]["id"] for sl in slots
                            if sl["personaje"] and motivo_bloqueo(sl["personaje"], en_tut) is None]
        pantalla_actual = "equipo"
        aviso = "Pulsa un personaje para añadirlo o quitarlo."

    def iniciar_tutorial(idx: int):
        nonlocal combate, pantalla_actual
        if ENTRENADORES[TUTORIAL_IDS[idx]]["max_equipo"] == 1:
            combate = crear_combate_tutorial(idx, slots)
            pantalla_actual = "combate"
        else:
            abrir_equipo({"tipo": "tutorial", "idx": idx})

    def accion_fin():
        nonlocal combate
        ctx = combate["contexto"]
        if ctx["tipo"] == "tutorial":
            if combate["resultado"] == "derrota":
                combate = crear_combate_tutorial(ctx["idx"], slots)
            elif ctx["idx"] + 1 < n_tut:
                iniciar_tutorial(ctx["idx"] + 1)
            else:
                abrir_equipo({"tipo": "normal"})
        else:
            combate = crear_combate_normal(slots, evitar_id=combate["entrenador"]["id"],
                                           tutorial_completo=tutorial_completo())

    def salir():
        guardar()
        pygame.quit()
        sys.exit()

    while True:
        reloj.tick(FPS)

        btn_jugar = pygame.Rect(240, 145, 320, 52)
        btn_tutorial = pygame.Rect(240, 210, 320, 52)
        btn_coleccion = pygame.Rect(240, 275, 320, 52)

        btn_volver = pygame.Rect(25, 442, 130, 40)
        btn_asignar = pygame.Rect(25, 346, 150, 40)
        btn_p5 = pygame.Rect(185, 346, 70, 40)
        btn_p25 = pygame.Rect(262, 346, 70, 40)
        btn_nivel = pygame.Rect(340, 346, 135, 40)
        btn_todo = pygame.Rect(483, 346, 110, 40)
        btn_cambiar = pygame.Rect(697, 440, 78, 46)
        btn_fin = pygame.Rect(555, 442, 220, 40)
        btn_combatir = pygame.Rect(555, 442, 220, 40)
        btn_cancelar_cambio = pygame.Rect(325, 290, 150, 40)

        rects_movs = [pygame.Rect(165 + i * 133, 440, 125, 46) for i in range(4)]
        rects_slots = [pygame.Rect(25 + i * 190, 256, 175, 80) for i in range(4)]
        rects_coleccion = [pygame.Rect(25 + (i % 5) * 150, 100 + (i // 5) * 68, 142, 62)
                           for i in range(len(COLECCION_BASE))]
        rects_cambio = [pygame.Rect(25 + i * 190, 130, 175, 125) for i in range(MAX_EQUIPO)]
        rects_tutorial = [pygame.Rect(25, 88 + i * 56, 750, 50) for i in range(n_tut)]

        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                salir()

            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_ESCAPE:
                    if pantalla_actual == "menu":
                        salir()
                    pantalla_actual = "menu"
                elif evento.key == pygame.K_SPACE and pantalla_actual == "combate" and combate:
                    if combate["estado"] == "listo":
                        ejecutar_ataque_jugador(combate, 0)
                    elif combate["estado"] == "fin":
                        accion_fin()

            if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                pos = evento.pos

                if pantalla_actual == "menu":
                    if btn_jugar.collidepoint(pos):
                        if jugar_desbloqueado():
                            abrir_equipo({"tipo": "normal"})
                        else:
                            aviso = f"Completa el tutorial para desbloquear Jugar ({tutorial_progreso}/{n_tut})."
                    elif btn_tutorial.collidepoint(pos):
                        pantalla_actual = "tutorial"
                        aviso = "Elige un nivel disponible para empezar."
                    elif btn_coleccion.collidepoint(pos):
                        pantalla_actual = "coleccion"
                        aviso = "Selecciona un Pokémon arriba, un slot abajo y pulsa 'Asignar a Slot'."

                elif pantalla_actual == "tutorial":
                    if btn_volver.collidepoint(pos):
                        pantalla_actual = "menu"
                    else:
                        for idx, r in enumerate(rects_tutorial):
                            if r.collidepoint(pos):
                                if idx <= tutorial_progreso:
                                    iniciar_tutorial(idx)
                                else:
                                    aviso = "Supera el nivel anterior para desbloquear este."
                                break

                elif pantalla_actual == "coleccion":
                    if btn_volver.collidepoint(pos):
                        pantalla_actual = "menu"

                    for idx, rect_pk in enumerate(rects_coleccion):
                        if rect_pk.collidepoint(pos):
                            if motivo_bloqueo(COLECCION_BASE[idx], False):
                                aviso = f"{COLECCION_BASE[idx]['nombre']} se desbloquea al terminar el tutorial."
                            else:
                                personaje_seleccionado = COLECCION_BASE[idx]
                                aviso = f"Seleccionaste a {personaje_seleccionado['nombre']}."

                    for idx, rect_sl in enumerate(rects_slots):
                        if rect_sl.collidepoint(pos):
                            slot_seleccionado = idx
                            aviso = f"Slot {idx + 1} seleccionado (Nv.{slots[idx]['nivel']})."

                    if btn_asignar.collidepoint(pos):
                        slots[slot_seleccionado]["personaje"] = personaje_seleccionado
                        aviso = f"{personaje_seleccionado['nombre']} asignado al Slot {slot_seleccionado + 1}."
                        guardar()

                    sl_sel = slots[slot_seleccionado]
                    pedido = None
                    if btn_p5.collidepoint(pos):
                        pedido = 5
                    elif btn_p25.collidepoint(pos):
                        pedido = 25
                    elif btn_todo.collidepoint(pos):
                        pedido = cartera["puntos"]
                    elif btn_nivel.collidepoint(pos):
                        falta = PUNTOS_POR_NIVEL.get(sl_sel["nivel"], 0) - sl_sel["puntos"]
                        if sl_sel["nivel"] >= NIVEL_MAX:
                            pedido = 0
                        elif cartera["puntos"] < falta:
                            aviso = f"Para subir de nivel necesitas {falta} pts y tienes {cartera['puntos']}."
                        else:
                            pedido = falta
                    if pedido is not None:
                        if sl_sel["nivel"] >= NIVEL_MAX:
                            aviso = f"El Slot {slot_seleccionado + 1} ya está al nivel máximo."
                        elif cartera["puntos"] <= 0:
                            aviso = "No tienes puntos. Gana batallas para conseguirlos."
                        else:
                            gastado, subidas = gastar_puntos(sl_sel, cartera, pedido)
                            aviso = f"Gastaste {gastado} pts en el Slot {slot_seleccionado + 1}."
                            if subidas:
                                aviso += f" ¡Subió a Nv.{sl_sel['nivel']} (+10% stats)!"
                            guardar()

                elif pantalla_actual == "equipo":
                    max_eq = ENTRENADORES[TUTORIAL_IDS[contexto_equipo["idx"]]]["max_equipo"] \
                        if contexto_equipo["tipo"] == "tutorial" else MAX_EQUIPO
                    if btn_volver.collidepoint(pos):
                        pantalla_actual = "menu"
                    elif btn_combatir.collidepoint(pos):
                        if seleccion_equipo:
                            if contexto_equipo["tipo"] == "tutorial":
                                # En el tutorial no se tocan tus slots: se usan los iniciales que elegiste.
                                combate = crear_combate_tutorial(contexto_equipo["idx"], slots, seleccion_equipo)
                            else:
                                for i in range(MAX_EQUIPO):
                                    slots[i]["personaje"] = buscar_personaje(seleccion_equipo[i]) if i < len(seleccion_equipo) else None
                                guardar()
                                combate = crear_combate_normal(slots, tutorial_completo=tutorial_completo())
                            pantalla_actual = "combate"
                        else:
                            aviso = "Elige al menos 1 Pokémon para combatir."
                    else:
                        for idx, rect_pk in enumerate(rects_coleccion):
                            if rect_pk.collidepoint(pos):
                                pk = COLECCION_BASE[idx]
                                if motivo_bloqueo(pk, contexto_equipo["tipo"] == "tutorial"):
                                    aviso = (f"{pk['nombre']} se desbloquea al terminar el tutorial." if not tutorial_completo()
                                             else f"{pk['nombre']} no se puede usar en el tutorial.")
                                elif pk["id"] in seleccion_equipo:
                                    seleccion_equipo.remove(pk["id"])
                                    aviso = f"{pk['nombre']} quitado del equipo."
                                elif len(seleccion_equipo) >= max_eq:
                                    aviso = f"Máximo {max_eq} en este nivel. Quita uno antes de añadir otro."
                                else:
                                    seleccion_equipo.append(pk["id"])
                                    aviso = f"{pk['nombre']} añadido al equipo."

                elif pantalla_actual == "combate" and combate:
                    est = combate["estado"]
                    if btn_volver.collidepoint(pos):
                        pantalla_actual = "menu"
                    elif est == "fin":
                        if btn_fin.collidepoint(pos):
                            accion_fin()
                    elif est == "elegir_cambio":
                        for i, r in enumerate(rects_cambio[:len(combate["equipo_jugador"])]):
                            if r.collidepoint(pos) and elegir_cambio(combate, i):
                                break
                        else:
                            if combate["cambio_voluntario"] and btn_cancelar_cambio.collidepoint(pos):
                                cancelar_cambio(combate)
                    elif est == "listo":
                        n_movs = len(combate["jugador"]["movs"])
                        clic_mov = next((i for i, r in enumerate(rects_movs[:n_movs]) if r.collidepoint(pos)), None)
                        if clic_mov is not None:
                            ejecutar_ataque_jugador(combate, clic_mov)
                        elif (len(combate["equipo_jugador"]) > 1
                              and hay_reserva_viva(combate["equipo_jugador"], combate["jugador"])
                              and btn_cambiar.collidepoint(pos)):
                            pedir_cambio(combate, True)

        if pantalla_actual == "combate" and combate:
            actualizar_combate(combate)
            if combate["estado"] == "fin" and combate["resultado"] == "victoria" and not combate["recompensa_dada"]:
                aplicar_recompensa(combate, cartera)
                if combate["contexto"]["tipo"] == "tutorial":
                    tutorial_progreso = max(tutorial_progreso, combate["contexto"]["idx"] + 1)
                    if tutorial_progreso >= n_tut:
                        combate["submensaje"] = "¡Tutorial completo! Desbloqueaste 5 personajes y los ataques de tipo."
                guardar()

        # ------------------------------------------------------------ render
        if pantalla_actual == "combate" and combate:
            dibujar_escena_combate(pantalla, combate, fuente_texto, fuente_peq, fuente_mini)
            dibujar_boton(pantalla, fuente_peq, btn_volver, "Menú")
            est = combate["estado"]

            if est == "fin":
                dibujar_boton(pantalla, fuente_peq, btn_fin, etiqueta_boton_fin(combate, n_tut),
                              color_base=(45, 95, 145), color_hover=(65, 125, 185))
            elif est == "elegir_cambio":
                dibujar_overlay_cambio(pantalla, combate, fuente_btn, fuente_texto, fuente_peq, rects_cambio)
                if combate["cambio_voluntario"]:
                    dibujar_boton(pantalla, fuente_peq, btn_cancelar_cambio, "Cancelar")
            else:
                puede_actuar = est == "listo"
                jug = combate["jugador"]
                for i, mid in enumerate(jug["movs"]):
                    mov = MOVIMIENTOS[mid]
                    dibujar_boton_mov(pantalla, fuente_nom, fuente_mini, rects_movs[i], mov, puede_actuar,
                                      mov["tipo"] == jug["tipo"], efectividad(mov["tipo"], combate["rival"]["tipo"]))
                if len(combate["equipo_jugador"]) > 1:
                    puede_cambiar = puede_actuar and hay_reserva_viva(combate["equipo_jugador"], jug)
                    dibujar_boton(pantalla, fuente_mini, btn_cambiar, "Cambiar", activo=puede_cambiar,
                                  color_base=(45, 95, 145), color_hover=(65, 125, 185))

        else:
            pantalla.fill((26, 30, 38))

            if pantalla_actual == "menu":
                titulo = fuente_titulo.render("CRYSTAL ARENA", True, (250, 250, 250))
                sub = fuente_texto.render("Menú Principal", True, (170, 185, 210))
                pantalla.blit(titulo, titulo.get_rect(center=(ANCHO // 2, 75)))
                pantalla.blit(sub, sub.get_rect(center=(ANCHO // 2, 115)))

                libre = jugar_desbloqueado()
                dibujar_boton(pantalla, fuente_btn, btn_jugar, "Jugar" if libre else "Jugar (bloqueado)", activo=libre,
                              color_base=(55, 120, 75), color_hover=(75, 155, 95))
                dibujar_boton(pantalla, fuente_btn, btn_tutorial, f"Tutorial ({tutorial_progreso}/{n_tut})")
                dibujar_boton(pantalla, fuente_btn, btn_coleccion, "Colección")

                for i, sl in enumerate(slots):
                    r = pygame.Rect(25 + i * 190, 350, 175, 75)
                    pygame.draw.rect(pantalla, (38, 44, 56), r, border_radius=8)
                    pygame.draw.rect(pantalla, (90, 105, 130), r, 2, border_radius=8)
                    nom = sl["personaje"]["nombre"] if sl["personaje"] else "Vacío"
                    t1 = fuente_peq.render(f"Slot {i + 1} - Nv.{sl['nivel']}", True, (220, 230, 245))
                    t2 = fuente_btn.render(nom, True, sl["personaje"]["color"] if sl["personaje"] else (130, 135, 145))
                    pantalla.blit(t1, (r.x + 10, r.y + 8))
                    pantalla.blit(t2, (r.x + 10, r.y + 34))
                pantalla.blit(fuente_peq.render(aviso, True, (255, 225, 120)), (25, 445))
                t_g = fuente_mini.render("Guardado automático", True, (110, 120, 140))
                pantalla.blit(t_g, (ANCHO - t_g.get_width() - 25, 470))
                t_p = fuente_btn.render(f"Puntos: {cartera['puntos']}", True, (255, 215, 90))
                pantalla.blit(t_p, (ANCHO - t_p.get_width() - 25, 30))

            elif pantalla_actual == "tutorial":
                pantalla.blit(fuente_titulo.render("TUTORIAL", True, (255, 215, 90)), (25, 25))
                for idx, r in enumerate(rects_tutorial):
                    ent = ENTRENADORES[TUTORIAL_IDS[idx]]
                    hecho = idx < tutorial_progreso
                    disponible = idx == tutorial_progreso
                    bloqueado = idx > tutorial_progreso
                    sobre = r.collidepoint(pygame.mouse.get_pos()) and not bloqueado
                    pygame.draw.rect(pantalla, (48, 56, 74) if sobre else (38, 44, 56), r, border_radius=8)
                    borde = (76, 175, 80) if hecho else (255, 215, 90) if disponible else (70, 76, 90)
                    pygame.draw.rect(pantalla, borde, r, 2, border_radius=8)
                    col_txt = (130, 135, 145) if bloqueado else (245, 245, 245)
                    estado_txt = "Superado - repetir" if hecho else "Disponible" if disponible else "Bloqueado"
                    pantalla.blit(fuente_texto.render(f"{idx + 1}. {ent['titulo']}", True, col_txt), (r.x + 14, r.y + 6))
                    pantalla.blit(fuente_peq.render(ent["desc"], True, (150, 160, 180) if bloqueado else (190, 200, 215)), (r.x + 14, r.y + 28))
                    t_est = fuente_peq.render(estado_txt, True, borde)
                    pantalla.blit(t_est, (r.right - t_est.get_width() - 14, r.y + 8))
                dibujar_boton(pantalla, fuente_btn, btn_volver, "Menú")
                pantalla.blit(fuente_peq.render(aviso, True, (255, 225, 120)), (180, 454))

            elif pantalla_actual in ("coleccion", "equipo"):
                en_equipo = pantalla_actual == "equipo"
                es_tut = en_equipo and contexto_equipo["tipo"] == "tutorial"
                max_eq = ENTRENADORES[TUTORIAL_IDS[contexto_equipo["idx"]]]["max_equipo"] if es_tut else MAX_EQUIPO
                cab = "ELIGE TU EQUIPO" if en_equipo else "COLECCIÓN Y SLOTS"
                pantalla.blit(fuente_titulo.render(cab, True, (250, 250, 250)), (25, 25))
                if not en_equipo:
                    t_p = fuente_btn.render(f"Puntos: {cartera['puntos']}", True, (255, 215, 90))
                    pantalla.blit(t_p, (ANCHO - t_p.get_width() - 25, 32))
                lbl = f"1. Pulsa para añadir o quitar del equipo (máx. {max_eq}):" if en_equipo \
                    else "1. Elige un personaje de tu colección:"
                pantalla.blit(fuente_texto.render(lbl, True, (180, 195, 220)), (25, 76))

                for idx, pk in enumerate(COLECCION_BASE):
                    r = rects_coleccion[idx]
                    es_sel = (pk["id"] in seleccion_equipo) if en_equipo else (personaje_seleccionado["id"] == pk["id"])
                    dibujar_carta(pantalla, r, pk, es_sel, fuente_nom, fuente_mini,
                                  motivo_bloqueo(pk, en_equipo and contexto_equipo["tipo"] == "tutorial"))
                    if en_equipo and es_sel:
                        orden = seleccion_equipo.index(pk["id"]) + 1
                        pygame.draw.circle(pantalla, (255, 215, 90), (r.right - 15, r.bottom - 15), 10)
                        num = fuente_nom.render(str(orden), True, (30, 30, 30))
                        pantalla.blit(num, num.get_rect(center=(r.right - 15, r.bottom - 15)))

                lbl2 = "2. Tu equipo: el orden decide qué slot (y nivel) usa cada uno:" if en_equipo \
                    else "2. Elige un slot (1-4) y asígnale el personaje o súmale puntos:"
                pantalla.blit(fuente_texto.render(lbl2, True, (180, 195, 220)), (25, 236))

                for idx, sl in enumerate(slots):
                    r = rects_slots[idx]
                    if en_equipo:
                        pk = buscar_personaje(seleccion_equipo[idx]) if idx < len(seleccion_equipo) else None
                        resaltado = pk is not None
                    else:
                        pk = sl["personaje"]
                        resaltado = slot_seleccionado == idx
                    pygame.draw.rect(pantalla, (38, 44, 56), r, border_radius=8)
                    pygame.draw.rect(pantalla, (76, 175, 80) if resaltado else (95, 110, 135), r, 3 if resaltado else 2, border_radius=8)
                    req = "MAX" if sl["nivel"] >= NIVEL_MAX else f"{sl['puntos']}/{PUNTOS_POR_NIVEL[sl['nivel']]}"
                    pantalla.blit(fuente_peq.render(f"Slot {idx + 1} | Nv.{sl['nivel']} ({req})", True, (220, 230, 245)), (r.x + 10, r.y + 6))
                    pantalla.blit(fuente_btn.render(pk["nombre"] if pk else "Vacío", True, pk["color"] if pk else (130, 135, 145)), (r.x + 10, r.y + 26))
                    if pk:
                        hp_esc = stat_en_nivel(pk["hp_base"], sl["nivel"])
                        pantalla.blit(fuente_mini.render(f"{TIPOS[pk['tipo']][0]} · HP Nv.{sl['nivel']}: {hp_esc}", True, (175, 220, 180)), (r.x + 10, r.y + 58))

                dibujar_boton(pantalla, fuente_btn, btn_volver, "Menú")
                if en_equipo:
                    if es_tut:
                        ent = ENTRENADORES[TUTORIAL_IDS[contexto_equipo["idx"]]]
                        niv = "-".join(str(n) for _, n in ent["equipo"])
                        info = f"{ent['titulo']} - rival: {ent['nombre']}, {len(ent['equipo'])} Pokémon (Nv. {niv}). Solo ataque básico."
                    else:
                        L = nivel_equipo(slots, len(seleccion_equipo) or 1)
                        info = f"Matchmaking: tu nivel de equipo es {L}. Rival Nv.{L}" + (f" o Nv.{L - 1}." if L > 1 else ".")
                    pantalla.blit(fuente_peq.render(info, True, (170, 215, 255)), (25, 350))
                    dibujar_boton(pantalla, fuente_peq, btn_combatir, "¡Combatir!", activo=bool(seleccion_equipo),
                                  color_base=(55, 120, 75), color_hover=(75, 155, 95))
                    pantalla.blit(fuente_peq.render(aviso, True, (255, 225, 120)), (25, 378))
                else:
                    dibujar_boton(pantalla, fuente_peq, btn_asignar, "Asignar a Slot",
                                  color_base=(45, 95, 145), color_hover=(65, 125, 185))
                    for rect, txt in ((btn_p5, "+5 pts"), (btn_p25, "+25 pts"), (btn_nivel, "Subir nivel"), (btn_todo, "Todo")):
                        dibujar_boton(pantalla, fuente_peq, rect, txt, color_base=(55, 120, 75), color_hover=(75, 155, 95))
                    sl_sel = slots[slot_seleccionado]
                    req = "MAX" if sl_sel["nivel"] >= NIVEL_MAX else f"{sl_sel['puntos']}/{PUNTOS_POR_NIVEL[sl_sel['nivel']]}"
                    pantalla.blit(fuente_peq.render(f"Slot {slot_seleccionado + 1} seleccionado: Nv.{sl_sel['nivel']} ({req}). Gasta tus puntos como quieras.",
                                                    True, (170, 215, 255)), (25, 394))
                    movs_txt = ", ".join(f"{MOVIMIENTOS[m]['nombre']} ({TIPOS[MOVIMIENTOS[m]['tipo']][0]} {MOVIMIENTOS[m]['poder']})"
                                         for m in personaje_seleccionado["movs"])
                    prefijo = (f"Ataques de {personaje_seleccionado['nombre']}" if tutorial_completo()
                               else f"{personaje_seleccionado['nombre']} aprenderá al terminar el tutorial")
                    pantalla.blit(fuente_mini.render(f"{prefijo}: {movs_txt}",
                                                     True, (200, 208, 220) if tutorial_completo() else (150, 155, 165)), (25, 416))
                    pantalla.blit(fuente_peq.render(aviso, True, (255, 225, 120)), (180, 454))

        pygame.display.flip()


if __name__ == "__main__":
    main()
