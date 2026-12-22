import unittest
from datetime import date, timedelta
import banco, regras

HOJE = date(2026, 12, 22)


class Testes(unittest.TestCase):
    def setUp(self):
        self.con = banco.conectar(":memory:")
        self.id = banco.adicionar(self.con, "Feijão", "grãos", HOJE, HOJE + timedelta(days=10), 2)

    def test_marcos(self):
        self.assertEqual([regras.marco_atual(d) for d in (31, 30, 10, 5, 1, -3)],
                         [None, 30, 15, 7, 1, 0])

    def test_alerta_nao_duplica(self):
        item, marco, _ = banco.alertas_pendentes(self.con, HOJE)[0]
        banco.registrar_alerta(self.con, item["id"], marco, HOJE)
        self.assertEqual(banco.alertas_pendentes(self.con, HOJE), [])
        self.assertEqual(banco.alertas_pendentes(self.con, HOJE + timedelta(days=5))[0][1], 7)

    def test_busca_apelido_e_baixa(self):
        self.assertTrue(banco.listar(self.con, busca="feijao"))
        self.assertEqual(banco.achar_catalogo(self.con, "PEITO de Frango")["categoria"], "carnes")
        banco.usar(self.con, self.id); banco.usar(self.con, self.id)
        self.assertEqual(banco.listar(self.con), [])


if __name__ == "__main__":
    unittest.main()
