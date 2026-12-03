# main.py
# STELLAR ASSAULT - SUPERVIVENCIA GALACTICA.
#
# Videojuego 2D vertical con:
# - Cinco niveles iniciales.
# - Supervivencia infinita desde la oleada 6.
# - Naves enemigas con IA basada en reglas.
# - Disparos dirigidos y separación de enemigos.
# - Efectos visuales y sonidos.
# - Registro del nombre del jugador.
# - Ranking local TOP 10.
#
# Se conserva asyncio para facilitar la
# futura adaptación web mediante Pygbag.

import asyncio
import random

from pathlib import Path

import pygame

from config import (
    ANCHO,
    ALTO,
    FPS,
    HUD,
    PIE,
    BLANCO,
    CELESTE,
    AMARILLO,
    ROJO,
    VERDE,
    VIOLETA,
    VIDAS_INICIALES,
    DISPARO_MS,
    INVULNERABLE_MS,
    MAX_ENEMIGOS,
    MAX_PROYECTILES_ENEMIGOS,
    configuracion_oleada,
)

from entidades import (
    Nave,
    Bala,
    Meteorito,
    Enemigo,
    Explosion,
)

from interfaz import (
    fuentes,
    texto,
    fondo,
    panel,
    boton,
    hud,
    ranking,
)

from ranking import (
    leer,
    registrar,
    nombre_valido,
)

# Carpeta principal del proyecto.
BASE = Path(__file__).resolve().parent


def sonidos_disponibles():
    """Carga los sonidos si existe salida de audio."""

    resultado = {}

    # Si no existe audio, continuar sin efectos.
    if not pygame.mixer.get_init():
        return resultado

    for nombre in (
        "disparo",
        "impacto",
        "victoria",
        "derrota"
    ):

        try:

            ruta = (
                BASE
                / "assets"
                / "sonidos"
                / f"{nombre}.wav"
            )

            resultado[nombre] = pygame.mixer.Sound(
                str(ruta)
            )

            # Reducir volumen del disparo
            # para evitar saturación de sonidos.
            if nombre == "disparo":
                volumen = 0.18
            else:
                volumen = 0.3

            resultado[nombre].set_volume(
                volumen
            )

        except (
            OSError,
            pygame.error
        ):

            # El programa puede ejecutarse sin audio.
            pass

    return resultado


async def main():
    """Función principal de STELLAR ASSAULT."""

    # ----------------------------------------
    # 1. INICIALIZACIÓN
    # ----------------------------------------

    pygame.init()

    pantalla = pygame.display.set_mode(
        (ANCHO, ALTO)
    )

    pygame.display.set_caption(
        "STELLAR ASSAULT"
    )

    reloj = pygame.time.Clock()

    # Crear fuentes.
    f = fuentes()

    # Cargar fondo espacial.
    ruta_fondo = (
        BASE
        / "assets"
        / "imagenes"
        / "fondo.png"
    )

    fondo_png = pygame.image.load(
        str(ruta_fondo)
    ).convert()

    # Cargar sonidos.
    audio = sonidos_disponibles()

    def sonido(nombre):
        """Reproduce un efecto si está disponible."""

        if nombre in audio:

            audio[nombre].play()

    # ----------------------------------------
    # 2. CREAR ENTIDADES
    # ----------------------------------------

    nave = Nave()

    # Grupos utilizados para organizar
    # los distintos elementos del combate.
    balas = pygame.sprite.Group()

    meteoritos = pygame.sprite.Group()

    enemigos = pygame.sprite.Group()

    balas_enemigas = pygame.sprite.Group()

    explosiones = pygame.sprite.Group()

    # ----------------------------------------
    # 3. VARIABLES GENERALES
    # ----------------------------------------

    estado = "MENU"

    nombre = ""
    escritura = ""
    aviso = ""

    ranking_actual = leer()

    vidas = VIDAS_INICIALES

    puntos = 0

    # Primera oleada.
    oleada = 1

    # Objetivos destruidos en la oleada actual.
    bajas = 0

    # Reloj lógico de juego.
    # No avanzará mientras esté en pausa.
    segundos = 0.0

    ultimo_tiro = (
        -DISPARO_MS / 1000
    )

    ultimo_meteorito = 0.0
    ultimo_enemigo = 0.0
    inmune_hasta = 0.0

    # Desplazamiento del fondo espacial.
    desplazamiento = 0.0

    # Control para no duplicar resultados.
    guardado = False

    error_guardado = False

    # Botones presentes en cada pantalla.
    botones = []

    # ----------------------------------------
    # 4. FUNCIONES DEL VIDEOJUEGO
    # ----------------------------------------

    def limpiar():
        """Elimina los objetos de la oleada anterior."""

        for grupo in (
            balas,
            meteoritos,
            enemigos,
            balas_enemigas,
            explosiones
        ):

            grupo.empty()

    def iniciar_oleada(numero):
        """Prepara una nueva oleada."""

        nonlocal oleada
        nonlocal bajas
        nonlocal estado
        nonlocal ultimo_tiro
        nonlocal ultimo_meteorito
        nonlocal ultimo_enemigo
        nonlocal inmune_hasta

        oleada = numero

        # Reiniciar progreso de la nueva oleada.
        bajas = 0

        # Limpiar objetos anteriores.
        limpiar()

        # Reubicar nave.
        nave.reiniciar()

        # Actualizar temporizadores.
        ultimo_tiro = (
            segundos - DISPARO_MS / 1000
        )

        ultimo_meteorito = segundos
        ultimo_enemigo = segundos

        # Breve protección al iniciar.
        inmune_hasta = segundos + 0.8

        estado = "JUGANDO"

    def nueva_partida():
        """Restablece los valores iniciales."""

        nonlocal vidas
        nonlocal puntos
        nonlocal segundos
        nonlocal guardado
        nonlocal error_guardado

        vidas = VIDAS_INICIALES

        puntos = 0

        segundos = 0.0

        guardado = False

        error_guardado = False

        iniciar_oleada(1)

    def terminar():
        """Finaliza la partida y registra la puntuación."""

        nonlocal estado
        nonlocal guardado
        nonlocal error_guardado
        nonlocal ranking_actual

        # Evitar procesar dos veces la derrota.
        if estado == "DERROTA":
            return

        estado = "DERROTA"

        sonido("derrota")

        # Registrar una sola vez la partida.
        if not guardado:

            guardado = True

            error_guardado = not registrar(
                nombre,
                puntos,
                oleada
            )

            # Recuperar clasificación actualizada.
            ranking_actual = leer()

    def accion(orden):
        """Procesa acciones del menú y botones."""

        nonlocal estado
        nonlocal escritura
        nonlocal nombre
        nonlocal aviso
        nonlocal ranking_actual

        if orden == "jugar":

            escritura = ""
            aviso = ""
            estado = "NOMBRE"

        elif orden == "iniciar":

            candidato = nombre_valido(
                escritura
            )

            if candidato is None:

                aviso = (
                    "Nombre: entre 3 y 15 caracteres."
                )

            else:

                nombre = candidato

                nueva_partida()

        elif orden == "ranking":

            ranking_actual = leer()

            estado = "RANKING"

        elif orden == "instrucciones":

            estado = "INSTRUCCIONES"

        elif orden == "menu":

            # Abandonar voluntariamente no registra
            # puntuación en el ranking.
            limpiar()

            estado = "MENU"

        elif (
            orden == "continuar"
            and estado == "PAUSA"
        ):

            estado = "JUGANDO"

        elif (
            orden == "siguiente"
            and estado == "ENTRE_OLEADAS"
        ):

            # No existe un límite máximo.
            # Después de la quinta continuará
            # con las oleadas 6, 7, 8, etc.
            iniciar_oleada(
                oleada + 1
            )

        elif orden == "reiniciar":

            nueva_partida()

        elif orden == "salir":

            return False

        return True

    def agregar_boton(orden, etiqueta, y):
        """Dibuja y registra un botón interactivo."""

        rectangulo = boton(
            pantalla,
            etiqueta,
            y,
            f["normal"]
        )

        botones.append(
            (orden, rectangulo)
        )

    # ----------------------------------------
    # 5. BUCLE PRINCIPAL
    # ----------------------------------------

    ejecutando = True

    while ejecutando:

        # Tiempo entre fotogramas.
        dt = min(
            reloj.tick(FPS) / 1000.0,
            0.05
        )

        # Conservar los botones que se dibujaron
        # en el fotograma anterior.
        botones_anteriores = tuple(
            botones
        )

        # ------------------------------------
        # 6. PROCESAR EVENTOS
        # ------------------------------------

        for evento in pygame.event.get():

            if evento.type == pygame.QUIT:

                ejecutando = False

            # Detectar clic sobre botones.
            elif (
                evento.type == pygame.MOUSEBUTTONDOWN
                and evento.button == 1
            ):

                for orden, rect in botones_anteriores:

                    if rect.collidepoint(
                        evento.pos
                    ):

                        if accion(orden) is False:

                            ejecutando = False

                        break

            elif evento.type == pygame.KEYDOWN:

                # ----------------------------
                # INGRESO DE NOMBRE
                # ----------------------------

                if estado == "NOMBRE":

                    if evento.key == pygame.K_ESCAPE:

                        accion("menu")

                    elif evento.key == pygame.K_BACKSPACE:

                        escritura = escritura[:-1]

                    elif evento.key in (
                        pygame.K_RETURN,
                        pygame.K_KP_ENTER
                    ):

                        accion("iniciar")

                    # Capturar letras y números.
                    elif (
                        len(escritura) < 15
                        and (
                            evento.unicode.isalnum()
                            or evento.unicode == " "
                        )
                    ):

                        escritura += evento.unicode

                # ----------------------------
                # TECLA ESC
                # ----------------------------

                elif evento.key == pygame.K_ESCAPE:

                    if estado == "JUGANDO":

                        estado = "PAUSA"

                    elif estado == "PAUSA":

                        estado = "JUGANDO"

                    elif estado == "MENU":

                        ejecutando = False

                    elif estado in (
                        "RANKING",
                        "INSTRUCCIONES"
                    ):

                        accion("menu")

                # ----------------------------
                # SIGUIENTE OLEADA
                # ----------------------------

                elif (
                    estado == "ENTRE_OLEADAS"
                    and evento.key == pygame.K_SPACE
                ):

                    accion("siguiente")

                # ----------------------------
                # REINICIAR
                # ----------------------------

                elif (
                    estado == "DERROTA"
                    and evento.key == pygame.K_r
                ):

                    accion("reiniciar")

        if not ejecutando:
            break

        # ------------------------------------
        # 7. ACTUALIZAR COMBATE
        # ------------------------------------

        if estado == "JUGANDO":

            # El tiempo se incrementa únicamente
            # cuando la partida está activa.
            segundos += dt

            # Mover fondo espacial.
            desplazamiento = (
                desplazamiento + 18 * dt
            ) % ALTO

            # Recuperar parámetros de la oleada.
            cfg = configuracion_oleada(
                oleada
            )

            # Actualizar nave.
            teclas = pygame.key.get_pressed()

            nave.update(
                teclas,
                dt
            )

            # --------------------------------
            # 7.1 DISPAROS DEL JUGADOR
            # --------------------------------

            if (
                teclas[pygame.K_SPACE]
                and segundos - ultimo_tiro
                >= DISPARO_MS / 1000
            ):

                balas.add(
                    Bala(
                        (
                            nave.rect.centerx,
                            nave.rect.top
                        )
                    )
                )

                ultimo_tiro = segundos

                sonido("disparo")

            # --------------------------------
            # 7.2 GENERAR METEORITOS
            # --------------------------------

            if (
                segundos - ultimo_meteorito
                >= cfg["meteorito_ms"] / 1000
            ):

                meteoritos.add(
                    Meteorito(
                        cfg["rapidez"]
                    )
                )

                ultimo_meteorito = segundos

            # --------------------------------
            # 7.3 GENERAR ENEMIGOS
            # --------------------------------

            if (
                cfg["enemigo_ms"] > 0
                and len(enemigos) < MAX_ENEMIGOS
                and segundos - ultimo_enemigo
                >= cfg["enemigo_ms"] / 1000
            ):

                # Definir carriles de entrada.
                carriles = [
                    56,
                    140,
                    230,
                    315,
                    405,
                    482
                ]

                random.shuffle(
                    carriles
                )

                # Preferir posiciones alejadas
                # de enemigos que están entrando.
                x = max(
                    carriles,
                    key=lambda px: min(
                        (
                            abs(px - e.pos.x)
                            for e in enemigos
                            if e.pos.y < HUD + 110
                        ),
                        default=ANCHO
                    )
                )

                enemigos.add(
                    Enemigo(
                        x,
                        oleada,
                        cfg["resistencia"],
                        cfg["rapidez"]
                    )
                )

                ultimo_enemigo = segundos

            # --------------------------------
            # 7.4 INTELIGENCIA DE LOS ENEMIGOS
            # --------------------------------

            # Copiar lista de enemigos activos.
            vecinos = list(
                enemigos
            )

            for enemigo in vecinos:

                # Seguimiento, evasión y separación.
                enemigo.update(
                    dt,
                    nave.rect,
                    vecinos
                )

                # Comprobar si puede disparar.
                if (
                    enemigo.alive()
                    and len(balas_enemigas)
                    < MAX_PROYECTILES_ENEMIGOS
                    and enemigo.puede_disparar(
                        segundos
                    )
                ):

                    # El proyectil recibe la posición
                    # actual del jugador como destino.
                    balas_enemigas.add(
                        Bala(
                            enemigo.rect.midbottom,
                            True,
                            nave.rect.center
                        )
                    )

            # --------------------------------
            # 7.5 ACTUALIZAR OBJETOS
            # --------------------------------

            meteoritos.update(dt)

            balas.update(dt)

            balas_enemigas.update(dt)

            explosiones.update(dt)

            # --------------------------------
            # 8. COLISIONES CON METEORITOS
            # --------------------------------

            choques_meteoritos = (
                pygame.sprite.groupcollide(
                    meteoritos,
                    balas,
                    True,
                    True
                )
            )

            for meteorito in choques_meteoritos:

                puntos += 10

                bajas += 1

                explosiones.add(
                    Explosion(
                        meteorito.rect.center
                    )
                )

                sonido("impacto")

            # --------------------------------
            # 9. COLISIONES CON ENEMIGOS
            # --------------------------------

            choques_enemigos = (
                pygame.sprite.groupcollide(
                    enemigos,
                    balas,
                    False,
                    True
                )
            )

            for enemigo, proyectiles in (
                choques_enemigos.items()
            ):

                for _ in proyectiles:

                    # Evitar procesar un enemigo
                    # que ya haya sido destruido.
                    if not enemigo.alive():
                        break

                    if enemigo.danar():

                        puntos += enemigo.puntos

                        bajas += 1

                        explosiones.add(
                            Explosion(
                                enemigo.rect.center
                            )
                        )

                        sonido("impacto")

            # --------------------------------
            # 10. IMPACTOS CONTRA EL JUGADOR
            # --------------------------------

            if segundos >= inmune_hasta:

                choques = (
                    pygame.sprite.spritecollide(
                        nave,
                        meteoritos,
                        True
                    )
                    +
                    pygame.sprite.spritecollide(
                        nave,
                        enemigos,
                        True
                    )
                    +
                    pygame.sprite.spritecollide(
                        nave,
                        balas_enemigas,
                        True
                    )
                )

                if choques:

                    # Máximo una vida por conjunto
                    # de impactos simultáneos.
                    vidas -= 1

                    inmune_hasta = (
                        segundos
                        + INVULNERABLE_MS / 1000
                    )

                    explosiones.add(
                        Explosion(
                            nave.rect.center
                        )
                    )

                    sonido("impacto")

            # --------------------------------
            # 11. DERROTA Y CAMBIO DE OLEADA
            # --------------------------------

            if vidas <= 0:

                terminar()

            elif bajas >= cfg["meta"]:

                # Bonificación por completar oleada.
                puntos += 100

                estado = "ENTRE_OLEADAS"

                sonido("victoria")

        # ------------------------------------
        # 12. DIBUJAR FONDO
        # ------------------------------------

        fondo(
            pantalla,
            fondo_png,
            desplazamiento
        )

        # Limpiar botones del fotograma anterior.
        botones = []

        # ------------------------------------
        # 13. MENÚ PRINCIPAL
        # ------------------------------------

        if estado == "MENU":

            texto(
                pantalla,
                "STELLAR",
                f["grande"],
                CELESTE,
                ANCHO // 2,
                110
            )

            texto(
                pantalla,
                "ASSAULT",
                f["grande"],
                VIOLETA,
                ANCHO // 2,
                166
            )

            texto(
                pantalla,
                "SUPERVIVENCIA GALACTICA",
                f["peque"],
                BLANCO,
                ANCHO // 2,
                242
            )

            agregar_boton(
                "jugar",
                "JUGAR",
                326
            )

            agregar_boton(
                "ranking",
                "RANKING TOP 10",
                393
            )

            agregar_boton(
                "instrucciones",
                "INSTRUCCIONES",
                460
            )

            agregar_boton(
                "salir",
                "SALIR",
                527
            )

        # ------------------------------------
        # 14. INGRESO DEL NOMBRE
        # ------------------------------------

        elif estado == "NOMBRE":

            panel(
                pantalla,
                162,
                392
            )

            texto(
                pantalla,
                "INGRESA TU NOMBRE",
                f["medio"],
                CELESTE,
                ANCHO // 2,
                204
            )

            # Campo de texto.
            pygame.draw.rect(
                pantalla,
                (25, 42, 90),
                (74, 292, 392, 58),
                border_radius=9
            )

            pygame.draw.rect(
                pantalla,
                CELESTE,
                (74, 292, 392, 58),
                2,
                border_radius=9
            )

            texto(
                pantalla,
                escritura + "_",
                f["normal"],
                AMARILLO,
                ANCHO // 2,
                307
            )

            texto(
                pantalla,
                aviso or "3 a 15 caracteres",
                f["peque"],
                ROJO if aviso else BLANCO,
                ANCHO // 2,
                372
            )

            agregar_boton(
                "iniciar",
                "INICIAR PARTIDA",
                430
            )

            agregar_boton(
                "menu",
                "VOLVER",
                497
            )

        # ------------------------------------
        # 15. INSTRUCCIONES
        # ------------------------------------

        elif estado == "INSTRUCCIONES":

            panel(
                pantalla,
                112,
                470
            )

            texto(
                pantalla,
                "INSTRUCCIONES",
                f["medio"],
                CELESTE,
                ANCHO // 2,
                145
            )

            lineas = [
                "A/D o flechas: mover nave",
                "ESPACIO: disparar",
                "ESC: pausar o continuar",
                "Destruye enemigos y meteoritos",
                "Desde la oleada 6: supervivencia",
                "La partida termina al perder 3 vidas",
                "Solo se registran partidas finalizadas",
            ]

            for i, linea in enumerate(lineas):

                texto(
                    pantalla,
                    linea,
                    f["peque"],
                    BLANCO,
                    ANCHO // 2,
                    219 + i * 42
                )

            agregar_boton(
                "menu",
                "VOLVER",
                615
            )

        # ------------------------------------
        # 16. RANKING
        # ------------------------------------

        elif estado == "RANKING":

            ranking(
                pantalla,
                f,
                ranking_actual
            )

            agregar_boton(
                "menu",
                "VOLVER",
                634
            )

        # ------------------------------------
        # 17. PANTALLAS DE COMBATE
        # ------------------------------------

        else:

            meteoritos.draw(
                pantalla
            )

            enemigos.draw(
                pantalla
            )

            balas.draw(
                pantalla
            )

            balas_enemigas.draw(
                pantalla
            )

            explosiones.draw(
                pantalla
            )

            # Nave parpadeante durante protección.
            if (
                segundos >= inmune_hasta
                or int(segundos * 10) % 2 == 0
            ):

                pantalla.blit(
                    nave.image,
                    nave.rect
                )

            cfg = configuracion_oleada(
                oleada
            )

            # Indicadores superiores.
            hud(
                pantalla,
                f,
                nombre,
                vidas,
                oleada,
                puntos,
                bajas,
                cfg["meta"]
            )

            # -------------------------------
            # PAUSA
            # -------------------------------

            if estado == "PAUSA":

                panel(
                    pantalla,
                    233,
                    248
                )

                texto(
                    pantalla,
                    "PAUSA",
                    f["grande"],
                    AMARILLO,
                    ANCHO // 2,
                    259
                )

                agregar_boton(
                    "continuar",
                    "CONTINUAR",
                    355
                )

                agregar_boton(
                    "menu",
                    "ABANDONAR PARTIDA",
                    422
                )

            # -------------------------------
            # OLEADA COMPLETADA
            # -------------------------------

            elif estado == "ENTRE_OLEADAS":

                panel(
                    pantalla,
                    211,
                    299
                )

                texto(
                    pantalla,
                    "OLEADA COMPLETADA",
                    f["medio"],
                    VERDE,
                    ANCHO // 2,
                    247
                )

                texto(
                    pantalla,
                    f"PUNTOS: {puntos}",
                    f["normal"],
                    AMARILLO,
                    ANCHO // 2,
                    312
                )

                # Después del nivel 5 no termina:
                # se anuncia la supervivencia.
                if oleada >= 5:

                    mensaje = (
                        "¡SUPERVIVENCIA INFINITA!"
                    )

                else:

                    mensaje = (
                        "SIGUE EL COMBATE"
                    )

                texto(
                    pantalla,
                    mensaje,
                    f["peque"],
                    BLANCO,
                    ANCHO // 2,
                    355
                )

                agregar_boton(
                    "siguiente",
                    "SIGUIENTE OLEADA",
                    424
                )

            # -------------------------------
            # GAME OVER
            # -------------------------------

            elif estado == "DERROTA":

                panel(
                    pantalla,
                    175,
                    392
                )

                texto(
                    pantalla,
                    "GAME OVER",
                    f["grande"],
                    ROJO,
                    ANCHO // 2,
                    205
                )

                texto(
                    pantalla,
                    f"JUGADOR: {nombre}",
                    f["normal"],
                    BLANCO,
                    ANCHO // 2,
                    285
                )

                texto(
                    pantalla,
                    f"OLEADA: {oleada}",
                    f["normal"],
                    CELESTE,
                    ANCHO // 2,
                    328
                )

                texto(
                    pantalla,
                    f"PUNTOS: {puntos}",
                    f["medio"],
                    AMARILLO,
                    ANCHO // 2,
                    365
                )

                if error_guardado:

                    texto(
                        pantalla,
                        "No se pudo guardar el ranking",
                        f["peque"],
                        ROJO,
                        ANCHO // 2,
                        410
                    )

                agregar_boton(
                    "reiniciar",
                    "VOLVER A JUGAR",
                    444
                )

                agregar_boton(
                    "menu",
                    "MENU PRINCIPAL",
                    508
                )

        # ------------------------------------
        # 18. ACTUALIZAR VENTANA
        # ------------------------------------

        pygame.display.flip()

        # Ceder control para una futura
        # versión web mediante Pygbag.
        await asyncio.sleep(0)

    pygame.quit()


# Iniciar el videojuego.
if __name__ == "__main__":

    asyncio.run(
        main()
    )
