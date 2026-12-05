import React, { useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import {
  Activity, ArrowRight, ArrowUpRight, Braces, Bug, Check, ChevronRight,
  Clock3, Crosshair, FileText, FlaskConical, GitFork, Layers3, LoaderCircle,
  ScanLine, TriangleAlert, Cable, KeyRound, Database, Globe, Terminal, RotateCcw,
} from 'lucide-react';
import '@fontsource-variable/dm-sans';
import '@fontsource/ibm-plex-mono/latin-400.css';
import './style.css';
import Specimen from './Specimen.jsx';
import Performance from './Performance.jsx';
import Landing, { Header } from './Landing.jsx';

const REPO = 'https://github.com/imad-ship-it/devbugger';
const categories = {
  API_Error: ['API error', 'Request routing, response handling or data format.'],
  Authentication: ['Authentication', 'Identity, sign-in or credential handling.'],
  CORS_Error: ['CORS error', 'Cross-origin requests and browser access rules.'],
  Database_Connection: ['Database connection', 'Connectivity between the application and its database.'],
  State_Management: ['State management', 'How the application tracks and updates state.'],
};
const blank = { title: '', body: '', source: 'GitHub' };
const categoryIcons = { API_Error: Cable, Authentication: KeyRound, CORS_Error: Globe, Database_Connection: Database, State_Management: Layers3 };
const sources = ['GitHub', 'Stack Overflow'];
const fmt = new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 });
const percent = new Intl.NumberFormat('en-US', { style: 'percent', maximumFractionDigits: 2 });
const modelNames = {
  Rules: 'Keyword rules', Majority: 'Most frequent category', Logistic: 'Logistic regression',
  KNN: 'K-nearest neighbors', Tree: 'Decision tree', Forest: 'Random forest', Linear: 'Linear regression',
  SVM: 'Support vector machine', SVR: 'Support vector regression',
  'Source mean': 'Platform average', 'Global mean': 'Overall average',
};
const endpoints = {
  GitHub: 'Time from filing to closure for GitHub issues that eventually close as completed. Includes waiting.',
  'Stack Overflow': 'Time from posting a question to the posting of its accepted answer, for questions that eventually receive one. Includes waiting.',
};

function modelName(model) {
  if (model.name === 'SVM' && model.params?.kernel === 'linear') return 'Linear SVM';
  return modelNames[model.name] || model.name;
}

function validEvaluation(evaluation) {
  return typeof evaluation?.classifier?.name === 'string' && typeof evaluation?.regressor?.name === 'string' &&
    ['train_count', 'test_count', 'correct', 'accuracy', 'weighted_f1', 'mae', 'rmse', 'rule_accuracy',
      'rule_f1', 'source_mean_rmse'].every(key => Number.isFinite(evaluation[key]));
}

async function request(path, options) {
  let response;
  try {
    response = await fetch(path, { ...options, signal: AbortSignal.timeout(20000) });
  } catch (error) {
    if (error.name === 'TimeoutError') throw new Error('The prediction service took too long to respond. Please try again.');
    throw new Error('Cannot reach the prediction service. Check that the local server is running.');
  }
  if (!response.headers.get('content-type')?.includes('application/json')) throw new Error('Cannot reach the prediction service. Check that the local server is running.');
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'The request failed. Please try again.');
  return data;
}

function ModelBanner() {
  return <section className="banner"><div className="banner-copy">
    <div className="overline banner-label"><Bug size={15}/> MERN TRIAGE LAB</div>
    <h1>Model performance</h1>
    <p>See how the selected methods performed on held-out reports.</p>
  </div><div className="banner-art"><Specimen/></div></section>;
}

function SourceIcon({ source, size = 16 }) {
  return source === 'GitHub' ? <GitFork size={size}/> : <Layers3 size={size}/>;
}

function EmptyResult() {
  return <div className="empty-result">
    <div className="scan-glyph"><i/><i/><i/><i/><Activity size={36} strokeWidth={1.6}/></div>
    <h3>Awaiting report</h3>
    <p>Your predicted bug type and time estimate will appear here.</p>
  </div>;
}

function Result({ result, busy, evaluation }) {
  const Icon = categoryIcons[result?.bug_type] || Crosshair;
  return <section className="card result-card" aria-label="Prediction results">
    <div className="card-heading">
      <div className="card-title"><span className="icon-tile"><Activity size={19}/></span><h2>Prediction</h2></div>
      <span className={'result-tag ' + (result ? 'complete' : '')}><i/>{busy ? 'Running' : result ? 'Complete' : 'Standby'}</span>
    </div>
    <div aria-live="polite" aria-atomic="true">
      {busy ? <div className="empty-result"><LoaderCircle size={35} className="spin"/><h3>Analysing report…</h3></div>
        : result ? <div className="result-body" data-category={result.bug_type}>
          <section className="category-result">
            <div className="overline"><Icon size={18}/> Predicted category</div>
            <h3>{categories[result.bug_type]?.[0] || result.bug_type}</h3>
            <p>{categories[result.bug_type]?.[1]}</p>
            {evaluation && <small>{modelName(evaluation.classifier)}</small>}
          </section>
          <section className="duration">
            <div className="overline"><Clock3 size={18}/> Estimated elapsed time</div>
            <strong>{fmt.format(result.estimated_hours)} <small>hours</small></strong>
            <p>{endpoints[result.source]}</p>
            {evaluation && <small>{modelName(evaluation.regressor)} · {result.source}</small>}
            {evaluation?.by_source && !evaluation.by_source[result.source]?.count && <p>The test set contained no {result.source} reports.</p>}
          </section>
        </div> : <EmptyResult/>}
    </div>
  </section>;
}
function Evaluation({ evaluation, statusText }) {
  return <section className="evaluation"><div className="eval-heading"><div className="overline">HELD-OUT EVALUATION</div><a href="#models" aria-label="View model evaluation notes"><ArrowUpRight size={17}/></a></div>
    {evaluation ? <div className="metrics">
      <div><strong>{percent.format(evaluation.accuracy)}</strong><p>Classification accuracy</p></div>
      <div><strong>{fmt.format(evaluation.mae)} <span>h</span></strong><p>Mean absolute time error</p></div>
    </div> : <p className="evaluation-status" role="status">{statusText}</p>}
  </section>;
}

function ModelNotes({ evaluation, statusText }) {
  if (!evaluation) return <section className="card notes-card" role="status">{statusText}</section>;
  const { classifier, regressor } = evaluation;
  const classifierDescription = {
    Rules: 'Scores keywords in the title and description to choose a category.',
    Majority: 'Uses the category that occurred most often among the training reports.',
  }[classifier.name] || 'Uses report text, the platform and report features to choose a category.';
  const regressorDescription = {
    'Source mean': 'Uses the average elapsed time for training reports from the selected platform.',
    'Global mean': 'Uses the average elapsed time across all training reports.',
  }[regressor.name] || 'Estimates elapsed hours from report features. Training used log-transformed durations.';
  return <><Performance evaluation={evaluation} fmt={fmt} percent={percent} modelName={modelName}/><details className="method-notes"><summary>Prediction methods and test notes</summary><div className="notes-grid">
    <section className="card notes-card"><div className="card-title"><span className="icon-tile"><Braces size={19}/></span><h2>Prediction pipeline</h2></div>
      <h3>{modelName(classifier)}</h3><p>{classifierDescription}</p>
      <div className="class-chips">{Object.entries(categories).map(([key,[name]])=>{
        const Icon = categoryIcons[key];
        return <span key={key} data-category={key}><Icon size={14} aria-hidden="true"/>{name}</span>;
      })}</div>
      <h3>{modelName(regressor)}</h3><p>{regressorDescription}</p>
    </section>
    <section className="card notes-card"><div className="card-title"><span className="icon-tile"><FlaskConical size={19}/></span><h2>Test results</h2></div>
      <h3>{evaluation.correct} correct out of {evaluation.classification_test_count ?? evaluation.test_count}</h3>
      <p>The experiment used {evaluation.train_count} training reports. On the scored test reports, {modelName(classifier)} matched {percent.format(evaluation.accuracy)} of the categories assigned by blind AI review, with a weighted F1 of {evaluation.weighted_f1.toFixed(4)}.
        {classifier.name !== 'Rules' && <> The keyword rules matched {percent.format(evaluation.rule_accuracy)}, with a weighted F1 of {evaluation.rule_f1.toFixed(4)}.</>}</p>
      <h3>Timing error</h3>
      <p>Across {evaluation.test_count} test reports, the average absolute error was {fmt.format(evaluation.mae)} hours. Root mean squared error was {fmt.format(evaluation.rmse)} hours.
        {regressor.name !== 'Source mean' && <> Using the training average for each platform gave a root mean squared error of {fmt.format(evaluation.source_mean_rmse)} hours.</>}</p>
      <p className="note-callout">The timing data cover completed GitHub issues and Stack Overflow questions with an accepted answer. Both durations include waiting.</p>
    </section>
  </div></details></>;
}

function App() {
  const currentRoute = () => window.location.hash.slice(1) || 'home';
  const [route, setRoute] = useState(currentRoute);
  const view = ['analyzer', 'models'].includes(route) ? route : 'home';
  const [report, setReport] = useState(blank);
  const [result, setResult] = useState(null);
  const [exampleUrl, setExampleUrl] = useState('');
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  const [online, setOnline] = useState(null);
  const [evaluation, setEvaluation] = useState(null);
  const statusText = online === null ? 'Loading evaluation…' : 'Evaluation results are unavailable.';
  const titleRef = useRef(null);
  const resultsRef = useRef(null);
  const descriptionRef = useRef(null);
  const previousRoute = useRef(route);
  useEffect(() => {
    if (result && window.matchMedia('(max-width: 720px)').matches) {
      const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      resultsRef.current?.scrollIntoView({ behavior: reduceMotion ? 'instant' : 'smooth', block: 'start' });
    }
  }, [result]);
  useEffect(() => {
    const change = () => setRoute(currentRoute());
    window.addEventListener('hashchange', change);
    return () => window.removeEventListener('hashchange', change);
  }, []);
  useEffect(() => {
    let active = true;
    async function ping() {
      try {
        const status = await request('/api/status');
        if (active) {
          setOnline(status.ready === true);
          setEvaluation(status.ready && validEvaluation(status.evaluation) ? status.evaluation : null);
        }
      } catch {
        if (active) {
          setOnline(false);
          setEvaluation(null);
        }
      }
    }
    ping();
    const timer = setInterval(ping,30000);
    return () => {active = false;clearInterval(timer);};
  }, []);
  useEffect(() => {
    document.title = view === 'home' ? 'DevBugger · MERN bug triage' : view === 'models' ? 'DevBugger · Model performance' : 'DevBugger · Bug analyser';
    const section = document.getElementById(route);
    if (previousRoute.current !== route) {
      const heading = section?.querySelector('h2') || document.querySelector('main h1');
      if (heading) {
        heading.tabIndex = -1;
        heading.focus({ preventScroll: true });
      }
      previousRoute.current = route;
    }
    if (view === 'home' && section) {
      section.scrollIntoView({ behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth' });
    } else {
      window.scrollTo(0, 0);
    }
  }, [route, view]);
  function applyExample({title, body, source, url}) {
    setReport({title, body, source}); setExampleUrl(url); setResult(null); setError(''); setOnline(true);
  }
  function setField(field,value) {
    setReport({...report,[field]:value});setResult(null);setError('');setExampleUrl('');
  }
  function resetReport() {
    setReport(blank);
    setResult(null);
    setError('');
    setExampleUrl('');
    titleRef.current?.focus();
  }
  async function loadExample() {
    setBusy('example');setError('');
    try {
      applyExample(await request('/api/example'));
    } catch (err) {setError(err.message);}
    finally {setBusy('');}
  }
  async function analyze(event) {
    event.preventDefault();
    if(!report.title.trim() && !report.body.trim()) {
      setError('Enter a report title or description first.');titleRef.current?.focus();return;
    }
    setBusy('predict');setError('');setResult(null);
    try {
      const data = await request('/api/predict', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(report)});
      if (!data || typeof data.bug_type !== 'string' || !data.bug_type.trim() || !Number.isFinite(data.estimated_hours)) {
        throw new Error('The prediction service returned an incomplete result. Please try again.');
      }
      setResult({...data,source:report.source});setOnline(true);
    } catch (err) {setError(err.message);}
    finally {setBusy('');}
  }
  return <><Header key={route} route={route}/>{view === 'home' ?
    <Landing categories={categories} categoryIcons={categoryIcons} repo={REPO} request={request} busy={!!busy} onExample={example => {
      applyExample(example);
      window.location.hash = 'analyzer';
    }}/> : <main className="shell">
    <div className="context"><div className="crumb">Workspace <ChevronRight size={13}/> <b>{view==='models'?'Model performance':'Bug analyser'}</b></div>
    <span className={'health '+(online===true?'is-online':'')}><i/>{online===null?'Connecting':online?'Models online':'Service offline'}</span></div>
    {view === 'models' ? <><ModelBanner/><ModelNotes evaluation={evaluation} statusText={statusText}/></> : <div className="workspace">
      <div className="workspace-heading">
        <h1>Bug analyser<span>.</span></h1>
        <p>Choose a source and enter a title, a description, or both.</p>
      </div>
      <section className="card form-card"><div className="card-heading">
        <div className="card-title"><span className="icon-tile"><FileText size={19}/></span><h2>Bug report</h2></div>
        <button type="button" className="example-button" onClick={loadExample} disabled={!!busy}><FlaskConical size={15}/>{busy==='example'?'Loading…':'Load example'}</button>
      </div><form onSubmit={analyze}>
        <fieldset disabled={!!busy}><legend>Report source</legend><div className="sources">{sources.map(s=><label className={report.source===s?'source selected':'source'} key={s}>
          <input type="radio" name="source" value={s} checked={report.source===s} onChange={()=>setField('source',s)}/>
          <SourceIcon source={s}/>{s}<span className="radio-mark">{report.source===s&&<Check size={10} strokeWidth={3}/>}</span>
        </label>)}</div></fieldset>
        <div className="field"><label htmlFor="title">Report title</label><input id="title" ref={titleRef} value={report.title} placeholder="e.g. Login request returns a 401 after token refresh" onChange={e=>setField('title',e.target.value)} disabled={!!busy}/></div>
        <div className="field terminal">
          <div className="editor-bar"><label htmlFor="body"><Terminal size={16} aria-hidden="true"/> Description</label>
            <button type="button" disabled={!!busy || !report.body} onClick={() => {setField('body', ''); descriptionRef.current?.focus();}}>Clear description</button>
          </div>
          <textarea id="body" ref={descriptionRef} rows="7" spellCheck={false} autoCapitalize="off" value={report.body}
            placeholder="Paste an error message, stack trace or steps to reproduce…" onChange={e => setField('body', e.target.value)} disabled={!!busy}/>
        </div>
        {exampleUrl && <a className="example-source" href={exampleUrl} target="_blank" rel="noreferrer">View original {report.source === 'GitHub' ? 'GitHub issue' : 'Stack Overflow question'} <ArrowUpRight size={13}/></a>}
        {error && <p className="error" role="alert"><TriangleAlert size={16}/>{error}</p>}
        <div className="form-actions">
          <button type="button" className="reset-report" disabled={!!busy} onClick={resetReport}><RotateCcw size={16}/>Reset</button>
          <button className="analyze" disabled={!!busy} type="submit">{busy==='predict'?<LoaderCircle className="spin" size={17}/>:<ScanLine size={17}/>} {busy==='predict'?'Analysing…':'Analyse Bug'}<ArrowRight size={17}/></button></div>
      </form></section>
      <aside ref={resultsRef}><Result result={result} busy={busy==='predict'} evaluation={evaluation}/><Evaluation evaluation={evaluation} statusText={statusText}/></aside>
    </div>}
    <footer><span><Bug size={15}/> DevBugger</span><span>Machine Learning Fundamentals</span></footer>
  </main>}</>;
}

createRoot(document.getElementById('root')).render(<App/>);
