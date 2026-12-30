# Checkout de e-book

Projeto para o [desafio Full Stack Júnior da Juntos Se Faz](https://www.juntosefaz.com.br/testevagajunior). A proposta é uma pequena loja virtual para o e-book fictício **Café em Casa**, com checkout Pix e acompanhamento do pedido.

## Estado atual

O fluxo disponível vai da apresentação do e-book à criação e consulta do pedido. A página inicial reúne o produto e o formulário de checkout. Depois de criar o pedido, é possível reabrir seu link e ver o estado **Aguardando pagamento**.

A próxima etapa é separar a vitrine do checkout e integrar o Pix de teste no sandbox da Juntos Se Faz, com registro do pagamento e atualização do estado do pedido.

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

1. Abra [o checkout local](http://127.0.0.1:8000/).
2. Preencha o nome e o e-mail com dados fictícios e clique em **Criar pedido**.
3. Na confirmação, confira o identificador, o produto e o estado **Aguardando pagamento**. Recarregue a página para consultar o pedido salvo.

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

O Codex auxiliou na configuração do projeto e na implementação da API, dos templates e dos testes iniciais. O fluxo foi testado no navegador até a consulta do pedido após recarregar a página. Os testes automatizados verificam criação e consulta de pedidos, preço definido pelo servidor, validação de dados e consulta de um pedido inexistente.
