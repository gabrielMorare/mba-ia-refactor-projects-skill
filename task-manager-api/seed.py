"""Script para popular o banco com dados iniciais.

A senha dos usuários vem de SEED_USER_PASSWORD; sem ela, cada usuário recebe uma senha
aleatória que não é exibida.
"""
import secrets
import sys
from datetime import timedelta

from app import create_app
from config import ConfigError
from database import db
from models.category import Category
from models.task import Task
from models.user import User
from utils.helpers import utc_now

RANDOM_PASSWORD_BYTES = 16

USERS = [
    {'name': 'João Silva', 'email': 'joao@email.com', 'role': 'admin'},
    {'name': 'Maria Santos', 'email': 'maria@email.com', 'role': 'user'},
    {'name': 'Pedro Oliveira', 'email': 'pedro@email.com', 'role': 'manager'},
]

CATEGORIES = [
    {'name': 'Backend', 'description': 'Tarefas de backend', 'color': '#3498db'},
    {'name': 'Frontend', 'description': 'Tarefas de frontend', 'color': '#2ecc71'},
    {'name': 'DevOps', 'description': 'Tarefas de infraestrutura', 'color': '#e74c3c'},
    {'name': 'Bug', 'description': 'Correção de bugs', 'color': '#e67e22'},
]


def _tasks_data(users, categories, now):
    joao, maria, pedro = users
    backend, frontend, devops, bug = categories
    return [
        {'title': 'Implementar autenticação JWT', 'description': 'Adicionar autenticação real com JWT', 'status': 'pending', 'priority': 1, 'user_id': joao.id, 'category_id': backend.id, 'due_date': now - timedelta(days=3)},
        {'title': 'Criar tela de login', 'description': 'Tela de login responsiva', 'status': 'in_progress', 'priority': 2, 'user_id': maria.id, 'category_id': frontend.id, 'due_date': now + timedelta(days=5)},
        {'title': 'Configurar CI/CD', 'description': 'Pipeline com GitHub Actions', 'status': 'done', 'priority': 2, 'user_id': pedro.id, 'category_id': devops.id, 'tags': 'devops,ci,github'},
        {'title': 'Corrigir bug no filtro de busca', 'description': 'Filtro não funciona com caracteres especiais', 'status': 'pending', 'priority': 1, 'user_id': joao.id, 'category_id': bug.id, 'due_date': now - timedelta(days=1)},
        {'title': 'Adicionar paginação na API', 'description': 'Endpoints retornam todos os registros', 'status': 'pending', 'priority': 3, 'user_id': joao.id, 'category_id': backend.id, 'due_date': now + timedelta(days=10)},
        {'title': 'Escrever testes unitários', 'description': 'Cobertura mínima de 80%', 'status': 'pending', 'priority': 2, 'user_id': maria.id, 'category_id': backend.id},
        {'title': 'Documentar API com Swagger', 'description': 'Gerar documentação automática', 'status': 'cancelled', 'priority': 4, 'user_id': pedro.id, 'category_id': backend.id},
        {'title': 'Refatorar models', 'description': 'Melhorar organização dos models', 'status': 'in_progress', 'priority': 3, 'user_id': maria.id, 'category_id': backend.id, 'tags': 'refactor,tech-debt'},
        {'title': 'Configurar monitoramento', 'description': 'Prometheus + Grafana', 'status': 'pending', 'priority': 4, 'user_id': pedro.id, 'category_id': devops.id, 'due_date': now + timedelta(days=20)},
        {'title': 'Melhorar validações de input', 'description': 'Usar marshmallow ou pydantic', 'status': 'pending', 'priority': 3, 'user_id': joao.id, 'category_id': backend.id, 'tags': 'improvement,validation'},
    ]


def _seed_password(configured_password):
    return configured_password or secrets.token_urlsafe(RANDOM_PASSWORD_BYTES)


def seed_data(app):
    with app.app_context():
        Task.query.delete()
        User.query.delete()
        Category.query.delete()
        db.session.commit()

        configured_password = app.config['SEED_USER_PASSWORD']
        users = []
        for user_data in USERS:
            user = User(**user_data)
            user.set_password(_seed_password(configured_password))
            db.session.add(user)
            users.append(user)
        db.session.commit()

        categories = [Category(**category_data) for category_data in CATEGORIES]
        db.session.add_all(categories)
        db.session.commit()

        db.session.add_all(Task(**task_data) for task_data in _tasks_data(users, categories, utc_now()))
        db.session.commit()

        print("Seed concluído com sucesso!")
        print(f"  {User.query.count()} usuários")
        print(f"  {Category.query.count()} categorias")
        print(f"  {Task.query.count()} tasks")
        if configured_password:
            print("  Senha dos usuários: a definida em SEED_USER_PASSWORD")
        else:
            print("  Senha dos usuários: aleatória (defina SEED_USER_PASSWORD para poder fazer login)")
        db.session.remove()
        db.engine.dispose()


if __name__ == '__main__':
    try:
        seed_data(create_app())
    except ConfigError as error:
        sys.exit(f'Erro de configuração: {error}')
