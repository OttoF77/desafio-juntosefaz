# Checkout de e-book

Projeto para o [desafio Full Stack Júnior da Juntos Se Faz](https://www.juntosefaz.com.br/testevagajunior). A proposta é uma pequena loja virtual para o e-book fictício **Café em Casa**, com checkout Pix e acompanhamento do pedido.

## Estado atual

O fluxo disponível vai da vitrine do e-book à criação e consulta do pedido. A página inicial apresenta o produto e leva ao checkout, que exibe o resumo da compra e o formulário. Depois de criar o pedido, é possível reabrir seu link e ver o estado **Aguardando pagamento**.

O módulo Django já gera um Pix de teste pelo comando `demo_pix`. A próxima etapa da integração é vincular o pagamento ao pedido e exibir o resultado no checkout.

## Arquitetura

A aplicação usa Python 3.13, Django 5.2, templates do Django, JavaScript com `fetch` e SQLite. O Django renderiza as páginas e oferece a API JSON usada pelo checkout. O servidor valida os dados e grava uma cópia do nome e do preço do produto no pedido para consulta posterior.

## Executar localmente

Com Python 3.13, execute na raiz do repositório:

```sh
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

O Django usa o arquivo `db.sqlite3` na raiz do projeto. `migrate` cria o banco e aplica as migrations versionadas.

O roteiro acima usa as configurações padrão de desenvolvimento. As variáveis opcionais estão em `.env.example` e podem ser exportadas no terminal antes de iniciar o servidor. `DJANGO_DEBUG` vale `1` por padrão. Com `DJANGO_DEBUG=0`, configure `DJANGO_SECRET_KEY` no ambiente.

## Demonstrar o fluxo atual

1. Abra a [vitrine local](http://127.0.0.1:8000/), confira o produto e clique em **Comprar e-book**.
2. Preencha o nome e o e-mail com dados fictícios e clique em **Criar pedido**.
3. Na confirmação, confira o identificador, o produto e o estado **Aguardando pagamento**. Recarregue a página para consultar o pedido salvo.

## Demonstrar a integração Pix

O Django usa `JUNTOSEFAZ_MODE=staging` por padrão. Para testar esse modo, exporte `JUNTOSEFAZ_TOKEN` no ambiente do Django com o token da sua conta de staging. [Acesso à conta de staging](https://www.juntosefaz.com.br/gateway/conta?tab=cadastro)

```sh
JUNTOSEFAZ_MODE=staging python manage.py demo_pix
```

O comando envia `POST /payments` usando o preço do e-book em reais, `BRL`, o método `pix` e a referência de um pedido fictício. Em caso de sucesso, a saída contém apenas `id`, `status`, `pix_code` e `mode`. O esperado em staging é `mode: staging` e `status: pending`. O código Pix do sandbox é de teste e impagável. [Documentação do sandbox](https://www.juntosefaz.com.br/gateway/docs)

Na validação desta entrega, o sandbox retornou HTTP `401` (`invalid_token`) sem credencial. Com um token fictício, o comando Django exibiu a mensagem de credencial recusada. O cenário de sucesso em staging depende de um token válido. Use a simulação local quando o token estiver indisponível ou o sandbox estiver fora do ar.

```sh
JUNTOSEFAZ_MODE=mock python manage.py demo_pix
```

Em `mock`, o Django gera localmente um ID fictício, o estado `pending` e um código impagável. O modo é selecionado explicitamente e fica identificado na saída. Falhas em `staging` encerram o comando com uma mensagem clara.

A demonstração local gerou a saída abaixo.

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
| `GET /api/orders/<uuid>/` | `200` com produto, valor em centavos, moeda e estado do pedido. `404` se o pedido não existir. |

O navegador envia o cabeçalho `X-CSRFToken` ao criar um pedido. A API representa **Aguardando pagamento** como `awaiting_payment`.

## Testes

```sh
python manage.py test
```

## Uso de IA

O Codex auxiliou na configuração do projeto e na implementação da API, dos templates e dos testes iniciais. A capa do e-book foi criada com o ImageGen. O fluxo foi testado no navegador em tamanhos de desktop e celular, até a consulta do pedido após recarregar a página. Os testes automatizados verificam criação e consulta de pedidos, preço definido pelo servidor, validação de dados e consulta de um pedido inexistente.
