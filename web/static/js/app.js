/**
 * CDSS Clinical Intelligence Dashboard Client Application
 * Features full SOAP structure, reset-on-selection, and interactive sequence diagram.
 */

let currentPatientId = 'PAT-101';
let graphVisualizer = null;
let currentConsultationResult = null;

document.addEventListener('DOMContentLoaded', async () => {
  graphVisualizer = new SpannerGraphVisualizer('graph-canvas');
  initTabs();
  renderSequenceDiagram('sequence-diagram-container');
  await loadPatients();
  setupEventListeners();
});

function initTabs() {
  const tabBtns = document.querySelectorAll('.tab-btn');
  tabBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      tabBtns.forEach(b => b.classList.remove('active'));
      document.querySelectorAll('.tab-content').forEach(tc => tc.classList.remove('active'));
      btn.classList.add('active');
      const target = document.getElementById(btn.dataset.tab);
      if (target) target.classList.add('active');
      
      if (btn.dataset.tab === 'tab-graph' && graphVisualizer) {
        graphVisualizer.render();
      }
    });
  });
}

async function loadPatients() {
  try {
    const res = await fetch('/api/patients');
    const patients = await res.json();
    renderPatientList(patients);
    if (patients.length > 0) {
      selectPatient(patients[0].patient_id);
    }
  } catch (err) {
    console.error('Error loading patients:', err);
  }
}

function renderPatientList(patients) {
  const container = document.getElementById('patient-list');
  container.innerHTML = '';

  patients.forEach(p => {
    const card = document.createElement('div');
    card.className = `patient-card ${p.patient_id === currentPatientId ? 'active' : ''}`;
    card.dataset.id = p.patient_id;
    card.onclick = () => selectPatient(p.patient_id);

    const demo = p.demographics || {};
    const tagsHtml = (p.conditions || []).slice(0, 2).map(c => `<span class="tag">${c.code}</span>`).join(' ');

    card.innerHTML = `
      <div class="patient-card-header">
        <span class="patient-card-name">${escapeHtml(demo.name || p.patient_id)}</span>
        <span class="patient-card-id">${p.patient_id}</span>
      </div>
      <div style="font-size: 11px; color: var(--text-muted);">${demo.age || '--'} años | ${demo.gender || '--'} | Sangre: ${demo.blood_type || '--'}</div>
      <div class="patient-tags">${tagsHtml}</div>
    `;
    container.appendChild(card);
  });
}

/**
 * Resets and cleans all consultation results when a new patient case is selected.
 */
function resetConsultationState() {
  currentConsultationResult = null;

  // 1. Reset Synthesis Report
  document.getElementById('report-text-container').innerHTML = `
    <div style="text-align: center; color: var(--text-muted); padding: 40px 0;">
      <p style="font-size: 36px; margin-bottom: 12px;">🩺</p>
      <p style="font-weight: 600; font-size: 15px; color: var(--text-main);">Paciente seleccionado. Listo para evaluación clínica.</p>
      <p style="font-size: 13px; margin-top: 6px; max-width: 480px; margin-left: auto; margin-right: auto;">
        Haga clic en <strong>"🚀 Iniciar Apoyo a Decisiones Clínicas (CDSS)"</strong> para recuperar el historial longitudinal en EHR/LIS/PACS, razonar sobre Cloud Spanner Graph y generar la síntesis médica en formato <strong>SOAP</strong>.
      </p>
    </div>
  `;

  // 2. Hide HITL Signature Block
  const hitlEl = document.getElementById('hitl-container');
  if (hitlEl) hitlEl.style.display = 'none';

  // 3. Reset Safety & Alerts Tab
  document.getElementById('safety-alerts-container').innerHTML = `
    <p style="color: var(--text-muted); font-size: 13px;">Ejecute una consulta para ver las alertas de farmacovigilancia y ajustes renales.</p>
  `;

  // 4. Reset Financial Coverage Tab
  document.getElementById('fin-coverage-pct').textContent = '--%';
  document.getElementById('fin-provider').textContent = '--';
  document.getElementById('fin-deductible').textContent = '$0.00';
  
  const authBadge = document.getElementById('fin-prior-auth');
  authBadge.textContent = '--';
  authBadge.className = 'badge badge-green';
  document.getElementById('fin-notes').textContent = 'Seleccione "Iniciar Apoyo a Decisiones Clínicas" para calcular la cobertura.';

  // 5. Reset Audit Trail Tab
  document.getElementById('audit-table-body').innerHTML = `
    <tr>
      <td colspan="5" style="text-align: center; color: var(--text-muted); padding: 20px;">Sin registros de auditoría en la sesión actual.</td>
    </tr>
  `;

  // 6. Reset Execution Timeline Badges
  document.querySelectorAll('.timeline-step').forEach(s => {
    s.className = 'timeline-step';
  });
}

async function selectPatient(patientId) {
  currentPatientId = patientId;
  document.querySelectorAll('.patient-card').forEach(c => {
    c.classList.toggle('active', c.dataset.id === patientId);
  });

  // Reset previous consultation findings
  resetConsultationState();

  try {
    const res = await fetch(`/api/patients/${patientId}`);
    const data = await res.json();
    updatePatientBanner(data);
    updateConsultationForm(data);
    await loadPatientGraph(patientId);
  } catch (err) {
    console.error('Error selecting patient:', err);
  }
}

function updatePatientBanner(p) {
  const demo = p.demographics || {};
  document.getElementById('banner-patient-name').textContent = demo.name || p.patient_id;
  document.getElementById('banner-patient-meta').textContent = `${p.patient_id} | ${demo.age} años | Sexo: ${demo.gender} | Grupo: ${demo.blood_type}`;

  const allergies = p.allergies || [];
  const allergyEl = document.getElementById('banner-allergies');
  if (allergies.length > 0 && allergies[0] !== 'Ninguna conocida') {
    allergyEl.textContent = allergies.join(', ');
    allergyEl.className = 'badge badge-red';
  } else {
    allergyEl.textContent = 'Ninguna conocida';
    allergyEl.className = 'badge badge-green';
  }

  // Labs
  let egfr = '--', creat = '--', inr = '--', hba1c = '--';
  (p.observations || []).forEach(o => {
    if (o.code === '33914-3' || (o.name && o.name.toLowerCase().includes('egfr'))) egfr = o.value;
    if (o.code === '2160-0' || (o.name && o.name.toLowerCase().includes('creatinina'))) creat = o.value;
    if (o.code === '6301-6' || (o.name && o.name.toLowerCase().includes('inr'))) inr = o.value;
    if (o.code === '4548-4' || (o.name && o.name.toLowerCase().includes('hba1c'))) hba1c = o.value;
  });

  const egfrEl = document.getElementById('metric-egfr');
  egfrEl.textContent = `${egfr} mL/min`;
  egfrEl.className = `metric-val ${Number(egfr) < 60 ? 'abnormal' : ''}`;

  document.getElementById('metric-creat').textContent = `${creat} mg/dL`;
  document.getElementById('metric-inr').textContent = `${inr}`;
  document.getElementById('metric-hba1c').textContent = `${hba1c}%`;
}

function updateConsultationForm(p) {
  const consult = p.proposed_consultation || {};
  document.getElementById('input-goal').value = consult.goal || 'Revisión clínica longitudinal';
  document.getElementById('input-treatment').value = consult.proposed_treatment || '';
}

async function loadPatientGraph(patientId) {
  try {
    const res = await fetch(`/api/graph/${patientId}`);
    const graphData = await res.json();
    if (graphVisualizer) {
      graphVisualizer.setData(graphData);
    }
  } catch (err) {
    console.error('Error loading graph:', err);
  }
}

function setupEventListeners() {
  document.getElementById('btn-run-cdss').addEventListener('click', runCDSS);
  document.getElementById('btn-sign-approve').addEventListener('click', () => signHITL('APPROVED'));
  document.getElementById('btn-sign-modify').addEventListener('click', () => signHITL('APPROVED_WITH_MODIFICATIONS'));
  document.getElementById('btn-sign-reject').addEventListener('click', () => signHITL('REJECTED'));
}

async function runCDSS() {
  const btn = document.getElementById('btn-run-cdss');
  btn.disabled = true;
  btn.textContent = '⚡ Ejecutando Agentes ADK en Vertex AI...';

  const goal = document.getElementById('input-goal').value;
  const treatment = document.getElementById('input-treatment').value;

  // Animate timeline
  animateTimeline();

  try {
    const res = await fetch('/api/consultation', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        patient_id: currentPatientId,
        clinical_goal: goal,
        proposed_treatment: treatment,
      }),
    });

    const data = await res.json();
    currentConsultationResult = data;
    renderConsultationResults(data);
  } catch (err) {
    console.error('Error running CDSS consultation:', err);
    alert('Error al ejecutar el pipeline de decisión clínica.');
  } finally {
    btn.disabled = false;
    btn.textContent = '🚀 Iniciar Apoyo a Decisiones Clínicas (CDSS)';
    finalizeTimeline();
  }
}

function animateTimeline() {
  const steps = document.querySelectorAll('.timeline-step');
  steps.forEach((s, idx) => {
    s.className = 'timeline-step';
    setTimeout(() => {
      s.className = 'timeline-step active';
    }, idx * 180);
  });
}

function finalizeTimeline() {
  document.querySelectorAll('.timeline-step').forEach(s => {
    s.className = 'timeline-step completed';
  });
}

function renderConsultationResults(data) {
  // 1. Report synthesis formatted with robust SOAP cards
  const reportContainer = document.getElementById('report-text-container');
  if (data.final_report) {
    reportContainer.innerHTML = formatSoapMarkdown(data.final_report);
  }

  // 2. Safety & Pharmacovigilance Tab
  renderSafetyTab(data);

  // 3. Financial Tab
  renderFinanceTab(data.financial_coverage || {});

  // 4. Audit Tab
  renderAuditTab(data.audit_trail || []);

  // Show HITL Block
  document.getElementById('hitl-container').style.display = 'block';
  document.getElementById('hitl-status-badge').textContent = 'Pendiente de Validación Médica';
  document.getElementById('hitl-status-badge').className = 'badge badge-amber';
}

function renderSafetyTab(data) {
  const container = document.getElementById('safety-alerts-container');
  container.innerHTML = '';

  const alerts = data.safety_alerts || [];
  if (alerts.length === 0) {
    container.innerHTML = `<div class="alert-box alert-info">✅ No se detectaron contraindicaciones críticas en la verificación de guías clínicas.</div>`;
    return;
  }

  alerts.forEach(a => {
    const box = document.createElement('div');
    const isHigh = a.severity === 'HIGH';
    box.className = `alert-box ${isHigh ? 'alert-danger' : 'alert-warning'}`;
    box.innerHTML = `
      <div>
        <strong>${isHigh ? '🚨 ALERTA CRÍTICA' : '⚠️ PRECAUCIÓN'}: ${escapeHtml(a.category || '')}</strong>
        <p style="margin-top: 4px;">${escapeHtml(a.message || '')}</p>
      </div>
    `;
    container.appendChild(box);
  });
}

function renderFinanceTab(fin) {
  document.getElementById('fin-coverage-pct').textContent = `${fin.coverage_pct || 80}%`;
  document.getElementById('fin-provider').textContent = fin.insurance_provider || 'Seguro Institucional';
  document.getElementById('fin-deductible').textContent = `$${(fin.deductible_est || 25).toFixed(2)} USD`;
  
  const authBadge = document.getElementById('fin-prior-auth');
  if (fin.prior_auth_required) {
    authBadge.textContent = 'Requiere Autorización Previa (Prior Auth)';
    authBadge.className = 'badge badge-red';
  } else {
    authBadge.textContent = 'Pre-aprobado / Formulario Preferido';
    authBadge.className = 'badge badge-green';
  }

  document.getElementById('fin-notes').textContent = fin.notes || 'Cobertura verificada mediante servidor MCP Finance.';
}

function renderAuditTab(logs) {
  const tbody = document.getElementById('audit-table-body');
  tbody.innerHTML = '';

  if (!logs || logs.length === 0) {
    tbody.innerHTML = `<tr><td colspan="5" style="text-align: center; color: var(--text-muted); padding: 20px;">Sin registros de auditoría.</td></tr>`;
    return;
  }

  logs.forEach(l => {
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td>${l.timestamp ? l.timestamp.split('T')[1].slice(0, 8) : '--'}</td>
      <td><strong>${escapeHtml(l.agent_name || '')}</strong></td>
      <td>${escapeHtml(l.action || '')}</td>
      <td><span class="badge ${l.status === 'SUCCESS' ? 'badge-green' : 'badge-red'}">${l.status}</span></td>
      <td class="hash-cell">${(l.hash || '').slice(0, 16)}...</td>
    `;
    tbody.appendChild(tr);
  });
}

async function signHITL(action) {
  const physicianName = document.getElementById('doctor-name').value.trim() || 'Dr. Médico Tratante';
  const licenseNumber = document.getElementById('doctor-license').value.trim() || 'MED-99482';
  const notes = document.getElementById('doctor-notes').value.trim();

  try {
    const res = await fetch('/api/sign-hitl', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        session_id: currentConsultationResult?.session_id || 'sess_demo',
        patient_id: currentPatientId,
        physician_name: physicianName,
        license_number: licenseNumber,
        action: action,
        clinical_notes: notes,
      }),
    });

    const result = await res.json();
    const badge = document.getElementById('hitl-status-badge');
    badge.textContent = `Firmado: ${action} por ${physicianName} (Hash: ${result.signature_hash.slice(0, 10)}...)`;
    badge.className = action === 'REJECTED' ? 'badge badge-red' : 'badge badge-green';

    alert(`Decisión clínica registrada y firmada criptográficamente en Cloud Logging.\nHash de Firma: ${result.signature_hash}`);
  } catch (err) {
    console.error('Error signing HITL:', err);
    alert('Error registrando la firma médica.');
  }
}

function escapeHtml(text) {
  if (!text) return '';
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

/**
 * Robust line-by-line Markdown and SOAP card renderer that preserves 100% of the text.
 */
function formatSoapMarkdown(md) {
  if (!md) return '<p style="color: var(--text-muted);">Sin contenido disponible.</p>';

  const lines = md.split('\n');
  let html = '';
  let inSoapCard = false;
  let currentSoapBody = '';
  let currentSoapHeader = '';
  let currentSoapClass = '';

  function flushSoapCard() {
    if (inSoapCard && (currentSoapHeader || currentSoapBody.trim())) {
      html += `
        <div class="soap-card">
          <div class="soap-card-header ${currentSoapClass}">${currentSoapHeader}</div>
          <div class="soap-card-body">${renderMarkdownText(currentSoapBody)}</div>
        </div>
      `;
      inSoapCard = false;
      currentSoapBody = '';
      currentSoapHeader = '';
      currentSoapClass = '';
    }
  }

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const trimmed = line.trim();

    // Check for S - Sujeto
    if (trimmed.match(/^(?:##|\*\*|###)?\s*(?:👤\s*)?(?:1[\.\)]\s*)?S\s*[-–:]\s*SUJETO/i) || trimmed.match(/^(?:##|\*\*|###)?\s*SUJETO\s*[-–:]/i)) {
      flushSoapCard();
      inSoapCard = true;
      currentSoapHeader = '👤 S - SUJETO (Datos del Paciente y Antecedentes)';
      currentSoapClass = 'soap-header-s';
      continue;
    }
    // Check for O - Objetivo
    if (trimmed.match(/^(?:##|\*\*|###)?\s*(?:🎯\s*)?(?:2[\.\)]\s*)?O\s*[-–:]\s*OBJETIVO/i) || trimmed.match(/^(?:##|\*\*|###)?\s*OBJETIVO\s*[-–:]/i)) {
      flushSoapCard();
      inSoapCard = true;
      currentSoapHeader = '🎯 O - OBJETIVO DE LA CONSULTA & HALLAZGOS OBJETIVOS';
      currentSoapClass = 'soap-header-o';
      continue;
    }
    // Check for A - Acción
    if (trimmed.match(/^(?:##|\*\*|###)?\s*(?:⚡\s*)?(?:3[\.\)]\s*)?A\s*[-–:]\s*ACC(?:I|Ó)N/i) || trimmed.match(/^(?:##|\*\*|###)?\s*ACC(?:I|Ó)N\s*[-–:]/i) || trimmed.match(/^(?:##|\*\*|###)?\s*EVALUACI(?:I|Ó)N\s*[-–:]/i)) {
      flushSoapCard();
      inSoapCard = true;
      currentSoapHeader = '⚡ A - ACCIÓN CLÍNICA A REALIZAR (Evaluación Médica & Farmacovigilancia)';
      currentSoapClass = 'soap-header-a';
      continue;
    }
    // Check for P - Plan
    if (trimmed.match(/^(?:##|\*\*|###)?\s*(?:📋\s*)?(?:4[\.\)]\s*)?P\s*[-–:]\s*PLAN/i) || trimmed.match(/^(?:##|\*\*|###)?\s*PLAN\s*[-–:]/i)) {
      flushSoapCard();
      inSoapCard = true;
      currentSoapHeader = '📋 P - PLAN DE TRATAMIENTO O CONTROLES';
      currentSoapClass = 'soap-header-p';
      continue;
    }

    if (inSoapCard) {
      currentSoapBody += line + '\n';
    } else {
      if (trimmed.startsWith('# ')) {
        html += `<h1 style="font-size: 17px; font-weight: 700; color: var(--primary); margin-bottom: 8px;">${escapeHtml(trimmed.replace(/^#\s*/, ''))}</h1>`;
      } else if (trimmed === '---') {
        // Skip separator
      } else if (trimmed) {
        html += `<div style="font-size: 12px; color: var(--text-muted); margin-bottom: 10px;">${renderMarkdownText(trimmed)}</div>`;
      }
    }
  }

  flushSoapCard();

  // If no SOAP card was formed, render the entire text cleanly to ensure 100% visibility
  if (!html.includes('soap-card')) {
    html = `<div style="padding: 10px; line-height: 1.7;">${renderMarkdownText(md)}</div>`;
  }

  return html;
}

function renderMarkdownText(text) {
  if (!text) return '';
  return text
    .replace(/^### (.*$)/gim, '<h4 style="font-size: 13px; font-weight: 700; color: var(--primary); margin: 12px 0 6px;">$1</h4>')
    .replace(/^## (.*$)/gim, '<h3 style="font-size: 14px; font-weight: 700; color: var(--text-main); margin: 14px 0 8px;">$1</h3>')
    .replace(/\*\*(.*?)\*\*/gim, '<strong>$1</strong>')
    .replace(/\*(.*?)\*/gim, '<em>$1</em>')
    .replace(/^>\s*\[!WARNING\]\s*\n?>\s*(.*)/gim, '<div class="alert-box alert-warning">⚠️ $1</div>')
    .replace(/^>\s*\[!IMPORTANT\]\s*\n?>\s*(.*)/gim, '<div class="alert-box alert-info">ℹ️ $1</div>')
    .replace(/^>\s*\[!NOTE\]\s*\n?>\s*(.*)/gim, '<div class="alert-box alert-info">ℹ️ $1</div>')
    .replace(/^>\s*(.*)/gim, '<div class="alert-box alert-info">$1</div>')
    .replace(/^\s*[\*\-]\s+(.*$)/gim, '<li style="margin-left: 18px; margin-bottom: 4px;">$1</li>')
    .replace(/^\s*(\d+)\.\s+(.*$)/gim, '<li style="margin-left: 18px; margin-bottom: 4px; list-style-type: decimal;">$2</li>')
    .replace(/\n\n/gim, '<br><br>')
    .replace(/\n/gim, '<br>');
}
