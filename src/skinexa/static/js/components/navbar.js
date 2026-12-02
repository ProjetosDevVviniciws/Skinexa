function inicializarAvataresUsuario() {
    const imagens = document.querySelectorAll(
        ".site-user-avatar-image"
    );

    imagens.forEach((imagem) => {
        const ocultarImagem = () => {
            imagem.hidden = true;
        };

        imagem.addEventListener(
            "error",
            ocultarImagem
        );

        if (
            imagem.complete &&
            imagem.naturalWidth === 0
        ) {
            ocultarImagem();
        }
    });
}

inicializarAvataresUsuario();