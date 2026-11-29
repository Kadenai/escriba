"""Texto principal e volta a ele, com os métodos do App e dublês no lugar da janela."""

import queue
from types import SimpleNamespace

import pytest

import app
from detector import Detector


class Var:
    def __init__(self, valor=""):
        self.valor = valor

    def get(self):
        return self.valor

    def set(self, valor):
        self.valor = valor


class Raiz:
    def __init__(self):
        self.agendados = {}

    def after(self, ms, funcao, *args):
        self.agendados[len(self.agendados) + 1] = (funcao, args)
        return len(self.agendados)

    def after_cancel(self, chave):
        self.agendados.pop(chave, None)


@pytest.fixture
def tela():
    s = SimpleNamespace(
        raiz=Raiz(), lido=Var(), envio=Var(), envios=queue.Queue(), detector=Detector(3),
        principal=None, volta=None, pendente=None, aviso=None, alvo=None, inicio=None,
        v={"principal": Var(), "modo": Var("lcv"), "retorno": Var("60"), "host": Var("1.2.3.4"),
           "porta": Var("8091"), "token": Var("t"), "confirmar": Var(False),
           "transcricao": Var(False)})
    for nome in ("_mudar_principal", "_marcar_volta", "_voltar", "_enviar", "_pedir", "_recorte",
                 "_cancelar", "_inteiro", "_ouvido", "_transcrever"):
        setattr(s, nome, getattr(app.App, nome).__get__(s))
    s._atualizar_ouvido = lambda *_: None
    return s


def principal(s, texto):
    s.v["principal"].set(texto)
    s._mudar_principal()


def falar(s, texto):
    s._ouvido(texto, True, 0.0)
    while not s.envios.empty():
        s.envios.get()


def voltar(s):
    """Dispara a volta armada e devolve o texto do que ela enviou ao Holyrics."""
    s.volta = None
    funcao, args = next(a for a in s.raiz.agendados.values() if a[0].__name__ == "_voltar")
    funcao(*args)
    return s.envios.get_nowait()[2]


def armada(s):
    return s.volta in s.raiz.agendados


@pytest.mark.parametrize("texto, esperado", [
    ("2 Coríntios", "→ 2 Coríntios"),        # só o livro vale, como no envio
    ("2Co", "→ 2 Coríntios"),
    ("Romanos", "→ Romanos"),
    ("2 Coríntios 4:1", "→ 2 Coríntios 4:1"),
    ("xyz", "não entendi"),
])
def test_principal_aceita_o_que_o_envio_aceita(tela, texto, esperado):
    principal(tela, texto)
    assert tela.lido.get() == esperado


def test_principal_so_livro_volta_ao_livro(tela):
    principal(tela, "2 Coríntios")
    falar(tela, "romanos oito vinte e oito")
    assert voltar(tela) == "2 Coríntios (texto principal)"


def test_principal_so_livro_adota_o_capitulo_citado(tela):
    principal(tela, "2 Coríntios")
    falar(tela, "segunda coríntios cinco dezessete")
    assert tela.principal == (47, 5, 17) and not armada(tela)
    falar(tela, "romanos oito vinte e oito")
    assert voltar(tela) == "2 Coríntios 5:17 (texto principal)"


def test_principal_com_capitulo_continua_igual(tela):
    principal(tela, "2 Coríntios 4:1")
    falar(tela, "versículo dois")
    assert tela.principal == (47, 4, 2)
    falar(tela, "segunda coríntios cinco um")  # outro capítulo é outra citação
    assert armada(tela) and tela.principal == (47, 4, 2)
    assert voltar(tela) == "2 Coríntios 4:2 (texto principal)"
