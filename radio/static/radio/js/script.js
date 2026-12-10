
document.addEventListener("DOMContentLoaded", function () {
    // =========================
    // TOASTS
    // =========================

    document.querySelectorAll(".toast").forEach(function (toast) {
        const toastBootstrap = new bootstrap.Toast(toast);
        toastBootstrap.show();
    });

    // =========================
    // PEDIDOS
    // =========================

    const pedidoForm = document.querySelector("#pedido-form");

    if (pedidoForm) {
        pedidoForm.addEventListener("submit", function (event) {
            event.preventDefault();

            const formData = new FormData(pedidoForm);

            fetch(pedidoForm.dataset.url, {
                method: "POST",
                body: formData,
                headers: {
                    "X-CSRFToken": pedidoForm.querySelector(
                        "[name=csrfmiddlewaretoken]"
                    ).value
                }
            })
            .then(response => {
                if (!response.ok) {
                    throw new Error("Erro ao registrar pedido.");
                }

                return response.json();
            })
            .then(data => {
                const mensagens = document.querySelector("#div-mensagens");

                if (mensagens) {
                    mensagens.innerHTML = data.mensagens;

                    mensagens.querySelectorAll(".toast").forEach(toast => {
                        new bootstrap.Toast(toast).show();
                    });
                }

                if (data.sucesso) {
                    pedidoForm.reset();
                }
            })
            .catch(error => {
                console.error("Erro no AJAX do pedido:", error);
            });
        });
    }

    // =========================
    // SUGESTÕES
    // =========================

    const sugestaoForm = document.querySelector("#sugestao-form");

    if (sugestaoForm) {
        sugestaoForm.addEventListener("submit", function (event) {
            event.preventDefault();

            const formData = new FormData(sugestaoForm);

            fetch(sugestaoForm.dataset.url, {
                method: "POST",
                body: formData,
                headers: {
                    "X-CSRFToken": sugestaoForm.querySelector(
                        "[name=csrfmiddlewaretoken]"
                    ).value
                }
            })
            .then(response => {
                if (!response.ok) {
                    throw new Error("Erro ao registrar sugestão.");
                }

                return response.json();
            })
            .then(data => {
                const mensagens = document.querySelector("#div-mensagens");

                if (mensagens) {
                    mensagens.innerHTML = data.mensagens;

                    mensagens.querySelectorAll(".toast").forEach(toast => {
                        new bootstrap.Toast(toast).show();
                    });
                }

                if (data.sucesso) {
                    sugestaoForm.reset();
                }
            })
            .catch(error => {
                console.error("Erro no AJAX da sugestão:", error);
            });
        });
    }

    // =========================
    // PROGRAMAÇÃO
    // =========================

    const diasSemana = document.querySelectorAll(".dia-card[data-url]");
    const programacaoConteudo = document.querySelector(
        "#programacao-conteudo"
    );

    if (diasSemana.length && programacaoConteudo) {
        diasSemana.forEach(function (dia) {
            dia.addEventListener("click", function (event) {
                event.preventDefault();

                fetch(dia.dataset.url, {
                    headers: {
                        "X-Requested-With": "XMLHttpRequest"
                    }
                })
                .then(response => {
                    if (!response.ok) {
                        throw new Error("Erro ao carregar programação.");
                    }

                    return response.text();
                })
                .then(html => {
                    programacaoConteudo.innerHTML = html;

                    diasSemana.forEach(item => {
                        item.classList.remove("ativo");
                    });

                    dia.classList.add("ativo");

                    history.pushState({}, "", dia.href);
                })
                .catch(error => {
                    console.error(
                        "Erro ao carregar programação:",
                        error
                    );
                });
            });
        });
    }

    // =========================
    // PESQUISA E PAGINAÇÃO AJAX
    // =========================

    const formulario = document.getElementById("pesquisa-programas");
    const conteudo = document.getElementById("programas-conteudo");

    if (formulario && conteudo) {
        const urlAjax = formulario.dataset.url;
        const urlPagina = formulario.dataset.pagina;

        let requisicaoAtual = null;

        async function carregarProgramas(
            parametros,
            atualizarHistorico = true
        ) {
            if (requisicaoAtual) {
                requisicaoAtual.abort();
            }

            const controller = new AbortController();
            requisicaoAtual = controller;

            const url = new URL(urlAjax, window.location.origin);

            parametros.forEach((valor, chave) => {
                url.searchParams.set(chave, valor);
            });

            conteudo.setAttribute("aria-busy", "true");

            try {
                const resposta = await fetch(url, {
                    method: "GET",
                    headers: {
                        "X-Requested-With": "XMLHttpRequest"
                    },
                    signal: controller.signal
                });

                if (!resposta.ok) {
                    throw new Error(
                        `Erro ao carregar programas: ${resposta.status}`
                    );
                }

                const html = await resposta.text();

                // Atualiza os cards e a paginação.
                conteudo.innerHTML = html;

                // Atualiza o campo de pesquisa e a URL.
                if (atualizarHistorico) {
                    const urlPublica = new URL(
                        urlPagina,
                        window.location.origin
                    );

                    url.searchParams.forEach((valor, chave) => {
                        urlPublica.searchParams.set(chave, valor);
                    });

                    history.pushState(
                        {},
                        "",
                        urlPublica.pathname + urlPublica.search
                    );
                }

            } catch (erro) {
                if (erro.name !== "AbortError") {
                    console.error(
                        "Erro no AJAX de programas:",
                        erro
                    );
                }
            } finally {
                if (requisicaoAtual === controller) {
                    conteudo.removeAttribute("aria-busy");
                    requisicaoAtual = null;
                }
            }
        }

        // Pesquisa por nome do programa ou apresentador.
        formulario.addEventListener("submit", function (evento) {
            evento.preventDefault();

            const parametros = new URLSearchParams(
                new FormData(formulario)
            );

            parametros.set("page", "1");

            carregarProgramas(parametros);
        });

        // Paginação: intercepta os cliques sem recarregar a página.
        conteudo.addEventListener("click", function (evento) {
            const link = evento.target.closest("a");

            if (!link || !link.closest(".paginacao")) {
                return;
            }

            evento.preventDefault();

            const urlLink = new URL(
                link.href,
                window.location.origin
            );

            carregarProgramas(urlLink.searchParams);
        });

        // Suporte aos botões voltar e avançar do navegador.
        window.addEventListener("popstate", function () {
            const parametros = new URLSearchParams(
                window.location.search
            );

            const inputPesquisa = formulario.querySelector(
                'input[name="f"]'
            );

            if (inputPesquisa) {
                inputPesquisa.value = parametros.get("f") || "";
            }

            carregarProgramas(parametros, false);
        });
    }
});

// =========================
// CURTIDAS
// =========================

// Delegação de eventos: funciona também nos cards
// que forem inseridos posteriormente pelo AJAX.
document.addEventListener("click", function (event) {
    const botao = event.target.closest(".btn-curtir");

    if (!botao) {
        return;
    }

    event.preventDefault();

    const url = botao.dataset.url;
    const idPrograma = botao.dataset.id;
    const form = botao.closest("form");

    const csrfInput = form?.querySelector("[name=csrfmiddlewaretoken]");

    if (!csrfInput) {
        console.error("Token CSRF não encontrado no formulário da curtida.");
        return;
    }

    const formData = new FormData();
    formData.append("id_programa", idPrograma);

    fetch(url, {
        method: "POST",
        body: formData,
        headers: {
            "X-CSRFToken": csrfInput.value
        }
    })
    .then(response => {
        if (!response.ok) {
            throw new Error("Erro ao registrar curtida.");
        }

        return response.json();
    })
    .then(data => {
        const contador = form.querySelector(".contador");
        const icone = botao.querySelector("i");

        if (contador) {
            contador.textContent = data.total_curtidas;
        }

        if (icone) {
            icone.classList.remove(
                "bi-heart",
                "bi-heart-fill",
                "text-muted",
                "text-danger"
            );

            if (data.curtido) {
                icone.classList.add("bi-heart-fill", "text-danger");
            } else {
                icone.classList.add("bi-heart", "text-muted");
            }
        }
    })
    .catch(error => {
        console.error("Erro no AJAX da curtida:", error);
    });
});
