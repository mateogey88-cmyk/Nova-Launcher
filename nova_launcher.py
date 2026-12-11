#!/usr/bin/env python3
"""
NovaLauncher 0.9 - launcher de Minecraft Java Edition en un solo archivo.

Novedades de la 0.9:
  * Cuentas 100% locales, con dueño único y administradores controlados por el dueño.
  * Novedades publicadas localmente y navegación inferior flotante.

Novedades de la 0.7:
  * Cuentas con contraseña (locales de este PC) y roles: administrador / usuario
  * Panel de administración: cuentas, permisos, actividad, sistema

Novedades de la 0.6:
  * Pantalla de inicio nocturna con novedades, estado de servicios y tus instancias
  * Asistente IA (Claude): recomienda mods y explica los errores de la consola

Novedades de la 0.5:
  * Interfaz nueva: pantalla de inicio con paisaje, barra lateral de iconos y barra de juego
  * Tienda de mods, texturas y shaders (Modrinth) con cuadrícula; instancia Vanilla -> Fabric en 1 clic

Novedades de la 0.4:
  * Buscador e instalador de mods (Modrinth), con dependencias automáticas
  * Duplicar instancias, tiempo jugado, colores por instancia
  * Detección de cierres con error del juego

Novedades de la 0.3:
  * Instancias: varias versiones/instalaciones a la vez, cada una con sus mods,
    mundos, RAM y opciones propias
  * Mod loaders: Fabric, Quilt, Forge y NeoForge
  * Más opciones: resolución del juego, pantalla completa, argumentos JVM,
    perfil de rendimiento, Java personalizado
  * Interfaz más grande y nítida (soporte de pantallas de alta resolución)

Requisitos: Python 3.8+ (con tkinter, ya viene en el instalador de python.org)
Uso:        python nova_launcher.py
"""

import glob
import hashlib
import hmac
import json
import os
import platform
import queue
import re
import shlex
import shutil
import stat
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed

APP_NAME = "NovaLauncher"
APP_VERSION = "0.9"
UA = f"NovaLauncher/{APP_VERSION} (launcher de Minecraft para amigos)"


MANIFEST_URL = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
RUNTIME_ALL_URL = (
    "https://launchermeta.mojang.com/v1/products/java-runtime/"
    "2ec0cc96c44e5a76b9c8b7c39df7210883d12871/all.json"
)
ASSET_BASE = "https://resources.download.minecraft.net/"

FABRIC_META = "https://meta.fabricmc.net/v2/versions/loader"
QUILT_META = "https://meta.quiltmc.org/v3/versions/loader"
FORGE_PROMOS = "https://files.minecraftforge.net/net/minecraftforge/forge/promotions_slim.json"
FORGE_MAVEN = "https://maven.minecraftforge.net/net/minecraftforge/forge"
NEOFORGE_API = "https://maven.neoforged.net/api/maven/versions/releases/net/neoforged/neoforge"
NEOFORGE_MAVEN = "https://maven.neoforged.net/releases/net/neoforged/neoforge"

LOADER_NAMES = {"vanilla": "Vanilla", "fabric": "Fabric", "quilt": "Quilt",
                "forge": "Forge", "neoforge": "NeoForge"}

JVM_PRESETS = {
    "Por defecto": [],
    "Rendimiento (G1GC)": ["-XX:+UseG1GC", "-XX:+UnlockExperimentalVMOptions",
                           "-XX:G1NewSizePercent=20", "-XX:G1ReservePercent=20",
                           "-XX:MaxGCPauseMillis=50", "-XX:G1HeapRegionSize=32M"],
    "Bajo consumo (SerialGC)": ["-XX:+UseSerialGC", "-Xss1M"],
}


# --------------------------------------------------------------------------
# Rutas
# --------------------------------------------------------------------------
def _base_dir():
    if sys.platform == "win32":
        base = os.environ.get("APPDATA", os.path.expanduser("~"))
