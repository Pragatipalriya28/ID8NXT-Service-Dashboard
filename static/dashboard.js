let requestsChart;
let errorsChart;
const number = new Intl.NumberFormat('en-US');
const money = new Intl.NumberFormat('en-US', {style:'currency', currency:'USD', maximumFractionDigits:2});

function makeChart(canvas, datasets, labels, costAxis = false) {
  return new Chart(canvas, {
    type: 'line', data: {labels, datasets},
    options: {
      responsive:true, maintainAspectRatio:false, interaction:{mode:'index',intersect:false},
      plugins:{legend:{display:false},tooltip:{backgroundColor:'#182538',padding:10,cornerRadius:6,callbacks:{label:ctx => `${ctx.dataset.label}: ${ctx.dataset.label.includes('Cost') ? money.format(ctx.raw) : number.format(ctx.raw)}`}}},
      scales:{x:{grid:{display:false},ticks:{color:'#9aa6b5',font:{family:'DM Sans',size:9},maxTicksLimit:10},border:{display:false}},y:{beginAtZero:true,grid:{color:'#edf0f5',drawTicks:false},ticks:{color:'#9aa6b5',font:{family:'DM Sans',size:9},padding:8,callback:v=>costAxis?`$${v}`:number.format(v)},border:{display:false}}},
      elements:{line:{tension:.35,borderWidth:2},point:{radius:0,hoverRadius:4,hitRadius:10}}
    }
  });
}
function series(label, values, color, fill=false, yAxisID='y') {
  return {label,data:values,borderColor:color,backgroundColor:fill?`${color}18`:'transparent',fill,tension:.35,pointRadius:0,pointHoverRadius:4,yAxisID};
}
async function refresh() {
  const service = document.querySelector('#serviceFilter').value;
  const response = await fetch(`/api/usage${service ? `?service=${encodeURIComponent(service)}` : ''}`);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'Could not load usage data');
  document.querySelector('#requestsValue').textContent = number.format(data.kpis.total_requests);
  document.querySelector('#errorsValue').textContent = number.format(data.kpis.total_errors);
  document.querySelector('#costValue').textContent = money.format(data.kpis.total_cost_usd);
  document.querySelector('#recordCount').textContent = `${data.records_included} valid records · ${data.source_rows} source rows`;
  const select = document.querySelector('#serviceFilter');
  if (!select.dataset.ready) {
    data.services.forEach(name => { const option=document.createElement('option'); option.value=name; option.textContent=name; select.append(option); });
    select.dataset.ready='true';
  }
  const labels=data.daily.map(day=>day.date.slice(5));
  const requests=data.daily.map(day=>day.requests);
  const errors=data.daily.map(day=>day.errors);
  const costs=data.daily.map(day=>day.cost_usd);
  if (requestsChart) requestsChart.destroy();
  if (errorsChart) errorsChart.destroy();
  requestsChart=makeChart(document.querySelector('#requestsChart'),[series('Requests',requests,'#5578ee',true)],labels);
  errorsChart=new Chart(document.querySelector('#errorsChart'),{
    type:'line',data:{labels,datasets:[series('Errors',errors,'#ee786f',false,'y'),series('Cost (USD)',costs,'#36b98c',false,'y1')]},
    options:{responsive:true,maintainAspectRatio:false,interaction:{mode:'index',intersect:false},plugins:{legend:{display:false},tooltip:{backgroundColor:'#182538',callbacks:{label:ctx=>`${ctx.dataset.label}: ${ctx.dataset.label.includes('Cost')?money.format(ctx.raw):number.format(ctx.raw)}`}}},scales:{x:{grid:{display:false},ticks:{color:'#9aa6b5',font:{size:9},maxTicksLimit:10},border:{display:false}},y:{beginAtZero:true,grid:{color:'#edf0f5'},ticks:{color:'#9aa6b5',font:{size:9},callback:v=>number.format(v)},border:{display:false}},y1:{beginAtZero:true,position:'right',grid:{display:false},ticks:{color:'#9aa6b5',font:{size:9},callback:v=>`$${v}`},border:{display:false}}}}
  });
  const issues=data.issues;
  document.querySelector('#qualitySummary').textContent=issues.length ? `${issues.length} data quality issue${issues.length===1?'':'s'} found in ${data.source_rows} source rows. Review before interpreting totals.` : `No issues found across ${data.source_rows} source rows.`;
  const list=document.querySelector('#issuesList'); list.replaceChildren();
  issues.forEach(issue=>{const item=document.createElement('div');item.className=`issue ${issue.type}`;const badge=document.createElement('span');badge.className=`issue-badge ${issue.type}`;badge.textContent=issue.type.replace('_',' ');const msg=document.createElement('span');msg.textContent=`Row ${issue.row}: ${issue.message}`;item.append(badge,msg);list.append(item);});
  document.querySelector('#toggleIssues').hidden=!issues.length;
}
document.querySelector('#serviceFilter').addEventListener('change',()=>refresh().catch(showError));
document.querySelector('#toggleIssues').addEventListener('click',event=>{const list=document.querySelector('#issuesList');list.hidden=!list.hidden;event.currentTarget.innerHTML=list.hidden?'View details <span>⌄</span>':'Hide details <span>⌃</span>';});
function showError(error){document.querySelector('#qualitySummary').textContent=error.message;}
refresh().catch(showError);
