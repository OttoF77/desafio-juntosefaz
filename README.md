# Checkout de e-book

Projeto para o [desafio Full Stack Júnior da Juntos Se Faz](https://www.juntosefaz.com.br/testevagajunior). A aplicação usa Django, templates do Django e SQLite.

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
