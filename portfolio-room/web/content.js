// Portfolio content, taken from the Astro site (C:\le\astro\portofolio, deployed at drucci-88.github.io/portofolio).
export const SITE = "https://drucci-88.github.io/portofolio/";

export const socials = [
  { label: "GitHub", href: "https://github.com/DRucci-88" },
  { label: "LinkedIn", href: "https://www.linkedin.com/in/norbertus-dewa-rucci/" },
  { label: "Instagram", href: "https://www.instagram.com/ewarucci" },
];

export const sections = {
  home: {
    node: "Click_Home", label: "Home", icon: "\u2615", hint: "the neon sign",
    eyebrow: "Available for web projects",
    title: "Hi, I am Norbertus Dewa Rucci",
    html: `
      <p class="lead">A backend engineer turning complex systems into simple, reliable solutions.</p>
      <p>I design secure APIs, payment workflows, and microservices that power real-world applications at scale.
      I focus on performance, security, and clean architecture.</p>
      <p class="tagline">Build secure. Scale smart.</p>
      <div class="chips">${socials.map(s => `<a class="chip link" href="${s.href}" target="_blank" rel="noreferrer">${s.label}</a>`).join("")}</div>
      <p class="tip">Welcome to my coffee lab. Click anything that glows: the monitor, the bookshelf, the corkboard, the photo, the phone, or brew a cup at the coffee bar.</p>`,
  },
  about: {
    node: "Click_About", label: "About", icon: "\u{1F464}", hint: "the photo on the desk",
    eyebrow: "About me",
    title: "Backend engineer, system thinker, problem solver.",
    html: `
      <img class="portrait" src="./assets/myphoto.jpeg" alt="Norbertus Dewa Rucci" />
      <p>I build backend systems that power real-world applications, from payment gateways and merchant integrations to enterprise platforms.</p>
      <p>My focus is on designing scalable architectures, secure APIs, and reliable data flows that can handle real transactions and real users.
      I enjoy working on complex systems, especially where modern applications need to integrate with legacy infrastructure.</p>
      <div class="stats">
        <div><b>2+ Years</b><span>Building fintech &amp; enterprise systems</span></div>
        <div><b>5+ Systems</b><span>Payment &amp; enterprise platforms</span></div>
        <div><b>Secure APIs</b><span>JWT, HMAC, Webhook integration</span></div>
        <div><b>Microservices</b><span>Architecture &amp; API design</span></div>
      </div>
      <div class="cards3">
        <div><h4>System-oriented</h4><p>Backend systems designed for scalability, reliability, and real-world usage, not just features.</p></div>
        <div><h4>Performance-driven</h4><p>Optimized queries, data flow, and services for large-scale data and high-load systems.</p></div>
        <div><h4>Production-focused</h4><p>Clean, maintainable code, ready for real users, monitoring, and scaling.</p></div>
      </div>`,
  },
  skills: {
    node: "Click_Skills", label: "Skills", icon: "\u{1F4DA}", hint: "the bookshelf",
    eyebrow: "Technical skills",
    title: "Technologies I use to build scalable backend systems.",
    html: `
      <p class="muted">Payment Systems, Merchant Integration, Settlement &amp; Reconciliation, Legacy System Integration</p>
      ${[
        ["Programming Languages", ["JavaScript", "TypeScript", "PHP", "Java"]],
        ["Frameworks", ["NestJS", "React", "Next.js", "Laravel", "Astro", "Spring Boot"]],
        ["Databases", ["PostgreSQL", "MySQL"]],
        ["Architecture & Concepts", ["Microservices", "REST API", "API Security (JWT, HMAC)", "Webhook", "System Integration"]],
        ["Tools & Platform", ["Docker", "Git", "Postman", "Swagger", "WebLogic"]],
      ].map(([t, items], i) => `<div class="shelf"><h4>${t}</h4><div class="chips">${items.map(x => `<span class="chip c${i}">${x}</span>`).join("")}</div></div>`).join("")}`,
  },
  experience: {
    node: "Click_Experience", label: "Experience", icon: "\u{1F4CC}", hint: "the corkboard",
    eyebrow: "Work experience",
    title: "A timeline of steady practice and shipped work.",
    html: `<ol class="timeline">${[
      ["Sep 2024 - Present", "Backend Engineer", "PT Akez Djaja Investama"],
      ["Oct 2023 - Feb 2026", "Software Engineer", "Cranium Indonesia"],
      ["Oct 2022 - Oct 2023", "Management Trainee", "Cranium Indonesia"],
      ["Jan 2022 - Oct 2023", "Full Stack Developer Internship", "Cranium Indonesia"],
      ["Aug 2022 - Dec 2022", "Flutter Developer Intern", "Alterra Academy"],
    ].map(([p, r, c]) => `<li><time>${p}</time><h4>${r}</h4><p>${c}</p></li>`).join("")}</ol>`,
  },
  projects: {
    node: "Click_Projects", label: "Projects", icon: "\u{1F5A5}", hint: "the monitor",
    eyebrow: "Project experience",
    title: "Selected builds with clear goals and measurable outcomes.",
    html: [
      { p: "Manapay", t: "Payment Gateway / Merchant Aggregator", f: true, img: "MANAPAY.png",
        tools: ["NestJS", "Prisma", "PostgreSQL", "Docker", "React"],
        d: "Built a fintech platform enabling merchants to integrate payment services through secure APIs and microservices architecture.",
        g: ["Designed secure API integration using JWT, HMAC, and webhook validation", "Implemented payment workflows (purchase, withdrawal, disbursement, settlement)",
            "Built merchant onboarding system with credential provisioning", "Enabled multi-provider payment integration (QRIS & payout systems)"] },
      { p: "BAIS Web", t: "Legacy System Modernization", img: "BAIS.svg", tools: ["Next.js", "Spring Boot", "WebLogic", "Oracle Tuxedo"],
        d: "Migrated a legacy desktop-based system (Tobesoft XPlatform) into a scalable web-based enterprise platform.",
        g: ["Integrated modern web apps with legacy Tuxedo systems via WebLogic (WTC)", "Designed a service layer bridging HTTP APIs with a legacy string-based protocol",
            "Contributed to scalable architecture for enterprise system modernization"] },
      { p: "PMFTC", t: "High-Performance Reporting System", img: "PMFTC.jpg", tools: ["Laravel", "MySQL"],
        d: "Optimized database queries handling millions of records for an enterprise reporting system.",
        g: ["Reduced query execution time through indexing and query restructuring", "Improved performance for large-scale data processing", "Enhanced reporting efficiency and system reliability"] },
      { p: "Kualiva", t: "Location-Based Merchant Platform", img: "KUALIVA.png", tools: ["NestJS", "Prisma", "PostgreSQL", "MongoDB", "Flutter"],
        d: "Developed a geolocation-based platform for discovering merchants with advanced filtering and user interaction features.",
        g: ["Implemented location-based search (distance, rating, price)", "Built user engagement features (reviews, likes, collections)", "Designed scalable backend using microservices architecture"] },
    ].map(x => `<article class="project${x.f ? " featured" : ""}">
        <img src="${SITE}${x.img}" alt="${x.p} preview" loading="lazy" onerror="this.remove()" />
        <div>${x.f ? `<span class="badge">Featured</span>` : ""}<p class="eyebrow">${x.p}</p><h4>${x.t}</h4><p>${x.d}</p>
        <div class="chips">${x.tools.map(t => `<span class="chip">${t}</span>`).join("")}</div>
        <ul>${x.g.map(g => `<li>${g}</li>`).join("")}</ul></div></article>`).join(""),
  },
  contact: {
    node: "Click_Contact", label: "Contact", icon: "\u260E", hint: "the phone",
    eyebrow: "Get in touch",
    title: "Have an idea, role, or collaboration in mind?",
    html: `
      <p>Send a short message about what you want to build, improve, or launch. I will reply with a clear next step and a practical way to move forward.</p>
      <div class="chips"><span class="chip c1">Open for freelance</span><span class="chip c3">Remote friendly</span></div>
      <div class="contact">
        <a href="mailto:d.rucci.2001@gmail.com"><span>Email</span><b>d.rucci.2001@gmail.com</b></a>
        <a href="https://wa.me/62895330757096" target="_blank" rel="noreferrer"><span>WhatsApp</span><b>+62895330757096</b></a>
        <a href="${SITE}resume.pdf" target="_blank" rel="noreferrer"><span>Resume</span><b>Download PDF</b></a>
      </div>
      <p class="muted">Prefer email for project briefs, WhatsApp for quick availability checks.</p>`,
  },
  brew: {
    node: "Click_Brew", label: "Brew", icon: "\u2668", hint: "the coffee bar",
    eyebrow: "Coffee break",
    title: "One espresso, coming right up.",
    html: `
      <p>Every good system starts with a good cup. Mine starts with morning coffee, daily.</p>
      <p class="brewcount">Cups brewed in this room: <b id="brewCount">0</b></p>
      <p class="muted">Today's brew: clean architecture, secure APIs, a shot of HMAC, microservices and well-behaved payment flows.</p>`,
  },
};
