/**
 * Multi-Agent & MCP Sequence Diagram Generator for CDSS
 */

function renderSequenceDiagram(containerId) {
  const container = document.getElementById(containerId);
  if (!container) return;

  const svgContent = `
  <svg class="sequence-svg" viewBox="0 0 960 720" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <marker id="arrow" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#1a73e8" />
      </marker>
      <marker id="arrow-green" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#188038" />
      </marker>
      <marker id="arrow-purple" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#9334e6" />
      </marker>
      <marker id="arrow-amber" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#f29900" />
      </marker>
      <filter id="shadow" x="-5%" y="-5%" width="110%" height="110%">
        <feDropShadow dx="0" dy="2" stdDeviation="3" flood-opacity="0.15"/>
      </filter>
    </defs>

    <!-- Actor / Component Headers -->
    <!-- 1. Medico / UI (X=70) -->
    <rect x="20" y="20" width="100" height="42" rx="6" fill="#1a73e8" filter="url(#shadow)"/>
    <text x="70" y="46" fill="#fff" font-size="12" font-weight="600" text-anchor="middle">👨‍⚕️ Médico / UI</text>
    <line x1="70" y1="62" x2="70" y2="680" stroke="#dadce0" stroke-width="1.5" stroke-dasharray="4"/>

    <!-- 2. Root Agent (X=200) -->
    <rect x="150" y="20" width="100" height="42" rx="6" fill="#174ea6" filter="url(#shadow)"/>
    <text x="200" y="38" fill="#fff" font-size="11" font-weight="600" text-anchor="middle">🎯 Root Agent</text>
    <text x="200" y="52" fill="#c2e7ff" font-size="9" text-anchor="middle">Clinical Steering</text>
    <line x1="200" y1="62" x2="200" y2="680" stroke="#dadce0" stroke-width="1.5" stroke-dasharray="4"/>

    <!-- 3. Parallel Ingestion (X=340) -->
    <rect x="285" y="20" width="110" height="42" rx="6" fill="#188038" filter="url(#shadow)"/>
    <text x="340" y="38" fill="#fff" font-size="11" font-weight="600" text-anchor="middle">⚡ Parallel Agent</text>
    <text x="340" y="52" fill="#e6f4ea" font-size="9" text-anchor="middle">MCP Ingestion</text>
    <line x1="340" y1="62" x2="340" y2="680" stroke="#dadce0" stroke-width="1.5" stroke-dasharray="4"/>

    <!-- 4. Servidores MCP (X=480) -->
    <rect x="425" y="20" width="110" height="42" rx="6" fill="#0d652d" filter="url(#shadow)"/>
    <text x="480" y="38" fill="#fff" font-size="11" font-weight="600" text-anchor="middle">🔌 Servidores MCP</text>
    <text x="480" y="52" fill="#ceead6" font-size="9" text-anchor="middle">EHR, LIS, PACS, Pharm</text>
    <line x1="480" y1="62" x2="480" y2="680" stroke="#dadce0" stroke-width="1.5" stroke-dasharray="4"/>

    <!-- 5. Spanner Graph Loop (X=620) -->
    <rect x="565" y="20" width="110" height="42" rx="6" fill="#9334e6" filter="url(#shadow)"/>
    <text x="620" y="38" fill="#fff" font-size="11" font-weight="600" text-anchor="middle">🔄 Graph-RAG Loop</text>
    <text x="620" y="52" fill="#f3e8fd" font-size="9" text-anchor="middle">GQL Generator & Critic</text>
    <line x1="620" y1="62" x2="620" y2="680" stroke="#dadce0" stroke-width="1.5" stroke-dasharray="4"/>

    <!-- 6. Cloud Spanner Graph (X=750) -->
    <rect x="700" y="20" width="100" height="42" rx="6" fill="#681da8" filter="url(#shadow)"/>
    <text x="750" y="38" fill="#fff" font-size="11" font-weight="600" text-anchor="middle">🕸️ Spanner Graph</text>
    <text x="750" y="52" fill="#e8eaed" font-size="9" text-anchor="middle">ClinicalGraph DDL</text>
    <line x1="750" y1="62" x2="750" y2="680" stroke="#dadce0" stroke-width="1.5" stroke-dasharray="4"/>

    <!-- 7. Safety & Synthesizer (X=880) -->
    <rect x="830" y="20" width="110" height="42" rx="6" fill="#e37400" filter="url(#shadow)"/>
    <text x="885" y="38" fill="#fff" font-size="11" font-weight="600" text-anchor="middle">📋 Synthesizer</text>
    <text x="885" y="52" fill="#fef7e0" font-size="9" text-anchor="middle">SOAP Engine & HITL</text>
    <line x1="885" y1="62" x2="885" y2="680" stroke="#dadce0" stroke-width="1.5" stroke-dasharray="4"/>

    <!-- Sequence Step 1: Iniciar Consulta (Y=90) -->
    <line x1="70" y1="90" x2="200" y2="90" stroke="#1a73e8" stroke-width="2" marker-end="url(#arrow)"/>
    <text x="135" y="84" font-size="10" font-weight="600" fill="#174ea6" text-anchor="middle">1. Iniciar Consulta (PAT-ID, Objetivo)</text>

    <!-- Sequence Step 2: Canalizar a Pipeline (Y=130) -->
    <line x1="200" y1="130" x2="340" y2="130" stroke="#188038" stroke-width="2" marker-end="url(#arrow-green)"/>
    <text x="270" y="124" font-size="10" font-weight="600" fill="#137333" text-anchor="middle">2. Launch Parallel Ingestion</text>

    <!-- Sequence Step 3: MCP Calls concurrentes (Y=170 - Y=260) -->
    <!-- EHR -->
    <line x1="340" y1="170" x2="480" y2="170" stroke="#0d652d" stroke-width="1.5" marker-end="url(#arrow-green)"/>
    <text x="410" y="164" font-size="9" fill="#0d652d" text-anchor="middle">3a. get_patient_summary(PAT-ID)</text>
    <line x1="480" y1="190" x2="340" y2="190" stroke="#0d652d" stroke-width="1.5" stroke-dasharray="3" marker-end="url(#arrow-green)"/>
    <text x="410" y="204" font-size="9" fill="#5f6368" text-anchor="middle">Return: EHR (Diagnósticos, Alergias)</text>

    <!-- LIS Labs -->
    <line x1="340" y1="230" x2="480" y2="230" stroke="#0d652d" stroke-width="1.5" marker-end="url(#arrow-green)"/>
    <text x="410" y="224" font-size="9" fill="#0d652d" text-anchor="middle">3b. get_lab_results(eGFR, Creatinina, INR)</text>
    <line x1="480" y1="250" x2="340" y2="250" stroke="#0d652d" stroke-width="1.5" stroke-dasharray="3" marker-end="url(#arrow-green)"/>
    <text x="410" y="264" font-size="9" fill="#5f6368" text-anchor="middle">Return: Analíticas LIS recientes</text>

    <!-- PACS & Pharmacy -->
    <line x1="340" y1="290" x2="480" y2="290" stroke="#0d652d" stroke-width="1.5" marker-end="url(#arrow-green)"/>
    <text x="410" y="284" font-size="9" fill="#0d652d" text-anchor="middle">3c. get_radiology & check_drug_interaction</text>

    <!-- Sequence Step 4: Spanner Graph-RAG Loop (Y=340) -->
    <line x1="340" y1="340" x2="620" y2="340" stroke="#9334e6" stroke-width="2" marker-end="url(#arrow-purple)"/>
    <text x="480" y="334" font-size="10" font-weight="600" fill="#681da8" text-anchor="middle">4. Iniciar Graph-RAG Loop (GQL Generator)</text>

    <!-- Step 5: Consulta GQL a Spanner Graph (Y=380 - Y=420) -->
    <line x1="620" y1="380" x2="750" y2="380" stroke="#9334e6" stroke-width="2" marker-end="url(#arrow-purple)"/>
    <text x="685" y="374" font-size="9" fill="#681da8" text-anchor="middle">5. MATCH (p)-[r]->(c) RETURN</text>
    <line x1="750" y1="410" x2="620" y2="410" stroke="#9334e6" stroke-width="1.5" stroke-dasharray="3" marker-end="url(#arrow-purple)"/>
    <text x="685" y="424" font-size="9" fill="#5f6368" text-anchor="middle">Return: Subgrafo Clínico bitemporal</text>

    <!-- Step 6: Loop Validation & Exit (Y=450) -->
    <rect x="580" y="445" width="80" height="26" rx="4" fill="#f3e8fd" stroke="#9334e6"/>
    <text x="620" y="462" font-size="9" font-weight="600" fill="#681da8" text-anchor="middle">exit_loop() OK</text>

    <!-- Step 7: Safety & Therapeutic Agent (Y=490) -->
    <line x1="620" y1="490" x2="885" y2="490" stroke="#e37400" stroke-width="2" marker-end="url(#arrow-amber)"/>
    <text x="750" y="484" font-size="10" font-weight="600" fill="#b06000" text-anchor="middle">6. Evaluar eGFR renal & Alertas Guías</text>

    <!-- Step 8: Finance MCP Verification (Y=530 - Y=560) -->
    <line x1="885" y1="530" x2="480" y2="530" stroke="#0d652d" stroke-width="1.5" marker-end="url(#arrow-green)"/>
    <text x="680" y="524" font-size="9" fill="#0d652d" text-anchor="middle">7. verify_insurance_coverage (Finance MCP)</text>
    <line x1="480" y1="555" x2="885" y2="555" stroke="#0d652d" stroke-width="1.5" stroke-dasharray="3" marker-end="url(#arrow-green)"/>
    <text x="680" y="569" font-size="9" fill="#5f6368" text-anchor="middle">Return: Cobertura % y Prior-Auth status</text>

    <!-- Step 9: SOAP Synthesis Generation (Y=600) -->
    <rect x="830" y="590" width="110" height="30" rx="4" fill="#e8f0fe" stroke="#1a73e8"/>
    <text x="885" y="608" font-size="10" font-weight="700" fill="#174ea6" text-anchor="middle">SOAP Engine</text>

    <!-- Step 10: Present to Physician with HITL (Y=645) -->
    <line x1="885" y1="645" x2="70" y2="645" stroke="#188038" stroke-width="2.5" marker-end="url(#arrow-green)"/>
    <text x="480" y="638" font-size="11" font-weight="700" fill="#137333" text-anchor="middle">8. Dictamen SOAP + Bloque de Confirmación y Firma Médica (Human-in-the-Loop)</text>
  </svg>
  `;

  container.innerHTML = svgContent;
}
