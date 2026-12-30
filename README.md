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

Use Python 3.13 e execute os comandos na raiz do repositório.

```sh
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
JUNTOSEFAZ_MODE=mock python manage.py runserver
```

O Django usa o arquivo `db.sqlite3` na raiz do projeto. `migrate` cria o banco e aplica as migrations versionadas.

O comando do servidor seleciona explicitamente a simulação local. As variáveis opcionais estão em `.env.example` e podem ser exportadas no terminal antes de iniciar o servidor. `DJANGO_DEBUG` vale `1` por padrão. Com `DJANGO_DEBUG=0`, configure `DJANGO_SECRET_KEY` no ambiente.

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

Envie `X-CSRFToken` nos pedidos `POST`. A API retorna `awaiting_payment` até gerar o primeiro Pix. Cada Pix inclui `id`, `mode`, `status`, `amount_cents`, `currency` e `pix_code`.

## Testes

```sh
python manage.py test
```

## Uso de IA

O Codex auxiliou na configuração do projeto e na implementação da API, dos templates e dos testes. A capa do e-book foi criada com o ImageGen. O fluxo foi testado no navegador em tamanhos de desktop e celular. Os testes automatizados verificam os pedidos, a integração Pix e a persistência do estado do pagamento.
