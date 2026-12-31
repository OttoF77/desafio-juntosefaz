# Checkout de e-book

Projeto para o [desafio Full Stack Júnior da Juntos Se Faz](https://www.juntosefaz.com.br/testevagajunior). A proposta é uma pequena loja virtual para o e-book fictício **Café em Casa**, com checkout Pix e acompanhamento do pedido.

## Estado atual

O fluxo disponível vai da vitrine do e-book à criação e consulta do pedido. A página inicial apresenta o produto e leva ao checkout, que exibe o resumo da compra e o formulário. Depois de criar o pedido, é possível reabrir seu link e ver o estado **Aguardando pagamento**.

A página do pedido gera e exibe o Pix simulado. O estado fica gravado no SQLite e pode ser consultado pelo botão **Atualizar status** ou ao reabrir o link do pedido.

## Gateway escolhida e simulação local

A gateway escolhida foi a Juntos Se Faz. Durante a tentativa de ativar o token de staging, a plataforma solicitou o pagamento de uma taxa. Optamos por seguir com a simulação local prevista no enunciado e o custo efetivo com a gateway foi de **R$ 0,00**. A validação autenticada em staging ficou pendente. [Enunciado do desafio](https://www.juntosefaz.com.br/testevagajunior) · [Documentação do sandbox](https://www.juntosefaz.com.br/gateway/docs)

A demonstração usa `JUNTOSEFAZ_MODE=mock`. Nesse modo, o Django gera localmente um identificador fictício e um código Pix impagável, usando o valor salvo no pedido. O pagamento começa em `pending` e fica identificado na API pelo campo `mode` com valor `mock`. A criação e as mudanças de estado acontecem no SQLite, sem chamar a gateway. O comando `demo_payment_status` simula aprovação, recusa e cancelamento.

O cliente de staging segue o contrato do sandbox e foi verificado com respostas HTTP simuladas nos testes. A chamada ao sandbox sem credencial retornou `401`.

## Arquitetura

A aplicação usa Python 3.13, Django 5.2, templates do Django, JavaScript com `fetch` e SQLite. O Django renderiza as páginas e oferece a API JSON usada pelo checkout. O servidor valida os dados e grava uma cópia do nome e do preço do produto no pedido para consulta posterior.

## Executar localmente

Use Git e Python 3.13 com `venv` e `pip`. O SQLite é acessado pelo Python e o Django cria o arquivo do banco no projeto. Os comandos abaixo usam um shell POSIX. A instalação das dependências usa as versões fixadas em `requirements.txt`.

```sh
git clone https://github.com/OttoF77/desafio-juntosefaz.git
cd desafio-juntosefaz
python3.13 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
set -a
. ./.env
set +a
python manage.py migrate
python manage.py runserver
```

`migrate` cria `db.sqlite3` na raiz e aplica as migrations de pedidos e pagamentos. O comando `. ./.env` carrega as variáveis na sessão do terminal. O Django lê essas variáveis do ambiente. A demonstração fica disponível em [http://127.0.0.1:8000/](http://127.0.0.1:8000/).

| Variável | Configuração |
| --- | --- |
| `DJANGO_DEBUG` | `1` para desenvolvimento. Com `0`, forneça `DJANGO_SECRET_KEY`. |
| `DJANGO_SECRET_KEY` | Chave do Django. O exemplo deixa o valor vazio para a demonstração com debug. |
| `JUNTOSEFAZ_MODE` | `mock` no `.env.example` para selecionar a simulação local. O fallback do código é `staging` quando a variável está ausente. |
| `JUNTOSEFAZ_TOKEN` | Token usado somente em `staging`. Deixe o valor vazio para executar a demonstração em `mock`. |

O arquivo `.env` fica fora do controle de versão. Em um novo terminal, ative `.venv` para executar os comandos do Django.

## Demonstrar o fluxo de pagamento

1. Abra a [vitrine local](http://127.0.0.1:8000/), confira o produto e clique em **Comprar e-book**.
2. Preencha o nome e o e-mail com dados fictícios e clique em **Criar pedido**.
3. Na confirmação, clique em **Gerar Pix de teste**. A página mostra o estado **Pix pendente**, identifica a **Simulação local** e exibe o código impagável.
4. Copie o identificador do pedido e execute uma das ações de demonstração indicadas abaixo.
5. Clique em **Atualizar status** para ver o resultado. Reabra o link do pedido para conferir o estado gravado.

## Simular a aprovação, a recusa ou o cancelamento

Substitua `UUID_DO_PEDIDO` pelo identificador exibido na página do pedido. Use `approve`, `decline` ou `cancel` como último argumento.

```sh
python manage.py demo_payment_status UUID_DO_PEDIDO approve
```

Um Pix recusado ou cancelado permite gerar outro pelo botão **Gerar Pix de teste**. Um Pix aprovado permanece como resultado do pedido.

## Demonstrar a geração de um Pix simulado

```sh
JUNTOSEFAZ_MODE=mock python manage.py demo_pix
```

A demonstração isolada gerou a saída abaixo.

```json
{
  "id": "mock_099ab3899bfc4c818e66ffa27174d8ee",
  "status": "pending",
  "pix_code": "SIMULATED_PIX_NOT_PAYABLE_mock_099ab3899bfc4c818e66ffa27174d8ee",
  "mode": "mock"
}
```

## API

| Requisição | Resposta |
| --- | --- |
| `GET /api/products/` | `200` com `products` e os dados do catálogo. |
| `POST /api/orders/` | `201` com o pedido e `Location` para consulta. Campos obrigatórios `product_id`, `buyer_name` e `buyer_email`. `400` se os dados forem inválidos. |
| `GET /api/orders/<uuid>/` | `200` com produto, valor em centavos, moeda, estado do pedido e `payment` com o Pix mais recente, ou `null`. `404` se o pedido não existir. |
| `POST /api/orders/<uuid>/payments/` | `201` com o novo Pix, ou `200` com o Pix pendente ou aprovado já salvo. `404` se o pedido não existir. Erros da gateway retornam `502`, `503` ou `504`, com `error` e `code`. |

Execute os exemplos na ordem abaixo, em outro terminal, com o servidor local em `mock` e `.venv` ativo. Os valores de `id`, `page_url` e `pix_code` são gerados pelo servidor e variam entre execuções.

### Consultar o catálogo

```sh
api_base=http://127.0.0.1:8000
curl -fsS "$api_base/api/products/"
```

A rota retorna HTTP `200`.

```json
{
  "products": [
    {
      "id": "cafe-em-casa",
      "name": "Café em Casa",
      "description": "Um guia digital para preparar um bom café com o que você já tem na cozinha.",
      "format": "PDF",
      "cover": "checkout/cafe-em-casa.jpg",
      "amount_cents": 2900,
      "currency": "BRL"
    }
  ]
}
```

### Criar um pedido

A primeira requisição guarda o cookie CSRF do checkout. Envie o mesmo cookie e seu valor no cabeçalho `X-CSRFToken` em ambos os `POST`. O servidor calcula o preço pelo catálogo.

```sh
checkout_cookies=$(mktemp)
curl -fsS -c "$checkout_cookies" "$api_base/checkout/" >/dev/null
csrf_token=$(awk '$6 == "csrftoken" { print $7 }' "$checkout_cookies")
order_json=$(curl -fsS -b "$checkout_cookies" \
  -H "X-CSRFToken: $csrf_token" -H 'Content-Type: application/json' \
  --data '{"product_id":"cafe-em-casa","buyer_name":"Ana Teste","buyer_email":"ana@example.com"}' \
  "$api_base/api/orders/")
printf '%s\n' "$order_json"
order_id=$(printf '%s' "$order_json" | python -c 'import json, sys; print(json.load(sys.stdin)["id"])')
```

A resposta HTTP `201` inclui o cabeçalho `Location`, cujo valor é `/api/orders/<uuid>/`, e o pedido começa em `awaiting_payment`.

```json
{
  "id": "9a1f95f8-0a6d-4c28-a44a-16b931afa90e",
  "product": {"id": "cafe-em-casa", "name": "Café em Casa"},
  "amount_cents": 2900,
  "currency": "BRL",
  "status": "awaiting_payment",
  "payment": null,
  "page_url": "/pedidos/9a1f95f8-0a6d-4c28-a44a-16b931afa90e/"
}
```

### Gerar o Pix do pedido

Use o identificador calculado no exemplo anterior. O `POST` usa o valor salvo no pedido e dispensa corpo JSON.

```sh
curl -fsS -b "$checkout_cookies" -H "X-CSRFToken: $csrf_token" \
  -X POST "$api_base/api/orders/$order_id/payments/"
```

A primeira chamada retorna HTTP `201`. Repetir a chamada enquanto o Pix está pendente retorna HTTP `200` com o mesmo pagamento.

```json
{
  "id": 1,
  "mode": "mock",
  "status": "pending",
  "amount_cents": 2900,
  "currency": "BRL",
  "pix_code": "SIMULATED_PIX_NOT_PAYABLE_mock_099ab3899bfc4c818e66ffa27174d8ee"
}
```

### Consultar o pedido após a aprovação simulada

```sh
python manage.py demo_payment_status "$order_id" approve
curl -fsS "$api_base/api/orders/$order_id/"
rm "$checkout_cookies"
```

O HTTP `200` traz a situação persistida no pedido e no pagamento mais recente. Abra `page_url` no navegador para ver o mesmo estado.

```json
{
  "id": "9a1f95f8-0a6d-4c28-a44a-16b931afa90e",
  "product": {"id": "cafe-em-casa", "name": "Café em Casa"},
  "amount_cents": 2900,
  "currency": "BRL",
  "status": "approved",
  "payment": {
    "id": 1,
    "mode": "mock",
    "status": "approved",
    "amount_cents": 2900,
    "currency": "BRL",
    "pix_code": "SIMULATED_PIX_NOT_PAYABLE_mock_099ab3899bfc4c818e66ffa27174d8ee"
  },
  "page_url": "/pedidos/9a1f95f8-0a6d-4c28-a44a-16b931afa90e/"
}
```

### Erros esperados

Um nome vazio ou e-mail inválido produz HTTP `400` com os erros em `fields`. Um UUID válido que não existe no banco produz HTTP `404` com `{"error":"Pedido não encontrado."}`. Uma falha da gateway pode produzir HTTP `502`, `503` ou `504`. Se a primeira tentativa der timeout, a API responde com HTTP `504` e preserva o pedido em `awaiting_payment`.

```json
{
  "error": "O sandbox do Pix de teste demorou a responder. Tente novamente.",
  "code": "timeout"
}
```

## Revisão e testes

```sh
python manage.py test
```

O comando abaixo executa a validação de entrada e os testes da API Pix. A suíte simula as respostas na fronteira HTTP da integração para verificar o valor salvo no pedido, o estado consultado no SQLite e o comportamento em caso de timeout, resposta inválida e indisponibilidade. Os testes dispensam credencial ou chamada externa.

```sh
python manage.py test \
  checkout.tests.OrderTests.test_invalid_checkout_creates_no_order \
  checkout.test_payments
```

### Verificação em clone limpo

A verificação partiu do commit da aplicação `cabbd3f` clonado do GitHub e usou este README, o `.env.example`, Python 3.13.9 e um SQLite novo.

- Instalação pelo `requirements.txt`, migrations e execução dos 17 testes Django.
- Execução dos quatro exemplos da API com CSRF ativo.
- Jornada da vitrine até a aprovação simulada no Chromium em desktop (1440 × 900) e celular (390 × 844), com consulta do mesmo pedido após reiniciar o servidor.
- Validação de e-mail inválido no navegador, erro HTTP `400` de nome em branco, pedido inexistente com HTTP `404` e timeout simulado com HTTP `504`. Após o timeout, a página exibiu a mensagem de erro e o pedido continuou aguardando pagamento.

### Acessibilidade da jornada de compra

- Percurso conferido com `Tab`, `Shift+Tab` e `Enter` no Chromium em desktop e celular. O foco permanece visível durante o envio e a consulta, e passa para **Atualizar status** quando o botão de gerar Pix sai da tela.
- As mensagens de validação local e do Django ficam associadas aos campos por `aria-describedby`. O primeiro campo inválido recebe o foco. Na tela do Pix, a região de status anuncia carregamento, resultado e falha. A associação dos erros e a região de status foram verificadas na árvore de acessibilidade do Chromium.
- Entre as amostras de contraste verificadas, o menor valor foi **6,58:1** para textos e botões e **4,41:1** para bordas e foco. [Contraste de texto](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) · [Contraste de controles](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html)

## Uso de IA

O Codex auxiliou na configuração do projeto, na implementação da API e da interface, na criação dos testes e na documentação. A capa do e-book foi criada com o ImageGen. A revisão conferiu o diff e cruzou os exemplos com as rotas, a validação de formulário, o cálculo do preço no servidor e as transições persistidas do Pix. A suíte Django verifica esses cenários com respostas simuladas da gateway.
