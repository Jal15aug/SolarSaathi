export type Lang = "en" | "hi" | "or";

export type PageId =
  | "command"
  | "advisor"
  | "copilot"
  | "navigator"
  | "ml"
  | "discom"
  | "simulator"
  | "explainable"
  | "knowledge"
  | "reports"
  | "admin";

export interface TranslationDict {
  appName: string;
  appSubtitle: string;
  hackathonTag: string;
  problemTag: string;
  groups: {
    Workspace: string;
    Intelligence: string;
    Resources: string;
    Administration: string;
  };
  nav: Record<PageId, string>;
  common: {
    refresh: string;
    exportCsv: string;
    reset: string;
    save: string;
    back: string;
    next: string;
    loading: string;
    retry: string;
    signIn: string;
    signOut: string;
    search: string;
    print: string;
    copy: string;
    delete: string;
    close: string;
    all: string;
    estimateBadge: string;
    actualBadge: string;
    mlBadge: string;
    aiBadge: string;
    available: string;
    warning: string;
    unavailable: string;
    copied: string;
  };
  hero: {
    badge: string;
    title: string;
    subtitle: string;
    ctaPrimary: string;
    ctaSecondary: string;
  };
  command: {
    subtitle: string;
    kpiConsumers: string;
    kpiGen: string;
    kpiError: string;
    kpiReadiness: string;
    kpiRecords: string;
    chartTrend: string;
    chartDist: string;
    insightsTitle: string;
    statusTitle: string;
    emptyData: string;
  };
  advisor: {
    title: string;
    subtitle: string;
    stepOf: string;
    complete: string;
    disclaimer: string;
    steps: [string, string, string, string, string];
    stepsShort: [string, string, string, string, string];
    s1Title: string;
    s1Desc: string;
    circleLabel: string;
    categoryLabel: string;
    residentialOpt: string;
    commercialOpt: string;
    householdLabel: string;
    s2Title: string;
    s2Desc: string;
    tabUnits: string;
    tabBill: string;
    tabBoth: string;
    usageLabel: string;
    billLabel: string;
    sanctionedLoadLabel: string;
    tariffModeLabel: string;
    oercOpt: string;
    flatOpt: string;
    flatRateLabel: string;
    billNote: string;
    s3Title: string;
    s3Desc: string;
    roofAreaLabel: string;
    roofTypeLabel: string;
    shadingLabel: string;
    orientationLabel: string;
    s4Title: string;
    s4Desc: string;
    proposedCapLabel: string;
    goalLabel: string;
    budgetLabel: string;
    systemTypeLabel: string;
    generateBtn: string;
    finTitle: string;
    grossCost: string;
    cfaSubsidy: string;
    netCost: string;
    monthlySavings: string;
    yearlySavings: string;
    payback: string;
    energyBillLabel: string;
    fixedChargeLabel: string;
    dutyLabel: string;
    rebatesLabel: string;
    energyOnlyNote: string;
    alternativesTitle: string;
    smallerOpt: string;
    recommendedOpt: string;
    largerOpt: string;
    whyHeading: string;
    editBtn: string;
    simBtn: string;
    reportBtn: string;
    askAiBtn: string;
    journeyCtaTitle: string;
    journeyCtaDesc: string;
    journeyCtaBtn: string;
    tabSeasonal: string;
    tabSlabs: string;
    tabLifecycle: string;
    tabSubsidy: string;
    valErrBill: string;
    valErrUsage: string;
    valErrRate: string;
    valErrRoof: string;
    policyAlert: string;
  };
  navigator: {
    title: string;
    subtitle: string;
    badge: string;
    readinessTitle: string;
    readinessDisclaimer: string;
    completedStages: string;
    linkedSystem: string;
    lastSaved: string;
    unsaved: string;
    nextAction: string;
    reviewAdvisor: string;
    checklistTitle: string;
    docsTitle: string;
    notesLabel: string;
    notesPlaceholder: string;
    knowledgeBtn: string;
    saveStageBtn: string;
    saveProgress: string;
    resetChecklist: string;
    readinessReportBtn: string;
    savedToast: string;
    resetToast: string;
    tagGuidance: string;
    tagUserRecorded: string;
    tagNoLive: string;
  };
  copilot: {
    title: string;
    subtitle: string;
    newChat: string;
    searchSessions: string;
    noSessions: string;
    welcomeTitle: string;
    welcomeDesc: string;
    placeholder: string;
    send: string;
    contextTitle: string;
    noAdvisorLoaded: string;
    loadAdvisorLink: string;
    disclaimer: string;
    clearHistory: string;
    sourcesLabel: string;
    helpful: string;
    notHelpful: string;
    prompts: string[];
  };
  ml: {
    title: string;
    subtitle: string;
    tabDataset: string;
    tabPerformance: string;
    tabExplorer: string;
    tabMonitoring: string;
    schemaTitle: string;
    leaderboardTitle: string;
    scatterTitle: string;
    errorHistTitle: string;
    monthlyTitle: string;
    importanceTitle: string;
    singleScorerTitle: string;
    batchCsvTitle: string;
    runPrediction: string;
    uploadCsv: string;
    intervalNote: string;
  };
  explainable: {
    title: string;
    subtitle: string;
    disclaimer: string;
    globalChartTitle: string;
    weightsTitle: string;
    inspectorTitle: string;
    inspectorDesc: string;
    regimeTitle: string;
    batchLagTitle: string;
    perRecordLimit: string;
  };
  discom: {
    title: string;
    subtitle: string;
    allCircles: string;
    activeOnly: string;
    mapTitle: string;
    mapMissingNotice: string;
    anomalyTitle: string;
    qualityTitle: string;
    scopeNotice: string;
    kpiSelfConsumed: string;
  };
  simulator: {
    title: string;
    subtitle: string;
    badge: string;
    resetAll: string;
    scenariosTitle: string;
    scenarioName: string;
    capacity: string;
    monthlyUsage: string;
    yieldAssumption: string;
    installedCost: string;
    tariffMode: string;
    compareAll: string;
    savedTitle: string;
    savedEmpty: string;
    annualSavingsChart: string;
    paybackChart: string;
    sensitivityTitle: string;
    energyOnlyNote: string;
  };
  knowledge: {
    title: string;
    subtitle: string;
    searchPlaceholder: string;
    allCategories: string;
    emptyTitle: string;
    emptyDesc: string;
    resetFilters: string;
    verifiedPoints: string;
    openSource: string;
  };
  reports: {
    title: string;
    subtitle: string;
    configureTitle: string;
    customTitleLabel: string;
    generateBtn: string;
    emptyTitle: string;
    emptyDesc: string;
    includedNote: string;
    cats: {
      household: { title: string; desc: string };
      readiness: { title: string; desc: string };
      scenario: { title: string; desc: string };
      model: { title: string; desc: string };
      discom: { title: string; desc: string };
      prediction: { title: string; desc: string };
    };
  };
  admin: {
    title: string;
    subtitle: string;
    tabHealth: string;
    tabPolicies: string;
    tabKnowledge: string;
    tabLogs: string;
    tabLogsLocked: string;
    readinessMatrix: string;
    protectedControls: string;
    policyTitle: string;
    policySub: string;
    auditTitle: string;
    knowledgeStatus: string;
    logsLockedTitle: string;
    logsLockedDesc: string;
    reloadCache: string;
    recentReqs: string;
    recentErrs: string;
    noErrors: string;
    approvePrompt: string;
  };
  searchPlaceholder: string;
  statusReady: string;
  statusOfflineAi: string;
  statusDegraded: string;
  statusChecking: string;
  privacyTitle: string;
  privacyBody: string;
}

export const I18N: Record<Lang, TranslationDict> = {
  en: {
    appName: "SolarSaathi",
    appSubtitle: "Rooftop Solar Intelligence",
    hackathonTag: "Odisha Energy Innovation Hackathon 2027",
    problemTag: "Problem 5",
    groups: {
      Workspace: "Workspace",
      Intelligence: "Intelligence",
      Resources: "Resources",
      Administration: "Administration",
    },
    nav: {
      command: "Command Centre",
      advisor: "Household Advisor",
      copilot: "Solar AI Copilot",
      navigator: "Adoption Navigator",
      ml: "ML Lab",
      discom: "DISCOM Intelligence",
      simulator: "What-If Simulator",
      explainable: "Explainable ML",
      knowledge: "Knowledge Hub",
      reports: "Reports",
      admin: "Admin & Health",
    },
    common: {
      refresh: "Refresh",
      exportCsv: "Export CSV",
      reset: "Reset",
      save: "Save",
      back: "Back",
      next: "Continue",
      loading: "Loading data...",
      retry: "Retry",
      signIn: "Sign In",
      signOut: "Sign Out",
      search: "Search...",
      print: "Print",
      copy: "Copy",
      delete: "Delete",
      close: "Close",
      all: "All",
      estimateBadge: "Engineering Estimate",
      actualBadge: "Actual Data",
      mlBadge: "ML Prediction",
      aiBadge: "Grounded AI",
      available: "Available",
      warning: "Warning",
      unavailable: "Unavailable",
      copied: "Copied to clipboard.",
    },
    hero: {
      badge: "Odisha Rooftop Solar Platform · Problem 5",
      title: "Understand Solar. Make Smarter Energy Decisions.",
      subtitle:
        "Explore rooftop solar potential, net-meter generation forecasting, active OERC FY 2026–27 slabs, PM Surya Ghar subsidies, and adoption guidance in one platform.",
      ctaPrimary: "Start Solar Assessment",
      ctaSecondary: "Explore Intelligence",
    },
    command: {
      subtitle: "A central view of rooftop solar intelligence, household potential and model performance.",
      kpiConsumers: "Consumers Analysed",
      kpiGen: "Labeled Generation",
      kpiError: "Holdout Val WAPE",
      kpiReadiness: "Model Readiness",
      kpiRecords: "Total Billing Rows",
      chartTrend: "Monthly Solar Generation & Export",
      chartDist: "Active Bill Generation Distribution",
      insightsTitle: "Solar Intelligence",
      statusTitle: "System Readiness",
      emptyData: "Dataset files are unavailable. Configure local statement_5/ parquet data to inspect utility metrics.",
    },
    advisor: {
      title: "Your Rooftop Solar Advisor",
      subtitle: "Discover the right solar system for your home and understand its indicative savings.",
      stepOf: "Step",
      complete: "complete",
      disclaimer:
        "All prospective sizing, generation, energy-charge bill, subsidy, and payback results are illustrative estimates sourced from active published Policy Registry rules — NOT ML predictions, total bills, or guarantees.",
      steps: ["Household Details", "Electricity Usage", "Rooftop Assessment", "Solar Preferences", "Your Recommendation"],
      stepsShort: ["Details", "Usage", "Rooftop", "Preferences", "Results"],
      s1Title: "Household Details",
      s1Desc: "Select your Odisha utility circle and connection category to match applicable policies and anonymised peer benchmarks.",
      circleLabel: "Utility Circle / Location",
      categoryLabel: "Consumer Category",
      residentialOpt: "Residential (CFA eligible if approved)",
      commercialOpt: "Commercial / Other (₹0 CFA)",
      householdLabel: "Household Label",
      s2Title: "Electricity Usage",
      s2Desc: "Enter your monthly bill, unit consumption, or both.",
      tabUnits: "Enter Units (kWh)",
      tabBill: "Enter Bill (₹)",
      tabBoth: "Enter Both",
      usageLabel: "Monthly Consumption",
      billLabel: "Monthly Electricity Bill",
      sanctionedLoadLabel: "Sanctioned Load (Optional, for MMFC)",
      tariffModeLabel: "Tariff Mode",
      oercOpt: "OERC FY 2026–27 4-Slab (Policy Registry)",
      flatOpt: "Custom Flat Rate",
      flatRateLabel: "Custom Flat Rate",
      billNote:
        "Electricity bills include energy charges, fixed MMFC charges (₹20/kW/mo non-Kutir Jyoti), electricity duty, and rebates. Solar offsets energy charges — NOT fixed charges.",
      s3Title: "Rooftop Assessment",
      s3Desc: "Usable shadow-free area determines technical capacity (~100 sq ft / kW rule of thumb).",
      roofAreaLabel: "Available Roof Area",
      roofTypeLabel: "Roof Type",
      shadingLabel: "Shading Condition",
      orientationLabel: "Orientation",
      s4Title: "Solar Preferences",
      s4Desc: "Tune capacity, budget, and goal. We flag clearly if a preference exceeds usable roof space.",
      proposedCapLabel: "Proposed Solar System Capacity",
      goalLabel: "Primary Goal",
      budgetLabel: "Indicative Budget",
      systemTypeLabel: "System Type",
      generateBtn: "Generate Recommendation",
      finTitle: "Financial & Bill Breakdown",
      grossCost: "Gross Installed Cost (Assumed)",
      cfaSubsidy: "PM Surya Ghar CFA (Policy Registry)",
      netCost: "Net System Cost",
      monthlySavings: "Est. Monthly Savings (Energy Charge)",
      yearlySavings: "Est. Yearly Savings (Energy Charge)",
      payback: "Indicative Simple Payback",
      energyBillLabel: "Energy-Charge Estimate (Before → After)",
      fixedChargeLabel: "Fixed Charge (MMFC, NOT offset)",
      dutyLabel: "Electricity Duty & Surcharges",
      rebatesLabel: "Rebates & Adjustments",
      energyOnlyNote: "Energy-charge offset only — NOT an exact total electricity bill or guaranteed saving.",
      alternativesTitle: "System Sizing Alternatives",
      smallerOpt: "Smaller Option",
      recommendedOpt: "Recommended",
      largerOpt: "Larger Option",
      whyHeading: "Why are we recommending this system?",
      editBtn: "Edit Assessment",
      simBtn: "Compare in Simulator",
      reportBtn: "Save & Download Report",
      askAiBtn: "Ask AI to Explain",
      journeyCtaTitle: "Ready to move towards rooftop solar?",
      journeyCtaDesc: "Follow your 6-stage adoption journey for documents, official portals, DISCOM inspection & subsidy tracking guidance.",
      journeyCtaBtn: "Start My Solar Journey",
      tabSeasonal: "Seasonal Profile",
      tabSlabs: "OERC Slabs",
      tabLifecycle: "25-Yr Value & EMI",
      tabSubsidy: "Subsidy Rules",
      valErrBill: "Enter a monthly electricity bill of at least ₹100.",
      valErrUsage: "Enter monthly electricity consumption between 10 and 20,000 kWh.",
      valErrRate: "Enter a positive custom flat tariff (> 0 ₹/kWh).",
      valErrRoof: "Enter at least 50 sq ft (~5 sq m) of rooftop area.",
      policyAlert: "Policy Verification Notice",
    },
    navigator: {
      title: "Solar Adoption Navigator",
      subtitle: "Follow your 6-stage adoption journey from readiness to commissioning and subsidy tracking guidance.",
      badge: "6-Stage Guidance",
      readinessTitle: "Readiness Completion",
      readinessDisclaimer: "Self-reported checklist indicator only — NOT an ML probability of adoption, NOT govt verification, and NOT live tracking.",
      completedStages: "Completed Stages",
      linkedSystem: "Linked System",
      lastSaved: "Last Saved",
      unsaved: "Unsaved",
      nextAction: "Recommended Next Action",
      reviewAdvisor: "Review Advisor",
      checklistTitle: "Interactive Checklist",
      docsTitle: "Helpful Documents",
      notesLabel: "Your Stage Notes",
      notesPlaceholder: "Record vendor quotes, DISCOM reference numbers, or questions...",
      knowledgeBtn: "View Related Knowledge Hub",
      saveStageBtn: "Save Stage Changes",
      saveProgress: "Save Progress",
      resetChecklist: "Reset Checklist",
      readinessReportBtn: "Readiness Report",
      savedToast: "Adoption progress saved.",
      resetToast: "Checklist reset.",
      tagGuidance: "Guidance",
      tagUserRecorded: "User-Recorded",
      tagNoLive: "No Live Tracking",
    },
    copilot: {
      title: "Solar AI Copilot",
      subtitle: "Rule-based, tool-grounded solar guidance assistant backed by the active Policy Registry and TF-IDF retrieval (not autonomous).",
      newChat: "New Chat",
      searchSessions: "Search chats...",
      noSessions: "No saved chats yet.",
      welcomeTitle: "Meet your Solar Intelligence Assistant",
      welcomeDesc: "Ask about solar sizing, active OERC FY 2026–27 slabs, PM Surya Ghar CFA, payback, Adoption Navigator, or ML accuracy.",
      placeholder: "Ask about sizing (e.g. 350 sqft roof, 400 units), OERC slabs, PM Surya Ghar CFA, ML WAPE...",
      send: "Send",
      contextTitle: "Active Assessment Context",
      noAdvisorLoaded: "No household assessment loaded yet.",
      loadAdvisorLink: "Run Household Advisor →",
      disclaimer: "Read-only assistant — never submits portal applications or invents tariffs/subsidies.",
      clearHistory: "Clear",
      sourcesLabel: "Sources & Citations",
      helpful: "Helpful",
      notHelpful: "Not helpful",
      prompts: [
        "I have a 350 sqft roof and use 400 units — what size, savings and subsidy?",
        "Explain OERC FY 2026–27 domestic slabs and fixed charges.",
        "Walk me through the 6-stage Solar Adoption Navigator.",
        "How accurate is the v3 ML model and what is the WAPE floor?",
        "Show Odisha DISCOM solar rollout insights.",
      ],
    },
    ml: {
      title: "Machine Learning Laboratory",
      subtitle: "Dataset quality, baseline & v3 model benchmarks, single/batch CSV inference, and holdout monitoring.",
      tabDataset: "Dataset Overview",
      tabPerformance: "Model Performance",
      tabExplorer: "Prediction Explorer",
      tabMonitoring: "Model Monitoring",
      schemaTitle: "Dataset Schema & Missingness",
      leaderboardTitle: "Model & Baseline Comparison (WAPE / MAE / R²)",
      scatterTitle: "Actual vs Predicted (val/)",
      errorHistTitle: "Residual Error Distribution (kWh)",
      monthlyTitle: "Monthly Actual vs Predicted (MWh)",
      importanceTitle: "Global Feature Importance (Top 15)",
      singleScorerTitle: "Single Billing-Period Prediction",
      batchCsvTitle: "Batch CSV Scoring (Streaming Size & Row Guarded)",
      runPrediction: "Run Prediction",
      uploadCsv: "Upload & Score CSV",
      intervalNote: "Split-conformal P10–P90 bands express empirical uncertainty — not guarantees.",
    },
    explainable: {
      title: "Explainable ML",
      subtitle: "Model architecture transparency, global importance, error concentration, and honest limitations.",
      disclaimer:
        "Global feature importance reflects aggregate tree split gain across the dataset — it does NOT prove causation or provide per-record SHAP explanations.",
      globalChartTitle: "Global Feature Importance (Top 15)",
      weightsTitle: "Optimal OOF Ensemble Weights",
      inspectorTitle: "What influenced this prediction?",
      inspectorDesc: "Inspect an anonymised holdout validation account and key observed physical readings",
      regimeTitle: "Error Breakdown by Meter Regime (val/)",
      batchLagTitle: "Model Assumptions & Batch-Lag Disclosure",
      perRecordLimit: "Exact additive SHAP attributions per bill are not currently bundled for the 4-model blend.",
    },
    discom: {
      title: "DISCOM Intelligence",
      subtitle: "Anonymised utility analytics across 5 Odisha electrical circles (existing solar accounts only).",
      allCircles: "All Circles",
      activeOnly: "Active Solar Only",
      mapTitle: "Odisha 5-Circle Schematic Explorer",
      mapMissingNotice: "Geographic data honesty: District-level GeoJSON polygons are not provided in the dataset. This schematic reflects utility circles only — never invented district heatmaps.",
      anomalyTitle: "Anonymised Anomaly Inspection Queue",
      qualityTitle: "Field Completeness & Data Quality",
      scopeNotice: "Dataset covers existing solar consumers only — no non-adopters or real GPS coordinates.",
      kpiSelfConsumed: "Est. Self-Consumed",
    },
    simulator: {
      title: "What-If Simulator",
      subtitle: "Interactively compare named rooftop solar scenarios using active Policy Registry rules.",
      badge: "Simulation · Estimates Only",
      resetAll: "Reset All",
      scenariosTitle: "Scenarios",
      scenarioName: "Scenario Name",
      capacity: "System Capacity",
      monthlyUsage: "Monthly Usage",
      yieldAssumption: "Specific Yield Assumption",
      installedCost: "Installed Cost",
      tariffMode: "Tariff Mode",
      compareAll: "Compare All",
      savedTitle: "Saved in SQLite",
      savedEmpty: "Click Save above to store a named scenario snapshot.",
      annualSavingsChart: "Est. Annual Energy-Charge Savings (₹)",
      paybackChart: "Indicative Simple Payback (Years)",
      sensitivityTitle: "Payback Sensitivity Tornado",
      energyOnlyNote: "Estimates reflect energy-charge offset only (excludes fixed MMFC charges, electricity duty & rebates) — not guarantees.",
    },
    knowledge: {
      title: "Solar Knowledge Hub",
      subtitle: "Curated, source-linked solar policies, OERC FY 2026–27 tariffs, net metering, sizing & O&M guides.",
      searchPlaceholder: "Search PM Surya Ghar, OERC slabs, net metering, coastal wind, CO₂...",
      allCategories: "All Categories",
      emptyTitle: "No matching documents",
      emptyDesc: "Try clearing your search term or selecting All Categories.",
      resetFilters: "Reset Filters",
      verifiedPoints: "Key Verified Points",
      openSource: "Open Official Source",
    },
    reports: {
      title: "Reports & Exports",
      subtitle: "Generate branded, print-ready HTML/PDF and CSV reports directly from live Policy Registry calculations.",
      configureTitle: "Configure Report",
      customTitleLabel: "Custom Title",
      generateBtn: "Generate & Save Report",
      emptyTitle: "No reports generated yet",
      emptyDesc: "Choose a report category above and click Generate & Save Report.",
      includedNote: "Includes branded header, tables, methodology, model version (v3), active policy basis, energy-charge-only disclaimer & print-PDF stylesheet.",
      cats: {
        household: { title: "Household Assessment", desc: "Advisor inputs, bill breakdown, CFA & 25-yr payback." },
        readiness: { title: "Adoption Readiness", desc: "6-stage checklist completion & next actions." },
        scenario: { title: "Scenario Comparison", desc: "Multi-size solar alternatives side by side." },
        model: { title: "ML Evaluation", desc: "All baselines, v3 CV/Val WAPE, MAE & R²." },
        discom: { title: "DISCOM Analytics", desc: "Anonymised circle generation & export totals." },
        prediction: { title: "Prediction Analysis", desc: "Single ML output with P10–P90 band." },
      },
    },
    admin: {
      title: "Admin & System Health",
      subtitle: "Operations centre: dependency readiness, versioned Policy Registry, knowledge status & RBAC-protected logs.",
      tabHealth: "System Readiness",
      tabPolicies: "Policy Registry",
      tabKnowledge: "Knowledge Status",
      tabLogs: "Telemetry & Logs",
      tabLogsLocked: "Logs (Admin Only)",
      readinessMatrix: "Dependency Readiness Matrix (/api/ready)",
      protectedControls: "Protected Admin Controls",
      policyTitle: "Versioned Policy, Tariff & Subsidy Registry",
      policySub: "Single source of truth driving Advisor, Copilot, Navigator, Simulator & Reports (draft → under_review → verified → published).",
      auditTitle: "Policy Audit Log",
      knowledgeStatus: "Knowledge Hub Document Status",
      logsLockedTitle: "Operational Logs Protected (Admin Role Required)",
      logsLockedDesc: "Raw request/error details are redacted unless authenticated with a verified Admin email or token.",
      reloadCache: "Reload Metrics Cache",
      recentReqs: "Recent API Requests",
      recentErrs: "Recent Error Logs",
      noErrors: "No backend errors recorded in SQLite.",
      approvePrompt: "Enter review / approval note (required for verified or published):",
    },
    searchPlaceholder: "Search pages, knowledge, actions...",
    statusReady: "System Ready",
    statusOfflineAi: "Ready (Offline AI)",
    statusDegraded: "Degraded",
    statusChecking: "Checking...",
    privacyTitle: "Data Integrity",
    privacyBody: "Local utility dataset · Anonymised UI · ML predictions separated from estimates.",
  },
  hi: {
    appName: "सोलरसाथी",
    appSubtitle: "रूफटॉप सोलर इंटेलिजेंस",
    hackathonTag: "ओडिशा ऊर्जा नवाचार हैकाथॉन 2027",
    problemTag: "समस्या 5",
    groups: {
      Workspace: "कार्यक्षेत्र",
      Intelligence: "विश्लेषण",
      Resources: "संसाधन",
      Administration: "प्रशासन",
    },
    nav: {
      command: "कमांड सेंटर",
      advisor: "घरेलू सोलर सलाहकार",
      copilot: "सोलर AI सहायक",
      navigator: "सोलर यात्रा मार्गदर्शक",
      ml: "ML लैब",
      discom: "DISCOM विश्लेषण",
      simulator: "व्हाट-इफ सिम्युलेटर",
      explainable: "व्याख्यात्मक ML",
      knowledge: "ज्ञान केंद्र",
      reports: "रिपोर्ट्स",
      admin: "प्रशासन व स्वास्थ्य",
    },
    common: {
      refresh: "रिफ्रेश",
      exportCsv: "CSV डाउनलोड",
      reset: "रीसेट",
      save: "सहेजें",
      back: "पीछे",
      next: "आगे बढ़ें",
      loading: "डेटा लोड हो रहा है...",
      retry: "पुनः प्रयास करें",
      signIn: "साइन इन",
      signOut: "साइन आउट",
      search: "खोजें...",
      print: "प्रिंट",
      copy: "कॉपी",
      delete: "हटाएँ",
      close: "बंद करें",
      all: "सभी",
      estimateBadge: "इंजीनियरिंग अनुमान",
      actualBadge: "वास्तविक डेटा",
      mlBadge: "ML पूर्वानुमान",
      aiBadge: "सत्यापित AI",
      available: "उपलब्ध",
      warning: "चेतावनी",
      unavailable: "अनुपलब्ध",
      copied: "क्लिपबोर्ड पर कॉपी हो गया।",
    },
    hero: {
      badge: "ओडिशा रूफटॉप सोलर प्लेटफ़ॉर्म · समस्या 5",
      title: "सोलर को समझें। बेहतर ऊर्जा निर्णय लें।",
      subtitle:
        "रूफटॉप सोलर क्षमता, बिजली उत्पादन पूर्वानुमान, सक्रिय OERC FY 2026–27 स्लैब, PM सूर्य घर सब्सिडी और अपनाने की प्रक्रिया एक ही स्थान पर।",
      ctaPrimary: "सोलर मूल्यांकन शुरू करें",
      ctaSecondary: "विश्लेषण देखें",
    },
    command: {
      subtitle: "रूफटॉप सोलर डेटा, घरेलू संभावना और ML मॉडल प्रदर्शन का केंद्रीय दृश्य।",
      kpiConsumers: "विश्लेषित उपभोक्ता",
      kpiGen: "लेबल किया गया उत्पादन",
      kpiError: "वैलिडेशन WAPE",
      kpiReadiness: "मॉडल स्थिति",
      kpiRecords: "कुल बिल रिकॉर्ड",
      chartTrend: "मासिक सोलर उत्पादन व निर्यात",
      chartDist: "सक्रिय बिल उत्पादन वितरण",
      insightsTitle: "सोलर अंतर्दृष्टि",
      statusTitle: "सिस्टम स्थिति",
      emptyData: "डेटासेट फ़ाइलें उपलब्ध नहीं हैं। स्थानीय statement_5/ Parquet डेटा सेट करें।",
    },
    advisor: {
      title: "आपका रूफटॉप सोलर सलाहकार",
      subtitle: "अपने घर के लिए सही सोलर क्षमता और अनुमानित बचत को स्पष्ट रूप से समझें।",
      stepOf: "चरण",
      complete: "पूर्ण",
      disclaimer:
        "सभी आकार, उत्पादन, ऊर्जा-शुल्क, सब्सिडी और पेबैक परिणाम सक्रिय प्रकाशित नीति रजिस्ट्री पर आधारित अनुमानित गणनाएँ हैं — ये ML पूर्वानुमान, पूर्ण बिल या गारंटी नहीं हैं।",
      steps: ["घरेलू विवरण", "बिजली उपयोग", "छत मूल्यांकन", "सोलर प्राथमिकताएँ", "आपकी अनुशंसा"],
      stepsShort: ["विवरण", "उपयोग", "छत", "प्राथमिकता", "परिणाम"],
      s1Title: "घरेलू विवरण",
      s1Desc: "लागू नीतियों और गुमनाम सर्कल तुलना के लिए अपना ओडिशा सर्कल और श्रेणी चुनें।",
      circleLabel: "विद्युत सर्कल / स्थान",
      categoryLabel: "उपभोक्ता श्रेणी",
      residentialOpt: "घरेलू (मंजूरी पर CFA पात्र)",
      commercialOpt: "वाणिज्यिक / अन्य (₹0 CFA)",
      householdLabel: "घर का नाम (वैकल्पिक)",
      s2Title: "बिजली उपयोग",
      s2Desc: "अपना मासिक बिल, यूनिट खपत (kWh), या दोनों दर्ज करें।",
      tabUnits: "यूनिट (kWh)",
      tabBill: "बिल (₹)",
      tabBoth: "दोनों",
      usageLabel: "मासिक खपत",
      billLabel: "मासिक बिजली बिल",
      sanctionedLoadLabel: "स्वीकृत लोड (वैकल्पिक, MMFC हेतु)",
      tariffModeLabel: "टैरिफ मोड",
      oercOpt: "OERC FY 2026–27 4-स्लैब (नीति रजिस्ट्री)",
      flatOpt: "कस्टम फ्लैट दर",
      flatRateLabel: "कस्टम फ्लैट दर",
      billNote:
        "बिजली बिल में ऊर्जा शुल्क, स्थिर शुल्क (MMFC: ₹20/kW/माह), विद्युत शुल्क (ड्यूटी) और छूट शामिल होते हैं। सोलर केवल ऊर्जा शुल्क घटाता है — स्थिर शुल्क नहीं।",
      s3Title: "छत मूल्यांकन",
      s3Desc: "छाया-मुक्त छत क्षेत्र तकनीकी क्षमता तय करता है (~100 sq ft / kW नियम)।",
      roofAreaLabel: "उपलब्ध छत क्षेत्र",
      roofTypeLabel: "छत का प्रकार",
      shadingLabel: "छाया स्थिति",
      orientationLabel: "दिशा",
      s4Title: "सोलर प्राथमिकताएँ",
      s4Desc: "क्षमता, बजट और लक्ष्य चुनें। छत सीमा पार होने पर चेतावनी दिखेगी।",
      proposedCapLabel: "प्रस्तावित सोलर क्षमता",
      goalLabel: "मुख्य लक्ष्य",
      budgetLabel: "अनुमानित बजट",
      systemTypeLabel: "सिस्टम प्रकार",
      generateBtn: "अनुशंसा तैयार करें",
      finTitle: "वित्तीय और बिल विवरण",
      grossCost: "अनुमानित कुल सिस्टम लागत",
      cfaSubsidy: "PM सूर्य घर CFA (नीति रजिस्ट्री)",
      netCost: "शुद्ध सिस्टम लागत",
      monthlySavings: "अनुमानित मासिक बचत (केवल ऊर्जा शुल्क)",
      yearlySavings: "अनुमानित वार्षिक बचत (केवल ऊर्जा शुल्क)",
      payback: "अनुमानित साधारण पेबैक",
      energyBillLabel: "ऊर्जा-शुल्क अनुमान (पहले → बाद में)",
      fixedChargeLabel: "स्थिर शुल्क (MMFC, ऑफ़सेट नहीं)",
      dutyLabel: "विद्युत शुल्क (ड्यूटी) व अधिभार",
      rebatesLabel: "छूट व समायोजन",
      energyOnlyNote: "केवल ऊर्जा-शुल्क ऑफ़सेट — यह सटीक कुल बिजली बिल या गारंटीकृत बचत नहीं है।",
      alternativesTitle: "सोलर आकार विकल्प तुलना",
      smallerOpt: "छोटा विकल्प",
      recommendedOpt: "अनुशंसित",
      largerOpt: "बड़ा विकल्प",
      whyHeading: "यह सिस्टम क्यों अनुशंसित है?",
      editBtn: "मूल्यांकन संपादित करें",
      simBtn: "सिम्युलेटर में तुलना",
      reportBtn: "रिपोर्ट सहेजें व डाउनलोड",
      askAiBtn: "AI से समझें",
      journeyCtaTitle: "क्या आप रूफटॉप सोलर लगाने के लिए तैयार हैं?",
      journeyCtaDesc: "दस्तावेज़, आधिकारिक पोर्टल, DISCOM निरीक्षण और सब्सिडी ट्रैकिंग के लिए 6-चरणीय यात्रा देखें।",
      journeyCtaBtn: "मेरी सोलर यात्रा शुरू करें",
      tabSeasonal: "मौसमी उत्पादन",
      tabSlabs: "OERC स्लैब",
      tabLifecycle: "25-वर्ष मूल्य व EMI",
      tabSubsidy: "सब्सिडी नियम",
      valErrBill: "कम से कम ₹100 का मासिक बिजली बिल दर्ज करें।",
      valErrUsage: "10 से 20,000 kWh के बीच मासिक खपत दर्ज करें।",
      valErrRate: "सकारात्मक कस्टम फ्लैट दर (> 0 ₹/kWh) दर्ज करें।",
      valErrRoof: "कम से कम 50 sq ft छत क्षेत्र दर्ज करें।",
      policyAlert: "नीति सत्यापन सूचना",
    },
    navigator: {
      title: "सोलर अपनाने की यात्रा",
      subtitle: "तैयारी से लेकर इंस्टॉलेशन, नेट मीटरिंग और सब्सिडी प्रक्रिया तक 6 चरणों की चेकलिस्ट।",
      badge: "6-चरणीय मार्गदर्शन",
      readinessTitle: "तैयारी पूर्णता स्तर",
      readinessDisclaimer: "यह केवल स्वयं-दर्ज चेकलिस्ट संकेतक है — ML संभावना, सरकारी सत्यापन या लाइव ट्रैकिंग नहीं।",
      completedStages: "पूर्ण चरण",
      linkedSystem: "लिंक किया गया सिस्टम",
      lastSaved: "अंतिम सहेजा",
      unsaved: "असहेजा",
      nextAction: "अगला अनुशंसित कदम",
      reviewAdvisor: "सलाहकार देखें",
      checklistTitle: "इंटरएक्टिव चेकलिस्ट",
      docsTitle: "आवश्यक दस्तावेज़",
      notesLabel: "चरण नोट्स",
      notesPlaceholder: "वेंडर कोटेशन, DISCOM संदर्भ संख्या या प्रश्न लिखें...",
      knowledgeBtn: "संबंधित ज्ञान केंद्र देखें",
      saveStageBtn: "चरण परिवर्तन सहेजें",
      saveProgress: "प्रगति सहेजें",
      resetChecklist: "चेकलिस्ट रीसेट",
      readinessReportBtn: "तैयारी रिपोर्ट",
      savedToast: "प्रगति सहेजी गई।",
      resetToast: "चेकलिस्ट रीसेट की गई।",
      tagGuidance: "मार्गदर्शन",
      tagUserRecorded: "उपयोगकर्ता-दर्ज",
      tagNoLive: "लाइव ट्रैकिंग नहीं",
    },
    copilot: {
      title: "सोलर AI सहायक",
      subtitle: "सक्रिय नीति रजिस्ट्री और TF-IDF खोज पर आधारित नियम-आधारित सहायक (स्वायत्त एजेंट नहीं)।",
      newChat: "नई चैट",
      searchSessions: "चैट खोजें...",
      noSessions: "अभी कोई सहेजी गई चैट नहीं।",
      welcomeTitle: "आपका सोलर इंटेलिजेंस सहायक",
      welcomeDesc: "सोलर आकार, OERC FY 2026–27 स्लैब, PM सूर्य घर CFA, पेबैक, यात्रा चरण या ML सटीकता पूछें।",
      placeholder: "पूछें: 350 sqft छत, 400 यूनिट — आकार, बचत व सब्सिडी?",
      send: "भेजें",
      contextTitle: "सक्रिय मूल्यांकन संदर्भ",
      noAdvisorLoaded: "अभी कोई घरेलू मूल्यांकन लोड नहीं है।",
      loadAdvisorLink: "सलाहकार चलाएँ →",
      disclaimer: "केवल पठन-सहायक — पोर्टल आवेदन स्वतः नहीं भेजता और न ही नकली दरें बनाता है।",
      clearHistory: "साफ़ करें",
      sourcesLabel: "स्रोत व संदर्भ",
      helpful: "उपयोगी",
      notHelpful: "अनुपयोगी",
      prompts: [
        "मेरी 350 sqft छत और 400 यूनिट खपत है — आकार, बचत और सब्सिडी बताएं?",
        "OERC FY 2026–27 घरेलू स्लैब और स्थिर शुल्क समझाएँ।",
        "6-चरणीय सोलर यात्रा मार्गदर्शक के चरण बताएँ।",
        "v3 ML मॉडल की सटीकता (WAPE) और सीमाएँ क्या हैं?",
        "ओडिशा DISCOM सोलर रोलआउट निष्कर्ष दिखाएँ।",
      ],
    },
    ml: {
      title: "मशीन लर्निंग प्रयोगशाला",
      subtitle: "डेटा गुणवत्ता, बेसलाइन और v3 मॉडल तुलना, सिंगल/बैच CSV पूर्वानुमान और मॉनिटरिंग।",
      tabDataset: "डेटासेट अवलोकन",
      tabPerformance: "मॉडल प्रदर्शन",
      tabExplorer: "पूर्वानुमान एक्सप्लोरर",
      tabMonitoring: "मॉडल मॉनिटरिंग",
      schemaTitle: "डेटासेट स्कीमा व रिक्त मान",
      leaderboardTitle: "मॉडल और बेसलाइन तुलना (WAPE / MAE / R²)",
      scatterTitle: "वास्तविक बनाम अनुमानित (val/)",
      errorHistTitle: "त्रुटि वितरण (kWh)",
      monthlyTitle: "मासिक वास्तविक बनाम अनुमानित (MWh)",
      importanceTitle: "वैश्विक फ़ीचर महत्व (शीर्ष 15)",
      singleScorerTitle: "एकल बिलिंग-अवधि पूर्वानुमान",
      batchCsvTitle: "बैच CSV स्कोरिंग (सुरक्षित स्ट्रीमिंग जाँच)",
      runPrediction: "पूर्वानुमान चलाएँ",
      uploadCsv: "CSV अपलोड व स्कोर",
      intervalNote: "P10–P90 बैंड अनुभवजन्य अनिश्चितता दर्शाते हैं — गारंटी नहीं।",
    },
    explainable: {
      title: "व्याख्यात्मक ML",
      subtitle: "मॉडल पारदर्शिता, वैश्विक फ़ीचर महत्व, त्रुटि सांद्रता और सीमाएँ।",
      disclaimer: "वैश्विक फ़ीचर महत्व कुल डेटासेट प्रवृत्ति दर्शाता है — यह कारण-प्रभाव या प्रति-रिकॉर्ड SHAP नहीं है।",
      globalChartTitle: "वैश्विक फ़ीचर महत्व (शीर्ष 15)",
      weightsTitle: "एन्सेम्बल मॉडल भार",
      inspectorTitle: "इस पूर्वानुमान को क्या प्रभावित किया?",
      inspectorDesc: "गुमनाम वैलिडेशन उपभोक्ता के वास्तविक मीटर डेटा की जाँच करें",
      regimeTitle: "मीटर स्थिति अनुसार त्रुटि (val/)",
      batchLagTitle: "मॉडल मान्यताएँ और बैच-लैग सूचना",
      perRecordLimit: "4-मॉडल मिश्रण के लिए प्रति-बिल सटीक SHAP उपलब्ध नहीं है।",
    },
    discom: {
      title: "DISCOM विश्लेषण",
      subtitle: "ओडिशा के 5 विद्युत सर्कल का गुमनाम विश्लेषण (केवल मौजूदा सोलर उपभोक्ता)।",
      allCircles: "सभी सर्कल",
      activeOnly: "केवल सक्रिय सोलर",
      mapTitle: "ओडिशा 5-सर्कल आरेखीय दृश्य",
      mapMissingNotice: "भौगोलिक पारदर्शिता: डेटासेट में जिला GeoJSON सीमाएँ नहीं हैं; यह आरेख केवल विद्युत सर्कल दिखाता है।",
      anomalyTitle: "गुमनाम विसंगति जाँच सूची",
      qualityTitle: "फ़ील्ड पूर्णता और डेटा गुणवत्ता",
      scopeNotice: "डेटासेट में केवल मौजूदा सोलर उपभोक्ता हैं — गैर-सोलर उपभोक्ता या GPS नहीं।",
      kpiSelfConsumed: "अनुमानित स्व-उपयोग",
    },
    simulator: {
      title: "व्हाट-इफ सिम्युलेटर",
      subtitle: "सक्रिय नीति रजिस्ट्री नियमों से विभिन्न सोलर परिदृश्यों की तुलना करें।",
      badge: "सिम्युलेशन · केवल अनुमान",
      resetAll: "सभी रीसेट",
      scenariosTitle: "परिदृश्य",
      scenarioName: "परिदृश्य नाम",
      capacity: "सिस्टम क्षमता",
      monthlyUsage: "मासिक उपयोग",
      yieldAssumption: "उत्पादन अनुमान",
      installedCost: "स्थापना लागत",
      tariffMode: "टैरिफ मोड",
      compareAll: "सभी की तुलना",
      savedTitle: "SQLite में सहेजे गए",
      savedEmpty: "परिदृश्य सहेजने के लिए ऊपर Save बटन दबाएँ।",
      annualSavingsChart: "अनुमानित वार्षिक ऊर्जा-शुल्क बचत (₹)",
      paybackChart: "अनुमानित साधारण पेबैक (वर्ष)",
      sensitivityTitle: "पेबैक संवेदनशीलता विश्लेषण",
      energyOnlyNote: "अनुमान केवल ऊर्जा-शुल्क ऑफ़सेट के लिए हैं (स्थिर MMFC, ड्यूटी और छूट शामिल नहीं) — गारंटी नहीं।",
    },
    knowledge: {
      title: "सोलर ज्ञान केंद्र",
      subtitle: "स्रोत-सत्यापित नीतियाँ, OERC FY 2026–27 टैरिफ, नेट मीटरिंग और रखरखाव मार्गदर्शिका।",
      searchPlaceholder: "PM सूर्य घर, OERC स्लैब, नेट मीटरिंग, CO₂ खोजें...",
      allCategories: "सभी श्रेणियाँ",
      emptyTitle: "कोई दस्तावेज़ नहीं मिला",
      emptyDesc: "खोज शब्द बदलें या 'सभी श्रेणियाँ' चुनें।",
      resetFilters: "फ़िल्टर रीसेट",
      verifiedPoints: "मुख्य सत्यापित बिंदु",
      openSource: "आधिकारिक स्रोत खोलें",
    },
    reports: {
      title: "रिपोर्ट्स व निर्यात",
      subtitle: "सक्रिय गणनाओं से प्रिंट-तैयार HTML/PDF और CSV रिपोर्ट बनाएँ।",
      configureTitle: "रिपोर्ट कॉन्फ़िगर करें",
      customTitleLabel: "कस्टम शीर्षक",
      generateBtn: "रिपोर्ट बनाएँ व सहेजें",
      emptyTitle: "अभी कोई रिपोर्ट नहीं बनी",
      emptyDesc: "ऊपर एक श्रेणी चुनें और रिपोर्ट बनाएँ बटन दबाएँ।",
      includedNote: "ब्रांडेड हेडर, तालिकाएँ, मॉडल संस्करण (v3), सक्रिय नीति आधार और ऊर्जा-शुल्क सूचना शामिल।",
      cats: {
        household: { title: "घरेलू मूल्यांकन", desc: "सलाहकार इनपुट, बिल विवरण, CFA व पेबैक।" },
        readiness: { title: "सोलर तैयारी", desc: "6-चरणीय चेकलिस्ट पूर्णता व अगला कदम।" },
        scenario: { title: "परिदृश्य तुलना", desc: "विभिन्न सोलर आकारों की तुलना।" },
        model: { title: "ML मूल्यांकन", desc: "बेसलाइन, v3 WAPE, MAE व R²।" },
        discom: { title: "DISCOM विश्लेषण", desc: "गुमनाम सर्कल उत्पादन व निर्यात।" },
        prediction: { title: "पूर्वानुमान विश्लेषण", desc: "P10–P90 बैंड सहित एकल ML परिणाम।" },
      },
    },
    admin: {
      title: "प्रशासन व सिस्टम स्वास्थ्य",
      subtitle: "सेवा तैयारी, संस्करणित नीति रजिस्ट्री, ज्ञान सत्यापन और RBAC लॉग्स।",
      tabHealth: "सिस्टम तैयारी",
      tabPolicies: "नीति रजिस्ट्री",
      tabKnowledge: "ज्ञान स्थिति",
      tabLogs: "टेलीमेट्री व लॉग्स",
      tabLogsLocked: "लॉग्स (केवल एडमिन)",
      readinessMatrix: "निर्भरता तैयारी मैट्रिक्स (/api/ready)",
      protectedControls: "सुरक्षित एडमिन नियंत्रण",
      policyTitle: "संस्करणित नीति, टैरिफ व सब्सिडी रजिस्ट्री",
      policySub: "सलाहकार, सहायक, मार्गदर्शक व रिपोर्ट्स का एकमात्र स्रोत (draft → under_review → verified → published)।",
      auditTitle: "नीति ऑडिट लॉग",
      knowledgeStatus: "ज्ञान केंद्र दस्तावेज़ स्थिति",
      logsLockedTitle: "संचालन लॉग सुरक्षित हैं (एडमिन अनुमति आवश्यक)",
      logsLockedDesc: "सत्यापित एडमिन ईमेल या टोकन के बिना विस्तृत अनुरोध/त्रुटि लॉग छिपे रहते हैं।",
      reloadCache: "मेट्रिक्स कैश रीलोड",
      recentReqs: "हाल के API अनुरोध",
      recentErrs: "हाल की त्रुटियाँ",
      noErrors: "SQLite में कोई बैकएंड त्रुटि दर्ज नहीं।",
      approvePrompt: "समीक्षा / अनुमोदन टिप्पणी दर्ज करें (verified या published हेतु अनिवार्य):",
    },
    searchPlaceholder: "पेज, नीतियाँ और कार्य खोजें...",
    statusReady: "सिस्टम तैयार",
    statusOfflineAi: "तैयार (ऑफ़लाइन AI)",
    statusDegraded: "अपूर्ण",
    statusChecking: "जाँच जारी...",
    privacyTitle: "डेटा सुरक्षा",
    privacyBody: "स्थानीय डेटासेट · गुमनाम ID · ML अनुमान और कैलकुलेटर अलग।",
  },
  or: {
    appName: "ସୋଲାରସାଥୀ",
    appSubtitle: "ଛାତ ଉପର ସୌର ବିଶ୍ଳେଷଣ",
    hackathonTag: "ଓଡ଼ିଶା ଶକ୍ତି ନବସୃଜନ ହ୍ୟାକାଥନ୍ ୨୦୨୭",
    problemTag: "ସମସ୍ୟା ୫",
    groups: {
      Workspace: "କାର୍ଯ୍ୟକ୍ଷେତ୍ର",
      Intelligence: "ବିଶ୍ଳେଷଣ",
      Resources: "ସମ୍ବଳ",
      Administration: "ପ୍ରଶାସନ",
    },
    nav: {
      command: "କମାଣ୍ଡ ସେଣ୍ଟର",
      advisor: "ଘରୋଇ ସୌର ପରାମର୍ଶ",
      copilot: "ସୌର AI ସହାୟକ",
      navigator: "ସୌର ଯାତ୍ରା ମାର୍ଗଦର୍ଶକ",
      ml: "ML ଲ୍ୟାବ୍",
      discom: "DISCOM ବିଶ୍ଳେଷଣ",
      simulator: "ସିମୁଲେଟର୍",
      explainable: "ବ୍ୟାଖ୍ୟାତ୍ମକ ML",
      knowledge: "ଜ୍ଞାନ କେନ୍ଦ୍ର",
      reports: "ରିପୋର୍ଟ",
      admin: "ସିଷ୍ଟମ ସ୍ୱାସ୍ଥ୍ୟ",
    },
    common: {
      refresh: "ରିଫ୍ରେସ୍",
      exportCsv: "CSV ଡାଉନଲୋଡ୍",
      reset: "ରିସେଟ୍",
      save: "ସେଭ୍",
      back: "ପଛକୁ",
      next: "ଆଗକୁ ବଢ଼ନ୍ତୁ",
      loading: "ତଥ୍ୟ ଲୋଡ୍ ହେଉଛି...",
      retry: "ପୁଣି ଚେଷ୍ଟା କରନ୍ତୁ",
      signIn: "ସାଇନ୍ ଇନ୍",
      signOut: "ସାଇନ୍ ଆଉଟ୍",
      search: "ଖୋଜନ୍ତୁ...",
      print: "ପ୍ରିଣ୍ଟ",
      copy: "କପି",
      delete: "ହଟାନ୍ତୁ",
      close: "ବନ୍ଦ କରନ୍ତୁ",
      all: "ସମସ୍ତ",
      estimateBadge: "ଇଞ୍ଜିନିୟରିଂ ଆକଳନ",
      actualBadge: "ବାସ୍ତବ ତଥ୍ୟ",
      mlBadge: "ML ପୂର୍ବାନୁମାନ",
      aiBadge: "ଆଧାରିତ AI",
      available: "ଉପଲବ୍ଧ",
      warning: "ସତର୍କତା",
      unavailable: "ଅନୁପଲବ୍ଧ",
      copied: "କ୍ଲିପବୋର୍ଡରେ କପି ହେଲା।",
    },
    hero: {
      badge: "ଓଡ଼ିଶା ଛାତ ଉପର ସୌର ପ୍ଲାଟଫର୍ମ · ସମସ୍ୟା ୫",
      title: "ସୌର ଶକ୍ତି ବୁଝନ୍ତୁ। ସଠିକ୍ ଶକ୍ତି ନିଷ୍ପତ୍ତି ନିଅନ୍ତୁ।",
      subtitle:
        "ସୌର ଉତ୍ପାଦନ ପୂର୍ବାନୁମାନ, ସକ୍ରିୟ OERC FY 2026–27 ସ୍ଲାବ୍, PM ସୂର୍ଯ୍ୟ ଘର ସବସିଡି ଏବଂ DISCOM ବିଶ୍ଳେଷଣ ଗୋଟିଏ ସ୍ଥାନରେ।",
      ctaPrimary: "ସୌର ମୂଲ୍ୟାଙ୍କନ ଆରମ୍ଭ କରନ୍ତୁ",
      ctaSecondary: "ବିଶ୍ଳେଷଣ ଦେଖନ୍ତୁ",
    },
    command: {
      subtitle: "ଛାତ ଉପର ସୌର ତଥ୍ୟ, ଘରୋଇ ସମ୍ଭାବନା ଓ ML ମଡେଲ୍ ପ୍ରଦର୍ଶନର କେନ୍ଦ୍ରୀୟ ଦୃଶ୍ୟ।",
      kpiConsumers: "ବିଶ୍ଳେଷିତ ଗ୍ରାହକ",
      kpiGen: "ଲେବଲ୍ ଉତ୍ପାଦନ",
      kpiError: "ଭାଲିଡେସନ୍ WAPE",
      kpiReadiness: "ମଡେଲ୍ ସ୍ଥିତି",
      kpiRecords: "ମୋଟ୍ ବିଲ୍ ରେକର୍ଡ",
      chartTrend: "ମାସିକ ସୌର ଉତ୍ପାଦନ ଓ ରପ୍ତାନି",
      chartDist: "ସକ୍ରିୟ ବିଲ୍ ଉତ୍ପାଦନ ବଣ୍ଟନ",
      insightsTitle: "ସୌର ବିଶ୍ଳେଷଣ",
      statusTitle: "ସିଷ୍ଟମ ପ୍ରସ୍ତୁତି",
      emptyData: "ଡାଟାସେଟ୍ ଫାଇଲ୍ ଉପଲବ୍ଧ ନାହିଁ। statement_5/ Parquet ଡାଟା ସେଟ୍ କରନ୍ତୁ।",
    },
    advisor: {
      title: "ଆପଣଙ୍କ ଛାତ ଉପର ସୌର ପରାମର୍ଶଦାତା",
      subtitle: "ଆପଣଙ୍କ ଘର ପାଇଁ ଉପଯୁକ୍ତ ସୌର ସିଷ୍ଟମ ଓ ଆନୁମାନିକ ସଞ୍ଚୟ ବୁଝନ୍ତୁ।",
      stepOf: "ସୋପାନ",
      complete: "ସମ୍ପୂର୍ଣ୍ଣ",
      disclaimer:
        "ସମସ୍ତ ଆକାର, ଉତ୍ପାଦନ, ଶକ୍ତି-ଶୁଳ୍କ, ସବସିଡି ଓ ପେବ୍ୟାକ୍ ଫଳାଫଳ ସକ୍ରିୟ ନୀତି ରେଜିଷ୍ଟ୍ରି ଉପରେ ଆଧାରିତ ଆନୁମାନିକ ହିସାବ — ML ପୂର୍ବାନୁମାନ, ସମ୍ପୂର୍ଣ୍ଣ ବିଲ୍ କିମ୍ବା ଗ୍ୟାରେଣ୍ଟି ନୁହେଁ।",
      steps: ["ଘରୋଇ ବିବରଣୀ", "ବିଦ୍ୟୁତ୍ ବ୍ୟବହାର", "ଛାତ ମୂଲ୍ୟାଙ୍କନ", "ସୌର ପସନ୍ଦ", "ଆପଣଙ୍କ ସୁପାରିଶ"],
      stepsShort: ["ବିବରଣୀ", "ବ୍ୟବହାର", "ଛାତ", "ପସନ୍ଦ", "ଫଳାଫଳ"],
      s1Title: "ଘରୋଇ ବିବରଣୀ",
      s1Desc: "ଲାଗୁ ନୀତି ଓ ଗୋପନ ସର୍କଲ ତୁଳନା ପାଇଁ ଓଡ଼ିଶା ସର୍କଲ ଓ ଶ୍ରେଣୀ ବାଛନ୍ତୁ।",
      circleLabel: "ବିଦ୍ୟୁତ୍ ସର୍କଲ / ସ୍ଥାନ",
      categoryLabel: "ଗ୍ରାହକ ଶ୍ରେଣୀ",
      residentialOpt: "ଘରୋଇ (ମଞ୍ଜୁରି ପରେ CFA)",
      commercialOpt: "ବାଣିଜ୍ୟିକ / ଅନ୍ୟ (₹0 CFA)",
      householdLabel: "ଘରର ନାମ (ଇଚ୍ଛାଧୀନ)",
      s2Title: "ବିଦ୍ୟୁତ୍ ବ୍ୟବହାର",
      s2Desc: "ମାସିକ ବିଲ୍, ୟୁନିଟ୍ (kWh), କିମ୍ବା ଉଭୟ ଦିଅନ୍ତୁ।",
      tabUnits: "ୟୁନିଟ୍ (kWh)",
      tabBill: "ବିଲ୍ (₹)",
      tabBoth: "ଉଭୟ",
      usageLabel: "ମାସିକ ବ୍ୟବହାର",
      billLabel: "ମାସିକ ବିଦ୍ୟୁତ୍ ବିଲ୍",
      sanctionedLoadLabel: "ଅନୁମୋଦିତ ଲୋଡ୍ (ଇଚ୍ଛାଧୀନ, MMFC)",
      tariffModeLabel: "ଟାରିଫ୍ ମୋଡ୍",
      oercOpt: "OERC FY 2026–27 4-ସ୍ଲାବ୍ (ରେଜିଷ୍ଟ୍ରି)",
      flatOpt: "କଷ୍ଟମ୍ ଫ୍ଲାଟ୍ ଦର",
      flatRateLabel: "କଷ୍ଟମ୍ ଫ୍ଲାଟ୍ ଦର",
      billNote:
        "ବିଦ୍ୟୁତ୍ ବିଲ୍‌ରେ ଶକ୍ତି ଶୁଳ୍କ, ସ୍ଥିର ଶୁଳ୍କ (MMFC: ₹20/kW/ମାସ), ବିଦ୍ୟୁତ୍ ଡ୍ୟୁଟି ଓ ରିହାତି ଥାଏ। ସୌର କେବଳ ଶକ୍ତି ଶୁଳ୍କ କମାଏ — ସ୍ଥିର ଶୁଳ୍କ ନୁହେଁ।",
      s3Title: "ଛାତ ମୂଲ୍ୟାଙ୍କନ",
      s3Desc: "ଛାୟା-ମୁକ୍ତ ଛାତ କ୍ଷେତ୍ର କ୍ଷମତା ନିର୍ଣ୍ଣୟ କରେ (~100 sq ft / kW ନିୟମ)।",
      roofAreaLabel: "ଉପଲବ୍ଧ ଛାତ କ୍ଷେତ୍ର",
      roofTypeLabel: "ଛାତ ପ୍ରକାର",
      shadingLabel: "ଛାୟା ସ୍ଥିତି",
      orientationLabel: "ଦିଗ",
      s4Title: "ସୌର ପସନ୍ଦ",
      s4Desc: "କ୍ଷମତା, ବଜେଟ୍ ଓ ଲକ୍ଷ୍ୟ ବାଛନ୍ତୁ।",
      proposedCapLabel: "ପ୍ରସ୍ତାବିତ ସୌର କ୍ଷମତା",
      goalLabel: "ମୁଖ୍ୟ ଲକ୍ଷ୍ୟ",
      budgetLabel: "ଆନୁମାନିକ ବଜେଟ୍",
      systemTypeLabel: "ସିଷ୍ଟମ ପ୍ରକାର",
      generateBtn: "ସୁପାରିଶ ପ୍ରସ୍ତୁତ କରନ୍ତୁ",
      finTitle: "ଆର୍ଥିକ ଓ ବିଲ୍ ବିବରଣୀ",
      grossCost: "ମୋଟ୍ ଆନୁମାନିକ ମୂଲ୍ୟ",
      cfaSubsidy: "PM ସୂର୍ଯ୍ୟ ଘର CFA (ରେଜିଷ୍ଟ୍ରି)",
      netCost: "ନିଟ୍ ସିଷ୍ଟମ ମୂଲ୍ୟ",
      monthlySavings: "ଆନୁମାନିକ ମାସିକ ସଞ୍ଚୟ (ଶକ୍ତି ଶୁଳ୍କ)",
      yearlySavings: "ଆନୁମାନିକ ବାର୍ଷିକ ସଞ୍ଚୟ (ଶକ୍ତି ଶୁଳ୍କ)",
      payback: "ଆନୁମାନିକ ପେବ୍ୟାକ୍",
      energyBillLabel: "ଶକ୍ତି-ଶୁଳ୍କ ଆକଳନ (ପୂର୍ବ → ପରେ)",
      fixedChargeLabel: "ସ୍ଥିର ଶୁଳ୍କ (MMFC, ଅଫ୍‌ସେଟ୍ ନୁହେଁ)",
      dutyLabel: "ବିଦ୍ୟୁତ୍ ଡ୍ୟୁଟି ଓ ଅତିରିକ୍ତ ଶୁଳ୍କ",
      rebatesLabel: "ରିହାତି ଓ ସମାୟୋଜନ",
      energyOnlyNote: "କେବଳ ଶକ୍ତି-ଶୁଳ୍କ ଅଫ୍‌ସେଟ୍ — ସଠିକ୍ ସମ୍ପୂର୍ଣ୍ଣ ବିଲ୍ କିମ୍ବା ଗ୍ୟାରେଣ୍ଟି ନୁହେଁ।",
      alternativesTitle: "ସିଷ୍ଟମ ବିକଳ୍ପ ତୁଳନା",
      smallerOpt: "ଛୋଟ ବିକଳ୍ପ",
      recommendedOpt: "ସୁପାରିଶ",
      largerOpt: "ବଡ଼ ବିକଳ୍ପ",
      whyHeading: "ଏହି ସିଷ୍ଟମ କାହିଁକି ସୁପାରିଶ କରାଯାଇଛି?",
      editBtn: "ସମ୍ପାଦନ କରନ୍ତୁ",
      simBtn: "ସିମୁଲେଟର୍‌ରେ ତୁଳନା",
      reportBtn: "ରିପୋର୍ଟ ସେଭ୍ ଓ ଡାଉନଲୋଡ୍",
      askAiBtn: "AI କୁ ପଚାରନ୍ତୁ",
      journeyCtaTitle: "ଛାତ ଉପର ସୌର ଆଡକୁ ଆଗେଇବାକୁ ପ୍ରସ୍ତୁତ କି?",
      journeyCtaDesc: "କାଗଜପତ୍ର, ସରକାରୀ ପୋର୍ଟାଲ୍, DISCOM ଯାଞ୍ଚ ଓ ସବସିଡି ପାଇଁ ୬-ସୋପାନ ଯାତ୍ରା ଦେଖନ୍ତୁ।",
      journeyCtaBtn: "ମୋ ସୌର ଯାତ୍ରା ଆରମ୍ଭ କରନ୍ତୁ",
      tabSeasonal: "ଋତୁକାଳୀନ ଉତ୍ପାଦନ",
      tabSlabs: "OERC ସ୍ଲାବ୍",
      tabLifecycle: "୨୫-ବର୍ଷ ମୂଲ୍ୟ ଓ EMI",
      tabSubsidy: "ସବସିଡି ନିୟମ",
      valErrBill: "କମ୍‌ରେ କମ୍ ₹100 ମାସିକ ବିଲ୍ ଦିଅନ୍ତୁ।",
      valErrUsage: "10 ରୁ 20,000 kWh ମଧ୍ୟରେ ମାସିକ ବ୍ୟବହାର ଦିଅନ୍ତୁ।",
      valErrRate: "ସକାରାତ୍ମକ କଷ୍ଟମ୍ ଫ୍ଲାଟ୍ ଦର (> 0 ₹/kWh) ଦିଅନ୍ତୁ।",
      valErrRoof: "କମ୍‌ରେ କମ୍ 50 sq ft ଛାତ କ୍ଷେତ୍ର ଦିଅନ୍ତୁ।",
      policyAlert: "ନୀତି ଯାଞ୍ଚ ସୂଚନା",
    },
    navigator: {
      title: "ସୌର ଯାତ୍ରା ମାର୍ଗଦର୍ଶକ",
      subtitle: "ପ୍ରସ୍ତୁତିରୁ ଆରମ୍ଭ କରି ଇନଷ୍ଟଲେସନ୍ ଓ ସବସିଡି ପର୍ଯ୍ୟନ୍ତ ୬ଟି ସୋପାନର ମାର୍ଗଦର୍ଶନ।",
      badge: "୬-ସୋପାନ ମାର୍ଗଦର୍ଶନ",
      readinessTitle: "ପ୍ରସ୍ତୁତି ସମ୍ପୂର୍ଣ୍ଣତା",
      readinessDisclaimer: "ଏହା କେବଳ ନିଜେ-ଲେଖା ଚେକଲିଷ୍ଟ — ML ସମ୍ଭାବନା, ସରକାରୀ ଯାଞ୍ଚ ବା ଲାଇଭ୍ ଟ୍ରାକିଂ ନୁହେଁ।",
      completedStages: "ସମ୍ପୂର୍ଣ୍ଣ ସୋପାନ",
      linkedSystem: "ସଂଯୁକ୍ତ ସିଷ୍ଟମ",
      lastSaved: "ଶେଷ ସେଭ୍",
      unsaved: "ସେଭ୍ ହୋଇନାହିଁ",
      nextAction: "ପରବର୍ତ୍ତୀ ପଦକ୍ଷେପ",
      reviewAdvisor: "ପରାମର୍ଶ ଦେଖନ୍ତୁ",
      checklistTitle: "ଚେକଲିଷ୍ଟ",
      docsTitle: "ଦରକାରୀ କାଗଜପତ୍ର",
      notesLabel: "ଆପଣଙ୍କ ନୋଟ୍",
      notesPlaceholder: "ଭେଣ୍ଡର କୋଟେସନ୍, DISCOM ରେଫରେନ୍ସ ନମ୍ବର ଲେଖନ୍ତୁ...",
      knowledgeBtn: "ଜ୍ଞାନ କେନ୍ଦ୍ର ଦେଖନ୍ତୁ",
      saveStageBtn: "ପରିବର୍ତ୍ତନ ସେଭ୍ କରନ୍ତୁ",
      saveProgress: "ଅଗ୍ରଗତି ସେଭ୍ କରନ୍ତୁ",
      resetChecklist: "ରିସେଟ୍ କରନ୍ତୁ",
      readinessReportBtn: "ପ୍ରସ୍ତୁତି ରିପୋର୍ଟ",
      savedToast: "ଅଗ୍ରଗତି ସେଭ୍ ହେଲା।",
      resetToast: "ଚେକଲିଷ୍ଟ ରିସେଟ୍ ହେଲା।",
      tagGuidance: "ମାର୍ଗଦର୍ଶନ",
      tagUserRecorded: "ନିଜେ-ଲେଖା",
      tagNoLive: "ଲାଇଭ୍ ଟ୍ରାକିଂ ନାହିଁ",
    },
    copilot: {
      title: "ସୌର AI ସହାୟକ",
      subtitle: "ସକ୍ରିୟ ନୀତି ରେଜିଷ୍ଟ୍ରି ଓ TF-IDF ଉପରେ ଆଧାରିତ ନିୟମ-ଆଧାରିତ ସହାୟକ (ସ୍ୱୟଂଚାଳିତ ଏଜେଣ୍ଟ ନୁହେଁ)।",
      newChat: "ନୂଆ ଚାଟ୍",
      searchSessions: "ଚାଟ୍ ଖୋଜନ୍ତୁ...",
      noSessions: "ଏପର୍ଯ୍ୟନ୍ତ କୌଣସି ଚାଟ୍ ନାହିଁ।",
      welcomeTitle: "ଆପଣଙ୍କ ସୌର ସହାୟକ",
      welcomeDesc: "ସୌର ଆକାର, OERC FY 2026–27 ସ୍ଲାବ୍, PM ସୂର୍ଯ୍ୟ ଘର CFA, ପେବ୍ୟାକ୍ ବା ML ସଠିକତା ପଚାରନ୍ତୁ।",
      placeholder: "ପଚାରନ୍ତୁ: 350 sqft ଛାତ, 400 ୟୁନିଟ୍ — ଆକାର, ସଞ୍ଚୟ ଓ ସବସିଡି?",
      send: "ପଠାନ୍ତୁ",
      contextTitle: "ସକ୍ରିୟ ମୂଲ୍ୟାଙ୍କନ ସନ୍ଦର୍ଭ",
      noAdvisorLoaded: "କୌଣସି ମୂଲ୍ୟାଙ୍କନ ଲୋଡ୍ ହୋଇନାହିଁ।",
      loadAdvisorLink: "ପରାମର୍ଶ ଚଲାନ୍ତୁ →",
      disclaimer: "କେବଳ ମାର୍ଗଦର୍ଶନ — ଆପ୍ଲିକେସନ୍ ଆପେ ଦାଖଲ କରେ ନାହିଁ।",
      clearHistory: "ସଫା",
      sourcesLabel: "ଉତ୍ସ ଓ ଆଧାର",
      helpful: "ଉପଯୋଗୀ",
      notHelpful: "ଅନୁପଯୋଗୀ",
      prompts: [
        "ମୋର 350 sqft ଛାତ ଓ 400 ୟୁନିଟ୍ ବ୍ୟବହାର — ଆକାର, ସଞ୍ଚୟ ଓ ସବସିଡି କୁହନ୍ତୁ?",
        "OERC FY 2026–27 ସ୍ଲାବ୍ ଓ ସ୍ଥିର ଶୁଳ୍କ ବୁଝାନ୍ତୁ।",
        "୬-ସୋପାନ ସୌର ଯାତ୍ରା ବିଷୟରେ କୁହନ୍ତୁ।",
        "v3 ML ମଡେଲ୍ WAPE ସଠିକତା କେତେ?",
        "ଓଡ଼ିଶା DISCOM ସୌର ତଥ୍ୟ ଦେଖାନ୍ତୁ।",
      ],
    },
    ml: {
      title: "ML ଲ୍ୟାବ୍",
      subtitle: "ଡାଟା ଗୁଣବତ୍ତା, ବେସ୍‌ଲାଇନ୍ ଓ v3 ମଡେଲ୍ ତୁଳନା, CSV ପୂର୍ବାନୁମାନ ଓ ମନିଟରିଂ।",
      tabDataset: "ଡାଟାସେଟ୍ ବିବରଣୀ",
      tabPerformance: "ମଡେଲ୍ ପ୍ରଦର୍ଶନ",
      tabExplorer: "ପୂର୍ବାନୁମାନ",
      tabMonitoring: "ମନିଟରିଂ",
      schemaTitle: "ଡାଟାସେଟ୍ ସ୍କିମା",
      leaderboardTitle: "ମଡେଲ୍ ତୁଳନା (WAPE / MAE / R²)",
      scatterTitle: "ବାସ୍ତବ ବନାମ ପୂର୍ବାନୁମାନ (val/)",
      errorHistTitle: "ତ୍ରୁଟି ବଣ୍ଟନ (kWh)",
      monthlyTitle: "ମାସିକ ବାସ୍ତବ ବନାମ ପୂର୍ବାନୁମାନ (MWh)",
      importanceTitle: "ଫିଚର ଗୁରୁତ୍ୱ (ଶୀର୍ଷ 15)",
      singleScorerTitle: "ଏକକ ବିଲ୍ ପୂର୍ବାନୁମାନ",
      batchCsvTitle: "ବ୍ୟାଚ୍ CSV ସ୍କୋରିଂ",
      runPrediction: "ପୂର୍ବାନୁମାନ କରନ୍ତୁ",
      uploadCsv: "CSV ଅପଲୋଡ୍ ଓ ସ୍କୋର୍",
      intervalNote: "P10–P90 ବ୍ୟବଧାନ ଅନିଶ୍ଚିତତା ଦେଖାଏ — ଗ୍ୟାରେଣ୍ଟି ନୁହେଁ।",
    },
    explainable: {
      title: "ବ୍ୟାଖ୍ୟାତ୍ମକ ML",
      subtitle: "ମଡେଲ୍ ସ୍ୱଚ୍ଛତା, ଫିଚର ଗୁରୁତ୍ୱ, ତ୍ରୁଟି ବିଶ୍ଳେଷଣ ଓ ସୀମା।",
      disclaimer: "ଫିଚର ଗୁରୁତ୍ୱ ସାମଗ୍ରିକ ପ୍ରବୃତ୍ତି ଦେଖାଏ — କାରଣ-ପ୍ରଭାବ କିମ୍ବା SHAP ନୁହେଁ।",
      globalChartTitle: "ଫିଚର ଗୁରୁତ୍ୱ (ଶୀର୍ଷ 15)",
      weightsTitle: "ଏନସେମ୍ବଲ୍ ଓଜନ",
      inspectorTitle: "ଏହି ପୂର୍ବାନୁମାନକୁ କ’ଣ ପ୍ରଭାବିତ କଲା?",
      inspectorDesc: "ଗୋପନ ଭାଲିଡେସନ୍ ଗ୍ରାହକଙ୍କ ମିଟର ତଥ୍ୟ ଦେଖନ୍ତୁ",
      regimeTitle: "ମିଟର ସ୍ଥିତି ଅନୁଯାୟୀ ତ୍ରୁଟି (val/)",
      batchLagTitle: "ମଡେଲ୍ ଅନୁମାନ ଓ ବ୍ୟାଚ୍-ଲ୍ୟାଗ୍ ସୂଚନା",
      perRecordLimit: "ଏହି 4-ମଡେଲ୍ ମିଶ୍ରଣ ପାଇଁ ପ୍ରତି-ବିଲ୍ SHAP ଉପଲବ୍ଧ ନାହିଁ।",
    },
    discom: {
      title: "DISCOM ବିଶ୍ଳେଷଣ",
      subtitle: "ଓଡ଼ିଶାର ୫ଟି ବିଦ୍ୟୁତ୍ ସର୍କଲର ଗୋପନ ବିଶ୍ଳେଷଣ।",
      allCircles: "ସମସ୍ତ ସର୍କଲ",
      activeOnly: "କେବଳ ସକ୍ରିୟ ସୌର",
      mapTitle: "ଓଡ଼ିଶା ୫-ସର୍କଲ ଚିତ୍ର",
      mapMissingNotice: "ଡାଟାସେଟ୍‌ରେ ଜିଲ୍ଲା GeoJSON ସୀମା ନାହିଁ; ଏହି ଚିତ୍ର କେବଳ ସର୍କଲ ଦେଖାଏ।",
      anomalyTitle: "ଗୋପନ ତ୍ରୁଟି ତାଲିକା",
      qualityTitle: "ଡାଟା ଗୁଣବତ୍ତା",
      scopeNotice: "କେବଳ ବିଦ୍ୟମାନ ସୌର ଗ୍ରାହକ — ଅଣ-ସୌର କିମ୍ବା GPS ତଥ୍ୟ ନାହିଁ।",
      kpiSelfConsumed: "ଆନୁମାନିକ ସ୍ୱ-ବ୍ୟବହାର",
    },
    simulator: {
      title: "ସିମୁଲେଟର୍",
      subtitle: "ସକ୍ରିୟ ନୀତି ରେଜିଷ୍ଟ୍ରି ନିୟମରେ ବିଭିନ୍ନ ବିକଳ୍ପ ତୁଳନା କରନ୍ତୁ।",
      badge: "ଆକଳନ ମାତ୍ର",
      resetAll: "ସବୁ ରିସେଟ୍",
      scenariosTitle: "ବିକଳ୍ପ",
      scenarioName: "ନାମ",
      capacity: "ସିଷ୍ଟମ କ୍ଷମତା",
      monthlyUsage: "ମାସିକ ବ୍ୟବହାର",
      yieldAssumption: "ଉତ୍ପାଦନ ଆକଳନ",
      installedCost: "ସ୍ଥାପନ ମୂଲ୍ୟ",
      tariffMode: "ଟାରିଫ୍ ମୋଡ୍",
      compareAll: "ତୁଳନା କରନ୍ତୁ",
      savedTitle: "SQLite ରେ ସେଭ୍",
      savedEmpty: "ସେଭ୍ କରିବା ପାଇଁ Save ଦବାନ୍ତୁ।",
      annualSavingsChart: "ବାର୍ଷିକ ଶକ୍ତି-ଶୁଳ୍କ ସଞ୍ଚୟ (₹)",
      paybackChart: "ଆନୁମାନିକ ପେବ୍ୟାକ୍ (ବର୍ଷ)",
      sensitivityTitle: "ପେବ୍ୟାକ୍ ସମ୍ବେଦନଶୀଳତା",
      energyOnlyNote: "କେବଳ ଶକ୍ତି-ଶୁଳ୍କ ଅଫ୍‌ସେଟ୍ (MMFC, ଡ୍ୟୁଟି ଓ ରିହାତି ବାଦ) — ଗ୍ୟାରେଣ୍ଟି ନୁହେଁ।",
    },
    knowledge: {
      title: "ଜ୍ଞାନ କେନ୍ଦ୍ର",
      subtitle: "ଯାଞ୍ଚିତ ନୀତି, OERC FY 2026–27 ଟାରିଫ୍ ଓ ନେଟ୍ ମିଟରିଂ ମାର୍ଗଦର୍ଶିକା।",
      searchPlaceholder: "PM ସୂର୍ଯ୍ୟ ଘର, OERC ସ୍ଲାବ୍, CO₂ ଖୋଜନ୍ତୁ...",
      allCategories: "ସମସ୍ତ ଶ୍ରେଣୀ",
      emptyTitle: "କୌଣସି ତଥ୍ୟ ମିଳିଲା ନାହିଁ",
      emptyDesc: "ଅନ୍ୟ ଶବ୍ଦରେ ଖୋଜନ୍ତୁ କିମ୍ବା ସମସ୍ତ ଶ୍ରେଣୀ ବାଛନ୍ତୁ।",
      resetFilters: "ଫିଲ୍ଟର୍ ରିସେଟ୍",
      verifiedPoints: "ମୁଖ୍ୟ ଯାଞ୍ଚିତ ବିନ୍ଦୁ",
      openSource: "ସରକାରୀ ଉତ୍ସ ଖୋଲନ୍ତୁ",
    },
    reports: {
      title: "ରିପୋର୍ଟ ଓ ରପ୍ତାନି",
      subtitle: "ସକ୍ରିୟ ହିସାବରୁ HTML/PDF ଓ CSV ରିପୋର୍ଟ ତିଆରି କରନ୍ତୁ।",
      configureTitle: "ରିପୋର୍ଟ ସେଟିଂ",
      customTitleLabel: "କଷ୍ଟମ୍ ଶୀର୍ଷକ",
      generateBtn: "ରିପୋର୍ଟ ତିଆରି ଓ ସେଭ୍",
      emptyTitle: "ଏପର୍ଯ୍ୟନ୍ତ କୌଣସି ରିପୋର୍ଟ ନାହିଁ",
      emptyDesc: "ଏକ ଶ୍ରେଣୀ ବାଛି ରିପୋର୍ଟ ତିଆରି କରନ୍ତୁ।",
      includedNote: "ବ୍ରାଣ୍ଡେଡ୍ ହେଡର୍, ସାରଣୀ, ମଡେଲ୍ ସଂସ୍କରଣ (v3) ଓ ଶକ୍ତି-ଶୁଳ୍କ ସୂଚନା ଅନ୍ତର୍ଭୁକ୍ତ।",
      cats: {
        household: { title: "ଘରୋଇ ମୂଲ୍ୟାଙ୍କନ", desc: "ଇନପୁଟ୍, ବିଲ୍ ବିବରଣୀ, CFA ଓ ପେବ୍ୟାକ୍।" },
        readiness: { title: "ସୌର ପ୍ରସ୍ତୁତି", desc: "୬-ସୋପାନ ଚେକଲିଷ୍ଟ ଓ ପରବର୍ତ୍ତୀ ପଦକ୍ଷେପ।" },
        scenario: { title: "ବିକଳ୍ପ ତୁଳନା", desc: "ବିଭିନ୍ନ ସୌର ଆକାରର ତୁଳନା।" },
        model: { title: "ML ମୂଲ୍ୟାଙ୍କନ", desc: "ବେସ୍‌ଲାଇନ୍, WAPE, MAE ଓ R²।" },
        discom: { title: "DISCOM ବିଶ୍ଳେଷଣ", desc: "ଗୋପନ ସର୍କଲ ଉତ୍ପାଦନ ଓ ରପ୍ତାନି।" },
        prediction: { title: "ପୂର୍ବାନୁମାନ", desc: "P10–P90 ବ୍ୟବଧାନ ସହିତ ଫଳାଫଳ।" },
      },
    },
    admin: {
      title: "ପ୍ରଶାସନ ଓ ସିଷ୍ଟମ ସ୍ୱାସ୍ଥ୍ୟ",
      subtitle: "ସେବା ସ୍ଥିତି, ନୀତି ରେଜିଷ୍ଟ୍ରି ଓ ସୁରକ୍ଷିତ RBAC ଲଗ୍।",
      tabHealth: "ସିଷ୍ଟମ ପ୍ରସ୍ତୁତି",
      tabPolicies: "ନୀତି ରେଜିଷ୍ଟ୍ରି",
      tabKnowledge: "ଜ୍ଞାନ ସ୍ଥିତି",
      tabLogs: "ଲଗ୍ ଓ ଟେଲିମେଟ୍ରି",
      tabLogsLocked: "ଲଗ୍ (କେବଳ ଏଡମିନ୍)",
      readinessMatrix: "ପ୍ରସ୍ତୁତି ମ୍ୟାଟ୍ରିକ୍ସ (/api/ready)",
      protectedControls: "ସୁରକ୍ଷିତ ଏଡମିନ୍ ନିୟନ୍ତ୍ରଣ",
      policyTitle: "ସଂସ୍କରଣିତ ନୀତି ଓ ଟାରିଫ୍ ରେଜିଷ୍ଟ୍ରି",
      policySub: "ସମସ୍ତ ହିସାବର ଏକମାତ୍ର ଉତ୍ସ (draft → under_review → verified → published)।",
      auditTitle: "ନୀତି ଅଡିଟ୍ ଲଗ୍",
      knowledgeStatus: "ଜ୍ଞାନ ଦଲିଲ ସ୍ଥିତି",
      logsLockedTitle: "ଲଗ୍ ସୁରକ୍ଷିତ (ଏଡମିନ୍ ଅନୁମତି ଦରକାର)",
      logsLockedDesc: "ଯାଞ୍ଚିତ ଏଡମିନ୍ ଇମେଲ୍ କିମ୍ବା ଟୋକନ୍ ବିନା ଲଗ୍ ଦେଖାଯାଏ ନାହିଁ।",
      reloadCache: "କ୍ୟାଶ୍ ରିଲୋଡ୍",
      recentReqs: "ସାମ୍ପ୍ରତିକ ଅନୁରୋଧ",
      recentErrs: "ସାମ୍ପ୍ରତିକ ତ୍ରୁଟି",
      noErrors: "SQLite ରେ କୌଣସି ତ୍ରୁଟି ନାହିଁ।",
      approvePrompt: "ମଞ୍ଜୁରି ନୋଟ୍ ଲେଖନ୍ତୁ (verified / published ପାଇଁ ଦରକାର):",
    },
    searchPlaceholder: "ପୃଷ୍ଠା ଓ ଜ୍ଞାନ ଖୋଜନ୍ତୁ...",
    statusReady: "ସିଷ୍ଟମ ପ୍ରସ୍ତୁତ",
    statusOfflineAi: "ପ୍ରସ୍ତୁତ (ଅଫ୍‌ଲାଇନ୍ AI)",
    statusDegraded: "ଆଂଶିକ",
    statusChecking: "ଯାଞ୍ଚ ଚାଲିଛି...",
    privacyTitle: "ତଥ୍ୟ ସୁରକ୍ଷା",
    privacyBody: "ସ୍ଥାନୀୟ ତଥ୍ୟ · ଗୋପନ ପରିଚୟ · ML ଓ ଆକଳନ ଅଲଗା।",
  },
};
