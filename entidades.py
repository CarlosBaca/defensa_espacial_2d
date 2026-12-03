# entidades.py
# Entidades de STELLAR ASSAULT.
#
# Incluye:
# - Nave del jugador.
# - Disparos propios y enemigos.
# - Meteoritos.
# - Naves enemigas con IA basada en reglas.
# - Explosiones.
#
# Inteligencia de enemigos:
# 1. Seguimiento horizontal del jugador.
# 2. Separación respecto a otras naves.
# 3. Movimiento evasivo.
# 4. Disparos dirigidos.

from pathlib import Path
import math
import random

import pygame

from config import (
    ANCHO,
    ALTO,
    HUD,
    PIE,
    CELESTE,
    ROJO,
    VELOCIDAD_NAVE,
)

# Carpeta que contiene los PNG.
RECURSOS = (
    Path(__file__).resolve().parent
    / "assets"
    / "imagenes"
)


def imagen(nombre, tamano):
    """Carga un sprite PNG y ajusta su tamaño."""

    ruta = RECURSOS / nombre

    png = pygame.image.load(
        str(ruta)
    ).convert_alpha()

    return pygame.transform.smoothscale(
        png,
        tamano
    )


class Nave(pygame.sprite.Sprite):
    """Nave espacial controlada por el jugador."""

    def __init__(self):
        super().__init__()

        self.image = imagen(
            "nave.png",
            (72, 76)
        )

        self.rect = self.image.get_rect()

        self.reiniciar()

    def reiniciar(self):
        """Coloca la nave en el centro inferior."""

        self.rect.midbottom = (
            ANCHO // 2,
            ALTO - PIE - 12
        )

        self.x = float(
            self.rect.x
        )

    def update(self, teclas, dt):
        """Mueve la nave según el teclado."""

        # Detectar derecha.
        derecha = int(
            teclas[pygame.K_d]
            or teclas[pygame.K_RIGHT]
        )

        # Detectar izquierda.
        izquierda = int(
            teclas[pygame.K_a]
            or teclas[pygame.K_LEFT]
        )

        direccion = derecha - izquierda

        # Actualizar posición horizontal.
        self.x += (
            direccion
            * VELOCIDAD_NAVE
            * dt
        )

        # Limitar movimiento a la ventana.
        self.x = max(
            0,
            min(
                ANCHO - self.rect.width,
                self.x
            )
        )

        self.rect.x = round(
            self.x
        )


class Bala(pygame.sprite.Sprite):
    """Proyectil del jugador o de un enemigo."""

    def __init__(
        self,
        posicion,
        enemigo=False,
        destino=None
    ):
        super().__init__()

        self.enemigo = enemigo

        # Tamaño según el tipo de proyectil.
        if enemigo:
            w, h = 9, 21
        else:
            w, h = 7, 22

        self.image = pygame.Surface(
            (w, h),
            pygame.SRCALPHA
        )

        # Diferenciar disparos por color.
        color = ROJO if enemigo else CELESTE

        pygame.draw.rect(
            self.image,
            color,
            (0, 0, w, h),
            border_radius=4
        )

        # Centro luminoso.
        pygame.draw.rect(
            self.image,
            (255, 250, 225),
            (w // 2, 3, 2, h - 6),
            border_radius=1
        )

        self.rect = self.image.get_rect(
            center=posicion
        )

        # Vector de posición decimal.
        self.pos = pygame.Vector2(
            self.rect.center
        )

        # ----------------------------------
        # DISPARO DIRIGIDO
        # ----------------------------------

        if enemigo and destino is not None:

            # Calcular dirección hacia el jugador.
            vector = (
                pygame.Vector2(destino)
                - self.pos
            )

            # Evitar división entre cero.
            if vector.length_squared() == 0:

                vector = pygame.Vector2(
                    0,
                    1
                )

            # Normalizar dirección y aplicar velocidad.
            self.vel = (
                vector.normalize() * 285
            )

        else:

            # Disparo del jugador: hacia arriba.
            self.vel = pygame.Vector2(
                0,
                -590
            )

    def update(self, dt):
        """Actualiza la posición del proyectil."""

        self.pos += self.vel * dt

        self.rect.center = (
            round(self.pos.x),
            round(self.pos.y)
        )

        # Eliminar proyectiles fuera de juego.
        if (
            self.rect.bottom < HUD
            or self.rect.top > ALTO - PIE
            or self.rect.right < 0
            or self.rect.left > ANCHO
        ):
            self.kill()


class Meteorito(pygame.sprite.Sprite):
    """Objeto que desciende con velocidad variable."""

    def __init__(self, rapidez):
        super().__init__()

        # Tamaño aleatorio.
        tam = random.randint(
            32,
            60
        )

        self.original = imagen(
            "meteorito.png",
            (tam, tam)
        )

        self.image = self.original

        self.rect = self.image.get_rect(
            midbottom=(
                random.randint(
                    tam,
                    ANCHO - tam
                ),
                HUD
            )
        )

        self.y = float(
            self.rect.centery
        )

        self.centro_x = self.rect.centerx

        # Velocidad según la oleada.
        self.vel = (
            random.uniform(115, 175)
            * rapidez
        )

        # Rotación.
        self.angulo = 0

        self.giro = random.choice(
            (-70, -35, 35, 70)
        )

    def update(self, dt):
        """Desplaza y rota el meteorito."""

        self.y += self.vel * dt

        self.angulo = (
            self.angulo + self.giro * dt
        ) % 360

        # Rotar desde la imagen original.
        self.image = pygame.transform.rotate(
            self.original,
            self.angulo
        )

        # Mantener centro tras la rotación.
        self.rect = self.image.get_rect(
            center=(
                self.centro_x,
                round(self.y)
            )
        )

        if self.rect.top > ALTO - PIE:
            self.kill()


class Enemigo(pygame.sprite.Sprite):
    """Nave enemiga con seguimiento y separación."""

    def __init__(
        self,
        x,
        oleada,
        resistencia,
        rapidez
    ):
        super().__init__()

        # Seleccionar imagen según resistencia.
        if resistencia > 1:
            nombre = "enemigo_fuerte.png"
        else:
            nombre = "enemigo.png"

        self.image = imagen(
            nombre,
            (62, 55)
        )

        self.rect = self.image.get_rect(
            center=(x, HUD - 28)
        )

        # Posición y velocidad vectoriales.
        self.pos = pygame.Vector2(
            self.rect.center
        )

        self.vel = pygame.Vector2(
            0,
            70
        )

        # Resistencia.
        self.vida = resistencia

        # Puntuación por destrucción.
        self.puntos = (
            40 if resistencia > 1 else 20
        )

        self.rapidez = rapidez
        self.oleada = oleada

        # Control de disparos.
        self.ultimo_tiro = 0.0

        self.espera_tiro = random.uniform(
            1.6,
            2.7
        )

        # Fase aleatoria para movimiento evasivo.
        self.fase = random.uniform(
            0,
            math.tau
        )

        self.t = 0.0

    def update(
        self,
        dt,
        objetivo,
        vecinos
    ):
        """
        Actualiza la IA del enemigo.

        objetivo: posición rectangular del jugador.
        vecinos: lista de naves enemigas activas.

        Integra seguimiento, separación y evasión.
        """

        self.t += dt

        # ----------------------------------
        # 1. SEGUIMIENTO DEL JUGADOR
        # ----------------------------------

        # Obtener la posición horizontal del jugador.
        objetivo_x = objetivo.centerx

        error_x = (
            objetivo_x - self.pos.x
        )

        # Convertir distancia a un valor entre -1 y 1.
        seguimiento = max(
            -1,
            min(
                1,
                error_x / 95
            )
        )

        # ----------------------------------
        # 2. SEPARACIÓN ENTRE ENEMIGOS
        # ----------------------------------

        separacion = 0.0

        for otro in vecinos:

            if otro is self:
                continue

            dx = (
                self.pos.x - otro.pos.x
            )

            dy = (
                self.pos.y - otro.pos.y
            )

            # Aplicar repulsión a enemigos cercanos.
            if (
                abs(dx) < 75
                and abs(dy) < 58
            ):

                # Si está a la derecha, alejarse
                # hacia la derecha; caso contrario,
                # alejarse hacia la izquierda.
                signo = (
                    1 if dx >= 0 else -1
                )

                separacion += (
                    signo
                    * (75 - abs(dx))
                    / 75
                )

        # Limitar el valor acumulado.
        separacion = max(
            -2,
            min(2, separacion)
        )

        # ----------------------------------
        # 3. MOVIMIENTO EVASIVO
        # ----------------------------------

        if self.oleada >= 4:

            evasion = (
                math.sin(
                    self.t * 3 + self.fase
                ) * 0.3
            )

        else:
            evasion = 0

        # ----------------------------------
        # 4. COMBINAR COMPORTAMIENTOS
        # ----------------------------------

        # La separación tiene mayor influencia
        # para reducir las superposiciones.
        deseada_x = (
            seguimiento * 90
            + separacion * 145
            + evasion * 65
        ) * self.rapidez

        # Movimiento suavizado.
        factor = min(
            1,
            dt * 4
        )

        self.vel.x += (
            (deseada_x - self.vel.x)
            * factor
        )

        # Los enemigos avanzan verticalmente,
        # pero reducen el descenso tras ingresar
        # en la zona principal de combate.
        if self.pos.y < HUD + 170:

            self.vel.y = (
                70 * self.rapidez
            )

        else:

            self.vel.y = (
                18 * self.rapidez
            )

        # Actualizar posición.
        self.pos += self.vel * dt

        # Evitar salir por los bordes laterales.
        self.pos.x = max(
            32,
            min(
                ANCHO - 32,
                self.pos.x
            )
        )

        self.rect.center = (
            round(self.pos.x),
            round(self.pos.y)
        )

        # Evitar enemigos permanentes en pantalla.
        if self.pos.y >= ALTO - PIE - 115:
            self.kill()

    def puede_disparar(self, segundos):
        """Determina si corresponde disparar."""

        # Los enemigos no disparan antes del nivel 3.
        if self.oleada < 3:
            return False

        # Esperar a ingresar al escenario.
        if self.pos.y < HUD + 35:
            return False

        if (
            segundos - self.ultimo_tiro
            >= self.espera_tiro
        ):

            self.ultimo_tiro = segundos

            return True

        return False

    def danar(self):
        """Reduce resistencia y devuelve True si muere."""

        self.vida -= 1

        if self.vida <= 0:

            self.kill()

            return True

        return False


class Explosion(pygame.sprite.Sprite):
    """Efecto visual de explosión temporal."""

    def __init__(self, centro):
        super().__init__()

        self.image = pygame.Surface(
            (90, 90),
            pygame.SRCALPHA
        )

        self.rect = self.image.get_rect(
            center=centro
        )

        self.t = 0.0

    def update(self, dt):
        """Expande y desvanece la explosión."""

        self.t += dt

        if self.t >= 0.34:

            self.kill()

            return

        proporcion = (
            self.t / 0.34
        )

        radio = int(
            8 + 31 * proporcion
        )

        alfa = int(
            220 * (1 - proporcion)
        )

        # Limpiar la superficie.
        self.image.fill(
            (0, 0, 0, 0)
        )

        # Círculo exterior.
        pygame.draw.circle(
            self.image,
            (255, 75, 45, alfa),
            (45, 45),
            radio
        )

        # Núcleo luminoso.
        pygame.draw.circle(
            self.image,
            (255, 220, 90, alfa),
            (45, 45),
            max(
                2,
                radio // 2
            )
        )
