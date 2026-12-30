# Checkout de e-book

Projeto para o [desafio Full Stack Júnior da Juntos Se Faz](https://www.juntosefaz.com.br/testevagajunior). A aplicação usa Django, templates do Django e SQLite.

O catálogo oferece um e-book de exemplo. A página de checkout inicia pedidos pela API JSON usando `fetch`. Cada pedido salva uma cópia do nome e do preço do produto no SQLite para consulta posterior.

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

As variáveis de configuração estão em `.env.example`. `DJANGO_DEBUG` vale `1` por padrão para desenvolvimento local. Se for `0`, forneça uma `DJANGO_SECRET_KEY` no ambiente.

Abra [o checkout local](http://127.0.0.1:8000/) e crie um pedido com dados fictícios. A página de confirmação pode ser recarregada pelo mesmo endereço.

## API

| Requisição | Resposta |
| --- | --- |
| `GET /api/products/` | `200` com `products` e os dados do catálogo. |
| `POST /api/orders/` | `201` com o pedido e `Location` para consulta. Campos obrigatórios `product_id`, `buyer_name` e `buyer_email`. |
| `GET /api/orders/<uuid>/` | `200` com produto, valor em centavos, moeda e estado do pedido. `404` se o pedido não existir. |

O navegador envia o cabeçalho `X-CSRFToken` ao criar um pedido. O estado atual do pedido recém-criado é `awaiting_payment`.

## Testes

```sh
python manage.py test
```

## Uso de IA

O Codex auxiliou na configuração do projeto e na implementação da API, dos templates e dos testes iniciais. Os testes cobrem criação e consulta do pedido, preço definido pelo servidor e validação dos dados. A revisão do candidato é uma etapa da entrega.
