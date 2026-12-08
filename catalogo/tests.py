import shutil
import tempfile

from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Categoria, Dataset
from .preview import LINHAS_PREVIEW


MEDIA_TESTES = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=MEDIA_TESTES)
class DatasetPreviewTests(TestCase):

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_TESTES, ignore_errors=True)

    def setUp(self):
        self.usuaria = User.objects.create_user(
            username="ana",
            password="SenhaForte123!",
        )
        self.client.force_login(self.usuaria)

        self.categoria = Categoria.objects.create(nome="Vendas")

    def criar_dataset(self, conteudo, nome_arquivo="dados.csv", formato="CSV"):
        dataset = Dataset.objects.create(
            nome="Vendas 2026",
            descricao="Vendas mensais",
            formato=formato,
            origem="ERP",
            categoria=self.categoria,
        )

        if conteudo is not None:
            if isinstance(conteudo, str):
                conteudo = conteudo.encode("utf-8")

            dataset.arquivo.save(nome_arquivo, ContentFile(conteudo))

        return dataset

    def visualizar(self, dataset):
        return self.client.get(
            reverse("dataset_visualizar", args=[dataset.id])
        )

    # ---------- Rotas e permissões ----------

    def test_preview_exige_autenticacao(self):
        dataset = self.criar_dataset("a,b\n1,2\n")
        self.client.logout()

        resposta = self.visualizar(dataset)

        self.assertEqual(resposta.status_code, 302)
        self.assertIn(reverse("users:signin"), resposta["Location"])

    def test_download_exige_autenticacao(self):
        dataset = self.criar_dataset("a,b\n1,2\n")
        self.client.logout()

        resposta = self.client.get(
            reverse("dataset_baixar", args=[dataset.id])
        )

        self.assertEqual(resposta.status_code, 302)
        self.assertIn(reverse("users:signin"), resposta["Location"])

    def test_dataset_inexistente_retorna_404(self):
        self.assertEqual(
            self.client.get(
                reverse("dataset_visualizar", args=[9999])
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(
                reverse("dataset_baixar", args=[9999])
            ).status_code,
            404,
        )

    def test_preview_e_download_aceitam_apenas_get(self):
        dataset = self.criar_dataset("a,b\n1,2\n")

        self.assertEqual(
            self.client.post(
                reverse("dataset_visualizar", args=[dataset.id])
            ).status_code,
            405,
        )
        self.assertEqual(
            self.client.post(
                reverse("dataset_baixar", args=[dataset.id])
            ).status_code,
            405,
        )

    def test_preview_e_download_sao_rotas_distintas(self):
        dataset = self.criar_dataset("a,b\n1,2\n")

        self.assertNotEqual(
            reverse("dataset_visualizar", args=[dataset.id]),
            reverse("dataset_baixar", args=[dataset.id]),
        )

    # ---------- Download ----------

    def test_download_retorna_arquivo_como_anexo(self):
        dataset = self.criar_dataset("a,b\n1,2\n")

        resposta = self.client.get(
            reverse("dataset_baixar", args=[dataset.id])
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertIn("attachment", resposta["Content-Disposition"])
        self.assertEqual(
            b"".join(resposta.streaming_content),
            b"a,b\n1,2\n",
        )

    def test_download_de_dataset_sem_arquivo_retorna_404(self):
        dataset = self.criar_dataset(None)

        resposta = self.client.get(
            reverse("dataset_baixar", args=[dataset.id])
        )

        self.assertEqual(resposta.status_code, 404)

    def test_download_de_arquivo_ausente_no_storage_retorna_404(self):
        dataset = self.criar_dataset("a,b\n1,2\n")
        dataset.arquivo.storage.delete(dataset.arquivo.name)

        resposta = self.client.get(
            reverse("dataset_baixar", args=[dataset.id])
        )

        self.assertEqual(resposta.status_code, 404)

    # ---------- Leitura de CSV ----------

    def test_csv_utf8(self):
        dataset = self.criar_dataset(
            "nome,cidade,valor\n"
            "Ana,São Paulo,10\n"
            "João,Belém,20\n"
        )

        resposta = self.visualizar(dataset)
        preview = resposta.context["preview"]

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(preview["colunas"], ["nome", "cidade", "valor"])
        self.assertEqual(preview["total_linhas"], 2)
        self.assertEqual(preview["quantidade_colunas"], 3)
        self.assertEqual(preview["codificacao"], "UTF-8")
        self.assertContains(resposta, "São Paulo")
        self.assertContains(resposta, "Belém")

    def test_csv_utf8_com_bom(self):
        dataset = self.criar_dataset(
            "﻿nome,valor\nAna,10\n".encode("utf-8")
        )

        preview = self.visualizar(dataset).context["preview"]

        # O BOM não pode aparecer no nome da primeira coluna.
        self.assertEqual(preview["colunas"], ["nome", "valor"])
        self.assertEqual(preview["codificacao"], "UTF-8 com BOM")

    def test_csv_com_ponto_e_virgula(self):
        dataset = self.criar_dataset(
            "nome;cidade;valor\n"
            "Ana;\"Rio; RJ\";10,5\n"
            "Bia;Recife;7\n"
        )

        preview = self.visualizar(dataset).context["preview"]

        self.assertEqual(preview["colunas"], ["nome", "cidade", "valor"])
        self.assertEqual(preview["delimitador"], "Ponto e vírgula (;)")
        self.assertEqual(preview["linhas"][0][1]["texto"], "Rio; RJ")
        self.assertEqual(preview["linhas"][0][2]["texto"], "10,5")

    def test_csv_com_aspas_e_virgulas_nos_campos(self):
        dataset = self.criar_dataset(
            'produto,descricao\n'
            'Mesa,"Madeira, 4 lugares"\n'
            'Cadeira,"Diz ""ergonômica"""\n'
        )

        preview = self.visualizar(dataset).context["preview"]

        self.assertEqual(preview["quantidade_colunas"], 2)
        self.assertEqual(
            preview["linhas"][0][1]["texto"],
            "Madeira, 4 lugares",
        )
        self.assertEqual(
            preview["linhas"][1][1]["texto"],
            'Diz "ergonômica"',
        )

    def test_csv_ignora_linhas_vazias(self):
        dataset = self.criar_dataset("\n\na,b\n\n1,2\n\n3,4\n")

        preview = self.visualizar(dataset).context["preview"]

        self.assertEqual(preview["colunas"], ["a", "b"])
        self.assertEqual(preview["total_linhas"], 2)

    def test_csv_exibe_apenas_as_primeiras_linhas(self):
        linhas = "\n".join(f"{i},{i * 2}" for i in range(50))
        dataset = self.criar_dataset(f"x,y\n{linhas}\n")

        preview = self.visualizar(dataset).context["preview"]

        self.assertEqual(len(preview["linhas"]), LINHAS_PREVIEW)
        self.assertEqual(preview["total_linhas"], 50)
        self.assertTrue(preview["contagem_completa"])

    def test_csv_vazio(self):
        dataset = self.criar_dataset("")

        resposta = self.visualizar(dataset)

        self.assertTrue(resposta.context["preview"]["vazio"])
        self.assertContains(resposta, "Arquivo vazio")

    def test_csv_apenas_com_cabecalho(self):
        dataset = self.criar_dataset("a,b,c\n")

        resposta = self.visualizar(dataset)
        preview = resposta.context["preview"]

        self.assertEqual(preview["total_linhas"], 0)
        self.assertEqual(preview["quantidade_colunas"], 3)
        self.assertContains(resposta, "Sem registros")

    def test_csv_malformado(self):
        dataset = self.criar_dataset('a,b\n1,"aspas sem fechamento\n')

        resposta = self.visualizar(dataset)

        self.assertEqual(resposta.status_code, 200)
        self.assertTrue(resposta.context["preview"]["aviso"])
        self.assertFalse(resposta.context["preview"]["contagem_completa"])

    def test_csv_malformado_no_cabecalho(self):
        dataset = self.criar_dataset('"a"x,b\n1,2\n')

        resposta = self.visualizar(dataset)

        self.assertIsNone(resposta.context["preview"])
        self.assertIn(
            "Não foi possível interpretar",
            resposta.context["erro"],
        )

    def test_csv_com_linhas_irregulares_e_valores_ausentes(self):
        dataset = self.criar_dataset("a,b,c\n1,,3\n4\n5,6,7,8\n")

        preview = self.visualizar(dataset).context["preview"]

        self.assertEqual(preview["quantidade_colunas"], 4)
        self.assertEqual(preview["colunas"][3], "Coluna 4")
        self.assertEqual(preview["linhas_irregulares"], 2)
        self.assertTrue(preview["linhas"][0][1]["ausente"])
        self.assertTrue(preview["linhas"][1][2]["ausente"])

    def test_csv_sem_cabecalho(self):
        dataset = self.criar_dataset("1,2\n3,4\n")

        preview = self.visualizar(dataset).context["preview"]

        self.assertTrue(preview["sem_cabecalho"])
        self.assertEqual(preview["colunas"], ["Coluna 1", "Coluna 2"])
        self.assertEqual(preview["total_linhas"], 2)

    def test_csv_em_windows_1252(self):
        dataset = self.criar_dataset(
            "nome,cidade\nJoão,Belém\n".encode("cp1252")
        )

        resposta = self.visualizar(dataset)

        self.assertEqual(
            resposta.context["preview"]["codificacao"],
            "Windows-1252 (Latin-1)",
        )
        self.assertContains(resposta, "Belém")

    def test_conteudo_html_e_exibido_como_texto(self):
        dataset = self.criar_dataset(
            "nome,obs\n<script>alert(1)</script>,<b>negrito</b>\n"
        )

        resposta = self.visualizar(dataset)

        self.assertNotContains(resposta, "<script>alert(1)</script>")
        self.assertContains(resposta, "&lt;script&gt;alert(1)&lt;/script&gt;")
        self.assertNotContains(resposta, "<b>negrito</b>")

    def test_valores_longos_sao_abreviados(self):
        valor = "x" * 300
        dataset = self.criar_dataset(f"campo\n{valor}\n")

        resposta = self.visualizar(dataset)

        self.assertTrue(resposta.context["preview"]["linhas"][0][0]["truncado"])
        self.assertNotContains(resposta, f">{valor}<")

    def test_tsv(self):
        dataset = self.criar_dataset(
            "a\tb\n1\t2\n",
            nome_arquivo="dados.tsv",
            formato="TSV",
        )

        preview = self.visualizar(dataset).context["preview"]

        self.assertEqual(preview["colunas"], ["a", "b"])
        self.assertEqual(preview["delimitador"], "Tabulação")

    # ---------- Formatos sem suporte e casos especiais ----------

    def test_formato_sem_suporte_nao_e_lido(self):
        dataset = self.criar_dataset(
            '{"a": 1}',
            nome_arquivo="dados.json",
            formato="JSON",
        )

        resposta = self.visualizar(dataset)

        self.assertFalse(resposta.context["suporta_preview"])
        self.assertIsNone(resposta.context["preview"])
        self.assertContains(resposta, "Pré-visualização indisponível")
        self.assertContains(
            resposta,
            reverse("dataset_baixar", args=[dataset.id]),
        )

    def test_formato_outro_com_extensao_csv_nao_e_lido(self):
        dataset = self.criar_dataset(
            "a,b\n1,2\n",
            nome_arquivo="dados.csv",
            formato="OUTRO",
        )

        resposta = self.visualizar(dataset)

        self.assertFalse(resposta.context["suporta_preview"])
        self.assertIsNone(resposta.context["preview"])

    def test_dataset_sem_arquivo(self):
        dataset = self.criar_dataset(None)

        resposta = self.visualizar(dataset)

        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Nenhum arquivo enviado")
        self.assertNotContains(
            resposta,
            reverse("dataset_baixar", args=[dataset.id]),
        )

    def test_arquivo_ausente_no_storage(self):
        dataset = self.criar_dataset("a,b\n1,2\n")
        dataset.arquivo.storage.delete(dataset.arquivo.name)

        resposta = self.visualizar(dataset)

        self.assertEqual(resposta.status_code, 200)
        self.assertIn("não foi encontrado", resposta.context["erro"])

    def test_pagina_exibe_informacoes_do_dataset(self):
        dataset = self.criar_dataset("a,b\n1,2\n", nome_arquivo="vendas.csv")

        resposta = self.visualizar(dataset)

        self.assertContains(resposta, "Vendas 2026")
        self.assertContains(resposta, "Vendas mensais")
        self.assertContains(resposta, "vendas.csv")
        self.assertContains(resposta, reverse("dataset_lista"))
        self.assertContains(
            resposta,
            reverse("dataset_baixar", args=[dataset.id]),
        )

    # ---------- Catálogo ----------

    def test_catalogo_nao_aponta_para_o_arquivo_bruto(self):
        dataset = self.criar_dataset("a,b\n1,2\n")

        resposta = self.client.get(reverse("dataset_lista"))

        self.assertContains(
            resposta,
            reverse("dataset_visualizar", args=[dataset.id]),
        )
        self.assertContains(
            resposta,
            reverse("dataset_baixar", args=[dataset.id]),
        )
        self.assertNotContains(resposta, dataset.arquivo.url)

    def test_catalogo_paginado_preserva_filtros(self):
        for indice in range(20):
            Dataset.objects.create(
                nome=f"Dataset {indice:02d}",
                formato="CSV",
                origem="Teste",
                categoria=self.categoria,
            )

        resposta = self.client.get(
            reverse("dataset_lista"),
            {"formato": "CSV", "pagina": 2},
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.context["pagina"].number, 2)
        self.assertEqual(resposta.context["total_datasets"], 20)
        self.assertContains(resposta, "formato=CSV&amp;pagina=1")


class PaginasAutenticadasTests(TestCase):

    def setUp(self):
        self.usuaria = User.objects.create_user(
            username="ana",
            password="SenhaForte123!",
        )
        self.client.force_login(self.usuaria)

        categoria = Categoria.objects.create(nome="Vendas")
        self.dataset = Dataset.objects.create(
            nome="Vendas 2026",
            formato="CSV",
            origem="ERP",
            categoria=categoria,
        )
        self.categoria = categoria

    def test_paginas_principais_renderizam(self):
        urls = [
            reverse("home"),
            reverse("dataset_lista"),
            reverse("dataset_criar"),
            reverse("dataset_editar", args=[self.dataset.id]),
            reverse("dataset_excluir", args=[self.dataset.id]),
            reverse("categoria_lista"),
            reverse("categoria_criar"),
            reverse("categoria_editar", args=[self.categoria.id]),
            reverse("categoria_excluir", args=[self.categoria.id]),
        ]

        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_exclusao_continua_exigindo_post(self):
        self.client.get(
            reverse("dataset_excluir", args=[self.dataset.id])
        )
        self.assertTrue(
            Dataset.objects.filter(id=self.dataset.id).exists()
        )

        self.client.post(
            reverse("dataset_excluir", args=[self.dataset.id])
        )
        self.assertFalse(
            Dataset.objects.filter(id=self.dataset.id).exists()
        )

    def test_paginas_de_autenticacao_nao_exibem_sidebar(self):
        self.client.logout()

        for nome in ["users:signin", "users:signup"]:
            with self.subTest(pagina=nome):
                resposta = self.client.get(reverse(nome))
                self.assertEqual(resposta.status_code, 200)
                self.assertNotContains(resposta, 'id="sidebar"')
                self.assertNotContains(resposta, "id='sidebar'")
