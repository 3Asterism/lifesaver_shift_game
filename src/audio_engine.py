"""音频引擎：负责多档危险度 BGM 平滑切换循环与交互 SFX 播放。"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, Optional


class AudioEngine:
    def __init__(self, assets_dir: Path):
        self.assets_dir = assets_dir
        self.enabled = False
        self.muted = False
        self.volume = 0.65
        self.current_bgm: Optional[str] = None
        self._sfx_cache: Dict[str, object] = {}
        self._mixer = None

        try:
            import pygame

            pygame.mixer.pre_init(44100, -16, 2, 1024)
            pygame.mixer.init()
            self._mixer = pygame.mixer
            self.enabled = True
            self._preload_sfx()
        except Exception as exc:
            print(f"[AudioEngine] 音频初始化降级为静音模式: {exc}")
            self.enabled = False

    def _preload_sfx(self):
        if not self.enabled or self._mixer is None:
            return
        sfx_dir = self.assets_dir / "audio" / "sfx"
        if not sfx_dir.exists():
            return
        for wav in sfx_dir.glob("*.wav"):
            try:
                snd = self._mixer.Sound(str(wav))
                snd.set_volume(self.volume * 0.9)
                self._sfx_cache[wav.stem] = snd
            except Exception as exc:
                print(f"[AudioEngine] 加载音效失败 {wav.name}: {exc}")

    def play_bgm(self, rel_path: str, force: bool = False):
        if not self.enabled or self._mixer is None:
            return
        if not force and self.current_bgm == rel_path:
            return
        full_path = self.assets_dir / rel_path
        if not full_path.exists():
            return
        try:
            # 避免 fadeout() 同步阻塞 Qt 主线程，直接切换并平滑淡入
            if self._mixer.music.get_busy():
                self._mixer.music.stop()
            self._mixer.music.load(str(full_path))
            self._mixer.music.set_volume(0.0 if self.muted else self.volume * 0.72)
            self._mixer.music.play(loops=-1, fade_ms=320)
            self.current_bgm = rel_path
        except Exception as exc:
            print(f"[AudioEngine] 播放 BGM 失败 {rel_path}: {exc}")

    def play_sfx(self, name: str):
        if not self.enabled or self.muted or self._mixer is None:
            return
        snd = self._sfx_cache.get(name)
        if snd is not None:
            try:
                snd.set_volume(self.volume * 0.92)
                snd.play()
            except Exception:
                pass

    def set_volume(self, value: float):
        self.volume = max(0.0, min(1.0, float(value)))
        if not self.enabled or self._mixer is None:
            return
        if not self.muted:
            self._mixer.music.set_volume(self.volume * 0.72)

    def set_muted(self, muted: bool):
        self.muted = bool(muted)
        if not self.enabled or self._mixer is None:
            return
        self._mixer.music.set_volume(0.0 if self.muted else self.volume * 0.72)

    def shutdown(self):
        if self.enabled and self._mixer is not None:
            try:
                self._mixer.music.stop()
                self._mixer.quit()
            except Exception:
                pass
