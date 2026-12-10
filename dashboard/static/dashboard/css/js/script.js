const modalElemento = document.querySelector("#modal");

const meuModal = new bootstrap.Modal(modalElemento);

function buscarMensagens() {
    console.log("Buscando mensagens...");

    const divMensagens =
        document.querySelector("#div-mensagens");

    fetch(divMensagens.dataset.url)
        .then(response => response.text())
        .then(resposta => {

            divMensagens.innerHTML = resposta;

            document
                .querySelectorAll("#div-mensagens .toast")
                .forEach(function (toastEl) {

                    const toast =
                        new bootstrap.Toast(toastEl);

                    toast.show();

                });

        });
}

function obterPaginaAtual() {
    const paginaAtiva =
        document.querySelector(".page-number.active");

    return paginaAtiva
        ? paginaAtiva.textContent.trim()
        : "1";
}

function construirUrlLista(opcoes) {
    const container =
        document.querySelector("#container-lista");

    if (!container) {
        return null;
    }

    const url = new URL(
        container.dataset.url,
        window.location.href
    );
    const parametrosAtual =
        new URLSearchParams(window.location.search);
    const formulario =
        document.querySelector(
            "form[id^='form-pesquisa-']"
        );
    const campoPesquisa =
        formulario
            ? formulario.querySelector("input[name='f']")
            : null;
    const filtroStatus =
        formulario
            ? formulario.querySelector(".filtro-status.ativo")
            : null;

    ["ordenar", "next"].forEach(function (nome) {
        if (parametrosAtual.has(nome)) {
            url.searchParams.set(
                nome,
                parametrosAtual.get(nome)
            );
        }
    });

    if (campoPesquisa) {
        const termo = campoPesquisa.value.trim();

        if (termo) {
            url.searchParams.set("f", termo);
        } else {
            url.searchParams.delete("f");
        }
    }

    if (filtroStatus) {
        const status = filtroStatus.dataset.status;

        if (status) {
            url.searchParams.set("status", status);
        } else {
            url.searchParams.delete("status");
        }
    }

    const pagina = opcoes && opcoes.page
        ? opcoes.page
        : obterPaginaAtual();

    url.searchParams.set("page", pagina);

    return url;
}

function atualizarLista(seletor, opcoes) {
    const divLista = document.querySelector(seletor);
    const url = construirUrlLista(opcoes);

    if (!divLista || !url) {
        return;
    }

    fetch(url)
        .then(response => response.text())
        .then(html => {
            divLista.innerHTML = html;

            const marcadorTotal =
                divLista.querySelector("[data-total-membros]");
            const contador =
                document.querySelector("#contador-membros-equipe");
            const botaoNovo =
                document.querySelector("#btn-novo-membro");

            if (marcadorTotal && contador) {
                const total = parseInt(
                    marcadorTotal.dataset.totalMembros,
                    10
                );

                contador.textContent =
                    `${total} de 4 integrantes cadastrados.`;

                if (botaoNovo) {
                    botaoNovo.hidden = total >= 4;
                }
            }
        })
        .catch(erro => {
            console.error("Erro ao atualizar a listagem:", erro);
        });
}

document.addEventListener("click", function (evento) {

const botao = evento.target.closest(".btn-novo");

if (botao) {

    evento.preventDefault();

    console.log("clicou");

    fetch(botao.href)

        .then(response => response.text())

        .then(conteudo => {

            document.querySelector(
                ".modal-title"
            ).innerHTML = botao.dataset.titulo;

            document.querySelector(
                ".modal-body"
            ).innerHTML = conteudo;

            const form =
                document.querySelector(".form-modal");

            form.action = botao.href;
            form.dataset.operacao = "criar";

            meuModal.show();

        });

}

});
document.addEventListener("click", function (evento) {

    if (!evento.target.closest(".btn-salvar")) {
        return;
    }

    console.log("salvando");

    const form = document.querySelector(".form-modal");

    if (!form) {
        console.error("Formulário não encontrado.");
        return;
    }

    fetch(form.action, {
        method: "POST",
        body: new FormData(form)
    })

    .then(response => response.text())

    .then(conteudo => {

        console.log(conteudo);

        if (conteudo.trim() === "ok") {

            document.activeElement.blur();

            meuModal.hide();

            atualizarLista("#container-lista", {
                page: form.dataset.operacao === "criar"
                    ? "1"
                    : obterPaginaAtual()
            });
            buscarMensagens();

        } else {

            document.querySelector(".modal-body").innerHTML =
                conteudo;

        }

    })

    .catch(erro => {

        console.error(
            "Erro ao salvar:",
            erro
        );

    });

});
document.addEventListener("click", function (evento) {

const botao = evento.target.closest(".btn-editar");

if (botao) {

    evento.preventDefault();

    fetch(botao.href)

        .then(response => response.text())

        .then(html => {

            document.querySelector(
                "#modal .modal-body"
            ).innerHTML = html;

            const form =
                document.querySelector(".form-modal");

            form.action = botao.href;
            form.dataset.operacao = "editar";

            meuModal.show();

        });

}

});

document.addEventListener("click", function (evento) {

const botao = evento.target.closest(".detalhar");

if (botao) {

    evento.preventDefault();

    fetch(botao.href)

        .then(response => response.text())

        .then(html => {

            document.querySelector(
                "#modal .modal-body"
            ).innerHTML = html;

            meuModal.show();

        });

}

});

document.addEventListener("click", function (evento) {

const botao = evento.target.closest(".remover");

if (botao) {

    evento.preventDefault();

    fetch(botao.href)

        .then(response => response.text())

        .then(html => {

            document.querySelector(
                "#modal .modal-body"
            ).innerHTML = html;

            meuModal.show();

        });

}

});

document.addEventListener("click", function (evento) {

if (evento.target.closest(".confirmar")) {

    evento.preventDefault();

    const formRemover =
        document.querySelector(".form-remover");

    fetch(formRemover.action, {
        method: "POST",
        body: new FormData(formRemover)
    })

    .then(response => response.text())

    .then(conteudo => {

        if (conteudo === "ok") {

            document.activeElement.blur();

            meuModal.hide();

            atualizarLista("#container-lista", {
                page: obterPaginaAtual()
            });

            buscarMensagens();

        } else {

            document.querySelector(
                ".modal-body"
            ).innerHTML = conteudo;

        }

    });

}

});


document.addEventListener("click", function (event) {

    const botao = event.target.closest(
        "#btn-adicionar-programacao"
    );

    if (!botao) {
        return;
    }

    const container = document.getElementById(
        "programacoes-container"
    );

    const totalForms = document.getElementById(
        "id_form-TOTAL_FORMS"
    );

    const template = document.getElementById(
        "programacao-empty-form"
    );

    if (!container || !totalForms || !template) {
        console.error(
            "Elementos do formulário de programação não encontrados."
        );

        return;
    }

    const indice = parseInt(
        totalForms.value,
        10
    );

    const html = template.innerHTML.replace(
        /__prefix__/g,
        indice
    );

    container.insertAdjacentHTML(
        "beforeend",
        html
    );

    totalForms.value = indice + 1;

    atualizarNumeracao();

});

function mostrarEstadoVazioPedidos(corpoTabela) {
    if (corpoTabela.querySelector("tr")) {
        return;
    }

    const modeloVazio =
        document.querySelector("#pedido-vazio-template");

    corpoTabela.append(
        modeloVazio.content.cloneNode(true)
    );
}

let atrasoPesquisa;

document.addEventListener("submit", function (evento) {
    if (!evento.target.id.startsWith("form-pesquisa-")) {
        return;
    }

    evento.preventDefault();
    atualizarLista("#container-lista", { page: "1" });
});

document.addEventListener("submit", function (evento) {
    const form = evento.target;

    if (
        !form.matches(
            ".form-config-equipe, .form-config-apresentacao"
        )
    ) {
        return;
    }

    evento.preventDefault();

    fetch(form.action, {
        method: "POST",
        body: new FormData(form)
    })
        .then(response => response.text())
        .then(conteudo => {
            if (conteudo.trim() === "ok") {
                buscarMensagens();
                atualizarLista("#container-lista");
            } else {
                form.outerHTML = conteudo;
                buscarMensagens();
            }
        })
        .catch(erro => {
            console.error(
                "Erro ao atualizar texto da equipe:",
                erro
            );
        });
});

document.addEventListener("input", function (evento) {
    if (
        !evento.target.matches(
            "form[id^='form-pesquisa-'] input[name='f']"
        )
    ) {
        return;
    }

    clearTimeout(atrasoPesquisa);
    atrasoPesquisa = setTimeout(
        function () {
            atualizarLista("#container-lista", { page: "1" });
        },
        350
    );
});

document.addEventListener("click", function (evento) {
    const link = evento.target.closest(".paginacao a");

    if (!link) {
        return;
    }

    evento.preventDefault();
    const pagina = new URL(link.href).searchParams.get("page");
    atualizarLista("#container-lista", { page: pagina });
});

document.addEventListener("click", function (evento) {
    const botao = evento.target.closest(".filtro-status");

    if (!botao) {
        return;
    }

    document.querySelectorAll(".filtro-status").forEach(function (item) {
        item.classList.remove("ativo");
    });

    botao.classList.add("ativo");
    atualizarLista("#container-lista", { page: "1" });
});

document.addEventListener("click", function (evento) {
    const botao = evento.target.closest(".acao-status");

    if (!botao) {
        return;
    }

    const linha = botao.closest("tr[data-pedido-id]");

    botao.disabled = true;

    fetch(botao.dataset.url, {
        method: "POST",
        headers: {
            "X-CSRFToken": document.querySelector(
                "[name=csrfmiddlewaretoken]"
            ).value
        }
    })
        .then(response => {
            if (!response.ok) {
                throw new Error("Falha ao atualizar o pedido.");
            }

            return response.json();
        })
        .then(resultado => {
            const badge = linha.querySelector(".status-badge");

            badge.textContent = resultado.status_label;
            badge.className =
                `badge status-badge ${resultado.status_class}`;

            linha.dataset.status = resultado.status;

            linha.querySelectorAll(".acao-status").forEach(function (acao) {
                const tipo = acao.dataset.statusAcao;
                const mostrar =
                    (tipo === "aprovado" || tipo === "recusado")
                        ? resultado.status === "pendente"
                        : resultado.status === "aprovado";

                acao.hidden = !mostrar;
            });

            const filtroAtual = document.querySelector(
                ".filtro-status.ativo"
            );

            if (
                filtroAtual
                && filtroAtual.dataset.status
                && filtroAtual.dataset.status !== resultado.status
            ) {
                const corpoTabela = linha.closest("tbody");
                linha.remove();
                mostrarEstadoVazioPedidos(corpoTabela);
            }
        })
        .catch(erro => {
            console.error("Erro ao atualizar pedido:", erro);
        })
        .finally(() => {
            botao.disabled = false;
        });
});

function atualizarNumeracao() {

    document.querySelectorAll(
        "#programacoes-container .programacao-item"
    ).forEach(function (item, index) {

        const numero = item.querySelector(
            ".programacao-numero"
        );

        if (numero) {

            numero.textContent =
                `Programa ${index + 1}`;

        }

    });
}


document.addEventListener("click", function (event) {

    const botao = event.target.closest(
        ".btn-remover-programacao"
    );

    if (!botao) {
        return;
    }

    const item = botao.closest(
        ".programacao-item"
    );

    item.remove();

    atualizarNumeracao();
});
