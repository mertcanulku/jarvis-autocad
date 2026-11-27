"""Dosya yerleri: paketli (exe) ve geliştirme (python -m jarvis) için."""
from __future__ import annotations

import os
import sys
from pathlib import Path


def paketli() -> bool:
    return bool(getattr(sys, "frozen", False))


def ayar_yolu() -> Path:
    """Paketli: %APPDATA%\Jarvis\ayarlar.yaml (güncelleme ayarı ezmesin). Geliştirme: çalışma klasörü."""
    if paketli():
        return Path(os.environ.get("APPDATA") or Path.home()) / "Jarvis" / "ayarlar.yaml"
    return Path("ayarlar.yaml")


def jarvis_exe() -> Path | None:
    """Botu başlatan exe (yalnız paketli sürümde)."""
    if not paketli():
        return None
    exe = Path(sys.executable).with_name("Jarvis.exe")
    return exe if exe.is_file() else None


def gorsel_klasoru() -> Path:
    if paketli():
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent)) / "gorseller"
    return Path(__file__).resolve().parents[1] / "paket" / "gorseller"


def baslangic_kisayolu() -> Path:
    return (Path(os.environ.get("APPDATA") or Path.home()) / "Microsoft" / "Windows" / "Start Menu"
            / "Programs" / "Startup" / "Jarvis.lnk")
