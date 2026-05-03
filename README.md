# Telegram Linkwarden Bot

Este bot permite que você salve links no seu Linkwarden diretamente pelo Telegram.

## Pré-requisitos

1.  **Python 3.10+** instalado.
2.  **Token do Bot do Telegram**: Obtenha com o [@BotFather](https://t.me/BotFather).
3.  **URL da Instância do Linkwarden**: Ex: `https://cloud.linkwarden.app` ou sua URL self-hosted.
4.  **API Token do Linkwarden**: Gerado nas configurações do seu perfil no Linkwarden.

## Instalação

1.  Clone este repositório ou baixe os arquivos.
2.  Instale as dependências:
    ```bash
    pip install -r requirements.txt
    ```
3.  Configure as variáveis de ambiente:
    - Copie o arquivo `.env.example` para `.env`:
      ```bash
      cp .env.example .env
      ```
    - Edite o arquivo `.env` e insira seus tokens e URL.

## Como Usar

1.  Inicie o bot:
    ```bash
    python bot.py
    ```
2. No Telegram, inicie uma conversa com seu bot.
3. Envie qualquer link ou lista de links. O bot irá extraí-los automaticamente e salvá-los no Linkwarden.

## Rodando com Docker (Recomendado)

Se você preferir rodar via Docker, é ainda mais simples:

1.  Certifique-se de que o **Docker** e o **Docker Compose** estão instalados.
2.  Configure seu arquivo `.env` (conforme as instruções acima).
3.  Suba o container:
    ```bash
    docker-compose up -d
    ```

Isso irá construir a imagem e rodar o bot em segundo plano. Para ver os logs:
```bash
docker-compose logs -f
```

### Exemplo de mensagem:
> Confira esse site: https://google.com e também este outro https://github.com

O bot salvará ambos.
