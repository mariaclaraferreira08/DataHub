import os

from django.shortcuts import (
    render,
    redirect,
    get_object_or_404,
)
from django.core.paginator import Paginator
from django.http import FileResponse, Http404
from django.views.decorators.http import require_GET

from .models import Categoria, Dataset
from .forms import CategoriaForm, DatasetForm
from .preview import (
    FORMATOS_COM_PREVIEW,
    LINHAS_PREVIEW,
    ErroPreview,
    ler_preview_tabular,
    suporta_preview,
)
from django.contrib.auth.decorators import login_required

# =====================================================
# HOME
# =====================================================
@login_required(login_url='users:signin')
def home(request):
    quantidade_categorias = Categoria.objects.count()
    quantidade_datasets = Dataset.objects.count()
    quantidade_com_arquivo = Dataset.objects.exclude(
        arquivo=""
    ).exclude(
        arquivo__isnull=True
    ).count()

    datasets_recentes = Dataset.objects.select_related(
        "categoria"
    ).order_by("-id")[:5]

    contexto = {
        "quantidade_categorias": quantidade_categorias,
        "quantidade_datasets": quantidade_datasets,
        "quantidade_com_arquivo": quantidade_com_arquivo,
        "datasets_recentes": datasets_recentes,
        "formatos_com_preview": FORMATOS_COM_PREVIEW,
    }

    return render(
        request,
        "catalogo/home.html",
        contexto,
    )


# =====================================================
# CATEGORIAS
# =====================================================
@login_required(login_url='users:signin')
def categoria_lista(request):
    categorias = Categoria.objects.all().order_by("nome")

    return render(
        request,
        "catalogo/categorias/lista.html",
        {
            "categorias": categorias,
        },
    )

@login_required(login_url='users:signin')
def categoria_criar(request):
    if request.method == "POST":
        form = CategoriaForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect("categoria_lista")

    else:
        form = CategoriaForm()

    return render(
        request,
        "catalogo/categorias/formulario.html",
        {
            "form": form,
            "titulo": "Nova Categoria",
        },
    )

@login_required(login_url='users:signin')
def categoria_editar(request, id):
    categoria = get_object_or_404(
        Categoria,
        id=id,
    )

    if request.method == "POST":
        form = CategoriaForm(
            request.POST,
            instance=categoria,
        )

        if form.is_valid():
            form.save()
            return redirect("categoria_lista")

    else:
        form = CategoriaForm(
            instance=categoria
        )

    return render(
        request,
        "catalogo/categorias/formulario.html",
        {
            "form": form,
            "titulo": "Editar Categoria",
        },
    )

@login_required(login_url='users:signin')
def categoria_excluir(request, id):
    categoria = get_object_or_404(
        Categoria,
        id=id,
    )

    if request.method == "POST":
        categoria.delete()
        return redirect("categoria_lista")

    return render(
        request,
        "catalogo/categorias/excluir.html",
        {
            "categoria": categoria,
        },
    )


# =====================================================
# DATASETS
# =====================================================
@login_required(login_url='users:signin')
def dataset_lista(request):
    datasets = Dataset.objects.select_related(
        "categoria"
    ).all()

    busca = request.GET.get(
        "busca",
        ""
    ).strip()

    categoria = request.GET.get(
        "categoria",
        ""
    )

    formato = request.GET.get(
        "formato",
        ""
    )

    if busca:
        datasets = datasets.filter(
            nome__icontains=busca
        )

    if categoria:
        datasets = datasets.filter(
            categoria_id=categoria
        )

    if formato:
        datasets = datasets.filter(
            formato=formato
        )

    datasets = datasets.order_by("nome")

    categorias = Categoria.objects.all().order_by(
        "nome"
    )

    pagina = Paginator(datasets, 15).get_page(
        request.GET.get("pagina")
    )

    # Preserva os filtros ativos nos links de paginação.
    filtros = request.GET.copy()
    filtros.pop("pagina", None)

    contexto = {
        "datasets": pagina,
        "pagina": pagina,
        "filtros_query": filtros.urlencode(),
        "total_datasets": pagina.paginator.count,
        "categorias": categorias,
        "formatos": Dataset.FORMATOS,
        "formatos_com_preview": FORMATOS_COM_PREVIEW,

        "busca": busca,
        "categoria_selecionada": categoria,
        "formato_selecionado": formato,
    }

    return render(
        request,
        "catalogo/datasets/lista.html",
        contexto,
    )

@login_required(login_url='users:signin')
def dataset_criar(request):
    if request.method == "POST":
        form = DatasetForm(
            request.POST,
            request.FILES,
        )

        if form.is_valid():
            form.save()
            return redirect("dataset_lista")

    else:
        form = DatasetForm()

    return render(
        request,
        "catalogo/datasets/formulario.html",
        {
            "form": form,
            "titulo": "Novo Dataset",
        },
    )

@login_required(login_url='users:signin')
def dataset_editar(request, id):
    dataset = get_object_or_404(
        Dataset,
        id=id,
    )

    if request.method == "POST":
        form = DatasetForm(
            request.POST,
            request.FILES,
            instance=dataset,
        )

        if form.is_valid():
            form.save()
            return redirect("dataset_lista")

    else:
        form = DatasetForm(
            instance=dataset
        )

    return render(
        request,
        "catalogo/datasets/formulario.html",
        {
            "form": form,
            "titulo": "Editar Dataset",
            "dataset": dataset,
        },
    )

@login_required(login_url='users:signin')
def dataset_excluir(request, id):
    dataset = get_object_or_404(
        Dataset,
        id=id,
    )

    if request.method == "POST":
        dataset.delete()
        return redirect("dataset_lista")

    return render(
        request,
        "catalogo/datasets/excluir.html",
        {
            "dataset": dataset,
        },
    )

@login_required(login_url='users:signin')
@require_GET
def dataset_visualizar(request, id):
    dataset = get_object_or_404(
        Dataset.objects.select_related("categoria"),
        id=id,
    )

    contexto = {
        "dataset": dataset,
        "nome_arquivo": (
            os.path.basename(dataset.arquivo.name)
            if dataset.arquivo
            else ""
        ),
        "suporta_preview": suporta_preview(dataset),
        "formatos_com_preview": FORMATOS_COM_PREVIEW,
        "linhas_preview": LINHAS_PREVIEW,
        "preview": None,
        "erro": None,
        "tamanho_arquivo": None,
        "arquivo_disponivel": False,
    }

    if dataset.arquivo:
        try:
            contexto["tamanho_arquivo"] = dataset.arquivo.size
            contexto["arquivo_disponivel"] = True
        except (FileNotFoundError, OSError):
            contexto["erro"] = (
                "O arquivo associado a este dataset não foi encontrado "
                "no armazenamento."
            )

    if contexto["suporta_preview"] and not contexto["erro"]:
        try:
            contexto["preview"] = ler_preview_tabular(
                dataset.arquivo,
                dataset.formato,
            )
        except ErroPreview as erro:
            contexto["erro"] = str(erro)

    return render(
        request,
        "catalogo/datasets/preview.html",
        contexto,
    )

@login_required(login_url='users:signin')
@require_GET
def dataset_baixar(request, id):
    dataset = get_object_or_404(
        Dataset,
        id=id,
    )

    if not dataset.arquivo:
        raise Http404("Este dataset não possui arquivo.")

    try:
        arquivo = dataset.arquivo.open("rb")
    except (FileNotFoundError, OSError):
        raise Http404("Arquivo não encontrado.")

    return FileResponse(
        arquivo,
        as_attachment=True,
        filename=os.path.basename(dataset.arquivo.name),
    )
