"""La misma plata significa cosas distintas según la obra."""
from app.evaluacion import Cifras, cambio, en_el_negocio, obra


def c(utilidad, plan=1_000_000, ingreso=5_000_000, parado=50_000, desfase=0):
    return Cifras(ingreso, utilidad, plan, parado, desfase)


def test_cien_mil_no_pesan_lo_mismo():
    grande, chica = cambio(c(5_000_000), c(4_900_000)), cambio(c(300_000), c(200_000))
    assert (grande.titulo, chica.titulo) == ("No es grave", "Grave")
    assert "2%" in grande.detalle and "33%" in chica.detalle


def test_pasar_a_perdida_es_grave_aunque_sea_poco():
    x = cambio(c(10_000), c(-5_000))
    assert x.nivel == "rojo" and "empieza a perder" in x.detalle


def test_una_perdida_chica_que_atrasa_la_entrega_se_avisa():
    x = cambio(c(1_000_000, desfase=-1), c(960_000, desfase=2))
    assert x.nivel == "amarillo" and "2 días después de lo pactado" in x.detalle


def test_lo_bueno_tambien_se_mide():
    assert cambio(c(5_000_000), c(5_050_000)).detalle.endswith("antes de perder plata.")
    assert "cambio chico" in cambio(c(5_000_000), c(5_050_000)).detalle
    assert cambio(c(100_000), c(150_000)).titulo == "Muy buena noticia"
    assert cambio(c(-20_000), c(30_000)).detalle.startswith("La obra deja de perder")
    assert cambio(c(-200_000), c(-150_000)).titulo == "Ayuda, pero no alcanza"


def test_si_nada_cambia_lo_dice():
    assert cambio(c(1), c(1)).titulo == "Sin problema"
    assert cambio(c(9, desfase=0), c(9, desfase=3)).titulo == "Ojo con la fecha"


def test_estado_de_la_obra():
    assert obra(c(-1)).titulo == "Esta obra pierde plata"
    assert obra(c(100_000)).titulo == "Está en riesgo" and "2 días" in obra(c(100_000)).detalle
    assert obra(c(700_000)).titulo == "Gana menos de lo esperado" and "70%" in obra(c(700_000)).detalle
    assert obra(c(950_000)).nivel == "verde" and obra(c(1_300_000)).titulo == "Va mejor de lo esperado"
    assert obra(c(950_000, desfase=4)).nivel == "amarillo"
    assert obra(c(500_000, plan=0, parado=None)).titulo == "Va mejor de lo esperado"


def test_peso_en_el_negocio():
    assert "60%" in en_el_negocio(600, [400, -50]) and "más te deja" in en_el_negocio(600, [400, -50])
    assert en_el_negocio(-100, [400]) == "Se come el 25% de lo que ganan tus otras obras."
    assert en_el_negocio(500, []) == "" and en_el_negocio(-5, [-3]) == ""
