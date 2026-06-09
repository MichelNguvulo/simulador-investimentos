"""
Simulador Financeiro de Investimentos
Aplicação Flask para simulação de investimentos com juros compostos.
"""
from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for, flash
import sqlite3
import os
from datetime import datetime
import io
import base64

import matplotlib
matplotlib.use("Agg")  # backend sem GUI
import matplotlib.pyplot as plt

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader

app = Flask(__name__)
app.secret_key = "simulador-investimentos-secret"

DB_PATH = os.path.join(os.path.dirname(__file__), "database.db")
GRAFICOS_DIR = os.path.join(os.path.dirname(__file__), "static", "graficos")
os.makedirs(GRAFICOS_DIR, exist_ok=True)


# -----------------------------------------------------------------------------
# Banco de dados
# -----------------------------------------------------------------------------
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Cria a tabela de histórico se ainda não existir."""
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS historico (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT NOT NULL,
            valor_inicial REAL NOT NULL,
            aporte_mensal REAL NOT NULL,
            taxa_juros REAL NOT NULL,
            tempo_meses INTEGER NOT NULL,
            total_investido REAL NOT NULL,
            juros_acumulados REAL NOT NULL,
            montante_final REAL NOT NULL
        )
    """)
    conn.commit()
    conn.close()


# -----------------------------------------------------------------------------
# Cálculo de juros compostos
# -----------------------------------------------------------------------------
def simular(valor_inicial: float, aporte: float, taxa: float, meses: int):
    """
    Retorna dict com evolução mês a mês e totais.
    Fórmula: M = P(1+i)^n + A * ((1+i)^n - 1) / i
    """
    i = taxa / 100.0
    evolucao = []
    saldo = valor_inicial
    total_investido = valor_inicial
    for mes in range(1, meses + 1):
        juros_mes = saldo * i
        saldo = saldo + juros_mes + aporte
        total_investido += aporte
        evolucao.append({
            "mes": mes,
            "saldo": round(saldo, 2),
            "investido": round(total_investido, 2),
            "juros": round(saldo - total_investido, 2),
        })

    montante_final = round(saldo, 2)
    juros_acumulados = round(montante_final - total_investido, 2)
    return {
        "evolucao": evolucao,
        "total_investido": round(total_investido, 2),
        "juros_acumulados": juros_acumulados,
        "montante_final": montante_final,
        "lucro_percentual": round(
            (juros_acumulados / total_investido * 100) if total_investido else 0, 2
        ),
    }


def gerar_grafico(evolucao, nome_arquivo: str) -> str:
    """Gera gráfico PNG e devolve o caminho relativo."""
    meses = [e["mes"] for e in evolucao]
    saldo = [e["saldo"] for e in evolucao]
    investido = [e["investido"] for e in evolucao]
    juros = [e["juros"] for e in evolucao]

    plt.style.use("seaborn-v0_8-darkgrid")
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(meses, saldo, label="Montante total", linewidth=2.5, color="#10b981")
    ax.plot(meses, investido, label="Capital investido", linewidth=2, color="#3b82f6")
    ax.fill_between(meses, investido, saldo, alpha=0.2, color="#10b981", label="Juros")
    ax.set_xlabel("Mês")
    ax.set_ylabel("Kz")
    ax.set_title("Evolução do Investimento")
    ax.legend()
    fig.tight_layout()

    caminho = os.path.join(GRAFICOS_DIR, nome_arquivo)
    fig.savefig(caminho, dpi=110)
    plt.close(fig)
    return f"graficos/{nome_arquivo}"


# -----------------------------------------------------------------------------
# Rotas
# -----------------------------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/simular", methods=["POST"])
def rota_simular():
    """Endpoint AJAX usado pelo front-end para simulação em tempo real."""
    try:
        data = request.get_json(force=True)
        valor_inicial = float(data.get("valor_inicial", 0))
        aporte = float(data.get("aporte_mensal", 0))
        taxa = float(data.get("taxa_juros", 0))
        meses = int(data.get("tempo_meses", 0))

        # Validações
        if valor_inicial < 0 or aporte < 0:
            return jsonify({"erro": "Os valores não podem ser negativos."}), 400
        if taxa <= 0:
            return jsonify({"erro": "A taxa de juros deve ser maior que zero."}), 400
        if meses <= 0:
            return jsonify({"erro": "O tempo deve ser maior que zero."}), 400

        resultado = simular(valor_inicial, aporte, taxa, meses)
        return jsonify(resultado)
    except (ValueError, TypeError):
        return jsonify({"erro": "Preencha todos os campos corretamente."}), 400


@app.route("/resultado", methods=["POST"])
def resultado():
    """Página completa de resultado: salva no histórico e gera gráfico."""
    try:
        valor_inicial = float(request.form.get("valor_inicial", 0))
        aporte = float(request.form.get("aporte_mensal", 0))
        taxa = float(request.form.get("taxa_juros", 0))
        meses = int(request.form.get("tempo_meses", 0))
    except ValueError:
        flash("Preencha todos os campos corretamente.", "danger")
        return redirect(url_for("index"))

    if valor_inicial < 0 or aporte < 0 or taxa <= 0 or meses <= 0:
        flash("Valores inválidos. Revise os campos.", "danger")
        return redirect(url_for("index"))

    r = simular(valor_inicial, aporte, taxa, meses)

    # Gera gráfico principal
    nome_grafico = f"sim_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
    caminho_grafico = gerar_grafico(r["evolucao"], nome_grafico)

    # Comparação de cenários (5%, 10%, 15%)
    cenarios = {
        "Conservador (5%)": simular(valor_inicial, aporte, 5, meses),
        "Moderado (10%)": simular(valor_inicial, aporte, 10, meses),
        "Agressivo (15%)": simular(valor_inicial, aporte, 15, meses),
    }

    # Salva histórico
    conn = get_db()
    conn.execute(
        """INSERT INTO historico
           (data, valor_inicial, aporte_mensal, taxa_juros, tempo_meses,
            total_investido, juros_acumulados, montante_final)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            datetime.now().strftime("%d/%m/%Y %H:%M"),
            valor_inicial, aporte, taxa, meses,
            r["total_investido"], r["juros_acumulados"], r["montante_final"],
        ),
    )
    conn.commit()
    sim_id = conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
    conn.close()

    return render_template(
        "resultado.html",
        r=r,
        grafico=caminho_grafico,
        cenarios=cenarios,
        sim_id=sim_id,
        params={
            "valor_inicial": valor_inicial,
            "aporte_mensal": aporte,
            "taxa_juros": taxa,
            "tempo_meses": meses,
        },
    )


@app.route("/historico")
def historico():
    conn = get_db()
    rows = conn.execute("SELECT * FROM historico ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("historico.html", rows=rows)


@app.route("/historico/excluir/<int:sim_id>", methods=["POST"])
def excluir(sim_id):
    conn = get_db()
    conn.execute("DELETE FROM historico WHERE id = ?", (sim_id,))
    conn.commit()
    conn.close()
    flash("Simulação removida.", "success")
    return redirect(url_for("historico"))


@app.route("/relatorio/<int:sim_id>")
def relatorio(sim_id):
    """Gera PDF da simulação salva."""
    conn = get_db()
    row = conn.execute("SELECT * FROM historico WHERE id = ?", (sim_id,)).fetchone()
    conn.close()
    if not row:
        return "Simulação não encontrada", 404

    r = simular(row["valor_inicial"], row["aporte_mensal"],
                row["taxa_juros"], row["tempo_meses"])
    nome_grafico = f"rel_{sim_id}.png"
    gerar_grafico(r["evolucao"], nome_grafico)
    img_path = os.path.join(GRAFICOS_DIR, nome_grafico)

    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    largura, altura = A4

    c.setFillColorRGB(0.06, 0.72, 0.51)
    c.rect(0, altura - 2.5 * cm, largura, 2.5 * cm, fill=1, stroke=0)
    c.setFillColorRGB(1, 1, 1)
    c.setFont("Helvetica-Bold", 20)
    c.drawString(2 * cm, altura - 1.7 * cm, "Relatório de Simulação Financeira")

    c.setFillColorRGB(0, 0, 0)
    c.setFont("Helvetica", 11)
    y = altura - 3.5 * cm
    linhas = [
        f"Data: {row['data']}",
        f"Valor inicial: Kz {row['valor_inicial']:.2f}",
        f"Aporte mensal: Kz {row['aporte_mensal']:.2f}",
        f"Taxa de juros: {row['taxa_juros']:.2f}% ao mês",
        f"Tempo: {row['tempo_meses']} meses",
        "",
        f"Total investido: Kz {row['total_investido']:.2f}",
        f"Juros acumulados: Kz {row['juros_acumulados']:.2f}",
        f"Montante final: Kz {row['montante_final']:.2f}",
        f"Lucro percentual: {r['lucro_percentual']:.2f}%",
    ]
    for linha in linhas:
        c.drawString(2 * cm, y, linha)
        y -= 0.6 * cm

    c.drawImage(ImageReader(img_path), 2 * cm, 4 * cm,
                width=largura - 4 * cm, height=10 * cm,
                preserveAspectRatio=True, mask="auto")

    c.setFont("Helvetica-Oblique", 9)
    c.setFillColorRGB(0.4, 0.4, 0.4)
    c.drawString(2 * cm, 1.5 * cm,
                 f"Gerado em {datetime.now().strftime('%d/%m/%Y %H:%M')} - Simulador Financeiro")
    c.save()
    buffer.seek(0)
    return send_file(
        buffer, as_attachment=True,
        download_name=f"relatorio_{sim_id}.pdf",
        mimetype="application/pdf",
    )


if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="127.0.0.1", port=5000)
