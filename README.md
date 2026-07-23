# Gerenciador de Estacionamento (Multiempresas)

API em FastAPI para gerenciar estacionamentos. Cada usuário cria sua própria
empresa no cadastro, configura os preços por hora (por tipo de veículo) e a
quantidade de vagas, e gerencia a entrada e saída dos veículos. Banco de dados
no Supabase (PostgreSQL).

## Como rodar

1. Instale as dependências:

```bash
python -m pip install fastapi uvicorn supabase bcrypt pyjwt python-dotenv
```

2. Crie um arquivo `.env` na raiz com:

```
SUPABASE_URL=sua-url-do-supabase
SUPABASE_KEY=sua-chave-do-supabase
SECRET_KEY=uma-chave-secreta-qualquer
EXPIRATION_MINUTES=60
```

3. No **SQL Editor** do Supabase, rode o conteúdo do arquivo [`schema.supabase`](schema.supabase)
   para criar as tabelas.

4. Suba a API:

```bash
python -m uvicorn main:app --reload
```

5. Acesse a documentação interativa: http://127.0.0.1:8000/docs

## Autenticação

- `POST /cadastro` e `POST /login` são abertas.
- As demais rotas exigem o header `Authorization: Bearer <token>` (o token vem no login).

## Rotas

| Método | Rota | Descrição |
|--------|------|-----------|
| POST | `/cadastro` | Cria usuário + empresa (`email`, `senha`, `nome_empresa`) |
| POST | `/login` | Faz login e retorna o token |
| GET | `/empresa/config` | Mostra preços, vagas e ocupação |
| PUT | `/empresa/config` | Define preços por tipo e quantidade de vagas |
| POST | `/veiculos/entrada` | Registra entrada (valida se há vaga livre) |
| GET | `/veiculos/estacionados` | Lista veículos estacionados com valor parcial |
| GET | `/veiculos/{id}` | Detalhe de um veículo |
| POST | `/veiculos/{id}/saida` | Registra saída (`desconto`, `valor_pago`) |
| GET | `/veiculos/historico` | Histórico de veículos finalizados |
| GET | `/dashboard` | Resumo do dia (ocupação, receita, tráfego, últimas entradas) |

## Regras de cobrança

- Preço por hora é definido por tipo: moto, carro e caminhão.
- Fração de hora conta como hora cheia (ex.: 1h30 = 2 horas), sem desconto.
- Mínimo de 1 hora.
- Na saída, o `valor_pago` precisa bater com o valor cheio ou com o valor já
  com o desconto aplicado.

## Fluxo básico

1. `POST /cadastro` → cria a conta e a empresa.
2. `POST /login` → copia o `token`.
3. `PUT /empresa/config` → define preços e vagas.
4. `POST /veiculos/entrada` → registra a entrada.
5. `POST /veiculos/{id}/saida` → registra a saída e o pagamento.
