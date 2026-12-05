import React, { useState } from 'react';
import { Clock3, Crosshair, Scale, Timer } from 'lucide-react';
import { ClassifierGrid } from './Landing.jsx';
import './performance.css';

const measures = {
  accuracy: { name: 'Accuracy', count: 'classification_count' },
  mae: { name: 'Mean absolute error', count: 'count' },
  rmse: { name: 'Root mean squared error', count: 'count' },
};

function SourceComparison({ sources, fmt, percent }) {
  const [metric, setMetric] = useState('accuracy');
  const { name, count } = measures[metric];
  const entries = Object.entries(sources || {}).filter(([, data]) => Number.isFinite(data?.[metric]));
  const isAccuracy = metric === 'accuracy';
  const maximum = isAccuracy ? 1 : Math.max(1, ...entries.map(([, data]) => data[metric]));
  return <section className="card source-comparison" aria-labelledby="source-heading">
    <div className="comparison-heading"><h2 id="source-heading">Performance by source</h2>
      <label>Measure <select value={metric} onChange={event => setMetric(event.target.value)}>
        {Object.entries(measures).map(([key, measure]) => <option key={key} value={key}>{measure.name}</option>)}
      </select></label>
    </div>
    <p>{isAccuracy ? 'Share of scored reports classified correctly. Higher is better.' : name + ' in elapsed hours. Lower is better.'}</p>
    <div className="comparison-rows" aria-live="polite" aria-atomic="true">{entries.length ? entries.map(([source, data]) =>
      <div className="comparison-row" key={source}>
        <div><b>{source}</b>{Number.isFinite(data[count]) && <small>{fmt.format(data[count])} scored reports</small>}</div>
        <div className="bar-track" aria-hidden="true"><i style={{width: (100 * data[metric] / maximum) + '%'}}/></div>
        <strong>{isAccuracy ? percent.format(data[metric]) : fmt.format(data[metric]) + ' h'}</strong>
      </div>) : <p>No source breakdown is available for this measure.</p>}
    </div>
  </section>;
}

export default function Performance({ evaluation, fmt, percent, modelName }) {
  const e = evaluation;
  const scored = e.classification_test_count ?? e.test_count;
  const metrics = [
    [Crosshair, 'Classification accuracy', percent.format(e.accuracy), e.correct + ' of ' + scored + ' category labels matched.'],
    [Scale, 'Weighted F1', e.weighted_f1.toFixed(4), 'Balances precision and recall, weighted by the number of reports in each category.'],
    [Clock3, 'Mean absolute error', fmt.format(e.mae), 'Average absolute difference between estimated and observed hours.', 'h'],
    [Timer, 'Root mean squared error', fmt.format(e.rmse), 'Gives larger timing errors more weight.', 'h'],
  ];
  return <div className="performance">
    <section className="score-grid" aria-label="Held-out metrics">
      {metrics.map(([Icon, name, value, description, unit]) => <article key={name} className="card score-tile">
        <div className="score-label"><Icon size={19} aria-hidden="true"/><h2>{name}</h2></div>
        <strong>{value}{unit && <small> {unit}</small>}</strong><p>{description}</p>
      </article>)}
    </section>
    <div className="comparison-grid">
      <SourceComparison sources={e.by_source} fmt={fmt} percent={percent}/>
      <section className="card cohort"><h2>Evaluation split</h2>
        <dl>{[['Training reports', e.train_count], ['Held-out reports', e.test_count], ['Scored for category', scored], ['Scored for time', e.test_count]].map(([name, value]) =>
          <div key={name}><dt>{name}</dt><dd>{fmt.format(value)}</dd></div>)}</dl>
        <p>Classification uses independently reviewed labels. Timing includes waiting until issue closure or an accepted answer.</p>
      </section>
    </div>
    <div className="method-strip"><span>Classifier <b>{modelName(e.classifier)}</b></span><span>Time estimator <b>{modelName(e.regressor)}</b></span></div>
    <section className="tested-methods"><h2>Tested classifiers</h2><ClassifierGrid/></section>
  </div>;
}
