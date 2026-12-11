# FaceFusion no FaceSwapLocal

O FaceSwapLocal integra a instalação e inicialização do FaceFusion em ambiente virtual separado.

- Código oficial instalado em \`%LOCALAPPDATA%\FaceSwapLocal\engines\FaceFusion\`.
- Dependências isoladas em \`.venv\`.
- Inicialização configurada para ONNX Runtime CPU.
- Modelos baixados pelo próprio FaceFusion quando necessários.

A execução CPU é compatível, mas pode ser lenta no notebook Intel UHD. O desempenho depende da resolução, duração e modelos utilizados.

A integração não significa transferência integral de movimento de um vídeo de referência nem reconstrução garantida de corpo, cabelo, roupa ou cenário. Ela disponibiliza os recursos faciais e de processamento que a versão instalada do FaceFusion realmente oferecer.

FaceFusion usa licença OpenRAIL-AS. Consulte os termos atuais do projeto e de cada modelo baixado antes de redistribuir ou usar comercialmente.
