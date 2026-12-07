"""Camada de DOMÍNIO: as regras de negócio do Wardrobe IA, em Python puro.

Nada aqui importa Flask, scikit-learn, requests ou arquivos: o domínio não sabe
como os dados chegam (HTTP) nem onde ficam guardados (CSV, joblib). Quem precisa
de algo externo declara uma "porta" (Protocol) e a infraestrutura a implementa.

Subdomínios:
  vestuario/     catálogo de peças, cenário (temperatura + gênero + estilo) e look
  recomendacao/  portas do estilista (modelo de IA), do clima e das imagens
  feedback/      votos 👍/👎 dos usuários e as preferências que eles geram
  guarda_roupa/  peças cadastradas pelo usuário
"""
