/* =========================================
   DATAHUB - COMPORTAMENTOS DA INTERFACE
   ========================================= */

(function () {
    'use strict';

    // ---------- Ícones Lucide ----------

    if (window.lucide) {
        window.lucide.createIcons({
            attrs: {
                'aria-hidden': 'true',
                focusable: 'false',
            },
        });
    }

    // ---------- Sidebar recolhível (desktop) ----------

    var raiz = document.documentElement;
    var botaoSidebar = document.querySelector('[data-sidebar-toggle]');

    function atualizarBotaoSidebar() {
        if (!botaoSidebar) {
            return;
        }

        var recolhida = raiz.classList.contains('sidebar-recolhida');

        botaoSidebar.setAttribute('aria-expanded', String(!recolhida));
        botaoSidebar.setAttribute(
            'aria-label',
            recolhida ? 'Expandir menu lateral' : 'Recolher menu lateral'
        );
    }

    if (botaoSidebar) {
        atualizarBotaoSidebar();

        botaoSidebar.addEventListener('click', function () {
            raiz.classList.toggle('sidebar-recolhida');
            atualizarBotaoSidebar();

            try {
                localStorage.setItem(
                    'dh-sidebar',
                    raiz.classList.contains('sidebar-recolhida') ? 'recolhida' : 'expandida'
                );
            } catch (erro) {
                // Armazenamento indisponível: o estado vale apenas para esta página.
            }
        });
    }

    // ---------- Modal de exclusão ----------
    // Os links de exclusão continuam apontando para a página de confirmação;
    // com JavaScript ativo, a confirmação acontece em um modal com o mesmo
    // formulário POST protegido por CSRF.

    var modal = document.getElementById('modalExcluir');

    if (modal && window.bootstrap) {
        var formulario = modal.querySelector('[data-modal-excluir-form]');
        var nome = modal.querySelector('[data-modal-excluir-nome]');
        var mensagem = modal.querySelector('[data-modal-excluir-mensagem]');
        var instancia = window.bootstrap.Modal.getOrCreateInstance(modal);
        var mensagemPadrao = mensagem.textContent;

        document.addEventListener('click', function (evento) {
            var gatilho = evento.target.closest('[data-excluir-url]');

            if (!gatilho) {
                return;
            }

            evento.preventDefault();

            formulario.setAttribute('action', gatilho.getAttribute('data-excluir-url'));
            nome.textContent = gatilho.getAttribute('data-excluir-nome') || 'este item';
            mensagem.textContent = gatilho.getAttribute('data-excluir-mensagem') || mensagemPadrao;

            instancia.show(gatilho);
        });
    }
})();
