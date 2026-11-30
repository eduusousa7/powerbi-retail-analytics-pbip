import subprocess, pathlib

RPT = str(pathlib.Path(__file__).resolve().parent.parent / "Retail Analytics.Report")
fails = []


def pbi(*args):
    r = subprocess.run(["pbi", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0 or "error" in (r.stdout + r.stderr).lower():
        fails.append(" ".join(args) + " -> " + (r.stderr or r.stdout).strip()[-300:])


def page(name, display):
    pbi("report", "-p", RPT, "--no-sync", "add-page", "-n", name, "-d", display, "--width", "1280", "--height", "720")


def vis(pg, name, vtype, x, y, wd, h, **binds):
    pbi("visual", "-p", RPT, "--no-sync", "add", "--page", pg, "--type", vtype, "-n", name,
        "--x", str(x), "--y", str(y), "--width", str(wd), "--height", str(h))
    args = []
    for k, v in binds.items():
        for item in (v if isinstance(v, list) else [v]):
            args += [f"--{k}", item]
    if args:
        pbi("visual", "-p", RPT, "--no-sync", "bind", name, "--page", pg, *args)


def cards(pg, measures, y=90):
    wd = (1240 - 12 * (len(measures) - 1)) / len(measures)
    for i, m in enumerate(measures):
        vis(pg, f"card_{pg}_{i}", "card", 20 + i * (wd + 12), y, wd, 100, field=f"Medidas[{m}]")


# 1. Visão Executiva
page("executiva", "Visão Executiva")
vis("executiva", "slc_ano", "slicer", 20, 15, 260, 60, field="Calendario[Ano]")
vis("executiva", "slc_regiao", "slicer", 292, 15, 260, 60, field="dLoja[Regiao]")
vis("executiva", "slc_canal", "slicer", 564, 15, 260, 60, field="fVendas[Canal]")
cards("executiva", ["Receita", "Margem %", "% Atingimento", "Ticket Medio", "Clientes Ativos"])
vis("executiva", "lin_receita_mes", "line_chart", 20, 205, 740, 250,
    category="Calendario[MesAno]", value=["Medidas[Receita]", "Medidas[Receita PY]"])
vis("executiva", "bar_atingimento_loja", "bar_chart", 772, 205, 488, 250,
    category="dLoja[Loja]", value="Medidas[% Atingimento]")
vis("executiva", "mtx_categoria", "matrix", 20, 467, 1240, 238,
    row=["dProduto[Categoria]", "dProduto[Subcategoria]"],
    value=["Medidas[Receita]", "Medidas[Meta]", "Medidas[Margem]", "Medidas[Margem %]", "Medidas[Receita YoY %]"])

# 2. Clientes
page("clientes", "Clientes e Retenção")
vis("clientes", "slc_ano_cli", "slicer", 20, 15, 260, 60, field="Calendario[Ano]")
cards("clientes", ["Clientes Ativos", "Novos Clientes", "Clientes Recorrentes", "Clientes Perdidos 90d", "Retencao 90d %"])
vis("clientes", "lin_clientes_mes", "line_chart", 20, 205, 740, 250,
    category="Calendario[MesAno]", value=["Medidas[Novos Clientes]", "Medidas[Clientes Recorrentes]"])
vis("clientes", "bar_segmento", "bar_chart", 772, 205, 488, 250,
    category="dCliente[Segmento]", value="Medidas[Receita]")
vis("clientes", "tbl_uf", "table", 20, 467, 1240, 238,
    field=["dCliente[UF]", "Medidas[Clientes Ativos]", "Medidas[Novos Clientes]", "Medidas[Receita]", "Medidas[Ticket Medio]", "Medidas[Retencao 90d %]"])

# 3. Produtos / Pareto ABC
page("produtos", "Produtos · Curva ABC")
vis("produtos", "slc_topn", "slicer", 20, 15, 260, 60, field="'Top N'[Top N]")
vis("produtos", "slc_categoria", "slicer", 292, 15, 260, 60, field="dProduto[Categoria]")
vis("produtos", "bar_topn", "bar_chart", 20, 90, 600, 615,
    category="dProduto[Produto]", value="Medidas[Receita Top N]")
vis("produtos", "tbl_abc", "table", 632, 90, 628, 615,
    field=["dProduto[Produto]", "Medidas[Rank Produto]", "Medidas[Receita]", "Medidas[Margem %]",
           "Medidas[% Acumulado Pareto]", "Medidas[Classe ABC]"])

# 4. Inteligência de tempo (calculation group)
page("tempo", "Inteligência de Tempo")
vis("tempo", "slc_periodo", "slicer", 20, 15, 600, 60, field="'Inteligencia Tempo'[Periodo]")
vis("tempo", "slc_ano_tempo", "slicer", 632, 15, 260, 60, field="Calendario[Ano]")
vis("tempo", "mtx_tempo", "matrix", 20, 90, 620, 615,
    row=["Calendario[Ano]", "Calendario[Mes]"],
    value=["Medidas[Receita]", "Medidas[Margem]", "Medidas[Pedidos]", "Medidas[Clientes Ativos]"])
vis("tempo", "lin_12m", "line_chart", 652, 90, 608, 300,
    category="Calendario[MesAno]", value=["Medidas[Receita 12M]", "Medidas[Receita Media 3M]"])
vis("tempo", "bar_dia_semana", "bar_chart", 652, 402, 608, 303,
    category="Calendario[DiaSemana]", value="Medidas[Receita]")

# 5. Simulador what-if
page("simulador", "Simulador de Desconto")
vis("simulador", "slc_desconto", "slicer", 20, 15, 400, 60, field="'Cenario Desconto'[Cenario Desconto]")
cards("simulador", ["Receita", "Receita Simulada", "Margem", "Margem Simulada", "Impacto Margem Cenario"])
vis("simulador", "bar_impacto_cat", "bar_chart", 20, 205, 620, 500,
    category="dProduto[Categoria]", value="Medidas[Impacto Margem Cenario]")
vis("simulador", "tbl_simulacao", "table", 652, 205, 608, 500,
    field=["dLoja[Loja]", "Medidas[Margem]", "Medidas[Margem Simulada]", "Medidas[Impacto Margem Cenario]"])

print("falhas:", len(fails))
for f in fails[:15]:
    print(" -", f)
