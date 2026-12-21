import sys
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from entrenamientos import MAX_MINUTOS, NIVELES, catalogo, pausa_corta, siguiente  # noqa: E402
from nucleo import Config, Cronometro, Registro  # noqa: E402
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
    def test_ninguno_pasa_de_15_minutos(self):
        for nivel in NIVELES:
            for barra in (True, False):
                for e in catalogo(nivel, barra, True):
                    self.assertLessEqual(e.segundos, MAX_MINUTOS * 60, e.id)

    def test_respeta_barra_y_carrera(self):
        lista = catalogo("avanzado", False, False)
        texto = " ".join(x for e in lista for x in e.ejercicios).lower()
        for prohibido in ("pull-up", "chin-up", "colgado"):
            self.assertNotIn(prohibido, texto)
        self.assertFalse([e for e in lista if "carrera" in e.id])
        self.assertNotIn("colgado", " ".join(pausa_corta(i, False) for i in range(20)))

    def test_rota_por_todos_y_salta_los_no_disponibles(self):
        lista = catalogo("intermedio", True, True)
        vistos, ultimo = [], None
        for _ in lista:
            ultimo = siguiente(lista, ultimo).id
            vistos.append(ultimo)
        self.assertEqual(vistos, [e.id for e in lista])
        self.assertEqual(siguiente(lista, ultimo).id, lista[0].id)
        self.assertEqual(siguiente(catalogo("intermedio", True, False), "empuje_jalon").id, "piernas_core")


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
