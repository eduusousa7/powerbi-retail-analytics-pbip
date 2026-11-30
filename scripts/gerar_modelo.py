import json, os, uuid, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
NAME = "Retail Analytics"
SM = ROOT / f"{NAME}.SemanticModel"
DEF = SM / "definition"
T = "\t"


def w(path, text):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.replace("    ", "\t") if path.suffix == ".tmdl" else text, encoding="utf-8")


def ind(text, n):
    return "\n".join(("\t" * n + l) if l.strip() else "" for l in text.strip("\n").split("\n"))


# ---------------------------------------------------------------- M sources
M = {}
M["Calendario"] = """
let
    Inicio = #date(2023, 1, 1),
    Fim = #date(2025, 12, 31),
    Lista = List.Dates(Inicio, Duration.Days(Fim - Inicio) + 1, #duration(1, 0, 0, 0)),
    Base = Table.FromList(Lista, Splitter.SplitByNothing(), {"Data"}),
    Tipo = Table.TransformColumnTypes(Base, {{"Data", type date}}),
    Ano = Table.AddColumn(Tipo, "Ano", each Date.Year([Data]), Int64.Type),
    MesNum = Table.AddColumn(Ano, "MesNum", each Date.Month([Data]), Int64.Type),
    Mes = Table.AddColumn(MesNum, "Mes", each Text.Proper(Date.ToText([Data], [Format = "MMM", Culture = "pt-BR"])), type text),
    AnoMes = Table.AddColumn(Mes, "AnoMes", each Date.Year([Data]) * 100 + Date.Month([Data]), Int64.Type),
    MesAno = Table.AddColumn(AnoMes, "MesAno", each Text.Proper(Date.ToText([Data], [Format = "MMM/yy", Culture = "pt-BR"])), type text),
    Trimestre = Table.AddColumn(MesAno, "Trimestre", each "T" & Text.From(Date.QuarterOfYear([Data])), type text),
    DiaSemanaNum = Table.AddColumn(Trimestre, "DiaSemanaNum", each Date.DayOfWeek([Data], Day.Monday) + 1, Int64.Type),
    DiaSemana = Table.AddColumn(DiaSemanaNum, "DiaSemana", each Text.Proper(Date.ToText([Data], [Format = "ddd", Culture = "pt-BR"])), type text)
in
    DiaSemana
"""

M["dProduto"] = """
let
    Categorias = {"Eletrônicos", "Casa", "Esporte", "Moda", "Mercado"},
    Subcategorias = {
        {"Smartphones", "Notebooks", "Áudio"},
        {"Cozinha", "Decoração", "Cama e Banho"},
        {"Fitness", "Ciclismo", "Camping"},
        {"Calçados", "Vestuário", "Acessórios"},
        {"Bebidas", "Snacks", "Limpeza"}
    },
    Base = Table.FromList({1..60}, Splitter.SplitByNothing(), {"ProdutoID"}),
    Tipo = Table.TransformColumnTypes(Base, {{"ProdutoID", Int64.Type}}),
    CatIdx = Table.AddColumn(Tipo, "CatIdx", each Number.Mod([ProdutoID] - 1, 5), Int64.Type),
    Categoria = Table.AddColumn(CatIdx, "Categoria", each Categorias{[CatIdx]}, type text),
    Subcategoria = Table.AddColumn(Categoria, "Subcategoria", each Subcategorias{[CatIdx]}{Number.Mod(Number.IntegerDivide([ProdutoID] - 1, 5), 3)}, type text),
    Produto = Table.AddColumn(Subcategoria, "Produto", each "P" & Text.PadStart(Text.From([ProdutoID]), 3, "0") & " " & [Subcategoria], type text),
    Preco = Table.AddColumn(Produto, "PrecoUnit", each fnPreco([ProdutoID]), type number),
    Custo = Table.AddColumn(Preco, "CustoUnit", each Number.Round([PrecoUnit] * (0.45 + 0.3 * fnRand([ProdutoID], 12)), 2), type number),
    Resultado = Table.RemoveColumns(Custo, {"CatIdx"})
in
    Resultado
"""

M["dCliente"] = """
let
    UFs = {"SP", "RJ", "MG", "PR", "SC", "RS", "GO", "MT", "BA", "PE"},
    Base = Table.FromList({1..400}, Splitter.SplitByNothing(), {"ClienteID"}),
    Tipo = Table.TransformColumnTypes(Base, {{"ClienteID", Int64.Type}}),
    Nome = Table.AddColumn(Tipo, "Cliente", each "Cliente " & Text.PadStart(Text.From([ClienteID]), 4, "0"), type text),
    Segmento = Table.AddColumn(Nome, "Segmento", each
        let r = fnRand([ClienteID], 31) in
        if r < 0.6 then "Varejo" else if r < 0.9 then "Atacado" else "Corporativo", type text),
    UF = Table.AddColumn(Segmento, "UF", each UFs{Number.RoundDown(10 * Number.Power(fnRand([ClienteID], 32), 1.3))}, type text)
in
    UF
"""

LOJAS = [
    (1, "Loja 01 - Paulista", "São Paulo", "SP", "Sudeste"),
    (2, "Loja 02 - Pinheiros", "São Paulo", "SP", "Sudeste"),
    (3, "Loja 03 - Barra", "Rio de Janeiro", "RJ", "Sudeste"),
    (4, "Loja 04 - Savassi", "Belo Horizonte", "MG", "Sudeste"),
    (5, "Loja 05 - Batel", "Curitiba", "PR", "Sul"),
    (6, "Loja 06 - Moinhos", "Porto Alegre", "RS", "Sul"),
    (7, "Loja 07 - Centro", "Florianópolis", "SC", "Sul"),
    (8, "Loja 08 - Setor Bueno", "Goiânia", "GO", "Centro-Oeste"),
    (9, "Loja 09 - Goiabeiras", "Cuiabá", "MT", "Centro-Oeste"),
    (10, "Loja 10 - Asa Sul", "Brasília", "DF", "Centro-Oeste"),
    (11, "Loja 11 - Pituba", "Salvador", "BA", "Nordeste"),
    (12, "Loja 12 - Boa Viagem", "Recife", "PE", "Nordeste"),
]
rows = ",\n        ".join(
    f'{{{i}, "{n}", "{c}", "{u}", "{r}", "gerente{i:02d}@example.com"}}' for i, n, c, u, r in LOJAS
)
M["dLoja"] = f"""
let
    Fonte = #table(
        type table [LojaID = Int64.Type, Loja = text, Cidade = text, UF = text, Regiao = text, EmailGerente = text],
        {{
        {rows}
        }}
    )
in
    Fonte
"""

M["fVendas"] = """
let
    N = 40000,
    Base = Table.FromList({1..N}, Splitter.SplitByNothing(), {"VendaID"}),
    Tipo = Table.TransformColumnTypes(Base, {{"VendaID", Int64.Type}}),
    Data = Table.AddColumn(Tipo, "Data", each Date.AddDays(#date(2023, 1, 1), Number.RoundDown(1095 * Number.Power(fnRand([VendaID], 1), 0.75))), type date),
    Produto = Table.AddColumn(Data, "ProdutoID", each 1 + Number.RoundDown(60 * Number.Power(fnRand([VendaID], 2), 2)), Int64.Type),
    Cliente = Table.AddColumn(Produto, "ClienteID", each 1 + Number.RoundDown(400 * Number.Power(fnRand([VendaID], 3), 1.6)), Int64.Type),
    Loja = Table.AddColumn(Cliente, "LojaID", each 1 + Number.RoundDown(12 * fnRand([VendaID], 4)), Int64.Type),
    Quantidade = Table.AddColumn(Loja, "Quantidade", each 1 + Number.RoundDown(5 * Number.Power(fnRand([VendaID], 5), 2)), Int64.Type),
    Desconto = Table.AddColumn(Quantidade, "Desconto", each if fnRand([VendaID], 6) > 0.75 then Number.Round(0.05 + 0.15 * fnRand([VendaID], 7), 2) else 0, type number),
    Preco = Table.AddColumn(Desconto, "PrecoUnit", each fnPreco([ProdutoID]), type number),
    Canal = Table.AddColumn(Preco, "Canal", each if fnRand([VendaID], 8) > 0.65 then "Online" else "Loja Física", type text)
in
    Canal
"""

M["fMetas"] = """
let
    Meses = List.Transform({0..35}, each Date.AddMonths(#date(2023, 1, 1), _)),
    Linhas = List.Combine(
        List.Transform({1..12}, (l) =>
            List.Transform(Meses, (m) => [
                LojaID = l,
                Data = m,
                Meta = Number.Round(25000 * (1 + 0.35 * (Date.Year(m) - 2023)) * (0.85 + 0.3 * fnRand(l * 100 + Date.Month(m), 21)), -2)
            ])
        )
    ),
    Tabela = Table.FromRecords(Linhas, type table [LojaID = Int64.Type, Data = date, Meta = number])
in
    Tabela
"""


def col(name, dtype, fmt=None, hidden=False, sort=None, summ="none", src=None, extra=""):
    q = f"'{name}'" if (" " in name or "%" in name) else name
    lines = [f"column {q}", f"\tdataType: {dtype}"]
    if fmt:
        lines.append(f"\tformatString: {fmt}")
    if hidden:
        lines.append("\tisHidden")
    lines.append(f"\tsummarizeBy: {summ}")
    lines.append(f"\tsourceColumn: {src or name}")
    if sort:
        lines.append(f"\tsortByColumn: {sort}")
    if extra:
        lines.append(extra)
    return ind("\n".join(lines), 1)


def mtable(name, cols, m, extra=""):
    body = f"table {name}\n" + (extra + "\n" if extra else "") + "\n" + "\n\n".join(cols)
    body += f"\n\n\tpartition {name} = m\n\t\tmode: import\n\t\tsource =\n{ind(m, 4)}\n"
    w(DEF / "tables" / f"{name}.tmdl", body)


DT = "dd/mm/yyyy"
mtable("Calendario", [
    col("Data", "dateTime", DT, extra="\t\tisKey"),
    col("Ano", "int64", "0"),
    col("MesNum", "int64", "0", hidden=True),
    col("Mes", "string", sort="MesNum"),
    col("AnoMes", "int64", "0", hidden=True),
    col("MesAno", "string", sort="AnoMes"),
    col("Trimestre", "string"),
    col("DiaSemanaNum", "int64", "0", hidden=True),
    col("DiaSemana", "string", sort="DiaSemanaNum"),
    ind("hierarchy 'Ano > Trimestre > Mês'\n\tlevel Ano\n\t\tcolumn: Ano\n\tlevel Trimestre\n\t\tcolumn: Trimestre\n\tlevel Mes\n\t\tcolumn: Mes", 1),
], M["Calendario"], extra="\tdataCategory: Time")

mtable("dProduto", [
    col("ProdutoID", "int64", "0", hidden=True),
    col("Categoria", "string"), col("Subcategoria", "string"), col("Produto", "string"),
    col("PrecoUnit", "double", "R$ #,0.00"), col("CustoUnit", "double", "R$ #,0.00"),
    ind("hierarchy 'Categoria > Produto'\n\tlevel Categoria\n\t\tcolumn: Categoria\n\tlevel Subcategoria\n\t\tcolumn: Subcategoria\n\tlevel Produto\n\t\tcolumn: Produto", 1),
], M["dProduto"])

mtable("dCliente", [
    col("ClienteID", "int64", "0", hidden=True),
    col("Cliente", "string"), col("Segmento", "string"), col("UF", "string"),
], M["dCliente"])

mtable("dLoja", [
    col("LojaID", "int64", "0", hidden=True),
    col("Loja", "string"), col("Cidade", "string"), col("UF", "string"),
    col("Regiao", "string"), col("EmailGerente", "string", hidden=True),
], M["dLoja"])

mtable("fVendas", [
    col("VendaID", "int64", "0", hidden=True),
    col("Data", "dateTime", DT, hidden=True),
    col("ProdutoID", "int64", "0", hidden=True),
    col("ClienteID", "int64", "0", hidden=True),
    col("LojaID", "int64", "0", hidden=True),
    col("Quantidade", "int64", "0", hidden=True),
    col("Desconto", "double", "0%", hidden=True),
    col("PrecoUnit", "double", "R$ #,0.00", hidden=True),
    col("Canal", "string"),
], M["fVendas"])

mtable("fMetas", [
    col("LojaID", "int64", "0", hidden=True),
    col("Data", "dateTime", DT, hidden=True),
    col("Meta", "double", "R$ #,0", hidden=True),
], M["fMetas"])

# ---------------------------------------------------------------- measures
R = "R$ #,0"
P = "0.0%"
MEASURES = [
    # (pasta, nome, formato, expressão, regra)
    ("1. Vendas", "Receita", R, "SUMX(\n    fVendas,\n    fVendas[Quantidade] * fVendas[PrecoUnit] * (1 - fVendas[Desconto])\n)", "receita líquida de desconto"),
    ("1. Vendas", "Receita Bruta", R, "SUMX(\n    fVendas,\n    fVendas[Quantidade] * fVendas[PrecoUnit]\n)", "preço de tabela x quantidade"),
    ("1. Vendas", "Desconto Concedido", R, "[Receita Bruta] - [Receita]", "valor abatido nas vendas"),
    ("1. Vendas", "Custo", R, "SUMX(\n    fVendas,\n    fVendas[Quantidade] * RELATED(dProduto[CustoUnit])\n)", "custo unitário do cadastro de produto"),
    ("1. Vendas", "Margem", R, "[Receita] - [Custo]", "margem bruta"),
    ("1. Vendas", "Margem %", P, "DIVIDE([Margem], [Receita])", "margem sobre receita líquida"),
    ("1. Vendas", "Quantidade", "#,0", "SUM(fVendas[Quantidade])", "unidades vendidas"),
    ("1. Vendas", "Pedidos", "#,0", "COUNTROWS(fVendas)", "1 linha = 1 pedido"),
    ("1. Vendas", "Ticket Medio", "R$ #,0.00", "DIVIDE([Receita], [Pedidos])", "receita por pedido"),
    ("2. Tempo", "Receita YTD", R, "TOTALYTD([Receita], Calendario[Data])", "acumulado no ano"),
    ("2. Tempo", "Receita PY", R, "CALCULATE(\n    [Receita],\n    SAMEPERIODLASTYEAR(Calendario[Data])\n)", "mesmo período do ano anterior"),
    ("2. Tempo", "Receita YoY %", "+0.0%;-0.0%;0.0%", "DIVIDE([Receita] - [Receita PY], [Receita PY])", "variação contra o ano anterior"),
    ("2. Tempo", "Receita 12M", R, "CALCULATE(\n    [Receita],\n    DATESINPERIOD(Calendario[Data], MAX(Calendario[Data]), -12, MONTH)\n)", "janela móvel de 12 meses"),
    ("2. Tempo", "Receita Media 3M", R, "AVERAGEX(\n    CALCULATETABLE(\n        VALUES(Calendario[AnoMes]),\n        DATESINPERIOD(Calendario[Data], MAX(Calendario[Data]), -3, MONTH)\n    ),\n    [Receita]\n)", "média mensal móvel de 3 meses"),
    ("3. Metas", "Meta", R, "SUM(fMetas[Meta])", "meta mensal por loja"),
    ("3. Metas", "% Atingimento", P, "DIVIDE([Receita], [Meta])", "receita sobre meta"),
    ("3. Metas", "Gap Meta", R, "[Receita] - [Meta]", "positivo = acima da meta"),
    ("3. Metas", "Cor Atingimento", None, "SWITCH(\n    TRUE(),\n    ISBLANK([% Atingimento]), BLANK(),\n    [% Atingimento] >= 1, \"#1B998B\",\n    [% Atingimento] >= 0.9, \"#F4A259\",\n    \"#E84855\"\n)", "verde >= 100%, laranja >= 90%, vermelho abaixo"),
    ("4. Clientes", "Clientes Ativos", "#,0", "DISTINCTCOUNT(fVendas[ClienteID])", "clientes com compra no período"),
    ("4. Clientes", "Novos Clientes", "#,0", "VAR Inicio = MIN(Calendario[Data])\nVAR Fim = MAX(Calendario[Data])\nRETURN\n    COUNTROWS(\n        FILTER(\n            VALUES(fVendas[ClienteID]),\n            VAR PrimeiraCompra = CALCULATE(MIN(fVendas[Data]), ALL(Calendario))\n            RETURN PrimeiraCompra >= Inicio && PrimeiraCompra <= Fim\n        )\n    )", "primeira compra da história dentro do período"),
    ("4. Clientes", "Clientes Recorrentes", "#,0", "[Clientes Ativos] - [Novos Clientes]", "ativos que já compravam antes"),
    ("4. Clientes", "Clientes Perdidos 90d", "#,0", "VAR Anteriores =\n    CALCULATETABLE(\n        VALUES(fVendas[ClienteID]),\n        DATESINPERIOD(Calendario[Data], MIN(Calendario[Data]) - 1, -90, DAY)\n    )\nRETURN\n    COUNTROWS(EXCEPT(Anteriores, VALUES(fVendas[ClienteID])))", "compraram nos 90 dias anteriores e não voltaram"),
    ("4. Clientes", "Retencao 90d %", P, "VAR Anteriores =\n    CALCULATETABLE(\n        VALUES(fVendas[ClienteID]),\n        DATESINPERIOD(Calendario[Data], MIN(Calendario[Data]) - 1, -90, DAY)\n    )\nRETURN\n    DIVIDE(\n        COUNTROWS(INTERSECT(Anteriores, VALUES(fVendas[ClienteID]))),\n        COUNTROWS(Anteriores)\n    )", "base dos 90 dias anteriores que comprou de novo"),
    ("5. Produto", "Rank Produto", "0", "IF(\n    ISINSCOPE(dProduto[Produto]),\n    RANKX(ALLSELECTED(dProduto[Produto]), [Receita], , DESC, DENSE)\n)", "ranking por receita no contexto filtrado"),
    ("5. Produto", "% Acumulado Pareto", P, "VAR ReceitaAtual = [Receita]\nRETURN\n    IF(\n        ISINSCOPE(dProduto[Produto]),\n        DIVIDE(\n            SUMX(\n                FILTER(ALLSELECTED(dProduto[Produto]), [Receita] >= ReceitaAtual),\n                [Receita]\n            ),\n            CALCULATE([Receita], ALLSELECTED(dProduto[Produto]))\n        )\n    )", "participação acumulada do maior para o menor"),
    ("5. Produto", "Classe ABC", None, "VAR Acumulado = [% Acumulado Pareto]\nRETURN\n    SWITCH(\n        TRUE(),\n        ISBLANK(Acumulado), BLANK(),\n        Acumulado <= 0.8, \"A\",\n        Acumulado <= 0.95, \"B\",\n        \"C\"\n    )", "A até 80% da receita, B até 95%, C o resto"),
    ("5. Produto", "Receita Top N", R, "IF(\n    [Rank Produto] <= SELECTEDVALUE('Top N'[Top N], 10),\n    [Receita]\n)", "mostra só os N maiores produtos"),
    ("6. Cenario", "Valor Cenario Desconto", "0%", "SELECTEDVALUE('Cenario Desconto'[Cenario Desconto], 0)", "desconto escolhido no slider"),
    ("6. Cenario", "Receita Simulada", R, "VAR d = [Valor Cenario Desconto]\nRETURN\n    SUMX(\n        fVendas,\n        fVendas[Quantidade] * (1 + 1.5 * d) * fVendas[PrecoUnit] * (1 - d)\n    )", "elasticidade 1,5: cada 1% de desconto gera 1,5% de volume"),
    ("6. Cenario", "Margem Simulada", R, "VAR d = [Valor Cenario Desconto]\nRETURN\n    SUMX(\n        fVendas,\n        fVendas[Quantidade] * (1 + 1.5 * d) * (fVendas[PrecoUnit] * (1 - d) - RELATED(dProduto[CustoUnit]))\n    )", "margem com o mesmo cenário de volume"),
    ("6. Cenario", "Impacto Margem Cenario", R, "[Margem Simulada] - [Margem]", "ganho ou perda de margem contra o realizado"),
    ("7. Textos", "Titulo Receita", None, "\"Receita \" & FORMAT([Receita], \"R$ #,0\")\n    & \" | YoY \" & FORMAT([Receita YoY %], \"+0.0%;-0.0%\")\n    & \" | Margem \" & FORMAT([Margem %], \"0.0%\")", "título dinâmico dos cards"),
    ("7. Textos", "Dados Ate", None, "\"Dados até \" & FORMAT(MAX(fVendas[Data]), \"dd/mm/yyyy\")", "última venda carregada"),
]


def qn(n):
    return f"'{n}'" if any(c in n for c in " %.") else n


mlines = ["table Medidas", ""]
for folder, name, fmt, expr, rule in MEASURES:
    mlines.append(f"\tmeasure {qn(name)} =")
    mlines.append(ind(expr + f"\n// {rule}", 3))
    if fmt:
        mlines.append(f'\t\tformatString: {fmt}')
    mlines.append(f"\t\tdisplayFolder: {folder}")
    mlines.append("")
mlines.append("\tcolumn Coluna\n\t\tdataType: string\n\t\tisHidden\n\t\tsummarizeBy: none\n\t\tsourceColumn: Coluna\n")
mlines.append("\tpartition Medidas = m\n\t\tmode: import\n\t\tsource =\n" + ind('let\n    Fonte = Table.FromRows({}, type table [Coluna = text])\nin\n    Fonte', 4) + "\n")
w(DEF / "tables" / "Medidas.tmdl", "\n".join(mlines))

# ---------------------------------------------------------------- calculation group
ITEMS = [
    ("Atual", "SELECTEDMEASURE()", None),
    ("MTD", "CALCULATE(SELECTEDMEASURE(), DATESMTD(Calendario[Data]))", None),
    ("QTD", "CALCULATE(SELECTEDMEASURE(), DATESQTD(Calendario[Data]))", None),
    ("YTD", "CALCULATE(SELECTEDMEASURE(), DATESYTD(Calendario[Data]))", None),
    ("PY", "CALCULATE(SELECTEDMEASURE(), SAMEPERIODLASTYEAR(Calendario[Data]))", None),
    ("YoY", "SELECTEDMEASURE()\n    - CALCULATE(SELECTEDMEASURE(), SAMEPERIODLASTYEAR(Calendario[Data]))", None),
    ("YoY %", "VAR Anterior = CALCULATE(SELECTEDMEASURE(), SAMEPERIODLASTYEAR(Calendario[Data]))\nRETURN\n    DIVIDE(SELECTEDMEASURE() - Anterior, Anterior)", '"+0.0%;-0.0%;0.0%"'),
]
cg = ["table 'Inteligencia Tempo'", "", "\tcalculationGroup", "\t\tprecedence: 10", ""]
for i, (n, e, f) in enumerate(ITEMS):
    cg.append(f"\t\tcalculationItem {qn(n)} =")
    cg.append(ind(e, 4))
    cg.append(f"\t\t\tordinal: {i}")
    if f:
        cg.append(f"\t\t\tformatStringDefinition = {f}")
    cg.append("")
cg += [
    "\tcolumn Periodo\n\t\tdataType: string\n\t\tsummarizeBy: none\n\t\tsourceColumn: Name\n\t\tsortByColumn: Ordem\n",
    "\tcolumn Ordem\n\t\tdataType: int64\n\t\tformatString: 0\n\t\tisHidden\n\t\tsummarizeBy: sum\n\t\tsourceColumn: Ordinal\n",
    "\tpartition 'Inteligencia Tempo' = calculationGroup\n\t\tmode: import\n",
]
w(DEF / "tables" / "Inteligencia Tempo.tmdl", "\n".join(cg))

# ---------------------------------------------------------------- field parameter
FP = ["Receita", "Margem", "Margem %", "Quantidade", "Ticket Medio", "Clientes Ativos"]
src = "{\n" + ",\n".join(f'    ("{n}", NAMEOF(\'Medidas\'[{n}]), {i})' for i, n in enumerate(FP)) + "\n}"
w(DEF / "tables" / "Seletor Metrica.tmdl", f"""table 'Seletor Metrica'

	column 'Seletor Metrica'
		dataType: string
		summarizeBy: none
		sourceColumn: [Value1]
		sortByColumn: 'Seletor Metrica Ordem'

		relatedColumnDetails
			groupByColumn: 'Seletor Metrica Campos'

	column 'Seletor Metrica Campos'
		dataType: string
		isHidden
		summarizeBy: none
		sourceColumn: [Value2]
		sortByColumn: 'Seletor Metrica Ordem'

		extendedProperty ParameterMetadata =
				{{
				  "version": 3,
				  "kind": 2
				}}

	column 'Seletor Metrica Ordem'
		dataType: int64
		isHidden
		summarizeBy: sum
		sourceColumn: [Value3]

	partition 'Seletor Metrica' = calculated
		mode: import
		source =
{ind(src, 4)}
""")

# ---------------------------------------------------------------- what-if parameters
def whatif(name, expr, fmt, dtype):
    w(DEF / "tables" / f"{name}.tmdl", f"""table '{name}'

	column '{name}'
		dataType: {dtype}
		formatString: {fmt}
		summarizeBy: none
		sourceColumn: [Value]

		extendedProperty ParameterMetadata =
				{{
				  "version": 0
				}}

	partition '{name}' = calculated
		mode: import
		source = {expr}
""")


whatif("Cenario Desconto", "GENERATESERIES(0, 0.3, 0.01)", "0%", "double")
whatif("Top N", "GENERATESERIES(5, 30, 5)", "0", "int64")

# ---------------------------------------------------------------- shared functions
w(DEF / "expressions.tmdl", """expression fnRand =
		(i as number, k as number) as number =>
			Number.Mod(Number.Abs(Number.Sin(i * 12.9898 + k * 78.233) * 43758.5453), 1)

	annotation PBI_ResultType = Function

expression fnPreco =
		(produto as number) as number =>
			Number.Round(15 + 485 * Number.Power(fnRand(produto, 11), 2), 2)

	annotation PBI_ResultType = Function
""")

# ---------------------------------------------------------------- relationships
RELS = [
    ("fVendas", "Data", "Calendario", "Data"),
    ("fVendas", "ProdutoID", "dProduto", "ProdutoID"),
    ("fVendas", "ClienteID", "dCliente", "ClienteID"),
    ("fVendas", "LojaID", "dLoja", "LojaID"),
    ("fMetas", "Data", "Calendario", "Data"),
    ("fMetas", "LojaID", "dLoja", "LojaID"),
]
w(DEF / "relationships.tmdl", "\n".join(
    f"relationship {uuid.uuid5(uuid.NAMESPACE_DNS, f'{a}.{b}.{c}')}\n\tfromColumn: {a}.{b}\n\ttoColumn: {c}.{d}\n" for a, b, c, d in RELS))

# ---------------------------------------------------------------- RLS
w(DEF / "roles" / "Gerente Loja.tmdl", """role 'Gerente Loja'
	modelPermission: read

	tablePermission dLoja = [EmailGerente] = USERPRINCIPALNAME()
""")
w(DEF / "roles" / "Regional Sudeste.tmdl", """role 'Regional Sudeste'
	modelPermission: read

	tablePermission dLoja = [Regiao] = "Sudeste"
""")

# ---------------------------------------------------------------- model / database
tables = ["Medidas", "Calendario", "dProduto", "dCliente", "dLoja", "fVendas", "fMetas",
          "'Inteligencia Tempo'", "'Seletor Metrica'", "'Cenario Desconto'", "'Top N'"]
w(DEF / "model.tmdl", "model Model\n\tculture: pt-BR\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tdiscourageImplicitMeasures\n\tsourceQueryCulture: pt-BR\n\n"
  + "\n".join(f"ref table {t}" for t in tables) + "\n\nref role 'Gerente Loja'\nref role 'Regional Sudeste'\n")
w(DEF / "database.tmdl", "database\n\tcompatibilityLevel: 1600\n")
w(SM / "definition.pbism", json.dumps({"version": "4.2", "settings": {}}, indent=2))
w(SM / ".platform", json.dumps({
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
    "metadata": {"type": "SemanticModel", "displayName": NAME},
    "config": {"version": "2.0", "logicalId": str(uuid.uuid5(uuid.NAMESPACE_DNS, "sm.retail"))}}, indent=2))
print("ok", sum(1 for _ in DEF.rglob("*.tmdl")), "tmdl,", len(MEASURES), "medidas")
