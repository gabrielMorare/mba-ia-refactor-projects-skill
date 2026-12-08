# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`. Diferente dos outros projetos, este já possui alguma separação de camadas (`models/`, `routes/`, `services/`, `utils/`), mas ainda contém problemas arquiteturais e de qualidade.

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env   # defina SECRET_KEY (obrigatória) e, para o seed, SEED_USER_PASSWORD
python seed.py
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000` (host, porta e debug vêm de `HOST`, `PORT` e `FLASK_DEBUG`). Sem `SECRET_KEY` o boot falha com mensagem clara. O `seed.py` popula o banco SQLite (`instance/tasks.db`) com usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot**, caso contrário os endpoints vão retornar listas vazias. A senha dos usuários do seed é a de `SEED_USER_PASSWORD`; sem ela, é aleatória e não divulgada.

`DELETE /users/<id>` e a atribuição de role `admin`/`manager` em `POST /users` e `PUT /users/<id>` exigem `Authorization: Bearer <token>` de um admin; o token vem de `POST /login`.

Estrutura (MVC): `routes/` mapeia URL → `controllers/` (entrada e resposta HTTP) → `services/` (regras de negócio) → `models/` (entidades SQLAlchemy). `middlewares/` guarda autenticação e o tratamento central de erros, `config.py` lê o ambiente e `utils/` reúne constantes, validadores e erros de domínio.
