async function send(){
  const body = {
    conversation_id: document.getElementById('conv').value,
    question: document.getElementById('q').value,
    constraints: document.getElementById('constraints').value,
    preferred_answer_style: "concise",
    need_reasoning_steps: false,
    domain: "algorithms",
    lang: document.getElementById('lang').value,
    reset: false,
    extra: {temperature:0.2, top_p:1.0, model: document.getElementById('model').value}
  };
  const res = await fetch('/api/ask', {
    method: 'POST',
    headers: {'Content-Type':'application/json'},
    body: JSON.stringify(body)
  });
  const json = await res.json();
  document.getElementById('raw').textContent = JSON.stringify(json, null, 2);
  if(json && json.answer){
    const a = json.answer;
    document.getElementById('summary').innerHTML = `
      <p><b>结论：</b>${a.final || a.final_}</p>
      <p><b>复杂度：</b>${a.complexity?.time} / ${a.complexity?.space}</p>
      <p><b>要点：</b>${a.pitfalls?.join('，') || ''}</p>
    `;
  }
}
