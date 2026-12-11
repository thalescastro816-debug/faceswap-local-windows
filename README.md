# FaceSwapLocal para Windows

## Integração FaceFusion

A interface inclui instalação, configuração e inicialização do FaceFusion em um ambiente Python isolado.

1. Extraia todo o conteúdo do ZIP para uma pasta.
2. Clique em **Instalar FaceFusion** dentro do FaceSwapLocal.
3. O instalador utiliza Python 3.11 x64 e Git for Windows, clona o repositório oficial e instala as dependências em \`%LOCALAPPDATA%\FaceSwapLocal\engines\FaceFusion\.venv\`.
4. Após a instalação, clique em **ABRIR FACEFUSION**. Na primeira inicialização, os modelos necessários podem ser baixados.

É necessária internet para instalar e baixar modelos. Reserve vários GB livres. Neste notebook o motor será iniciado pelo provedor CPU: é compatível, mas pode ser lento, principalmente em vídeos longos ou de alta resolução.

## FaceSwapLocal

- Imagem para imagem: exporta JPG.
- Imagem para vídeo: exporta MP4 e preserva o áudio quando possível.
- Cancelamento em pontos seguros.
- Integração natural opcional: harmonização de cor/iluminação, máscara com feather e suavização temporal.

## Importante

O FaceFusion não está embutido dentro do EXE único: seu código, dependências e modelos são instalados uma vez em pasta própria para evitar conflitos e manter o pacote principal estável. O ZIP inclui o instalador e a integração da interface.

O FaceFusion é um projeto de terceiros com licença OpenRAIL-AS. Consulte a licença e os termos dos modelos antes de redistribuir ou usar comercialmente. Use somente mídia que você tenha autorização para editar.
