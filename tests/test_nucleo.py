import sys
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from entrenamientos import FACTOR_PIERNA, GRUPOS, MAX_MINUTOS, MAX_REPS, NIVELES, Metas, catalogo, circuito_corto, pausa_corta, siguiente  # noqa: E402
from nucleo import Config, Cronometro, Hecho, Registro, Repeticiones  # noqa: E402
import resumen  # noqa: E402
from sistema import nombre_legible  # noqa: E402


class PruebasCronometro(unittest.TestCase):
    def correr(self, c, segundos, **kw):
        return [e for e in (c.avanzar(1, **kw) for _ in range(segundos)) if e]

    def test_avisa_una_vez_a_los_30_minutos(self):
        c = Cronometro(Config())
        self.assertEqual(self.correr(c, 1799), [])
        self.assertEqual(self.correr(c, 100), ["pausa"])

    def test_posponer_conserva_el_tiempo_sentado(self):
        c = Cronometro(Config())
        self.correr(c, 1800)
        c.posponer()
        self.assertEqual(self.correr(c, 299), [])
        self.assertEqual(self.correr(c, 1), ["pausa"])
        self.assertEqual(c.sentado_s, 2100)

    def test_en_reunion_espera_y_avisa_al_terminar(self):
        c = Cronometro(Config())
        self.assertEqual(self.correr(c, 4000, en_reunion=True), [])
        self.assertEqual(self.correr(c, 1), ["pausa"])

    def test_suspender_o_bloquear_cinco_minutos_reinicia(self):
        c = Cronometro(Config())
        self.correr(c, 1000)
        self.assertEqual(c.avanzar(3600), "ausente")
        self.assertEqual(c.sentado_s, 0)
        self.correr(c, 1000)
        self.assertEqual(self.correr(c, 300, bloqueado=True), ["ausente"])

    def test_bloqueo_corto_no_reinicia_ni_avisa_bloqueado(self):
        c = Cronometro(Config())
        self.correr(c, 1790)
        self.assertEqual(self.correr(c, 60, bloqueado=True), [])
        self.assertEqual(self.correr(c, 1), ["pausa"])

    def test_detenido_no_avanza(self):
        c = Cronometro(Config())
        c.alternar()
        self.correr(c, 5000)
        self.assertEqual(c.sentado_s, 0)


class PruebasEntrenamientos(unittest.TestCase):
    def equipos(self):
        for nivel in NIVELES:
            for barra in (True, False):
                for mancuernas in (True, False):
                    yield nivel, barra, mancuernas

    def test_todos_trabajan_cada_grupo_en_15_minutos_o_menos(self):
        for nivel, barra, mancuernas in self.equipos():
            for e in catalogo(Metas(nivel), barra, True, mancuernas):
                self.assertLessEqual(e.segundos, MAX_MINUTOS * 60, e.id)
                self.assertEqual(len(e.pasos), len(GRUPOS))
                for texto, grupo in zip([p.texto for p in e.pasos], GRUPOS.values()):
                    self.assertTrue(any(texto.startswith(x.nombre) for x in grupo), texto)
                guiados = {f.ejercicio for f in e.fases} - {None}
                self.assertEqual(guiados, set(range(len(GRUPOS))))

    def test_la_pierna_lleva_al_menos_el_triple_que_el_brazo(self):
        def total(e, nivel, corta):
            return e.reps_iniciales(nivel, corta) * (2 if e.por_lado else 1)

        for nivel in NIVELES:
            for corta in (True, False):
                brazo = max(total(e, nivel, corta) for g in ("Bíceps", "Tríceps") for e in GRUPOS[g])
                bilateral = max(total(e, nivel, corta) for g in ("Bíceps", "Tríceps") for e in GRUPOS[g] if not e.por_lado)
                for g in ("Cuádriceps", "Glúteo y femoral"):
                    for e in GRUPOS[g]:
                        self.assertGreaterEqual(total(e, nivel, corta),
                                                FACTOR_PIERNA * (brazo if e.por_lado else bilateral), e.nombre)

    def test_marca_por_pierna_y_repite_cuadriceps(self):
        for nivel, barra, mancuernas in self.equipos():
            for e in catalogo(Metas(nivel), barra, True, mancuernas):
                for texto in [p.texto for p in e.pasos]:
                    if texto.startswith(("Step", "Desplantes", "Sentadillas búl", "Elevaciones")) or "una pierna" in texto:
                        self.assertTrue(texto.endswith("por pierna"), texto)
                if e.id != "carrera":
                    self.assertIn("2 ×", e.pasos[0].texto, (nivel, e.id))

    def test_respeta_el_equipo(self):
        for nivel, barra, mancuernas in self.equipos():
            texto = " ".join(x for e in catalogo(Metas(nivel), barra, True, mancuernas) for x in [p.texto for p in e.pasos])
            texto += " ".join(x for i in range(20) for x in [p.texto for p in pausa_corta(i, Metas(nivel), barra, mancuernas)])
            if not barra:
                for prohibido in ("Pull-ups", "Chin-ups", "colgado"):
                    self.assertNotIn(prohibido, texto)
            if not mancuernas:
                self.assertNotIn("mancuerna", texto)
                self.assertNotIn("Patada", texto)
        self.assertNotIn("carrera", [e.id for e in catalogo(Metas(), True, False, True)])

    def test_la_pausa_corta_lleva_pierna_brazos_y_abdomen(self):
        for i in range(12):
            p = [x.texto for x in pausa_corta(i, Metas(), True, True)]
            for texto, grupo in zip(p, ("Cuádriceps", "Bíceps", "Tríceps", "Abdomen"), strict=True):
                self.assertTrue(any(texto.startswith(x.nombre) for x in GRUPOS[grupo]), texto)

    def test_rota_por_todos_y_salta_los_no_disponibles(self):
        lista = catalogo(Metas(), True, True, True)
        vistos, ultimo = [], "empuje_jalon"     # id de la versión anterior: empieza desde el primero
        for _ in lista:
            ultimo = siguiente(lista, ultimo).id
            vistos.append(ultimo)
        self.assertEqual(vistos, [e.id for e in lista])
        self.assertEqual(siguiente(lista, ultimo).id, lista[0].id)
        self.assertEqual(siguiente(catalogo(Metas(), True, False, True), "completo_3").id, "completo_4")


class PruebasMetas(unittest.TestCase):
    def test_la_siguiente_sugerencia_es_lo_que_hiciste(self):
        with tempfile.TemporaryDirectory() as d:
            r = Repeticiones(Path(d) / "repeticiones.csv")
            self.assertEqual(r.marcas(), {})
            pasos = catalogo(Metas(), True, True, True)[0].pasos
            r.agregar(False, [Hecho(p, p.reps + 5) for p in pasos])
            r.agregar(False, [Hecho(pasos[0], 20), Hecho(pasos[1], 0)])       # 0 = no lo hizo
            nuevos = catalogo(Metas("intermedio", r.marcas()), True, True, True)[0].pasos
            self.assertEqual(nuevos[0].reps, 20)
            self.assertEqual([p.reps for p in nuevos[1:]], [p.reps + 5 for p in pasos[1:]])

    def test_pausa_y_entrenamiento_van_por_separado(self):
        metas = Metas("intermedio", {("Curl martillo", True): 14})
        def reps(corta):
            pasos = pausa_corta(1, metas, True, True) if corta else catalogo(metas, True, True, True)[1].pasos
            return next(p.reps for p in pasos if p.nombre == "Curl martillo")
        self.assertEqual((reps(True), reps(False)), (14, 21))
        metas.marcas["Curl martillo", False] = 16
        self.assertEqual((reps(True), reps(False)), (14, 16))

    def test_con_cualquier_cantidad_no_pasa_de_15_minutos(self):
        nombres = [n for g in GRUPOS.values() for e in g for n in (e.nombre_con(True), e.nombre_con(False))]
        for reps in (1, 30, 60, MAX_REPS):
            metas = Metas("intermedio", {(n, False): reps for n in nombres})
            for barra in (True, False):
                for mancuernas in (True, False):
                    for e in catalogo(metas, barra, True, mancuernas):
                        self.assertLessEqual(e.segundos, MAX_MINUTOS * 60, (reps, e.id))
                        self.assertEqual(e.pasos[0].grupo, "Cuádriceps")
                        self.assertTrue(all(f.segundos > 0 for f in e.fases))

    def test_solo_las_series_se_miden_y_esperan_a_que_termines(self):
        for e in [*catalogo(Metas(), True, True, True), circuito_corto(pausa_corta(0, Metas(), True, True))]:
            medidas = [f for f in e.fases if f.medir]
            self.assertEqual(len(medidas), sum(p.series for p in e.pasos))
            self.assertTrue(all(f.espera for f in medidas))
            self.assertTrue(e.fases[-1].medir)

    def test_nombres_unicos(self):
        nombres = [e.nombre for g in GRUPOS.values() for e in g]
        self.assertEqual(len(nombres), len(set(nombres)))


class PruebasResumen(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.registro = Registro(Path(tmp.name) / "registro.csv")
        self.repeticiones = Repeticiones(Path(tmp.name) / "repeticiones.csv")

    def generar(self):
        return resumen.generar(Config(), self.registro, self.repeticiones, datetime(2026, 12, 22, 9))

    def test_vacio(self):
        self.assertIn("Todavía no hay repeticiones anotadas", self.generar())

    def test_archivo_anterior_conserva_filas_y_se_resume(self):
        self.repeticiones.ruta.write_text(
            "fecha,hora,tipo,ejercicio,sugeridas,hechas,unidad\n"
            "2026-12-21,18:07,corta,Curl concentrado,5,10,por brazo\n", encoding="utf-8")
        self.registro.ruta.write_text(
            "fecha,hora,tipo,minutos_sentado,minutos_activo,id,detalle\n"
            "2026-12-21,17:00,corta,30,5,,Sit-ups: 8\n"
            "2026-12-21,18:07,corta,30,6,,Curl concentrado: 10 por brazo\n", encoding="utf-8")
        ahora = datetime(2026, 12, 22, 8)
        pasos = catalogo(Metas(), True, True, True)[0].pasos
        self.repeticiones.agregar(False, [Hecho(pasos[0], 30, 2, (100, 140)), Hecho(pasos[1], 12, 2, (0, 48))], ahora)
        self.registro.agregar("entrenamiento", 1800, 840, "completo_1", "Cuerpo completo 1", ahora)
        self.assertEqual(self.repeticiones.marcas()["Curl concentrado", True], 10)
        texto = self.generar()
        self.assertIn("Curl concentrado: 10 por brazo (sugeridas 5) · tiempo: sin dato", texto)
        self.assertIn("Step-ups con mancuernas: 2 × 30 por pierna (sugeridas 24) · tiempo: 100 s + 140 s, promedio 120 s (2.0 s por rep)", texto)
        self.assertIn("Curl concentrado: 2 × 12 por brazo (sugeridas 8) · tiempo: 48 s (2.0 s por rep)", texto)
        self.assertIn("Repeticiones sin anotar. La app sugirió: Sit-ups: 8", texto)
        self.assertIn("| 2026-12-22 | 1 | 0 | 14 | 120 | 48 |", texto)      # 30 y 12 por 2 lados y 2 series
        self.assertIn("| 2026-12-21 | 0 | 2 | 11 | - | 20 |", texto)


class PruebasArchivos(unittest.TestCase):
    def test_config_invalida_se_corrige(self):
        c = Config.desde_dict({"minutos_sentado": 0, "minutos_posponer": "x", "sonido": "no", "nivel": "dios", "otra": 1})
        self.assertEqual((c.minutos_sentado, c.minutos_posponer, c.sonido, c.nivel), (1, 5, True, "intermedio"))

    def test_guardar_y_cargar(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "config.json"
            Config(nivel="avanzado").guardar(ruta)
            self.assertEqual(Config.cargar(ruta).nivel, "avanzado")
            ruta.write_text("{roto", encoding="utf-8")
            self.assertEqual(Config.cargar(ruta), Config())

    def test_registro_suma_solo_el_dia(self):
        with tempfile.TemporaryDirectory() as d:
            r = Registro(Path(d) / "registro.csv")
            self.assertEqual((r.del_dia(), r.ultimo_entrenamiento()), ((0, None), None))
            r.agregar("entrenamiento", 1800, 840, "circuito", "Circuito", datetime(2026, 12, 20, 11))
            r.agregar("corta", 1800, 300, "", "Camina 5 minutos", datetime(2026, 12, 21, 10))
            self.assertEqual(r.del_dia(date(2026, 12, 21)), (1, None))
            self.assertEqual(r.del_dia(date(2026, 12, 20)), (1, "Circuito"))
            self.assertEqual(r.ultimo_entrenamiento(), "circuito")

    def test_nombre_legible(self):
        self.assertEqual(nombre_legible("C:#Program Files#Zoom#Zoom.exe"), "Zoom")
        self.assertEqual(nombre_legible("MSTeams_8wekyb3d8bbwe"), "MSTeams")


if __name__ == "__main__":
    unittest.main()
