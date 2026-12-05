import React, { useEffect, useRef, useState } from 'react';
import { ArrowDownRight, ArrowRight, ArrowUpRight, Asterisk, Binary, Braces, Bug, ChartNoAxesColumnIncreasing, ChevronDown, ClipboardPaste, Database, GitBranch, Menu, Network, ScanLine, Terminal, Trees, Waypoints, X } from 'lucide-react';
import Specimen from './Specimen.jsx';
import './landing.css';

const navigation = [
  ['home', 'Home'], ['analyzer', 'Bug Analyser'], ['models', 'Model Performance'],
  ['how-it-works', 'How It Works'], ['about', 'About'],
];

export function Header({ route }) {
  const [open, setOpen] = useState(false);
  const toggle = useRef(null);
  function closeOnEscape(event) {
    if (open && event.key === 'Escape') {
      setOpen(false);
      toggle.current?.focus();
    }
  }
  return <header id="home" className="site-header" onKeyDown={closeOnEscape}><div className="shell header-inner">
    <a className="brand" href="#home" aria-label="DevBugger home" onClick={() => setOpen(false)}><span className="brand-mark"><Bug size={23}/></span>DevBugger.</a>
    <button ref={toggle} className="menu-toggle" aria-controls="main-nav" aria-expanded={open} aria-label={open ? 'Close navigation' : 'Open navigation'} onClick={() => setOpen(!open)}>{open ? <X/> : <Menu/>}</button>
    <nav id="main-nav" className={open ? 'is-open' : ''} aria-label="Main navigation">
      {navigation.map(([id, label]) => <a key={id} href={'#' + id} aria-current={route === id ? 'location' : undefined} onClick={() => setOpen(false)}>{label}</a>)}
    </nav>
    <a className="landing-btn nav-cta" href="#analyzer" onClick={() => setOpen(false)}>Analyse Bug <ArrowUpRight size={17}/></a>
  </div></header>;
}

const steps = [
  [ClipboardPaste, 'Paste the error', 'Choose GitHub or Stack Overflow and paste the report title, error message or stack trace.'],
  [ScanLine, 'Analyse the report', 'DevBugger checks the report for patterns associated with five MERN bug categories.'],
  [ChartNoAxesColumnIncreasing, 'Read the result', 'See the predicted category and estimated hours to issue closure or an accepted answer, including waiting time.'],
];
const models = [
  [Binary, 'Logistic Regression', 'Learns a weight for each feature and combines those weights to score the five categories.'],
  [Waypoints, 'K-Nearest Neighbours', 'Finds similar training reports using cosine distance and takes a vote among their labels.'],
  [GitBranch, 'Decision Tree', 'Splits reports by feature values and follows the resulting branches to a category.'],
  [Trees, 'Random Forest', 'Combines predictions from many decision trees trained on different samples of the reports.'],
  [Network, 'Support Vector Machine', 'Learns boundaries between categories. The experiment compares linear and radial basis function kernels.'],
];

export function ClassifierGrid() {
  return <div className="model-grid">{models.map(([Icon, name, description]) => <details key={name}><summary><Icon size={26}/><strong>{name}</strong><ChevronDown size={18}/></summary><p>{description}</p></details>)}</div>;
}

function ExampleTerminal({ request, onExample, busy }) {
  const [example, setExample] = useState(null);
  const [error, setError] = useState('');
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let active = true;
    request('/api/example').then(value => { if (active) setExample(value); })
      .catch(err => { if (active) setError(err.message); });
    return () => { active = false; };
  }, [request, attempt]);
  return <div className="hero-art">
    <div className="spec-window">
      <div className="window-bar"><span><Terminal size={15}/> report.log</span><Braces size={16}/></div>
      <div className="spec-stage"><Specimen/><span className="code-sticker" aria-hidden="true">&lt;/&gt;</span><Asterisk className="art-spark" size={54} aria-hidden="true"/></div>
      <div className="log-preview"><span className="prompt">$</span> inspect report<br/><span className="log-title" role="status">{example ? example.title : error || 'Loading example report…'}</span></div>
      {error ? <button className="terminal-action" onClick={() => { setError(''); setAttempt(attempt + 1); }}>Retry example <ArrowRight size={16}/></button> :
        <button className="terminal-action" disabled={!example || busy} onClick={() => onExample(example)}>Try this report <ArrowRight size={16}/></button>}
    </div>
  </div>;
}

export default function Landing({ categories, categoryIcons, request, onExample, busy, repo }) {
  const process = useRef(null);
  useEffect(() => {
    if (!window.IntersectionObserver) return;
    const observer = new IntersectionObserver(entries => {
      if (entries.some(entry => entry.isIntersecting)) {
        process.current?.classList.add('in-view');
        observer.disconnect();
      }
    });
    observer.observe(process.current);
    return () => observer.disconnect();
  }, []);
  return <main className="landing">
    <section className="shell landing-hero"><div>
      <div className="hero-kicker"><i/> MERN TRIAGE LAB</div>
      <h1>CODE BREAKS.<br/><em>WE DECODE IT.</em></h1>
      <p>Stop guessing. Start debugging smarter. Classify a MERN stack bug report and estimate the time to issue closure or an accepted answer.</p>
      <div className="hero-actions"><a className="landing-btn" href="#analyzer">Analyse Your Bug <ArrowUpRight/></a><a className="text-link" href="#ml-models">Explore ML Models <ArrowDownRight size={18}/></a></div>
    </div><ExampleTerminal request={request} onExample={onExample} busy={busy}/></section>
    <section className="category-band"><div className="shell"><h2>Supported bug categories</h2>
      <div className="category-list">{Object.entries(categories).map(([id, [name, description]]) => {
        const Icon = categoryIcons[id];
        return <article key={id} data-category={id}><Icon size={30}/><h3>{name}</h3><p>{description}</p></article>;
      })}</div></div></section>
    <section id="how-it-works" className="shell landing-section" ref={process}><h2>How it works<span>.</span></h2>
      <ol className="process-steps">{steps.map(([Icon, title, description], index) => <li key={title}>
        <div className="step-top"><b>0{index + 1}</b><Icon size={29}/>{index < steps.length - 1 && <ArrowRight className="step-arrow" aria-hidden="true"/>}</div><h3>{title}</h3><p>{description}</p>
      </li>)}</ol>
    </section>
    <section id="ml-models" className="model-band"><div className="shell landing-section"><h2>Inside the models<span>.</span></h2>
      <p>Explore the five classifiers tested against the keyword baseline.</p>
      <ClassifierGrid/>
      <a className="text-link" href="#models">View model performance <ArrowUpRight size={18}/></a>
    </div></section>
    <section id="about" className="shell landing-section about-block"><Database size={44}/><div><h2>About DevBugger<span>.</span></h2><p>DevBugger studies English-language bug reports from GitHub and Stack Overflow. It uses the text available when a report is filed. The current analyser identifies categories using keyword rules and estimates elapsed time from the average for the selected platform.</p></div></section>
    <section className="closing"><div className="shell"><h2>LESS DEBUGGING.<br/>MORE BUILDING.</h2><a className="landing-btn" href="#analyzer">Analyse Your Bug <ArrowUpRight/></a></div></section>
    <footer className="shell landing-footer"><a className="brand" href="#home"><Bug/> DevBugger.</a><a href={repo} target="_blank" rel="noreferrer">Repository <ArrowUpRight size={15}/></a><a href="#home">Back to top ↑</a></footer>
  </main>;
}
