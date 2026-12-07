"""Director de música: decide qué tema suena según la partida. Lógica pura, sin pygame.

Cada frame recibe un `MusicInput` (pantalla, jefe vivo con su categoría y fase,
jefes vencidos y volumen) y le habla a un `AudioAdapter`: el real usa `pygame.mixer.music`
(game/audio/playback.py) y los tests usan uno falso. Los fundidos los hace el director
subiendo y bajando el volumen, así se testean con tiempo simulado.
"""

import random
from dataclasses import dataclass
from enum import Enum
from typing import Protocol

from game.audio.music_defs import (
    MUSIC_SETTINGS,
    MUSIC_TRACKS,
    PRIORITY,
    MusicSettings,
    MusicTrack,
    Situation,
    select_track,
)
from game.ui.menu import Screen


class AudioAdapter(Protocol):
    def play(self, track: MusicTrack) -> None:
        """Empieza la pista desde el principio (en bucle si `track.loops`)."""

    def stop(self) -> None: ...

    def set_volume(self, volume: float) -> None:
        """Volumen final, de 0 a 1."""


@dataclass(frozen=True)
class MusicInput:
    screen: Enum  # Screen o una pantalla registrada por una feature (suena la del menú)
    boss_alive: bool
    bosses_defeated: int  # contador: si sube, suena la victoria
    volume: float  # general, ya con el silencio aplicado (0 = silencio)
    boss_tier: str | None = None  # BossTierDef.label del jefe en pelea
    boss_phase: int = 0  # fase actual del jefe en pelea


def active_situations(inp: MusicInput, victory: bool) -> set[Situation]:
    if inp.screen is Screen.GAME_OVER:
        return {Situation.GAME_OVER}
    if inp.screen is not Screen.PLAYING:
        return {Situation.MENU}
    active = {Situation.EXPLORE}
    if victory:
        active.add(Situation.VICTORY)
    if inp.boss_alive:
        active.add(Situation.BOSS)
    return active


def choose_situation(active: set[Situation]) -> Situation:
    """La de mayor prioridad: game over > victoria > jefe > exploración."""
    if Situation.MENU in active:
        return Situation.MENU
    return next(s for s in PRIORITY if s in active)


class MusicDirector:
    def __init__(
        self,
        audio: AudioAdapter,
        rng: random.Random,
        tracks: tuple[MusicTrack, ...] = MUSIC_TRACKS,
        settings: MusicSettings = MUSIC_SETTINGS,
    ) -> None:
        self.audio = audio
        self.rng = rng
        self.tracks = tracks
        self.settings = settings
        self.situation: Situation | None = None
        self.current: MusicTrack | None = None  # la que suena (o se está apagando)
        self.pending: MusicTrack | None = None  # la que entra cuando termina el fundido
        self.played = 0.0  # s que lleva sonando `current`
        self.gain = 0.0  # envolvente del fundido, de 0 a 1
        self.fading_out = False
        self.victory_left = 0.0  # s que le quedan a la fanfarria
        self.bosses_defeated: int | None = None
        self.last_explore: MusicTrack | None = None
        # Categoría y fase del último jefe visto: la victoria elige su fanfarria con
        # esto, porque el frame en que cae el jefe ya no hay pelea.
        self.boss_tier: str | None = None
        self.boss_phase = 0
        self.victory_track: MusicTrack | None = None
        self._volume_sent: float | None = None

    def update(self, dt: float, inp: MusicInput) -> None:
        if inp.boss_tier is not None:
            self.boss_tier, self.boss_phase = inp.boss_tier, inp.boss_phase
        self._track_victory(dt, inp)
        situation = choose_situation(active_situations(inp, self.victory_left > 0))
        if situation is not self.situation:
            self.situation = situation
            self._switch_to(self._pick(situation))
        elif situation is Situation.BOSS:
            self._follow(self._pick(situation))  # cambio de fase: tema más intenso
        elif self._finished():
            self._on_finished()
        self._advance_fade(dt)
        self._send_volume(inp.volume)

    # --- Qué suena -------------------------------------------------------------

    def _track_victory(self, dt: float, inp: MusicInput) -> None:
        self.victory_left = max(0.0, self.victory_left - dt)
        known = self.bosses_defeated
        self.bosses_defeated = inp.bosses_defeated
        if known is not None and inp.bosses_defeated > known:
            self.victory_track = select_track(self.tracks, Situation.VICTORY, self.boss_tier)
            self.victory_left = self.victory_track.duration
            self.boss_tier, self.boss_phase = None, 0  # el próximo jefe trae los suyos

    def _pick(self, situation: Situation) -> MusicTrack:
        if situation is Situation.EXPLORE:
            # Rota sin repetir el mismo dos veces seguidas (ni al volver del jefe).
            options = [
                t for t in self.tracks if t.situation is situation and t is not self.last_explore
            ]
            track = self.rng.choice(options)
            self.last_explore = track
            return track
        if situation is Situation.VICTORY and self.victory_track is not None:
            return self.victory_track
        return select_track(self.tracks, situation, self.boss_tier, self.boss_phase)

    def _finished(self) -> bool:
        c = self.current
        return c is not None and not c.loops and self.pending is None and self.played >= c.duration

    def _on_finished(self) -> None:
        """Una pista sin bucle terminó: la exploración pasa a otro tema; el resto calla."""
        if self.situation is Situation.EXPLORE:
            self._start(self._pick(Situation.EXPLORE))
        else:
            self.audio.stop()
            self.current = None

    # --- Fundidos --------------------------------------------------------------

    def _switch_to(self, track: MusicTrack) -> None:
        if self.current is None:
            self._start(track)
        else:
            self.pending = track
            self.fading_out = True

    def _follow(self, track: MusicTrack) -> None:
        """Pasa a `track` con fundido si no es la que suena o la que ya está por entrar."""
        if track is not (self.pending or self.current):
            self._switch_to(track)

    def _start(self, track: MusicTrack) -> None:
        self.current, self.pending = track, None
        self.played, self.gain, self.fading_out = 0.0, 0.0, False
        self._volume_sent = None
        self.audio.set_volume(0.0)
        self.audio.play(track)

    def _advance_fade(self, dt: float) -> None:
        if self.current is None:
            return
        self.played += dt
        if self.fading_out:
            self.gain = max(0.0, self.gain - dt / self.settings.fade_out)
            if self.gain == 0.0:
                self.audio.stop()
                self.current = None
                if self.pending is not None:
                    self._start(self.pending)
        else:
            self.gain = min(1.0, self.gain + dt / self.settings.fade_in)

    def _send_volume(self, master: float) -> None:
        """Le manda el volumen al audio solo si cambió (no hace falta todos los frames)."""
        if self.current is None:
            return
        volume = round(master * self.current.volume * self.gain, 3)
        if volume != self._volume_sent:
            self.audio.set_volume(volume)
            self._volume_sent = volume
