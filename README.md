<div align="center">

# 📊 Retail Analytics — Power BI as Code

**Projeto Power BI completo em formato PBIP (TMDL + PBIR), 100% versionável no Git e com dados sintéticos gerados no próprio Power Query.**

Abra o `.pbip`, clique em **Atualizar** e tenha um modelo estrela com 40 mil vendas, 33 medidas DAX, calculation group, field parameter, what-if e RLS dinâmica — sem nenhuma fonte externa.

![Power BI](https://img.shields.io/badge/Power%20BI-PBIP-F2C811?style=for-the-badge&logo=powerbi&logoColor=black)
![DAX](https://img.shields.io/badge/DAX-33%20medidas-0078D4?style=for-the-badge)
![TMDL](https://img.shields.io/badge/Model-TMDL-5C2D91?style=for-the-badge)
![PBIR](https://img.shields.io/badge/Report-PBIR-107C10?style=for-the-badge)
![Power Query](https://img.shields.io/badge/Power%20Query-M-217346?style=for-the-badge)
![License](https://img.shields.io/badge/license-MIT-lightgrey?style=for-the-badge)

</div>

---

## ✨ Destaques

| Recurso | O que demonstra |
|---|---|
| ⭐ **Star schema** | 2 fatos (`fVendas`, `fMetas`) com granularidades diferentes compartilhando dimensões conformadas |
| 🎲 **Dados sintéticos determinísticos** | Funções M (`fnRand`, `fnPreco`) geram 40.000 vendas reproduzíveis, com crescimento, curva de Pareto e descontos |
| 🧮 **33 medidas DAX** organizadas em pastas | Vendas, inteligência de tempo, metas, clientes, curva ABC, cenários e textos dinâmicos |
| ⏱️ **Calculation group** | `Atual · MTD · QTD · YTD · PY · YoY · YoY %` aplicável a qualquer medida, com format string dinâmica |
| 🔀 **Field parameter** | `Seletor Metrica` troca a métrica dos visuais |
| 🎚️ **What-if** | Simulador de desconto com elasticidade de volume e impacto em margem |
| 🔐 **RLS dinâmica** | `USERPRINCIPALNAME()` por gerente de loja + papel estático regional |
| 📈 **Análise de clientes** | Novos, recorrentes, churn 90 dias e taxa de retenção |
| 🅰️ **Curva ABC / Pareto** | Ranking, % acumulado e classe A/B/C dinâmicos ao filtro |
| 🧾 **Relatório PBIR** | 5 páginas geradas por script (`pbi-cli`) |

## 🗺️ Modelo de dados

```mermaid
erDiagram
    Calendario ||--o{ fVendas : Data
    Calendario ||--o{ fMetas  : Data
    dProduto   ||--o{ fVendas : ProdutoID
    dCliente   ||--o{ fVendas : ClienteID
    dLoja      ||--o{ fVendas : LojaID
    dLoja      ||--o{ fMetas  : LojaID

    fVendas {
        int VendaID
        date Data
        int ProdutoID
        int ClienteID
        int LojaID
        int Quantidade
        decimal Desconto
        decimal PrecoUnit
        string Canal
    }
    fMetas {
        int LojaID
        date Data
        decimal Meta
    }
    dProduto {
        int ProdutoID
        string Categoria
        string Subcategoria
        string Produto
        decimal CustoUnit
    }
    dLoja {
        int LojaID
        string Loja
        string Regiao
        string EmailGerente
    }
    dCliente {
        int ClienteID
        string Segmento
        string UF
    }
```

Tabelas auxiliares desconectadas: `Medidas` · `Inteligencia Tempo` (calculation group) · `Seletor Metrica` (field parameter) · `Cenario Desconto` e `Top N` (what-if).

## 📑 Páginas do relatório

| # | Página | Conteúdo |
|---|---|---|
| 1 | **Visão Executiva** | KPIs, receita x ano anterior, atingimento de meta por loja, matriz por categoria |
| 2 | **Clientes e Retenção** | Novos x recorrentes, churn 90d, retenção, receita por segmento e UF |
| 3 | **Produtos · Curva ABC** | Top N dinâmico e tabela Pareto com classe A/B/C |
| 4 | **Inteligência de Tempo** | Slicer do calculation group altera todas as medidas da página |
| 5 | **Simulador de Desconto** | What-if com elasticidade 1,5 e impacto na margem |

## 🧮 Catálogo de medidas

<details>
<summary><b>1. Vendas</b> — Receita, Receita Bruta, Desconto Concedido, Custo, Margem, Margem %, Quantidade, Pedidos, Ticket Medio</summary>

```dax
Receita =
SUMX(
    fVendas,
    fVendas[Quantidade] * fVendas[PrecoUnit] * (1 - fVendas[Desconto])
)
```
</details>

<details>
<summary><b>2. Tempo</b> — Receita YTD, PY, YoY %, 12M móvel, Média 3M</summary>

```dax
Receita Media 3M =
AVERAGEX(
    CALCULATETABLE(
        VALUES(Calendario[AnoMes]),
        DATESINPERIOD(Calendario[Data], MAX(Calendario[Data]), -3, MONTH)
    ),
    [Receita]
)
```
</details>

<details>
<summary><b>3. Metas</b> — Meta, % Atingimento, Gap Meta, Cor Atingimento (formatação condicional)</summary>

```dax
Cor Atingimento =
SWITCH(
    TRUE(),
    ISBLANK([% Atingimento]), BLANK(),
    [% Atingimento] >= 1, "#1B998B",
    [% Atingimento] >= 0.9, "#F4A259",
    "#E84855"
)
```
</details>

<details>
<summary><b>4. Clientes</b> — Ativos, Novos, Recorrentes, Perdidos 90d, Retenção 90d %</summary>

```dax
Novos Clientes =
VAR Inicio = MIN(Calendario[Data])
VAR Fim = MAX(Calendario[Data])
RETURN
    COUNTROWS(
        FILTER(
            VALUES(fVendas[ClienteID]),
            VAR PrimeiraCompra = CALCULATE(MIN(fVendas[Data]), ALL(Calendario))
            RETURN PrimeiraCompra >= Inicio && PrimeiraCompra <= Fim
        )
    )
```
</details>

<details>
<summary><b>5. Produto</b> — Rank, % Acumulado Pareto, Classe ABC, Receita Top N</summary>

```dax
% Acumulado Pareto =
VAR ReceitaAtual = [Receita]
RETURN
    IF(
        ISINSCOPE(dProduto[Produto]),
        DIVIDE(
            SUMX(
                FILTER(ALLSELECTED(dProduto[Produto]), [Receita] >= ReceitaAtual),
                [Receita]
            ),
            CALCULATE([Receita], ALLSELECTED(dProduto[Produto]))
        )
    )
```
</details>

<details>
<summary><b>6. Cenário</b> — Receita Simulada, Margem Simulada, Impacto Margem</summary>

```dax
Margem Simulada =
VAR d = [Valor Cenario Desconto]
RETURN
    SUMX(
        fVendas,
        fVendas[Quantidade] * (1 + 1.5 * d)
            * (fVendas[PrecoUnit] * (1 - d) - RELATED(dProduto[CustoUnit]))
    )
```
</details>

<details>
<summary><b>7. Textos</b> — títulos dinâmicos</summary>

```dax
Titulo Receita =
"Receita " & FORMAT([Receita], "R$ #,0")
    & " | YoY " & FORMAT([Receita YoY %], "+0.0%;-0.0%")
    & " | Margem " & FORMAT([Margem %], "0.0%")
```
</details>

## 🚀 Como usar

1. Instale o **Power BI Desktop** (versão recente, com PBIP habilitado).
2. Clone o repositório:
   ```bash
   git clone https://github.com/<seu-usuario>/powerbi-retail-analytics-pbip.git
   ```
3. Abra `Retail Analytics.pbip` e clique em **Página Inicial → Atualizar**.
4. Teste a RLS em **Modelagem → Exibir como → Gerente Loja** com `gerente01@example.com`.

## 📁 Estrutura

```
📦 powerbi-retail-analytics-pbip
 ┣ 📄 Retail Analytics.pbip
 ┣ 📂 Retail Analytics.SemanticModel
 ┃ ┗ 📂 definition
 ┃   ┣ 📄 model.tmdl · database.tmdl · relationships.tmdl · expressions.tmdl
 ┃   ┣ 📂 tables   → 11 tabelas (dados em M, medidas, calc group, parâmetros)
 ┃   ┗ 📂 roles    → RLS
 ┣ 📂 Retail Analytics.Report
 ┃ ┗ 📂 definition → páginas e visuais em PBIR (JSON)
 ┗ 📂 scripts      → geradores Python do modelo e do relatório
```

## 🛠️ Regenerar tudo por código

```bash
python scripts/gerar_modelo.py      # escreve o modelo TMDL
python scripts/gerar_relatorio.py   # cria páginas e visuais via pbi-cli
```

## 📜 Licença

MIT — dados 100% fictícios, livre para estudo e portfólio.
