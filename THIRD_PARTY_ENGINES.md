# Motores complementares do FaceSwapLocal

O FaceSwapLocal mantém os motores de terceiros em instalações separadas. Isso evita misturar versões incompatíveis de NumPy, ONNX Runtime, PyTorch, CUDA e Qt no mesmo ambiente Python.

## FaceFusion (CPU)

O ZIP de referência enviado contém FaceFusion 3.9.2, com interface Gradio, processadores de troca facial, restauração de expressão, aprimoramento facial e de quadros, entre outros. O projeto oferece execução com o provedor ONNX Runtime CPU. Isso permite tentar executar o motor no notebook Intel UHD, mas o processamento pode ser lento.

1. Instale Python 3.11 x64 e Git for Windows.
2. Execute `SETUP_FACEFUSION.bat`.
3. No FaceSwapLocal, selecione a pasta `%LOCALAPPDATA%\FaceSwapLocal\engines\FaceFusion` em **Configurar FaceFusion**.
4. Clique em **Abrir FaceFusion**. Os modelos podem precisar ser baixados na primeira execução.

A instalação é isolada em um ambiente virtual próprio. O FaceFusion não é embutido no EXE principal.

## VisoMaster (NVIDIA/CUDA)

O ZIP de referência enviado documenta instalação Windows com NVIDIA, CUDA 11.8 ou 12.4, PyTorch e ONNX Runtime GPU. O README também requer baixar os assets de modelos indicados pelo projeto. O pacote enviado não oferece um perfil de instalação CPU suportado.

Este notebook foi informado como Intel UHD, sem GPU NVIDIA dedicada. Por isso, o botão de execução bloqueia a inicialização do VisoMaster e informa a incompatibilidade. O script `SETUP_VISOMASTER_NVIDIA.bat` também interrompe a instalação quando não encontra `nvidia-smi`. Não é correto prometer que o VisoMaster funcionará neste hardware.

## Limite funcional importante

FaceFusion e VisoMaster são motores de manipulação facial. Eles não implementam, por si só, a substituição integral de identidade corporal e transferência de movimento descritas nos prompts anteriores. Os recursos de restauração, máscara, expressão e aprimoramento podem melhorar o resultado facial, mas não equivalem a reconstruir todo o corpo/cabelo/roupa ou gerar um novo vídeo com movimento transferido.

## Licenças e modelos

- FaceFusion: licença OpenRAIL-AS. Consulte o arquivo LICENSE.md e os termos associados antes de redistribuir ou usar comercialmente.
- VisoMaster: código sob GNU GPL v3. Modificações e distribuição de uma obra derivada devem cumprir as obrigações GPL, incluindo disponibilização do código-fonte correspondente.
- Modelos e assets baixados podem ter licenças próprias, distintas das licenças do código. Verifique cada modelo antes de redistribuir.

Os motores são baixados dos repositórios oficiais pelos scripts e permanecem em pastas independentes. O FaceSwapLocal não redistribui seus pesos.
