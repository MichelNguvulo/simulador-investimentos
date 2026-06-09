// Tema escuro / claro persistido em localStorage
(function(){
  const saved = localStorage.getItem("theme") || "light";
  document.documentElement.setAttribute("data-bs-theme", saved);
  const btn = document.getElementById("themeBtn");
  if(btn){
    const refresh = () => {
      const t = document.documentElement.getAttribute("data-bs-theme");
      btn.innerHTML = t==="dark"
        ? '<i class="bi bi-sun"></i> Modo claro'
        : '<i class="bi bi-moon-stars"></i> Modo escuro';
    };
    refresh();
    btn.addEventListener("click", () => {
      const cur = document.documentElement.getAttribute("data-bs-theme");
      const next = cur === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-bs-theme", next);
      localStorage.setItem("theme", next);
      refresh();
    });
  }
})();

const brl = v => v.toLocaleString("pt-BR",{style:"currency",currency:"BRL"});

// Simulação em tempo real na página inicial
(function(){
  const form = document.getElementById("formSim");
  if(!form) return;

  const ctx = document.getElementById("chartPreview");
  let chart;

  function render(data){
    document.getElementById("cardInvestido").textContent = brl(data.total_investido);
    document.getElementById("cardJuros").textContent = brl(data.juros_acumulados);
    document.getElementById("cardMontante").textContent = brl(data.montante_final);
    document.getElementById("badgeLucro").textContent = "Lucro: " + data.lucro_percentual + "%";
    const pct = Math.min(100, data.lucro_percentual);
    document.getElementById("barraProg").style.width = pct + "%";

    const labels = data.evolucao.map(e => "M"+e.mes);
    const saldo  = data.evolucao.map(e => e.saldo);
    const inv    = data.evolucao.map(e => e.investido);

    if(chart){ chart.data.labels = labels;
      chart.data.datasets[0].data = saldo;
      chart.data.datasets[1].data = inv;
      chart.update(); return;
    }
    chart = new Chart(ctx, {
      type:"line",
      data:{ labels, datasets:[
        {label:"Montante",data:saldo,borderColor:"#10b981",
         backgroundColor:"rgba(16,185,129,.15)",fill:true,tension:.3},
        {label:"Investido",data:inv,borderColor:"#3b82f6",
         backgroundColor:"rgba(59,130,246,.1)",fill:true,tension:.3},
      ]},
      options:{responsive:true,plugins:{legend:{position:"bottom"}}}
    });
  }

  async function sim(){
    const payload = {
      valor_inicial: +document.getElementById("valor_inicial").value || 0,
      aporte_mensal: +document.getElementById("aporte_mensal").value || 0,
      taxa_juros:    +document.getElementById("taxa_juros").value || 0,
      tempo_meses:   +document.getElementById("tempo_meses").value || 0,
    };
    const erro = document.getElementById("erroMsg");
    try{
      const r = await fetch("/simular",{method:"POST",
        headers:{"Content-Type":"application/json"},
        body: JSON.stringify(payload)});
      const data = await r.json();
      if(!r.ok){ erro.textContent = data.erro || "Erro"; erro.classList.remove("d-none"); return; }
      erro.classList.add("d-none");
      render(data);
    }catch(e){ console.error(e); }
  }

  form.querySelectorAll("input").forEach(i => i.addEventListener("input", sim));
  sim(); // primeira renderização
})();

// Gráfico de comparação de cenários na página de resultado
function renderCenarios(cenarios){
  const ctx = document.getElementById("chartCenarios");
  if(!ctx) return;
  const nomes = Object.keys(cenarios);
  const labels = cenarios[nomes[0]].map(e => "M"+e.mes);
  const cores = ["#3b82f6","#10b981","#f59e0b"];
  const datasets = nomes.map((n,i) => ({
    label:n,
    data: cenarios[n].map(e => e.saldo),
    borderColor: cores[i%cores.length],
    backgroundColor: cores[i%cores.length]+"22",
    fill:false, tension:.3
  }));
  new Chart(ctx,{type:"line",data:{labels,datasets},
    options:{responsive:true,plugins:{legend:{position:"bottom"}}}});
}
