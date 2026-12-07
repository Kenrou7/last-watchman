"""Feedback de daño al jugador: viñeta roja y golpe sonoro. Lógica pura, sin pygame.

Se dispara una vez por golpe real (`Player.hits` sube solo si `take_damage` lo
aplicó): la invulnerabilidad ya limita la frecuencia, así el contacto continuo no
se vuelve un zumbido. El dibujado (game/render/frame.py) lee `alpha` y el bucle principal
(game/core/app.py) consume `take_sound()`.
"""

from dataclasses import dataclass

from game.combat import combat_config
from game.core.validation import require, require_positive
from game.entities.player import Player


@dataclass(frozen=True)
class HurtSettings:
    rise: float  # s que tarda en entrar la viñeta
    fade: float  # s que tarda en desvanecerse
    min_alpha: int  # opacidad del pico con la vida llena
    max_alpha: int  # opacidad del pico con la vida casi vacía

    def __post_init__(self) -> None:
        owner = "HurtSettings"
        require_positive(owner, rise=self.rise, fade=self.fade, min_alpha=self.min_alpha)
        require(
            self.min_alpha <= self.max_alpha <= 255,
            owner,
            f"debe ser min_alpha <= max_alpha <= 255 (son {self.min_alpha}, {self.max_alpha})",
        )

    @property
    def duration(self) -> float:
        return self.rise + self.fade


HURT_SETTINGS = HurtSettings(
    rise=combat_config.HURT_RISE,
    fade=combat_config.HURT_FADE,
    min_alpha=combat_config.HURT_MIN_ALPHA,
    max_alpha=combat_config.HURT_MAX_ALPHA,
)


class HurtFeedback:
    def __init__(self, settings: HurtSettings = HURT_SETTINGS) -> None:
        self.settings = settings
        self.seen_hits = 0
        self.elapsed = settings.duration  # s desde el último golpe (terminada: sin viñeta)
        self.peak = 0  # opacidad del pico del último golpe
        self._sound_due = False

    def update(self, dt: float, player: Player) -> None:
        """Avanza el desvanecido y dispara el feedback si el jugador recibió un golpe nuevo."""
        self.elapsed = min(self.settings.duration, self.elapsed + dt)
        if player.hits == self.seen_hits:
            return
        self.seen_hits = player.hits
        self.elapsed = 0.0
        self.peak = self._peak_for(player.hp / player.max_hp)
        self._sound_due = True

    def _peak_for(self, hp_ratio: float) -> int:
        s = self.settings
        missing = 1.0 - min(1.0, max(0.0, hp_ratio))
        return round(s.min_alpha + (s.max_alpha - s.min_alpha) * missing)

    @property
    def alpha(self) -> int:
        """Opacidad de la viñeta ahora: sube lineal en `rise` y baja suave en `fade`."""
        s = self.settings
        if self.elapsed >= s.duration:
            return 0
        if self.elapsed < s.rise:
            return round(self.peak * self.elapsed / s.rise)
        left = 1.0 - (self.elapsed - s.rise) / s.fade
        return round(self.peak * left * left)

    def take_sound(self) -> bool:
        """True una sola vez por golpe: el que lo consume hace sonar el efecto."""
        due, self._sound_due = self._sound_due, False
        return due
