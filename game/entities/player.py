"""Jugador: posición, movimiento y vida. Sin dibujado."""

import math


class Player:
    def __init__(
        self,
        x: float,
        y: float,
        speed: float,
        radius: float,
        max_hp: int = 100,
        invulnerability: float = 0.5,
    ):
        self.x = x
        self.y = y
        self.base_speed = speed
        self.speed = speed
        self.radius = radius
        self.max_hp = max_hp
        self.hp = max_hp
        self.invulnerability = invulnerability
        self.invulnerable_for = 0.0
        self.regen = 0.0  # vida por segundo (mejora Regeneración)
        self._regen_carry = 0.0  # fracción de vida acumulada: hp es entero
        self.armor = 0.0  # fracción del daño que se descarta (mejora Armadura)
        self.damage_taken = 1.0  # multiplicador del daño recibido (bendición del farol)
        self.god = False  # modo debug (game/core/debug.py): no recibe daño de nada
        self.hits = (
            0  # golpes recibidos de verdad: el feedback de daño (game/combat/hurt.py) los cuenta
        )
        self.last_hit: str | None = None  # causa del último golpe (game/combat/damage_causes.py)

    @property
    def alive(self) -> bool:
        return self.hp > 0

    def move(self, direction: tuple[float, float], dt: float, map_w: float, map_h: float) -> None:
        dx, dy = direction
        length = math.hypot(dx, dy)
        if length > 0:
            step = self.speed * dt / length
            self.x += dx * step
            self.y += dy * step
        self.x = min(max(self.x, self.radius), map_w - self.radius)
        self.y = min(max(self.y, self.radius), map_h - self.radius)

    def tick(self, dt: float) -> None:
        self.invulnerable_for = max(0.0, self.invulnerable_for - dt)
        self._regenerate(dt)

    def _regenerate(self, dt: float) -> None:
        if self.regen <= 0 or not self.alive or self.hp >= self.max_hp:
            self._regen_carry = 0.0  # con la vida llena no se guarda curación para después
            return
        self._regen_carry += self.regen * dt
        whole = int(self._regen_carry)
        if whole:
            self._regen_carry -= whole
            self.heal(whole)

    def heal(self, amount: int) -> None:
        self.hp = min(self.max_hp, self.hp + amount)

    def take_damage(self, amount: int, cause: str) -> bool:
        """Aplica daño (reducido por armadura y bendiciones, mínimo 1) si no está invulnerable.

        `cause` (game/combat/damage_causes.py) queda en `last_hit` solo si el golpe entra:
        al morir, es de qué murió. Devuelve True si lo recibió.
        """
        if self.god or self.invulnerable_for > 0 or not self.alive:
            return False
        reduced = max(1, round(amount * (1 - self.armor) * self.damage_taken))
        self.hp = max(0, self.hp - reduced)
        self.invulnerable_for = self.invulnerability
        self.hits += 1
        self.last_hit = cause
        return True
