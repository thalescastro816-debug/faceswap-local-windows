# FaceSwap Local para Windows

Aplicativo desktop baseado no projeto Face-swap-from-video e no fluxo InsightFace/Inswapper.

## Recursos
- Imagem para imagem: foto de origem + imagem de destino; exporta JPG.
- Imagem para vídeo: processa quadros e exporta MP4; preserva o áudio quando possível.
- Novo trabalho: limpa os campos do modo selecionado.
- Cancelar: interrompe em pontos seguros durante download, processamento de quadros e junção do áudio.
- Integração natural opcional: harmoniza cor e iluminação em LAB, aplica máscara oval com feather e suaviza a transição com a pele/ambiente. Em vídeo, as estatísticas são suavizadas entre quadros para reduzir cintilação.

## Compilação
O GitHub Actions compila o executável no Windows. O arquivo FaceSwapLocal-Windows.zip será publicado como artefato da execução do workflow, acionado em push na branch main ou manualmente.

## Primeira execução
Na primeira execução, são baixados os modelos do InsightFace e o modelo Inswapper (aprox. 554 MB). É necessária internet e espaço livre em disco. Os modelos ficam em %LOCALAPPDATA%\FaceSwapLocal. Fotos e vídeos são processados localmente.

## Licenciamento
O código-fonte possui a licença incluída em LICENSE. Os pesos pré-treinados, especialmente Inswapper, têm condições próprias distintas da licença do código. Consulte os termos do InsightFace e obtenha as permissões apropriadas antes de distribuir ou usar comercialmente os modelos. Use apenas imagens e vídeos que tenha autorização para editar.


## Motores complementares (instalação separada)

A interface oferece atalhos opcionais para os motores dos projetos enviados:

- **FaceFusion:** instalação isolada via `SETUP_FACEFUSION.bat`, usando Python 3.11 e o provedor CPU. Depois, configure no aplicativo a pasta `%LOCALAPPDATA%\\FaceSwapLocal\\engines\\FaceFusion`. O FaceFusion abre em processo separado; suas dependências não são misturadas às do FaceSwapLocal.
- **VisoMaster:** instalação separada via `SETUP_VISOMASTER_NVIDIA.bat`. O projeto enviado documenta CUDA/NVIDIA e assets adicionais. A inicialização é bloqueada quando `nvidia-smi` não está disponível. Em computadores Intel UHD sem GPU NVIDIA, este motor não é compatível.

Consulte [THIRD_PARTY_ENGINES.md](THIRD_PARTY_ENGINES.md) para arquitetura, requisitos e licenças.

**Limite de escopo:** FaceFusion e VisoMaster ampliam recursos de manipulação facial (máscaras, expressão e restauração, conforme os modelos disponíveis), mas não realizam automaticamente substituição integral de identidade corporal nem transferência completa de movimento de um vídeo de referência. O modo de processamento integrado continua sendo troca facial; não deve ser confundido com geração de personagem/vídeo completo.
