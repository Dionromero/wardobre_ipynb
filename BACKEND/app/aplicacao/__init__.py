"""Camada de APLICAÇÃO: os casos de uso do sistema.

Cada caso de uso orquestra o domínio e as portas (clima, imagens, repositórios),
sem conhecer HTTP nem detalhes de infraestrutura. Recebe as dependências no construtor,
o que permite testá-lo com objetos falsos (ver tests/).
"""
